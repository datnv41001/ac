"""Assemble read-only planning context from the AMC charter and workflow handoffs."""
import argparse
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WF = r"WF-\d{2}"
MODULE = r"(?:SAA|AGY|MKT|AIO)-\d{2}"
ROLE = r"ai-[a-z0-9-]+"
REFERENCES = {
    "workflow": "catalog/workflows.json", "role": "catalog/agent_roles.json",
    "charter": "docs/PRODUCT_SPEC_V1.md", "work": "docs/AMC-WORK-BREAKDOWN.md",
    "routing": "research/sales_advice/WORKFLOWS.md", "status": "docs/IMPLEMENTATION_STATUS.md",
    "mission": "docs/PRODUCT_MISSION.md", "guide": "docs/AMC-WORK-ORDER.md",
}
DECISIONS = {
    "scope": "Chủ dữ liệu xác nhận tenant, client/brand, mục đích và phạm vi.",
    "need_receipt": "Chủ nghiệp vụ xác nhận việc đang cần và đầu mối sử dụng.",
    "source_revision": "Chủ nguồn xác nhận quyền sử dụng đúng revision.",
    "use_window": "Người sử dụng xác nhận ngày hoặc ca dùng thực tế.",
    "acceptance_owner": "Chủ nghiệp vụ chỉ định người có quyền tiếp nhận.",
    "budget_approval": "Chủ ngân sách xác nhận trần công và chi, kể cả khi bằng 0.",
    "baseline_observation": "Ghi cách làm hiện tại, thời gian và công sửa để so sánh.",
}
BRIEF_FIELDS = ("id", "mode", "beneficiary", "job", "deliverable", "acceptance", "value_hypothesis")


def table(path, pattern):
    """Read the existing Markdown rows by their stable leading ID."""
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        match = re.fullmatch(pattern, cells[0])
        if match:
            key = match[1]
            if key in rows or len(cells) < 2 or not all(cells):
                raise ValueError(f"{path.name}: duplicate or incomplete row {key}")
            rows[key] = cells
    return rows


def index(path, pattern):
    rows = {}
    for row in json.loads(path.read_text(encoding="utf-8")):
        key = row["id"].split()[0]
        if not re.fullmatch(pattern, key) or key in rows:
            raise ValueError(f"{path.name}: invalid or duplicate {key}")
        rows[key] = row
    return rows


def same_ids(label, actual, expected):
    present, required = set(actual), set(expected)
    if present != required:
        raise ValueError(f"{label}: missing {sorted(required - present)}, extra {sorted(present - required)}")


def load_routes(root):
    paths = {key: root / name for key, name in REFERENCES.items()}
    workflows = index(paths["workflow"], WF)
    roles = index(paths["role"], ROLE)
    modules = table(paths["charter"], f"({MODULE})")
    charter_flows = table(paths["charter"], f"({WF}) .+")
    jobs = table(paths["work"], f"({WF}) .+")
    owners = table(paths["work"], f"({ROLE})")
    assignments = table(paths["routing"], f"({WF})")
    same_ids("workflow charter", workflows, (f"WF-{i:02}" for i in range(1, 25)))
    same_ids("workflow deliveries", jobs, workflows)
    same_ids("workflow definitions", charter_flows, workflows)
    same_ids("workflow assignments", assignments, workflows)
    same_ids("role duties", owners, roles)
    same_ids("module work items", table(paths["work"], f"({MODULE})"), modules)
    if len(roles) != 37 or len(modules) != 49:
        raise ValueError("Unexpected V1 charter size for roles or modules")
    routes = {}
    used_modules, used_roles = set(), set()
    for key, workflow in workflows.items():
        route = assignments[key]
        fields = ("id", "trigger", "steps", "approval_and_errors")
        if [workflow[field] for field in fields] != charter_flows[key]:
            raise ValueError(f"{key}: charter and catalog disagree on name, trigger, steps or approval")
        if len(route) != 4 or len(jobs[key]) != 4:
            raise ValueError(f"{key}: unexpected workflow table layout")
        module_ids = route[1].split()
        role_ids = ["ai-" + name for name in route[2].split()]
        if len(set(module_ids)) != len(module_ids) or len(set(role_ids)) != len(role_ids):
            raise ValueError(f"{key}: duplicate assignment")
        if set(module_ids) - modules.keys() or set(role_ids) - roles.keys():
            raise ValueError(f"{key}: unknown module or logical role")
        used_modules.update(module_ids)
        used_roles.update(role_ids)
        routes[key] = {
            "workflow": key, "name": workflow["id"], "catalog_status": workflow["status"],
            "trigger": workflow["trigger"], "steps": workflow["steps"],
            "approval_and_errors": workflow["approval_and_errors"], "acceptance_example": jobs[key][3],
            "modules": {m: modules[m][1] for m in module_ids},
            "roles": {r: {"group": roles[r]["group"], "handoff": owners[r][-1],
                          "catalog_status": roles[r]["status"]} for r in role_ids},
        }
    same_ids("module coverage", used_modules, modules)
    same_ids("role coverage", used_roles, roles)
    return routes


def build_context(brief, routes):
    if not isinstance(brief, dict):
        raise ValueError("Expected one JSON brief object")
    unknown = brief.keys() - {*BRIEF_FIELDS, *DECISIONS, "workflows"}
    if unknown:
        raise ValueError(f"Unknown brief fields: {sorted(unknown)}")
    for field in BRIEF_FIELDS:
        if not isinstance(brief.get(field), str) or not brief[field].strip():
            raise ValueError(f"Missing brief text: {field}")
    if brief["mode"] not in ("individual", "agency", "in_house"):
        raise ValueError("Unknown operating mode")
    steps = brief.get("workflows")
    if not isinstance(steps, list) or not steps:
        raise ValueError("Expected proposed workflow handoffs")
    planned = []
    seen = set()
    staffing_review = []
    known_roles = {r for route in routes.values() for r in route["roles"]}
    handoff_fields = {"workflow", "lead_role", "deliver", "to", "ready_when"}
    for step in steps:
        if (not isinstance(step, dict) or not handoff_fields <= step.keys()
                or step.keys() - (handoff_fields | {"on_blocked"})
                or not all(isinstance(step[k], str) and step[k].strip() for k in handoff_fields)):
            raise ValueError("Each handoff needs workflow, lead_role, deliver, to and ready_when")
        key = step["workflow"]
        if key not in routes or step["lead_role"] not in known_roles:
            raise ValueError(f"Unknown workflow or logical role: {key}, {step['lead_role']}")
        if "on_blocked" in step:
            blocked = step["on_blocked"]
            if (not isinstance(blocked, dict) or blocked.keys() != {"owner_role", "resolve", "continue_with"}
                    or not all(isinstance(v, str) and v.strip() for v in blocked.values())):
                raise ValueError(f"{key}: on_blocked needs owner_role, resolve and continue_with")
            if blocked["owner_role"] not in known_roles:
                raise ValueError(f"{key}: unknown role for blocked work: {blocked['owner_role']}")
        # A different exception note does not create a second delivery.
        signature = tuple(sorted((k, step[k]) for k in handoff_fields))
        if signature in seen:
            raise ValueError(f"{key}: identical handoff already present")
        seen.add(signature)
        sequence = len(planned) + 1
        if step["lead_role"] not in routes[key]["roles"]:
            staffing_review.append({"step": sequence, "workflow": key, "proposed_lead": step["lead_role"],
                                    "decision": "Director xác nhận phân công khác ma trận tham chiếu."})
        planned.append({**routes[key], "step": sequence, "proposed_handoff": step})
    pending, supplied = {}, {}
    for key, next_action in DECISIONS.items():
        value = brief.get(key)
        if value is None or (isinstance(value, str) and not value.strip()):
            pending[key] = next_action
        elif isinstance(value, str):
            supplied[key] = value
        else:
            raise ValueError(f"{key}: expected text reference or null")
    return {"status": "DRAFT_FOR_REVIEW", "authorization": "NONE",
            "brief": {key: brief[key] for key in BRIEF_FIELDS},
            "route": planned, "references_supplied_for_review": supplied,
            "open_decisions": pending, "staffing_review": staffing_review, "sources": REFERENCES}


def company_lookup(root, key, routes):
    """Resolve V2 design IDs for planning without adding runnable V1 routes."""
    source = "catalog/company/sales_revops.json"
    spec = json.loads((root / source).read_text(encoding="utf-8"))
    if spec["status"] != "specification_only" or spec["authority"]["external_actions"] is not False:
        raise ValueError("Company design must be read-only")
    modules = {m["id"]: m for m in spec["modules"]}
    roles = {r["id"]: r for r in spec["roles"]}
    result = []
    for flow in spec["workflows"]:
        if key not in (flow["id"], *flow["modules"], *flow["roles"]):
            continue
        assigned = {r: roles[r] for r in flow["roles"]}
        selected = {m: modules[m] for m in flow["modules"]}
        if (any(item["status"] != spec["status"] for item in [flow, *assigned.values(), *selected.values()])
                or any(r["tools"] or r["approval_default"] != "required_for_external_actions" for r in assigned.values())
                or set(flow["extends"]) - routes.keys()):
            raise ValueError("Review the company design before planning")
        result.append({
            "workflow": flow["id"], "catalog_status": spec["status"], "version": spec["version"],
            "name": flow["name"], "trigger": flow["trigger"], "receiver": flow["receiver"],
            "output": flow["output"], "acceptance": flow["acceptance"], "extends": flow["extends"],
            "modules": selected, "roles": assigned, "handoff": spec["handoff"],
            "authority": spec["authority"], "source": source,
        })
    if not result:
        raise ValueError(f"Unknown ID: {key}")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--brief", type=Path, help="UTF-8 JSON proposal")
    mode.add_argument("--coverage", action="store_true", help="verify the charter and its assignments")
    mode.add_argument("--lookup", help="find a workflow, module or logical role by exact ID")
    args = cli.parse_args()
    try:
        routes = load_routes(ROOT)
        if args.brief:
            result = build_context(json.loads(args.brief.read_text(encoding="utf-8-sig")), routes)
        elif args.lookup and args.lookup.startswith("V2-"):
            result = company_lookup(ROOT, args.lookup, routes)
        elif args.lookup is not None:
            result = [r for key, r in routes.items()
                      if args.lookup == key or args.lookup in r["modules"] or args.lookup in r["roles"]]
            if not result:
                raise ValueError(f"Unknown ID: {args.lookup}")
        else:
            result = {"workflows": list(routes),
                      "modules": sorted({m for route in routes.values() for m in route["modules"]}),
                      "roles": sorted({r for route in routes.values() for r in route["roles"]}),
                      "scope": "planning coverage", "sources": REFERENCES}
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError) as exc:
        cli.exit(2, f"Cannot prepare work context: {exc}\n")


if __name__ == "__main__":
    main()
