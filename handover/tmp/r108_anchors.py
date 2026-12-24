"""Run 108, read-only: count in the real ledger rows every old string r108.py swaps (the strings are imported from the script's own
source by a marker comment), so a failed swap names its anchor. Usage: r108_anchors.py <repo> <out>"""
import re
import sys
from pathlib import Path

rows = Path(sys.argv[1], "docs/AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
RUN, PREV, DOC, TEMPLATE, CODE = 108, 107, "docs/INFLUENCE-OPERATIONS.md", "docs/PR16-ONBOARDING.md", "6af8fca"
PLAN = [
    ("| Hạng mục đang làm |", [
        f"còn mã lối rút lại, nút «Rút lại» của trang, tài liệu `{DOC}` và đóng ở mức L3 trong lab. Quyết định thiết kế",
        f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và viết tài liệu module `{DOC}` cho năm phần đã có (review 8 lần thứ 13 đã viết ở lượt {PREV}); câu hỏi số khai sai",
        "lượt kế nữa: mã của lối rút lại (migration v7 của dòng influence) cùng nút «Rút lại» của trang `#/influence` (quyết định của lượt 100; thứ tự của review 8 lần thứ 12); rồi đóng AD-60 ở mức L3 trong lab. `AD-35`",
    ]),
    ("| Việc kế |", [
        f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và viết tài liệu module `{DOC}` cho năm phần đã có (review 8 lần thứ 13 đã viết ở lượt {PREV}; mã của năm phần:",
        "lượt kế nữa: mã của lối rút lại (migration v7 của dòng influence) cùng nút «Rút lại» của trang; sau đó đóng `AD-60` ở mức L3 trong lab",
        "`$W/tmp/r99.py` cho lượt có đồng thời review 8 và lần rà 32 (",
    ]),
    ("**Checkpoint cho lượt kế", [
        r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ",
        f"Việc ưu tiên: lượt {RUN} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;",
        f") và viết tài liệu module `{DOC}` theo `{TEMPLATE}` cho năm phần đã có (review 8 lần thứ 13 đã viết ở lượt {PREV}; mẫu: `$W/tmp/r91.py` cho lượt chỉ có tài liệu, `$W/tmp/r107.py` cho lượt chỉ có review 8, `$W/tmp/r90.py` cho review kèm giao diện của hạng mục, `$W/tmp/r82.py` cho review kèm việc của hạng mục); lượt sau nữa: mã của lối rút lại một kết quả đã khai (migration v7 của dòng influence) và nút «Rút lại» của trang `#/influence` (quyết định của lượt 100 và của lượt 106 ở lưu trữ phần B; mẫu: `$W/tmp/r97.py`",
        "(3) sau tài liệu: mã của lối rút lại một kết quả đã khai (migration v7 của dòng influence: `withdrawn` trong hai CHECK, một chuyển trạng thái declared → withdrawn của nhân viên có lý do, route `PUT …/outcomes/<id>/withdraw`, phép thử SQLite và lab, đột biến trên lab, fingerprint mới) rồi nút «Rút lại» của trang và bước mới trong hành trình đo lường; sau đó cập nhật dòng MKT-14 và đóng",
        "Bắt đầu bằng: phiếu `AD-60` ở mục 8, `docs/PR16-ONBOARDING.md` (cấu trúc tài liệu module), `$W/tmp/r91.py` (lượt chỉ có tài liệu), quyết định thiết kế ở lưu trữ phần B, ",
        f"`active` ở đầu lượt {PREV - 1} và lượt {PREV} (sau chuỗi",
        f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}",
    ]),
    ("| AD-60 |", ["năm hành trình Chromium 5 đạt); còn mã lối rút lại và nút «Rút lại», tài liệu và đóng L3 | IN_PROGRESS |"]),
    ("| Lịch |", [
        r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)",
        r"ở đầu lượt 105 và lượt 107 \(lượt 107 mở lúc \d\d:\d\d, \d+ phút sau khi lượt 106 nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ mười chín liên tiếp",
        r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển",
    ]),
]
out = []
for prefix, olds in PLAN:
    hits = [r for r in rows if r.startswith(prefix)]
    out.append(f"=== {prefix!r}: {len(hits)} row(s)")
    row = hits[0] if hits else ""
    for old in olds:
        try:
            n = len(re.findall(old, row))
        except re.error:
            n = row.count(old)
        out.append(f"  [{n}] {old[:120]}")
        if n == 0:
            # show the nearest text: the first 40 characters of the anchor searched loosely in the row
            head = re.sub(r"\\[wd+.()]", "", old[:40])
            at = row.find(old[:28])
            out.append(f"      first 28 chars found at {at}; context there: …{row[max(0, at - 60):at + 260]}…" if at >= 0 else "      first 28 chars not found")
ke = next(r for r in rows if r.startswith("| Kế tiếp |")).rstrip()
cut = ke.rindex(f"; Lượt {PREV} (") + 2
out.append("KẾ TIẾP last segment: " + ke[cut:-2][:200])
Path(sys.argv[2]).write_text("\n".join(out), encoding="utf-8")
print("anchors lines", len(out))
