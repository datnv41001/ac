"""Run 78: in the raw preview (one line per row) each of the five fixes made after reading the second preview is present exactly
once and the wording it replaced is gone. The needles live in this file because they hold Vietnamese letters.
Usage: r78_fixcheck.py <raw preview>"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
PAIRS = [
    ("hai hàm): chủ agency", "hai hàm; chưa chạy trên PostgreSQL lab): chủ agency"),
    ("mẫu `$W/tmp/r69.py` cho giao diện rồi đóng, `r72.py` cho lượt có giao diện và hành trình duyệt rồi đóng hạng mục",
     "mẫu `$W/tmp/r61.py` và `$W/tmp/r65.py` cho lượt đóng hạng mục, `$W/tmp/r75.py` cho lượt đóng hạng mục tài liệu"),
    ("Trang `app/static/webhook-desk.js` (513 dòng trong 6 tệp)", "Trang `app/static/webhook-desk.js` cùng phần đăng ký và phép thử hành trình (513 dòng trong 6 tệp)"),
    ("477 dòng có dấu dòng của bản xuống dòng", "477 dòng của bản đã ngắt dòng"),
    ("hộp thoại xác nhận của trình duyệt (không thử được bằng bàn phím trong hành trình và không nói rõ đối tượng)",
     "hộp thoại xác nhận của trình duyệt (nằm ngoài trang: không theo giao diện sáng tối của trang và không nói rõ điểm nhận nào)"),
]
for old, new in PAIRS:
    print(f"old {text.count(old)} | new {text.count(new)} | {new[:80]}")
    assert text.count(old) == 0 and text.count(new) == 1, new[:60]
print("PROVED: the five fixes are in the third preview once each; the wording they replaced is gone")
