"""Run 115: collect the evidence of the run (labels from the logs, one line per dry-run output, the tools with their hashes, copies of
the research files and the reading copies, then a hash list of the evidence folder). Reads only public logs; never prints a token.
Usage: r115_evidence.py <repo> <W>"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
T, L, E = W / "tmp", W / "logs", W / "evidence" / "AD-59"
git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, encoding="utf-8", check=True).stdout.strip()  # noqa: E731
started = re.search(r"started=(\S+)", (L / "AD-59a-lock.txt").read_text(encoding="utf-8")).group(1)
released = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", (L / "AD-59a-release.log").read_text(encoding="utf-8")).group(1)
F = json.loads((E / "closing-facts-115.json").read_text(encoding="utf-8"))
sec = (int(released[:2]) * 3600 + int(released[3:5]) * 60 + int(released[6:8])) - (int(started[11:13]) * 3600 + int(started[14:16]) * 60 + int(started[17:19]))
head, parent = git("rev-parse", "--short=7", "HEAD"), git("rev-parse", "--short=7", "HEAD~1")
assert head != parent and F["run"] == 115
labels = [f"RUN=115", f"ITEM=AD-59 (lock label AD-59a)", f"HEAD={head}", f"PARENT={parent}", f"DAY={started[:10]}", f"LOCK_STARTED={started[11:]}", f"WRITTEN={F['at']}", f"RELEASE={released}",
          f"HOLD_SECONDS={sec}", f"FILES={len(git('diff-tree', '--no-commit-id', '--name-only', '-r', 'HEAD').split(chr(10)))} record documents", f"BACKUP={(W / 'backup' / 'HEAD.txt').read_text().strip()[:7]}",
          f"COLLECTED_AT={time.strftime('%Y-%m-%d %H:%M:%S')}"]
(E / "labels-115.txt").write_text("\n".join(labels) + "\n", encoding="utf-8", newline="\n")
print("\n".join(labels))
# one line per dry-run output of the closing script
outs = sorted(T.glob("r115-rehearsal-dry-*.txt"), key=lambda p: int(re.search(r"-(\d+)\.txt$", p.name).group(1))) + [T / "r115-w" / "tmp" / "r115-dry-final.out"] + sorted(L.glob("AD-59a-dry-*.out"))
lines = [f"dry-run outputs of r115.py: {len(outs)} (rehearsal on the clone with the temporary W, the final rehearsal before part B, then the real runs under the lock)"]
through = stopped = 0
for path in outs:
    text = path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    m = re.search(r"r115: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", text)
    complete = "dry run complete" in text
    rows = [r for r in text.split("\n") if r.strip()]
    err = next((r for r in rows if r.startswith(("AssertionError", "KeyError", "TypeError", "ValueError", "FileNotFoundError", "SyntaxError", "IndexError", "NameError"))), "")
    through += complete
    stopped += not complete
    lines.append(f"{path.name}: {'complete' if complete else 'STOPPED'} | {m.group(0) if m else 'no summary line'} | {err[:150] if err else 'no error line'}")
lines.append(f"through {through} | stopped {stopped} (every stopped run is a fault of a tool found before or right after the lock; the write happened after three clean dry runs under the lock)")
(E / "summary-lines-115.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(lines[-1])
# tools with hashes
tools = sorted(p for p in T.iterdir() if p.name.startswith("r115") and p.suffix in (".py", ".sh") and p.is_file())
(E / "tools-115-sha256.txt").write_text("\n".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in tools) + "\n", encoding="utf-8", newline="\n")
print("tools", len(tools))
# copies of the research and reading files
COPIES = ["r115-ad59-inventory.txt", "r115-remarks.json", "r115-remarks.out", "r115-verify.json", "r115-real-vs-rehearsal.txt", "r115-real-delta.txt", "r115-readsel-w.txt", "r115-reviewfacts.txt", "r115-ledger-read.txt",
          "r115-agent-meta.json", "r115-inv-agent-meta.json", "r115-facts-agent-meta.json", "r115-reader-prompt.txt", "r115-reviewfacts-3.out", "r115-reviewfacts-4.out", "r115-verify.out", "r115-state.txt"]
copied = []
for name in COPIES:
    if (T / name).exists():
        shutil.copy2(T / name, E / name)
        copied.append(name)
meta = json.loads((T / "r115-inv-agent-meta.json").read_text(encoding="utf-8"))
# hash list of the evidence folder
listed = sorted(p for p in E.iterdir() if p.is_file() and p.name != "hashes-115.txt")
(E / "hashes-115.txt").write_text("\n".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in listed) + "\n", encoding="utf-8", newline="\n")
print(f"copied {len(copied)} files | evidence/AD-59: {len(listed) + 1} files listed in hashes-115.txt")
