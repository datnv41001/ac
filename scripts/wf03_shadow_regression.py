"""Print the four open developer regressions. These packets cannot enter the holdout."""

import json
from pathlib import Path

from scripts.wf03_decision_candidate import from_locked_archive
from scripts.wf03_shadow import fingerprint, research, study_card


CODING = {
    "tile": ("omit an allowance", "missing_input", "decision_owner"),
    "delivery": ("requested arrival before noon", "unconfirmed_request", "decision_owner"),
    "counter": ("switching label formats during a shift", "operation_change", "technical_check"),
    "check": ("a damaged label could be included", "test_condition", "technical_check"),
}


def archived(case):
    sheet = from_locked_archive(case)
    claims = {c["handle"]: c for c in sheet["claims"]}
    focus, signal, boundary = CODING[case]
    card = study_card(sheet, "S2", focus, signal, "S1", claims["S1"]["qualifiers"][0], boundary)
    return {"case": case, "packet": sheet["input"], "claims": sheet["claims"], "measurement": sheet["measurement"],
            "developer_coding": card, "coding_sha256": fingerprint(card), "sprint01_question": sheet["research"]["discriminating_question"],
            "candidate": research(sheet, card, fingerprint(card))}


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    rows = [archived(case) for case in CODING]
    if args.check:
        if json.loads(args.check.read_bytes()) != rows:
            parser.error("Stored output differs from the four frozen developer regressions")
        print("4/4 developer regressions reproduced")
    else:
        sys.stdout.buffer.write((json.dumps(rows, ensure_ascii=False, indent=2) + "\n").encode())
