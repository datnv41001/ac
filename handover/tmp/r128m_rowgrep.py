"""Run 128 (main session), read-only: prints the sentences of ONE ledger row at a Git rev that contain any of the given needles.
Usage: r128m_rowgrep.py <repo> <rev> "<row label prefix>" <needle>..."""
import re, subprocess, sys
repo, rev, label, needles = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
text = subprocess.run(["git", "-C", repo, "show", f"{rev}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")
rows = text.split("\n")
hits = [r for r in rows if r.startswith("| " + label + " |")]
assert len(hits) == 1, len(hits)
row = hits[0]
print(f"row «{label}»: {len(row)} chars")
for sent in re.split(r"(?<=[.;]) ", row):
    if any(n in sent for n in needles):
        print("  •", sent[:int(sys.argv[0] != "" and 600)])
