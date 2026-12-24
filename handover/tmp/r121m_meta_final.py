# r121m_meta_final.py — run 121, main session: put the FINAL totals of the records agent into its usage copy
# (tmp/r121-records-agent-meta.json). The agent parked at the main session's request; its metadata file carries no totals, so
# the numbers are quoted verbatim from the <usage> block of its last task notification:
#   <subagent_tokens>65031991</subagent_tokens> <tool_uses>245</tool_uses> <duration_ms>6118585</duration_ms>
# (an earlier notification of the same agent carried 64611254 tokens / 4759326 ms; the final one counts).
import json, sys
from pathlib import Path

path = Path(sys.argv[1])
meta = json.loads(path.read_text(encoding="utf-8"))
assert meta.get("status") == "parked", meta.get("status")
before = {k: meta.get(k) for k in ("totalTokens", "totalToolUseCount", "totalDurationMs", "totalsSource")}
meta["totalTokens"] = 65031991
meta["totalToolUseCount"] = 245
meta["totalDurationMs"] = 6118585
meta["totalsSource"] = "task notification <usage> of the final notification (agent parked at the main session's request): subagent_tokens 65031991, tool_uses 245, duration_ms 6118585"
path.write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print("before:", before)
print("after: ", {k: meta[k] for k in ("status", "totalTokens", "totalToolUseCount", "totalDurationMs")})
