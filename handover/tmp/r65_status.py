"""Read-only: the schedule status line of the ledger, answered in ASCII so that a cp1252 console cannot garble it.
Usage: r65_status.py <ledger>"""
import sys
from pathlib import Path

lines = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
rows = [(n + 1, line) for n, line in enumerate(lines) if line.startswith("**Trạng thái lịch:")]
assert len(rows) == 1, len(rows)
number, line = rows[0]
if "ĐANG CHẠY" in line.split("**")[1] and "YÊU CẦU DỪNG" not in line.split("**")[1]:
    verdict = "RUNNING"
elif "YÊU CẦU DỪNG" in line.split("**")[1]:
    verdict = "STOP_REQUESTED"
else:
    verdict = "UNKNOWN"
print(f"line {number} | {verdict} | heading: {line.split('**')[1]}")
assert verdict == "RUNNING", verdict
