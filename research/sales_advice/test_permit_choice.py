"""Synthetic product, independently varied permit eligibility, reading and note scope."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_review_scope.py")))
base, edit, advise = helpers["base"], helpers["edit"], helpers["advise"]
PROFILES = ("clear", "reviewed_only", "independent", "after_second_stop", "before_stop",
            "other_mark", "other_lot", "expired", "no_locator", "no_revision", "both_reviewed",
            "no_grant", "question", "question_with_permit", "unknown", "unknown_with_permit",
            "unlocated_difference", "conflicting_lines", "retired_permit", "denied")

def fixture(profile, compound):
    product, variant, sku = "Bình rót mực phủ", "bản quai cong", "CK-82"
    setup, mark, lot = "gài chốt ở rãnh ngoài", "chia mực", "MT-57"

    def row(code, field, value, unit, text, part=setup):
        r = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {part}")
        return edit(r, document=f"Sổ {code}", revision="V2", locator=f"mục 3 dòng {code}", excerpt=text)

    def reading(code, field, value, unit, note=""):
        return row(code, field, value, unit,
                   f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 7 cho {product} {variant}, đợt {lot}. "
                   f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + note)

    def stop(code, day):
        return row(code, "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                   f"Lệnh ngày {day} tháng 7: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}.")

    def grant(code, start, end, batch=lot, level=mark):
        return row(code, "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                   f"Từ ngày {start} tháng 7 đến hết ngày {end} tháng 7, cho đợt {batch}, cho phép dùng lại số đo "
                   f"ở vạch {level} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")

    signed = reading("NC", "dung tích bình", "584", "mL")
    if profile == "unlocated_difference":
        signed = edit(signed, raw_value="580", locator="chưa ghi")
    review = " Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu "
    note = review + "VC."
    if profile in ("clear", "unlocated_difference"):
        note = review + "này."
    elif profile.startswith("question"):
        note = review + "VC?"
    elif profile.startswith("unknown"):
        note = " Cần xác định phạm vi của điều khoản trước khi báo."
    elif profile == "both_reviewed":
        note += review + "AG."
    docs = [signed, edit(reading("FR", "dung tích và khối lượng", "0,570", "L", note), raw_value="0,573"),
            edit(reading("ML", "dung tích bình", "572", "g"), raw_value="569", raw_unit="mL"),
            stop("KP", 4), row("MC", "màu nắp", "tím nhạt", "", "Nắp màu tím nhạt khi đã bóc màng.", "nắp"),
            row("KG", "khối lượng đai", "48", "g", "Đai nặng 48 g khi khô, đã gỡ móc.", "đai")]
    if profile != "no_grant":
        docs.append(grant("VC", 6, 20))
    if profile in ("independent", "after_second_stop", "before_stop", "other_mark", "other_lot", "expired",
                   "no_locator", "no_revision", "both_reviewed", "question_with_permit", "unknown_with_permit",
                   "conflicting_lines", "retired_permit", "denied"):
        alt = grant("AG", 3 if profile == "before_stop" else 10, 10 if profile == "expired" else 16,
                    "MT-59" if profile == "other_lot" else lot, "xả phụ" if profile == "other_mark" else mark)
        if profile in ("no_locator", "no_revision"):
            alt = edit(alt, **{profile[3:]: "chưa ghi"})
        if profile == "retired_permit":
            alt = edit(alt, state="superseded")
        docs.append(alt)
    if profile == "after_second_stop":
        docs.append(stop("BV", 8))
    if profile == "conflicting_lines":
        docs.append(reading("TG", "dung tích bình", "592", "mL"))
    q = f"{product} {variant} ({sku}), đợt {lot}, ngày 12/7. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        q += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](q, docs), case_id=f"DEV-COATING-{profile}-{int(compound)}")
    if profile == "denied":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class PermitChoiceTests(unittest.TestCase):
    def test_selected_permit_has_explicit_independent_authority(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=list(reversed(req["records"])))))
                    claims = [c for c in out["claims"] if c["calculation"]]
                    if profile in ("clear", "independent", "after_second_stop"):
                        c, = claims
                        self.assertEqual(c["calculation"]["result"], "584")
                        self.assertEqual(c["source_ids"], ["NC", "VC" if profile == "clear" else "AG"])
                        self.assertEqual([a["role"] for a in out["next_actions"]], ["sales"])
                    else:
                        self.assertFalse(claims)
                        self.assertNotRegex(out["customer_reply"], r"\b(?:580|584|592)\s*mL")
                    for token in ("tím nhạt khi đã bóc màng", "48 g khi khô, đã gỡ móc"):
                        self.assertEqual(token in out["customer_reply"], compound and profile != "denied")

    def test_uncertain_scope_has_two_independent_routes(self):
        for profile in ("question", "unknown"):
            out = advise(fixture(profile, False))
            ticket, = out["next_actions"]
            for text in (ticket["action"], ticket["resume_condition"]):
                for word in ("FR", "NC", "VC", "rà soát", "quyền thay thế", "sau lệnh KP", "ngày 12 tháng 7"):
                    self.assertIn(word, text)
                self.assertNotIn("ML ·", text)
            self.assertNotIn("chưa thống nhất", out["customer_reply"])

    def test_locate_and_settle_only_the_signed_volume(self):
        out = advise(fixture("unlocated_difference", False))
        ticket, = out["next_actions"]
        for text in (ticket["action"], ticket["resume_condition"]):
            for word in ("NC", "vị trí", "580 mL", "584 mL", "chênh 4 mL", "VC"):
                self.assertIn(word, text)
            for extra in ("FR ·", "ML ·"):
                self.assertNotIn(extra, text)
        for word in ("NC", "vị trí", "đối soát"):
            self.assertIn(word, out["customer_reply"])

if __name__ == "__main__":
    unittest.main()
