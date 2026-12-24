"""Run 106: slice the part of the close receipt that belongs to this run (its release text heading), compare it with the release
log, and write close-receipt-106.txt. Usage: r106_receipt.py <W>"""
import sys
from pathlib import Path

W = Path(sys.argv[1])
E = W / "evidence" / "AD-60"
rec = (E / "close-receipt.txt").read_text(encoding="utf-8")
rel = (W / "logs" / "AD-60m-release.log").read_text(encoding="utf-8")
heading = next(line for line in rel.split("\n") if line.startswith("=== "))  # the first heading of the log is this run
heads = [line for line in rec.split("\n") if line.startswith("=== ")]
assert heads.count(heading) == 1, heads
i = rec.index(heading)
out = rec[i:].rstrip() + "\n"
assert out.strip() == rel.strip(), (len(out), len(rel))
(E / "close-receipt-106.txt").write_text(out, encoding="utf-8")
print(f"run 106 receipt sliced at char {i} of {len(rec)}; {len(heads)} heading(s) in the receipt file; equals release log; {out.count(chr(10))} lines")
