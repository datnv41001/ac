"""Fresh synthetic DEV for parenthesized product references and follow-up questions."""
from itertools import product
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
SKU, NAME = "RB-74", "giá cuộn ruy băng"
VARIANT, OTHER = "gấp gọn", "dựng đứng"
CODE, COLOR, HEIGHT, REAR = "mã vách chia", "màu chân giá", "chiều cao toàn giá", "màu chân sau cố định"
HEIGHT_Q, REAR_Q = "Chiều cao toàn giá là bao nhiêu?", "Chân sau cố định có màu gì?"
REMINDER = "Nhắc lại giúp tôi hai thông tin này nhé."
FOLLOWUPS = {"pair":"", "height":HEIGHT_Q, "rear":REAR_Q, "both":HEIGHT_Q+" "+REAR_Q,
             "reminder":REMINDER}


def record(sid, field, value, *, variant=VARIANT, unit="", excerpt=None, revision="r3", locator="ô G4", **k):
    row = helpers["row"](sid, field, value, unit, sku=k.pop("sku", SKU), scope=f"{NAME}, bản {variant}", **k)
    row.update(revision=revision, locator=locator)
    if excerpt:
        row["excerpt"] = excerpt
    row["record_sha256"] = helpers["digest"]({key:v for key,v in row.items() if key != "record_sha256"})
    return row


def records(conflict, rear_known=False):
    rows = [
        record("DS", CODE, "MH-27", excerpt="Vách chia dùng mã MH-27."),
        record("PX", CODE, "QV-81", variant=VARIANT if conflict else OTHER, revision="r9", locator="dòng 22"),
        record("FT", COLOR, "cam đất", excerpt="Màu chân giá là cam đất, chỉ áp dụng cho chân trước lắp rời."),
        record("HT", HEIGHT, "347", unit="mm", excerpt="Chiều cao toàn giá là 347 mm khi đã lắp đủ hai đế."),
        record("OLD", CODE, "UX-34", state="superseded"),
        record("RF2", REAR, "lục nhạt", variant=OTHER),
    ]
    if rear_known:
        rows.append(record("RF", REAR, "tím nho", excerpt="Chân sau cố định màu tím nho, chỉ ở mặt ngoài."))
    return rows


def question(early, suffix):
    ref = f"({SKU})"
    identity = f"{NAME} bản {VARIANT}" + (f" {ref}" if early else "")
    body = f"Với {identity}, cho mình hỏi {CODE} là gì và {COLOR} là gì"
    if not early:
        body += " " + ref
    return (body + "? " + FOLLOWUPS[suffix]).strip()


def matrix():
    for early, conflict, suffix in product((True, False), (True, False), FOLLOWUPS):
        for known in ((False, True) if suffix in ("rear", "both") else (False,)):
            yield early, conflict, suffix, known


class SkuFollowupTests(unittest.TestCase):
    def verify(self, out, conflict, suffix, rear_known, sku=SKU):
        height = suffix in ("height", "both")
        rear = suffix in ("rear", "both")
        missing_rear = rear and not rear_known
        self.assertEqual(out["decision"], "PARTIAL" if conflict or missing_rear else "ANSWER")
        ids = ["FT"] + ([] if conflict else ["DS"]) + (["HT"] if height else []) + (["RF"] if rear and rear_known else [])
        self.assertCountEqual([c["source_ids"] for c in out["claims"]], [[s] for s in ids])
        reply = out["customer_reply"]
        self.assertIn("cam đất, chỉ áp dụng cho chân trước lắp rời", reply)
        if height:
            self.assertIn("347 mm khi đã lắp đủ hai đế", reply)
        if rear and rear_known:
            self.assertIn("tím nho, chỉ ở mặt ngoài", reply)
        self.assertNotIn("lục nhạt", reply)
        self.assertNotIn("UX-34", reply)
        self.assertNotIn("QV-81", reply)
        disputes = [a for a in out["next_actions"] if "phân xử" in a["action"]]
        self.assertEqual(len(disputes), int(conflict))
        if conflict:
            ticket, = disputes
            self.assertNotIn("MH-27", reply)
            self.assertEqual(ticket["role"], "catalog_owner")
            for s in (sku, VARIANT, CODE, "MH-27 [DS · Tổng hợp DS · r3 · ô G4]",
                      "QV-81 [PX · Tổng hợp PX · r9 · dòng 22]"):
                self.assertIn(s, ticket["action"])
            self.assertNotIn("chân", ticket["action"])
            self.assertIn("phiếu", ticket["resume_condition"])
            self.assertIn(VARIANT, ticket["resume_condition"])
        else:
            self.assertIn("MH-27", reply)
        self.assertEqual(len(out["missing"]), int(conflict) + int(missing_rear))
        if missing_rear:
            self.assertTrue(any(REAR in m for m in out["missing"]))
            lookup, = [a for a in out["next_actions"] if a not in disputes]
            self.assertEqual(lookup["role"], "catalog_owner")
            self.assertIn(REAR, lookup["action"])

    def test_all_positions_questions_and_source_states(self):
        for early, conflict, suffix, known in matrix():
            with self.subTest(early=early, conflict=conflict, suffix=suffix, rear_known=known):
                out = helpers["run"](question(early, suffix), *records(conflict, known))
                self.verify(out, conflict, suffix, known)

    def test_parentheses_cannot_hide_a_variant_qualifier_or_another_sku(self):
        rows = records(False) + [record("D", CODE, "NP-62", sku="RB-740")]
        for ref in ("(RB-740) (RB-74)", "(RB-174)", "(RB-74 / ngoại lệ)", "(thử mẫu)",
                    "(RB-74) cỡ đại", "(RB-74) hay bản dựng đứng"):
            with self.subTest(ref=ref):
                out = helpers["run"](question(True, "pair").replace("(RB-74)", ref), *rows)
                self.assertEqual((out["decision"],out["claims"]), ("HOLD", []))

    def test_extra_whitespace_case_and_a_strictly_longer_variant(self):
        q = question(True, "height").replace("(RB-74)", "(  rb-74  )")
        self.verify(helpers["run"](q, *records(True)), True, "height", False)
        longer = record("PLUS", CODE, "MN-19", variant="gấp gọn cỡ đại")
        out = helpers["run"](f"Bản gấp gọn ({SKU}) cỡ đại dùng {CODE} nào?", *records(False), longer)
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["PLUS"]])

    def test_scope_specific_height_does_not_borrow_a_part_height(self):
        part = record("LEG", "chiều cao chân đỡ", "45", unit="mm", excerpt="Chiều cao chân đỡ là 45 mm.")
        docs = records(False)
        q = question(True, "height")
        self.verify(helpers["run"](q, *docs, part), False, "height", False)
        absent = helpers["run"](q, *(r for r in docs if r["source_id"] != "HT"), part)
        self.assertEqual(absent["decision"], "PARTIAL")
        self.assertNotIn("45 mm", absent["customer_reply"])
        self.assertNotIn("347 mm", absent["customer_reply"])
        self.assertTrue(any("chiều cao" in m for m in absent["missing"]))

    def test_rear_question_in_reminder_form_is_not_discarded(self):
        q = question(True, "pair") + " Nhắc lại giúp tôi: chân sau cố định có màu gì?"
        self.verify(helpers["run"](q, *records(False)), False, "rear", False)

    def test_postscript_in_one_sentence_survives(self):
        q = question(True, "pair") + " Còn chiều cao toàn giá và màu chân sau cố định thì sao?"
        self.verify(helpers["run"](q, *records(True, True)), True, "both", True)

    def test_unknown_authority_precedes_identity_and_recall(self):
        req = helpers["input_for"](question(True, "both"), records(False, True))
        req["policy"]["authority"] = "unapproved"
        out = helpers["engine"].advise(req)
        self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))

    def test_known_code_in_parentheses_alone_does_not_select_a_variant(self):
        q = f"{NAME} ({SKU}), {CODE} là gì?"
        out = helpers["run"](q, *records(False))
        self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))

    def test_scope_anchor_with_unambiguous_product_noun(self):
        for early, conflict, suffix in product((False, True), (False, True), ("height", "rear")):
            with self.subTest(early=early, conflict=conflict, suffix=suffix):
                q, docs = neutral_fixture(early, conflict, suffix)
                self.verify(helpers["run"](q, *docs), conflict, suffix, False, sku="NP-62")

    def test_generic_height_field_requires_whole_product_evidence(self):
        docs = [r for r in records(False) if r["source_id"] != "HT"]
        for evidence, supported in (("Chiều cao toàn giá là 347 mm khi đã lắp đủ hai đế.", True),
                                    ("Chiều cao toàn giá chưa xác nhận. Chân đỡ cao 347 mm.", False)):
            with self.subTest(evidence=evidence):
                r = record("HT", "chiều cao", "347", unit="mm", excerpt=evidence)
                out = helpers["run"](question(True, "height"), *docs, r)
                if supported:
                    self.verify(out, False, "height", False)
                else:
                    self.assertEqual(out["decision"], "PARTIAL")
                    self.assertNotIn("347 mm", out["customer_reply"])

    def test_rear_label_cannot_override_front_only_excerpt(self):
        for excerpt in ("Chân trước lắp rời màu tím nho.", "Màu tím nho chỉ áp dụng cho chân trước lắp rời."):
            with self.subTest(excerpt=excerpt):
                wrong = record("RF", REAR, "tím nho", excerpt=excerpt)
                out = helpers["run"](question(True, "rear"), *records(False), wrong)
                self.assertEqual(out["decision"], "PARTIAL")
                self.assertNotIn("tím nho", out["customer_reply"])
                self.assertIn(REAR, out["next_actions"][0]["action"])

    def test_full_stops_and_repeat_before_real_questions(self):
        q = question(True, "pair").rstrip("?") + ". " + REMINDER + " " + HEIGHT_Q.rstrip("?") + ". " + REAR_Q
        self.verify(helpers["run"](q, *records(True)), True, "both", False)

    def test_actual_price_remains_an_open_sales_request(self):
        docs = records(False, True) + [record("PRICE", "giá bán", "79000", unit="VND")]
        for ask in ("Giá bán là bao nhiêu?", "Báo giá chân giá?", "Giá của giá cuộn ruy băng là bao nhiêu?"):
            with self.subTest(ask=ask):
                out = helpers["run"](question(True, "pair") + " " + ask, *docs)
                self.assertEqual(out["decision"], "PARTIAL")
                self.assertNotIn("79000", out["customer_reply"])
                task, = out["next_actions"]
                self.assertEqual(task["role"], "sales")
                self.assertIn("giá", task["action"])

    def test_whole_height_uses_a_length_and_the_right_subject(self):
        docs = [r for r in records(False) if r["source_id"] != "HT"]
        for unit, wording in (("kg", "Chiều cao toàn giá là 58 kg."),
                              ("mm", "Chiều cao chân đỡ là 58 mm.")):
            with self.subTest(unit=unit):
                out = helpers["run"](question(True, "height"), *docs,
                                     record("BAD", HEIGHT, "58", unit=unit, excerpt=wording))
                self.assertEqual(out["decision"], "PARTIAL")
                self.assertNotIn("58", out["customer_reply"])
                self.assertCountEqual([c["source_ids"] for c in out["claims"]], [["DS"], ["FT"]])

    def test_missing_rear_confirmation_cannot_suppress_valid_height(self):
        q = question(True, "pair") + " " + REAR_Q + " " + HEIGHT_Q
        self.verify(helpers["run"](q, *records(True)), True, "both", False)

    def test_negation_and_nested_or_unbalanced_annotation_stay_closed(self):
        for change in ("không phải bản gấp gọn (RB-74)", "bản gấp gọn ((RB-74))", "bản gấp gọn (RB-74"):
            with self.subTest(change=change):
                q = question(True, "both").replace("bản gấp gọn (RB-74)", change)
                out = helpers["run"](q, *records(False))
                self.assertEqual((out["decision"], out["claims"]), ("HOLD", []))

    def test_attached_parentheses_and_unpunctuated_request(self):
        for sep in ("", " "):
            with self.subTest(sep=sep):
                text = question(True, "both").replace(" (RB-74), cho mình hỏi", sep+"(RB-74) cho tôi hỏi")
                self.verify(helpers["run"](text, *records(True)), True, "both", False)


def neutral_fixture(early, conflict, suffix):
    """A second product isolates the annotation effect from the rack/price homonym."""
    def rename(text):
        return text.replace("giá", "bục").replace("RB-74", "NP-62")
    docs = []
    for original in records(conflict):
        r = {k: rename(v) for k, v in original.items() if k != "record_sha256"}
        r["record_sha256"] = helpers["digest"](r)
        docs.append(r)
    return rename(question(early, suffix)), docs


if __name__ == "__main__":
    unittest.main()
