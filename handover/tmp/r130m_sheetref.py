"""Run 130 (main session, read-only): field lengths of the sheets of earlier OPENING runs, by command on Git (never typed):
AD-59 at its opening commit 462654e (run 115), AD-56 at the opening commit of run 76, AD-60 and AD-57 at theirs, AD-35 at HEAD.
Usage: r130m_sheetref.py <repo> <item> <rev>"""
import re
import subprocess
import sys

repo, item, rev = sys.argv[1], sys.argv[2], sys.argv[3]
text = subprocess.run(["git", "-C", repo, "show", f"{rev}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, check=True).stdout.decode("utf-8")
m = re.search(rf"^### {item} · .*$", text, re.M)
assert m, (item, rev)
block = text[m.start():]
nxt = re.search(r"^### |^## ", block[10:], re.M)
block = block[: nxt.start() + 10] if nxt else block
rows = re.findall(r"^\| (\d+)\. [^|]+ \| (.*) \|$", block, re.M)
assert [int(n) for n, _ in rows] == list(range(1, 16)), [n for n, _ in rows]
lens = {int(n): len(v) for n, v in rows}
print(f"{item} at {rev}: heading «{block.splitlines()[0][:90]}»")
print("  field lengths:", " ".join(f"{n}:{lens[n]}" for n in range(1, 16)))
print("  field 10:", lens[10], "| field 11:", lens[11], "| five long fields 6+10+11+14+15:", lens[6] + lens[10] + lens[11] + lens[14] + lens[15], "| all:", sum(lens.values()))
