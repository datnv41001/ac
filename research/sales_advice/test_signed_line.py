"""DEV dossiers for a named stop versus a missing signed-line location."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
PRODUCT, VARIANT, SKU = "Bình chia hồ giấy", "bản cổ thấp", "GL-57"
SETUP, MARK, LOT = "gài nắp ở rãnh ngoài", "rót hồ", "LD-24"
PROFILES = (
    "signed", "equivalent", "foreign_note", "split", "reversed_names", "both_present",
    "both_absent", "outside_lot", "locator", "mention", "locator_present", "locator_no_right",
    "locator_and_stop", "mention_comma", "negated", "unrelated", "extra_check", "bad_policy",
)


def fixture(profile, compound):
    def source(code, field, value, unit, excerpt, scope=SETUP):
        record = base["row"](code, field, value, unit, sku=SKU, scope=f"{PRODUCT}, {VARIANT}, {scope}")
        return edit(record, document="Sổ " + code, revision="T5", locator="trang 9 ô " + code, excerpt=excerpt)

    def sheet(code, field, value, unit, lot=LOT, note=""):
        excerpt = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 6 cho {PRODUCT} {VARIANT}, đợt {lot}. "
                   f"Khi {SETUP}, {field} đến vạch {MARK} được chốt là {value} {unit}.")
        return source(code, field, value, unit, excerpt + note)

    records = [
        source("TX", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
               f"Lệnh ngày 3 tháng 6: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {LOT} khi {SETUP}."),
        source("ER", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
               f"Từ ngày 5 tháng 6 đến hết ngày 9 tháng 6, cho đợt {LOT}, cho phép dùng lại số đo ở vạch {MARK} "
               f"khi {SETUP}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."),
        source("CA", "màu vòng nắp", "vàng chanh", "", "Vòng nắp có mặt dưới màu vàng chanh khi đã bóc giấy.", "vòng nắp"),
        source("MU", "khối lượng đai rời", "73", "g", "Đai rời nặng 73 g khi khô, đã tháo kẹp.", "đai rời"),
    ]
    if profile not in ("both_absent", "locator", "mention", "locator_no_right", "negated", "unrelated", "extra_check"):
        records.append(sheet("QL", "dung tích bình", "754", "mL"))
    if profile in ("both_present", "outside_lot"):
        records.append(sheet("KD-3", "dung tích bình", "754", "mL", "LD-32" if profile == "outside_lot" else LOT))

    note = ""
    locator = " Cần kiểm tra vị trí của dòng đã ký."
    if profile in ("split", "both_present", "both_absent", "outside_lot", "reversed_names", "locator_and_stop"):
        names = ("KD-3", "QL") if profile == "reversed_names" else ("QL", "KD-3")
        note = "".join(f" Ngừng dùng phiếu {name} cho tới khi có xác minh." for name in names)
    if profile in ("locator", "locator_present", "locator_no_right", "foreign_note", "locator_and_stop", "mention", "extra_check"):
        note += (" Tên biểu mẫu nhắc đến QL." if profile == "mention" else "") + locator
    if profile == "extra_check":
        note += " Chờ tổ trưởng xác minh lớp phủ."
    elif profile == "mention_comma":
        note = " Tên biểu mẫu nhắc đến QL, cần xác minh vị trí dòng ký."
    elif profile == "negated":
        note = " Không cần kiểm tra vị trí của dòng đã ký."
    elif profile == "unrelated":
        note = " Cần kiểm tra vị trí tem ở mặt sau."
    if profile not in ("signed", "bad_policy"):
        records.append(sheet("BM", "dung tích và khối lượng", "0,754", "L",
                             "LD-33" if profile == "foreign_note" else LOT, note))
    if profile == "locator_no_right":
        records = [r for r in records if r["source_id"] != "ER"]
    question = f"{PRODUCT} {VARIANT} ({SKU}), đợt {LOT}, ngày 8/6. Khi {SETUP}, đến vạch {MARK} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của vòng nắp và khối lượng của đai rời."
    request = dict(base["input_for"](question, records), case_id=f"DEV-PASTEPOT-{profile}-{int(compound)}")
    if profile == "bad_policy":
        request["policy"] = dict(request["policy"], rules=[])
    return request


def fields(result):
    ticket, = result["next_actions"]
    return ticket["action"], ticket["resume_condition"]


class SignedLineTests(unittest.TestCase):
    def test_each_stopped_line_has_its_own_recovery_path(self):
        for profile in ("split", "reversed_names", "outside_lot", "both_present", "both_absent", "locator_and_stop"):
            with self.subTest(profile=profile):
                result = advise(fixture(profile, False))
                for text in fields(result):
                    for code in ("QL", "KD-3"):
                        portion = text.split(f"Nếu chọn {code}, ")[1].split(".")[0]
                        available = profile != "both_absent" and (code == "QL" or profile == "both_present")
                        if available:
                            self.assertIn(f"Sổ {code} · T5 · trang 9 ô {code}", portion)
                            self.assertIn("dùng dòng đã ký", portion)
                            self.assertNotIn("lấy dòng", portion)
                        else:
                            self.assertIn("lấy dòng ký riêng cho dung tích", portion)
                            self.assertNotIn("dùng dòng đã ký", portion)
                            if profile == "outside_lot" and code == "KD-3":
                                for term in ("Sổ KD-3 · T5 · trang 9 ô KD-3", "LD-32", "LD-24"):
                                    self.assertIn(term, portion)
                        self.assertIn("xác nhận bằng văn bản", portion)
                    for term in ("thay thế", "đã ký", "revision", "vị trí", "quyền"):
                        self.assertIn(term, text)

    def test_locating_a_mixed_line_cannot_satisfy_the_volume_gate(self):
        for profile in ("locator", "mention", "locator_no_right", "locator_and_stop", "extra_check"):
            with self.subTest(profile=profile):
                result = advise(fixture(profile, False))
                for text in (result["customer_reply"], *fields(result)):
                    self.assertIn("vị trí dòng ký", text)
                    self.assertIn("dòng ký riêng cho dung tích", text)
                    self.assertIn("BM", text)
                    if profile == "mention":
                        self.assertNotIn("QL", text)
                    if profile == "extra_check":
                        self.assertNotIn("ghi chú khác", text)
                        self.assertNotIn("lớp phủ", text)
                for text in fields(result):
                    self.assertIn("trang 9 ô BM", text)
                    if profile == "locator_no_right":
                        self.assertIn("sau lệnh TX", text)
        for profile in ("unrelated", "negated"):
            result = advise(fixture(profile, False))
            for text in (result["customer_reply"], *fields(result)):
                self.assertIn("dòng ký riêng cho dung tích", text)
                self.assertNotIn("có ghi chú chưa xác minh", text)
                self.assertNotIn("làm rõ phạm vi", text)
                self.assertNotIn("cần xác minh vị trí dòng ký", text)

    def test_scope_and_authority_with_independent_component_questions(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    request = fixture(profile, compound)
                    result = advise(request)
                    self.assertEqual(result, advise(dict(request, records=list(reversed(request["records"])))))
                    claims = [c for c in result["claims"] if c["calculation"]]
                    if profile in ("signed", "equivalent", "foreign_note", "mention_comma", "locator_present"):
                        claim, = claims
                        self.assertEqual((claim["source_ids"], claim["calculation"]["result"]), (["QL", "ER"], "754"))
                        self.assertEqual(result["decision"], "ANSWER")
                        self.assertNotIn("catalog_owner", [a["role"] for a in result["next_actions"]])
                    else:
                        self.assertFalse(claims)
                        self.assertNotRegex(result["customer_reply"], r"\b(?:0,)?754\s*(?:mL|L)\b")
                    for term in ("mặt dưới màu vàng chanh khi đã bóc giấy", "73 g khi khô, đã tháo kẹp"):
                        self.assertEqual(term in result["customer_reply"], compound and profile != "bad_policy")


if __name__ == "__main__":
    unittest.main()
