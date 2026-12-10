"""New public DEV records for consulting Sales; independent of sealed studies."""
import copy
import json
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
row, run, digest = helpers["row"], helpers["run"], helpers["digest"]
SKU = "TRU-85"
SCOPE = "trụ mẫu, bề mặt men lì"
CARD = "Nên lấy thẻ màu mang mã nào để đối chiếu cho TRU-85 bản phủ men lì?"
MIXED = "TRU-85 bản phủ men lì có kiểu khóa nào, còn mã thẻ đối chiếu là gì?"


def fact(sid, field, value, *, excerpt=None, revision="v3", locator="§2", **kwargs):
    result = row(sid, field, value, sku=kwargs.pop("sku", SKU), scope=kwargs.pop("scope", SCOPE), **kwargs)
    if excerpt is not None:
        result["excerpt"] = excerpt
    result.update(revision=revision, locator=locator)
    result["record_sha256"] = digest({k: v for k, v in result.items() if k != "record_sha256"})
    return result


def sources():
    return [
        fact("PA", "mã thẻ đối chiếu", "LM8", excerpt="Thẻ mẫu đối chiếu mang mã LM8."),
        fact("PB", "mã thẻ đối chiếu", "HQ4", excerpt="Dùng thẻ HQ4 để đối chiếu mẫu.", revision="v6", locator="§8"),
        fact("PC", "kiểu khóa", "chốt xoay", excerpt="Nắp dùng chốt xoay. Chỉ áp dụng cho nắp trưng bày."),
        fact("PD", "màu sắc", "xám tro"),
        fact("OLD", "mã thẻ đối chiếu", "AK7", state="superseded"),
        fact("OTHER", "mã thẻ đối chiếu", "KT3", scope="trụ mẫu, bề mặt men bóng"),
        fact("ALIEN", "mã thẻ đối chiếu", "JH6", sku="TRU-850"),
    ]


class ScopedFactsTests(unittest.TestCase):
    def test_catalog_ticket_names_every_conflicting_value_and_source(self):
        records = sources()
        out = run(CARD, *records)
        self.assertEqual(out["decision"], "HOLD")
        self.assertEqual(out["claims"], [])
        task, = out["next_actions"]
        self.assertEqual(task["role"], "catalog_owner")
        for expected in (SKU, SCOPE, "mã thẻ đối chiếu", "LM8", "HQ4", "Tổng hợp PA",
                         "Tổng hợp PB", "v3", "§2", "v6", "§8"):
            self.assertIn(expected, task["action"])
        self.assertIn("xác nhận", task["resume_condition"])
        self.assertNotIn("Tổng hợp PB", out["customer_reply"])
        self.assertIn("Catalog", out["customer_reply"])
        for wrong in ("AK7", "KT3", "JH6", "xám tro"):
            self.assertNotIn(wrong, json.dumps(out, ensure_ascii=False))
        self.assertEqual(out, run(CARD, *reversed(records)))

    def test_resolved_conflict_answers_reference_code_not_product_color(self):
        records = [r for r in sources() if r["source_id"] != "PB"]
        out = run(CARD, *records)
        self.assertEqual(out["decision"], "ANSWER")
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["PA"]])

    def test_gives_requested_independent_fact_and_keeps_conflict_open(self):
        out = run(MIXED, *sources())
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["PC"]])
        self.assertIn("Chỉ áp dụng cho nắp trưng bày", out["customer_reply"])
        self.assertEqual(out["next_actions"][0]["role"], "catalog_owner")
        self.assertIn("HQ4", out["next_actions"][0]["action"])

    def test_two_documented_questions_are_both_answered(self):
        records = [r for r in sources() if r["source_id"] != "PB"]
        out = run(MIXED, *records)
        self.assertEqual(out["decision"], "ANSWER")
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["PC"], ["PA"]])

    def test_answer_return_location_while_deadline_is_missing(self):
        place = row("POS", "địa điểm trả", "kho Mây", extra="Tiếp nhận trong giờ làm việc.")
        out = run("T-48 trả mẫu ở đâu và hạn trả là khi nào?", place)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertEqual(out["claims"][0]["source_ids"], ["POS"])
        self.assertIn("trong giờ làm việc", out["customer_reply"])
        self.assertIn("hạn trả", out["next_actions"][0]["action"])

    def test_unknown_commercial_value_remains_with_sales(self):
        out = run("T-48 dùng kiểu khóa nào và giá hiện tại bao nhiêu?", row("X", "kiểu khóa", "chốt ngang"))
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertEqual([a["role"] for a in out["next_actions"]], ["sales"])

    def test_one_scope_still_requires_the_entire_requested_finish(self):
        for scope in ("bề mặt men", "bề mặt men lì bóng", "không phủ men lì", "bề mặt sơn lì"):
            with self.subTest(scope=scope):
                out = run(CARD, fact("L", "mã thẻ đối chiếu", "A58", scope=scope))
                self.assertEqual(out["decision"], "HOLD")
                self.assertEqual(out["claims"], [])

    def test_missing_or_denied_source_does_not_become_a_fact(self):
        records = sources()[:2]
        records[1]["excerpt"] = "Giá trị ghi nhầm, chưa có bản đính chính."
        records[1]["record_sha256"] = digest({k:v for k,v in records[1].items() if k != "record_sha256"})
        out = run(CARD, *records)
        self.assertEqual(out["claims"], [])
        self.assertNotIn("HQ4", out["customer_reply"])
        self.assertIn("PB", out["next_actions"][0]["action"])
        self.assertIn("trích", out["next_actions"][0]["action"].lower())

    def test_different_purpose_does_not_become_reference_code(self):
        r = fact("PUR", "mục đích đối chiếu", "xem thử")
        out = run(CARD, r)
        self.assertEqual(out["decision"], "HOLD")
        self.assertEqual(out["claims"], [])

    def test_conflict_and_partial_obey_authority(self):
        req = helpers["input_for"](MIXED, sources())
        denied = copy.deepcopy(req)
        denied["policy"]["authority"] = "OTHER"
        out = helpers["engine"].advise(denied)
        self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))
        self.assertNotIn("chốt xoay", out["customer_reply"])

    def test_negated_or_multiple_variants_are_not_one_selected_finish(self):
        for label in ("không phải bản phủ men lì", "bản phủ men lì và bản phủ men bóng"):
            with self.subTest(label=label):
                out = run(f"TRU-85 {label}, lấy thẻ màu mang mã nào?", *sources()[::2])
                self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))

    def test_bare_scope_component_is_a_supported_variant(self):
        out = run("T-48 bản nhỏ có màu gì?", row("C", "màu sắc", "lam", scope="nhỏ/VN"))
        self.assertEqual(out["decision"], "ANSWER")

    def test_location_does_not_imply_the_postal_deadline(self):
        out = run("T-48 trả mẫu ở đâu và hạn trả tại quầy là khi nào?",
                  row("PT", "địa điểm trả", "quầy Xanh", scope="mượn tại quầy"),
                  row("DL", "hạn trả", "ba ngày", scope="qua bưu gửi"))
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["PT"]])
        self.assertNotIn("ba ngày", out["customer_reply"])
        self.assertIn("quầy", out["next_actions"][0]["action"])

    def test_only_postal_source_cannot_answer_a_counter_deadline(self):
        out = run("Hạn trả tại quầy của T-48 là khi nào?",
                  row("DL", "hạn trả", "ba ngày", scope="qua bưu gửi"))
        self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))

    def test_catalog_label_is_not_a_yes_no_guarantee(self):
        out = run("Kiểu khóa T-48 có mở được dưới nước không?", row("X", "kiểu khóa", "chốt xoay"))
        self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))

    def test_color_of_product_cannot_come_from_card_identifier(self):
        out = run("T-48 có màu gì?", row("X", "mã thẻ màu", "CM8"))
        self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))

    def test_literal_descriptive_field_can_be_read_without_a_product_template(self):
        r = row("H", "họa tiết viền", "răng cưa", extra="Chỉ mô tả mặt ngoài.")
        other = row("I", "họa tiết đáy", "ô chéo")
        out = run("Họa tiết viền của T-48 là gì và ký hiệu khay của T-48 là gì?", r, other)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["H"]])
        self.assertIn("Chỉ mô tả mặt ngoài", out["customer_reply"])
        self.assertIn("ký hiệu khay", out["next_actions"][0]["action"])

    def test_same_field_in_a_different_assembly_is_not_substituted(self):
        r = row("H", "ký hiệu khay", "DT8")
        out = run("Ký hiệu khay phụ của T-48 là gì?", r)
        self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))

    def test_quoted_code_must_be_affirmed_in_excerpt(self):
        r = fact("P", "mã thẻ đối chiếu", "VX5")
        r["excerpt"] = "Không dùng thẻ VX5."
        r["record_sha256"] = digest({k:v for k,v in r.items() if k != "record_sha256"})
        out = run(CARD, r)
        self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))
        self.assertNotIn("VX5", out["customer_reply"])

    def test_cannot_answer_a_secondary_lock_from_an_unspecified_lock(self):
        out = run("T-48 dùng kiểu khóa phụ nào?", row("K", "kiểu khóa", "khóa xoay"))
        self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))

    def test_matching_typed_field_on_several_cards_preserves_purpose(self):
        a = fact("A", "mã thẻ đối chiếu", "PL6")
        b = fact("B", "mã thẻ màu", "PL6")
        a["excerpt"] = "Thẻ đối chiếu mang mã PL6."
        b["excerpt"] = "Mã thẻ màu là PL6."
        for r in (a, b):
            r["record_sha256"] = digest({k:v for k,v in r.items() if k != "record_sha256"})
        out = run(CARD, a, b)
        self.assertEqual(out["decision"], "ANSWER")
        self.assertEqual({s for c in out["claims"] for s in c["source_ids"]}, {"A","B"})

    def test_same_value_with_incompatible_qualifiers_remains_pending(self):
        a = fact("A", "mã thẻ đối chiếu", "PL6", extra="Chỉ tra tại kho.")
        b = fact("B", "mã thẻ đối chiếu", "PL6", extra="Chỉ tra tại quầy.")
        out = run(CARD, a, b)
        self.assertEqual((out["decision"],out["claims"]), ("HOLD",[]))

    def test_distinct_reference_codes_are_not_case_folded_together(self):
        a = fact("A", "mã thẻ đối chiếu", "Ed7")
        b = fact("B", "mã thẻ đối chiếu", "ED7")
        out = run(CARD, a, b)
        self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))
        self.assertIn("Ed7", out["next_actions"][0]["action"])
        self.assertIn("ED7", out["next_actions"][0]["action"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
