"""Run 102, read-only: print EVERY change of EVERY changed row of a dry-run preview against the committed documents, so that the
whole difference is read before the write (the preview itself holds only the changed lines, whole).
For each changed ledger row: the common prefix and the common suffix are cut off (they are identical by construction), the rest
is the middle; every passage of the middle is printed with context, and the coverage says how much of the middle is equal.
New rows and the new archive and lesson lines are printed whole.
Usage: r102_changes.py <repo> <preview> <out>"""
import difflib
import subprocess
import sys
from pathlib import Path

repo, preview, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
text = preview.read_text(encoding="utf-8").split("\n")
blocks, name = {}, None
for line in text:
    if line in ("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"):
        name = line
        blocks[name] = []
    elif name:
        blocks[name].append(line)
assert set(blocks) == {"LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"}, sorted(blocks)


def committed(doc):
    return subprocess.run(["git", "-C", str(repo), "show", "HEAD:" + doc], capture_output=True, text=True, encoding="utf-8",
                          check=True).stdout.replace("\r\n", "\n").split("\n")


def cut(old, new):
    """Lengths of the common prefix and of the common suffix (they never overlap)."""
    top = min(len(old), len(new))
    pre = 0
    while pre < top and old[pre] == new[pre]:
        pre += 1
    suf = 0
    while suf < top - pre and old[-1 - suf] == new[-1 - suf]:
        suf += 1
    return pre, suf


res, changed, added, same = [], [], [], 0
for doc, block in (("docs/AMC-AUTO-DEV-LEDGER.md", "LEDGER"),):
    old = committed(doc)
    used = set()
    for new in [line for line in blocks[block] if line.strip()]:
        hits = [i for i, line in enumerate(old) if line[:24] == new[:24] and i not in used]
        note = ""
        if len(hits) > 1:
            # The sheet rows («| 10. Acceptance criteria |» and its sisters) open every sheet of the ledger: the row with the
            # longest common prefix and suffix is the one this new line was made from.
            scored = sorted((sum(cut(old[i], new)), i) for i in hits)
            hits = [scored[-1][1]]
            note = (f"   (the 24-character label opens {len(scored)} committed rows; compared with committed line {hits[0] + 1}, "
                    f"the one with the longest common prefix and suffix {scored[-1][0]}; the next best {scored[-2][0]})")
        if not hits:
            added.append(new[:24])
            res.append(f"##### NEW ROW {new[:40]!r} ({len(new)} chars) — whole:")
            res.append(new)
            continue
        used.add(hits[0])
        if old[hits[0]] == new:
            same += 1
            res.append(f"##### ROW UNCHANGED?! {new[:40]!r}")
            continue
        before = old[hits[0]]
        changed.append(new[:24])
        pre, suf = cut(before, new)
        om, nm = before[pre:len(before) - suf], new[pre:len(new) - suf]
        res.append(f"##### CHANGED ROW {new[:40]!r}: {len(before)} -> {len(new)} chars; common prefix {pre}, common suffix {suf}; "
                   f"middle {len(om)} -> {len(nm)} chars")
        if note:
            res.append(note)
        ops = [op for op in difflib.SequenceMatcher(None, om, nm, autojunk=False).get_opcodes()]
        equal = sum(i2 - i1 for tag, i1, i2, j1, j2 in ops if tag == "equal")
        res.append(f"   passages of the middle: {sum(tag != 'equal' for tag, *_ in ops)}; equal inside the middle: {equal} of {len(nm)} new chars")
        for tag, i1, i2, j1, j2 in ops:
            if tag == "equal":
                continue
            lead, tail = nm[max(0, j1 - 70):j1], nm[j2:j2 + 70]
            res.append(f"   [{tag}] …{lead}>>>{nm[j1:j2]}<<<{tail}…" + (f"  (was: {om[i1:i2]!r})" if i2 > i1 else ""))
            if i2 > i1 and (i2 - i1) > 60:
                res.append(f"       was, whole: {om[i1:i2]}")
        if len(nm) > 300 or len(om) > 300:
            # A long middle is read whole, in order, not reassembled from its passages.
            res.append("   OLD MIDDLE, WHOLE: " + om)
            res.append("   NEW MIDDLE, WHOLE: " + nm)
        # The equal passages of the middle are identical, so nothing outside the printed passages differs.
        for tag, i1, i2, j1, j2 in ops:
            if tag == "equal":
                assert om[i1:i2] == nm[j1:j2], (tag, i1, i2, j1, j2)
        assert new[pre:len(new) - suf] == nm and before[pre:len(before) - suf] == om and new[:pre] == before[:pre] and new[len(new) - suf:] == before[len(before) - suf:]
res.append(f"##### LEDGER SUMMARY: {len(changed)} changed rows {changed}; {len(added)} new rows {added}; unchanged {same}")
res.append("===== ARCHIVE (new lines, whole)")
res += [line for line in blocks["ARCHIVE"] if line.strip()]
res.append("===== LESSONS (new lines, whole)")
res += [line for line in blocks["LESSONS"] if line.strip()]
res.append("===== PROBLEMS: " + str([line for line in blocks["PROBLEMS"] if line.strip()]))
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print(len(res), "lines;", out.stat().st_size, "bytes;", len(changed), "changed rows;", len(added), "new rows")
