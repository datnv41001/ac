"""DEV controls for field units and review obligations on a specific signed reading."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_review_scope.py")))
base, edit, advise = helpers["base"], helpers["edit"], helpers["advise"]

PROFILES = (
    "ready", "equivalent", "pending", "mass_missing_locator", "mass_complete",
    "mass_numeric", "mass_no_grant", "mass_binding", "mass_other_value",
    "mass_both_refs", "bound", "two_reviews", "other_target", "grant_target",
    "wrong_lot", "retired_replaced", "unsigned", "signed_mass", "denied",
)


def fixture(profile, compound):
    product, variant, sku = "Bình rót dịch nhuộm", "bản cổ ngắn", "KY-58"
    setup, mark, lot = "gài chốt ở khe giữa", "cấp dịch", "NH-26"

    def row(code, field, value, unit, excerpt, component=setup):
        record = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {component}")
        return edit(record, document=f"Sổ {code}", revision="D8", locator=f"trang 6 mục {code}", excerpt=excerpt)

    def reading(code, field, value, unit, batch=lot, note=""):
        excerpt = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 6 cho {product} {variant}, đợt {batch}. "
                   f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + note)
        return row(code, field, value, unit, excerpt)

    signed = reading("AV", "dung tích bình", "738", "g" if profile == "signed_mass" else "mL",
                     "NH-28" if profile == "wrong_lot" else lot)
    if profile not in ("ready", "equivalent", "denied"):
        signed = edit(signed, raw_value="đang tra", locator="chưa ghi")
    if profile.startswith("mass_") or profile in ("wrong_lot", "retired_replaced", "unsigned", "signed_mass"):
        signed = edit(signed, raw_unit="kg" if profile == "mass_numeric" else "g")
    if profile == "mass_numeric":
        signed = edit(signed, raw_value="0,738")
    if profile == "mass_complete":
        signed = edit(signed, locator="trang 6 mục AV")
    if profile == "mass_both_refs":
        signed = edit(signed, revision="chưa ghi")
    if profile == "equivalent":
        signed = edit(signed, raw_value="0,738", raw_unit="L")
    if profile == "unsigned":
        signed = edit(signed, excerpt=signed["excerpt"].replace("đã đối soát", "chưa đối soát"))
    if profile == "retired_replaced":
        signed = edit(signed, state="superseded")

    records = [signed, row("SD", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                           f"Lệnh ngày 4 tháng 6: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
               row("NL", "màu nắp", "xanh rêu", "", "Nắp màu xanh rêu khi đã bóc giấy.", "nắp"),
               row("CB", "khối lượng đai", "43", "g", "Đai nặng 43 g khi khô, đã tháo móc.", "đai")]
    target = ("AV" if profile in ("bound", "two_reviews", "mass_binding", "retired_replaced")
              else "QD" if profile == "grant_target" else "FF-8")
    note = f" Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu {target}."
    for code in (("DM", "PY") if profile == "two_reviews" else ("DM",)):
        records.append(reading(code, "dung tích và khối lượng", "0,742" if profile == "mass_other_value" else "0,738", "L", note=note))
    if profile == "retired_replaced":
        records.append(reading("TU", "dung tích bình", "738", "mL"))
    if profile != "mass_no_grant":
        records.append(row("QD", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                           f"Từ ngày 8 tháng 6 đến hết ngày 16 tháng 6, cho đợt {lot}, cho phép dùng lại số đo ở vạch {mark} "
                           f"khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."))
    question = f"{product} {variant} ({sku}), đợt {lot}, ngày 12/6. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](question, records), case_id=f"DEV-DYEPOUR-{profile}-{int(compound)}")
    if profile == "denied":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class ReadingEligibilityTests(unittest.TestCase):
    def test_wrong_units_are_explained_at_the_signed_line(self):
        for profile in ("mass_missing_locator", "mass_complete", "mass_numeric", "mass_no_grant",
                        "mass_binding", "mass_both_refs", "mass_other_value"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, True))
                ticket, = out["next_actions"]
                field_unit = "kg" if profile == "mass_numeric" else "g"
                for text in (out["customer_reply"], ticket["action"], ticket["resume_condition"]):
                    self.assertIn("cột đơn vị", text)
                    self.assertIn(f"ghi {field_unit}", text)
                    self.assertIn("mL", text)
                    self.assertIn("AV", text)
                    if profile != "mass_complete":
                        self.assertIn("vị trí", text)
                    self.assertNotIn("lấy dòng ký riêng", text)
                for text in (ticket["action"], ticket["resume_condition"]):
                    self.assertIn("738 mL", text)
                    self.assertIn("đối chiếu", text)
                    self.assertIn("hiện hành", text)
                    if profile == "mass_other_value":
                        self.assertIn("0,742 L", text)
                    if profile == "mass_both_refs":
                        self.assertIn("tra revision và vị trí", text)
                    if profile == "mass_no_grant":
                        self.assertIn("sau lệnh SD", text)
                self.assertNotIn("738", out["customer_reply"])

    def test_review_is_a_prerequisite_for_the_named_source(self):
        for profile in ("bound", "mass_binding", "two_reviews"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                action, = out["next_actions"]
                for text in (action["action"], action["resume_condition"]):
                    primary, fallback = text.split("Chỉ khi không dùng được dòng trên AV", 1)
                    for term in ("vị trí", "738 mL", "rà soát", "DM · Sổ DM · D8 · trang 6 mục DM"):
                        self.assertIn(term, primary)
                    if profile == "two_reviews":
                        self.assertIn("PY · Sổ PY · D8 · trang 6 mục PY", primary)
                    alternative = fallback.split(".", 1)[0]
                    for term in ("thay thế", "hiện hành", "đã ký", "đúng phạm vi", "quyền"):
                        self.assertIn(term, alternative)
                    self.assertNotIn("rà soát", alternative)

    def test_claims_and_authority(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=list(reversed(req["records"])))))
                    claims = [c for c in out["claims"] if c["calculation"]]
                    if profile in ("ready", "equivalent", "retired_replaced"):
                        claim, = claims
                        self.assertEqual(claim["source_ids"], ["TU" if profile == "retired_replaced" else "AV", "QD"])
                        self.assertEqual(claim["calculation"]["result"], "738")
                    else:
                        self.assertFalse(claims)
                        self.assertNotRegex(out["customer_reply"], r"\b(?:0[,.])?(?:738|742)\s*(?:mL|L)\b")
                    for term in ("xanh rêu khi đã bóc giấy", "43 g khi khô, đã tháo móc"):
                        self.assertEqual(term in out["customer_reply"], compound and profile != "denied")
                    task = out["next_actions"][0]
                    if profile == "grant_target":
                        self.assertIn("rà soát", task["resume_condition"])
                        self.assertIn("QD", task["resume_condition"])
                    if profile in ("signed_mass", "wrong_lot", "unsigned"):
                        self.assertNotIn("đã ký ghi 738 mL", task["action"])
                    if profile == "other_target":
                        self.assertNotIn("xác nhận đã rà soát", task["resume_condition"])


if __name__ == "__main__":
    unittest.main()
