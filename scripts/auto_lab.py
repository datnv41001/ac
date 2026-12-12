"""Disposable loopback PostgreSQL and the pinned local model server for unattended runs. Nothing else is touched.

Usage, from the repository root, with the pinned interpreter:
  python scripts/auto_lab.py up --env-file <file outside the repository>
  python scripts/auto_lab.py migrate --env-file <file outside the repository> [--publish catalog/<release>.json ...]
  python scripts/auto_lab.py model-up --env-file <file outside the repository>
  python scripts/auto_lab.py run-begin --env-file <file outside the repository> --item <work item>
  python scripts/auto_lab.py run-status --env-file <file outside the repository>
  python scripts/auto_lab.py run-end --env-file <file outside the repository> --token <printed by run-begin>
  python scripts/auto_lab.py run-revoke --env-file <file outside the repository>   # a person, after confirming the earlier run ended
  python scripts/auto_lab.py reset --env-file <file outside the repository>
  python scripts/auto_lab.py status
  python scripts/auto_lab.py down

`up` starts the container amc-auto-pg, waits for it and writes throwaway secrets, the published port
and both DSNs to the env file; repeating it changes nothing. `migrate` applies every migration and
republishes the releases the CI job publishes, which is also safe to repeat. `model-up` fetches the
pinned weights and runs the llama.cpp server named in compose.yaml on a loopback port; it adds
AMC_LOCAL_MODEL_URL to the env file. `run-begin` takes a lock beside the env file, prints a token for it and
exits 3 while any earlier lock exists, however old; `run-end` removes only the lock that token belongs to.
The database is amc_test_auto, a name the PostgreSQL test arm accepts.
Load the file with:  set -a; . <env file>; set +a
"""

import argparse
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time
from urllib.request import urlopen

import psycopg

ROOT = Path(__file__).resolve().parents[1]
LABEL = "amc.purpose=auto-dev"
DATABASE = "amc_test_auto"
SECRET = ("POSTGRES_PASSWORD", "AMC_RUNTIME_PASSWORD", "JWT_SECRET", "AMC_DB_PROOF_KEY", "AMC_SESSION_GENERATION", "AMC_QUOTA_KEY")
ADDRESS = ("PG_PORT", "AMC_MIGRATION_DSN", "DATABASE_URL")
MODEL_URL = "AMC_LOCAL_MODEL_URL"
STALE_SECONDS = 2 * 60 * 60
RELEASES = (
    "catalog/research-strategy-v1.json",
    "catalog/research-strategy-v2.json",
    "catalog/landing-seo-v5.json",
    "catalog/landing-seo-v6.json",
    "catalog/video-storyboard-v1.json",
    "catalog/video-storyboard-v2.json",
)
LAB = {"database": ("amc-auto-pg", "5432/tcp"), "model": ("amc-auto-model", "8080/tcp")}


def docker(*args, check=True, env=None):
    return subprocess.run(["docker", *args], capture_output=True, text=True, check=check, env=env)


def container(kind):
    """State of one lab container: None when absent. Refuses a same-named container it did not create."""
    name, _ = LAB[kind]
    found = docker("inspect", name, check=False)
    if found.returncode:
        return None
    state = json.loads(found.stdout)[0]
    key, value = LABEL.split("=")
    if state["Config"].get("Labels", {}).get(key) != value:
        raise RuntimeError(f"{name} exists without the label {LABEL}; this script will not touch it")
    return state


def running(kind):
    state = container(kind)
    return bool(state and state["State"]["Running"])


def port(kind):
    name, target = LAB[kind]
    return docker("port", name, target).stdout.strip().rsplit(":", 1)[1]


def env_file(path):
    target = Path(path).resolve()
    if target.is_relative_to(ROOT):
        raise ValueError("Keep the env file outside the repository")
    return target


def read(target):
    return dict(line.split("=", 1) for line in target.read_text(encoding="utf-8").splitlines() if "=" in line)


def secrets_of(target):
    """Throwaway secrets, generated once. Every other line is rewritten from the running containers."""
    present = read(target) if target.exists() else {}
    kept = {key: present[key] for key in SECRET if key in present}
    if kept and len(kept) != len(SECRET):
        raise ValueError(f"{target} holds other settings; use an empty file or one this script wrote")
    if not kept:
        jwt = secrets.token_hex(48)
        kept = {
            "POSTGRES_PASSWORD": secrets.token_hex(32),
            "AMC_RUNTIME_PASSWORD": secrets.token_hex(32),
            "JWT_SECRET": jwt,
            "AMC_DB_PROOF_KEY": secrets.token_hex(32),
            "AMC_SESSION_GENERATION": secrets.token_hex(32),
            # Same derivation as scripts/init_env.py and the CI workflow.
            "AMC_QUOTA_KEY": hmac.digest(jwt.encode(), b"amc/identity-quota/v1", "sha256").hex(),
        }
    return kept


def write(target, kept, address):
    model = {MODEL_URL: f"http://127.0.0.1:{port('model')}/v1"} if running("model") else {}
    lines = "".join(f"{key}={value}\n" for key, value in {**kept, **address, **model}.items())
    target.write_text(lines, encoding="utf-8", newline="\n")


def up(path):
    target = env_file(path)
    if running("database") and not target.exists():
        raise RuntimeError(f"{LAB['database'][0]} is running without its env file; run down first")
    kept = secrets_of(target)
    if not container("database"):
        # The password is fixed at first start, so write the file before the container exists.
        target.parent.mkdir(parents=True, exist_ok=True)
        write(target, kept, {})
        name = LAB["database"][0]
        # The image reads the password from the command environment, never from the command line.
        docker(
            "run", "--detach", "--rm", "--name", name, "--label", LABEL,
            "-e", "POSTGRES_PASSWORD", "-e", "POSTGRES_DB=" + DATABASE, "-p", "127.0.0.1::5432", "postgres:16-alpine",
            env=dict(os.environ, POSTGRES_PASSWORD=kept["POSTGRES_PASSWORD"]),
        )
        for _ in range(60):
            if docker("exec", name, "pg_isready", "-h", "127.0.0.1", "-U", "postgres", check=False).returncode == 0:
                break
            if container("database") is None:
                raise RuntimeError(f"{name} exited during startup and removed itself; check Docker and the image")
            time.sleep(1)
        else:
            raise RuntimeError(f"{name} did not become ready; run down and inspect Docker")
    published = port("database")
    address = {
        "PG_PORT": published,
        "AMC_MIGRATION_DSN": f"postgresql://postgres:{kept['POSTGRES_PASSWORD']}@127.0.0.1:{published}/{DATABASE}",
        "DATABASE_URL": f"postgresql+psycopg://amc_runtime:{kept['AMC_RUNTIME_PASSWORD']}@127.0.0.1:{published}/{DATABASE}",
    }
    write(target, kept, address)
    try:
        with psycopg.connect(address["AMC_MIGRATION_DSN"], connect_timeout=5) as conn:
            found = conn.execute("select 1 from pg_database where datname = %s", (DATABASE,)).fetchone()
    except psycopg.OperationalError as exc:
        raise RuntimeError(f"{LAB['database'][0]} keeps an earlier password; run reset to start an empty one ({type(exc).__name__})") from exc
    if not found:
        raise RuntimeError(f"The container has no database {DATABASE}; run reset")
    print(f"PostgreSQL ready on 127.0.0.1:{published}, database {DATABASE}")
    print("For the test arm:  set -a; . '<env file>'; set +a; export AMC_TEST_PG=1 PYTHONPATH=.")


def migrate(path, publish):
    target = env_file(path)
    if not (target.exists() and running("database")):
        raise RuntimeError("Start the lab first: up --env-file <file>")
    environment = dict(os.environ, **read(target))
    for release in ("", *RELEASES, *publish):
        command = [sys.executable, "migrations/apply.py"] + (["--publish-registry", release] if release else [])
        print(">", " ".join(command[1:]))
        subprocess.run(command, cwd=ROOT, env=environment, check=True)
    print("Migrations and releases are current.")


def model_service():
    """Image and arguments compose.yaml pins for the local model, read without a YAML dependency."""
    lines = (ROOT / "compose.yaml").read_text(encoding="utf-8").splitlines()
    block = lines[lines.index("  model:") + 1:]
    end = next((n for n, line in enumerate(block) if line.strip() and not line.startswith(" " * 4)), len(block))
    image = next(line.strip().removeprefix("image:") for line in block[:end] if line.strip().startswith("image:"))
    command = next(line for line in block[:end] if line.strip().startswith("command:"))
    return image.strip(), re.findall(r'"([^"]*)"', command)


def model_up(path):
    target = env_file(path)
    if not target.exists():
        raise RuntimeError("Start the lab first: up --env-file <file>")
    subprocess.run([sys.executable, "scripts/fetch_workforce_model.py"], cwd=ROOT, check=True)
    image, command = model_service()
    name = LAB["model"][0]
    if not container("model"):
        docker(
            "run", "--detach", "--rm", "--name", name, "--label", LABEL, "-p", "127.0.0.1::8080",
            "--volume", f"{ROOT / 'models'}:/models:ro", image, *command,
        )
    published = port("model")
    for _ in range(120):
        if container("model") is None:
            raise RuntimeError(f"{name} exited during startup and removed itself; check Docker and the weights")
        try:
            urlopen(f"http://127.0.0.1:{published}/health", timeout=2).close()
            break
        except OSError:
            time.sleep(1)
    else:
        raise RuntimeError(f"{name} did not become healthy; run model-down and inspect Docker")
    write(target, secrets_of(target), {key: value for key, value in read(target).items() if key in ADDRESS})
    print(f"Local model ready on 127.0.0.1:{published}; {MODEL_URL} is in the env file")


def stop(kind):
    name = LAB[kind][0]
    if container(kind):
        docker("stop", name)
        print(f"{name} stopped and removed")
    else:
        print(f"{name} is not running")


def status():
    for kind, (name, _) in LAB.items():
        state = container(kind)
        if state:
            published = docker("port", name, LAB[kind][1], check=False).stdout.strip() or "no published port"
            print(f"{name}: {'running' if state['State']['Running'] else state['State']['Status']} | {published} | image {state['Config']['Image'][:72]}")
        else:
            print(f"{name}: absent")


def run_lock(path):
    return env_file(path).with_name("RUN.lock")


def lock_age(lock):
    """Whole minutes since the lock file was written, never below zero: Windows may stamp a fresh file a few milliseconds ahead
    of the process clock, and a lock taken a moment ago must not read as one written in the future."""
    return max(0, int((time.time() - lock.stat().st_mtime) // 60))


def run_begin(path, item):
    """Take the run lock beside the env file so two runs never edit one tree. An existing lock is never replaced."""
    lock = run_lock(path)
    lock.parent.mkdir(parents=True, exist_ok=True)
    note = f"item={item}\nstarted={time.strftime('%Y-%m-%dT%H:%M:%S')}\ntoken={secrets.token_hex(8)}\n"
    try:
        with lock.open("x", encoding="utf-8") as out:
            out.write(note)
    except FileExistsError:
        held = read(lock)
        age = lock_age(lock)
        state = "BUSY" if age < STALE_SECONDS // 60 else "STALE"
        print(f"{state}: {held.get('item')} started {held.get('started')}, {age} minutes old; leave the tree alone")
        if state == "STALE":
            print("The lock was left in place. Only a person who confirmed that the earlier run has ended may run run-revoke.")
        return 3, ""
    return 0, read(lock)["token"]


def run_end(path, token):
    """Release the lock only while it is still the one this run took."""
    lock = run_lock(path)
    held = read(lock) if lock.exists() else None
    if not held:
        print("There is no run lock to release")
        return 1
    if not token or held.get("token") != token:
        print("The run lock belongs to another run or was replaced; it is left in place")
        return 1
    lock.unlink()
    print("run lock released")
    return 0


def run_revoke(path):
    """For a person who confirmed the earlier run has ended. An automated run never calls this."""
    lock = run_lock(path)
    held = read(lock) if lock.exists() else None
    if not held:
        print("There is no run lock to revoke")
        return 1
    lock.unlink()
    print(f"revoked the lock of {held.get('item')} started {held.get('started')}")
    return 0


def processes():
    """Python processes running this repository's tooling. A read-only hint, not proof that a run is active."""
    query = (
        # Windows PowerShell writes legacy code pages unless asked; UTF-8 keeps every command line readable.
        "[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
        "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
        f"Where-Object {{ $_.CommandLine -like '*{ROOT.parent.name}*' -or $_.CommandLine -match 'pytest|uvicorn|migrations[\\\\/]apply.py' }} | "
        "ForEach-Object { '{0} {1}' -f $_.ProcessId, $_.CommandLine }"
    )
    try:
        found = subprocess.run(["powershell", "-NoProfile", "-Command", query], capture_output=True)
    except OSError:
        return ""
    # Bytes, decoded here: a text pipe would use the interpreter's default encoding and can fail to read at all.
    return found.stdout.decode("utf-8", "replace").strip() if found.returncode == 0 else ""


def run_status(path):
    lock = run_lock(path)
    if lock.exists():
        held = read(lock)
        print(f"run lock: item={held.get('item')} started={held.get('started')} age={lock_age(lock)} minutes")
    else:
        print("run lock: none")
    for line in processes().splitlines():
        print("python process:", line[:240])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("up", "migrate", "model-up", "reset", "run-begin", "run-end", "run-status", "run-revoke"):
        commands.add_parser(name, help=argparse.SUPPRESS).add_argument("--env-file", required=True)
    commands.choices["migrate"].add_argument("--publish", action="append", default=[], help="publish one more release, as a repository path")
    commands.choices["run-begin"].add_argument("--item", required=True, help="work item this run takes")
    commands.choices["run-end"].add_argument("--token", required=True, help="the token run-begin printed for this run")
    for name in ("status", "down", "model-down"):
        commands.add_parser(name, help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        if args.command == "up":
            up(args.env_file)
        elif args.command == "migrate":
            migrate(args.env_file, args.publish)
        elif args.command == "model-up":
            model_up(args.env_file)
        elif args.command == "reset":
            stop("model")
            stop("database")
            up(args.env_file)
        elif args.command == "down":
            stop("model")
            stop("database")
        elif args.command == "model-down":
            stop("model")
        elif args.command == "run-begin":
            code, token = run_begin(args.env_file, args.item)
            if token:
                print("token=" + token)
            return code
        elif args.command == "run-end":
            return run_end(args.env_file, args.token)
        elif args.command == "run-status":
            run_status(args.env_file)
        elif args.command == "run-revoke":
            return run_revoke(args.env_file)
        else:
            status()
    except (RuntimeError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        detail = str(exc) if isinstance(exc, (RuntimeError, ValueError, OSError)) else f"Command failed: {' '.join(exc.cmd)}\n{exc.stderr}"
        print(detail, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
