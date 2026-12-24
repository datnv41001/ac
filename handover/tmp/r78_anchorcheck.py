"""Run 78: print, from the real ledger, every anchor the closing script will swap, each with the number of its occurrences (the
script needs exactly one), and the whole row of the next work for reading.
Usage: r78_anchorcheck.py <ledger> <out>"""
import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
L = text.replace("\r\n", "\n").split("\n")
out = []
PLAIN = [
    "ở đầu bốn lượt 74, 75, 76 và 77 liên tiếp",
    "(lượt này mở lúc 22:43, 8 phút sau khi lượt 76 nhả khóa lúc 22:34:46)",
    "(lần kiểm gần nhất 13/12/2026 lúc 22:42)",
    "Bảy mươi bảy lượt định kỳ có khóa tính đến lượt này; trong đó bảy mươi sáu lượt có tiến triển",
    "trong khi cả bốn lượt vẫn được kích hoạt",
    "năm hàm phép thử; còn giao diện, tài liệu module, dòng mới của ma trận và phần đóng | IN_PROGRESS",
    "Việc kế: phần còn lại của `AD-56` (giao diện, tài liệu module, dòng 5 của ma trận, đóng ở mức L3 trong lab), rồi AD-58, AD-57, AD-60, AD-59 theo review 8 lần thứ 9; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.",
    "`$W/tmp/r77.py` cho lượt viết mã của một hạng mục đã mở (năm trường của phiếu lớn lên, sàn mới, fingerprint mới, một quyết định và hai số đo),",
    "Lượt 77 (23:08): mã của bộ nhận webhook của AD-56 (`6818319`): bộ nhận có chữ ký, sổ ghi hiệu ứng có khóa duy nhất, API quản lý, 5 hàm phép thử đạt trên SQLite và PostgreSQL lab",
    "và của PR & Influence ở mức 1 và của bộ nhận webhook ở mức 1; ghi fingerprint",
    "**Checkpoint cho lượt kế (ghi lúc 23:08 ngày 13/12/2026).** Việc ưu tiên:",
]
for anchor in PLAIN:
    out.append(f"[{text.count(anchor)}] {anchor}")
REGEX = [
    ("Lịch review", r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)"),
    ("Sàn test head", r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \((.*)$"),
    ("Sàn test numbers", r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)"),
    ("Kiểm thử head", r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-56 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09 và AD-19 ở lưu trữ phần E\)\."),
    ("Việc kế AD-56", r"`AD-56` \(bộ nhận webhook đầu tiên trong sandbox và phép thử âm của dòng 5\) đã có mã ở `6818319` \(lượt 23:08 ngày 13/12/2026\): bộ nhận, sổ ghi, API quản lý, năm hàm phép thử đạt trên SQLite và PostgreSQL lab; việc kế: giao diện cho đúng người nhận với hành trình duyệt, tài liệu của module, dòng mới của ma trận cho dòng 5, rồi đóng ở mức L3 trong lab\."),
    ("Checkpoint schedule", r"Lịch: ở đầu (ba|bốn|năm|sáu) lượt [\d, và]+ liên tiếp ứng dụng báo `enabled` \d, `\w+` trong khi cả (ba|bốn|năm|sáu) lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt\. Đầu lượt \d+ nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm\."),
]
for name, pattern in REGEX:
    found = re.findall(pattern, text, re.M)
    out.append(f"[{len(found)}] {name}: {found[0] if found else 'NOT FOUND'}")
row = [line for line in L if line.startswith("| Việc kế |")]
out.append(f"===== | Việc kế | rows: {len(row)}")
out += [f"[{n}] {line}" for n, line in enumerate(row)]
k = [n for n, line in enumerate(L) if line.startswith("**Checkpoint cho lượt kế")]
out.append(f"===== checkpoint lines: {k}")
a = L[k[0]]
for key in ("Khâu chốt:", "Lab:", "Fingerprint runtime `APPROVED`", "Điều kiện cần kiểm đầu lượt", "Lịch: ở đầu"):
    out.append(f"[{a.count(key)}] in the checkpoint: {key} at {a.find(key)}")
out.append("===== checkpoint from «Khâu chốt» to the end")
out.append(a[a.index("Khâu chốt"):])
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "lines written")
