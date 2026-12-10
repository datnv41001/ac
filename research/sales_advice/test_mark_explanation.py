"""Synthetic scale readings, without customer data or private prompts."""
from itertools import product
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
engine = common["engine"]
SKU = "BC-64"
VARIANT = "Bình chiết mẫu, bản cổ rộng"
SETUP = "gắn vòi ở rãnh trên"
METRIC = "dung tích lấy mẫu"
MARKS = ("rót", "rót nhanh")
VALUES = ("0,84", "1,26")
WEIGH = "khô và đã tháo đai giữ"
PROFILES = ("label_flip", "unmarked", "foreign_revision", "foreign_omitted",
            "asked_revision", "asked_omitted", "unknown_mark", "compound")


def updated(row, **changed):
    row = dict(row, **changed)
    row["record_sha256"] = common["digest"]({k: v for k, v in row.items() if k != "record_sha256"})
    return row


def record(sid, field, value, unit, excerpt, scope=SETUP):
    r = common["row"](sid, field, value, unit, sku=SKU, scope=VARIANT + ", " + scope)
    documents = {"MS": "Sổ chia độ", "PN": "Phiếu bàn đo"}
    return updated(r, excerpt=excerpt, document=documents.get(sid, sid),
                   revision="D4", locator="ô " + sid)


def label(mark):
    return METRIC + " đến vạch " + mark


def reading(mark, value):
    return f"Khi {SETUP}, {label(mark)} là {value} L."


def request(mark, profile, extra):
    i = MARKS.index(mark)
    other, value, foreign = MARKS[1-i], VALUES[i], VALUES[1-i]
    rows = [record("RM", "màu vòng chặn", "xanh rêu", "", "Vòng chặn màu xanh rêu, chỉ áp dụng cho vòng ngoài.",
                   "cả khi gắn và tháo vòi"),
            record("WT", "khối lượng vòi", "74", "g", f"Vòi đi kèm nặng 74 g khi {WEIGH}.",
                   "vòi rời đi kèm")]
    if profile != "unmarked":
        rows.append(record("MS", METRIC, value, "L", reading(mark, value)))
    quote = reading(other, foreign)
    field = METRIC
    if profile == "label_flip":
        field = label(mark)
    elif profile == "unmarked":
        foreign = "0,91"
        quote = f"Khi {SETUP}, {METRIC} là {foreign} L. Phiếu chưa ghi vạch đo."
    else:
        target = mark if profile.startswith("asked") else other
        if profile == "unknown_mark":
            target = "đệm"
        reference = "Sổ chia độ" if profile.endswith("omitted") else "Sổ chia độ D3"
        if profile == "compound":
            reference += " và ngừng dùng số của cả hai vạch"
        quote += f" Riêng vạch {target}: tạm dừng sử dụng số đo trên {reference}."
    rows.append(record("PN", field, foreign, "L", quote))
    question = (f"Bình chiết mẫu bản cổ rộng ({SKU}), khi {SETUP}, {label(mark)} là bao nhiêu "
                "và vòng chặn màu gì?")
    if extra:
        question += f" Cho biết thêm khối lượng vòi đi kèm khi {WEIGH} ({SKU})?"
    req = common["input_for"](question, rows)
    req["case_id"] = f"DEV-EXPL-{i+1}-{profile}-{int(extra)}"
    return req


def matrix():
    return product(MARKS, PROFILES, (False, True))


class ExplanationTests(unittest.TestCase):
    def verify(self, out, mark, profile, extra):
        other = MARKS[1-MARKS.index(mark)]
        clear = profile.startswith("foreign_")
        self.assertEqual(out["decision"], "ANSWER" if clear else "PARTIAL")
        reply = out["customer_reply"]
        ids = [i for c in out["claims"] for i in c["source_ids"]]
        self.assertCountEqual(ids, ["RM"] + (["WT"] if extra else []) + (["MS"] if clear else []))
        self.assertIn("xanh rêu, chỉ áp dụng cho vòng ngoài", reply)
        if extra:
            self.assertIn("74 g khi " + WEIGH, reply)
        action, = out["next_actions"]
        if clear:
            self.assertIn(f"{label(mark)} là {VALUES[MARKS.index(mark)]} L", reply)
            self.assertEqual(action["role"], "sales")
            self.assertEqual(out["missing"], [])
            return
        for value in (*VALUES, "0,91"):
            self.assertNotIn(value + " L", reply)
        self.assertEqual(action["role"], "catalog_owner")
        self.assertIn("PN · Phiếu bàn đo · D4 · ô PN", action["action"])
        reason, = out["missing"]
        self.assertIn(reason, reply)
        if profile == "label_flip":
            self.assertIn(f"nhãn trên phiếu ghi vạch {mark},", reason.casefold())
            self.assertIn(f"phần mô tả ghi vạch {other}.", reason.casefold())
        elif profile == "unmarked":
            self.assertIn("chưa ghi số đo đến vạch nào", reason.casefold())
        self.assertNotIn("ô PN", reply)
        self.assertIn(label(mark), action["resume_condition"])
        self.assertIn(SETUP, action["resume_condition"])

    def test_dev_matrix(self):
        for factors in matrix():
            with self.subTest(factors=factors):
                self.verify(engine.advise(request(*factors)), *factors)

    def test_identical_records_when_question_switches_to_the_restricted_mark(self):
        req = request(MARKS[0], "foreign_revision", False)
        self.verify(engine.advise(req), MARKS[0], "foreign_revision", False)
        other = dict(req, question=request(MARKS[1], "asked_revision", False)["question"])
        out = engine.advise(other)
        self.verify(out, MARKS[1], "asked_revision", False)
        self.assertEqual(out, engine.advise(dict(other, records=list(reversed(other["records"])))))

    def test_unmarked_quote_without_an_explicit_warning(self):
        req = request(MARKS[1], "unmarked", False)
        row = req["records"][-1]
        req["records"][-1] = updated(row, excerpt=row["excerpt"].removesuffix(" Phiếu chưa ghi vạch đo."))
        self.verify(engine.advise(req), MARKS[1], "unmarked", False)

    def test_label_and_excerpt_stay_in_their_source_order_when_label_is_foreign(self):
        req = request(MARKS[0], "label_flip", False)
        row = req["records"][-1]
        req["records"][-1] = updated(row, field=label(MARKS[1]), excerpt=reading(MARKS[0], "1,02"),
                                     raw_value="1,02")
        out = engine.advise(req)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertIn("nhãn trên phiếu ghi vạch rót nhanh, nhưng phần mô tả ghi vạch rót.", out["customer_reply"].casefold())
        self.assertNotIn("1,02", out["customer_reply"])

    def test_separate_clause_about_asked_mark_is_still_checked(self):
        req = request(MARKS[0], "foreign_revision", True)
        row = req["records"][-1]
        req["records"][-1] = updated(row, excerpt=row["excerpt"] + " Vạch rót đang được kiểm lại.")
        out = engine.advise(req)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertIn("hiệu lực", out["customer_reply"].casefold())
        self.assertNotIn("0,84", out["customer_reply"])
        self.assertIn("74 g", out["customer_reply"])

    def test_foreign_notice_can_name_a_missing_sheet_or_revision(self):
        req = request(MARKS[1], "foreign_revision", True)
        row = req["records"][-1]
        for ref in ("Sổ chia độ C", "MS revision 7", "Phiếu LX-82 V3", "«Sổ phụ đầu ca» B7",
                    "LT-55", "Phiếu LX-82"):
            with self.subTest(reference=ref):
                req["records"][-1] = updated(row, excerpt=row["excerpt"].replace("Sổ chia độ D3", ref))
                self.verify(engine.advise(req), MARKS[1], "foreign_revision", True)

    def test_ambiguous_reference_and_known_foreign_note_do_not_mask_a_real_stop(self):
        req = request(MARKS[0], "foreign_revision", False)
        row = req["records"][-1]
        req["records"][-1] = updated(row, excerpt=row["excerpt"] +
                                   " Riêng vạch rót: đình chỉ số đo trên Sổ chia độ D4.")
        out = engine.advise(req)
        self.assertIn("tạm dừng", out["customer_reply"])
        self.assertNotIn("0,84", out["customer_reply"])
        for location in ("ô MS", "ô PN"):
            self.assertIn(location, out["next_actions"][0]["action"])


if __name__ == "__main__":
    unittest.main()
