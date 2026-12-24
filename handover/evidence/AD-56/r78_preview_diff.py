"""Run 74, read-only: prints the dry-run preview as a review copy. A line that replaces an older line is shown by its changed middle
(the old middle and the new middle) between the kept prefix and the kept suffix; a line that is new is printed whole. Wrapped at 900.
Usage: r74_preview_diff.py <repo> <preview> <out>"""
import difflib
import sys
from pathlib import Path

repo, preview, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
text = preview.read_text(encoding="utf-8")
parts = text.split("\n\nARCHIVE\n\n")
ledger_new = [line for line in parts[0].split("\n")[2:] if line]
rest = parts[1].split("\n\nLESSONS\n\n")
archive_new = [line for line in rest[0].split("\n") if line]
lessons = [line for line in rest[1].split("\n\nPROBLEMS")[0].split("\n") if line]
old = {}
for name in ("AMC-AUTO-DEV-LEDGER.md", "AMC-AUTO-DEV-ARCHIVE.md"):
    for line in (repo / "docs" / name).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n"):
        old.setdefault(line[:48], []).append(line)
out_lines = [text.split("\n")[0], ""]


def wrap(label, line, width=900):
    return [f"{label} | {len(line)} chars"] + [line[k:k + width] for k in range(0, len(line), width)]


def middle(a, b):
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    s = 0
    while s < min(len(a), len(b)) - p and a[len(a) - 1 - s] == b[len(b) - 1 - s]:
        s += 1
    return p, s


for title, lines in (("LEDGER", ledger_new), ("ARCHIVE", archive_new)):
    out_lines.append(f"##### {title}: {len(lines)} new lines")
    for line in lines:
        if line in old.get(line[:48], []):
            out_lines.append(f"(unchanged line listed by the preview: {line[:60]})")
            continue
        same = [o for o in old.get(line[:48], []) if o != line]
        if not same:
            out_lines += wrap("NEW", line)
            continue
        o = max(same, key=lambda cand: difflib.SequenceMatcher(None, cand, line, autojunk=False).quick_ratio())
        p, s = middle(o, line)
        if o[:p] != line[:p] or o[len(o) - s:] != line[len(line) - s:]:
            out_lines += [f"REPLACES (no single common middle) old {len(o)} chars -> new {len(line)} chars"] + wrap("OLD", o) + wrap("NEW", line)
            continue
        out_lines.append(f"CHANGED {line[:44]!r} | prefix kept {p} | suffix kept {s} | old middle {len(o) - p - s} chars -> new middle {len(line) - p - s} chars")
        out_lines.append("  …" + o[max(0, p - 90):p] + "⟦" + o[p:len(o) - s] + "⟧" + o[len(o) - s:len(o) - s + 90] + "…")
        for k in range(p, len(line) - s, 720):
            out_lines.append("  …" + (line[max(0, p - 90):p] + "⟦" if k == p else "  ") + line[k:min(k + 720, len(line) - s)] + ("⟧" + line[len(line) - s:len(line) - s + 90] + "…" if k + 720 >= len(line) - s else ""))
out_lines.append(f"##### LESSONS: {len(lessons)}")
for line in lessons:
    out_lines += wrap("NEW", line)
out_lines.append("##### PROBLEMS")
out_lines.append(text.split("\nPROBLEMS\n")[-1].strip() or "(none)")
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)
