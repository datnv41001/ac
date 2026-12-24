"""Which ledger lines differ from the version read in full at 14:05 (commit f1d52ce), by line number and section."""
import subprocess, sys
repo = sys.argv[1]
read = subprocess.run(["git", "-C", repo, "show", "f1d52ce:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8").stdout.replace("\r\n", "\n").split("\n")
now = open(repo + "/docs/AMC-AUTO-DEV-LEDGER.md", encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
import difflib
def section(rows, i):
    for j in range(i, -1, -1):
        if rows[j].startswith("## "):
            return rows[j][:30]
    return "(head)"
changed, same = [], 0
sm = difflib.SequenceMatcher(None, read, now, autojunk=False)
for tag, a0, a1, b0, b1 in sm.get_opcodes():
    if tag == "equal":
        same += a1 - a0
    else:
        changed += [(tag, section(now, min(b0, len(now) - 1)), (now[b0] if b0 < len(now) and b0 < b1 else "")[:34]) for _ in range(max(1, b1 - b0))]
print("lines read at 14:05:", len(read), "| lines now:", len(now), "| identical lines:", same)
for tag, sec, prefix in changed:
    print("  ", tag, "|", sec, "|", prefix)
archive_old = subprocess.run(["git", "-C", repo, "show", "f1d52ce:docs/AMC-AUTO-DEV-ARCHIVE.md"], capture_output=True, text=True, encoding="utf-8").stdout.replace("\r\n", "\n").split("\n")
archive_now = open(repo + "/docs/AMC-AUTO-DEV-ARCHIVE.md", encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
added = [line for line in archive_now if line not in set(archive_old)]
print("archive lines added since 14:05:", len(added), "| removed:", sum(1 for line in archive_old if line not in set(archive_now) and line.strip()))
for line in added:
    print("  ", line[:230])
