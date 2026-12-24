"""Run 111: provisional inputs for a dry run of the closing script while the reader still runs (never used for the real write)."""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
T = Path(sys.argv[1])
(T / "r111-ledger-read-provisional.txt").write_text("LINES READ: 515\nPROVISIONAL: the reader has not answered yet.\nNOTES FOR THE NEXT WRITER\nprovisional\n", encoding="utf-8", newline="\n")
now = datetime.now(timezone.utc)
(T / "r111-agent-meta-provisional.json").write_text(json.dumps({"totalTokens": 0, "totalToolUseCount": 0, "totalDurationMs": 0, "completedAt": now.isoformat()}), encoding="utf-8")
(T / "r111-remarks-provisional.json").write_text(json.dumps({"total": 0, "true": 0, "not_errors": 0, "known": 0, "text": "PROVISIONAL: no remark checked yet.", "short": "PROVISIONAL."}, ensure_ascii=False), encoding="utf-8", newline="\n")
print("provisional inputs written")
