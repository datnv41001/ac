"""Run 115: print (1) the sentence about management reviews of the row «Milestone»; (2) the first 1100 characters of the row «Sàn test»;
(3) the last 2600 characters of the row «Kế tiếp», split at «; Lượt NNN (».
Usage: r115_rows2.py <repo>"""
import re
import subprocess
import sys

repo = sys.argv[1]
led = subprocess.run(["git", "-C", repo, "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
ms = next(line for line in led if line.startswith("| Milestone |"))
print("MILESTONE sentences about reviews:")
for m in re.finditer(r"Review quản trị sau tám lượt có tiến triển: lần thứ \d+ viết ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, .+? \(lưu trữ phần A\)\.", ms):
    print(" ", m.group(0))
print("MILESTONE characters:", len(ms), "| sentences (split at '. '):", ms.count(". "))
san = next(line for line in led if line.startswith("| Sàn test |"))
print("SAN head:", san[:1100])
kn = next(line for line in led if line.startswith("| Kế tiếp |"))
tail = kn.rstrip()
assert tail.endswith(" |")
cut = tail.rindex("; Lượt 114 (") + 2
print("KE TIEP characters:", len(kn), "| last segment characters:", len(tail[cut:-2]), "| segments:", len(re.findall(r"; Lượt \d+ \(", kn)))
print("KE TIEP last segment:", tail[cut:-2])
print("KE TIEP before last segment (last 500):", tail[cut - 2 - 500:cut - 2])
