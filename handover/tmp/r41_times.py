"""Every clock time in the lines this run added to the four documents, with a little context on each side."""
import re, subprocess, sys
repo = sys.argv[1]
docs = ["docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"]
diff = subprocess.run(["git", "-C", repo, "diff", "-U0", "--", *docs], capture_output=True, text=True, encoding="utf-8").stdout
added = [line[1:] for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++")]
found = {}
for line in added:
    for m in re.finditer(r"\d\d:\d\d", line):
        found.setdefault(m.group(0), []).append(line[max(0, m.start() - 45):m.end() + 45])
for time, contexts in sorted(found.items()):
    print(time, "x", len(contexts))
    for text in dict.fromkeys(contexts):
        print("    ", text)
