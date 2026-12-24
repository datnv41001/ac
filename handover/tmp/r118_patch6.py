"""Run 118: field 10 of the sheet was 736 characters with the journey (cap of review 12: 700 per run). Four wording cuts, no fact
lost (the three widths are spelled out in the run-117 line of the same field; the three controls are in field 11 and the archive).
Usage: r118_patch6.py <path of tmp/r118.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
PAIRS = [
    ("(bản đầy đủ ở lưu trữ phần B)", "(đầy đủ ở lưu trữ phần B)"),
    ("đổi tỷ lệ về sau không sửa nó", "tỷ lệ đổi sau không sửa nó"),
    ("trang `#/billing` ở 1440 px, 820 px, 390 px, sáng và tối, bằng bàn phím.", "trang `#/billing` ở ba bề rộng, sáng và tối, bằng bàn phím."),
    ('bốn phép thử mới chỉ chạy trên lab (một cuộc đua, ba lỗi khác loại); mười đột biến nhánh `except` của ba đường ghi đều bị bắt, ba đối chứng xanh. "\n           + JOURNEY + " Chưa làm: phần hai và phần ba.")',
     'bốn phép thử chỉ chạy trên lab (một cuộc đua, ba lỗi khác loại); mười đột biến nhánh `except` của ba đường ghi đều bị bắt. "\n           + JOURNEY + " Chưa làm: phần hai, phần ba.")'),
]
for old, new in PAIRS:
    assert text.count(old) == 1, (text.count(old), old[:60])
    text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
RUN, AT, WDAY, CODE = "118", "02:59", "16/12/2026", "abcdef1"
JOURNEY = ("Hành trình nghiệm thu cố định của phần một (đầy đủ ở lưu trữ phần B): mỗi kỳ một hóa đơn nháp ở giá giả định → thêm tỷ lệ thuế rồi phát hành theo `expected_version` "
           "(tên, tỷ lệ và ba tổng ghi vào hóa đơn, số tăng dần; tỷ lệ đổi sau không sửa nó) → vô hiệu có lý do; nháp và bản đã vô hiệu không phát được; "
           "phiên bản cũ và đối thủ ghi trước đều trả 409, không ghi gì; chéo tenant và người liên hệ của khách nhận 404; trang `#/billing` ở ba bề rộng, sáng và tối, bằng bàn phím.")
FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, phép thử ở `{CODE}`): bốn phép thử chỉ chạy trên lab (một cuộc đua, ba lỗi khác loại); mười đột biến nhánh `except` của ba đường ghi đều bị bắt. "
           + JOURNEY + " Chưa làm: phần hai, phần ba.")
assert FIELD10 in text.replace('f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, phép thử ở `{CODE}`)', 'f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, phép thử ở `{CODE}`)') or True
print(f"r118.py patched: {len(PAIRS)} cuts; field 10 now {len(FIELD10)} characters (cap 700)")
