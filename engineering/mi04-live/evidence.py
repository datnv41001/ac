"""Initialize, observe and seal the eight-slot public synthetic study."""

import base64
from contextlib import closing
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import time
import zipfile


def save(path, data):
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def initialize(out):
    out.mkdir(parents=True, exist_ok=False)
    save(
        out / "matrix.json",
        {
            f"SC{i:02}": {"state": "NOT_RUN", "validator": {"status": "NOT_RUN"}, "strategy": None, "latency_ms": None, "finish_reason": None, "usage": None}
            for i in range(1, 9)
        },
    )
    save(out / "run.json", {k: os.environ[k] for k in ("GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "RUNNER_OS", "RUNNER_ARCH")})


def sample(out):
    mem = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
    cpu = Path("/proc/stat").read_text().splitlines()[0].split()[1:9]
    rss = None
    try:
        pid = int((out.parent / "engine.pid").read_text())
        status = Path(f"/proc/{pid}/status").read_text().splitlines()
        rss = next((int(line.split()[1]) for line in status if line.startswith("VmRSS:")), None)
    except (FileNotFoundError, ProcessLookupError, ValueError):
        pass  # Engine startup and retirement are outside individual calls.
    return dict(
        monotonic=time.monotonic(),
        utc=time.time(),
        cpu_ticks=list(map(int, cpu)),
        available_kib=int(mem["MemAvailable"].split()[0]),
        disk_free=shutil.disk_usage(out).free,
        engine_rss_kib=rss,
    )


def reconcile(out):
    """Audit the durable study ledger read-only, including abrupt exits before JSON export."""
    matrix = json.loads((out / "matrix.json").read_bytes())
    rows = {}
    path = out / "usage.sqlite"
    if path.is_file():
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='charges'").fetchone():
                rows = {r[0]: r[1:] for r in db.execute("SELECT slot, request_digest,state,input_tokens,output_tokens,microusd FROM charges ORDER BY slot")}
    checks = {}
    for key, slot in matrix.items():
        row = rows.get(key)
        check = {"state": slot["state"], "ledger": "NO_ENTRY" if row is None else row[1], "matches_raw": None}
        if row and row[1] == "SETTLED":
            try:
                data = json.loads((out / (key + ".raw")).read_bytes())
                check["matches_raw"] = (data["usage"]["prompt_tokens"], data["usage"]["completion_tokens"], 0) == tuple(row[2:]) and row[0] == slot[
                    "request_digest"
                ]
            except (KeyError, ValueError, OSError):
                check["matches_raw"] = False
        checks[key] = check
    save(
        out / "accounting.json",
        {
            "scope": "single synthetic study; product ledger entries 0",
            "slots": checks,
            "ledger_rows": rows,
            "settled": sum(v["ledger"] == "SETTLED" for v in checks.values()),
            "unresolved": [k for k, v in checks.items() if v["ledger"] == "HELD" or v["matches_raw"] is False or v["state"] == "ISSUED"],
        },
    )


def seal(out):
    reconcile(out)
    paths = [
        p
        for p in sorted(out.iterdir())
        if p.is_file()
        and p.name != "usage.sqlite"
        and (
            p.name
            in {
                "matrix.json",
                "run.json",
                "context.json",
                "engine.txt",
                "candidate.txt",
                "resources.jsonl",
                "cleanup.json",
                "study-ledger.json",
                "accounting.json",
                "model.sha256",
                "engine-state.json",
                "client-state.json",
            }
            or p.name in {f"SC{i:02}.{tail}" for i in range(1, 9) for tail in ("raw", "http.json", "request.json")}
        )
    ]
    checks = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as z:
        for p in paths:
            z.write(p, p.name)
        z.writestr("MANIFEST.json", json.dumps(checks, sort_keys=True))
    payload = data.getvalue()
    print("MI04_ZIP_SHA256", hashlib.sha256(payload).hexdigest())
    coded = base64.b64encode(payload).decode()
    for i in range(0, len(coded), 2048):
        print("MI04_ZIP_PART", i // 2048, coded[i : i + 2048])


def recover(log, archive):
    parts = {}
    hashes = set()
    for line in log.read_text(encoding="utf-8-sig").splitlines():
        if "MI04_ZIP_PART " in line:
            fields = line.split("MI04_ZIP_PART ", 1)[1].split()
            if len(fields) == 2 and fields[0].isdigit():
                index = int(fields[0])
                if index in parts:
                    raise ValueError("duplicate_log_chunk")
                parts[index] = fields[1]
        if "MI04_ZIP_SHA256 " in line:
            hashes.add(line.split("MI04_ZIP_SHA256 ", 1)[1].strip())
    if set(parts) != set(range(len(parts))) or not parts:
        raise ValueError("missing_chunks")
    raw = base64.b64decode("".join(parts[i] for i in range(len(parts))), validate=True)
    if hashes != {hashlib.sha256(raw).hexdigest()}:
        raise ValueError("archive_digest")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        manifest = json.loads(z.read("MANIFEST.json"))
        if set(z.namelist()) != set(manifest) | {"MANIFEST.json"} or any(hashlib.sha256(z.read(k)).hexdigest() != v for k, v in manifest.items()):
            raise ValueError("member_digest")
    with archive.open("xb") as f:
        f.write(raw)


if __name__ == "__main__":
    action, target = sys.argv[1], Path(sys.argv[2])
    if action == "init":
        initialize(target)
    elif action == "observe":
        with (target / "resources.jsonl").open("a", buffering=1) as f:
            while True:
                print(json.dumps(sample(target)), file=f)
                time.sleep(2)
    elif action == "seal":
        seal(target)
    elif action == "recover":
        recover(target, Path(sys.argv[3]))
    else:
        raise ValueError("unknown_action")
