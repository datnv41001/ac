"""Second read for AD-34: the facts the first pass left cut off or could not confirm. Read-only.

Usage: ad34_verify2.py <repo> <out file>
"""

import ast
import json
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = []


def say(fact):
    lines.append(fact)
    print(fact[:1500])


def read(name):
    return (repo / name).read_text(encoding="utf-8")


say("== SCORING.md")
for number, line in enumerate(read("tests/evaluation/c3/SCORING.md").splitlines(), 1):
    if line.strip():
        say(f"{number}: {line.strip()[:200]}")

say("== C3-HOLDOUT-AND-PILOT.md 22-40")
for number, line in enumerate(read("docs/evaluation/C3-HOLDOUT-AND-PILOT.md").splitlines(), 1):
    if 22 <= number <= 40 and line.strip():
        say(f"{number}: {line.strip()[:330]}")

say("== ci.yml 386-418")
for number, line in enumerate(read(".github/workflows/ci.yml").splitlines(), 1):
    if 386 <= number <= 418 and line.strip():
        say(f"{number}: {line.strip()[-230:]}")

say("== kpi holdout shape")
kpi = json.loads(read("tests/evaluation/kpi_integrity/holdout.json"))
say(f"type {type(kpi).__name__}; keys = {sorted(kpi) if isinstance(kpi, dict) else len(kpi)}")
if isinstance(kpi, dict):
    say(json.dumps({key: (f"list[{len(value)}]" if isinstance(value, list) else (f"dict{sorted(value)}" if isinstance(value, dict) else str(value)[:60])) for key, value in kpi.items()}, ensure_ascii=False)[:900])

say("== register headings and rows")
register = read("docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md").splitlines()
section, counts, order = "", {}, []
for line in register:
    if line.startswith("#"):
        section = line.strip()[:70]
    elif line.startswith("| ") and not line.startswith(("| Năng lực", "| ---", "|---", "| Workflow", "| STT", "| Mã")):
        if section not in counts:
            counts[section] = 0
            order.append(section)
        counts[section] += 1
for section in order:
    say(f"{counts[section]} rows under: {section}")
say("first table rows: " + " | ".join(line.strip()[:150] for line in register if line.startswith("| "))[:900])

say("== skill library structure")
source = read("app/c3_skill_library.py")
tree = ast.parse(source)
for node in tree.body:
    if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "PACKS" for target in node.targets):
        keys = [key.value for key in node.value.keys]
        say(f"PACKS keys: {keys}")
        first = node.value.values[0]
        if isinstance(first, ast.Dict):
            say(f"first pack keys: {[k.value for k in first.keys]}")

say("== imports of the offline tools")
for name in (
    "summarize_qualification.py", "compare_repeats.py", "product_qualification_summary.py", "structured_fact_audit.py", "review_packet.py", "score_review.py",
    "verify_receipts.py", "internal_qualification.py", "qualification.py", "run_comparison.py",
):
    path = repo / "tests/evaluation/c3" / name
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
    doc = (ast.get_docstring(tree) or "").replace("\n", " ")[:170]
    say(f"{name}: imports={sorted(imported)} | doc: {doc}")
for name in ("research_instruction_budget.py", "rs01_study.py", "rs02_replay.py"):
    tree = ast.parse((repo / "tests/evaluation" / name).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
    say(f"{name}: imports={sorted(imported)} | doc: {(ast.get_docstring(tree) or '').replace(chr(10), ' ')[:170]}")

say("== tests importing evaluation tooling")
count = 0
for path in sorted((repo / "tests").glob("test_*.py")):
    text = path.read_text(encoding="utf-8", errors="replace")
    if re.search(r"^\s*(from|import)\s+(scripts\.)?(tests\.)?evaluation[\.\s]", text, flags=re.M):
        count += 1
say(f"tests/test_*.py with an import of an evaluation module: {count}")

out.write_text("\n".join(lines) + "\n", encoding="utf-8")
