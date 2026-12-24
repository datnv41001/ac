import re, sys
from pathlib import Path
d = Path(sys.argv[1]).read_text(encoding="utf-8")
for name, body in re.findall(r"^(FIELD \d+)[^\n:]*: « (.*) »$", d, re.M):
    print(name, len(body), len(body.replace("{TIME}", "00:45")))
