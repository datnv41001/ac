"""Run 77: the sentences that differ between the first dry run of the memory note and the second, for reading before the write.
Usage: r77_memory_diff.py <first dry file> <second dry file> <out>"""
import sys
from pathlib import Path


def parts(path):
    note, index = Path(path).read_text(encoding="utf-8").split("\n\n===== INDEX =====\n")
    lines = note.split("\n")
    state = [line for line in lines if line.startswith("- Current state after run 77 (")]
    assert len(state) == 1
    order = [line for line in lines if line.startswith("- Next run order written in the ledger after run 77: ")]
    assert len(order) == 1
    pointer = [line for line in index.split("\n") if line.startswith("- [AMC project location & env caveats](")]
    assert len(pointer) == 1
    return {"STATE": state[0], "ORDER": order[0], "POINTER": pointer[0]}


first, second = parts(sys.argv[1]), parts(sys.argv[2])
out = []
for key in ("STATE", "ORDER", "POINTER"):
    a = [s.strip() for s in first[key].split(". ")]
    b = [s.strip() for s in second[key].split(". ")]
    assert len(a) <= 400 and len(b) <= 400, key
    out.append(f"### {key}: {len(a)} -> {len(b)} sentences; changed sentences of the second dry run")
    out += [s for s in b if s not in a]
    gone = [s for s in a if s not in b]
    out.append(f"### {key}: sentences of the first dry run that are gone ({len(gone)})")
    out += gone
    out.append("")
Path(sys.argv[3]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"{len(out)} lines written")
