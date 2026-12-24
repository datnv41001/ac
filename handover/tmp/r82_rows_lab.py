"""Run 82, read-only: three ledger rows the reader found stale, printed whole; and the migration lines the lab really holds, read from its
version tables through the migration owner (the DSN is read from the environment and never printed).
Usage: r82_rows_lab.py <repo> <out>"""
import os
import re
import sys
from pathlib import Path

import psycopg

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
lines = []


def row(needle):
    hits = [n for n, r in enumerate(L) if needle in r]
    lines.append(f"===== {needle!r}: {len(hits)} hit(s) at {[h + 1 for h in hits]}")
    for h in hits:
        text = L[h]
        lines.append(f"prefix: {text[:60]!r} len {len(text)}")
        at = text.index(needle)
        lines.append("…" + text[max(0, at - 500):at + 700] + "…")


row("Review quản trị sau tám lượt có tiến triển: lần thứ 8 viết ở lượt 09:19")
row("Đo ở lượt 12:04 ngày 13/12/2026: `amc-auto-pg` đang chạy trên loopback")
row("| Chờ chủ dự án |")
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as db:
    assert db.info.dbname.startswith("amc_test"), db.info.dbname
    tables = db.execute("SELECT table_schema || '.' || table_name FROM information_schema.tables WHERE table_name LIKE '%versions' ORDER BY 1").fetchall()
    lines.append("===== lab version tables:")
    for (name,) in tables:
        quoted = '"' + name.split(".")[0] + '"."' + name.split(".")[1] + '"'
        lines.append(f"   {name}: {db.execute('SELECT * FROM ' + quoted).fetchall()}")
    lines.append("   lab database name starts with amc_test: True")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written;", sum(len(x) for x in lines), "chars")
