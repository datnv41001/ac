"""Second proofreading pass of r63.py before its first dry run: the default suite added three passed and two skipped variants
(two test functions with two branches and one pure function), not four and three. Usage: r63_fix2.py <path of r63.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
SWAPS = [
    ("(thêm {N['added_collected']} phép thử thu thập: bốn hàm phép thử của AD-06, ba trong đó có hai nhánh; có đổi tệp dưới",
     "(thêm {N['added_collected']} phép thử thu thập: {C['tests']} hàm phép thử của AD-06, {C['api_tests']} trong đó có hai nhánh; có đổi tệp dưới"),
    ("phép thử bỏ qua là nhánh PostgreSQL lab của ba phép thử dùng fixture `api`, ",
     "phép thử bỏ qua là nhánh PostgreSQL lab của {C['api_tests']} phép thử dùng fixture `api`, "),
    ("Lượt bỏ qua của bộ mặc định tăng {N['added_skipped']} vì ba hàm phép thử dùng fixture `api`.",
     "Lượt bỏ qua của bộ mặc định tăng {N['added_skipped']} vì {C['api_tests']} hàm phép thử dùng fixture `api`."),
    ("# Three new test functions use the two-branch fixture and one is pure: three passed variants and three skipped ones more.",
     "# Two new test functions use the two-branch fixture and one is pure: two passed and two skipped variants more, plus the pure one."),
]
for old, new in SWAPS:
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="\n")
print("applied", len(SWAPS))
