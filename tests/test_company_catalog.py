"""The V2 sales design is reference data, not a registry of callable tools."""
import ast
import json
from pathlib import Path
import re

from agency_fixtures import account
from knowledge_fixtures import accepted

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "catalog" / "company" / "sales_revops.json"


def test_company_catalog_preserves_baseline_and_requires_login(api):
    path = "/api/catalog/company"
    assert api.get(path).status_code in (401, 403)
    owner = account(api, "CompanyCatalog")
    headers = owner["headers"]
    data = accepted(api.get(path, headers=headers))
    baseline, extra = data["baseline"], data["extension"]
    assert data["status"] == extra["status"] == "specification_only"
    assert data["totals"] == {"modules": 55, "roles": 42, "workflows": 30}
    assert baseline["roles"] == accepted(api.get("/api/catalog/roles", headers=headers))
    assert baseline["workflows"] == json.loads((ROOT / "catalog/workflows.json").read_bytes())
    assert owner["email"] not in json.dumps(data)
    assert all("app" not in m and "tests" not in m for m in extra["modules"])
    assert extra["authority"]["external_actions"] is False
    assert all(r["tools"] == [] and r["approval_default"] == "required_for_external_actions" for r in extra["roles"])
    assert api.post(path, headers=headers, json={}).status_code == 405


def test_v2_sales_references_are_closed_and_all_handoffs_have_an_owner():
    extra = json.loads(SPEC.read_bytes())
    charter = (ROOT / "docs/AMC-WORK-BREAKDOWN.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| ((?:SAA|AGY|MKT|AIO)-\d\d) \| ([^|]+?) \|", charter, re.M)
    assert [(m["id"], m["name"]) for m in extra["baseline_modules"]] == rows
    roles = json.loads((ROOT / "catalog/agent_roles.json").read_bytes())
    flows = json.loads((ROOT / "catalog/workflows.json").read_bytes())
    original = {"modules": {key for key, _ in rows}, "roles": {r["id"] for r in roles},
                "workflows": {w["id"].split()[0] for w in flows}}
    used = set()
    for key, refs in original.items():
        assert len(refs) == extra["baseline"][key]
        for item in extra[key]:
            assert item["id"] not in used | refs and item["status"] == "specification_only"
            assert item["extends"] and set(item["extends"]) <= refs
            used.add(item["id"])
    for key in ("modules", "roles"):
        assert {i["id"] for i in extra[key]} == {ref for w in extra["workflows"] for ref in w[key]}
    assert {f"8.{n}" for n in range(1, 10)} <= {sec for m in extra["modules"] for sec in m["sections"]}
    assert sorted(step for w in extra["workflows"] for step in w["section_9_steps"]) == list(range(1, 16))
    for w in extra["workflows"]:
        assert all(w[key] for key in ("trigger", "receiver", "output", "acceptance", "roles", "modules"))
    assert len(set(extra["handoff"]["required"])) == 13
    for module in extra["modules"]:
        assert module["gap"] and module["tests"] and module["app"]
        for path in module["app"]:
            assert path.startswith("app/") and (ROOT / path).is_file()
        for node in module["tests"]:
            file, name = node.split("::")
            assert file.startswith("tests/test_")
            tree = ast.parse((ROOT / file).read_text(encoding="utf-8"))
            assert any(isinstance(f, ast.FunctionDef) and f.name == name for f in tree.body), node


def test_v2_lookup_by_owner_scope_and_flow_cannot_start_work(tmp_path):
    import pytest
    from scripts.work_order_context import company_lookup, load_routes

    routes = load_routes(ROOT)
    for key in ("V2-W02", "V2-R02", "V2-M02"):
        answers = company_lookup(ROOT, key, routes)
        match, = [row for row in answers if row["workflow"] == "V2-W02"]
        assert match["authority"]["external_actions"] is False
        assert match["receiver"] and match["acceptance"] and match["modules"]["V2-M02"]["gap"]
    assert len(routes) == 24 and "V2-W02" not in routes
    with pytest.raises(ValueError, match="Unknown ID"):
        company_lookup(ROOT, "V2-W99", routes)
    draft = json.loads(SPEC.read_bytes())
    role = next(r for r in draft["roles"] if r["id"] == "V2-R02")
    path = tmp_path / SPEC.relative_to(ROOT)
    path.parent.mkdir(parents=True)
    for change in ({"tools": ["send"]}, {"approval_default": "automatic"}):
        original = role.copy()
        role.update(change)
        path.write_text(json.dumps(draft), encoding="utf-8")
        with pytest.raises(ValueError, match="Review"):
            company_lookup(tmp_path, "V2-W02", routes)
        role.update(original)
