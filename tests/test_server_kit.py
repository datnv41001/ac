"""First boot is explicit, local, and refuses to replace an existing data directory."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from scripts import package_server, start_server as start


def test_bundle_policy_matches_the_runtime_trees():
    root = Path(__file__).resolve().parents[1]
    assert all((root / p).is_file() for p in package_server.FILES)
    for name in ("handover/logs/x", ".env", ".worker-secrets/file.txt", "tests/test_api.py", "docs/internal.md",
                 "models/worker.gguf", "app/__pycache__/x.pyc", "app/.env", "catalog/debug.db", "migrations/../private.py"):
        assert not package_server.allowed(name)
    for name in ("catalog/agent_roles.json", "app/static/workforce.js", "migrations/apply.py",
                 "app/static/vendor/open-props/LICENSE", "app/production_media/OFL.txt"):
        assert package_server.allowed(name)
    policy = (root / ".dockerignore").read_text(encoding="utf8").splitlines()
    assert policy[0] == "**" and not any(s in policy for s in ("!handover/", "!.env", "!tests/"))


def test_refuse_unreviewed_files_and_symlinks_before_archiving(tmp_path, monkeypatch):
    for entry in (b"120000 blob x\tapp/source.py", b"100644 blob x\tapp/debug.db"):
        def fake_git(*args):
            if args[0] == "rev-parse":
                return b"a" * 40
            assert args[0] == "ls-tree"
            return b"".join(b"100644 blob x\t" + name.encode() + b"\0" for name in package_server.FILES) + entry

        monkeypatch.setattr(package_server, "git", fake_git)
        with pytest.raises(ValueError):
            package_server.build(tmp_path)
    assert not list(tmp_path.iterdir())


def test_fresh_secrets_are_required_distinct_and_never_regenerated(tmp_path):
    template = start.ROOT / ".env.example"
    shutil.copyfile(template, tmp_path / template.name)
    (tmp_path / "scripts").mkdir()
    script = tmp_path / "scripts/init_env.py"
    shutil.copyfile(start.ROOT / "scripts/init_env.py", script)
    subprocess.run([sys.executable, "-I", str(script)], check=True, capture_output=True)
    env = tmp_path / ".env"
    initial = env.read_bytes()
    rows = initial.decode().splitlines()
    lines = template.read_text(encoding="utf8").splitlines()
    assert start.valid_config(lines, rows)
    assert not start.valid_config(lines, lines)
    assert not start.valid_config(lines, [x.replace("AMC_HTTP_PORT=8000", "AMC_HTTP_PORT=80") for x in rows])
    assert not start.valid_config(lines, rows + ["COMPOSE_PROFILES=workforce"])
    values = dict(r.split("=", 1) for r in rows if "=" in r and not r.startswith("#"))
    duplicate = ["JWT_SECRET=" + values["POSTGRES_PASSWORD"] if x.startswith("JWT_SECRET=") else x for x in rows]
    assert not start.valid_config(lines, duplicate)
    subprocess.run([sys.executable, "-I", str(script)], capture_output=True)
    assert env.read_bytes() == initial
    if os.name == "posix":
        assert env.stat().st_mode & 0o077 == 0


@pytest.mark.parametrize("mode", ["volume", "container", "remote", "missing"])
def test_existing_state_and_remote_engine_never_start_a_new_install(tmp_path, monkeypatch, mode):
    calls = []

    def inspect(*cmd, **options):
        calls.append(cmd)
        if "context" in cmd:
            return "tcp://elsewhere" if mode == "remote" else "unix:///var/run/docker.sock"
        if "volume" in cmd and mode == "volume":
            return "amc-local_postgres_data"
        if "ps" in cmd and mode == "container":
            return "prior-container"
        return ""

    for key in ("DOCKER_HOST", "BUILDKIT_HOST", "BUILDX_BUILDER"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(start, "invoke", inspect)
    monkeypatch.setattr(start, "ENV", tmp_path / ".env")
    monkeypatch.setattr(sys, "argv", ["start_server.py"] + (["--status"] if mode == "missing" else []))
    assert start.main() == 1
    assert calls and not any("up" in cmd or "down" in cmd or cmd[0] == sys.executable for cmd in calls)
    assert not start.ENV.exists()
