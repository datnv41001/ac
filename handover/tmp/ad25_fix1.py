"""Keep the rule sentence of the M1 heading in ledger section 9 that the opening script dropped. Usage: ad25_fix1.py <repo>"""

import sys
from pathlib import Path

path = Path(sys.argv[1]) / "docs" / "AMC-AUTO-DEV-LEDGER.md"
with open(path, newline="") as handle:
    text = handle.read()
old = ("`AD-01` → `AD-02` → `AD-03`. Fixture Hà Nội và Mộc chỉ là một hành trình kiểm chứng đại diện; cái cần chứng minh là năng lực tổng quát. Việc hiện tại là M2 ở dưới.")
new = ("`AD-01` → `AD-02` → `AD-03`. Đây từng là việc hiện tại, không phải mục tiêu cố định của lịch; đã xong thì việc kế được xác định từ trạng thái toàn sản phẩm, "
       "là M2 ở dưới. Fixture Hà Nội và Mộc chỉ là một hành trình kiểm chứng đại diện; cái cần chứng minh là năng lực tổng quát.")
assert text.count(old) == 1
with open(path, "w", newline="") as handle:
    handle.write(text.replace(old, new))
print("heading rule kept")
