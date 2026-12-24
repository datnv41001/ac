"""Run 129 (main session, read-only): the eight anchors of the documents brief must match EXACTLY ONCE in the real documents at
HEAD, and no NEW text may be there yet. Usage: r129m_briefcheck.py <W>"""
import sys
from pathlib import Path

W = Path(sys.argv[1])
brief = (W / "tmp" / "agent-129-brief-docs.txt").read_text(encoding="utf-8").split("\n")
olds = [line[len("OLD: "):] for line in brief if line.startswith("OLD: ")]
news = [line[len("NEW: "):] for line in brief if line.startswith("NEW: ")]
assert len(olds) == 8 and len(news) == 8, (len(olds), len(news))
docs = {}
for name in ("BILLING-OPERATIONS.md", "IMPLEMENTATION_STATUS.md", "PR9-TRACEABILITY.md"):
    raw = (W / "main" / "docs" / name).read_bytes()
    docs[name] = raw.decode("utf-8").replace("\r\n", "\n")
    print(f"{name}: {len(docs[name].split(chr(10))) - 1} lines, CR bytes {raw.count(b'\r')}, eol {'CRLF' if b'\r\n' in raw else 'LF'}")
owner = ["BILLING-OPERATIONS.md"] * 3 + ["IMPLEMENTATION_STATUS.md"] * 4 + ["PR9-TRACEABILITY.md"]
bad = 0
for index, (old, new, name) in enumerate(zip(olds, news, owner), 1):
    count = docs[name].count(old)
    number = docs[name][:docs[name].index(old)].count("\n") + 1 if count == 1 else 0
    print(f"D{index} {name}: OLD matches {count} time(s) at line {number}; OLD {len(old)} chars")
    bad += count != 1
for needle in ("`AD-59` đang làm", "(đang làm, chưa đóng", "Chưa làm:", "trước khi đóng ở mức L3"):
    print(f"stale needle «{needle}»: " + ", ".join(f"{n} {t.count(needle)}" for n, t in docs.items()))
print("ANCHORS OK" if not bad else f"ANCHOR FAULTS: {bad}")
