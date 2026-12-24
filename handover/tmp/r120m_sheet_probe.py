import sys
from pathlib import Path
led = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
start = next(i for i, r in enumerate(led) if r.startswith("### AD-59 · "))
end = next(i for i in range(start + 1, len(led)) if led[i].startswith(("### ", "## ")))
sheet = {led[i][2:4].strip(". "): led[i] for i in range(start, end) if led[i].startswith("| ") and led[i][2:4].strip(". ").isdigit()}
for n in ("1", "2", "3", "4", "12", "13"):
    print(f"\n[{n}] {sheet[n][:1500]}")
f8 = sheet["8"]
i = f8.index("Bổ sung ở lượt 117")
print("\n[8 run 117]", f8[i:i+1700])
print("\n[8 head]", f8[:1360])
