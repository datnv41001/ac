# r123m_modelphrases.py — run 123 (main session): how each journal row of the window speaks about model calls (read-only).
# Usage: r123m_modelphrases.py <archive>
import re, sys
A = open(sys.argv[1], encoding="utf-8").read().split("\n")
ROW = re.compile(r"^\| (2026-12-\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ([^|]+?) \| (.*?) \| ([^|]*) \| ([^|]*) \| ([^|]*) \|$")
rows = [l for l in A if ROW.match(l) and l.count(" | ") == 5][:8][::-1]
for n, l in enumerate(rows, 115):
    hits = [l[max(0, m.start() - 70):m.end() + 60] for m in re.finditer(r"gọi mô hình", l)]
    print(n, "|", len(hits), "|", " || ".join(h.replace("\n", " ") for h in hits[:3]))
