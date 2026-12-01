"""Initialize, observe and seal the eight-slot public synthetic study."""

import base64
from contextlib import closing
import hashlib
import io
import json
import os
from pathlib import Path
from receipts import APPROVED_REQUESTS, verify
import sqlite3
import sys
from observer import assess, MAX_GAP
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


def coverage(out, matrix):
    try:
        rows = [json.loads(line) for line in (out / "resources.jsonl").read_text().splitlines()]
        if len(rows) < 3:
            return False
        prev = high = None
        for seq, row in enumerate(rows, 1):
            if row["sequence"] != seq or any(row[k] != rows[0][k] for k in ("engine_pid", "engine_generation", "observer_pid")):
                return False
            high = assess(row, prev, high)
            prev = row
        for key, slot in matrix.items():
            if slot["state"] == "NOT_RUN":
                continue
            request = json.loads((out / (key + ".request.json")).read_bytes())
            seq = request["admission_sequence"]
            if not 3 <= seq <= len(rows) or not 0 <= request["sent_mono"] - rows[seq - 1]["monotonic"] <= MAX_GAP:
                return False
            if not request["sent_mono"] <= slot["return_mono"] <= rows[-1]["monotonic"] + MAX_GAP:
                return False
        return True
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return False


def reconcile(out, approved=APPROVED_REQUESTS, arm=None):
    matrix = json.loads((out / "matrix.json").read_bytes())
    if set(matrix) != set(approved):
        raise ValueError("slot_denominator")
    rows = {}
    path = out / "usage.sqlite"
    if path.is_file():
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='charges'").fetchone():
                rows = {
                    r[0]: r[1:]
                    for r in db.execute(
                        "SELECT slot,request_digest,state,input_tokens,output_tokens,microusd,raw_digest,wire_digest,transport_digest FROM charges"
                    )
                }
    unresolved = set(rows) - set(matrix)
    checks = {}
    for key, slot in matrix.items():
        row = rows.get(key)
        state = slot["state"]
        check = {"state": state, "ledger": row[1] if row else "NO_ENTRY", "matches_raw": None}
        raw = out / (key + ".raw")
        if row and row[1] == "SETTLED":
            try:
                expected = approved[key]
                inputs, outputs, finish, raw_hash, wire_hash, http_hash = verify(raw, expected)
                check["matches_raw"] = (
                    row == (expected, "SETTLED", inputs, outputs, 0, raw_hash, wire_hash, http_hash)
                    and slot["request_digest"] == expected
                    and slot["raw_sha256"] == raw_hash
                    and slot["finish_reason"] == finish
                    and slot["usage"] == dict(input_tokens=inputs, output_tokens=outputs, microusd=0)
                )
            except (KeyError, IndexError, TypeError, AttributeError, ValueError, OSError):
                check["matches_raw"] = False
        elif row or state != "NOT_RUN" or any(raw.with_suffix(s).exists() for s in (".raw", ".request.json", ".http.json")):
            unresolved.add(key)
        if check["matches_raw"] is False or (row and state not in {"FAIL", "HOLD", "CONDITIONAL_EDITOR_DRAFT"}):
            unresolved.add(key)
        checks[key] = check
    settled = sum(v["ledger"] == "SETTLED" for v in checks.values())
    stop = (out / "observer-stop.json").exists()
    cleanup = json.loads((out / "cleanup.json").read_bytes()) if (out / "cleanup.json").is_file() else {}
    telemetry = coverage(out, matrix)
    complete = (
        telemetry
        and settled == 8
        and not unresolved
        and not stop
        and cleanup.get("live") == "success"
        and cleanup.get("lab_containers_removed") is True
        and cleanup.get("dependencies_removed") is True
        and set(cleanup.get("removed", {})) == {"prep", "engine", "client"}
        and cleanup.get("weights_removed") is True
    )
    if complete and arm is not None:
        from matched_pins import verify_arm

        complete = verify_arm(out, arm, matrix)
    report = {
        "scope": "synthetic study only",
        "slots": checks,
        "ledger_rows": rows,
        "settled": settled,
        "unresolved": sorted(unresolved),
        "telemetry_coverage": telemetry,
        "execution_verdict": "COMPLETE" if complete else "INCOMPLETE",
        "model_quality_verdict": "PENDING_INDEPENDENT_REVIEW",
    }
    save(out / "accounting.json", report)
    return report


def seal(out, approved=APPROVED_REQUESTS, arm=None):
    try:
        report = reconcile(out, approved, arm)
    except (OSError, ValueError, sqlite3.Error, KeyError, TypeError) as exc:
        # A torn ledger must not prevent delivery of the untouched raw first returns.
        report = {
            "execution_verdict": "INCOMPLETE",
            "model_quality_verdict": "PENDING_INDEPENDENT_REVIEW",
            "audit_error": type(exc).__name__,
            "slots": dict.fromkeys(approved, "NOT_VERIFIABLE"),
        }
        save(out / "accounting.json", report)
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
                "matched-admission.json",
                "engine.txt",
                "candidate.txt",
                "resources.jsonl",
                "cleanup.json",
                "observer-stop.json",
                "observer-stop-last.json",
                "observer-beat-last.json",
                "study-ledger.json",
                "accounting.json",
                "model.sha256",
                "engine-state.json",
                "client-state.json",
                "prep-state.json",
                "client-pin.txt",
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

    return report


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
    elif action == "seal":
        if seal(target)["execution_verdict"] != "COMPLETE":
            sys.exit(1)
    elif action == "matched-seal":
        from matched_pins import REQUESTS

        if seal(target, REQUESTS, os.environ["AMC_MATCHED_ARM"])["execution_verdict"] != "COMPLETE":
            sys.exit(1)
    elif action == "recover":
        recover(target, Path(sys.argv[3]))
    else:
        raise ValueError("unknown_action")
