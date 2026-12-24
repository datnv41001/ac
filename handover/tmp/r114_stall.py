"""Run 114: record the stall of this turn by command. The turn stood still between the last tool call before the queued scheduled
prompts arrived (16:0x) and the first command after them (22:11). No lock was held in that time. Writes the two clock readings and
the minutes between them; the repository state is read from Git (read-only).
Usage: r114_stall.py <W>"""
import json
import subprocess
import sys
import time
from pathlib import Path

W = Path(sys.argv[1])
T = W / "tmp"
newest = max((p for p in T.iterdir() if p.name.startswith("r114") and p.is_file() and p.name not in ("r114_stall.py", "r114-stall.json")), key=lambda p: p.stat().st_mtime)
assert time.strftime("%H:%M", time.localtime(newest.stat().st_mtime)) < "21:00", "no file from before the stall found"
before = time.strftime("%H:%M:%S", time.localtime(newest.stat().st_mtime))
now = time.strftime("%H:%M:%S")
secs = lambda s: int(s[:2]) * 3600 + int(s[3:5]) * 60 + int(s[6:])  # noqa: E731
minutes = (secs(now) - secs(before)) // 60
git = lambda *a: subprocess.run(["git", "-C", str(W / "main"), *a], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()  # noqa: E731
state = {"branch": git("rev-parse", "--abbrev-ref", "HEAD"), "head": git("rev-parse", "--short", "HEAD"), "dirty": len(git("status", "--porcelain").splitlines()),
        "lock_present": (W / "lab" / "RUN.lock").exists()}
assert state == {"branch": "main", "head": "70830ea", "dirty": 0, "lock_present": False}, state
doc = {"last_file_before": newest.name, "last_write_before": before, "first_command_after": now, "minutes": minutes, "repo_at_the_return": state,
       "cause": "two queued arrivals of the scheduled prompt reached the turn while it was running; the turn resumed about six hours later; no lock was held in between"}
(T / "r114-stall.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print(json.dumps(doc, ensure_ascii=False))
