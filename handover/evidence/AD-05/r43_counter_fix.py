"""Correction of one counter of ledger section 0 after run 43: «Lượt có tiến triển từ lần rà 32 gần nhất» was written as 9 (the value after run 42); it is 10.
The expected value is computed from the previous records commit, not typed. The reason is written in the row; one lesson is added.
Usage: r43_counter_fix.py <repo> <previous records commit> [--write]"""
import subprocess, sys
from datetime import datetime
from pathlib import Path

repo, previous = Path(sys.argv[1]), sys.argv[2]
write = "--write" in sys.argv
PREFIX = "| Lượt có tiến triển từ lần rà 32 gần nhất | "
path = repo / "docs/AMC-AUTO-DEV-LEDGER.md"
before = subprocess.run(["git", "-C", str(repo), "show", previous + ":docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True).stdout.decode("utf-8")
old_rows = [row for row in before.replace("\r\n", "\n").split("\n") if row.startswith(PREFIX)]
assert len(old_rows) == 1, old_rows
old_value = int(old_rows[0].split("|")[2].strip())
expected = old_value + 1
assert old_value == 9, old_value

raw = path.read_bytes()
eol = b"\r\n" if b"\r\n" in raw else b"\n"
text = raw.decode("utf-8")
rows = [row for row in text.replace("\r\n", "\n").split("\n") if row.startswith(PREFIX)]
assert len(rows) == 1, rows
written = int(rows[0].split("|")[2].strip())
note = rows[0].split("|")[3].strip()
assert note == "Chỉ sau một lần rà 32; review 8 không đúng" or note == "Chỉ sau một lần rà 32; review 8 không đổi số này", note
stamp = datetime.now().strftime("%H:%M")
new_row = f"{PREFIX}{expected} | {note}. Sửa lúc {stamp} ngày 12/12/2026: lượt 43 ghi {written} (trùng số sau lượt 42), đúng là {expected} |"
print("written", written, "| expected", expected, "| new row:", new_row)
assert written == old_value, "the row is not the wrong value any more"

lesson = (f"78. Số của bộ đếm ở mục 0 của sổ phải lấy bằng script từ dòng của lượt trước rồi cộng một, không gõ vào đặc tả chốt: lượt 43 ghi «lượt có tiến triển từ lần rà 32 gần nhất» là {written}, "
          f"trùng số sau lượt 42, đúng là {expected}; công cụ guard chỉ so sánh với số tôi đưa vào nên không bắt được. Lần rà 32 kế tiếp mở ở lượt {43 + (32 - expected)}.")
assert 43 + (32 - expected) == 65
lessons = repo / "docs/AMC-AUTO-DEV-LESSONS.md"
lraw = lessons.read_bytes()
leol = b"\r\n" if b"\r\n" in lraw else b"\n"
ltext = lraw.decode("utf-8")
assert "78. " not in ltext and ltext.endswith(leol.decode()) and ltext.count(leol.decode() + "77. ") == 1
if write:
    assert text.count(rows[0]) == 1
    path.write_bytes(text.replace(rows[0], new_row).encode("utf-8"))
    lessons.write_bytes((ltext + lesson + leol.decode()).encode("utf-8"))
    print("written to the ledger and the lessons")
else:
    print("dry run: nothing written")
