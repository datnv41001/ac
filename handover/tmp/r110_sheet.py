"""Run 110: write the requirement of the page button «Rút lại» and of its journey step into the sheet of AD-60 BEFORE any code changes
(field 8: what the page must do; field 11: how it is tested). Each anchor must hit exactly once; the line endings of the file are kept.
Usage: r110_sheet.py <repo>"""
import sys
from pathlib import Path

repo = Path(sys.argv[1])
path = repo / "docs" / "AMC-AUTO-DEV-LEDGER.md"
raw = path.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
start = next(i for i, r in enumerate(lines) if r.startswith("### AD-60 · "))
end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith(("### ", "## ")))


def field(number):
    hits = [i for i in range(start, end) if lines[i].startswith(f"| {number}. ")]
    assert len(hits) == 1, (number, hits)
    return hits[0]


END8 = "mỗi lần rút lại để lại đúng một sự kiện audit. |"
SENT8 = ("Thêm ở lượt 110, trước khi viết mã của trang: trên thẻ kết quả đang `declared`, nhân viên mở «Rút lại kết quả đo», ghi lý do rồi gửi kèm phiên bản đang thấy; "
         "trang đọc lại sau khi rút; thẻ hiện «Đã rút lại» kèm lý do, giờ và người rút; kết quả đã đối soát hoặc đã rút lại không có nút này; khách chỉ đọc.")
END11 = "bộ mặc định 1238 thu thập (761 đạt, 477 bỏ qua); fingerprint `eb3b1a83c3c1`. |"
SENT11 = ("Lượt 110 (trang, trước mã): thêm bước rút lại vào hành trình đo lường của `tests/browser_influence_execution.py` — rút từ bàn phím, trang thứ hai còn giữ phiên bản cũ "
          "bị từ chối rồi đọc lại, khai lại cùng chủ đề, khách đọc thẻ đã rút và không thấy nút; đỏ trên trang cũ.")
i8, i11 = field(8), field(11)
assert lines[i8].endswith(END8) and lines[i11].endswith(END11) and "Thêm ở lượt 110" not in "".join(lines[start:end]), (lines[i8][-60:], lines[i11][-60:])
before = {n: len(lines[i]) for n, i in (("8", i8), ("11", i11))}
lines[i8] = lines[i8][:-1] + SENT8 + " |"
lines[i11] = lines[i11][:-1] + SENT11 + " |"
path.write_bytes(eol.join(lines).encode("utf-8"))
print("field 8 grew", len(lines[i8]) - before["8"], "chars; field 11 grew", len(lines[i11]) - before["11"], "chars; eol", repr(eol))
