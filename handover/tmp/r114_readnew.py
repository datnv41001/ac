"""Run 114: (1) adjacent doubled words in the ledger rows this run changes (at HEAD and in the preview), with their context, so that
an old doubled word is told from a new one; (2) the new texts of the archive in full (journal row, «Kết quả», «Thách thức dành cho
người phản biện»), wrapped. usage: r114_readnew.py <repo> <preview> <out>"""
import re
import subprocess
import sys
from pathlib import Path

repo, preview, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
led = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
text = Path(preview).read_text(encoding="utf-8")
LED_NEW, ARCH_NEW = text.split("\n\nLEDGER\n\n")[1].split("\n\nARCHIVE\n\n")
DOUBLE = re.compile(r"([^\s|]{3,})\s+\1", re.UNICODE)
L = ["##### (1) doubled words"]
for label, lines in (("HEAD", led), ("preview", LED_NEW.split("\n"))):
    for line in lines:
        for m in DOUBLE.finditer(line):
            L.append(f"{label} [{line[:28]}] «{m.group(0)}»: …{line[max(0, m.start() - 90):m.end() + 90]}…")
L.append(f"(end of doubled-word list)")
L.append("##### (2) new archive texts in full")
for line in ARCH_NEW.split("\n"):
    if line.startswith(("**Kết quả.**", "**Thách thức dành cho người phản biện.**")) or "| AD-60 | Đóng `AD-60` ở mức L3 trong lab: lượt ghi" in line:
        L.append(f"--- [{line[:40]}] len {len(line)} | separators {line.count(' | ')}")
        L.append(line)
out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
print(len(L), "lines written")
