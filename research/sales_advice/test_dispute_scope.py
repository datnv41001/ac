"""Synthetic DEV cases for the scope of a signed-reading dispute."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
PROFILES = (
    "permit_question", "question_active", "three_readings", "reading_stop", "stop_reversed",
    "separate_notes", "stop_other_reading", "free_renewal", "reviewed_renewal",
    "wrong_mark", "missing_locator", "future_renewal", "question_and_stop", "unknown_clause",
    "second_reading_foreign", "both_stopped", "no_mass", "denied",
)


def fixture(profile, compound):
    product, variant, sku = "Bình chia keo nhãn", "bản kẹp thấp", "RT-84"
    setup, mark, lot = "gài chốt ở rãnh ngoài", "chia keo", "PV-63"

    def record(code, field, value, unit, text, part=setup):
        row = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {part}")
        return edit(row, document="Phiếu " + code, revision="G2", locator="trang 6 dòng " + code, excerpt=text)

    def line(code, field, value, unit, note="", batch=lot):
        text = (f"Catalog đã đối soát và ký phát hành kết luận ngày 3 tháng 9 cho {product} {variant}, đợt {batch}. "
                f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}.")
        return record(code, field, value, unit, text + note)

    def permit(code, start, level=mark):
        return record(code, "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                      f"Từ ngày {start} tháng 9 đến hết ngày 22 tháng 9, cho đợt {lot}, cho phép dùng lại số đo "
                      f"ở vạch {level} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")

    question = " Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu TH?"
    directed = question[:-1] + "."
    stop = " Ngừng dùng kết luận DJ cho tới khi có xác minh."
    if profile in ("permit_question", "question_active", "three_readings"):
        note = question
    elif profile == "stop_reversed":
        note = stop + directed
    elif profile == "separate_notes":
        note = directed
    elif profile == "stop_other_reading":
        note = directed + stop.replace("DJ", "VX")
    elif profile == "question_and_stop":
        note = question + stop
    elif profile == "unknown_clause":
        note = stop + " Chờ xác minh điều kiện hiệu chuẩn riêng của cấu hình."
    elif profile == "both_stopped":
        note = stop + stop.replace("DJ", "VX")
    else:
        note = directed + stop
    rows = [
        line("DJ", "dung tích bình", "742", "mL"),
        line("VX", "dung tích bình", "0,751", "L", batch="PV-36" if profile == "second_reading_foreign" else lot),
        edit(line("FN", "dung tích và khối lượng", "716", "mL", note), raw_value="719"),
        record("GP", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
               f"Lệnh ngày 10 tháng 9: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
        permit("TH", 12 if profile == "reviewed_renewal" else 7),
        record("CM", "màu nắp", "vàng kem", "", "Nắp màu vàng kem khi đã bóc màng.", "nắp"),
        record("VB", "khối lượng đai", "47", "g", "Đai nặng 47 g khi khô, đã gỡ móc.", "đai"),
    ]
    if profile != "no_mass":
        rows.append(edit(line("AZ", "dung tích bình", "718", "g"), raw_value="721", raw_unit="mL"))
    if profile == "three_readings":
        rows.append(line("NS", "dung tích bình", "749", "mL"))
    if profile == "separate_notes":
        rows.append(line("GX", "dung tích và khối lượng", "724", "mL", stop))
    if profile in ("free_renewal", "question_active", "wrong_mark", "missing_locator", "future_renewal",
                   "both_stopped", "second_reading_foreign", "unknown_clause"):
        grant = permit("LE", 18 if profile == "future_renewal" else 12,
                       "chia phụ" if profile == "wrong_mark" else mark)
        rows.append(edit(grant, locator="chưa ghi") if profile == "missing_locator" else grant)
    query = f"{product} {variant} ({sku}), đợt {lot}, ngày 17/9. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        query += " Tôi cũng cần màu của nắp và khối lượng của đai."
    request = dict(base["input_for"](query, rows), case_id=f"DEV-LABELGLUE-{profile}-{int(compound)}")
    if profile == "denied":
        request["policy"] = dict(request["policy"], rules=[])
    return request


class DisputeScopeTests(unittest.TestCase):
    def test_question_preserves_both_readings_and_the_scope_gate(self):
        for profile in ("permit_question", "question_active", "three_readings", "question_and_stop"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                ticket, = out["next_actions"]
                for text in (out["customer_reply"], ticket["action"], ticket["resume_condition"]):
                    for term in ("TH?", "FN", "DJ", "VX", "ngày 17 tháng 9"):
                        self.assertIn(term, text)
                    self.assertNotIn("AZ", text)
                for text in (ticket["action"], ticket["resume_condition"]):
                    for term in ("FN · Phiếu FN · G2 · trang 6 dòng FN", "742 mL", "0,751 L"):
                        self.assertIn(term, text)
                    self.assertEqual(text.count("đối soát"), 1)
                    if profile == "three_readings":
                        self.assertIn("749 mL", text)
                    if profile == "question_and_stop":
                        self.assertIn("văn bản", text)
                    if profile == "question_active":
                        self.assertIn("LE", text)

    def test_only_the_stopped_branch_needs_written_release(self):
        for profile in ("reading_stop", "stop_reversed", "separate_notes", "no_mass", "wrong_mark",
                        "future_renewal", "missing_locator", "reviewed_renewal", "stop_other_reading"):
            with self.subTest(profile=profile):
                restricted, free = ("VX", "DJ") if profile == "stop_other_reading" else ("DJ", "VX")
                authority = "GX" if profile == "separate_notes" else "FN"
                out = advise(fixture(profile, False))
                self.assertEqual(out["decision"], "HOLD")
                ticket, = out["next_actions"]
                for text in (out["customer_reply"], ticket["action"], ticket["resume_condition"]):
                    for term in (authority, free, restricted, "văn bản", "ngày 17 tháng 9"):
                        self.assertIn(term, text)
                    for term in ("AZ", "716 mL", "719 mL"):
                        self.assertNotIn(term,text)
                for text in (ticket["action"], ticket["resume_condition"]):
                    self.assertLess(text.index(f"dòng độc lập {free}"), text.index(f"dùng lại {restricted}"))
                    self.assertLess(text.index("văn bản xác nhận"), text.index("đối soát"))
                    self.assertEqual(text.count("đối soát"), 1)
                    for term in (f"{free} · Phiếu {free} · G2 · trang 6 dòng {free}", "742 mL", "0,751 L",
                                 "rà soát TH theo FN", "giá trị, đơn vị, revision và vị trí"):
                        self.assertIn(term, text)
                    if profile == "missing_locator":
                        self.assertIn("vị trí điều khoản mở lại trên văn bản LE", text)

    def test_first_answers_order_policy_and_independent_claims(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    request = fixture(profile, compound)
                    out = advise(request)
                    self.assertEqual(out, advise(dict(request, records=list(reversed(request["records"])))))
                    if profile == "free_renewal":
                        self.assertEqual(out["decision"], "ANSWER")
                        claim, = [c for c in out["claims"] if c["calculation"]]
                        self.assertEqual(claim["calculation"]["result"], "751")
                        self.assertEqual(set(claim["source_ids"]), {"VX", "LE"})
                    else:
                        self.assertEqual(out["decision"], "PARTIAL" if compound and profile != "denied" else "HOLD")
                        self.assertFalse(any(c["calculation"] for c in out["claims"]))
                        self.assertNotRegex(out["customer_reply"], r"\b(?:742|751|0,751|749)\s*(?:mL|L)\b")
                    for term in ("vàng kem khi đã bóc màng", "47 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in out["customer_reply"], compound and profile != "denied")


if __name__ == "__main__":
    unittest.main()
