"""Same approved guide at three synthetic touchpoints. Run with --demo for the handoff."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import sys
import unittest

fixtures = runpy.run_path(str(Path(__file__).with_name("test_editor_claim.py")))
from research.sales_advice.catalog_queue import catalog_followups
from research.sales_advice.editor_claim import ReviewDesk, Refused

scope = fixtures["scope"]
grants = {r: {"roles": [r], "scope": scope} for r in ("editor", "qa", "sales")}


def delivery(case="fixed-missing-line", *, data=None, scope=scope, document="guide-47", product="SET-47"):
    data = fixtures["catalog"](case) if data is None else data
    permissions = {r: {"roles": [r], "scope": scope} for r in grants}
    desk = ReviewDesk(document, product, scope)
    text = fixtures["fixtures"]["engine"].advise(data)["customer_reply"]
    draft = desk.submit(data, scope, text, None, "editor", permissions)
    desk.approve(draft, data, scope, "qa", permissions)
    return desk, draft, data


def plan(rows, permissions=grants):
    return catalog_followups(rows, scope, "sales", permissions)


def demo():
    desk, draft, data = delivery()
    refs = ("content-faq", "landing-doi-chieu", "sales-tu-van")
    before = {ref: desk.receive(draft, data, scope, "sales", grants) for ref in refs}
    after = plan([(ref, desk, draft, data) for ref in refs])
    return {"scope": scope, "before": before, "after": after}


class CatalogQueueTests(unittest.TestCase):
    def test_three_independent_receipts_one_source_check(self):
        result = demo()
        before, after = result["before"], result["after"]
        self.assertEqual(len(before), 3)
        self.assertEqual(after["authorization"], "NONE")
        task, = after["catalog_tasks"]
        self.assertEqual(task["touchpoints"], list(before))
        for ref, sale in before.items():
            self.assertEqual(after["deliveries"][ref]["advice"], sale)
            self.assertEqual(sale["decision"], "PARTIAL")
            self.assertEqual(task["action"], sale["next_actions"][0])
            self.assertEqual(task["edition_sha256"], after["deliveries"][ref]["edition_sha256"])
            self.assertIn("Tổng hợp R", task["action"]["action"])
            self.assertIn("VB-7", task["action"]["action"])
            self.assertNotIn("7 món", sale["customer_reply"])

    def test_complete_measurement_keeps_three_answers_and_zero_catalog_tasks(self):
        d = delivery("fixed-complete")
        result = plan([(x, *d) for x in ("a", "b", "c")])
        self.assertEqual(result["catalog_tasks"], [])
        self.assertTrue(all("VB-7 có 7 món" in row["advice"]["customer_reply"]
                            for row in result["deliveries"].values()))

    def test_source_revision_or_other_order_must_keep_separate_tasks(self):
        original = delivery()
        data = deepcopy(original[2])
        row = data["records"][0]
        row["revision"] = "v4"
        row["record_sha256"] = fixtures["digest"]({k: v for k, v in row.items() if k != "record_sha256"})
        result = plan([("a", *original), ("b", *delivery(data=data)), ("c", *delivery(document="other-guide"))])
        self.assertEqual([t["touchpoints"] for t in result["catalog_tasks"]], [["a"], ["b"], ["c"]])

    def test_other_lot_and_new_product(self):
        f = fixtures["fixtures"]
        rows = []
        for ref, product, lot in [("a", "BOX-86", "lô tím"), ("b", "BOX-86", "lô tím"),
                                  ("c", "BOX-86", "lô vàng"), ("d", "BOX-96", "lô tím")]:
            make = f["rec"]
            records = [make("T", "tổng số món", "16", sku=product, scope=lot),
                       make("A", "số món của SKU CF-3", "2", sku=product, scope=lot),
                       make("R", "danh sách SKU cố định đầy đủ", "CF-3; MC-6", "", sku=product, scope=lot)]
            data = f["input_for"](f["BOTH"].replace("SET-47", product), records)
            rows.append((ref, *delivery(data=data, product=product, document="guide-mixed")))
        tasks = plan(rows)["catalog_tasks"]
        self.assertEqual([(t["product"], t["source_scopes"], t["touchpoints"]) for t in tasks], [
            ("BOX-86", ["lô tím"], ["a", "b"]), ("BOX-86", ["lô vàng"], ["c"]),
            ("BOX-96", ["lô tím"], ["d"])])

    def test_unrelated_question_stays_with_sales(self):
        data = fixtures["catalog"]("fixed-missing-line")
        data["question"] += " Và giá hiện tại bao nhiêu?"
        d = delivery(data=data)
        result = plan([("faq", *d), ("sales", *d)])
        task, = result["catalog_tasks"]
        self.assertEqual(task["action"]["role"], "catalog_owner")
        for row in result["deliveries"].values():
            self.assertEqual({a["role"] for a in row["advice"]["next_actions"]}, {"catalog_owner", "sales"})

    def test_receive_checks_every_reference_even_after_matching_edition(self):
        desk, draft, data = delivery()
        for change in ("text", "source"):
            invalid, current = deepcopy(draft), deepcopy(data)
            if change == "text":
                invalid["text"] += " VB-7 có 7 món."
            else:
                current["records"].pop()
            with self.subTest(change=change), self.assertRaises(Refused):
                plan([("first", desk, draft, data), ("second", desk, invalid, current)])

    def test_each_scope_dimension_is_checked(self):
        for dim in scope:
            other = delivery(scope={**scope, dim: "another"})
            with self.subTest(dimension=dim), self.assertRaisesRegex(Refused, "scope_changed"):
                plan([("ok", *delivery()), ("foreign", *other)])

    def test_revoked_qa_or_sales_permission_is_enforced(self):
        for actor in ("qa", "sales"):
            with self.subTest(role=actor), self.assertRaisesRegex(Refused, "role_denied"):
                plan([("one", *delivery())], {k: v for k, v in grants.items() if k != actor})

    def test_no_overwrite_on_duplicate_touchpoint(self):
        d = delivery()
        with self.assertRaises(ValueError):
            plan([("duplicate", *d), ("duplicate", *d)])

    def test_editing_catalog_draft_cannot_change_received_sales_copy(self):
        result = demo()
        action = result["after"]["catalog_tasks"][0]["action"]
        action["resume_condition"] = "Ghi chú chỉnh sửa nội bộ."
        self.assertEqual(result["after"]["deliveries"]["content-faq"]["advice"],
                         result["before"]["content-faq"])

    def test_hold_without_identified_stock_stays_separate(self):
        d = delivery("breakdown-only")
        result = plan([("a", *d), ("b", *d)])
        self.assertEqual([v["advice"]["decision"] for v in result["deliveries"].values()], ["HOLD"]*2)
        self.assertEqual([t["touchpoints"] for t in result["catalog_tasks"]], [["a"], ["b"]])


if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        print(json.dumps(demo(), ensure_ascii=False, indent=2))
    else:
        unittest.main(verbosity=2)
