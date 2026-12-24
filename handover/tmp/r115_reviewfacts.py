"""Run 115: print (1) the newest management review of archive part A (review 13, written by run 107) in full; (2) the rule text of the
ledger about reviews (section 5 paragraph starting «**Review quản trị.**»); (3) the item row of AD-59; (4) the lines of section 9 that
state the criteria of the current stage; (5) the journal rows of the eight runs since review 13 (107 to 114), each cut to its first
and last 900 characters; (6) the decision rows of archive part B that name AD-59 or SAA-05.
usage: r115_reviewfacts.py <repo> <out>"""
import re
import subprocess
import sys

repo, out = sys.argv[1], sys.argv[2]


def git(*args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")


arc, led = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n"), git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
L = []
starts = [n for n, line in enumerate(arc) if line.startswith("**Review quản trị")]
L.append(f"##### (1) reviews in part A: {len(starts)} blocks at lines {[n + 1 for n in starts][:16]}")
a = starts[0]
b = next((n for n in range(a + 1, len(arc)) if arc[n].startswith(("**Review quản trị", "## ", "| Ngày | Việc quyết |"))), a + 40)
L.append(f"newest review: lines {a + 1} to {b}; characters {sum(len(x) for x in arc[a:b])}")
L += arc[a:b]
L.append("##### (2) rule text of the ledger on reviews")
L.append(next(line for line in led if line.startswith("**Review quản trị.**")))
L.append("##### (3) item row AD-59")
L.append(next(line for line in led if line.startswith("| AD-59 |")))
L.append("##### (4) section 9: paragraphs naming the stage criteria (first 1200 characters each)")
s9 = next(i for i, line in enumerate(led) if line.startswith("## 9. "))
s10 = next(i for i, line in enumerate(led) if line.startswith("## 10. "))
for line in led[s9:s10]:
    if line.startswith("**Tiêu chí") or line.startswith("**M3 chốt"):
        L.append(f"[{line[:40]}] len {len(line)}")
        L.append(line[:1200])
L.append("##### (5) journal rows of runs 107 to 114 (head 900 and tail 500 characters)")
for n, line in enumerate(arc):
    if re.match(r"^\| 2026-12-1[45], \d\d:\d\d đến \d\d:\d\d \| ", line) and ("review quản trị lần thứ 13" in line[:400] or "lượt 108" in line[:300] or "AD-60" in line[:60]):
        L.append(f"--- archive line {n + 1} | len {len(line)} | separators {line.count(' | ')}")
        L.append("HEAD: " + line[:900])
        L.append("TAIL: " + line[-500:])
L.append("##### (6) decision rows of part B naming AD-59 or SAA-05")
in_b = False
for n, line in enumerate(arc):
    if line.startswith("## B."):
        in_b = True
    elif line.startswith("## C."):
        in_b = False
    if in_b and line.startswith("| 20") and ("AD-59" in line or "SAA-05" in line):
        L.append(f"--- archive line {n + 1} | len {len(line)}")
        L.append(line[:1500])
open(out, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print(len(L), "lines written")
