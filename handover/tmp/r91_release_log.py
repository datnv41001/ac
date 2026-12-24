"""Run 91: the release log is the receipt of this run (the last slice of the evidence receipt file, from its title line to the
end) followed by what run_release.py printed. Never reads or prints the token.
Usage: r91_release_log.py <W> <run> <raw log name> <out log name>"""
import re
import sys
from pathlib import Path

W, run, raw, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
receipt = (W / "evidence" / "AD-57" / "close-receipt.txt").read_text(encoding="utf-8")
marks = [m.start() for m in re.finditer(rf"(?m)^=== Lượt {run}: ", receipt)]
assert marks, "no receipt of this run"
slice_ = receipt[marks[-1]:].rstrip("\n") + "\n"
printed = (W / "logs" / raw).read_text(encoding="utf-8", errors="replace").strip("\n") + "\n"
assert not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", slice_ + printed), "token in the release log"
(W / "logs" / out).write_text(slice_ + printed, encoding="utf-8")
(W / "evidence" / "AD-57" / f"close-receipt-{run}.txt").write_text(slice_, encoding="utf-8")
print(f"release log written: {out} | receipt lines {len(slice_.splitlines())} | printed lines {len(printed.splitlines())}")
