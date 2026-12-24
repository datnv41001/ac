# r123m_kills.py — run 123: the mutation-kill phrases of the journal rows of runs 118 and 121 (read-only).
import re, sys
A = open(sys.argv[1], encoding="utf-8").read().split("\n")
ROW = re.compile(r"^\| (2026-12-\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ([^|]+?) \| (.*?) \| ([^|]*) \| ([^|]*) \| ([^|]*) \|$")
rows = [l for l in A if ROW.match(l) and l.count(" | ") == 5][:8][::-1]
for idx in (3, 6):
    l = rows[idx]
    for m in list(re.finditer(r"(\d+) trên (\d+)", l))[:3]:
        print(115 + idx, "|", l[max(0, m.start() - 50):m.end() + 50])
