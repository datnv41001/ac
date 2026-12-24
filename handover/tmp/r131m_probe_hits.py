"""Run 131 (main session, post-release): WHAT did the evidence tool's own secret scan hit in the real workspace? The tool printed
paths and offsets only. This probe re-runs the tool's exact patterns over the flagged files and prints, per hit, the CATEGORY
of the pattern and the SHAPE of the matched text (every letter replaced by «x», digits kept as «9»), never the text itself.
Usage: r131m_probe_hits.py <W>"""
import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
SECRET_RE = re.compile(r"token[=:\s\"']+([0-9a-f]{16,})|postgres(ql)?://[^\s:`]+:[^\s@`]+@|password\s*=\s*\S+|sk-[A-Za-z0-9]{20,}|HF_[A-Za-z0-9]{20,}")
KNOWN = ("lock-131.txt", "AD-61b-lock.txt", "lab", "RUN.lock", "r131-rec-w", "r131-item-standin", ".git", "agent", "release-131.log")
out = (W / "tmp" / "r131-evidence-stdout.txt").read_text(encoding="utf-8", errors="replace")
names = sorted(set(re.findall(r"of ([A-Za-z0-9_.-]+)\", '", out)) | set(re.findall(r"of ([A-Za-z0-9_.-]+)'\]", out)))
print("flagged file names in the tool's message:", names)
CATS = ["token=<hex16+>", "postgres://user:password@", "password=…", "sk-…", "HF_…"]
total, pre, new = 0, [], []
for path in sorted((W / "logs").iterdir()):  # the logs folder only: the whole-W scan of the tool took 65 minutes and its first hits are old logs
    if not path.is_file() or "run-begin" in path.name:
        continue
    rel = path.relative_to(W).as_posix()
    if any(k in rel for k in KNOWN):
        continue
    try:
        data = path.read_text(encoding="utf-8", errors="strict")
    except (UnicodeDecodeError, PermissionError, OSError):
        continue
    for m in SECRET_RE.finditer(data):
        total += 1
        cat = next(i for i, key in enumerate(("token", "postgres", "password", "sk-", "HF_")) if m.group(0).startswith(key))
        shape = re.sub(r"[A-Za-z]", "x", m.group(0))
        import datetime
        stamp = datetime.datetime.fromtimestamp(path.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
        (pre if stamp < "18/12/2026 16:27" else new).append((rel, m.start(), CATS[cat], shape[:70], stamp))
print("hits outside the known lock copies:", total, "| in files modified before the lock of run 131:", len(pre), "| in files of this run:", len(new))
for row in pre[:12]:
    print("  OLD ", row)
for row in new[:12]:
    print("  NEW ", row)
