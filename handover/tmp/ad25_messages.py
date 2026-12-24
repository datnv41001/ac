"""Print the saved request messages of one run of the AD-25 journey (read-only).

Usage: ad25_messages.py <run json> [skill filter]
"""

import json
import sys
from pathlib import Path

run = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
wanted = sys.argv[2] if len(sys.argv) > 2 else ""
for attempt in run["attempts"]:
    if wanted and wanted not in attempt["skill"]:
        continue
    print("=" * 20, run["number"], attempt["skill"], "input", attempt["input_digest"][:12], "tokens", attempt.get("input_tokens"))
    for index, message in enumerate(attempt.get("messages") or []):
        content = message.get("content") if isinstance(message.get("content"), str) else json.dumps(message.get("content"), ensure_ascii=False)
        print(f"--- message {index} role={message.get('role')} keys={sorted(message)} chars={len(content or '')}")
        for line in (content or "").splitlines():
            print("   ", line[:230])
