"""Public synthetic DEV. Both variants are exercised as targets and distractors."""
from pathlib import Path
import runpy
import unittest

shared = runpy.run_path(str(Path(__file__).with_name("test_scoped_facts.py")))
fact, run = shared["fact"], shared["run"]
PRODUCT = "bìa bản nhạc"
SKU = "BIA-62"
FIELD = "mã khớp gấp"
SHOULDER, HAND = "mang vai", "xách tay"


def record(sid, field, value, variant, **options):
    return fact(sid, field, value, sku=SKU, scope=f"{PRODUCT}, bản {variant}", **options)


def question(variant, mixed=True):
    first = f"{PRODUCT} {SKU} bản {variant} dùng {FIELD} nào"
    return first + (" và màu quai đi kèm là màu gì?" if mixed else "?")


def records(conflict=False):
    return [
        record("LOG", FIELD, "Kt-52", SHOULDER, revision="r8", locator="ô E8"),
        record("BOX", FIELD, "Gt-19", SHOULDER if conflict else HAND, revision="r4", locator="dòng 13"),
        record("STR", "màu quai", "đỏ san hô", SHOULDER,
               excerpt="Quai màu đỏ san hô. Chỉ áp dụng cho quai dệt đi kèm."),
        record("GRIP", "màu quai", "lam nhạt", HAND, excerpt="Màu quai là lam nhạt, chỉ áp dụng cho quai đi kèm."),
        record("COVER", "màu bìa", "xám đá", SHOULDER),
        record("HIST", FIELD, "Xt-11", SHOULDER, state="superseded"),
    ]


class VariantTests(unittest.TestCase):
    def test_current_other_variant_is_excluded_in_either_direction(self):
        for variant, code, source, strap in ((SHOULDER,"Kt-52","LOG","STR"), (HAND,"Gt-19","BOX","GRIP")):
            with self.subTest(variant=variant):
                out = run(question(variant), *records())
                self.assertEqual(out["decision"], "ANSWER")
                self.assertEqual([c["source_ids"] for c in out["claims"]], [[source], [strap]])
                self.assertIn(code, out["customer_reply"])
                self.assertIn("đi kèm", out["customer_reply"])
                self.assertNotIn("Xt-11", out["customer_reply"])

    def test_only_same_variant_conflict_is_sent_to_catalog(self):
        docs = records(True) + [record("FOREIGN", FIELD, "Uv-93", HAND)]
        for variant, mixed in ((SHOULDER, True), (SHOULDER, False)):
            with self.subTest(mixed=mixed):
                out = run(question(variant, mixed), *docs)
                self.assertEqual(out["decision"], "PARTIAL" if mixed else "HOLD")
                self.assertEqual([c["source_ids"] for c in out["claims"]], [["STR"]] if mixed else [])
                task, = out["next_actions"]
                self.assertEqual(task["role"], "catalog_owner")
                for value in (SKU, "bản mang vai", "Kt-52 [LOG · Tổng hợp LOG · r8 · ô E8]",
                              "Gt-19 [BOX · Tổng hợp BOX · r4 · dòng 13]"):
                    self.assertIn(value, task["action"])
                for value in ("Uv-93", "Xt-11"):
                    self.assertNotIn(value, task["action"])
                self.assertIn("phiếu", task["resume_condition"])
                self.assertNotIn("Gt-19", out["customer_reply"])
                if mixed:
                    self.assertIn("Chỉ áp dụng cho quai dệt đi kèm", out["customer_reply"])
                self.assertEqual(out, run(question(variant, mixed), *reversed(docs)))

    def test_same_variant_mentioned_twice(self):
        out = run(f"{SKU} bản xách tay dùng {FIELD} nào và với bản xách tay, màu quai đi kèm là màu gì?",
                  *records())
        self.assertEqual(out["decision"], "ANSWER")
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["BOX"], ["GRIP"]])

    def test_two_variants_or_negated_only_cannot_authorize_an_answer(self):
        for selector in ("bản mang vai hay bản xách tay", "bản mang vai và xách tay", "trừ bản xách tay",
                         "không phải bản mang vai", "bản mang vai cỡ lớn"):
            with self.subTest(selector=selector):
                out = run(f"{PRODUCT} {SKU} {selector} dùng {FIELD} nào?", *records())
                self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))

    def test_product_name_alone_cannot_select_a_variant(self):
        out = run(f"{PRODUCT} {SKU} dùng {FIELD} nào?", *records())
        self.assertEqual(out["next_actions"][0]["role"], "customer")
        self.assertEqual(out["claims"], [])

    def test_part_colour_cannot_fall_back_to_colour_of_cover(self):
        docs = [r for r in records() if r["source_id"] != "STR"]
        out = run(question(SHOULDER), *docs)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["LOG"]])
        self.assertNotIn("xám đá", out["customer_reply"])

    def test_included_component_qualifier_requires_evidence(self):
        docs = [r for r in records() if r["source_id"] != "STR"]
        for detail in ("Quai màu tím.", "Quai màu tím. Dành cho quai mua rời, không đi kèm."):
            with self.subTest(detail=detail):
                out = run(question(SHOULDER), *docs, record("SALE", "màu quai", "tím", SHOULDER, excerpt=detail))
                self.assertEqual(out["decision"], "PARTIAL")
                self.assertEqual([c["source_ids"] for c in out["claims"]], [["LOG"]])

    def test_other_variant_does_not_supply_a_missing_code(self):
        out = run(question(SHOULDER), *(r for r in records() if r["source_id"] != "LOG"))
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["STR"]])
        self.assertEqual(out["next_actions"][0]["role"], "catalog_owner")
        self.assertNotIn("Gt-19", out["customer_reply"])

    def test_no_field_prefix_or_case_folded_identifier_fallback(self):
        docs = records() + [record("ALT", FIELD, "kt-52", SHOULDER)]
        out = run(question(SHOULDER, False), *docs)
        self.assertEqual(out["claims"], [])
        self.assertIn("kt-52", out["next_actions"][0]["action"])
        out = run(question(SHOULDER, False).replace(FIELD, FIELD+" phụ"), *records())
        self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))

    def test_field_only_selector_with_an_unrelated_product_noun(self):
        out = run(f"{SKU} phiên bản xách tay có {FIELD} nào?", *records())
        self.assertEqual(out["decision"], "ANSWER")
        self.assertEqual(out["claims"][0]["source_ids"], ["BOX"])

    def test_selector_after_field_or_in_the_middle_does_not_become_part_of_its_name(self):
        for text in (f"{FIELD} của {SKU} bản mang vai là gì?",
                     f"{FIELD} nào cho {PRODUCT} {SKU} bản mang vai?"):
            with self.subTest(text=text):
                out = run(text, *records())
                self.assertEqual((out["decision"], out["claims"][0]["source_ids"]), ("ANSWER", ["LOG"]))

    def test_ambiguous_or_longer_variant_cannot_match_a_shorter_one(self):
        only_shoulder = [r for r in records() if SHOULDER in r["scope"]]
        for selector in ("bản mang vai và xách tay", "bản mang vai dài"):
            with self.subTest(selector=selector):
                out = run(f"{PRODUCT} {SKU} {selector} dùng {FIELD} nào?", *only_shoulder)
                self.assertEqual(out["claims"], [])
        out = run(question("mang vai dài", False), *only_shoulder, record("LONG", FIELD, "Mq-6", "mang vai dài"))
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["LONG"]])

    def test_inverted_colour_question_respects_component_and_inclusion(self):
        text = f"{SKU} bản mang vai dùng {FIELD} nào và quai đi kèm có màu gì?"
        out = run(text, *records())
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["LOG"], ["STR"]])
        for unrelated in ("Quai màu đỏ. Thẻ đi kèm màu bạc.", "Không áp dụng cho quai đi kèm. Quai màu đỏ."):
            with self.subTest(unrelated=unrelated):
                docs = [r for r in records() if r["source_id"] != "STR"]
                out = run(text, *docs, record("Z", "màu quai", "đỏ", SHOULDER, excerpt=unrelated))
                self.assertEqual((out["decision"], [c["source_ids"] for c in out["claims"]]), ("PARTIAL", [["LOG"]]))

    def test_permission_still_precedes_scope_matching(self):
        request = shared["helpers"]["input_for"](question(HAND), records())
        request["policy"]["authority"] = "unapproved"
        out = shared["helpers"]["engine"].advise(request)
        self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))

    def test_hand_variant_can_have_its_own_conflict(self):
        docs = records() + [record("KIT", FIELD, "Wv-2", HAND)]
        out = run(question(HAND), *docs)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["GRIP"]])
        action, = out["next_actions"]
        self.assertEqual(action["role"], "catalog_owner")
        self.assertIn("bản xách tay", action["action"])
        for code in ("Gt-19", "Wv-2"):
            self.assertIn(code, action["action"])
        self.assertNotIn("Kt-52", action["action"])

    def test_qualified_noun_next_to_selector_with_unique_sku(self):
        for reference in (f"{SKU}, {PRODUCT},", PRODUCT):
            with self.subTest(reference=reference):
                out = run(f"{reference} bản xách tay dùng {FIELD} nào?", *records())
                self.assertEqual([c["source_ids"] for c in out["claims"]], [["BOX"]])

    def test_plain_part_colour_does_not_inherit_product_colour(self):
        docs = records() + [record("BODY", "màu sắc", "xanh ngọc", HAND)]
        for ask in ("quai có màu gì", "màu quai là gì", "màu quai", "quai phụ có màu gì"):
            with self.subTest(ask=ask):
                out = run(f"{SKU} bản xách tay, {ask}?", *docs)
                self.assertEqual([c["source_ids"] for c in out["claims"]], [] if "phụ" in ask else [["GRIP"]])
                self.assertNotIn("xanh ngọc", out["customer_reply"])
        out = run(f"{SKU} bản xách tay có màu gì?", *docs)
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["BODY"]])


if __name__ == "__main__":
    unittest.main()
