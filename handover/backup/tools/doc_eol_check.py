"""Report line endings and brace placeholders of docs, HEAD versus working tree.

Usage: doc_eol_check.py <repo> <file> [<file> ...]
"""

import re
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
PLACEHOLDER = re.compile(r"\{[A-Za-z_][A-Za-z_0-9]*(\[[^\]]*\])?(:[^}]*)?\}")


def report(label, text):
    crlf = text.count("\r\n")
    total = text.count("\n")
    bare = [i + 1 for i, line in enumerate(text.split("\n")[:-1]) if not line.endswith("\r")]
    print(f"  {label}: newlines={total} crlf={crlf} bare_lf_lines={len(bare)} ends_with_newline={text.endswith(chr(10))}")
    for number in bare[:6]:
        print(f"    bare LF at line {number}: {text.split(chr(10))[number - 1][-90:]!r}")


def placeholders(text):
    out = []
    for number, line in enumerate(text.split("\n"), 1):
        for match in PLACEHOLDER.finditer(line):
            out.append((number, match.group(0), line[max(0, match.start() - 28):match.end() + 22]))
    return out


for name in sys.argv[2:]:
    print(name)
    with open(repo / name, newline="") as handle:
        now = handle.read()
    head = subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{name}"], capture_output=True, check=True).stdout.decode("utf-8")
    report("HEAD blob", head)
    report("worktree now", now)
    before, after = placeholders(head), placeholders(now)
    print("  placeholders HEAD:", [(n, p) for n, p, _ in before])
    print("  placeholders now :", [(n, p) for n, p, _ in after])
    for number, token, context in after:
        print(f"    line {number} {token}: …{context}…")
