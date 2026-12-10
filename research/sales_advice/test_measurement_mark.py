"""New synthetic DEV family. The two fill marks deliberately share a prefix."""
from itertools import product
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
engine = common["engine"]
SKU = "CL-58"
VARIANT = "Bình định lượng, bản tay dài"
SETUP = "lắp ống rót ở khớp trong"
METRIC = "dung tích định lượng"
MARKS = ("chiết", "chiết tinh")
VALUES = {"chiết": ("1,28", "1280", "1315"), "chiết tinh": ("1,64", "1640", "1675")}
WEIGH = "rỗng, khô và đã tháo vòng giữ"
PROFILES = ("other_mark", "equivalent", "dispute", "missing", "superseded")
FORMS = ("direct", "recap", "extra")


def renew(row, **changes):
    row = dict(row, **changes)
    row["record_sha256"] = common["digest"]({k: v for k, v in row.items() if k != "record_sha256"})
    return row


def fixture_row(sid, field, value, unit, scope, quote, state="current"):
    base = common["row"](sid, field, value, unit, sku=SKU, scope=VARIANT + ", " + scope, state=state)
    return renew(base, excerpt=quote, document="Sổ " + sid, revision="rev-" + sid, locator="ô " + sid)


def volume(sid, mark, value, unit, state="current", setup=SETUP):
    quote = f"Khi {setup}, {METRIC} đến vạch {mark} là {value} {unit}."
    return fixture_row(sid, METRIC, value, unit, setup, quote, state)


def request(mark, profile, form):
    other = next(m for m in MARKS if m != mark)
    liters, ml, disputed_ml = VALUES[mark]
    rows = [
        volume("OP", other, VALUES[other][0], "L"),
        volume("MA", mark, liters, "L", "superseded" if profile == "missing" else "current"),
        volume("CF", mark, "920", "mL", setup="rút ống rót khỏi bình"),
        fixture_row("CO", "màu nẹp tay nắm", "đỏ son", "", "cả khi lắp và rút ống rót",
                    "Nẹp tay nắm màu đỏ son, chỉ áp dụng cho nẹp ngoài."),
        fixture_row("WT", "khối lượng ống rót", "82", "g", "ống rót rời đi kèm",
                    f"Ống rót đi kèm nặng 82 g khi {WEIGH}."),
    ]
    if profile in ("equivalent", "dispute", "superseded"):
        rows.append(volume("MB", mark, ml if profile == "equivalent" else disputed_ml, "mL",
                           "superseded" if profile == "superseded" else "current"))
    main = f"Với bình định lượng bản tay dài ({SKU}), khi {SETUP}, {METRIC} đến vạch {mark} là bao nhiêu và nẹp tay nắm màu gì?"
    suffix = {"direct": "", "recap": f" Xin nhắc lại hai thông tin ấy ({SKU})?",
              "extra": f" Xin nhắc lại hai thông tin ấy và cho biết thêm khối lượng ống rót đi kèm khi {WEIGH} ({SKU})?"}
    result = common["input_for"](main + suffix[form], rows)
    result["case_id"] = f"DEV-{MARKS.index(mark)+1}-{profile}-{form}"
    return result


def matrix():
    return product(MARKS, PROFILES, FORMS)


class MarkTests(unittest.TestCase):
    def verify(self, result, mark, profile, form):
        clear = profile not in ("dispute", "missing")
        self.assertEqual(result["decision"], "ANSWER" if clear else "PARTIAL")
        ids = {sid for claim in result["claims"] for sid in claim["source_ids"]}
        self.assertIn("CO", ids)
        self.assertIn("chỉ áp dụng cho nẹp ngoài", result["customer_reply"])
        self.assertEqual("WT" in ids, form == "extra")
        if form == "extra":
            self.assertIn("82 g khi " + WEIGH, result["customer_reply"])
        self.assertTrue(ids.isdisjoint({"OP", "CF"}))
        self.assertEqual(len(result["claims"]), 1 + clear + (form == "extra"))
        action, = result["next_actions"]
        if clear:
            self.assertTrue(ids.intersection({"MA", "MB"}))
            self.assertIn(f"{METRIC} đến vạch {mark} là ", result["customer_reply"])
            self.assertTrue(any(v in result["customer_reply"] for v in
                                (VALUES[mark][0] + " L", VALUES[mark][1] + " mL")))
            self.assertEqual(result["missing"], [])
            self.assertEqual(action["role"], "sales")
            self.assertNotIn("khách xác nhận", action["resume_condition"].lower())
        else:
            self.assertEqual(len(result["missing"]), 1)
            self.assertEqual(action["role"], "catalog_owner")
            for detail in (SKU, "bản tay dài", SETUP, METRIC + " đến vạch " + mark):
                self.assertIn(detail, action["action"])
            for sid in ("OP", "CF", "WT", "CO"):
                self.assertNotIn("Sổ " + sid, action["action"])
            self.assertIn("đơn vị", action["resume_condition"])
            if profile == "dispute":
                self.assertIn("chưa thống nhất", result["customer_reply"])
                for sid, value in (("MA", VALUES[mark][0] + " L"), ("MB", VALUES[mark][2] + " mL")):
                    self.assertIn(f"{value} [{sid} · Sổ {sid} · rev-{sid} · ô {sid}]", action["action"])
                    self.assertNotIn(value, result["customer_reply"])
            else:
                self.assertIn("Bổ sung", action["action"])
                self.assertNotIn("phân xử", action["action"])

    def test_dev_matrix(self):
        for mark, profile, form in matrix():
            with self.subTest(mark=mark, profile=profile, form=form):
                self.verify(engine.advise(request(mark, profile, form)), mark, profile, form)

    def test_question_direction_uses_identical_source_bytes(self):
        a = request(MARKS[0], "other_mark", "direct")
        for mark in MARKS:
            other = dict(a, question=request(mark, "other_mark", "direct")["question"])
            out = engine.advise(other)
            self.assertEqual(out["claims"][0]["source_ids"], ["MA" if mark == MARKS[0] else "OP"])
            self.assertEqual(out, engine.advise(dict(other, records=list(reversed(other["records"])))))

    def test_source_mark_in_field_and_excerpt_must_agree(self):
        req = request("chiết", "other_mark", "direct")
        req["records"][0] = renew(req["records"][0], field=METRIC+" đến vạch chiết")
        out = engine.advise(req)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["CO"]])
        self.assertIn("Sổ OP", out["next_actions"][0]["action"])

    def test_qualifier_or_uncertain_value_at_requested_mark_is_not_foreign(self):
        req = request("chiết", "dispute", "direct")
        row = req["records"][-1]
        for text in ("tối đa là", "có thể là", "chưa xác nhận là"):
            with self.subTest(text=text):
                req["records"][-1] = renew(row, excerpt=row["excerpt"].replace(" là ", f" {text} "))
                out = engine.advise(req)
                self.assertEqual(out["decision"], "PARTIAL")
                self.assertNotIn("1,28 L", out["customer_reply"])
                self.assertIn("Sổ MB", out["next_actions"][0]["action"])

    def test_other_mark_is_filtered_before_interpreting_its_reading(self):
        req = request("chiết", "other_mark", "direct")
        original = req["records"][0]
        for wording in ("chưa công bố", "khoảng 1,64 L", "1,64 L theo lần cân thử"):
            with self.subTest(wording=wording):
                req["records"][0] = renew(original, excerpt=original["excerpt"].replace("1,64 L", wording))
                self.verify(engine.advise(req), "chiết", "other_mark", "direct")

    def test_other_field_label_cannot_override_quote_at_requested_mark(self):
        req = request("chiết", "other_mark", "direct")
        r = req["records"][0]
        req["records"][0] = renew(r, field=METRIC + " đến vạch chiết tinh",
                                  excerpt=r["excerpt"].replace("vạch chiết tinh", "vạch chiết"))
        out = engine.advise(req)
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["CO"]])
        self.assertIn("Sổ OP", out["next_actions"][0]["action"])

    def test_an_excerpt_with_two_marks_is_not_an_exclusively_foreign_source(self):
        req = request("chiết", "other_mark", "direct")
        r = req["records"][0]
        req["records"][0] = renew(r, excerpt=r["excerpt"] + " Vạch chiết đang được kiểm lại.")
        out = engine.advise(req)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertNotIn("1,28 L", out["customer_reply"])
        self.assertIn("Sổ OP", out["next_actions"][0]["action"])

    def test_ask_both_marks_separately_under_one_configuration(self):
        req = request("chiết", "other_mark", "direct")
        req["question"] = (f"Bình định lượng bản tay dài ({SKU}), khi {SETUP}, {METRIC} đến vạch chiết là bao nhiêu? "
                           f"{METRIC} tới vạch chiết tinh là bao nhiêu mL?")
        out = engine.advise(req)
        self.assertEqual(out["decision"], "ANSWER")
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["MA"], ["OP"]])
        self.assertEqual(out["claims"][1]["calculation"]["result"], "1640")

    def test_valid_suffix_setup_is_still_bound_to_the_quote_and_mark(self):
        req = request("chiết", "other_mark", "direct")
        r = req["records"][1]
        req["records"][1] = renew(r, field=METRIC+" tới vạch chiết",
                                  excerpt=f"{METRIC} tới vạch chiết: 1,28 L khi {SETUP}.")
        out = engine.advise(req)
        self.assertEqual(out["decision"], "ANSWER")
        self.assertEqual(out["claims"][0]["source_ids"], ["MA"])

    def test_two_verified_values_are_disputed_even_with_a_third_unclear_reading(self):
        req = request("chiết", "dispute", "extra")
        uncertain = volume("UN", "chiết", "1999", "mL")
        req["records"].append(renew(uncertain, excerpt=uncertain["excerpt"].replace("là 1999", "là khoảng 1999")))
        out = engine.advise(req)
        self.verify(out, "chiết", "dispute", "extra")
        ticket = out["next_actions"][0]["action"]
        self.assertIn("Sổ UN", ticket)
        self.assertNotIn("1999", ticket)

    def test_unmarked_reading_does_not_override_named_mark(self):
        req = request("chiết tinh", "other_mark", "direct")
        r = volume("GN", "đệm", "780", "mL")
        req["records"].append(renew(r, excerpt=r["excerpt"].replace(" đến vạch đệm", "")))
        self.verify(engine.advise(req), "chiết tinh", "other_mark", "direct")

    def test_no_disclosure_on_other_variant_or_configuration(self):
        req = request("chiết", "other_mark", "direct")
        original = req["records"][1]
        for wrong_scope in (VARIANT+", tháo ống rót khỏi bình", "Bình định lượng, bản tay ngắn, "+SETUP):
            with self.subTest(scope=wrong_scope):
                req["records"][1] = renew(original, scope=wrong_scope)
                self.verify(engine.advise(req), "chiết", "missing", "direct")

    def test_policy_and_source_integrity_still_precede_mark_selection(self):
        req = request("chiết", "other_mark", "direct")
        req["policy"]["rules"] = []
        self.assertEqual(engine.advise(req)["claims"], [])
        req["records"][0]["excerpt"] += "!"
        with self.assertRaisesRegex(ValueError, "record_digest"):
            engine.advise(req)


if __name__ == "__main__":
    unittest.main()
