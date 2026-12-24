"""Run 119: read-only extracts for opening part two of AD-59: the sheet fields 6, 8, 9 of AD-59 in the ledger of HEAD, the archive
part-B rows about billing (AD-59, tỷ lệ, dùng thử, tín dụng, thuê bao), and the row of AD-59 in section 7.
Usage: r119_extract.py <ledger.md> <archive.md> <out>"""
import sys
from pathlib import Path

led, arc = (Path(p).read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n") for p in sys.argv[1:3])
out = []
start = next(i for i, r in enumerate(led) if r.startswith("### AD-59 · "))
end = next(i for i in range(start + 1, len(led)) if led[i].startswith(("### ", "## ")))
for i in range(start, end):
    if led[i].startswith(("### ", "| 2. ", "| 3. ", "| 6. ", "| 7. ", "| 8. ", "| 9. ")):
        out.append(f"[sheet line {i + 1}] " + led[i])
out.append("")
out.append("##### section 7 row")
out.append(next(r for r in led if r.startswith("| AD-59 |")))
out.append("")
a, b = (next(i for i, r in enumerate(arc) if r.startswith("## B.")), next(i for i, r in enumerate(arc) if r.startswith("## C.")))
out.append("##### archive part B rows (newest first) about billing")
for i in range(b - 1, a, -1):
    r = arc[i]
    if r.startswith("|") and any(k in r for k in ("AD-59", "tỷ lệ", "dùng thử", "tín dụng", "thuê bao", "hóa đơn", "hoàn tiền", "nhắc nợ", "PSP")):
        out.append(f"[archive line {i + 1}] " + r)
out.append("")
out.append("##### archive part A: the newest three journal rows")
ja = next(i for i, r in enumerate(arc) if r.startswith("## A."))
rows = [r for r in arc[ja:] if r.startswith("| 2026-12-16")]
for r in rows[:3]:
    out.append(r)
Path(sys.argv[3]).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(f"extract written: {len(out)} lines, {sum(len(x) for x in out)} characters")
