"""Run 124 (main session): the usage of the four subagents of the run, as metadata copies WITHOUT ids, and the verbatim copy of
the ledger reader's report (its final message) into $W/tmp/agent-124-read.txt. Never prints an agent id.
Writes $W/tmp/r124-reader1-agent-meta.json, r124-code1-agent-meta.json, r124-reader2-agent-meta.json,
       r124-records-agent-meta.json (the fields r124_evidence.py reads).
Usage: r124m_agentmeta.py <agents dir of the session> <W tmp>"""
import json
import shutil
import sys
from pathlib import Path

A, T = Path(sys.argv[1]), Path(sys.argv[2])
FIELDS = ("status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")
rows = []
for d in sorted(A.iterdir()):
    meta = d / "metadata.json"
    if not meta.is_file() or not d.name.startswith("agent_"):
        continue
    try:
        m = json.loads(meta.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        continue
    created = str(m.get("createdAt", ""))
    if created[:10] in ("2026-12-17",) and created[11:13] in ("11", "12"):  # UTC 11:xx-12:xx = local 18:xx-19:xx-20:xx on 17/12
        rows.append((created, d, m))
print("agents of this session created 17/12 local 18:00-21:00 (UTC 11-13):", len(rows))
want = {}
for created, d, m in sorted(rows, key=lambda r: r[0]):
    tools = m.get("totalToolUseCount")
    tokens = m.get("totalTokens")
    print(f"  created {created} | status {m.get('status')} | totalTokens {tokens} | tool uses {tools}")
    local_hour = int(created[11:13]) + 7
    if m.get("status") != "completed" or tokens is None:
        key = "reader1" if "reader1" not in want else ("code1" if "code1" not in want and local_hour <= 19 else None)
    elif tools == 79:
        key = "reader2"
    elif tools == 90:
        key = "records"
    else:
        key = None
    if key and key not in want:
        want[key] = (d, m)
assert sorted(want) == ["code1", "reader1", "reader2", "records"], sorted(want)
for key, (d, m) in want.items():
    out = T / f"r124-{key}-agent-meta.json"
    out.write_text(json.dumps({k: m.get(k) for k in FIELDS}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("written", out.name, "| status", m.get("status"), "| totalTokens", m.get("totalTokens"))
report = want["reader2"][0] / "output.txt"
dest = T / "agent-124-read.txt"
shutil.copyfile(report, dest)
text = dest.read_text(encoding="utf-8", errors="replace")
print("reader report copied:", dest.name, len(text), "chars | starts:", text[:60].replace("\n", " "))
for needle in ("Total characters read: ", "every line 1-"):
    at = text.find(needle)
    print("  ", text[at:at + 110].replace("\n", " ") if at >= 0 else f"«{needle}» NOT FOUND")
