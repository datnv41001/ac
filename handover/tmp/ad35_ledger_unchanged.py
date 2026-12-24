"""Which ledger sections changed since the version read in full. Read-only. Usage: ad35_ledger_unchanged.py <repo> <commit read in full>"""
import re, subprocess, sys
repo, base = sys.argv[1], sys.argv[2]
def sections(text):
    out, name = {}, "(preamble)"
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.startswith("## "):
            name = line[:40]
        out.setdefault(name, []).append(line)
    return out
old = sections(subprocess.run(["git", "-C", repo, "show", f"{base}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, check=True).stdout.decode("utf-8"))
new = sections(open(repo + "/docs/AMC-AUTO-DEV-LEDGER.md", encoding="utf-8").read())
changed = [name for name in new if old.get(name) != new[name]]
print("sections changed since", base, ":", changed)
print("sections identical:", len(new) - len(changed), "of", len(new))
