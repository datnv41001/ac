"""Paired DEV for title boundaries and independent component questions."""
from itertools import product
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
engine = common["engine"]
SKU = "LM-62"
BASE = "Bình gom dịch, bản gờ nổi"
SETUP = "gắn van ở cổng giữa"
BOOK = "Sổ hiệu chuẩn"
REV = "Hồ sơ đợt 6"
TITLE = "Sổ nháp. Chu kỳ 3"
ORDER = "Ngừng dùng số đo ở cả hai vạch"
MARKS = ("gom", "gom đầy")
VALUES = ("2,18", "2,74")
DELIMITERS = ("«»", "“”", "()", '""')
METRIC = "dung tích hữu dụng"
COLOR = "Vành đáy màu vàng đất, chỉ áp dụng cho mép ngoài."
MASS = "Van rời nặng 72 g khi khô và đã tháo chốt."


def row(sid, doc, rev, field, value, unit, excerpt, scope):
    record = common["row"](sid, field, value, unit, sku=SKU, scope=BASE + ", " + scope)
    return replace(record, document=doc, revision=rev, locator="mục " + sid, excerpt=excerpt)


def replace(record, **changes):
    record = dict(record, **changes)
    record["record_sha256"] = common["digest"]({k: v for k, v in record.items() if k != "record_sha256"})
    return record


def reading(index):
    return f"Khi {SETUP}, {METRIC} đến vạch {MARKS[index]} là {VALUES[index]} L."


def request(index, delimiters, outside, extras):
    other = 1 - index
    contents = TITLE if outside else TITLE + ". " + ORDER
    edition = delimiters[0] + contents + delimiters[1]
    note = f"Riêng vạch {MARKS[other]}: đình chỉ số đo trên {BOOK} phiên bản {edition}."
    if outside:
        note += " " + ORDER + "."
    records = [
        row("DO", BOOK, REV, METRIC, VALUES[index], "L", reading(index), SETUP),
        row("TB", "Phiếu áp dụng", "P5", METRIC, VALUES[other], "L", reading(other) + " " + note, SETUP),
        row("MA", "Phiếu màu", "T1", "màu vành", "vàng đất", "", COLOR, "cả khi gắn và tháo van"),
        row("CN", "Phiếu cân", "U3", "khối lượng van", "72", "g", MASS, "van rời đi kèm"),
    ]
    q = f"Bình gom dịch bản gờ nổi ({SKU}), khi {SETUP}, {METRIC} đến vạch {MARKS[index]} là bao nhiêu?"
    if extras:
        q += " Vành đáy màu gì và van rời nặng bao nhiêu?"
    data = common["input_for"](q, records)
    data["case_id"] = f"DEV-BOUNDARY-{index}-{DELIMITERS.index(delimiters)}-{int(outside)}-{int(extras)}"
    return data


def matrix():
    return product(range(2), DELIMITERS, (False, True), (False, True))


class OrderTests(unittest.TestCase):
    def verify(self, out, index, delimiters, outside, extras):
        self.assertEqual(out["decision"], ("PARTIAL" if extras else "HOLD") if outside else "ANSWER")
        reply = out["customer_reply"]
        self.assertCountEqual([sid for c in out["claims"] for sid in c["source_ids"]],
                              (["MA", "CN"] if extras else []) + ([] if outside else ["DO"]))
        for fact in (COLOR, MASS):
            self.assertEqual(fact in reply, extras, reply)
        self.assertNotIn("đối chiếu nhãn", reply.casefold())
        action, = out["next_actions"]
        self.assertEqual(action["role"], "catalog_owner" if outside else "sales")
        if outside:
            self.assertIn("cả hai vạch", reply)
            self.assertNotIn("chưa xác định được phạm vi", reply.casefold())
            self.assertTrue(all(v + " L" not in reply for v in VALUES))
            for detail in (TITLE, BOOK, MARKS[index], "TB · Phiếu áp dụng · P5 · mục TB",
                           "DO · Sổ hiệu chuẩn · Hồ sơ đợt 6 · mục DO"):
                self.assertIn(detail, action["action"])
            self.assertNotIn("tách tên", action["action"])
            self.assertIn("đơn vị", action["resume_condition"])
        else:
            self.assertIn(reading(index), reply)
            self.assertNotIn(VALUES[1-index], reply)
            self.assertEqual(out["missing"], [])

    def test_new_cli_cases(self):
        for factors in matrix():
            with self.subTest(factors=factors):
                self.verify(engine.advise(request(*factors)), *factors)

    def test_unbalanced_and_unbound_text_hold_only_volume(self):
        for title in ("«Chỉ dẫn. Bản 2)", "«Chỉ dẫn. Bản 2", "«Chỉ dẫn» chưa xác định phạm vi"):
            req = request(0, "«»", False, True)
            row1 = req["records"][1]
            req["records"][1] = replace(row1, excerpt=row1["excerpt"].split("phiên bản ")[0] + "phiên bản " + title + ".")
            out = engine.advise(req)
            with self.subTest(title=title):
                self.assertEqual(out["decision"], "PARTIAL")
                self.assertCountEqual([s for c in out["claims"] for s in c["source_ids"]], ["CN","MA"])
                action, = out["next_actions"]
                self.assertEqual(action["role"], "catalog_owner")
                self.assertIn("phạm vi", action["action"])

    def test_color_and_mass_cannot_borrow_another_component(self):
        req = request(0, "()", False, True)
        color, weight = req["records"][2:]
        req["records"][2] = replace(color, excerpt=COLOR.replace("Vành đáy", "Vành trên"))
        req["records"][3] = replace(weight, scope=BASE + ", vòi rời đi kèm")
        out = engine.advise(req)
        self.assertEqual([sid for c in out["claims"] for sid in c["source_ids"]], ["DO"])
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertEqual([a["role"] for a in out["next_actions"]], ["catalog_owner", "catalog_owner"])

    def test_opposing_color_sources_stay_with_catalog(self):
        req = request(1, "“”", True, True)
        color = req["records"][2]
        req["records"].append(replace(color, source_id="M2", field="màu vành đáy", raw_value="xám", excerpt=COLOR.replace("vàng đất", "xám")))
        out = engine.advise(req)
        self.assertEqual([s for c in out["claims"] for s in c["source_ids"]], ["CN"])
        self.assertEqual(len(out["next_actions"]), 2)
        self.assertIn("chưa thống nhất", out["customer_reply"])

    def test_record_reordering_preserves_decision(self):
        req = request(1, "()", False, True)
        self.assertEqual(engine.advise(req), engine.advise(dict(req, records=list(reversed(req["records"])))))

    def test_same_records_only_switch_mark(self):
        req = request(0, "«»", False, True)
        self.verify(engine.advise(req), 0, "«»", False, True)
        req["question"] = request(1, "«»", False, True)["question"]
        out = engine.advise(req)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertCountEqual([s for c in out["claims"] for s in c["source_ids"]], ["MA", "CN"])
        self.assertIn(TITLE, out["customer_reply"])
        self.assertNotIn("Thông báo yêu cầu ngừng", out["customer_reply"])

    def test_nested_title_and_conjunction_at_two_depths(self):
        req = request(0, "()", False, True)
        notice = req["records"][1]
        source = notice["excerpt"].replace(TITLE + ". " + ORDER, TITLE + " «Mục B; kiểm lại» và " + ORDER)
        req["records"][1] = replace(notice, excerpt=source)
        self.verify(engine.advise(req), 0, "()", False, True)
        req["records"][1] = replace(notice, excerpt=source.removesuffix(".") + " và " + ORDER + ".")
        self.verify(engine.advise(req), 0, "()", True, True)

    def test_real_order_requires_documented_release(self):
        req = request(1, "“”", True, False)
        out = engine.advise(req)
        self.assertIn("khi có phiếu cho phép dùng lại", out["customer_reply"])
        ticket, = out["next_actions"]
        self.assertIn("đã có văn bản cho phép dùng lại", ticket["action"])
        self.assertNotIn("tách tên", ticket["action"])

    def test_label_from_another_sku_or_retired_order_cannot_stop_sales(self):
        for change in ({"sku": "Z-38"}, {"state": "superseded"}):
            req = request(0, "“”", False, True)
            notice = request(0, "“”", True, True)["records"][1]
            req["records"].append(replace(notice, source_id="ZZ", **change))
            self.verify(engine.advise(req), 0, "“”", False, True)

    def test_weight_condition_must_match_the_asked_basis(self):
        req = request(1, "«»", False, True)
        req["question"] = req["question"].replace("nặng bao nhiêu?", "nặng bao nhiêu khi còn ướt?")
        out = engine.advise(req)
        self.assertCountEqual([s for c in out["claims"] for s in c["source_ids"]], ["DO", "MA"])
        action, = out["next_actions"]
        self.assertEqual(action["role"], "catalog_owner")
        self.assertIn("còn ướt", action["action"])

    def test_broader_color_label_cannot_hide_an_inconsistent_value(self):
        req = request(1, "«»", False, True)
        color = req["records"][2]
        req["records"].append(replace(color, source_id="CB", raw_value="tím"))
        out = engine.advise(req)
        self.assertCountEqual([s for c in out["claims"] for s in c["source_ids"]], ["DO", "CN"])
        action, = out["next_actions"]
        self.assertIn("màu vành đáy", action["action"])
        self.assertIn("CB", action["action"])


if __name__ == "__main__":
    unittest.main()
