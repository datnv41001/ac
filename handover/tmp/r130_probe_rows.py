"""Run 130 (records agent, scratch probe): print the exact spans of the ledger rows that the swaps address, with counts.
Usage: r130_probe_rows.py <repo>"""
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
with open(repo / "docs/AMC-AUTO-DEV-LEDGER.md", newline="", encoding="utf-8") as h:
    led = h.read()
rows = led.split("\r\n")
cp = rows[38]
print("=== checkpoint spans ===")
PRIO = r"Việc ưu tiên: lượt 130 mở `AD-61` .*?ghi rõ chờ chủ dự án\)\."
m = re.search(PRIO, cp)
print("PRIO count:", len(re.findall(PRIO, cp)))
print("PRIO:", m.group(0) if m else None)
m2 = re.search(r"Không còn hạng mục IN_PROGRESS: `AD-59`[^.]*\.", cp)
print("KCG count:", cp.count("Không còn hạng mục IN_PROGRESS"), "| span:", m2.group(0) if m2 else None)
print("SAU61 count:", cp.count("Sau `AD-61`: các hạng mục OPEN còn lại theo thứ tự bảng mục 7, trừ khi chủ dự án đổi."))
print("L129 anchor count:", cp.count("Lượt 129 đóng `AD-59` ở mức L3 trong lab trên hai số đo của lượt 128"))
BD = r"Bắt đầu bằng: dòng `\| AD-61 \|` ở mục 7, .*?Việc dang: không có mã dở; cây sạch sau commit ghi sổ\. "
m3 = re.search(BD, cp)
print("BD count:", len(re.findall(r"Bắt đầu bằng: dòng `\| AD-61 \|` ở mục 7,", cp)), "| span len:", len(m3.group(0)) if m3 else None)
if m3:
    print("BD head:", m3.group(0)[:260])
    print("BD tail:", m3.group(0)[-260:])
print("AUTOCHECK count:", cp.count("tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 130,"))
CPL = r"Lịch: ứng dụng báo `enabled` \d, `active` ở đầu lượt 128 và lượt 129 \(lượt thứ tám liên tiếp\)[^;]*;"
m4 = re.search(CPL, cp)
print("CPLICH:", m4.group(0) if m4 else None)
print("REV16 count:", cp.count("Lần review 8 kế (lần thứ 16) ở đầu lượt 131, lần rà 32 kế (lần thứ tư) ở đầu lượt 131"))
print("CP head:", cp[:70])
print()
lp = rows[16]
print("=== «Lượt trước» markers ===")
i0 = lp.index("Chỉ báo, chưa sửa (")
ENDM = "— số ở dòng giữ nguyên, cách đếm theo tên chưa chặt (câu chữ, số đếm). "
i1 = lp.index(ENDM, i0) + len(ENDM)
print("carried block len:", i1 - i0)
print("carried head:", lp[i0:i0 + 160])
print("carried tail:", lp[i1 - 200:i1])
HISTA = "Sửa trong lượt 126 nhờ bản đọc trọn sổ (lịch sử):"
HISTB = "Bản đọc vẫn báo, chưa sửa: "
print("HIST start count:", lp.count(HISTA), "| BĐVB count:", lp.count(HISTB))
STILL = re.search(r"Bản đọc vẫn báo, chưa sửa: .*?chưa dòng nào nói rõ\. ", lp)
print("STILL found:", bool(STILL), "| end:", STILL.group(0)[-80:] if STILL else None)
print("HISTORY len:", lp.index(HISTB) - lp.index(HISTA))
print("lp head:", lp[:200])
print("lp tail:", lp[-160:])
print()
print("=== «Việc kế» counts (carried) ===")
vk = rows[15]
for t in ("ở lượt 09:45 ngày 13/12/2026", "ở lượt 11:07 ngày 13/12/2026", "ở lượt 14:04 ngày 13/12/2026",
          "ở lượt 10:37 ngày 14/12/2026", "ở lượt 04:25 ngày 14/12/2026", "22:21 ngày 15/12/2026",
          "lượt 15:21 ngày 13/12/2026", "12 quyết định ở lưu trữ phần B"):
    print(f"  {t!r}: {vk.count(t)}")
