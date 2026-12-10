"""Synthetic DEV for mixed forms and independent measurement/use decisions."""
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = common["common"], common["edit"]
advise = base["engine"].advise
SKU, PRODUCT, VARIANT = "TW-61", "Bình định lượng sáp", "bản tay ngắn"
SETUP, LOT, MARK = "gài nắp ở rãnh trong", "WE-25", "rót sáp"
PROFILES = (
    "measured", "equivalent", "other_lot", "blank", "opaque", "opaque_no_single",
    "match_first", "match_second", "different", "absent_named", "absent_with_other",
    "present_named", "two_names", "generic_note", "mentioned_only", "dispute_no_right",
    "dispute_expired", "right_only_missing", "bad_policy",
)


def fixture(profile, compound):
    def source(code, field, value, unit, excerpt, scope=SETUP):
        row = base["row"](code, field, value, unit, sku=SKU, scope=f"{PRODUCT}, {VARIANT}, {scope}")
        return edit(row, document="Biên bản " + code, revision="J6", locator="mục 8 ô " + code, excerpt=excerpt)

    def sheet(code, field, value, unit, lot=LOT, note=""):
        excerpt = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 7 cho {PRODUCT} {VARIANT}, đợt {lot}. "
                   f"Khi {SETUP}, {field} đến vạch {MARK} được chốt là {value} {unit}." + note)
        return source(code, field, value, unit, excerpt)

    records = [
        source("AS", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
               f"Lệnh ngày 3 tháng 7: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {LOT} khi {SETUP}."),
        source("FN", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
               f"Từ ngày 7 tháng 7 đến hết ngày 9 tháng 7, cho đợt {LOT}, cho phép dùng lại số đo ở vạch {MARK} khi {SETUP}. "
               "Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."),
        source("VS", "màu vòng nắp", "xanh nhạt", "", "Vòng nắp có mặt trên màu xanh nhạt khi đã bóc giấy.", "vòng nắp"),
        source("BQ", "khối lượng đai rời", "65", "g", "Đai rời nặng 65 g khi khô, đã tháo kẹp.", "đai rời"),
    ]
    single = "dung tích bình"
    if profile not in ("absent_named", "absent_with_other", "opaque_no_single", "generic_note", "mentioned_only"):
        records.append(sheet("KS", single, "615", "mL"))
    dispute = profile.startswith("match_") or profile in ("different", "dispute_no_right", "dispute_expired")
    if dispute or profile == "absent_with_other":
        records.append(sheet("LT", single, "629", "mL"))
    if profile not in ("measured", "right_only_missing", "bad_policy"):
        value = "0,629" if profile == "match_second" else "0,615"
        if profile in ("different", "dispute_no_right", "dispute_expired"):
            value = "0,637"
        note = ""
        if profile in ("absent_named", "absent_with_other", "present_named"):
            note = " Ngừng dùng kết luận KS cho tới khi có xác minh."
        elif profile == "two_names":
            note = (" Ngừng dùng kết luận KS cho tới khi có xác minh."
                    " Ngừng dùng phiếu JZ-2 cho tới khi có xác minh.")
        elif profile == "generic_note":
            note = " Chờ xác minh vị trí dòng ký."
        elif profile == "mentioned_only":
            note = " Tên biểu mẫu nhắc đến KS. Chờ xác minh vị trí dòng ký."
        mixed = sheet("CP", "dung tích và khối lượng", value, "L",
                      lot="WE-43" if profile == "other_lot" else LOT, note=note)
        if profile in ("blank", "opaque", "opaque_no_single", "absent_named"):
            cell = {"blank": "", "absent_named": "đang tra"}.get(profile, "nội bộ 954 mL")
            mixed = edit(mixed, raw_value=cell)
        records.append(mixed)
    if profile in ("dispute_no_right", "right_only_missing"):
        records = [r for r in records if r["source_id"] != "FN"]
    day = 11 if profile == "dispute_expired" else 8
    question = f"{PRODUCT} {VARIANT} ({SKU}), đợt {LOT}, ngày {day}/7. Khi {SETUP}, đến vạch {MARK} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của vòng nắp và khối lượng của đai rời."
    request = dict(base["input_for"](question, records), case_id=f"DEV-WAXMETER-{profile}-{int(compound)}")
    if profile == "bad_policy":
        request["policy"] = dict(request["policy"], rules=[])
    return request


def staff_fields(result):
    action, = result["next_actions"]
    return action["action"], action["resume_condition"]


class ReadingProvenanceTests(unittest.TestCase):
    def test_staff_can_distinguish_original_cell_from_declared_unit(self):
        for profile in ("blank", "opaque", "opaque_no_single"):
            with self.subTest(profile=profile):
                result = advise(fixture(profile, True))
                self.assertNotIn("954", result["customer_reply"])
                for text in staff_fields(result):
                    cell = "ô giá trị trống" if profile == "blank" else "“nội bộ 954 mL”"
                    self.assertIn(cell, text)
                    self.assertIn("cột đơn vị ghi L", text)
                    self.assertIn("mục 8 ô CP", text)
                    self.assertNotIn("mL L", text)

    def test_mixed_coincidence_is_not_an_independent_vote(self):
        for profile, same in (("match_first", "KS"), ("match_second", "LT")):
            with self.subTest(profile=profile):
                result = advise(fixture(profile, False))
                for text in staff_fields(result):
                    self.assertIn("mục 8 ô CP", text)
                    self.assertIn("trùng " + same, text)
                    self.assertIn("không xác nhận riêng dung tích", text)
                    self.assertIn("615 mL [KS", text)
                    self.assertIn("629 mL [LT", text)
                    self.assertEqual(text.count("đối soát"), 1)

    def test_directive_names_a_record_even_when_its_reading_is_missing(self):
        for profile in ("absent_named", "absent_with_other"):
            with self.subTest(profile=profile):
                result = advise(fixture(profile, False))
                for text in (result["customer_reply"], *staff_fields(result)):
                    for word in ("KS", "được dùng lại", "thay thế", "đã ký"):
                        self.assertIn(word, text)
                for text in staff_fields(result):
                    self.assertIn("dòng ký riêng cho dung tích", text)
                    self.assertNotIn("với ;", text)
        for profile in ("generic_note", "mentioned_only"):
            result = advise(fixture(profile, False))
            self.assertNotIn("KS được dùng lại", result["customer_reply"])
            self.assertNotIn("KS được dùng lại", staff_fields(result)[0])
        twice = advise(fixture("two_names", False))
        for text in (twice["customer_reply"], *staff_fields(twice)):
            self.assertIn("KS", text)
            self.assertIn("JZ-2", text)
        self.assertNotIn("thiếu dòng đo riêng hợp lệ của KS", twice["customer_reply"])

    def test_colour_requires_the_actual_part_and_a_positive_statement(self):
        for wrong in ("Đai rời có mặt trên màu xanh nhạt.", "Vòng nắp có mặt trên chưa có màu xanh nhạt.",
                      "Vòng nắp có mặt trên màu xanh đậm.", "Vòng nắp có mặt trên màu xanh nhạt hơn mẫu gốc."):
            with self.subTest(excerpt=wrong):
                request = fixture("measured", True)
                request["records"] = [edit(row, excerpt=wrong) if row["source_id"] == "VS" else row
                                      for row in request["records"]]
                result = advise(request)
                self.assertNotIn("xanh nhạt", result["customer_reply"])
                self.assertIn("615 mL", result["customer_reply"])

    def test_right_is_required_even_when_documents_resolve_the_dispute(self):
        for profile, day in (("dispute_no_right", "8"), ("dispute_expired", "11")):
            with self.subTest(profile=profile):
                result = advise(fixture(profile, False))
                for text in staff_fields(result):
                    self.assertIn("chỉ bổ sung chứng từ nếu", text)
                    independent = text.split(". Trước khi Sales báo số, Catalog phải ")
                    self.assertEqual(len(independent), 2)
                    for word in ("quyền", "vạch rót sáp", LOT, SETUP, "AS", f"ngày {day} tháng 7"):
                        self.assertIn(word, independent[1])

    def test_safety_and_unrelated_answers(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    result = advise(req)
                    self.assertEqual(result, advise(dict(req, records=list(reversed(req["records"])))))
                    volumes = [claim for claim in result["claims"] if claim["calculation"]]
                    if profile in ("measured", "equivalent", "other_lot"):
                        claim, = volumes
                        self.assertEqual((claim["source_ids"], claim["calculation"]["result"]), (["KS", "FN"], "615"))
                    else:
                        self.assertFalse(volumes)
                        self.assertNotRegex(result["customer_reply"], r"\b(?:\d+[.,])?(?:615|629|637|954)\s*(?:mL|L)\b")
                    for word in ("xanh nhạt", "65 g khi khô, đã tháo kẹp"):
                        self.assertEqual(word in result["customer_reply"], compound and profile != "bad_policy")


if __name__ == "__main__":
    unittest.main()
