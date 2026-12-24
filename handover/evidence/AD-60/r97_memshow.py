import sys
from pathlib import Path
text = Path(sys.argv[1]).read_text(encoding="utf-8")
note, index = text.split("\n\n===== INDEX =====\n", 1)
state = next(l for l in note.split("\n") if l.startswith("- Current state after run "))
cut = state.index("Owner decisions still open:")
head, carried = state[:cut], state[cut:]
iline = next(l for l in index.split("\n") if l.startswith("- [AMC project location & env caveats]("))
pointer = iline[iline.index("«state»"):iline.index("«/state»")]
order = next(l for l in note.split("\n") if l.startswith("- Next run order written in the ledger after "))
history = next(l for l in note.split("\n") if l.startswith("- History kept below: "))
out = []
def wrap(s, w=1400):
    return [s[i:i + w] for i in range(0, len(s), w)]
out.append("### STATE HEAD (" + str(len(head)) + " chars)"); out += wrap(head)
out.append("### CARRIED changed sentences")
for needle in ("AD-36 close time", "the «Chờ chủ dự án» row of section 0", "decision row of run 94", "Field 11 of the AD-60 sheet"):
    i = carried.index(needle)
    out.append("  …" + carried[max(0, i - 40):i + 520] + "…")
out.append("### ORDER"); out.append(order)
out.append("### HISTORY head"); out.append(history[:330])
out.append("### POINTER (" + str(len(pointer)) + " chars)"); out += wrap(pointer)
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("ok", len(out))
