"""Print the model's raw output and the kept document of a first-return record.

Usage: ad01_doc.py <first-return.json> [<first-return.json> ...]
"""

import json
import sys
from pathlib import Path

for name in sys.argv[1:]:
    record = json.loads(Path(name).read_text(encoding="utf-8"))
    print("=== ", name)
    print("keys:", sorted(record))
    for attempt in record["attempts"]:
        raw = attempt.get("raw_output")
        print("-- attempt", attempt.get("skill"), "| raw type:", type(raw).__name__, "| raw chars:", None if raw is None else len(str(raw)))
        print(json.dumps(raw, ensure_ascii=False)[:1800] if not isinstance(raw, str) else raw[:1800])
    print("-- document")
    print(json.dumps(record["document"], ensure_ascii=False, indent=1)[:2500])
    print("-- queue_receipt")
    print(json.dumps(record["queue_receipt"], ensure_ascii=False)[:900])
