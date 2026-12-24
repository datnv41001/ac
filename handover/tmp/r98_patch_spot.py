import sys
from pathlib import Path
p = Path(sys.argv[1]); t = p.read_text(encoding="utf-8")
E = [
    ("7, 146, 153, 99)", "7, 146, HELD, 99)"),
    ('L, OL, A, OA = LEDGER.split("\n"), OLD_LEDGER.split("\n"), ARCHIVE.split("\n"), OLD_ARCHIVE.split("\n")',
     'L, OL, A, OA = LEDGER.split("\n"), OLD_LEDGER.split("\n"), ARCHIVE.split("\n"), OLD_ARCHIVE.split("\n")\nHELD = int(re.search(r"age=(\d+) minutes", log("AD-60g-release.log")).group(1))'),
    ('and "phiên làm việc đứng khoảng 146 phút trong lúc chờ một tác tử chỉ đọc đọc trọn sổ ở nền (490 dòng bọc); khi tiếp tục thì khóa đã 153 phút, quá hạn hai giờ, nên chốt ngay" in prev_row',
     'and f"phiên làm việc đứng khoảng 146 phút trong lúc chờ một tác tử chỉ đọc đọc trọn sổ ở nền (490 dòng bọc); khi tiếp tục thì khóa đã {HELD} phút, quá hạn hai giờ, nên chốt ngay" in prev_row'),
    ('SENT = "Lặp lại ở lượt 98 (AD-60, khóa từ 18:51 ngày 14/12/2026, 153 phút khi chốt):',
     'SENT = f"Lặp lại ở lượt 98 (AD-60, khóa từ 18:51 ngày 14/12/2026, {HELD} phút khi chốt):'),
]
for old, new in E:
    assert t.count(old) == 1, (t.count(old), old[:50])
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8"); print("patched", len(E))
