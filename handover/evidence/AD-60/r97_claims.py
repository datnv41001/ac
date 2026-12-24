"""Run 97: print the passages behind every claim the closing texts make about stale rows of the ledger and about what the
part-five tests assert. Read-only.
Usage: r97_claims.py <repo>"""
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
rows = (repo / "docs/AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


def around(pattern, width=110, limit=6, where=rows):
    shown = 0
    for n, row in enumerate(where):
        for hit in re.finditer(pattern, row):
            if shown >= limit:
                return
            print(f"   @{n} …{row[max(0, hit.start() - width):hit.end() + width]}…")
            shown += 1
    if not shown:
        print("   (none)")


print("1. rows whose first cell is Blocker")
for n, row in enumerate(rows):
    if row.startswith("| Blocker |") or row.startswith("| Blockers"):
        print(f"   @{n} {row[:300]}")
print("2. 00:11")
around(r"00:11", limit=8)
print("3. AD-36 with a time")
around(r"AD-36[^|]{0,80}\d\d:\d\d", limit=8)
print("4. Kế tiếp row: AD-58 … mở / nháp")
k = next(n for n, row in enumerate(rows) if row.startswith("| Kế tiếp |"))
around(r"AD-58[^|]{0,60}(mở|nháp)", where=[rows[k]], limit=6)
around(r"XD-02[^|]{0,80}nháp", where=[rows[k]], limit=4)
around(r"nháp[^|]{0,80}XD-02", where=[rows[k]], limit=4)
print("5. section 11 rows AGY-03 / SAA-05 / MKT-14")
for n, row in enumerate(rows):
    if re.match(r"^\| (AGY-03|SAA-05|MKT-14)\b", row):
        print(f"   @{n} len {len(row)}: {row[:420]}")
        for hit in re.finditer(r"AD-5[789]|AD-60", row):
            print(f"        AD hit …{row[max(0, hit.start() - 90):hit.end() + 110]}…")
print("6. Sàn test: ở mục 8")
around(r"[^ ]{0,60}ở mục 8[^ ]{0,60}", where=[next(r for r in rows if r.startswith("| Sàn test |"))], limit=6)
print("7. M2 rows")
around(r"\| M2[^|]*\|[^|]*\|", limit=6)
print("8. AD-46 inside the AD-35 sheet")
s = next(n for n, row in enumerate(rows) if row.startswith("### AD-35 · "))
e = next(n for n in range(s + 1, len(rows)) if rows[n].startswith(("### ", "## ")))
around(r"AD-46[^|]{0,160}", where=rows[s:e], limit=6)
print("9. AD-52 row")
for n, row in enumerate(rows):
    if re.match(r"^\| AD-52 \|", row):
        print(f"   @{n} {row[:360]}")
print("10. Việc kế tail about AD-59")
v = next(n for n, row in enumerate(rows) if row.startswith("| Việc kế |"))
around(r"AD-59[^;|]{0,80}", where=[rows[v]], limit=6)
print("11. Chờ chủ dự án of section 0")
around(r"Chờ chủ dự án:[^.]{0,260}", where=[rows[v]], limit=2)
print("12. part two run in Kế tiếp")
around(r"Lượt (\d+) \(\d\d:\d\d\): mã phần (một|hai|ba|bốn|năm) của AD-60", where=[rows[k]], limit=6)

print("13. what the part-five tests assert")
src = (repo / "tests/test_influence_execution.py").read_text(encoding="utf-8")
start = src.index("RECEIPT = ")
end = src.index("class SameConnection")
part = src[start:end]
funcs = re.split(r"(?m)^def (test_\w+)", part)
for i in range(1, len(funcs), 2):
    name, body = funcs[i], funcs[i + 1]
    counts = {code: len(re.findall(rf"== {code}\b", body)) for code in (200, 201, 403, 404, 409, 422, 42501, 55000, 23514, 23503)}
    counts = {k: v for k, v in counts.items() if v}
    print(f"   {name}: len {len(body)} | {counts} | raw_sequence {len(re.findall('raw_sequence', body))} | raw_update {len(re.findall('raw_update', body))}"
          f" | audit {len(re.findall('audit', body))} | other-tenant {len(re.findall('other_tenant|tenant_b|second tenant', body))}")
print("   helper names:", sorted(set(re.findall(r"(?m)^def (\w+)\(", part)) - set(re.findall(r"(?m)^def (test_\w+)\(", part))))
