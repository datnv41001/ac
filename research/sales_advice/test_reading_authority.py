"""New DEV questions about signed quantities and permission to report a volume."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_review_scope.py")))
base, edit, advise = helpers["base"], helpers["edit"], helpers["advise"]

PROFILES = (
    "ready", "signed_g", "signed_kg", "volume_cell_mass_line", "located_mass",
    "signed_ml", "replacement", "replacement_no_grant", "replacement_grant_review",
    "grant_review", "two_read_reviews", "three_read_reviews", "read_and_grant",
    "detached_review", "no_grant", "expired", "denied",
)


def fixture(profile, compound):
    product, variant, sku = "Bình rót hồ giấy", "bản mỏ cong", "LB-49"
    setup, mark, lot = "gài vòng ở khe trên", "nạp hồ", "HL-32"

    def row(code, field, value, unit, excerpt, component=setup):
        record = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {component}")
        return edit(record, document=f"Sổ {code}", revision="F9", locator=f"mục 4 dòng {code}", excerpt=excerpt)

    def reading(code, field, value, unit, note=""):
        excerpt = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 9 cho {product} {variant}, đợt {lot}. "
                   f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + note)
        return row(code, field, value, unit, excerpt)

    signed_unit = "mL"
    if profile in ("signed_g", "volume_cell_mass_line", "located_mass"):
        signed_unit = "g"
    elif profile == "signed_kg":
        signed_unit = "kg"
    value = "0,612" if signed_unit == "kg" else "612"
    signed = reading("GX", "dung tích bình", value, signed_unit)
    if profile not in ("ready", "denied", "located_mass"):
        signed = edit(signed, locator="chưa ghi", raw_value="đang tra")
    if profile == "volume_cell_mass_line":
        signed = edit(signed, raw_value="612", raw_unit="mL")
    if profile == "signed_ml":
        signed = edit(signed, raw_unit="g")
    if profile.startswith("replacement"):
        signed = edit(signed, state="superseded")
    records = [signed, row("NK", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                           f"Lệnh ngày 4 tháng 9: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
               row("LC", "màu nắp", "xám bạc", "", "Nắp màu xám bạc khi gỡ màng.", "nắp"),
               row("VP", "khối lượng đai", "37", "g", "Đai nặng 37 g khi khô, đã tháo móc.", "đai")]
    targets = {
        "grant_review": ("UF",), "replacement_grant_review": ("UF",), "read_and_grant": ("GX", "UF"),
        "two_read_reviews": ("GX", "GX"), "three_read_reviews": ("GX", "GX", "GX"),
    }.get(profile, ("FZ-3",))
    for code, target in zip(("CM", "HJ", "BW"), targets):
        note = f" Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu {target}."
        records.append(reading(code, "dung tích và khối lượng", "0,612", "L", note))
    if profile.startswith("replacement"):
        records.append(reading("TP", "dung tích bình", "612", "mL"))
    if profile not in ("no_grant", "replacement_no_grant"):
        end = 9 if profile == "expired" else 18
        records.append(row("UF", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                           f"Từ ngày 8 tháng 9 đến hết ngày {end} tháng 9, cho đợt {lot}, cho phép dùng lại số đo ở vạch {mark} "
                           f"khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."))
    question = f"{product} {variant} ({sku}), đợt {lot}, ngày 14/9. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](question, records), case_id=f"DEV-PAPERPOUR-{profile}-{int(compound)}")
    if profile == "denied":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class ReadingAuthorityTests(unittest.TestCase):
    def test_signed_mass_requires_new_volume_evidence(self):
        for profile in ("signed_g", "signed_kg", "volume_cell_mass_line", "located_mass"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, True))
                reply = out["customer_reply"]
                self.assertIn("khối lượng", reply)
                self.assertIn("dòng ký", reply)
                self.assertNotIn("612", reply)
                for field in ("action", "resume_condition"):
                    text = out["next_actions"][0][field]
                    self.assertIn("đã ký", text)
                    self.assertIn("đơn vị dung tích", text)
                    self.assertIn("revision", text)
                    self.assertIn("vị trí", text)
                    self.assertIn("nguồn đo riêng thay thế", text)
                    self.assertNotIn("bổ sung vị trí dòng kết luận trên GX", text)

    def test_grant_review_applies_to_either_reading(self):
        for profile in ("grant_review", "read_and_grant"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                resume = out["next_actions"][0]["resume_condition"]
                either = resume.split("Dù dùng dòng đo gốc hay nguồn đo thay thế", 1)[-1]
                self.assertNotEqual(either, resume)
                for word in ("UF", "mục 4 dòng UF", "rà soát", "14 tháng 9",
                             "mục 4 dòng " + ("HJ" if profile == "read_and_grant" else "CM")):
                    self.assertIn(word, either)
                self.assertNotIn("612", out["customer_reply"])

    def test_all_reading_reviews_precede_one_permission_check(self):
        for profile, origins in (("two_read_reviews", ["CM", "HJ"]), ("three_read_reviews", ["CM", "HJ", "BW"])):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                for field in ("action", "resume_condition"):
                    text = out["next_actions"][0][field]
                    self.assertEqual(text.count("kiểm quyền"), 1)
                    for source in origins:
                        self.assertLess(text.index(f"mục 4 dòng {source}"), text.index("kiểm quyền"))
                    self.assertIn("UF cho ngày 14 tháng 9", text)
                    self.assertEqual(text.count("xác nhận đã rà soát trước khi dùng GX"), len(origins))

    def test_answers_and_source_order(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=list(reversed(req["records"])))))
                    claims = [c for c in out["claims"] if c["calculation"]]
                    if profile in ("ready", "replacement"):
                        c, = claims
                        self.assertEqual(c["source_ids"], ["TP" if profile == "replacement" else "GX", "UF"])
                        self.assertEqual(c["calculation"]["result"], "612")
                    else:
                        self.assertFalse(claims)
                        self.assertNotIn("612", out["customer_reply"])
                    for term in ("xám bạc khi gỡ màng", "37 g khi khô, đã tháo móc"):
                        self.assertEqual(term in out["customer_reply"], compound and profile != "denied")


if __name__ == "__main__":
    unittest.main()
