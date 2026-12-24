import sys
from pathlib import Path
s = Path(sys.argv[1]).read_text(encoding="utf-8")
i = s.index("FIXES = []")
print(ascii(s[i:i+160]))
t = Path(sys.argv[2]).read_text(encoding="utf-8")
j = t.index("FIXES = []")
print(ascii(t[j:j+120]))
