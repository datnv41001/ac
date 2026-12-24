"""Run 127 (main session): after the records agent reported — copies its final report from the application's own agent folder (the path is
read from the agents json of this run, never typed) to tmp/agent-127-records-report-verbatim.txt, verbatim; the id and the session name
must not stand in the copy. Refuses to overwrite a different copy. Prints size and sha256 only.
Usage: r127m_records_report.py <W>"""
import hashlib
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
agents = json.loads((W / "tmp" / "r127m-usage-agents.json").read_text(encoding="utf-8"))
meta_path = Path(agents["records"]["meta"])
meta = json.loads(meta_path.read_bytes().decode("utf-8"))
assert meta["status"] == "completed", ("the records agent is not completed", meta.get("status"))
output = meta_path.with_name("output.txt")
assert output.exists(), "the agent folder holds no output.txt"
data = output.read_bytes()
text = data.decode("utf-8", errors="replace")
agent_id = meta["agentId"]
assert agent_id not in text and "sess_subagent_" not in text and "sess_75dbaddb" not in text, "an id stands in the report of the records agent"
target = W / "tmp" / "agent-127-records-report-verbatim.txt"
if target.exists():
    assert target.read_bytes() == data, "the verbatim copy exists with another content"
else:
    target.write_bytes(data)
print("copied", output.name, "->", target.name, "|", len(data), "bytes | sha256", hashlib.sha256(data).hexdigest())
print("tool uses of the agent (metadata):", meta["totalToolUseCount"], "| tokens:", meta["totalTokens"], "| ms:", meta["totalDurationMs"])
