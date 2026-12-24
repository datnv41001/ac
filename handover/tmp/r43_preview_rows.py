"""Each changed row of a closing preview with only the changed span, plus 70 characters of context on each side.
Usage: r43_preview_rows.py <preview txt> <repo> <out txt>"""
import sys
preview, repo, out = sys.argv[1:4]
def rows(path):
    return open(path, encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
docs = {"LEDGER": rows(repo + "/docs/AMC-AUTO-DEV-LEDGER.md"), "ARCHIVE": rows(repo + "/docs/AMC-AUTO-DEV-ARCHIVE.md"),
        "LESSONS": rows(repo + "/docs/AMC-AUTO-DEV-LESSONS.md")}
section, lines = None, []
for line in rows(preview):
    if line in ("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"):
        section = line
        continue
    if section is None or not line.strip():
        continue
    if section == "PROBLEMS":
        lines.append("PROBLEM " + line)
        continue
    doc = docs[section]
    if line in doc:
        continue
    head = line[:38]
    old = [row for row in doc if row[:38] == head]
    if not old:
        lines.append(f"[{section}] NEW LINE: {line}")
        continue
    before = old[0]
    start = 0
    while start < min(len(before), len(line)) and before[start] == line[start]:
        start += 1
    end = 0
    while end < min(len(before), len(line)) - start and before[-1 - end] == line[-1 - end]:
        end += 1
    lines.append(f"[{section}] …{line[max(0, start - 70):start]}⟦{line[start:len(line) - end]}⟧{line[len(line) - end:len(line) - end + 60]}…  (old span {len(before) - end - start} chars, new span {len(line) - end - start} chars)")
open(out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print("changed rows", len(lines))
