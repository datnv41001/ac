"""Same approved guide at three synthetic touchpoints. Run with --demo for the handoff."""
from copy import deepcopy
from itertools import permutations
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


def delivery(case="fixed-missing-line", *, data=None, scope=scope, document="guide-47", product="SET-47",
             reviewer="qa"):
    data = fixtures["catalog"](case) if data is None else data
    permissions = {r: {"roles": [r], "scope": scope} for r in grants}
    permissions[reviewer] = permissions["qa"]
    desk = ReviewDesk(document, product, scope)
    text = fixtures["fixtures"]["engine"].advise(data)["customer_reply"]
    draft = desk.submit(data, scope, text, None, "editor", permissions)
    desk.approve(draft, data, scope, reviewer, permissions)
    return desk, draft, data


def plan(rows, permissions=grants):
    return catalog_followups(rows, scope, "sales", permissions)


def demo():
    desk, draft, data = delivery()
    refs = ("content-faq", "landing-doi-chieu", "sales-tu-van")
    before = {ref: desk.receive(draft, data, scope, "sales", grants) for ref in refs}
    after = plan([(ref, desk, draft, data) for ref in refs])
    return {"scope": scope, "before": before, "after": after}


def authority_demo():
    permissions = deepcopy(grants)
    permissions["landing-qa"] = permissions["qa"]
    sales_source = fixtures["catalog"]("fixed-missing-line")
    for record in sales_source["records"]:
        record["scope"] = "lô vàng"
        record["excerpt"] = record["excerpt"].replace("lô xanh", "lô vàng")
        if record["source_id"] == "R":
            record.update(revision="v4", locator="§4")
            for field in ("raw_value", "excerpt"):
                record[field] = record[field].replace("VB-7", "VC-8")
        record["record_sha256"] = fixtures["digest"]({k: v for k, v in record.items() if k != "record_sha256"})
    faq = ("FAQ", *delivery())
    landing = ("Landing", *delivery(document="landing-guide", reviewer="landing-qa"))
    sales = ("Sales", *delivery(document="sales-guide", data=sales_source))

    def rows():
        yield faq
        del permissions["landing-qa"]
        yield landing
        yield sales

    mixed = plan(rows(), permissions)
    return {"mixed": mixed, "authorized_only": plan([faq, sales], permissions)}


def order_demo(order=("Landing", "Sales", "FAQ")):
    permissions = {**grants, "landing-qa": grants["qa"]}
    sources = {"Landing": delivery(reviewer="landing-qa"), "FAQ": delivery(),
               "Sales": delivery(document="sales-guide")}

    def rows():
        for ref in order:
            yield (ref, *sources[ref])
        del permissions["landing-qa"]

    mixed = plan(rows(), permissions)
    authorized_only = plan([(ref, *sources[ref]) for ref in order if ref != "Landing"], permissions)
    return {"mixed": mixed, "authorized_only": authorized_only}


class CatalogQueueTests(unittest.TestCase):
    def test_queue_order_equals_authorized_only_for_every_arrival_order(self):
        for order in permutations(("Landing", "Sales", "FAQ")):
            with self.subTest(order=order):
                result = order_demo(order)
                mixed, valid = result["mixed"], result["authorized_only"]
                self.assertEqual(mixed["deliveries"].pop("Landing"), {"status": "DENIED"})
                self.assertEqual([t["touchpoints"] for t in valid["catalog_tasks"]],
                                 [[ref] for ref in order if ref != "Landing"])
                self.assertEqual([t["touchpoints"] for t in mixed["catalog_tasks"]],
                                 [t["touchpoints"] for t in valid["catalog_tasks"]])
                self.assertEqual(mixed, valid)

    def test_multiple_shared_tasks_take_order_from_their_first_surviving_references(self):
        permissions = {**grants, "withdrawn": grants["qa"]}
        first, second, third = (delivery(document=name) for name in ("a", "b", "c"))
        authorized = [("third", *third), ("second", *second), ("first", *first), ("second-again", *second)]

        def rows():
            yield ("denied-a", *delivery(document="a", reviewer="withdrawn"))
            yield ("denied-b", *delivery(document="b", reviewer="withdrawn"))
            yield from authorized
            del permissions["withdrawn"]

        mixed = plan(rows(), permissions)
        for ref in ("denied-a", "denied-b"):
            self.assertEqual(mixed["deliveries"].pop(ref), {"status": "DENIED"})
        self.assertEqual([t["touchpoints"] for t in mixed["catalog_tasks"]],
                         [["third"], ["second", "second-again"], ["first"]])
        self.assertEqual(mixed, plan(authorized, permissions))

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

    def test_withdrawn_qa_returns_only_reference_and_denial(self):
        result = plan([("one", *delivery())], {k: v for k, v in grants.items() if k != "qa"})
        self.assertEqual(result["deliveries"], {"one": {"status": "DENIED"}})
        self.assertEqual(result["catalog_tasks"], [])

    def test_landing_denied_other_two_keep_complete_deliveries_and_individual_tasks(self):
        result = authority_demo()
        mixed, valid = result["mixed"], result["authorized_only"]
        self.assertEqual(list(mixed["deliveries"]), ["FAQ", "Landing", "Sales"])
        self.assertEqual(mixed["deliveries"].pop("Landing"), {"status": "DENIED"})
        self.assertEqual(mixed, valid)
        self.assertEqual([t["touchpoints"] for t in mixed["catalog_tasks"]], [["FAQ"], ["Sales"]])
        for component, task in zip(("VB-7", "VC-8"), mixed["catalog_tasks"], strict=True):
            self.assertIn(component, task["action"]["action"])
            self.assertIn(component, task["action"]["resume_condition"])

    def test_global_sales_revocation_returns_no_batch(self):
        d = delivery()
        for when in ("before", "between", "at_release"):
            permissions = deepcopy(grants)
            visited = []
            if when == "before":
                del permissions["sales"]

            def rows():
                visited.append("FAQ")
                yield ("FAQ", *d)
                if when == "between":
                    del permissions["qa"]
                    del permissions["sales"]
                visited.append("Landing")
                yield ("Landing", *d)
                if when == "at_release":
                    del permissions["sales"]
                visited.append("end")

            with self.subTest(when=when):
                with self.assertRaises(Refused) as denied:
                    plan(rows(), permissions)
                self.assertEqual(denied.exception.args, ("role_denied",))
                self.assertEqual(visited, {"before": [], "between": ["FAQ", "Landing"],
                                           "at_release": ["FAQ", "Landing", "end"]}[when])

    def test_only_still_authorized_references_remain_on_shared_task_at_release(self):
        d = delivery()
        other = delivery(reviewer="other-qa")
        permissions = deepcopy(grants)
        permissions["other-qa"] = permissions["qa"]

        def rows():
            yield ("FAQ", *other)
            yield ("Landing", *d)
            yield ("Sales", *other)
            del permissions["qa"]

        result = plan(rows(), permissions)
        self.assertEqual(result["deliveries"]["Landing"], {"status": "DENIED"})
        task, = result["catalog_tasks"]
        self.assertEqual(task["touchpoints"], ["FAQ", "Sales"])
        self.assertEqual(task["action"], result["deliveries"]["Sales"]["advice"]["next_actions"][0])

    def test_revoke_after_last_item_removes_sole_catalog_task_and_all_its_metadata(self):
        permissions = deepcopy(grants)
        d = delivery()

        def rows():
            yield ("seen", *d)
            del permissions["qa"]

        self.assertEqual(plan(rows(), permissions), {
            "status": "DEV_INTERNAL_DRAFT", "authorization": "NONE",
            "deliveries": {"seen": {"status": "DENIED"}}, "catalog_tasks": []})

    def test_unapproved_draft_is_still_an_integrity_failure(self):
        desk, current, data = delivery()
        new = desk.submit(data, scope, current["text"], fixtures["digest"](current["edition"]), "editor", grants)
        with self.assertRaisesRegex(Refused, "approval_missing"):
            plan([("FAQ", *delivery()), ("Landing", desk, new, data)])

    def test_restored_qa_does_not_replay_a_denied_row(self):
        permissions = deepcopy(grants)
        d = delivery()

        def rows():
            removed = permissions.pop("qa")
            yield ("denied", *d)
            permissions["qa"] = removed
            yield ("eligible", *d)

        result = plan(rows(), permissions)
        self.assertEqual(result["deliveries"]["denied"], {"status": "DENIED"})
        self.assertEqual(result["catalog_tasks"][0]["touchpoints"], ["eligible"])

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
    elif sys.argv[1:] == ["--authority-demo"]:
        print(json.dumps(authority_demo(), ensure_ascii=False, indent=2))
    elif sys.argv[1:] == ["--order-demo"]:
        print(json.dumps(order_demo(), ensure_ascii=False, indent=2))
    else:
        unittest.main(verbosity=2)
