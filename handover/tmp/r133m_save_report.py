"""Run 133 (main session): saves the final report of one read-only agent of this run from the application's agent folder (the path is read
from the agents json, never typed) verbatim to tmp/agent-133-<role>.txt; the agent id and the session name must not stand in the copy.
Refuses to overwrite a different copy. Prints size and sha256 only.
Model: tmp/r132m_save_report.py.
Usage: r133m_save_report.py <W> <role> [target name]"""
import hashlib
import json
import re
import sys
from pathlib import Path

W, role = Path(sys.argv[1]), sys.argv[2]
NAMES = {"reader": "read"}
agents = json.loads((W / "tmp" / "r133m-usage-agents.json").read_text(encoding="utf-8"))
meta_path = Path(agents[role]["meta"])
meta = json.loads(meta_path.read_bytes().decode("utf-8"))
assert meta["status"] == "completed", ("the agent is not completed", role, meta.get("status"))
output = meta_path.with_name("output.txt")
assert output.exists(), "the agent folder holds no output.txt"
data = output.read_bytes()
text = data.decode("utf-8", errors="replace")
assert meta["agentId"] not in text and "sess_subagent_" not in text and "sess_75dbaddb" not in text, "an id stands in the report"
assert not re.search(r"agent_[0-9a-f]{8}-[0-9a-f]{4}-", text), "the shape of an agent id stands in the report"  # names like «agent_meta» are keys of a facts file, not ids
target = W / "tmp" / (sys.argv[3] if len(sys.argv) > 3 else f"agent-133-{NAMES.get(role, role)}.txt")  # the reader's report is filed as agent-133-read.txt; a later report of the same agent under its own name
if target.exists():
    assert target.read_bytes() == data, "the verbatim copy exists with another content"
else:
    target.write_bytes(data)
print("copied", output.name, "->", target.name, "|", len(data), "bytes | sha256", hashlib.sha256(data).hexdigest())
print("tool uses of the agent (metadata):", meta["totalToolUseCount"], "| tokens:", meta["totalTokens"], "| ms:", meta["totalDurationMs"])
