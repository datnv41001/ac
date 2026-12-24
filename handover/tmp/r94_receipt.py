"""Run 94: slice the part of the close receipt that belongs to run 93 (the release text heading of this run), compare
with the release log, and write close-receipt-93.txt.
Usage: r94_receipt.py <W>"""
import sys
from pathlib import Path

W = Path(sys.argv[1])
E = W / "evidence" / "AD-60"
rec = (E / "close-receipt.txt").read_text(encoding="utf-8")
rel = (W / "logs" / "AD-60c-release.log").read_text(encoding="utf-8")
heading = next(line for line in rel.split("\n") if line.startswith("=== ") and not line.startswith("=== Lượt "))
heads = [line for line in rec.split("\n") if line.startswith("=== ")]
assert heads.count(heading) == 1, heads
i = rec.index(heading)
out = rec[i:].rstrip() + "\n"
assert out.strip() == rel.strip(), (len(out), len(rel))
(E / "close-receipt-94.txt").write_text(out, encoding="utf-8")
print(f"run 94 receipt sliced at char {i} of {len(rec)}; equals release log; {out.count(chr(10))} lines")
