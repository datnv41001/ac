"""Put the late-fire note where the closing script left its placeholder.

The script's string for that part of the archive row lacked the f prefix, so the row holds the literal
text {busy_note}. This rewrites that one place with the note built the same way as the script builds it.

Usage: m1b_fix_note.py <repo> <tally log>
"""

import re
import sys
from pathlib import Path

repo, tally = Path(sys.argv[1]), Path(sys.argv[2])
IDLE = "16:35 đến 18:42"
unfolded = [line for line in tally.read_text().split("\n") if " BLOCKED " in line]
assert len(unfolded) == 1, unfolded
noted = ", ".join(f"{line[11:19]} ({line.split()[1]})" for line in unfolded)
note = (f"Lượt định kỳ đến lúc {noted} gặp khóa của chính lượt này đã quá hai giờ (phiên đứng yên {IDLE}): ghi một dòng BLOCKED và cộng vào bộ đếm, "
        "không gọi run-revoke; lượt này tự kết thúc bằng token của mình. ")
old = "fingerprint không đổi. {busy_note}Đọc lại chuỗi truy nguồn"
for name in ("docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-ROADMAP.md", "HANDOFF.md"):
    with open(repo / name, newline="") as handle:
        text = handle.read()
    left = sorted(set(re.findall(r"\{[a-z_]+\}", text)))
    print(name, "lowercase placeholders:", left)
    if name.endswith("ARCHIVE.md"):
        assert text.count(old) == 1 and text.count("{busy_note}") == 1
        text = text.replace(old, "fingerprint không đổi. " + note + "Đọc lại chuỗi truy nguồn")
        assert "{busy_note}" not in text
        with open(repo / name, "w", newline="") as handle:
            handle.write(text)
print("note written:", note)
