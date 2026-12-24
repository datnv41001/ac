"""Run 111: print the status keys of the reader agent's metadata (never its prompt). Usage: r111_agentstatus.py <metadata.json>"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

m = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
keys = ("status", "createdAt", "completedAt", "startedAt", "totalDurationMs", "totalTokens", "totalToolUseCount", "error", "agentType", "model")
print({k: m[k] for k in keys if k in m})
print("other keys:", sorted(k for k in m if k not in keys))
print("now:", datetime.now(timezone.utc).isoformat()[:19])
