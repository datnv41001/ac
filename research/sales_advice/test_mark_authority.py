"""Synthetic DEV. The same two gauge marks share a prefix and switch roles."""
from itertools import product
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
engine = common["engine"]
SKU = "TR-46"
VARIANT = "Bình tuần hoàn, bản vành bạc"
SETUP = "gắn lõi lọc ở khe trong"
METRIC = "dung tích tuần hoàn"
MARKS = ("mồi", "mồi sâu")
VALUES = ("1,72", "2,09")
PROFILES = ("suspended", "exclusive", "other_review", "provisional", "wrong_label",
            "unmarked", "clear", "dispute")
WEIGH = "khô và đã tháo chốt giữ"


def amend(row, **changes):
    row = dict(row, **changes)
    row["record_sha256"] = common["digest"]({k: v for k, v in row.items() if k != "record_sha256"})
    return row


def record(sid, field, value, unit, excerpt, scope=SETUP):
    row = common["row"](sid, field, value, unit, sku=SKU, scope=f"{VARIANT}, {scope}")
    return amend(row, document={"GA": "Sổ cân chỉnh", "NT": "Phiếu bàn giao"}.get(sid, "Sổ " + sid),
                 revision="r-" + sid, locator="mục " + sid, excerpt=excerpt)


def label(mark):
    return f"{METRIC} đến vạch {mark}"


def reading(mark, value):
    return f"Khi {SETUP}, {label(mark)} là {value} L."


def request(mark, profile, extra):
    value = VALUES[MARKS.index(mark)]
    other = MARKS[1 - MARKS.index(mark)]
    foreign = VALUES[MARKS.index(other)]
    rows = [record("GA", METRIC, value, "L", reading(mark, value)),
            record("CO", "màu vòng đỡ", "tím mận", "", "Vòng đỡ màu tím mận, chỉ áp dụng cho vòng ngoài.",
                   "cả khi gắn và tháo lõi lọc"),
            record("WT", "khối lượng lõi lọc", "68", "g", f"Lõi lọc đi kèm nặng 68 g khi {WEIGH}.",
                   "lõi lọc rời đi kèm")]
    field, n, quote = METRIC, foreign, reading(other, foreign)
    if profile == "suspended":
        field = label(other)
        quote += f" Riêng vạch {mark}: đình chỉ sử dụng số đo trên Sổ cân chỉnh r-GA đến khi có phiếu xác nhận."
    elif profile == "exclusive":
        quote += f" Chỉ áp dụng cho vạch {other}; số ghi trên không dùng cho mốc khác."
    elif profile == "other_review":
        quote += f" Vạch {other} đang được kiểm lại."
    elif profile == "provisional":
        field, n = label(mark), "1,95"
        quote = f"Khi {SETUP}, {field} tạm ghi {n} L. Đang kiểm lại hiệu lực của số đo ở vạch này."
    elif profile == "wrong_label":
        field = label(mark)
    elif profile == "unmarked":
        n = "1,13"
        rows = [r for r in rows if r["source_id"] != "GA"]
        quote = f"Khi {SETUP}, {METRIC} là {n} L. Phiếu chưa ghi vạch đo."
    elif profile == "dispute":
        n, quote = "2,22", reading(mark, "2,22")
    rows.append(record("NT", field, n, "L", quote))
    question = (f"Bình tuần hoàn bản vành bạc ({SKU}), khi {SETUP}, {label(mark)} là bao nhiêu "
                "và vòng đỡ màu gì?")
    if extra:
        question += f" Xin nhắc lại hai thông tin ấy và cho biết thêm khối lượng lõi lọc đi kèm khi {WEIGH} ({SKU})?"
    req = common["input_for"](question, rows)
    req["case_id"] = f"DEV-AUTH-{MARKS.index(mark)+1}-{profile}-{int(extra)}"
    return req


def matrix():
    return product(MARKS, PROFILES, (False, True))


class AuthorityTests(unittest.TestCase):
    def verify(self, out, mark, profile, extra):
        clear = profile in ("clear", "exclusive", "other_review")
        reply = out["customer_reply"]
        action, = out["next_actions"]
        ids = [i for c in out["claims"] for i in c["source_ids"]]
        value = VALUES[MARKS.index(mark)] + " L"
        self.assertEqual(out["decision"], "ANSWER" if clear else "PARTIAL")
        self.assertCountEqual(ids, ["CO"] + (["WT"] if extra else []) + (["GA"] if clear else []))
        self.assertIn("tím mận, chỉ áp dụng cho vòng ngoài", reply)
        if extra:
            self.assertIn("68 g khi " + WEIGH, reply)
        self.assertEqual(value in reply, clear)
        if clear:
            self.assertEqual(action["role"], "sales")
            self.assertFalse(out["missing"])
            return
        ticket = action["action"]
        self.assertEqual(action["role"], "catalog_owner")
        for detail in (SKU, SETUP, label(mark), "NT · Phiếu bàn giao · r-NT · mục NT"):
            self.assertIn(detail, ticket)
        self.assertIn("đơn vị", action["resume_condition"])
        self.assertNotIn("1,95 L", reply)
        self.assertNotIn("1,13 L", reply)
        self.assertNotIn("2,22 L", reply)
        if profile in ("suspended", "provisional", "dispute"):
            self.assertIn("GA · Sổ cân chỉnh · r-GA · mục GA", ticket)
        if profile == "suspended":
            self.assertIn("tạm dừng", reply)
            self.assertIn("hiệu lực", ticket)
        elif profile == "provisional":
            self.assertIn("hiệu lực", reply.casefold())
            self.assertIn("tạm", ticket)
        elif profile == "wrong_label":
            self.assertIn("nhãn", ticket)
            self.assertIn("trích đoạn", ticket)
            self.assertIn(label(MARKS[1 - MARKS.index(mark)]), ticket)
        elif profile == "unmarked":
            self.assertIn("chưa ghi vạch", ticket)
            self.assertIn("đo", ticket)
        elif profile == "dispute":
            self.assertIn("chưa thống nhất", reply)
            self.assertIn(value, ticket)
            self.assertIn("2,22 L", ticket)

    def test_matrix(self):
        for factors in matrix():
            with self.subTest(factors=factors):
                self.verify(engine.advise(request(*factors)), *factors)

    def test_suspension_is_tied_to_document_and_revision(self):
        req = request(MARKS[0], "suspended", False)
        req["records"].append(record("IN", METRIC, "1,82", "L", reading(MARKS[0], "1,82")))
        out = engine.advise(req)
        self.assertEqual(out["decision"], "ANSWER")
        self.assertIn("1,82 L", out["customer_reply"])
        self.assertNotIn("1,72 L", out["customer_reply"])
        self.assertEqual(out, engine.advise(dict(req, records=list(reversed(req["records"])))))

    def test_unknown_notice_cannot_be_discarded_on_foreign_label(self):
        req = request(MARKS[0], "exclusive", False)
        row = req["records"][-1]
        req["records"][-1] = amend(row, field=label(MARKS[1]),
                                   excerpt=row["excerpt"] + " Une deuxième restriction reste à résoudre.")
        out = engine.advise(req)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertNotIn("1,72 L", out["customer_reply"])

    def test_unresolved_document_reference_fails_closed(self):
        req = request(MARKS[1], "suspended", False)
        row = req["records"][-1]
        req["records"][-1] = amend(row, excerpt=row["excerpt"].replace("r-GA", "r-GA2"))
        out = engine.advise(req)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertNotIn("2,09 L", out["customer_reply"])
        self.assertIn("Phiếu bàn giao", out["next_actions"][0]["action"])

    def test_notice_without_primary_reading_or_after_comma_is_not_hidden_by_label(self):
        req = request(MARKS[0], "suspended", False)
        row = req["records"][-1]
        reading_text, notice = row["excerpt"].split(". ", 1)
        for text in (notice, reading_text + ", nhưng " + notice):
            with self.subTest(text=text):
                req["records"][-1] = amend(row, excerpt=text)
                out = engine.advise(req)
                self.assertEqual(out["decision"], "PARTIAL")
                self.assertNotIn("1,72 L", out["customer_reply"])
                self.assertIn("mục NT", out["next_actions"][0]["action"])

    def test_one_unscoped_notice_suspends_all_readings_of_the_named_mark(self):
        req = request(MARKS[0], "suspended", False)
        row = req["records"][-1]
        req["records"][-1] = amend(row, excerpt=reading(MARKS[1], "2,09") +
                                   " Vạch mồi: tạm dừng sử dụng số đo.")
        req["records"].append(record("IN", METRIC, "1,80", "L", reading(MARKS[0], "1,80")))
        out = engine.advise(req)
        self.assertIn("tạm dừng", out["customer_reply"])
        self.assertNotIn("1,80", out["customer_reply"])
        for sid in ("NT", "GA", "IN"):
            self.assertIn("mục " + sid, out["next_actions"][0]["action"])

    def test_unknown_qualifier_on_other_mark_cannot_hide_a_second_directive(self):
        req = request(MARKS[0], "clear", False)
        row = req["records"][-1]
        req["records"][-1] = amend(row, excerpt=row["excerpt"] +
            " Vạch mồi sâu: đình chỉ số đo trên Sổ cân chỉnh r-GA và ngừng dùng cả hai số.")
        out = engine.advise(req)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertNotIn("1,72 L", out["customer_reply"])

    def test_unknown_text_in_reading_is_not_proof_of_exclusive_scope(self):
        req = request(MARKS[0], "clear", False)
        row = req["records"][-1]
        req["records"][-1] = amend(row, excerpt=row["excerpt"][:-1] + " đồng thời ngừng dùng mọi phiếu đo.")
        self.assertEqual(engine.advise(req)["decision"], "PARTIAL")

    def test_unmarked_sheet_with_limitation_does_not_overrule_a_named_measurement(self):
        req = request(MARKS[0], "unmarked", True)
        req["records"].append(record("GA", METRIC, "1,72", "L", reading(MARKS[0], "1,72")))
        self.verify(engine.advise(req), MARKS[0], "clear", True)

    def test_actual_notice_syntax_and_other_mark_only_on_fresh_documents(self):
        req = request(MARKS[1], "suspended", True)
        row = req["records"][-1]
        req["records"][-1] = amend(row, excerpt=row["excerpt"].replace(
            "đình chỉ sử dụng", "tạm dừng sử dụng").replace("có phiếu xác nhận", "Catalog đối soát xong"))
        self.verify(engine.advise(req), MARKS[1], "suspended", True)
        req = request(MARKS[0], "exclusive", True)
        row = req["records"][-1]
        req["records"][-1] = amend(row, excerpt=row["excerpt"].replace(
            "số ghi trên không dùng cho mốc khác", "con số trên không dùng cho bất kỳ mốc nào khác"))
        self.verify(engine.advise(req), MARKS[0], "exclusive", True)

    def test_superseded_notice_does_not_suspend(self):
        req = request(MARKS[0], "suspended", False)
        row = req["records"][-1]
        req["records"][-1] = amend(row, state="superseded")
        self.assertEqual(engine.advise(req)["decision"], "ANSWER")

    def test_two_questions_same_sources_only_suspended_mark_is_withheld(self):
        req = request(MARKS[1], "suspended", False)
        req["question"] += f" {label(MARKS[0])} là bao nhiêu?"
        out = engine.advise(req)
        self.assertIn("1,72 L", out["customer_reply"])
        self.assertNotIn("2,09 L", out["customer_reply"])
        self.assertEqual([a["role"] for a in out["next_actions"]], ["catalog_owner"])
        self.assertEqual(len(out["claims"]), 2)


if __name__ == "__main__":
    unittest.main()
