"""Run 66, read-only: the order of the lab migrate attempts and the lock append of this run (by file time), and the traceback
of the last migrate attempt with every line that could hold a DSN or a password removed.
Usage: r66_migrate_facts.py <W> <out>"""
import re
import sys
from datetime import datetime
from pathlib import Path

W, out = Path(sys.argv[1]), Path(sys.argv[2])
names = sorted(p for p in (W / "logs").iterdir() if p.name.startswith("AD-07a-lab-migrate") or p.name in ("AD-07a-lock-check-fence.log", "AD-07a-lock-append.log"))
lines = []
for p in sorted(names, key=lambda p: p.stat().st_mtime):
    text = p.read_text(encoding="utf-8", errors="replace")
    lines.append(f"{datetime.fromtimestamp(p.stat().st_mtime).strftime('%H:%M:%S')} {p.name} | schema ready: {'AMC schema version 27 ready' in text} | "
                 f"publish error: {'Unsupported adapter, role or skill version' in text} | {text.count(chr(10))} lines")
last = (W / "logs" / "AD-07a-lab-migrate-4.log").read_text(encoding="utf-8", errors="replace").replace("\r", "")
tail = last[last.rfind("Traceback"):] if "Traceback" in last else last[-3000:]
for line in tail.split("\n")[-45:]:
    if re.search(r"password|postgres(ql)?://|DSN|@", line, re.I):
        lines.append("  <a line naming a data source is not printed>")
    else:
        lines.append("  " + line[:230])
lines.append("first lines:")
for line in last.split("\n")[:6]:
    lines.append("  " if re.search(r"password|://|@", line, re.I) else "  " + line[:230])
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines")
