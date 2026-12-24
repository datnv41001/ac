"""Only the new text of each changed ledger line: for appended rows the part after the old row's content, for replaced rows the whole row."""
import sys
preview, repo = sys.argv[1], sys.argv[2]
old_rows = open(repo + "/docs/AMC-AUTO-DEV-LEDGER.md", encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
def key(line):
    return "|".join(line.split("|")[:2]) + "|" if line.startswith("|") else line[:26]
old = {}
for row in old_rows:
    old.setdefault(key(row), []).append(row)
section = None
for line in open(preview, encoding="utf-8").read().split("\n"):
    if line in ("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"):
        section = line
        continue
    if not line.strip() or line.startswith("r40:"):
        continue
    if section == "LEDGER" and key(line) in old:
        before = old[key(line)][0]
        if line == before:
            continue
        a = 0
        while a < min(len(line), len(before)) and line[a] == before[a]:
            a += 1
        b = 0
        while b < min(len(line), len(before)) - a and line[-1 - b] == before[-1 - b]:
            b += 1
        if a > 200 and a > len(before) - 200:          # appended: show the tail only
            print(f"== {key(line)[:30]} (appended) …{line[a-40:len(line)-b]}")
        else:
            print(f"== {key(line)[:30]} (changed middle)")
            print("   old:", before[max(0, a-60):len(before)-b][:400])
            print("   new:", line[max(0, a-60):len(line)-b][:1500])
    else:
        print(f"== {section} {key(line)[:30]}")
        print("   ", line[:1900])
