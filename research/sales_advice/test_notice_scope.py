"""Synthetic DEV for customer explanations and document/notice scope."""
from itertools import product
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
engine = common["engine"]
SKU = "BL-52"
VARIANT = "Bình lọc mẫu, bản tay cong"
SETUP = "lắp ống ở khe ngoài"
METRIC = "dung tích hứng mẫu"
MARKS = ("hứng", "hứng sâu")
VALUES = ("1,34", "1,68")
BOOK = "Sổ định mức"
CURRENT = "Đợt bàn giao 08"
EARLIER = "Đợt bàn giao 07"
NAMED = "Mùa nước lên"
ALIAS = "trung gian"
WEIGH = "khô và đã tháo kẹp giữ"
PROFILES = ("old", "omitted", "alias", "both", "foreign_named", "asked_named",
            "foreign_series", "asked_series", "exact_named", "opaque")


def amend(row, **changes):
    row = dict(row, **changes)
    row["record_sha256"] = common["digest"]({k: v for k, v in row.items() if k != "record_sha256"})
    return row


def field(mark):
    return f"{METRIC} đến vạch {mark}"


def reading(mark):
    return f"Khi {SETUP}, {field(mark)} là {VALUES[MARKS.index(mark)]} L."


def row(sid, doc, rev, name, value, unit, excerpt, scope=SETUP):
    base = common["row"](sid, name, value, unit, sku=SKU, scope=f"{VARIANT}, {scope}")
    return amend(base, document=doc, revision=rev, locator="dòng " + sid, excerpt=excerpt)


def request(mark, profile, extra):
    other = MARKS[1 - MARKS.index(mark)]
    reference = {
        "old": "K6", "omitted": "", "alias": "K6", "both": "K6",
        "foreign_named": f"phiên bản «{NAMED}»", "asked_named": f"phiên bản «{NAMED}»",
        "foreign_series": EARLIER, "asked_series": EARLIER,
        "exact_named": f"phiên bản “{CURRENT}”", "opaque": "phiên bản chưa rõ phạm vi áp dụng",
    }[profile]
    target = ALIAS if profile == "alias" else other if profile.startswith("foreign") or profile in ("both", "opaque") else mark
    ref = (BOOK + " " + reference).strip()
    tail = " và ngừng dùng số đo ở cả hai vạch" if profile == "both" else ""
    notice = f"Đối với vạch {target}: đình chỉ số đo trên {ref}{tail}."
    records = [row("DM", BOOK, CURRENT, METRIC, VALUES[MARKS.index(mark)], "L", reading(mark)),
               row("XL", "Phiếu xử lý", "P2", METRIC, VALUES[MARKS.index(other)], "L", reading(other) + " " + notice),
               row("MA", "Phiếu màu", "P1", "màu nẹp giữ", "nâu sẫm", "",
                   "Nẹp giữ màu nâu sẫm, chỉ áp dụng cho nẹp ngoài.", "cả khi lắp và tháo ống"),
               row("KL", "Phiếu cân", "K2", "khối lượng ống", "59", "g",
                   f"Ống đi kèm nặng 59 g khi {WEIGH}.", "ống rời đi kèm")]
    question = (f"Bình lọc mẫu bản tay cong ({SKU}), khi {SETUP}, {field(mark)} là bao nhiêu "
                "và nẹp giữ màu gì?")
    if extra:
        question += f" Cho biết thêm khối lượng ống đi kèm khi {WEIGH} ({SKU})?"
    data = common["input_for"](question, records)
    data["case_id"] = f"DEV-NOTICE-{MARKS.index(mark)+1}-{profile}-{int(extra)}"
    return data


def matrix():
    return product(MARKS, PROFILES, (False, True))


class NoticeTests(unittest.TestCase):
    def verify(self, out, mark, profile, extra):
        clear = profile.startswith("foreign")
        reply = out["customer_reply"]
        action, = out["next_actions"]
        self.assertEqual(out["decision"], "ANSWER" if clear else "PARTIAL")
        self.assertCountEqual([sid for claim in out["claims"] for sid in claim["source_ids"]],
                              ["MA"] + (["KL"] if extra else []) + (["DM"] if clear else []))
        self.assertIn("nâu sẫm, chỉ áp dụng cho nẹp ngoài", reply)
        if extra:
            self.assertIn("59 g khi " + WEIGH, reply)
        if clear:
            self.assertIn(reading(mark), reply)
            self.assertEqual(action["role"], "sales")
            return
        reason, = out["missing"]
        self.assertIn(reason, reply)
        self.assertEqual(action["role"], "catalog_owner")
        ticket = action["action"]
        self.assertIn("XL · Phiếu xử lý · P2 · dòng XL", ticket)
        self.assertIn("dòng DM", ticket)
        for v in VALUES:
            self.assertNotIn(v + " L", reply)
        self.assertIn(field(mark), action["resume_condition"])
        if profile in ("old", "asked_named", "asked_series"):
            expected = {"old":"K6", "asked_named":NAMED, "asked_series":EARLIER}[profile]
            self.assertIn(expected, reason)
            self.assertIn(CURRENT, reason)
            self.assertIn(BOOK, reason)
        elif profile == "omitted":
            self.assertIn("chưa ghi phiên bản", reason.casefold())
            self.assertIn(BOOK, reason)
        elif profile == "alias":
            for text in (reason, ticket):
                self.assertIn("vạch " + ALIAS, text)
                self.assertIn("vạch " + mark, text)
            self.assertIn("K6", ticket)
        elif profile == "both":
            self.assertIn("ngừng", reason.casefold())
            self.assertIn("cả hai vạch", reason)
            self.assertIn(BOOK + " K6", ticket)
            self.assertIn("cả hai vạch", ticket)
            self.assertNotIn("K6 và ngừng".casefold(), ticket.casefold())
        elif profile == "exact_named":
            self.assertIn("tạm dừng", reason)
        elif profile == "opaque":
            self.assertNotIn("cả hai vạch", reason)

    def test_dev_matrix(self):
        for factors in matrix():
            with self.subTest(factors=factors):
                self.verify(engine.advise(request(*factors)), *factors)

    def test_same_records_scope_reverses_with_the_question(self):
        req = request(MARKS[0], "foreign_named", True)
        self.verify(engine.advise(req), MARKS[0], "foreign_named", True)
        row_other = req["records"][0]
        # Both marks get a reading from the same current document.
        req["records"].append(amend(row_other, source_id="DB", raw_value=VALUES[1], excerpt=reading(MARKS[1])))
        req["question"] = request(MARKS[1], "asked_named", True)["question"]
        out = engine.advise(req)
        self.verify(out, MARKS[1], "asked_named", True)
        self.assertEqual(out, engine.advise(dict(req, records=list(reversed(req["records"])))))

    def test_both_instruction_applies_even_with_independent_sheet(self):
        req = request(MARKS[1], "both", False)
        r = req["records"][0]
        req["records"].append(amend(r, source_id="DX", document="Sổ đối chứng", locator="dòng DX"))
        out = engine.advise(req)
        self.verify(out, MARKS[1], "both", False)
        self.assertIn("dòng DX", out["next_actions"][0]["action"])

    def test_quoted_title_does_not_issue_an_order(self):
        req = request(MARKS[0], "foreign_named", False)
        r = req["records"][1]
        req["records"][1] = amend(r, excerpt=r["excerpt"].replace(NAMED, "Nhãn cũ và ngừng dùng số của cả hai vạch"))
        self.verify(engine.advise(req), MARKS[0], "foreign_named", False)

    def test_unbound_text_after_a_version_is_not_safely_foreign(self):
        req = request(MARKS[0], "foreign_named", False)
        r = req["records"][1]
        for tail in (" và đang yêu cầu làm rõ phạm vi", " chưa xác định được đối tượng", " hoặc thông báo khác"):
            with self.subTest(tail=tail):
                req["records"][1] = amend(r, excerpt=r["excerpt"][:-1] + tail + ".")
                self.assertEqual(engine.advise(req)["decision"], "PARTIAL")

    def test_plain_named_edition_in_attested_family(self):
        req = request(MARKS[0], "foreign_named", False)
        measure, notice = req["records"][:2]
        req["records"][0] = amend(measure, revision="Chu kỳ Xanh")
        for reference in ("phiên bản Chu kỳ Tím", "bản Chu kỳ Tím"):
            with self.subTest(reference=reference):
                req["records"][1] = amend(notice, excerpt=notice["excerpt"].replace(
                    f"phiên bản «{NAMED}»", reference))
                self.verify(engine.advise(req), MARKS[0], "foreign_named", False)

    def test_both_marks_in_separate_sentence(self):
        req = request(MARKS[0], "both", True)
        notice = req["records"][1]
        req["records"][1] = amend(notice, excerpt=notice["excerpt"].replace(
            " và ngừng dùng số đo ở cả hai vạch", ". Ngừng dùng số đo ở cả hai vạch"))
        out = engine.advise(req)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertIn("cả hai vạch", out["customer_reply"])
        self.assertNotIn(VALUES[0], out["customer_reply"])

    def test_unclosed_title_does_not_establish_a_second_order(self):
        req = request(MARKS[0], "both", False)
        notice = req["records"][1]
        req["records"][1] = amend(notice, excerpt=notice["excerpt"].replace(BOOK+" K6", "«Phiếu nháp"))
        out = engine.advise(req)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertNotIn("yêu cầu ngừng dùng số đo của cả hai vạch", out["customer_reply"])
        self.assertIn("phạm vi", out["next_actions"][0]["action"])

    def test_revision_of_notice_cannot_supply_revision_of_measurement(self):
        req = request(MARKS[0], "old", False)
        r = req["records"][1]
        req["records"][1] = amend(r, excerpt=r["excerpt"].replace(BOOK + " K6", "Sổ chưa bàn giao K6"))
        msg = engine.advise(req)["customer_reply"]
        self.assertNotIn("P2", msg)
        self.assertNotIn(CURRENT, msg)
        self.assertNotIn(VALUES[0], msg)


if __name__ == "__main__":
    unittest.main()
