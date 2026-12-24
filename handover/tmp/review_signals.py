"""Print the review signals of a first-return document from journey evidence (read-only).

Usage: review_signals.py <after-run.json>
"""

import json
import sys
from collections import Counter
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
studio = data["studio"]
print("quality_issues:", json.dumps(studio["quality_issues"], ensure_ascii=False)[:600])
print("findings outcomes:", dict(Counter(row["outcome"] for row in data["findings"])), "of", len(data["findings"]))
print("finding sample:", json.dumps(data["findings"][:3], ensure_ascii=False)[:400])
print("groups keys:", {group: sorted(fields) for group, fields in studio["groups"].items()})
print("attempt keys:", [sorted(attempt) for attempt in data["attempts"]][:1])
print("raw_output keys per attempt:", [sorted(attempt.get("raw_output") or {}) for attempt in data["attempts"]])
for attempt in data["attempts"]:
    print(" ", attempt["skill"], attempt.get("input_tokens"), attempt.get("output_tokens"), "reported", attempt.get("reported"))
print("model_values_in_preview:", len(data["model_values_in_preview"]))
print("content_digest:", data["document"]["content_digest"], "status", data["document"]["status"])
