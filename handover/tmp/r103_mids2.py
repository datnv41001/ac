"""Run 103: print, whole and in order, the old and the new middle of the ledger rows whose middle the change tool shows only
as passages (rows that share their 24-character label with several committed rows are matched by the longest common prefix and
suffix). Usage: r103_mids2.py <repo> <preview> <out>"""
import subprocess
import sys
from pathlib import Path

repo, preview, out = sys.argv[1:4]
PREFIXES = sys.argv[4:]


def cut(old, new):
    top = min(len(old), len(new))
    pre = 0
    while pre < top and old[pre] == new[pre]:
        pre += 1
    suf = 0
    while suf < top - pre and old[-1 - suf] == new[-1 - suf]:
        suf += 1
    return pre, suf


doc = "docs/AMC-AUTO-DEV-LEDGER.md"
old = subprocess.run(["git", "-C", repo, "show", "HEAD:" + doc], capture_output=True, text=True, encoding="utf-8",
                     check=True).stdout.replace("\r\n", "\n").split("\n")
new = [line for line in Path(preview).read_text(encoding="utf-8").split("\n") if line.strip()]
res = []
for prefix in PREFIXES:
    hits = [line for line in new if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    olds = [line for line in old if line.startswith(prefix)]
    assert len(olds) == 1, (prefix, len(olds))
    pre, suf = cut(olds[0], hits[0])
    res.append(f"##### {prefix!r}: {len(olds[0])} -> {len(hits[0])} chars; common prefix {pre}, common suffix {suf}")
    res.append("OLD MIDDLE, WHOLE: " + olds[0][pre:len(olds[0]) - suf])
    res.append("NEW MIDDLE, WHOLE: " + hits[0][pre:len(hits[0]) - suf])
wrapped = []
for line in res:
    while len(line) > 1400:
        wrapped.append(line[:1400])
        line = "    " + line[1400:]
    wrapped.append(line)
Path(out).write_text("\n".join(wrapped) + "\n", encoding="utf-8")
print(len(res) // 3, "rows;", sum(len(line) for line in res), "chars")
