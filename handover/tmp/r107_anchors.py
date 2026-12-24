"""Run 107, read-only: print from the real ledger every anchor the closing script will swap (count in its row and context), so the
old strings are read from the file, not from a summary. Usage: r107_anchors.py <repo> <out>"""
import re
import sys
from pathlib import Path

rows = Path(sys.argv[1], "docs/AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
RUN, REVIEW_NO, PREV_RUN, NEXT_RUN = 107, 13, 106, 108
PLAN = [
    ("| Lịch |", [r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)",
                r"ở đầu lượt (\d+) và lượt (\d+) \(lượt \2 mở lúc \d\d:\d\d, \d+ phút sau khi lượt \1 nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ [\w ]+ liên tiếp",
                r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển",
                r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ",
                r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\w+)\), lần kế ở đầu lượt (\d+) "]),
    ("| Milestone |", [r"Review quản trị sau tám lượt có tiến triển: lần thứ (\d+) viết ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), (.+?) \(lưu trữ phần A\)\."]),
    ("| Việc kế |", [r"Review quản trị lần thứ (\d+) viết ở đầu lượt (\d+) \(sau tám lượt có tiến triển kể từ review lần thứ (\d+), một lượt thất bại là lượt (\d+) ở giữa\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 lần thứ ba ở đầu lượt (\d+), lần kế ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt; sửa ở lượt (\d+)\)\.",
                  "`$W/tmp/r99.py` cho lượt có đồng thời review 8 và lần rà 32 (",
                  f"Việc kế: lượt {RUN} mở bằng review 8 lần thứ {REVIEW_NO} rồi lấy khóa bằng mã `AD-60` và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` cho năm phần đã có (mã của năm phần:"]),
    ("| Hạng mục đang làm |", [f"Việc kế: lượt {RUN} mở bằng review 8 lần thứ {REVIEW_NO} rồi lấy khóa bằng mã `AD-60` và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` cho năm phần đã có; câu hỏi số khai sai"]),
    ("| Kế tiếp |", [f"Lượt {PREV_RUN} \\("]),
    ("**Checkpoint cho lượt kế", [r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ",
                             f"Việc ưu tiên: lượt {RUN} mở bằng review 8 lần thứ {REVIEW_NO} (viết theo số của script; mô hình `$W/tmp/r90.py` cho review kèm giao diện của hạng mục, `$W/tmp/r82.py` cho review kèm việc của hạng mục, `$W/tmp/r91.py` cho lượt chỉ có tài liệu) rồi lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;",
                             ") và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` theo `docs/PR16-ONBOARDING.md` cho năm phần đã có; lượt sau nữa:",
                             f"Lần review 8 kế (lần thứ {REVIEW_NO}) ở đầu lượt {RUN}, lần rà 32 kế (lần thứ tư) ở đầu lượt 131",
                             "Bắt đầu bằng: phiếu `AD-60` ở mục 8, quyết định thiết kế ở lưu trữ phần B, ",
                             f"`active` ở đầu lượt {PREV_RUN - 1} và lượt {PREV_RUN} (sau chuỗi",
                             f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}"]),
]
out = []
for prefix, olds in PLAN:
    hits = [i for i, row in enumerate(rows) if row.startswith(prefix)]
    out.append(f"=== {prefix!r}: rows {hits}")
    assert len(hits) == 1, (prefix, hits)
    row = rows[hits[0]]
    out.append(f"len {len(row)}")
    for old in olds:
        try:
            found = [m.group(0) for m in re.finditer(old, row)]
        except re.error:  # a literal, not a pattern: parentheses or brackets of the text itself
            found = [old] * row.count(old)
        out.append(f"  [{len(found)}] {old[:110]}")
        for text in found[:1]:
            at = row.index(text)
            out.append(f"      -> {text[:520]}")
            out.append(f"      ctx-before: …{row[max(0, at - 90):at]}")
            out.append(f"      ctx-after: {row[at + len(text):at + len(text) + 160]}…")
ke = next(r for r in rows if r.startswith("| Kế tiếp |"))
out.append("KẾ TIẾP last 420: " + ke[-420:])
out.append("LỊCH whole: " + next(r for r in rows if r.startswith("| Lịch |")))
out.append(f"Lượt trước: {next(r for r in rows if r.startswith('| Lượt trước |'))[:160]}")
Path(sys.argv[2]).write_text("\n".join(out), encoding="utf-8")
print("anchors written", len(out))
