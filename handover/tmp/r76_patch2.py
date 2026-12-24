"""Run 76: second patch after reading the preview in full: the opening time is the writing time everywhere (the lock time stays only
where the lock is meant), the checkpoint keeps its last clause about a run that never arrives, and one lesson is added.
Usage: r76_patch2.py <r76.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
LESSON = ("Trước khi lập đề xuất G-n cho một câu hỏi của chủ dự án, đọc đủ bảng mục 10 của sổ: lượt 76 định đề xuất một dòng về kho bí mật (KMS) "
          "cho bộ nhận webhook trong khi mục 10 đã có sẵn dòng «Triển khai production: KMS, TLS, sao lưu, giám sát» (chỉ tác tử đọc trọn sổ thấy "
          "được điều đó, còn phiên làm việc khi đó mới đọc các dòng mình sửa). Một câu hỏi đã có dòng sẵn thì chỉ cần trỏ vào dòng đó, ở phiếu, "
          "ở bảng rủi ro và ở báo cáo cuối lượt. Lượt 76.")
PAIRS = [
    ("ở lượt {RUN} ({LOCK} ngày {DAY}), trước khi viết mã", "ở lượt {RUN} ({AT} ngày {DAY}), trước khi viết mã", 1),
    ("(AD-56, mở ở lượt {LOCK} ngày {DAY}):", "(AD-56, mở ở lượt {AT} ngày {DAY}):", 1),
    ("| Mở từ lượt {LOCK} ngày {DAY}; chặn phần nhà cung cấp thật", "| Mở từ lượt {AT} ngày {DAY}; chặn phần nhà cung cấp thật", 1),
    ("đã mở bằng phiếu ở mục 8 ở lượt {LOCK} ngày {DAY}, quyết định thiết kế", "đã mở bằng phiếu ở mục 8 ở lượt {AT} ngày {DAY}, quyết định thiết kế", 1),
    ("thì ghi lại và báo, không tự tạo lịch mới.\").replace(MODEL_OLD, MODEL_NEW)",
     "thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm.\").replace(MODEL_OLD, MODEL_NEW)", 1),
    ("\nprint(c.write())\n", "\nc.lesson(\"" + LESSON + "\")\nprint(c.write())\n", 1),
]
for old, new, count in PAIRS:
    assert text.count(old) == count, (old[:70], text.count(old))
    text = text.replace(old, new)
assert text.count("{LOCK}") == 4, text.count("{LOCK}")  # field 5, the Lịch row, the journal row, the closing facts
path.write_text(text, encoding="utf-8")
print("patched", path.name, len(PAIRS), "edits")
