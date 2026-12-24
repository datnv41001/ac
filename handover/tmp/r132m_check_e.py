"""Run 132 (main session): context of the carried-phrase keywords in the reader's report and in the texts (read-only).
Writes tmp/r132m-check-e.txt (UTF-8).  Usage: r132m_check_e.py <W>"""
import json
import re
import sys
from pathlib import Path

T = Path(sys.argv[1]) / "tmp"
KEYS = ("mục tiêu SQLite", "ở lượt 114", "lượt 114", "15:21 ngày 13/12/2026", "PostgreSQL đầy đủ", "r78.py", "xếp sau nhóm đó",
        "sau một lượt liên tiếp", "chưa chạy lại trên lab dựng lại", "1755")
out = []
rd = (T / "agent-132-read.txt").read_text(encoding="utf-8", errors="replace")
out.append(f"##### reader report: {len(rd)} chars, {len(rd.splitlines())} lines")
for k in KEYS:
    hits = [m.start() for m in re.finditer(re.escape(k), rd)]
    out.append(f"--- «{k}»: {len(hits)} hit(s)")
    for h in hits[:6]:
        out.append("   …" + rd[max(0, h - 260):h + 330].replace("\n", " ⏎ ") + "…")
tx = json.loads((T / "r132-texts.json").read_text(encoding="utf-8"))
out.append("##### texts")
for name, val in tx.items():
    parts = [(f"{name}.{kk}", vv) for kk, vv in val.items()] if isinstance(val, dict) else [(name, val)]
    for part, s in parts:
        if isinstance(s, list):
            s = "\n".join(f"[{i}] {x}" for i, x in enumerate(s))
        for k in KEYS:
            for m in re.finditer(re.escape(k), s):
                out.append(f"--- {part} «{k}»: …" + s[max(0, m.start() - 200):m.start() + 260].replace("\n", " ⏎ ") + "…")
(T / "r132m-check-e.txt").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("lines", len(out))
