"""Run 78: proof that the third preview differs from the second only by the fixes made after reading it and by the time label.
The needles live in this file because they hold Vietnamese letters.
Usage: r78_delta_check.py <second review copy> <third review copy>"""
import re
import sys
from collections import Counter
from pathlib import Path

TIME = re.compile(r"\b\d\d:\d\d\b")
FIXES = ["chưa chạy trên PostgreSQL lab", "r61.py` và `$W/tmp/r65.py` cho lượt đóng hạng mục, `$W/tmp/r75.py` cho lượt đóng hạng mục tài liệu",
         "cùng phần đăng ký và phép thử hành trình", "477 dòng của bản đã ngắt dòng", "nằm ngoài trang: không theo giao diện sáng tối của trang và không nói rõ điểm nhận nào"]


def masked(path):
    return Counter(TIME.sub("TT:TT", part.strip()) for line in Path(path).read_text(encoding="utf-8").split("\n") for part in line.split(". ") if part.strip())


old, new = masked(sys.argv[1]), masked(sys.argv[2])
added = list((new - old).elements())
gone = list((old - new).elements())
print(f"sentences that differ with the time label masked: {len(added)} new, {len(gone)} gone")
for fix in FIXES:
    hits = [part for part in added if fix in part]
    print(f"[{len(hits)}] fix present: {fix[:70]}")
    assert len(hits) == 1, fix
for part in added:
    print("NEW  " + part[:330])
for part in gone:
    print("GONE " + part[:330])
old_fixed = Counter({TIME.sub("TT:TT", part.replace("hai hàm): chủ agency", "hai hàm; chưa chạy trên PostgreSQL lab): chủ agency").replace(
    "phiếu sang lưu trữ phần E; mẫu `$W/tmp/r69.py` cho giao diện rồi đóng, `r72.py` cho lượt có giao diện và hành trình duyệt rồi đóng hạng mục",
    "phiếu sang lưu trữ phần E; mẫu `$W/tmp/r61.py` và `$W/tmp/r65.py` cho lượt đóng hạng mục, `$W/tmp/r75.py` cho lượt đóng hạng mục tài liệu").replace(
    "Trang `app/static/webhook-desk.js` (513 dòng trong 6 tệp)", "Trang `app/static/webhook-desk.js` cùng phần đăng ký và phép thử hành trình (513 dòng trong 6 tệp)").replace(
    "477 dòng có dấu dòng của bản xuống dòng", "477 dòng của bản đã ngắt dòng").replace(
    "hộp thoại xác nhận của trình duyệt (không thử được bằng bàn phím trong hành trình và không nói rõ đối tượng)",
    "hộp thoại xác nhận của trình duyệt (nằm ngoài trang: không theo giao diện sáng tối của trang và không nói rõ điểm nhận nào)"), ): count
    for part, count in old.items()})
assert old_fixed == new, "something else changed between the second and the third preview"
print("PROVED: with the time label masked, the third preview equals the second plus exactly the five fixes")
