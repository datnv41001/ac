"""Run 119: print, from the ledger of the real repository (read only), the snippets behind the findings of the reader
agent, so that the FIXES block of r119.py keeps only what a command shows. Nothing is written.
Usage: r119m_fixes_probe.py <repo>"""
import re
import sys
from pathlib import Path

led = Path(sys.argv[1], "docs", "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


def row(prefix):
    hits = [r for r in led if r.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


def show(name, text, needle, width=260):
    pos = [m.start() for m in re.finditer(re.escape(needle), text)]
    print(f"\n== {name}: {len(needle) and needle!r} x{len(pos)} in a row of {len(text)} chars")
    for p in pos:
        print(f"   @{p}: …{text[max(0, p - width // 2):p + width // 2]}…")


vk = row("| Việc kế |")
for needle in ("`$W/tmp/r117.py` cho lượt vẽ trang", "`$W/tmp/r116.py` cho lượt viết mã", "`$W/tmp/r118.py` cho lượt", "`$W/tmp/r119.py`", "r78.py"):
    show("Việc kế", vk, needle, 200)
cp = row("**Checkpoint cho lượt kế")
for needle in ("r78.py", "r117.py` (lượt", "r116.py` (lượt", "của thanh toán ở mức 2"):
    show("Checkpoint", cp, needle, 220)
prev = row("| Lượt trước |")
print("\n== Lượt trước date-like strings:", sorted(set(re.findall(r"\d{4}-\d\d-\d\d|\d\d/\d\d/\d{4}", prev))))
print("   Lượt trước length:", len(prev))
start = next(i for i, r in enumerate(led) if r.startswith("### AD-59 · "))
end = next(i for i in range(start + 1, len(led)) if led[i].startswith(("### ", "## ")))
sheet = {re.match(r"^\| (\d+)\. ", led[i]).group(1): led[i] for i in range(start, end) if re.match(r"^\| \d+\. ", led[i])}
print("\n== sheet field lengths:", {n: len(r) for n, r in sheet.items()})
for n in ("8", "9", "10", "11", "15"):
    for needle in ("00:13", "00:30", "01:30", "01:42", "03:13", "03:02"):
        pos = [m.start() for m in re.finditer(re.escape(needle), sheet[n])]
        for p in pos:
            print(f"   field {n} {needle} @{p}: …{sheet[n][max(0, p - 110):p + 60]}…")
hd = row("| Hạng mục đang làm |")
for needle in ("00:13", "00:30"):
    show("Hạng mục đang làm", hd, needle, 160)
fp = row("| Fingerprint runtime |")
m = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) (sau khi .*?), (\d+) fingerprint trong tệp khóa; ", fp)
print("\n== fingerprint head:", m.groups() if m else None)
for label in ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
              "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"):
    r = row(f"| {label} |")
    print(f"   {label}: {r.split('|')[2].strip()} | {r.split('|')[3].strip()[:110]}")
print("   section 7 row:", row("| AD-59 |")[-330:])
print("\n   OLD15 present:", row_15 := sheet["15"], "…", "Lượt 119 mở phần hai theo phiếu:" in row_15)
