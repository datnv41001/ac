"""Does the C3 skill request carry tool definitions? Read-only. Usage: ad34_tools_check.py <repo> <ad25 run json> <out>"""
import json, re, sys
from pathlib import Path
repo, run_json, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
lines = []
source = (repo / "app/c3_skill_library.py").read_text(encoding="utf-8")
body_keys = sorted(set(re.findall(r'"(\w+)":', source)))
lines.append(f"app/c3_skill_library.py: string keys named in the file = {body_keys}")
lines.append(f"app/c3_skill_library.py: lines naming tools/functions/tool_choice = {[m.group(0) for m in re.finditer(r'\b(tools|functions|tool_choice|function_call)\b', source)][:10]}")
run = json.loads(run_json.read_text(encoding="utf-8"))
attempts = run["attempts"]
shapes = {}
for attempt in attempts:
    body = attempt.get("body") or {}
    shapes[attempt.get("skill") or attempt.get("stage") or "?"] = sorted(body)
lines.append(f"request body keys per attempt in AD-25 run 1: {shapes}")
lines.append(f"attempt keys: {sorted(attempts[0])}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
