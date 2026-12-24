"""One-off patches of the closing helpers for run 18: more allowed number shapes; the guard accepts the decision packages file."""
import sys
from pathlib import Path

tmp = Path(sys.argv[1])


def patch(name, pairs):
    path = tmp / name
    text = open(path, encoding="utf-8", newline="").read()
    for old, new in pairs:
        assert text.count(old) == 1, (name, old[:60], text.count(old))
        text = text.replace(old, new)
    open(path, "w", encoding="utf-8", newline="").write(text)
    print("patched", name)


patch("run_close.py", [('r"rà \\d+", r"review \\d+", r"\\| \\d+\\. "]',
                       'r"rà \\d+", r"review \\d+", r"\\| \\d+\\. ", r"Apache-\\d+\\.\\d+", r"\\b(?:Haiku|Sonnet|Opus) \\d\\.\\d\\b", r"\\bRTX A?\\d{4}\\b"]')])
patch("run_guard.py", [('LESSONS = "docs/AMC-AUTO-DEV-LESSONS.md"  # the lessons file may be new or changed since run 17',
                        'LESSONS = "docs/AMC-AUTO-DEV-LESSONS.md"  # the lessons file may be new or changed since run 17\nPACKAGES = "docs/AMC-DECISION-PACKAGES.md"  # owner decision packages get their numbers since run 18 (AD-36)'),
                       ("assert sorted(changed) in (sorted([LEDGER, ARCHIVE]), sorted([LEDGER, ARCHIVE, LESSONS])), changed",
                        "assert sorted(changed) in (sorted([LEDGER, ARCHIVE]), sorted([LEDGER, ARCHIVE, LESSONS]), sorted([LEDGER, ARCHIVE, PACKAGES])), changed")])
