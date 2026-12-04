"""Offline DEV for incomplete signed rows, discrepancies and date-bound review."""
from pathlib import Path
import runpy
import unittest

source = runpy.run_path(str(Path(__file__).with_name("test_review_basis.py")))
base, edit, advise = source["base"], source["edit"], source["advise"]
PROFILES = ("ready", "revision", "location", "location_conflict", "revision_conflict",
            "conflict_no_permit", "rev_expired", "two_notes", "two_expired",
            "two_missing", "same_units", "field_mismatch", "permit_under_review",
            "wrong_lot", "no_signed", "superseded", "both_missing", "denied")


def fixture(profile, compound):
    product, variant, sku = "Bình chia keo giấy", "bản cổ nghiêng", "MN-53"
    setup, mark, batch = "khóa chốt ở nấc ngoài", "cấp keo", "DP-53"

    def paper(code, field, value, unit, text, context=setup):
        r=base["row"](code,field,value,unit,sku=sku,scope=f"{product}, {variant}, {context}")
        return edit(r, document=f"Sổ {code}", revision="M6", locator=f"trang 4 ô {code}", excerpt=text)

    def reading(code, field, value, unit, note="", lot=batch):
        return paper(code,field,value,unit,
                     f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 3 cho {product} {variant}, đợt {lot}. "
                     f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}."+note)

    signed=reading("TN","dung tích bình","613","mL",lot="DP-54" if profile=="wrong_lot" else batch)
    if profile in {"revision","revision_conflict","rev_expired","both_missing"}:
        signed=edit(signed,revision="chưa ghi")
    if profile in {"location","location_conflict","conflict_no_permit","field_mismatch","both_missing"}:
        signed=edit(signed,locator="chưa ghi")
    if profile=="superseded":
        signed=edit(signed,state="superseded")
    if profile=="field_mismatch":
        signed=edit(signed,raw_value="617")
    note=" Cần rà soát hồ sơ."
    if profile in {"two_notes","two_expired","two_missing"}:
        note+=" Cần kiểm tra hồ sơ khác."
    note+=" Việc rà soát này chỉ áp dụng cho phiếu "+("BG" if profile=="permit_under_review" else "LS-8")+"."
    mixed=reading("HP","dung tích và khối lượng",
                  "0,621" if profile in {"location_conflict","revision_conflict","conflict_no_permit"} else "0,613","L",note)
    if profile=="same_units":
        mixed=reading("HP","dung tích và khối lượng","613","mL",note)
    docs=[mixed,paper("VK","hiệu lực số đo","đình chỉ sử dụng số đo","",
                     f"Lệnh ngày 3 tháng 3: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {batch} khi {setup}."),
          paper("MX","màu vòng nắp","xám tro","","Vòng nắp có mặt ngoài màu xám tro khi đã bóc giấy.","vòng nắp"),
          paper("CY","khối lượng đai rời","62","g","Đai rời nặng 62 g khi khô, đã tháo kẹp.","đai rời")]
    if profile!="no_signed":
        docs.append(signed)
    if profile not in {"two_missing","conflict_no_permit"}:
        docs.append(paper("BG","quyền dùng lại số đo","cho phép dùng lại số đo","",
                          f"Từ ngày 5 tháng 3 đến hết ngày 11 tháng 3, cho đợt {batch}, cho phép dùng lại số đo ở vạch {mark} "
                          f"khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."))
    day=14 if profile in {"two_expired","rev_expired"} else 10
    question=f"{product} {variant} ({sku}), đợt {batch}, ngày {day}/3. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question+=" Tôi cũng cần màu của vòng nắp và khối lượng của đai rời."
    req=dict(base["input_for"](question,docs),case_id=f"DEV-PAPERGLUE-{profile}-{int(compound)}")
    if profile=="denied":
        req["policy"]=dict(req["policy"],rules=[])
    return req


class ReadingFollowupTests(unittest.TestCase):
    def test_signed_line_still_exists_without_revision(self):
        for profile in ("revision","rev_expired"):
            adv=advise(fixture(profile,True))
            self.assertIn("revision",adv["customer_reply"])
            self.assertNotIn("thiếu dòng ký riêng",adv["customer_reply"])
            for t in adv["next_actions"][0]["action"],adv["next_actions"][0]["resume_condition"]:
                for word in ("đã ký","revision","trang 4 ô TN"):
                    self.assertIn(word,t)
                self.assertNotIn("lấy dòng ký",t)
                if profile=="rev_expired":
                    self.assertIn("ngày 14 tháng 3",t)
                    self.assertIn("sau lệnh VK",t)

    def test_normalized_operands_and_one_settlement(self):
        for profile in ("location_conflict","revision_conflict","conflict_no_permit"):
            adv=advise(fixture(profile,False))
            self.assertIn("chưa thống nhất",adv["customer_reply"])
            self.assertNotRegex(adv["customer_reply"],r"613|621")
            for t in adv["next_actions"][0]["action"],adv["next_actions"][0]["resume_condition"]:
                for term in ("613 mL","621 mL","0,621 L","8 mL","trang 4 ô HP","dòng đo riêng","revision","vị trí"):
                    self.assertIn(term,t)
                # “khóa chốt” names the product configuration. Count the adjudication step.
                self.assertEqual(t.count("chốt một lần giá trị"),1)
                self.assertNotIn("rồi chốt",t)
                self.assertNotIn("lấy dòng ký",t)
                if profile=="conflict_no_permit":
                    self.assertIn("sau lệnh VK",t)

    def test_one_customer_handoff_with_valid_missing_and_expired_permit(self):
        for profile in ("two_notes","two_expired","two_missing"):
            reply=advise(fixture(profile,True))["customer_reply"]
            self.assertEqual(reply.count("LS-8"),1)
            self.assertEqual(reply.lower().count("hồ sơ khác"),1)
            for word in ("TN","việc còn lại"):
                self.assertIn(word,reply)
            self.assertNotIn("quyền văn bản mở lại",reply)
            if profile=="two_notes":
                for word in ("BG","ngày 10 tháng 3","rà soát"):
                    self.assertIn(word,reply)
            else:
                for word in ("quyền","sau lệnh VK","ngày 14 tháng 3" if profile=="two_expired" else "ngày 10 tháng 3"):
                    self.assertIn(word,reply)
                if profile=="two_expired":
                    self.assertIn("ngày 11 tháng 3",reply)
                self.assertNotIn("báo ngay",reply)

    def test_decisions_qualified_components_and_order(self):
        for profile in PROFILES:
            for compound in (False,True):
                with self.subTest(profile=profile,compound=compound):
                    req=fixture(profile,compound)
                    adv=advise(req)
                    self.assertEqual(adv,advise(dict(req,records=list(reversed(req["records"])))))
                    claims=[c for c in adv["claims"] if c["calculation"]]
                    if profile in {"ready","same_units"}:
                        self.assertEqual(adv["decision"],"ANSWER")
                        self.assertEqual([(c["source_ids"],c["calculation"]["result"]) for c in claims],[(["TN","BG"],"613")])
                    else:
                        self.assertFalse(claims)
                        self.assertNotRegex(adv["customer_reply"],r"\b(?:0[,.])?(?:613|621|617)\s*(?:mL|L)\b")
                    for term in ("xám tro khi đã bóc giấy","62 g khi khô, đã tháo kẹp"):
                        self.assertEqual(term in adv["customer_reply"],compound and profile!="denied")


if __name__=="__main__":
    unittest.main()
