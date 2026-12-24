"""Run 125 (main session): the usage of the FIRST session of the records agent, read from the application log of 17/12/2026 (the
notification event holds it; the agent folder holds the resumed session only). Prints the lines that hold the numbers, with ids
masked and long strings cut around the number. Read-only.
Usage: r125m_firstsession.py <app log jsonl> <out>"""
import json
import re
import sys
from pathlib import Path

log, out = Path(sys.argv[1]), Path(sys.argv[2])
NEEDLES = ("10028843", "2010962")
ID = re.compile(r"(agent_|sess(?:ion)?_|subagent_agent_)[0-9a-f-]{8,}")
lines = []
for number, raw in enumerate(log.read_bytes().decode("utf-8", errors="replace").split("\n"), 1):
    if not any(n in raw for n in NEEDLES):
        continue
    masked = ID.sub(r"\1<id>", raw)
    lines.append(f"--- log line {number}: {len(raw)} chars")
    for needle in NEEDLES:
        start = masked.find(needle)
        while start >= 0:
            lines.append(f"   [{needle}] …{masked[max(0, start - 700):start + 500]}…")
            start = masked.find(needle, start + 1)
    try:
        event = json.loads(raw)
    except ValueError:
        lines.append("   (not one JSON object)")
        continue

    def walk(node, path):
        if isinstance(node, dict):
            for key, value in node.items():
                walk(value, f"{path}.{key}")
        elif isinstance(node, list):
            for index, value in enumerate(node):
                walk(value, f"{path}[{index}]")
        elif isinstance(node, str) and any(n in node for n in NEEDLES):
            lines.append(f"   at {path} (str, {len(node)} chars)")
        elif isinstance(node, (int, float)) and any(n in str(node) for n in NEEDLES):
            lines.append(f"   at {path} = {node}")

    walk(event, "$")
    lines.append("   top-level keys: " + ", ".join(list(event)[:40]))
out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(len(lines), "lines ->", out.name)
