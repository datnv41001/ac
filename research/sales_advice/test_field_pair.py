"""Public DEV on coordinated field requests. The three wording factors vary independently."""
from itertools import product
from pathlib import Path
import runpy
import unittest

shared = runpy.run_path(str(Path(__file__).with_name("test_scoped_facts.py")))
fact, run = shared["fact"], shared["run"]
SKU, PRODUCT = "KIT-83", "túi dụng cụ"
CODE, COLOR = "mã khay lắp", "màu lót ngăn vít"
VARIANTS = ("mang vai", "xách tay")


def record(src, field, value, variant, **options):
    return fact(src, field, value, sku=SKU, scope=f"{PRODUCT}, bản {variant}", **options)


def records(variant, conflict):
    other = next(v for v in VARIANTS if v != variant)
    return [
        record("A", CODE, "Ba-31", VARIANTS[0], revision="r2", locator="ô D6"),
        record("B", CODE, "Ge-54", VARIANTS[1], revision="r7", locator="mục K"),
        record("F", CODE, "Tu-90", variant if conflict else other, revision="r5", locator="hàng 18"),
        record("S", COLOR, "xanh trà", VARIANTS[0],
               excerpt="Lót ngăn vít màu xanh trà, chỉ áp dụng cho ngăn gắn nam châm."),
        record("H", COLOR, "nâu quế", VARIANTS[1],
               excerpt="Lót ngăn vít màu nâu quế, chỉ áp dụng cho ngăn gắn nam châm."),
        record("LID", "màu lót nắp", "xám mây", variant),
        record("OLD", CODE, "ZZ-55", variant, state="superseded"),
    ]


def wording(variant, reverse=False, sku_last=False, shared_question=False):
    fields = [COLOR, CODE] if reverse else [CODE, COLOR]
    entity = f"{PRODUCT} {SKU}"
    start = f"Với bản {variant}, " if sku_last else f"Với {entity}, bản {variant}, "
    requests = []
    for i, field in enumerate(fields):
        ref = f" của {entity}" if sku_last and i == 1 else ""
        predicate = "" if shared_question else (" là gì" if field == CODE else " là màu gì")
        requests.append(field + ref + predicate)
    if shared_question:
        return start + "tôi cần ghi " + " và ".join(requests) + ". Hai mục này là gì?"
    return start + " và ".join(requests) + "?"


def dev_matrix():
    for variant, conflict, reverse, sku_last, grouped in product(VARIANTS, (False, True),
            (False, True), (False, True), (False, True)):
        yield variant, conflict, reverse, sku_last, grouped


class FieldPairTests(unittest.TestCase):
    def test_independent_wording_factors(self):
        for variant, conflict, reverse, sku_last, grouped in dev_matrix():
            with self.subTest(variant=variant, conflict=conflict, order=reverse, sku_last=sku_last, grouped=grouped):
                out = run(wording(variant, reverse, sku_last, grouped), *records(variant, conflict))
                self.check_response(out, variant, conflict)

    def check_response(self, out, variant, conflict):
        is_shoulder = variant == VARIANTS[0]
        source, colour_source = ("A","S") if is_shoulder else ("B","H")
        selected = "Ba-31" if is_shoulder else "Ge-54"
        self.assertEqual(out["decision"], "PARTIAL" if conflict else "ANSWER")
        self.assertEqual(sorted(tuple(c["source_ids"]) for c in out["claims"]),
                         sorted([(colour_source,)] if conflict else [(colour_source,), (source,)]))
        self.assertIn("xanh trà" if is_shoulder else "nâu quế", out["customer_reply"])
        self.assertIn("chỉ áp dụng cho ngăn gắn nam châm", out["customer_reply"])
        self.assertNotIn("xám mây", out["customer_reply"])
        self.assertNotIn("Tu-90", out["customer_reply"])
        self.assertNotIn("ZZ-55", out["customer_reply"])
        task, = out["next_actions"]
        if not conflict:
            self.assertEqual(task["role"], "sales")
            self.assertIn(selected, out["customer_reply"])
            self.assertEqual(out["missing"], [])
            return
        self.assertNotIn(selected, out["customer_reply"])
        self.assertEqual(task["role"], "catalog_owner")
        for token in (variant, CODE, "Tu-90 [F · Tổng hợp F · r5 · hàng 18]",
                      "Ba-31 [A · Tổng hợp A · r2 · ô D6]" if is_shoulder else "Ge-54 [B · Tổng hợp B · r7 · mục K]"):
            self.assertIn(token, task["action"])
        self.assertNotIn(COLOR, task["action"])
        self.assertIn("phiếu", task["resume_condition"])
        self.assertIn(variant, task["resume_condition"])

    def test_missing_accessory_does_not_borrow_another_colour(self):
        rows = [r for r in records(VARIANTS[0], False) if r["source_id"] != "S"]
        out = run(wording(VARIANTS[0], True, True, True), *rows)
        self.assertEqual((out["decision"], [c["source_ids"] for c in out["claims"]]), ("PARTIAL", [["A"]]))
        self.assertIn(COLOR, out["next_actions"][0]["action"])

    def test_longer_missing_code_is_not_shortened(self):
        q = wording(VARIANTS[0], True, True, True).replace(CODE, CODE+" phụ")
        out = run(q, *records(VARIANTS[0], False))
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["S"]])
        self.assertIn(CODE+" phụ", out["next_actions"][0]["action"])

    def test_disputed_colour_does_not_become_a_claim(self):
        docs = records(VARIANTS[0], False) + [record("X", COLOR, "lam đậm", VARIANTS[0])]
        out = run(wording(VARIANTS[0], True, True, True), *docs)
        self.assertEqual((out["decision"], [c["source_ids"] for c in out["claims"]]), ("PARTIAL", [["A"]]))
        task, = out["next_actions"]
        self.assertEqual(task["role"], "catalog_owner")
        for value in ("lam đậm", "xanh trà"):
            self.assertIn(value, task["action"])
            self.assertNotIn(value, out["customer_reply"])

    def test_unknown_sku_and_ambiguous_variants_are_closed(self):
        q = wording(VARIANTS[0], True, True, True)
        for text in (q.replace(SKU,"ZZ-83"), q.replace("bản mang vai","bản mang vai hay bản xách tay")):
            with self.subTest(text=text):
                out = run(text, *records(VARIANTS[0], False))
                self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))

    def test_grouping_never_grants_policy(self):
        req = shared["helpers"]["input_for"](wording(VARIANTS[0], True, True, True), records(VARIANTS[0], False))
        req["policy"]["authority"] = "other"
        out = shared["helpers"]["engine"].advise(req)
        self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))

    def test_other_neutral_list_forms(self):
        first = f"{PRODUCT} {SKU}, bản xách tay"
        for q in (f"{first}, vui lòng cho biết: {COLOR} cùng với {CODE}, lần lượt là gì?",
                  f"Với bản xách tay, cho mình biết {CODE} và {COLOR} của {PRODUCT} ({SKU})?",
                  f"{first}, tôi muốn biết {COLOR}; {CODE}. Các trường trên lần lượt là gì?",
                  f"{first}, {COLOR} là màu gì? Còn {CODE} là gì?"):
            with self.subTest(q=q):
                self.check_response(run(q, *records(VARIANTS[1], True)), VARIANTS[1], True)

    def test_extra_condition_is_not_an_empty_recap(self):
        q = wording(VARIANTS[0], True, True, True).replace("Hai mục này là gì?", "Giá hiện tại bao nhiêu?")
        out = run(q, *records(VARIANTS[0], True))
        self.check_independent_colour(out)
        self.assertEqual(sorted(a["role"] for a in out["next_actions"]), ["catalog_owner", "sales"])
        catalog, = [a for a in out["next_actions"] if a["role"] == "catalog_owner"]
        self.assertIn("Tu-90", catalog["action"])
        self.assertIn("Ba-31", catalog["action"])

    def check_independent_colour(self, out):
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["S"]])

    def test_no_claim_from_other_sku_or_ineligible_source(self):
        docs = [r for r in records(VARIANTS[0], True) if r["source_id"] != "F"]
        docs.append(fact("FOREIGN", CODE, "Tu-90", sku="KIT-830", scope=f"{PRODUCT}, bản mang vai"))
        self.check_response(run(wording(VARIANTS[0], True, True, True), *docs), VARIANTS[0], False)

    def test_included_only_requires_an_explicit_source_link(self):
        q = wording(VARIANTS[0], True, True, True).replace(COLOR, COLOR+" đi kèm")
        out = run(q, *records(VARIANTS[0], False))
        self.assertEqual((out["decision"], [c["source_ids"] for c in out["claims"]]), ("PARTIAL", [["A"]]))

    def test_reordering_documents_keeps_the_ticket_and_claims(self):
        docs = records(VARIANTS[0], True)
        q = wording(VARIANTS[0], True, True, True)
        self.assertEqual(run(q, *docs), run(q, *reversed(docs)))

    def test_scope_or_code_intentionally_unresolved_is_not_filled_from_other_rows(self):
        docs = [r for r in records(VARIANTS[1], False) if r["source_id"] != "B"]
        out = run(wording(VARIANTS[1], True, True, True), *docs)
        self.assertEqual((out["decision"], [c["source_ids"] for c in out["claims"]]), ("PARTIAL", [["H"]]))
        self.assertNotIn("Ba-31", out["customer_reply"])
        self.assertNotIn("Tu-90", out["next_actions"][0]["action"])


if __name__ == "__main__":
    unittest.main()
