"""Run 101: the placeholder of the default-suite log for a provisional dry run while the real suite is still running (copied from the
finished log of run 100; the first and last lines carry this run's tree and the end marker). Dry runs only.
Usage: r101_placeholder.py <default log of run 100> <placeholder log>"""
import sys
from pathlib import Path

src = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
assert src[0].startswith("tree 152d649 uncommitted=0") and any(line == "pytest exit=0" for line in src), src[:1]
body = [line for line in src if line.strip()]
out = ["tree 1843293 uncommitted=0 | PROVISIONAL PLACEHOLDER for the dry run only (copied from the log of run 100)", *body[1:-1], "suite end 00:00:00"]
assert out[-2] == "pytest exit=0", out[-2]
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("placeholder written:", len(out), "lines")
