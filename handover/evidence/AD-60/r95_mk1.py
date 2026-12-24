"""Run 95: build $W/tmp/r95_spotcheck.py from the head of r94_spotcheck.py (loading and helpers) and the checks of r95_checks_tail.py."""
from pathlib import Path

T = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/tmp")
src = (T / "r94_spotcheck.py").read_text(encoding="utf-8")
marker = 'check("facts file: run 94'
head, sep, _ = src.partition(marker)
assert sep, "marker missing"
for old, new in (
    ('"""Run 94, read-only: spot check committed records (code of AD-60 part two) against closing-facts-94.json, labels-94.txt,',
     '"""Run 95, read-only: spot check committed records (code of AD-60 part three) against closing-facts-95.json, labels-95.txt,'),
    ("Usage: r94_spotcheck.py", "Usage: r95_spotcheck.py"),
    ("closing-facts-94.json", "closing-facts-95.json"),
    ("labels-94.txt", "labels-95.txt"),
    ("are copied from the strings of r93.py.", "are copied from the strings of r95.py."),
):
    assert head.count(old) == 1, (old, head.count(old))
    head = head.replace(old, new)
left = [(n + 1, line[:150]) for n, line in enumerate(head.split("\n")) if "94" in line or "AD-60c" in line]
print("head lines still naming 94 or AD-60c:", left)
text = head + (T / "r95_checks_tail.py").read_text(encoding="utf-8")
compile(text, "r95_spotcheck.py", "exec")
(T / "r95_spotcheck.py").write_text(text, encoding="utf-8")
print("r95_spotcheck.py built; lines:", text.count("\n"))
