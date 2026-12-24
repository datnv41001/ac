"""The changed ledger lines with the nearest heading above each: section 8 changes must sit in the AD-05 brief only."""
import re, subprocess, sys
repo = sys.argv[1]
diff = subprocess.run(["git", "-C", repo, "diff", "-U0", "--", "docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8").stdout
rows = open(repo + "/docs/AMC-AUTO-DEV-LEDGER.md", encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
changed = []
for m in re.finditer(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", diff, re.M):
    changed += list(range(int(m.group(1)), int(m.group(1)) + int(m.group(2) or 1)))
briefs = []
for n in changed:
    heading = next((rows[k] for k in range(n, -1, -1) if rows[k].startswith(("### ", "## "))), "?")
    briefs.append((n + 1, heading[:44], rows[n][:34]))
for item in briefs:
    print("  line", item[0], "|", item[1], "|", item[2])
print("briefs touched by changed lines:", sorted({item[1][:9] for item in briefs if item[1].startswith("###")}))
