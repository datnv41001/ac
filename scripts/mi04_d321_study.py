"""Export a local, labeled regression evidence set. No model, DB or network calls."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re

from scripts import mi04_d32 as base
from scripts import mi04_d32_study as frozen
from scripts import mi04_d321 as lab

REGRESSION = "33e22c634da5afb754e782b2db95e116fad5dd904b23126b55abd2befbd81c1f"


def contract():
    return {
        "version": lab.VERSION,
        "input": frozen.BlindCase.model_json_schema(),
        "output": lab.Result.model_json_schema(),
        "denied": {"status": "DENIED", "output": None},
        "invalid": {"status": "NOT_RUN", "output": None},
        "span_offsets": "half-open Unicode code points of original source field",
    }


def evaluate(data):
    token = frozen.hash_bytes(data)
    try:
        case = frozen.BlindCase.model_validate_json(data)
        s = case.snapshot.model_dump()
        pin = base.fingerprint(s)
        read = base.pinned_reader(lambda: s, s["scope"], pin)
        ticket, _ = base.issue(read)
        current = base.pinned_reader(lambda: s if case.allow_receipt else None, s["scope"], pin)
        result = lab.receive(current, ticket, case.proposal)
        return dict(status=result["status"], output=result, case_receipt=token)
    except base.AccessDenied:
        return dict(status="DENIED", output=None, case_receipt=token)
    except ValueError as error:
        return dict(status="NOT_RUN", output=None, case_receipt=token, error=type(error).__name__)


def study(archive, folder):
    files = frozen.checked_zip(archive.read_bytes(), REGRESSION)
    if len(files) != 32 or any(not re.fullmatch(r"cases/[A-Za-z0-9_-]+\.json", n) for n in files):
        raise ValueError("regression archive membership")
    folder.mkdir(exist_ok=False)
    members = {}

    def record(name, data):
        members[name] = frozen.encode(evaluate(data))

    for name, data in sorted(files.items()):
        record("published32/" + name, data)
    for arm, case, s, q, slot, _ in frozen.archive_cases():
        record(f"SC01-SC08/{arm}/{case}.json", frozen.encode(dict(snapshot=s, proposal=q)))
        trace = json.loads(members[f"SC01-SC08/{arm}/{case}.json"])
        trace["historical_raw_sha256"] = slot["raw_sha256"]
        members[f"SC01-SC08/{arm}/{case}.json"] = frozen.encode(trace)
    for n in ("strategy", "hold", "recovery"):
        sample = json.loads((frozen.EVIDENCE / f"dev-{n}.json").read_bytes())
        record("development/" + n + ".json", frozen.encode(sample["input"]))
    digest = frozen.pack(folder / "TRACES.zip", members)
    counts = {}
    for cohort in ("development", "SC01-SC08", "published32"):
        records = [json.loads(b) for name, b in members.items() if name.startswith(cohort + "/")]
        counts[cohort] = {
            "slots": len(records),
            "statuses": dict(Counter(x["status"] for x in records)),
            "reasons": dict(Counter(x["output"]["semantic_verdict"] for x in records if x["output"])),
        }
    (folder / "COUNTS.json").write_bytes(frozen.encode({"traces_sha256": digest, "cohorts": counts}))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cmd = cli.add_subparsers(dest="cmd", required=True)
    cmd.add_parser("schema").add_argument("path", type=Path)
    run = cmd.add_parser("regression")
    run.add_argument("archive", type=Path)
    run.add_argument("folder", type=Path)
    args = cli.parse_args()
    if args.cmd == "schema":
        with args.path.open("xb") as out:
            out.write(frozen.encode(contract()))
    else:
        study(args.archive, args.folder)
