import re, sys
from pathlib import Path
s = Path(sys.argv[1]).read_text(encoding="utf-8").strip()
print("bullet chars:", len(s), "| CRLF:", "\r" in s)
for needle in ("Counters now", "(1) OPEN RECORD DEFECTS", "(2) PAGE FACTS", "(3) NEXT (run 119)", "(4) Tools of run 118", "(5) LESSONS OF THE TURN",
               "`r118.py` (tests-and-mutations", "LESSONS OF RUN 118: (a)", "NEW from the read of run 118"):
    pos = [m.start() for m in re.finditer(re.escape(needle), s)]
    print(f"\n== {needle!r} x{len(pos)}")
    for p in pos:
        print(f"   @{p}: …{s[max(0, p - 60):p + 420]}…")
