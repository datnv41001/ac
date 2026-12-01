"""Recompute the original deterministic comparator in an isolated Python process."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("frozen_d3", type=Path, help="unmodified D3 archive with LF git blob bytes")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(args.frozen_d3.resolve()), str(root / "engineering/mi04-live")]
    from study import corpus, assemble

    docs = root / "docs/evaluation/mi04-d32"
    evidence = (docs / "MI04-D31-FINAL-EVIDENCE.zip").read_bytes()
    assert hashlib.sha256(evidence).hexdigest() == "505a07250eaeeb8a6bcdd813504680a543ae1c8c5469145d73e139b21292df46"
    pins = {}
    with zipfile.ZipFile(io.BytesIO(evidence)) as outer, zipfile.ZipFile(io.BytesIO(outer.read("review/ASSEMBLED-SCORING.zip"))) as sealed:
        for record in corpus(args.frozen_d3):
            case = record["case"]
            computed = assemble(record)
            assert computed == json.loads(sealed.read(case + "/deterministic-baseline.json"))
            pins[case] = dict(
                brief_digest=record["output"]["brief_digest"],
                decision=computed["decision"],
                baseline_member_sha256=hashlib.sha256(sealed.read(case + "/deterministic-baseline.json")).hexdigest(),
            )
    assert len(pins) == 8
    with args.output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(pins, f, sort_keys=True, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
