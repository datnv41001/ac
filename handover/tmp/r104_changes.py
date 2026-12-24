"""Run 104: print, for reading, every change of the dry-run preview of the closing of AD-54: the ledger rows (old and new middle,
whole) and the archive lines (a line that continues a committed line of the ledger or of the archive is printed from the point
where it departs from that line; the others whole).
Usage: r104_changes.py <repo> <preview> <out>"""
import re  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

repo, preview, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])

LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"


def committed(doc):
    return subprocess.run(["git", "-C", str(repo), "show", "HEAD:" + doc], capture_output=True, text=True, encoding="utf-8",
                          check=True).stdout.replace("\r\n", "\n").split("\n")


def cut(old, new):
    top = min(len(old), len(new))
    pre = 0
    while pre < top and old[pre] == new[pre]:
        pre += 1
    suf = 0
    while suf < top - pre and old[-1 - suf] == new[-1 - suf]:
        suf += 1
    return pre, suf


text = Path(preview).read_text(encoding="utf-8").split("\n")
blocks, name = {"LEDGER": [], "ARCHIVE": [], "LESSONS": [], "PROBLEMS": []}, None
for line in text:
    if line.strip() in blocks:
        name = line.strip()
        continue
    if line and name:
        blocks[name].append(line)
old, olda = committed(LEDGER), committed(ARCHIVE)
res = []
new_ledger = [line for line in blocks["LEDGER"] if line.strip()]
for new in new_ledger:
    hits = [line for line in old if line[:24] == new[:24]]
    if not hits:
        res.append(f"##### NEW LEDGER ROW ({len(new)} chars) — whole: " + new)
        continue
    scored = sorted((sum(cut(line, new)), line) for line in hits)
    before = scored[-1][1]
    if before == new:
        res.append(f"##### LEDGER ROW UNCHANGED?! {new[:40]!r}")
        continue
    pre, suf = cut(before, new)
    res.append(f"##### LEDGER ROW {new[:40]!r}: {len(before)} -> {len(new)} chars; common prefix {pre}, common suffix {suf}")
    res.append("OLD MIDDLE, WHOLE: " + before[pre:len(before) - suf])
    res.append("NEW MIDDLE, WHOLE: " + new[pre:len(new) - suf])
res.append(f"##### ledger rows changed or new: {len(new_ledger)}; sheet rows left in section 8 that start with `### AD-54 ·`: "
           f"{sum(1 for line in text if line.startswith('### AD-54 ·'))}")
for line in blocks["ARCHIVE"]:
    if not line.strip():
        continue
    stem = line[:60]
    near = [c for c in old + olda if c.startswith(stem) and c != line]
    if near:
        pre, suf = cut(near[0], line)
        res.append(f"##### ARCHIVE LINE that continues a committed line ({len(near[0])} -> {len(line)} chars): " + line[pre:len(line) - suf])
    else:
        res.append(f"##### ARCHIVE LINE ({len(line)} chars) — whole: " + line)
res.append(f"##### archive lines new: {len([line for line in blocks['ARCHIVE'] if line.strip()])}")
res += ["##### LESSON — whole: " + line for line in blocks["LESSONS"] if line.strip()]
res += ["##### PROBLEM: " + line for line in blocks["PROBLEMS"] if line.strip()]
# the ledger rows that disappear from section 8 (the sheet) are listed by their first 70 characters
gone = [line for line in old if line.startswith(("### AD-54 ·", "Phiếu mở lúc 03:32", "Ưu tiên bậc 5 (lỗi chức năng)")) or re.match(r"^\| (?:[1-9]|1[0-5])\. ", line) and "AD-54" in line]
res.append(f"##### sheet lines in HEAD (by their openings): {len(gone)}")
wrapped = []
for line in res:
    while len(line) > 1400:
        wrapped.append(line[:1400])
        line = "    " + line[1400:]
    wrapped.append(line)
Path(out).write_text("\n".join(wrapped) + "\n", encoding="utf-8")
print(len(res), "lines;", sum(len(line) for line in res), "chars")
