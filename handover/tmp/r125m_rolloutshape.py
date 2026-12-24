"""Run 125 (main session): the SHAPE of a model-io rollout file (keys and short values only; no content printed), plus every
line that holds a usage block: timestamp, the usage numbers. Read-only.
Usage: r125m_rolloutshape.py <rollout jsonl> <out>"""
import json
import re
import sys
from pathlib import Path

path, out = Path(sys.argv[1]), Path(sys.argv[2])
ID = re.compile(r"(agent_|sess(?:ion)?_|subagent_agent_)[0-9a-f-]{8,}")
lines = []
raw_lines = path.read_bytes().decode("utf-8", errors="replace").split("\n")
lines.append(f"{path.name}: {len(raw_lines)} split elements")


def short(node, depth=0):
    if isinstance(node, dict):
        return "{" + ", ".join(f"{k}: {short(v, depth + 1)}" if depth < 1 else k for k, v in list(node.items())[:25]) + "}"
    if isinstance(node, list):
        return f"[{len(node)} x {short(node[0], depth + 1) if node else ''}]"
    if isinstance(node, str):
        return "str" if len(node) > 60 else repr(ID.sub(r"\1<id>", node))
    return repr(node)


def usages(node, path, found):
    if isinstance(node, dict):
        if any(key for key in node if key in ("input_tokens", "prompt_tokens", "inputTokens", "promptTokens")):
            found.append((path, node))
        for key, value in node.items():
            usages(value, f"{path}.{key}", found)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            usages(value, f"{path}[{index}]", found)


rows = []
for number, raw in enumerate(raw_lines, 1):
    if not raw.strip():
        continue
    try:
        event = json.loads(raw)
    except ValueError:
        lines.append(f"--- line {number}: not JSON ({len(raw)} chars)")
        continue
    if number <= 2:
        lines.append(f"--- line {number}: {short(event)[:1500]}")
    found = []
    usages(event, "$", found)
    stamps = [v for k, v in event.items() if isinstance(v, str) and re.match(r"20\d\d-\d\d-\d\dT", v)]
    rows.append((number, stamps[:1], [(p, {k: v for k, v in u.items() if isinstance(v, (int, float))}) for p, u in found]))
for number, stamps, found in rows[:3] + rows[-3:]:
    lines.append(f"   line {number} stamps {stamps} usage blocks: {found}")
lines.append(f"lines with usage blocks: {sum(1 for r in rows if r[2])} of {len(rows)}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(len(lines), "lines ->", out.name)
