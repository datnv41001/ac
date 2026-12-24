# r123m_fieldgrowth.py — run 123 (main session): lengths of the AD-59 sheet fields 10 and 11 at a list of commits (read-only).
# Usage: r123m_fieldgrowth.py <repo> <commit> [<commit> ...]
import re, subprocess, sys
repo, commits = sys.argv[1], sys.argv[2:]
def rows(commit):
    led = subprocess.run(["git", "-C", repo, "show", f"{commit}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
    s = next(i for i, r in enumerate(led) if r.startswith("### AD-59 · "))
    e = next(i for i in range(s + 1, len(led)) if led[i].startswith(("### ", "## ")))
    return {re.match(r"^\| (\d+)\. ", led[i]).group(1): led[i] for i in range(s, e) if re.match(r"^\| \d+\. ", led[i])}, led, s
prev = None
for c in commits:
    r, led, s = rows(c)
    subj = subprocess.run(["git", "-C", repo, "log", "-1", "--format=%s", c], capture_output=True, encoding="utf-8", check=True).stdout[:70]
    line = f"{c}: field 10 = {len(r['10'])}, field 11 = {len(r['11'])}, field 8 = {len(r['8'])} | {subj}"
    if prev:
        line += f" | growth 10 +{len(r['10']) - len(prev['10'])}, 11 +{len(r['11']) - len(prev['11'])}, 8 +{len(r['8']) - len(prev['8'])}"
    print(line)
    prev = r
print("--- field 11 text at the last commit (the tail after «Lượt 122:» is the model of a progress note):")
i = prev["11"].find("Lượt 120:")
print(prev["11"][i:i + 700] if i >= 0 else prev["11"][-700:])
