"""Apply the proofreading fixes of r63.py to itself before its first dry run. Usage: r63_fix.py <path of r63.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
SWAPS = [
    ("from run_close import Closing  # noqa: E402", "from run_close import Closing, NUMBER  # noqa: E402"),
    ("(``{BRIEF_COMMIT}``)", "(`{BRIEF_COMMIT}``)"),
    ('assert L["fingerprints"] == 187 and L["appends"] == 2 and sorted(lock)[-1:] and FP in lock and FIRST in lock and list(lock)[-1] == FP, L',
     'assert L["fingerprints"] == 187 and L["appends"] == 2 and FP in lock and FIRST in lock and list(lock)[-1] == FP, L'),
    ('== (1097, 694, 403, 43, "41a79b9", N["day_parts"] and DAY["day"]), N', '== (1097, 694, 403, 43, "41a79b9"), N'),
    ('__import__("run_close").NUMBER.finditer', "NUMBER.finditer"),
    ("sla=(30, 240, 240, 1440, 1440, 4320), widths=(1440, 820, 390), version=1)", "sla=(30, 240, 240, 1440, 1440, 4320), severities=(1, 2, 3), widths=(1440, 820, 390), version=1)"),
    ("phần ({1}), ({2}), ({3}) và ({4}) có mã", "phần (1), (2), (3) và (4) có mã"),
    ("năm lần chạy thử trên lab trước lần đạt: hai phép thử lỗi, một, lỗi thu thập sau một lần sửa dở, một.",
     "năm lần chạy thử trên lab trước lần đạt (lần thứ nhất hai phép thử lỗi, lần thứ hai một, lần thứ ba lỗi thu thập sau một lần sửa dở, lần thứ tư một)."),
]
for old, new in SWAPS:
    assert text.count(old) == 1, (text.count(old), old[:60])
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="\n")
print("applied", len(SWAPS))
