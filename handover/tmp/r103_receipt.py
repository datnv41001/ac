"""Run 103: the evidence folder of AD-54 is new, so the close receipt holds this run alone: compare it with the release log
(its first `=== ` heading is this run) and write close-receipt-103.txt.
Usage: r103_receipt.py <W>"""
import sys
from pathlib import Path

W = Path(sys.argv[1])
E = W / "evidence" / "AD-54"
rec = (E / "close-receipt.txt").read_text(encoding="utf-8")
rel = (W / "logs" / "AD-54a-release.log").read_text(encoding="utf-8")
heading = next(line for line in rel.split("\n") if line.startswith("=== "))  # the first heading of the log is this run (its title starts with the word Lượt)
heads = [line for line in rec.split("\n") if line.startswith("=== ")]
assert heads.count(heading) == 1, heads
i = rec.index(heading)
out = rec[i:].rstrip() + "\n"
assert out.strip() == rel.strip(), (len(out), len(rel))
(E / "close-receipt-103.txt").write_text(out, encoding="utf-8")
print(f"run 103 receipt: whole receipt at char {i} of {len(rec)}; equals release log; {out.count(chr(10))} lines")
