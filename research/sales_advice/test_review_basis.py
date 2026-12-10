"""Development controls for binding a note to a reading or a permit."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_review_scope.py")))
base, edit, advise = helpers["base"], helpers["edit"], helpers["advise"]
PROFILES = ("clean", "ancillary_revision", "permit", "permit_title", "signed_locator",
            "other_lot", "unnamed", "two_checks", "missing_permit", "expired", "named_reading",
            "disagreement", "absent_reading", "incomplete_reading", "two_checks_expired",
            "locator_disagreement", "locator_bound", "locator_no_permit", "denied")
POSITIVE = {"clean", "ancillary_revision"}


def fixture(profile, compound):
    product, variant, sku = "Bình chia dầu khuôn", "bản miệng vuông", "XQ-39"
    setup, mark, lot = "khóa gạt ở nấc thấp", "châm dầu", "LT-64"

    def row(code, field, value, unit, excerpt, context=setup, **kwargs):
        record = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {context}")
        return edit(record, document=f"Sổ {code}", revision="F7", locator=f"trang 9 mục {code}", excerpt=excerpt, **kwargs)

    def measurement(code, field, value, unit, note="", batch=lot):
        return row(code, field, value, unit,
                   f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 10 cho {product} {variant}, đợt {batch}. "
                   f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + note)

    target = {"permit":"RD", "permit_title":"RU-9", "named_reading":"FK", "locator_bound":"FK",
              "unnamed":"kia"}.get(profile, "RU-9")
    note = " Cần rà soát hồ sơ."
    if profile in {"two_checks", "two_checks_expired"}:
        note += " Cần kiểm tra hồ sơ khác."
    note += f" Việc rà soát này chỉ áp dụng cho phiếu {target}."
    mixed = measurement("ZA", "dung tích và khối lượng", "0,744" if profile in {"disagreement","locator_disagreement"} else "0,739", "L", note)
    if profile in {"ancillary_revision","disagreement","missing_permit","expired"}:
        mixed = edit(mixed, revision="chưa ghi")
    signed = measurement("FK","dung tích bình","739","mL",batch="LT-65" if profile=="other_lot" else lot)
    if profile in {"signed_locator","locator_disagreement","locator_bound","locator_no_permit"}:
        signed = edit(signed, locator="chưa ghi")
    if profile=="incomplete_reading":
        signed = edit(signed, revision="chưa ghi")
    docs = [mixed, row("KF","hiệu lực số đo","đình chỉ sử dụng số đo","",
                       f"Lệnh ngày 3 tháng 10: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
            row("SN","màu vòng nắp","xanh rêu","","Vòng nắp có mặt ngoài màu xanh rêu khi đã bóc giấy.","vòng nắp"),
            row("CD","khối lượng đai rời","69","g","Đai rời nặng 69 g khi khô, đã tháo kẹp.","đai rời")]
    if profile!="absent_reading":
        docs.append(signed)
    if profile not in {"missing_permit","locator_no_permit"}:
        grant = row("RD","quyền dùng lại số đo","cho phép dùng lại số đo","",
                    f"Từ ngày 5 tháng 10 đến hết ngày 13 tháng 10, cho đợt {lot}, cho phép dùng lại số đo ở vạch {mark} "
                    f"khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")
        docs.append(edit(grant,document="Phiếu RU-9") if profile=="permit_title" else grant)
    day = 15 if profile in {"expired","two_checks_expired"} else 12
    question = f"{product} {variant} ({sku}), đợt {lot}, ngày {day}/10. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của vòng nắp và khối lượng của đai rời."
    req = dict(base["input_for"](question,docs),case_id=f"DEV-MOLDOIL-{profile}-{int(compound)}")
    if profile=="denied":
        req["policy"]=dict(req["policy"],rules=[])
    return req


class ReviewBasisTests(unittest.TestCase):
    def test_output_and_source_integrity(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile,compound=compound):
                    req=fixture(profile,compound)
                    adv=advise(req)
                    self.assertEqual(adv,advise(dict(req,records=list(reversed(req["records"])))))
                    reply=adv["customer_reply"]
                    nums=[c for c in adv["claims"] if c["calculation"]]
                    if profile in POSITIVE:
                        c,=nums
                        self.assertEqual((c["source_ids"],c["calculation"]["result"],adv["decision"]),(["FK","RD"],"739","ANSWER"))
                        self.assertIn("ngày 12 tháng 10: 739 mL",reply)
                        self.assertEqual([a["role"] for a in adv["next_actions"]],["sales"])
                    else:
                        self.assertFalse(nums)
                        self.assertNotRegex(reply,r"\b(?:0[,.])?(?:739|744)\s*(?:mL|L)\b")
                    for term in ("xanh rêu khi đã bóc giấy","69 g khi khô, đã tháo kẹp"):
                        self.assertEqual(term in reply,compound and profile!="denied")

    def test_pending_permit_is_named_even_when_addressed_by_title(self):
        for profile in ("permit","permit_title"):
            with self.subTest(profile=profile):
                action=advise(fixture(profile,False))["next_actions"][0]["action"]
                self.assertIn("chỉ được dùng RD",action)
                self.assertIn("rà soát RD",action)
                self.assertNotIn("Quyền dùng lại đúng phạm vi đã có",action)

    def test_existing_signed_row_or_other_lot(self):
        for profile in ("signed_locator","locator_no_permit","other_lot"):
            with self.subTest(profile=profile):
                adv=advise(fixture(profile,True))
                ticket=adv["next_actions"][0]
                for text in (ticket["action"],ticket["resume_condition"]):
                    if profile=="other_lot":
                        for word in ("trang 9 mục FK","LT-65","LT-64","dòng ký riêng"):
                            self.assertIn(word,text)
                    else:
                        for word in ("vị trí","đã ký","Sổ FK","F7"):
                            self.assertIn(word,text)
                        self.assertNotIn("lấy dòng ký riêng",text)
                        if profile=="locator_no_permit":
                            self.assertIn("quyền",text)
                if profile=="signed_locator":
                    self.assertNotIn("thiếu dòng ký riêng",adv["customer_reply"])
                    self.assertIn("RD",adv["customer_reply"])

    def test_identify_which_document_and_which_review_before_releasing(self):
        for profile in ("unnamed","two_checks","two_checks_expired"):
            with self.subTest(profile=profile):
                adv=advise(fixture(profile,False))
                ticket=adv["next_actions"][0]
                for text in (adv["customer_reply"],ticket["action"],ticket["resume_condition"]):
                    self.assertIn("phiếu kia" if profile=="unnamed" else "việc còn lại",text)
                    self.assertIn("FK",text)
                    if profile=="two_checks_expired":
                        self.assertIn("quyền",text)
                        self.assertNotIn("báo ngay",text)
                    else:
                        self.assertIn("RD",text)
                        self.assertIn("rà soát",text)


if __name__=="__main__":
    unittest.main()
