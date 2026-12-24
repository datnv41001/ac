"""Run 108, read-only: which lines of the reading file changed between two dry runs (first 150 characters of each differing line),
then whole texts of the rows this edit touched, read from the current preview.
Usage: r108_reread.py <reading file of the earlier dry run> <reading file now> <preview> <out>"""
import difflib
import sys
from pathlib import Path

old, new, preview, out = (Path(sys.argv[i]) for i in range(1, 5))
a, b = old.read_text(encoding="utf-8").split("\n"), new.read_text(encoding="utf-8").split("\n")
L = ["== lines of the reading file that differ (number, tag, first 150 characters)"]
for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
    if tag == "equal":
        continue
    L.append(f"[{tag}] old {i1 + 1}-{i2} -> new {j1 + 1}-{j2}")
    L += [f"   old: {line[:150]}" for line in a[i1:i2]]
    L += [f"   new: {line[:150]}" for line in b[j1:j2]]
text = preview.read_text(encoding="utf-8").split("\n")
rows = [r for r in text[text.index("LEDGER") + 2:] if r.strip() and not r.startswith("PROBLEMS")]
L.append("== whole rows of the preview")
for prefix in ("| Fingerprint runtime |", "| Lượt trước |", "| Lịch |"):
    hit = [r for r in rows if r.startswith(prefix)]
    if not hit:
        L.append(f"--- {prefix} not among the changed rows")
        continue
    row = hit[0]
    L.append(f"--- {prefix} ({len(row)} chars)")
    L.append(row)
cp = next(r for r in rows if r.startswith("**Checkpoint"))
for marker in ("Còn ghi để chủ dự án hoặc lần rà 32 sau quyết", "Lịch: ứng dụng báo"):
    at = cp.index(marker)
    L.append(f"--- checkpoint from «{marker[:24]}» ({len(cp)} chars; marker at {at}, count {cp.count(marker)}; 430 characters)")
    L.append(cp[at:at + 430])
for marker in ("| 10. Acceptance criteria |", "| AD-60 |", "| Kế tiếp |"):
    row = next(r for r in rows if r.startswith(marker))
    L.append(f"--- tail of {marker[:22]} ({len(row)} chars; last {900 if marker.startswith('| 10') else 520} characters)")
    L.append(row[-(900 if marker.startswith("| 10") else 520):])
for marker in ("| 2026-12-15, 07:03 đến", "| Tài liệu module `docs/INFLUENCE-OPERATIONS.md`, cây", "156. "):
    row = next(r for r in rows if r.startswith(marker))
    L.append(f"--- whole: {marker} ({len(row)} chars)")
    L.append(row)
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("reading lines old/new:", len(a), len(b), "| output lines:", len(L))
