"""Run 133 (main session, read-only): list the lines of the GENERATED tools that still carry an anchor of run 132 and must be
looked at before the tool is used: commit hashes, floor numbers, clock times, words of part two, counts of tests/rows/files,
the names of the test file and of the mutants, scratch copies. One block per file; every line cut to 260 characters.
Usage: r133m_probe_anchors.py [file name parts ...]      (no argument: every r133* tool)"""
import re
import sys
from pathlib import Path

T = Path(__file__).resolve().parent
PICK = re.compile(r"\b[0-9a-f]{7}\b|\b(?:1325|1329|801|803|524|526|1345|811|534)\b|\b\d\d:\d\d\b|part two|phần hai|phần ba|phần bốn|part three|"
                  r"two new|hai |HAI |TWO NEW|-eq 2\b|== 2\b|audit_read|policy|scratch|test_support_desk|hygiene|amc_test_r13|"
                  r"86e4a90|e66727c|\b132\b|\b131\b")
NAMES = re.compile(r"r13[23]m?|q13[23]|R13[23]|AD-61[cd]|labels-13[23]|agent-13[23]|-13[23]\.|run 13[23]|lượt 13[23]|Run 13[23]|of run 13[23]|run-13[23]|"
                   r"AD-61[cd]-|13[23]/12/2026|18/12/2026|17/12/2026|13[23]_")
parts = sys.argv[1:]
files = sorted(p for p in T.iterdir() if p.is_file() and p.name.startswith("r133") and p.suffix in (".py", ".sh")
               and (not parts or any(x in p.name for x in parts)))
for p in files:
    hits = []
    for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").split("\n"), 1):
        rest = NAMES.sub("", line)
        if PICK.search(rest):
            hits.append((n, line))
    print(f"===== {p.name}: {len(hits)} lines to look at")
    for n, line in hits:
        print(f"{n}: {line.strip()[:260]}")
