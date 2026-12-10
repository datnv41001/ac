"""The planning harness must surface missing business decisions and charter drift."""
import json
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
tool = runpy.run_path(str(ROOT / "scripts/work_order_context.py"))
load_routes, build = tool["load_routes"], tool["build_context"]


class WorkOrderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.routes = load_routes(ROOT)
        cls.product = json.loads((ROOT / "docs/examples/work-order-product.json").read_bytes())
        cls.agency = json.loads((ROOT / "docs/examples/work-order-agency.json").read_bytes())

    def test_charter_coverage(self):
        self.assertEqual(set(self.routes), {f"WF-{i:02}" for i in range(1, 25)})
        self.assertEqual(len({m for r in self.routes.values() for m in r["modules"]}), 49)
        self.assertEqual(len({a for r in self.routes.values() for a in r["roles"]}), 37)

    def test_every_workflow_can_prepare_a_draft(self):
        for key, route in self.routes.items():
            with self.subTest(workflow=key):
                step = dict(self.product["workflows"][0], workflow=key, lead_role=next(iter(route["roles"])))
                plan = build(dict(self.product, workflows=[step]), self.routes)
                self.assertEqual(plan["route"][0]["approval_and_errors"], route["approval_and_errors"])
                self.assertIn("acceptance_owner", plan["open_decisions"])
                self.assertEqual(plan["authorization"], "NONE")

    def test_product_handoffs(self):
        plan = build(self.product, self.routes)
        self.assertEqual([r["workflow"] for r in plan["route"]], ["WF-16", "WF-07", "WF-13", "WF-20"])
        self.assertIn("ai-solutions-consultant", plan["route"][-1]["roles"])
        self.assertIn("MKT-15", plan["route"][0]["modules"])
        self.assertIn("VB-7", plan["brief"]["acceptance"])
        self.assertIn("VB-7", plan["route"][-1]["proposed_handoff"]["deliver"])
        self.assertIn("need_receipt", plan["open_decisions"])
        self.assertEqual(plan["status"], "DRAFT_FOR_REVIEW")

    def test_agency_delivery_and_budget_control(self):
        plan = build(self.agency, self.routes)
        self.assertIn("ai-cost-capacity-analyst", plan["route"][-1]["roles"])
        self.assertIn("budget_approval", plan["open_decisions"])
        self.assertEqual(plan["brief"]["value_hypothesis"], self.agency["value_hypothesis"])

    def test_all_references_still_need_verification(self):
        brief = dict(self.product, **{k: "example reference" for k in tool["DECISIONS"]})
        plan = build(brief, self.routes)
        self.assertFalse(plan["open_decisions"])
        self.assertEqual(plan["authorization"], "NONE")
        self.assertEqual(plan["status"], "DRAFT_FOR_REVIEW")

    def test_empty_optional_reference_remains_open(self):
        plan = build(dict(self.product, scope=" ", mode="individual"), self.routes)
        self.assertIn("scope", plan["open_decisions"])
        self.assertNotIn("scope", plan["references_supplied_for_review"])

    def test_invalid_briefs(self):
        stage = self.product["workflows"][0]
        for delta in ({"workflows": []}, {"workflows": [stage, stage]}, {"workflows": [dict(stage, workflow="WF-25")]},
                      {"workflows": [dict(stage, lead_role="ai-invented")]},
                      {"workflows": [dict(stage, ready_when="")]},
                      {"job": " "}, {"mode": "production"}, {"authorization": "granted"},
                      {"budget_approval": True}):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                build(dict(self.product, **delta), self.routes)

    def test_distinct_revision_can_return_to_previous_department(self):
        revision = dict(self.product["workflows"][0], deliver="Phiếu xác minh bổ sung đúng lô.",
                        lead_role="ai-managing-director")
        brief = dict(self.product, workflows=[*self.product["workflows"], revision])
        result = build(brief, self.routes)
        self.assertEqual(len(result["route"]), 5)
        note, = result["staffing_review"]
        self.assertEqual((note["step"], note["proposed_lead"]), (5, "ai-managing-director"))
        self.assertEqual(result["authorization"], "NONE")

    def test_scoped_exception_handoff_does_not_grant_execution(self):
        catalog = {"owner_role": "ai-product-marketing-gtm",
                   "resolve": "Xác minh số lượng của một SKU đúng lô.",
                   "continue_with": "Sales trả tổng đã xác nhận."}
        step = dict(self.product["workflows"][-1], on_blocked=catalog)
        plan = build(dict(self.product, workflows=[step]), self.routes)
        self.assertEqual(plan["route"][0]["proposed_handoff"]["on_blocked"], catalog)
        self.assertEqual(plan["authorization"], "NONE")
        self.assertIn("acceptance_owner", plan["open_decisions"])

    def test_incomplete_or_unauthorized_exception_description(self):
        valid = {"owner_role": "ai-market-researcher", "resolve": "Xác minh nguồn.",
                 "continue_with": "Tiếp tục phần đã có căn cứ."}
        for value in (None, "retry", {}, dict(valid, owner_role="unknown"), dict(valid, resolve=" "),
                      dict(valid, continue_with=False), dict(valid, authorization="granted")):
            step = dict(self.product["workflows"][0], on_blocked=value)
            with self.subTest(value=value), self.assertRaises(ValueError):
                build(dict(self.product, workflows=[step]), self.routes)

    def test_exception_does_not_duplicate_work(self):
        stage = self.product["workflows"][0]
        extra = dict(stage, on_blocked={"owner_role": "ai-product-marketing-gtm",
                     "resolve": "Kiểm nguồn.", "continue_with": "Giữ phần đủ căn cứ."})
        with self.assertRaisesRegex(ValueError, "identical handoff"):
            build(dict(self.product, workflows=[stage, extra]), self.routes)

    def test_drift_fails_before_planning(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("workflow", "role", "charter", "work", "routing"):
                dest = root / tool["REFERENCES"][name]
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / tool["REFERENCES"][name], dest)
            for key, original, changed in (
                ("routing", "business-development commercial-proposal-specialist", "made-up-role"),
                ("workflow", "commercial signoff", "automatic signoff"),
                ("work", "| WF-07 Content Calendar |", "| REMOVED Content Calendar |"),
            ):
                with self.subTest(key=key):
                    path = root / tool["REFERENCES"][key]
                    content = path.read_text(encoding="utf-8")
                    self.assertIn(original, content)
                    path.write_text(content.replace(original, changed, 1), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_routes(root)
                    path.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
