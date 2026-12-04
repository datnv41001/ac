"""DEV checks for the scope of a note on a mixed-quantity paper."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
PRODUCT, VARIANT, SKU = "Bình chia màu in", "bản vòi ngắn", "PV-72"
SETUP, MARK, LOT = "gài nắp ở rãnh trong", "chia màu", "TN-46"
PROFILES = (
    "clean", "own_locator", "name_only", "waived", "label_check", "coating_and_locator",
    "only_locator", "only_waiver", "only_label", "only_coating_and_locator",
    "missing_permit", "expired", "stopped", "foreign_named", "cross_reference",
    "conditional_coating", "unparsed", "cross_value", "bad_cell", "denied",
)
QUOTABLE = {"clean", "own_locator", "name_only", "waived", "label_check", "coating_and_locator"}


def fixture(profile, compound):
    def record(code, field, value, unit, excerpt, scope=SETUP):
        row = base["row"](code, field, value, unit, sku=SKU, scope=f"{PRODUCT}, {VARIANT}, {scope}")
        return edit(row, document="Phiếu " + code, revision="V2", locator="trang 7 dòng " + code, excerpt=excerpt)

    def sheet(code, field, value, unit, lot=LOT, note=""):
        excerpt = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 9 cho {PRODUCT} {VARIANT}, đợt {lot}. "
                   f"Khi {SETUP}, {field} đến vạch {MARK} được chốt là {value} {unit}.")
        return record(code, field, value, unit, excerpt + note)

    docs = [
        record("BK", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
               f"Lệnh ngày 3 tháng 9: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {LOT} khi {SETUP}."),
        record("LM", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
               f"Từ ngày 5 tháng 9 đến hết ngày 8 tháng 9, cho đợt {LOT}, cho phép dùng lại số đo ở vạch {MARK} "
               f"khi {SETUP}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."),
        record("YT", "màu vòng nắp", "nâu cam", "", "Vòng nắp có mặt ngoài màu nâu cam khi đã bóc giấy.", "vòng nắp"),
        record("UA", "khối lượng đai rời", "68", "g", "Đai rời nặng 68 g khi khô, đã tháo kẹp.", "đai rời"),
    ]
    if not profile.startswith("only_"):
        docs.append(sheet("SH", "dung tích bình", "683", "mL"))
    locator = " Chờ đối chiếu vị trí dòng ký trên phiếu này."
    waiver = " Không cần xác minh vị trí dòng ký trên phiếu này."
    label = " Cần đối chiếu vị trí tem ở mặt trước."
    coating = " Chờ tổ trưởng kiểm tra lớp phủ."
    notes = {
        "name_only": " Tên biểu mẫu ghi SH, cần kiểm tra vị trí dòng ký.",
        "waived": waiver, "only_waiver": waiver, "label_check": label, "only_label": label,
        "coating_and_locator": locator + coating, "only_coating_and_locator": locator + coating,
        "stopped": locator + " Ngừng dùng kết luận SH cho tới khi có xác minh.",
        "foreign_named": " Ngừng dùng kết luận RR-2 cho tới khi có xác minh. Ngừng dùng phiếu SH cho tới khi có xác minh.",
        "cross_reference": " Chờ đối chiếu vị trí dòng ký trên phiếu SH.",
        "conditional_coating": " Cần kiểm tra lớp phủ trước khi dùng số SH.",
        "unparsed": " Chờ tổ trưởng rà soát biên bản.",
    }
    if profile == "foreign_named":
        docs.append(sheet("RR-2", "dung tích bình", "683", "mL", lot="TN-71"))
    if profile != "clean":
        sheet_value = "0,691" if profile == "cross_value" else "0,683"
        mixed = sheet("FD", "dung tích và khối lượng", sheet_value, "L", note=notes.get(profile, locator))
        docs.append(edit(mixed, raw_value="đang tra") if profile == "bad_cell" else mixed)
    if profile == "missing_permit":
        docs = [r for r in docs if r["source_id"] != "LM"]
    day = 10 if profile == "expired" else 7
    question = f"{PRODUCT} {VARIANT} ({SKU}), đợt {LOT}, ngày {day}/9. Khi {SETUP}, đến vạch {MARK} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của vòng nắp và khối lượng của đai rời."
    request = dict(base["input_for"](question, docs), case_id=f"DEV-COLORPOT-{profile}-{int(compound)}")
    if profile == "denied":
        request["policy"] = dict(request["policy"], rules=[])
    return request


class NoteScopeTests(unittest.TestCase):
    def test_a_check_directed_at_the_separate_source_is_still_required(self):
        for profile, check in (("cross_reference", "vị trí dòng ký"), ("conditional_coating", "lớp phủ")):
            with self.subTest(profile=profile):
                result = advise(fixture(profile, False))
                ticket, = result["next_actions"]
                for text in (result["customer_reply"], ticket["action"], ticket["resume_condition"]):
                    self.assertIn(check, text)
                    self.assertIn("SH", text)
                    self.assertNotIn("lấy dòng ký riêng", text)
                for text in (ticket["action"], ticket["resume_condition"]):
                    self.assertIn("Phiếu FD · V2 · trang 7 dòng FD", text)
                    self.assertIn("Phiếu SH · V2 · trang 7 dòng SH", text)

    def test_report_from_independent_line_only_on_authorized_date(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    request = fixture(profile, compound)
                    result = advise(request)
                    self.assertEqual(result, advise(dict(request, records=list(reversed(request["records"])))))
                    volume = [c for c in result["claims"] if c["calculation"]]
                    if profile in QUOTABLE:
                        claim, = volume
                        self.assertEqual(result["decision"], "ANSWER")
                        self.assertEqual((claim["source_ids"], claim["calculation"]["result"]), (["SH", "LM"], "683"))
                        self.assertIn("683 mL", result["customer_reply"])
                        self.assertNotIn("catalog_owner", [a["role"] for a in result["next_actions"]])
                    else:
                        self.assertFalse(volume)
                        self.assertNotRegex(result["customer_reply"], r"\b(?:0,)?(?:683|691)\s*(?:mL|L)\b")
                    for term in ("mặt ngoài màu nâu cam khi đã bóc giấy", "68 g khi khô, đã tháo kẹp"):
                        self.assertEqual(term in result["customer_reply"], compound and profile != "denied")

    def test_work_orders_only_ask_for_missing_evidence(self):
        for profile in ("only_waiver", "only_label", "only_locator", "only_coating_and_locator",
                        "missing_permit", "expired", "foreign_named"):
            with self.subTest(profile=profile):
                result = advise(fixture(profile, False))
                ticket, = result["next_actions"]
                self.assertEqual(ticket["role"], "catalog_owner")
                for text in (ticket["action"], ticket["resume_condition"]):
                    if profile.startswith("only_"):
                        self.assertIn("lấy dòng ký riêng cho dung tích", text)
                        self.assertNotIn("lớp phủ", text)
                        self.assertNotIn("vị trí tem", text)
                        self.assertEqual("xác minh vị trí dòng ký" in text, "locator" in profile)
                    elif profile == "foreign_named":
                        for term in ("RR-2 · Phiếu RR-2 · V2 · trang 7 dòng RR-2", "TN-71", "TN-46",
                                     "cho phép dùng lại RR-2"):
                            self.assertIn(term, text)
                    else:
                        self.assertIn("quyền", text)
                        self.assertNotIn("lấy dòng ký", text)
                        self.assertNotIn("xác minh vị trí dòng ký", text)


if __name__ == "__main__":
    unittest.main()
