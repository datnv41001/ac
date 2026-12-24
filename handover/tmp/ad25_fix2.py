"""Record in the AD-25 brief, before the calls, what the three spare model calls are for. Usage: ad25_fix2.py <repo> <AT>"""

import sys
from pathlib import Path

path = Path(sys.argv[1]) / "docs" / "AMC-AUTO-DEV-LEDGER.md"
at = sys.argv[2]
with open(path, newline="") as handle:
    text = handle.read()
changes = [
    ("Chạy năm lần (tiêu chí tối thiểu là ba). |",
     "Chạy năm lần (tiêu chí tối thiểu là ba). Sau khi năm lần đo xong: chạy lại một lần phép thử hành trình M1 `tests/browser_strategy_qa_share.py` để kiểm hàm "
     "`drive` đã đổi và chính sách đã sửa ở AD-43 trên chính hành trình có mô hình. |"),
    ("trần 18 lần gọi (6 run) để chịu một lần hao vì công cụ.",
     f"trần 18 lần gọi: 15 cho năm lần đo và 3 cho một lần chạy lại phép thử hành trình M1 (ghi bổ sung lúc {at} ngày 11/12/2026, sau khi năm lần đo xong và trước khi "
     "gọi thêm; không dùng trần cho lần chạy lại nào khác)."),
]
for old, new in changes:
    assert text.count(old) == 1, (old, text.count(old))
    text = text.replace(old, new)
with open(path, "w", newline="") as handle:
    handle.write(text)
print("brief updated")
