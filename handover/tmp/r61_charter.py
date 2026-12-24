"""Run 61 (closing M3), read only: count the charter in the repo. Roles and workflows come from the catalog files; module codes are
counted as the distinct codes of the form ABC-99 in the three charter documents. No file of the repo is changed.
Usage: r61_charter.py <repo> <out json>"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
roles = json.loads((repo / "catalog" / "agent_roles.json").read_text(encoding="utf-8"))
workflows = json.loads((repo / "catalog" / "workflows.json").read_text(encoding="utf-8"))
CODE = re.compile(r"\b[A-Z]{2,4}-\d{2}\b")
MODULE = re.compile(r"\b(?:SAA|AGY|MKT|AIO|PRD|SAL|CSM|FIN|LGL|DAT|INT|PLT|GOV|OPS|HRM|COR|DES|RES)-\d{2}\b")
docs = {}
for name in ("AMC-MASTER-INSTRUCTIONS.md", "AMC-WORK-BREAKDOWN.md", "PRODUCT_SPEC_V1.md"):
    text = (repo / "docs" / name).read_text(encoding="utf-8")
    found = MODULE.findall(text)
    docs[name] = {"distinct_codes": len(set(CODE.findall(text))), "module_codes": len(set(found)), "module_prefixes": dict(Counter(code.split("-")[0] for code in set(found))),
                  "specification_only": text.count("specification_only")}
result = {
    "roles": len(roles), "roles_by_status": dict(Counter(role.get("status") for role in roles)),
    "workflows": len(workflows), "workflows_by_status": dict(Counter(workflow.get("status") for workflow in workflows)),
    "role_ids_with_tools": sorted(role["id"] for role in roles if role.get("tools")),
    "documents": docs,
}
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("roles", result["roles"], result["roles_by_status"], "| workflows", result["workflows"], result["workflows_by_status"])
for name, facts in docs.items():
    print(name, facts)
