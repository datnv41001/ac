# r122m_phrase_count.py — run 122 (main session): count a phrase per document and per row head (read-only).
# Usage: r122m_phrase_count.py <repo> <phrase>
import sys
from pathlib import Path
repo, phrase = Path(sys.argv[1]), sys.argv[2]
for name in ("docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"):
    rows = (repo / name).read_text(encoding="utf-8").split("\n")
    hits = [(n, row) for n, row in enumerate(rows, 1) if phrase in row]
    print(name, "| rows with the phrase:", len(hits), "| occurrences:", sum(row.count(phrase) for _, row in hits))
    for n, row in hits:
        i = row.index(phrase)
        print("   line", n, "| head:", row[:50], "| …", row[max(0, i - 110):i + len(phrase) + 60].replace("\n", " "))
