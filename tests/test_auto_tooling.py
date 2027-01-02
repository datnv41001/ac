"""The tools unattended runs depend on must refuse exactly what they were built to refuse."""

import copy
import hmac
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from types import SimpleNamespace

import pytest

from scripts import auto_backup, auto_lab, auto_runtime_lock as lock

ROOT = Path(__file__).resolve().parents[1]


def test_env_file_inside_the_repository_is_refused():
    with pytest.raises(ValueError, match="outside the repository"):
        auto_lab.env_file(ROOT / ".lab.env")
    assert not (ROOT / ".lab.env").exists()


def test_secrets_are_distinct_and_derived_the_way_ci_derives_them(tmp_path):
    kept = auto_lab.secrets_of(tmp_path / "lab.env")
    assert tuple(kept) == auto_lab.SECRET
    assert len(set(kept.values())) == len(kept)
    assert kept["AMC_QUOTA_KEY"] == hmac.digest(kept["JWT_SECRET"].encode(), b"amc/identity-quota/v1", "sha256").hex()
    assert all(value and "=" not in value for value in kept.values())


def test_secrets_survive_a_later_up_and_the_address_lines_do_not(tmp_path):
    target = tmp_path / "lab.env"
    kept = auto_lab.secrets_of(target)
    auto_lab.write(target, kept, {"PG_PORT": "5432"})
    assert auto_lab.secrets_of(target) == kept


def test_env_file_that_holds_other_settings_is_refused(tmp_path):
    target = tmp_path / "lab.env"
    target.write_text("JWT_SECRET=abc\nOPENAI_API_KEY=sk-abc\n", encoding="utf-8")
    with pytest.raises(ValueError, match="other settings"):
        auto_lab.secrets_of(target)


def test_model_address_is_written_only_while_the_model_runs(tmp_path, monkeypatch):
    target = tmp_path / "lab.env"
    kept = auto_lab.secrets_of(target)
    monkeypatch.setattr(auto_lab, "running", lambda kind: kind == "model")
    monkeypatch.setattr(auto_lab, "port", lambda kind: "54321")
    auto_lab.write(target, kept, {"PG_PORT": "5432"})
    assert auto_lab.read(target)[auto_lab.MODEL_URL] == "http://127.0.0.1:54321/v1"
    monkeypatch.setattr(auto_lab, "running", lambda kind: False)
    auto_lab.write(target, kept, {"PG_PORT": "5432"})
    assert list(auto_lab.read(target)) == [*auto_lab.SECRET, "PG_PORT"]


def test_model_service_comes_from_the_pinned_compose_definition():
    image, command = auto_lab.model_service()
    assert image.startswith("ghcr.io/ggml-org/llama.cpp:server@sha256:")
    assert command[:2] == ["-m", "/models/workforce.gguf"] and "--host" in command


REPEATABLE = ("--no-cache-prompt", "--cache-ram 0")  # nothing of an earlier call may reach the next one


def test_every_model_server_of_the_project_starts_without_memory_of_earlier_calls():
    """AD-50: the same request gives the same output whatever the server did before. The CI override replaces the whole command."""
    _, command = auto_lab.model_service()
    parallel = (ROOT / "tests/compose_parallel_model.yaml").read_text(encoding="utf-8")
    for line in (" ".join(command), " ".join(re.findall(r'"([^"]*)"', parallel))):
        assert all(flag in line for flag in (*REPEATABLE, "--no-ui")), line
    assert "--no-slots" in command  # the override keeps --slots: tests/parallel_model_smoke.py watches both slots


def test_a_model_server_started_with_other_settings_is_not_reused(tmp_path, monkeypatch):
    target = tmp_path / "lab.env"
    target.write_text("", encoding="utf-8")
    image, command = auto_lab.model_service()
    old = {"Config": {"Image": image, "Cmd": [part for part in command if part != "--no-cache-prompt"]}, "State": {"Running": True}}
    monkeypatch.setattr(auto_lab.subprocess, "run", lambda *args, **kwargs: None)
    monkeypatch.setattr(auto_lab, "container", lambda kind: old)
    monkeypatch.setattr(auto_lab, "port", lambda kind: pytest.fail("an old server must not be used"))
    with pytest.raises(RuntimeError, match="other settings.*model-down"):
        auto_lab.model_up(target)
    assert auto_lab.MODEL_URL not in auto_lab.read(target)


def test_a_reader_of_the_env_file_never_sees_half_of_it(tmp_path, monkeypatch):
    target = tmp_path / "lab.env"
    kept = auto_lab.secrets_of(target)
    auto_lab.write(target, kept, {"PG_PORT": "5432"})
    before, seen = target.read_text(encoding="utf-8"), []
    replace = os.replace

    def watched(source, destination):
        seen.append((Path(destination), target.read_text(encoding="utf-8"), Path(source).read_text(encoding="utf-8")))
        replace(source, destination)

    monkeypatch.setattr(auto_lab.os, "replace", watched)
    auto_lab.write(target, kept, {"PG_PORT": "6543"})
    assert seen == [(target, before, before.replace("5432", "6543"))] and target.read_text(encoding="utf-8") == seen[0][2]
    assert [path.name for path in tmp_path.iterdir()] == ["lab.env"]


def test_an_open_reader_delays_the_env_file_and_does_not_stop_it(tmp_path, monkeypatch):
    target = tmp_path / "lab.env"
    kept = auto_lab.secrets_of(target)
    auto_lab.write(target, kept, {"PG_PORT": "5432"})
    readers, waits, replace = [target.open(encoding="utf-8")], [], os.replace

    def refused_while_open(source, destination):  # what Windows does, on every system
        if not readers[-1].closed:
            raise PermissionError(5, "Access is denied")
        replace(source, destination)

    monkeypatch.setattr(auto_lab.os, "replace", refused_while_open)
    monkeypatch.setattr(auto_lab.time, "sleep", lambda seconds: waits.append(seconds) or (len(waits) == 3 and readers[0].close()))
    auto_lab.write(target, kept, {"PG_PORT": "6543"})
    assert len(waits) == 3 and auto_lab.read(target)["PG_PORT"] == "6543"
    with target.open(encoding="utf-8") as reader:
        readers.append(reader)
        with pytest.raises(PermissionError):
            auto_lab.write(target, kept, {"PG_PORT": "7654"})
    assert auto_lab.read(target)["PG_PORT"] == "6543" and [path.name for path in tmp_path.iterdir()] == ["lab.env"]


def test_same_named_container_without_the_lab_label_is_untouched(monkeypatch):
    inspected = SimpleNamespace(returncode=0, stdout=json.dumps([{"Config": {"Labels": {"amc.purpose": "other"}}}]))
    monkeypatch.setattr(auto_lab, "docker", lambda *args, **kwargs: inspected)
    with pytest.raises(RuntimeError, match="will not touch it"):
        auto_lab.container("database")


def test_one_run_at_a_time_and_an_old_lock_is_never_replaced(capsys, tmp_path):
    env, held = tmp_path / "lab.env", tmp_path / "RUN.lock"
    code, token = auto_lab.run_begin(env, "AD-01")
    assert code == 0 and token
    assert auto_lab.run_begin(env, "AD-02") == (3, "")
    assert "BUSY" in capsys.readouterr().out
    old = time.time() - auto_lab.STALE_SECONDS - 60
    os.utime(held, (old, old))
    assert auto_lab.run_begin(env, "AD-02") == (3, "")
    assert "STALE" in capsys.readouterr().out
    assert "item=AD-01" in held.read_text(encoding="utf-8")


def test_only_the_run_that_took_the_lock_releases_it(tmp_path):
    env, held = tmp_path / "lab.env", tmp_path / "RUN.lock"
    _, token = auto_lab.run_begin(env, "AD-01")
    assert auto_lab.run_end(env, "0" * 16) == 1
    assert auto_lab.run_end(env, "") == 1
    assert held.exists()
    assert auto_lab.run_end(env, token) == 0
    assert not held.exists()
    assert auto_lab.run_end(env, token) == 1


def test_revoking_a_lock_is_a_separate_human_command(tmp_path):
    env, held = tmp_path / "lab.env", tmp_path / "RUN.lock"
    auto_lab.run_begin(env, "AD-01")
    assert auto_lab.run_revoke(env) == 0
    assert not held.exists()
    assert auto_lab.run_revoke(env) == 1


def test_run_status_reports_the_lock_without_its_token(capsys, monkeypatch, tmp_path):
    env = tmp_path / "lab.env"
    _, token = auto_lab.run_begin(env, "AD-01")
    monkeypatch.setattr(auto_lab, "processes", lambda: "")
    auto_lab.run_status(env)
    out = capsys.readouterr().out
    assert "item=AD-01" in out and token not in out


def test_every_frozen_path_exists_in_this_checkout():
    assert [path for path in lock.FROZEN if not (ROOT / path).exists()] == []


def test_each_released_adapter_keeps_one_digest():
    manifests, contracts, conflict = lock.releases()
    assert conflict is None
    assert (len(manifests), len(contracts)) == (10, 27)


def test_this_checkout_still_implements_every_released_contract():
    facts = lock.inspect()
    assert facts["problems"] == []
    assert facts["released_manifests"] == 10 and facts["released_contract_names"] == 27
    # The historical seo@2 is built and approved without being pinned by a manifest.
    assert facts["adapters_in_build"] == 28 and facts["distinct_adapter_digests"] == 14
    assert set(facts["recorded_digests_per_interpreter"].values()) == {14}


def test_lock_file_keeps_the_format_the_tool_writes():
    assert json.dumps(lock.read_lock(), indent=2) + "\n" == lock.runtime_bundle.APPROVAL.read_text(encoding="utf-8")


def test_manifest_pinning_another_digest_is_refused(monkeypatch):
    manifests, contracts, _ = lock.releases()
    name = next(iter(sorted(contracts)))
    monkeypatch.setattr(lock, "releases", lambda: (manifests, {**contracts, name: "0" * 64}, None))
    facts = lock.inspect()
    assert facts["result"] == "REFUSED" and name in facts["contracts_with_other_digest"]


def test_build_with_another_adapter_set_is_refused(monkeypatch):
    original = lock.read_lock()
    trimmed = {key: {**entry, "adapters": entry["adapters"][:-1]} for key, entry in original["fingerprints"].items()}
    monkeypatch.setattr(lock, "read_lock", lambda: {**original, "fingerprints": trimmed})
    facts = lock.inspect()
    assert facts["result"] == "REFUSED"
    assert any("differ from the recorded set" in problem for problem in facts["problems"])


def test_interpreters_recorded_with_different_adapter_sets_are_refused(monkeypatch):
    changed = copy.deepcopy(lock.read_lock())
    first = next(iter(changed["fingerprints"].values()))
    for entry in changed["fingerprints"].values():
        if entry["python"] == first["python"]:
            entry["adapters"] = entry["adapters"][:-1]
    monkeypatch.setattr(lock, "read_lock", lambda: changed)
    facts = lock.inspect()
    assert facts["result"] == "REFUSED"
    assert any("different adapter sets per interpreter" in problem for problem in facts["problems"])


def test_a_changed_base_adapter_source_retires_every_contract(monkeypatch):
    monkeypatch.setattr(lock.registry_adapters, "V1_DIGEST", "0" * 64)
    facts = lock.inspect()
    assert facts["adapters_in_build"] == 0
    assert any("base adapter sources changed" in problem for problem in facts["problems"])


def test_receipt_never_lands_inside_the_repository():
    with pytest.raises(ValueError, match="outside the repository"):
        lock.receipt(ROOT / "receipt.json", {})


@pytest.mark.skipif(
    lock.runtime_bundle.runtime_identity()["packages"]
    != dict(
        line.strip().split("==")
        for line in lock.runtime_bundle.CONSTRAINTS.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ),
    reason="The installed packages differ from the pins",
)
def test_pinned_interpreter_resolves_every_released_contract_from_the_command_line(tmp_path):
    completed = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "auto_runtime_lock.py"), "check", "--receipt", str(tmp_path / "receipt.json")],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert json.loads((tmp_path / "receipt.json").read_text(encoding="utf-8"))["result"] in ("APPROVED", "APPROVABLE")


def commit(repo, name):
    (repo / name).write_text(name, encoding="utf-8")
    identity = ["-c", "user.name=lab", "-c", "user.email=lab@localhost"]
    subprocess.run(["git", "add", name], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", *identity, "commit", "-q", "-m", name], cwd=repo, check=True, capture_output=True)
    return subprocess.run(["git", "rev-parse", "main"], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def test_backup_tracks_main_and_never_lands_inside_the_repository(monkeypatch, tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True, capture_output=True)
    first = commit(repo, "one")
    monkeypatch.setattr(auto_backup, "ROOT", repo)
    folder = tmp_path / "backup"
    assert auto_backup.backup(folder) == 0 and auto_backup.head_of(folder) == first
    assert auto_backup.backup(folder) == 0 and auto_backup.head_of(folder) == first
    with pytest.raises(ValueError, match="outside the repository"):
        auto_backup.backup(repo / "backup")
    assert not (repo / "backup").exists()
    second = commit(repo, "two")
    assert auto_backup.head_of(folder) == first
    assert auto_backup.backup(folder) == 0 and auto_backup.head_of(folder) == second
    verified = subprocess.run(["git", "bundle", "verify", str(folder / "amc-main.bundle")], cwd=repo, capture_output=True, text=True)
    assert verified.returncode == 0, verified.stderr
    # A new reader clones the bundle where the default branch name is master; main must still be checked out.
    plain = tmp_path / "plain"
    cloned = subprocess.run(["git", "-c", "init.defaultBranch=master", "clone", "--quiet", str(folder / "amc-main.bundle"), str(plain)], capture_output=True, text=True)
    assert cloned.returncode == 0, cloned.stderr
    assert subprocess.run(["git", "-C", str(plain), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip() == "main"
    restored = tmp_path / "restored"
    assert auto_backup.restore(folder / "amc-main.bundle", restored) == second
    assert (restored / "two").read_text(encoding="utf-8") == "two"
    with pytest.raises(ValueError, match="empty folder"):
        auto_backup.restore(folder / "amc-main.bundle", restored)
    with pytest.raises(ValueError, match="outside the repository"):
        auto_backup.restore(folder / "amc-main.bundle", repo / "restored")


def test_v2_resume_validates_the_actual_prompt_and_reads_one_checkpoint(tmp_path):
    from scripts import amc_takeover

    for rel in amc_takeover.REQUIRED:
        target = tmp_path / rel
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes((ROOT / rel).read_bytes())
    info = amc_takeover.read_package(tmp_path)
    assert info["version"] == "V2.0" and info["next"]
    # Schedule state may already request a stop when the suite runs.
    ledger = tmp_path / amc_takeover.LEDGER
    original = ledger.read_text(encoding="utf8")
    ledger.write_text(original.replace("ĐANG CHẠY", "YÊU CẦU DỪNG"), encoding="utf8")
    assert amc_takeover.read_package(tmp_path)["stop"]
    ledger.write_text(original.replace("| Việc kế |", "| Việc kế | Other |\n| Việc kế |"), encoding="utf8")
    with pytest.raises(ValueError, match="checkpoint"):
        amc_takeover.read_package(tmp_path)
    ledger.write_text(original, encoding="utf8")
    (tmp_path / amc_takeover.PROMPT).write_text("V2.0", encoding="utf8")
    with pytest.raises(ValueError, match="prompt"):
        amc_takeover.read_package(tmp_path)


def test_team_leases_isolate_scope_assets_and_integration(tmp_path, capsys, monkeypatch):
    env = tmp_path / "auto.env"
    _, token = auto_lab.run_begin(env, "MS-1")
    base = "a" * 40
    current = [base]
    monkeypatch.setattr(auto_lab, "checkout_head", lambda: current[0])

    def reserve(task, path, resources=()):
        auto_lab.reserve(env, token, task, "sales", base, [path], resources, False)

    reserve("A", "app/static", ["lab"])
    for task, path, resources in [
        ("B", "APP/static/forms.js", []), ("B", "app", []), ("B", "app/static", []),
        ("A", "tests", []), ("B", "tests", ["lab"]), ("B", "app/../tests", []),
        ("B", "/outside", []), ("B", "app\\static", []), ("B", ".git/config", []),
    ]:
        with pytest.raises(ValueError):
            reserve(task, path, resources)
    current[0] = "e" * 40
    with pytest.raises(ValueError, match="HEAD"):
        reserve("B", "tests")
    with pytest.raises(ValueError, match="base"):
        auto_lab.reserve(env, token, "B", "sales", current[0], ["tests"], [], False)
    current[0] = base
    reserve("B", "app/static2", ["gpu"])
    with pytest.raises(ValueError):
        auto_lab.reserve(env, token, "I", "lead", base, [], [], True)
    assert auto_lab.run_end(env, token) != 0
    assert auto_lab.run_revoke(env) != 0
    for wrong, owner in [(token, "other"), ("wrong", "sales")]:
        with pytest.raises(ValueError):
            auto_lab.release(env, wrong, "A", owner)
    auto_lab.release(env, token, "A", "sales")
    auto_lab.release(env, token, "B", "sales")
    auto_lab.reserve(env, token, "I", "lead", base, [], [], True)
    with pytest.raises(ValueError):
        reserve("B", "tests")
    assert token not in auto_lab.teams_file(env).read_text(encoding="utf8")
    auto_lab.release(env, token, "I", "lead")
    assert auto_lab.run_end(env, token) == 0
    assert token not in capsys.readouterr().out


def test_team_claims_fail_closed_without_parent_or_with_abandoned_state(tmp_path):
    env = tmp_path / "auto.env"

    def reserve(token):
        auto_lab.reserve(env, token, "T", "agent", "b" * 40, ["app"], [], False)

    with pytest.raises(ValueError):
        reserve("unknown")
    _, token = auto_lab.run_begin(env, "AD-13")
    with pytest.raises(ValueError):
        reserve("wrong")
    lock_file = auto_lab.run_lock(env)
    old = time.time() - auto_lab.STALE_SECONDS - 1
    os.utime(lock_file, (old, old))
    with pytest.raises(ValueError):
        reserve(token)
    assert auto_lab.run_end(env, token) != 0 and lock_file.is_file()
    os.utime(lock_file)
    auto_lab.teams_file(env).write_text("broken", encoding="utf8")
    with pytest.raises(ValueError):
        reserve(token)
    assert auto_lab.run_end(env, token) != 0
    assert lock_file.exists()


def test_team_reservation_race_has_only_one_winner(tmp_path, monkeypatch):
    monkeypatch.setattr(auto_lab, "checkout_head", lambda: "c" * 40)
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    env = tmp_path / "auto.env"
    _, token = auto_lab.run_begin(env, "MS-2")
    barrier = Barrier(2)

    def claim(task):
        barrier.wait(timeout=10)
        try:
            auto_lab.reserve(env, token, task, "agent", "c" * 40, ["app/static"], [], False)
            return task
        except (FileExistsError, ValueError):
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        winners = [t for t in pool.map(claim, ["A", "B"]) if t]
    assert len(winners) == 1
    auto_lab.release(env, token, winners[0], "agent")
    assert auto_lab.run_end(env, token) == 0


def test_discovery_inventory_respects_defaults_and_never_imports_modules(tmp_path, monkeypatch):
    from scripts import test_discovery_inventory as audit

    names = ["tests/test_default.py", "tests/default_test.py", "tests/a/browser_missing.py", "tests/browser_ok.py",
             "tests/helper.py", audit.CUTOVER, audit.EDITION]
    ci = tmp_path / ".github/workflows/ci.yml"
    ci.parent.mkdir(parents=True)
    ci.write_text("# tests/a/browser_missing.py\npytest tests/browser_ok.py::test_a\npython tests/check_studio_cutover.py --from-version 3\n")
    for name in names[2:]:
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("raise RuntimeError()\ndef test_a(): pass\nclass TestB:\n    async def test_b(self): pass\n")
    (tmp_path / audit.CUTOVER).write_text(f"target = {audit.EDITION!r}")
    (tmp_path / "tests/helper.py").write_text("def helper(): pass")
    monkeypatch.setattr(audit.subprocess, "check_output", lambda *a, **kw: chr(0).join(names).encode())
    rows = {name: (count, state, cmd) for name, count, state, cmd in audit.inventory(tmp_path)}
    assert set(rows) == set(names[2:])
    assert rows[names[2]][:2] == (2, "Chưa thấy")
    assert rows[names[3]][:2] == (2, "Trực tiếp")
    assert rows[names[4]] == (0, "—", "")
    assert rows[audit.EDITION] == (2, "Gián tiếp", "python tests/check_studio_cutover.py --from-version 3")
