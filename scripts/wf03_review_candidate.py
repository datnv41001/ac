"""Generate or verify the four deterministic Sprint 01 regression outputs offline."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.wf03_decision_candidate import from_locked_archive, verify_archive_copy  # noqa: E402

CASES = ("tile", "delivery", "counter", "check")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--output", type=Path)
    group.add_argument("--check", type=Path)
    args = parser.parse_args()
    if args.check:
        rows = json.loads(args.check.read_bytes())
        if not isinstance(rows, list) or len(rows) != len(CASES):
            parser.error("Expected four source-bound review artifacts")
        for case_id, row in zip(CASES, rows, strict=True):
            verify_archive_copy(case_id, row)
        print("Verified 4/4 source-bound deterministic compositions")
        return
    rows = [from_locked_archive(case_id) for case_id in CASES]
    rendered = json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_bytes(rendered.encode("utf-8"))
    else:
        sys.stdout.buffer.write(rendered.encode("utf-8"))


if __name__ == "__main__":
    main()
