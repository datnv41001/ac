"""The two-line release text of run 17, with every number taken from the committed ledger and from Git. Usage: r17_release.py <repo> <out>"""
import re
import subprocess
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8")
before = next(line for line in ledger.splitlines() if line.startswith("| Lượt trước |"))
plan = next(line for line in ledger.splitlines() if line.startswith("| Việc kế |"))


def take(text, pattern):
    found = re.findall(pattern, text)
    assert len(found) == 1, (pattern, found)
    return found[0]


run = take(ledger, r"\| Lượt đã lấy khóa, tính dồn \| (\d+) \|")
total, mean = take(before, r"tám lượt dùng (\d+) phút"), take(before, r"trung bình (\d+)")
commits, docs_only = take(before, r"(\d+) commit kể từ"), take(before, r"(\d+) trong đó chỉ sửa tài liệu")
scripts, lines, lessons = take(before, r"(\d+) script chốt mới"), take(before, r"script chốt mới, ([\d ]+) dòng"), take(before, r"(\d+) bài học chuyển sang")
brief, free = take(before, r"mở phiếu (\d+) trường ở mục 8"), take(before, r"còn ([\d,]+) GB đĩa trống")
first, last = take(before, r"\((\d+) trước, \d+ sau\)"), take(before, r"\(\d+ trước, (\d+) sau\)")
fields = take(plan, r"[Hh]oàn tất (\d+) trường của XD-02")
head = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True).stdout.strip()
title = f"Lượt {run} · AD-36: review quản trị sau tám lượt có tiến triển (lần thứ hai) và mở phiếu AD-36"
note = (f"Review: tám lượt dùng {total} phút, trung bình {mean}; {commits} commit kể từ `ba98a5c`, {docs_only} chỉ sửa tài liệu; cam kết bớt script chốt của review lần trước không được làm ({scripts} script mới, {lines} dòng). "
        f"Ba việc làm ngay: dụng cụ chốt dùng chung tmp/run_close.py (từ chối con số không rõ nguồn), {lessons} bài học chuyển sang docs/AMC-AUTO-DEV-LESSONS.md, dừng đo benchmark trên model 0,5B; sau AD-36 sang M3. "
        f"AD-36: mở phiếu {brief} trường với số đo nền của AD-25 và AD-35; máy đo lại còn {free} GB đĩa trống; việc tra giá chưa làm. "
        f"Không gọi mô hình ({first} trước, {last} sau), không đổi mã, bộ mặc định không chạy lại. Ghi sổ ở commit {head}. Lượt kế: AD-36 tra giá có nguồn và hoàn tất {fields} trường của XD-02.")
out.write_text(title + "\n" + note + "\n", encoding="utf-8")
print(out.read_text(encoding="utf-8"))
