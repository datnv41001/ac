"""Run 72, after the closing write and before the records commit: three sentences made exact by what the guard of this run showed.
(1) The two module docs are committed on their own before the guard (as in run 69), so the journal row and the «Lượt trước» row
name that commit next to the docs, not the code commit. (2) The checkpoint tells the next run which guard to use: run_guard.py
asserts that the third counter is zero and was written before run 71; its copy r72_guard.py takes the failed counter as an
argument. The hashes come from Git, the anchors from the files as written; the line endings are kept. The needles live in this
file because they hold Vietnamese letters.
Usage: r72_guardnote.py <repo> <docs commit>"""
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
DOCS = sys.argv[2]
assert len(DOCS) == 7 and all(ch in "0123456789abcdef" for ch in DOCS), DOCS
log = subprocess.run(["git", "-C", str(repo), "log", "--format=%h %s", "-3"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.splitlines()
assert log[0].startswith(DOCS) and "module docs" in log[0] and log[1].startswith("652e8fa"), log


def swap_file(name, pairs):
    path = repo / name
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8")
    for old, new in pairs:
        assert text.count(old) == 1, (name, text.count(old), old[:70])
        text = text.replace(old, new)
    path.write_bytes(text.encode("utf-8"))
    print("swapped", len(pairs), "in", name, "| eol", repr(eol), "| cr", text.count("\r"), "lf", text.count("\n"))


swap_file("docs/AMC-AUTO-DEV-LEDGER.md", [
    ("với hành trình Chromium và hai dòng tài liệu MKT-14 (`652e8fa`),", f"với hành trình Chromium (`652e8fa`) và hai dòng tài liệu MKT-14 (`{DOCS}`),"),
    ("Khâu chốt: một script mỗi lượt dùng lớp `Closing` của `$W/tmp/run_close.py`",
     "Khâu chốt: hai tài liệu của module commit riêng trước guard (guard chỉ nhận sổ, lưu trữ và bài học); guard trước commit ghi sổ dùng `$W/tmp/r72_guard.py`, "
     "bản có thêm đối số cho bộ đếm «thất bại» (tám số: lượt lấy khóa, có tiến triển, thất bại, không có khóa, từ review 8, từ lần rà 32, số hạng mục, số DONE) vì `run_guard.py` "
     "vẫn giả định bộ đếm đó bằng không; một script mỗi lượt dùng lớp `Closing` của `$W/tmp/run_close.py`"),
])
swap_file("docs/AMC-AUTO-DEV-ARCHIVE.md", [
    ("| `652e8fa` (giao diện, hành trình, tài liệu của module), commit tài liệu lúc đóng và commit sổ, lưu trữ, bài học của lượt này |",
     f"| `652e8fa` (giao diện, hành trình), `{DOCS}` (hai tài liệu của module lúc đóng), commit sổ, lưu trữ, bài học của lượt này |"),
])
