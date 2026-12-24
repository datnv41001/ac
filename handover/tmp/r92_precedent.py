"""Run 92: width of fields 10 and 11 of the sheets opened by earlier runs (precedent for the review caps), read from Git.
Usage: r92_precedent.py <repo> <commit> <item heading prefix>..."""
import re
import subprocess
import sys

repo, commit, *heads = sys.argv[1:]
text = subprocess.run(["git", "-C", repo, "show", f"{commit}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True).stdout.decode("utf-8")
for head in heads:
    i = text.index(head)
    j = text.index("\n### ", i + 1) if "\n### " in text[i + 1:] else len(text)
    block = text[i:j]
    for line in block.split("\n"):
        m = re.match(r"^\| (10|11)\. ", line)
        if m:
            s = line.rstrip()
            body = " | ".join(s[2:-1].split(" | ")[1:])
            print(f"{head[:12]} | field {m.group(1)} | body chars {len(body)}")
