# r123m_wording.py — run 123 (main session): what the journal rows of the window say about wording faults and rehearsals (read-only).
# Usage: r123m_wording.py <archive>
import re, sys
A = open(sys.argv[1], encoding="utf-8").read().split("\n")
ROW = re.compile(r"^\| (2026-12-\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ([^|]+?) \| (.*?) \| ([^|]*) \| ([^|]*) \| ([^|]*) \|$")
rows = [l for l in A if ROW.match(l) and l.count(" | ") == 5][:8][::-1]
for n, l in enumerate(rows, 115):
    for m in re.finditer(r"câu chữ|lỗi chữ|bản xem trước|lần tập dượt|lần chạy thử script chốt", l):
        print(n, "|", l[max(0, m.start() - 90):m.end() + 90].replace("\n", " "))
