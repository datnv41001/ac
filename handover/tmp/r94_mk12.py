"""Run 94: build $W/tmp/r94_spotcheck.py from the head of r93_spotcheck.py (loading and helpers) and the checks of r94_checks_tail.py."""
from pathlib import Path

T = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/tmp")
src = (T / "r93_spotcheck.py").read_text(encoding="utf-8")
marker = 'check("facts file: run 93'
head, sep, _ = src.partition(marker)
assert sep, "marker missing"
for old, new in (
    ('"""Run 93, read-only: spot check committed records (code of AD-60 part one) against closing-facts-93.json, labels-93.txt,',
     '"""Run 94, read-only: spot check committed records (code of AD-60 part two) against closing-facts-94.json, labels-94.txt,'),
    ("Usage: r93_spotcheck.py", "Usage: r94_spotcheck.py"),
    ("closing-facts-93.json", "closing-facts-94.json"),
    ("labels-93.txt", "labels-94.txt"),
    ('D, CC, FP, FP1, FPB = F["default"], F["code_counts"], F["fingerprint"], F["fingerprint_first"], F["fingerprint_before"]',
     'D, CC, FP, FPB = F["default"], F["code_counts"], F["fingerprint"], F["fingerprint_before"]'),
):
    assert head.count(old) == 1, (old, head.count(old))
    head = head.replace(old, new)
text = head + (T / "r94_checks_tail.py").read_text(encoding="utf-8")
compile(text, "r94_spotcheck.py", "exec")
(T / "r94_spotcheck.py").write_text(text, encoding="utf-8")
print("r94_spotcheck.py built; lines:", text.count("\n"))
