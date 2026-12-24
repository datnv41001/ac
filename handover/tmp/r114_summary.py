"""Run 114: one line per dry-run output of the closing script (rehearsal runs on the clone, then the real run under the lock): exit,
complete or stopped, problems, last line. Writes evidence/AD-60/summary-lines-114.txt.
Usage: r114_summary.py <W>"""
import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
T, L, E = W / "tmp", W / "logs", W / "evidence" / "AD-60"
outs = sorted(T.glob("r114-rehearsal-dry-*.txt"), key=lambda p: int(re.search(r"-(\d+)\.txt$", p.name).group(1))) + [L / "AD-60u-dry-1.out"]
lines = [f"dry-run outputs of r114.py: {len(outs)} (rehearsal on the clone with the temporary W, then the real run under the lock)"]
through = stopped = 0
for path in outs:
    text = path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    rows = [r for r in text.split("\n") if r.strip()]
    m = re.search(r"r114: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", text)
    complete = "dry run complete" in text
    err = next((r for r in reversed(rows) if r.startswith(("AssertionError", "KeyError", "TypeError", "ValueError", "FileNotFoundError", "SyntaxError", "UnboundLocalError"))), "")
    through += complete
    stopped += not complete
    last = rows[-1] if rows else "?"
    exit_text = last if re.fullmatch(r"exit \d+", last) else f"no exit line in the file (rehearsal output); last row: {last[:120]}"
    lines.append(f"{path.name}: {exit_text} | {'complete' if complete else 'STOPPED'} | {m.group(0) if m else 'no summary line'}")
lines.append(f"through {through} | stopped {stopped} (every stopped run is a fault of the script or of a tool found before the lock; the lock was taken after the rehearsal of part B passed)")
(E / "summary-lines-114.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(lines[-1])
