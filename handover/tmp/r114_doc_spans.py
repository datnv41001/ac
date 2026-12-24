"""Run 114: word-level difference of the three documents of the closing between HEAD and the working tree of the clone.
One hunk per changed paragraph (a changed paragraph is one line in these documents); each old/new span is shown with about
45 characters of context on both sides. Old spans are wrapped in [-...-], new spans in {+...+}.
Usage: r114_doc_spans.py <repo>"""
import difflib
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
DOCS = ("docs/INFLUENCE-OPERATIONS.md", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md")
CTX = 45


def read(name):
    return (repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n")


def gitshow(name):
    raw = subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{name}"], capture_output=True, check=True).stdout
    return raw.decode("utf-8").replace("\r\n", "\n")


def context(words, start, end):
    left, budget, i = [], CTX, start - 1
    while i >= 0 and budget >= 0:
        if len(words[i]) + 1 > budget:
            break
        left.insert(0, words[i])
        budget -= len(words[i]) + 1
        i -= 1
    right, budget, j = [], CTX, end
    while j < len(words) and budget >= 0:
        if len(words[j]) + 1 > budget:
            break
        right.append(words[j])
        budget -= len(words[j]) + 1
        j += 1
    return ("…" if i >= 0 else "") + " ".join(left), " ".join(right) + ("…" if j < len(words) else "")


def hunks(a, b):
    out, cur = [], None
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            if cur:
                out.append(tuple(cur))
                cur = None
        elif cur is None:
            cur = [i1, i2, j1, j2]
        else:
            cur[1], cur[3] = i2, j2
    if cur:
        out.append(tuple(cur))
    return out


total_hunks, total_spans, total_lines = 0, 0, 0
for name in DOCS:
    head, now = gitshow(name), read(name)
    hl, nl = head.split("\n"), now.split("\n")
    assert len(hl) == len(nl), (name, len(hl), len(nl))
    print(f"==== {name} | HEAD -> working tree | lines {len(nl)}")
    for i, (h, n) in enumerate(zip(hl, nl), 1):
        if h == n:
            continue
        total_lines += 1
        hw, nw = h.split(" "), n.split(" ")
        hs = hunks(hw, nw)
        total_hunks += len(hs)
        print(f"  line {i}: {len(hs)} hunk(s)")
        for k, (i1, i2, j1, j2) in enumerate(hs, 1):
            old_span, new_span = " ".join(hw[i1:i2]), " ".join(nw[j1:j2])
            total_spans += bool(old_span) + bool(new_span)
            hol, hor = context(hw, i1, i2)
            nol, nor = context(nw, j1, j2)
            print(f"    hunk {k}: old words [{i1}:{i2}] -> new words [{j1}:{j2}]")
            print(f"    old | {hol} [-{old_span}-] {hor}" if old_span else f"    old | (nothing, pure insertion) {hol}")
            print(f"    new | {nol} {{+{new_span}+}} {nor}" if new_span else f"    new | (nothing, pure deletion) {nol}")
print(f"TOTAL: {total_lines} changed lines, {total_hunks} hunks, {total_spans} spans")
