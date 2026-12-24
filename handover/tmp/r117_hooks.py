import sys
from pathlib import Path
text = Path(sys.argv[1]).read_text(encoding="utf-8")
for key in ("state after run 116:", "after masking values. (per-run detail:", "17 minutes held", "8 further clauses live in the topic file; 8 of them", "measured between dates. (per-run detail:"):
    i = text.find(key)
    print(repr(key), "count", text.count(key), "context:", repr(text[max(0, i - 60):i + len(key) + 50]) if i >= 0 else None)
