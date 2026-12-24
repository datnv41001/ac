"""Run 116: the sentences that stand more than once in the checkpoint paragraph of the ledger at HEAD (the reader of run 116 found
four standing sentences twice and an orphan marker «(4) quy tắc giữ nguyên:»). Computed by command from the committed file; the
result is written to tmp/r116-dupes.json and read by the records script, which removes the second occurrence of each.
Usage: r116_dupes.py <repo at 462654e or with the sheet commit of run 116> <out json>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, out = sys.argv[1], sys.argv[2]
text = subprocess.run(["git", "-C", repo, "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, check=True).stdout.decode("utf-8")
rows = [line for line in text.split("\n") if line.startswith("**Checkpoint cho lượt kế")]
assert len(rows) == 1, len(rows)
row = rows[0]
parts = re.split(r"(?<=[.;?!]) (?=[A-ZÀ-Ỹ`(\[*$«“])", row)
seen, dupes = {}, []
for part in parts:
    if len(part) >= 60:
        seen[part] = seen.get(part, 0) + 1
dupes = [part for part, n in seen.items() if n > 1]
marker = row.count("(4) quy tắc giữ nguyên:")
result = {"checkpoint_chars": len(row), "parts": len(parts), "duplicates": dupes, "counts": [seen[d] for d in dupes], "orphan_marker": marker}
Path(out).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
print(f"checkpoint {len(row)} chars, {len(parts)} parts; sentences standing more than once: {len(dupes)} {result['counts']}; orphan marker {marker}")
for d in dupes:
    print(f"  x{seen[d]} ({len(d)}): {d[:110]}…")
