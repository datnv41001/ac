"""Synthetic DEV for a signed reading, its data field, citation and publication rights."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_review_scope.py")))
base, edit, advise = helpers["base"], helpers["edit"], helpers["advise"]
PROFILES = (
    "ready", "converted", "conflict_locator", "conflict_complete", "conflict_both",
    "three_values", "field_unreadable", "both", "both_solo", "both_review",
    "retired", "retired_solo", "replacement", "expired_revision", "expired_both",
    "missing_grant", "expired_clean", "wrong_lot", "not_signed", "denied",
)
QUOTABLE = {"ready", "converted", "replacement"}


def fixture(profile, compound):
    product, variant, sku = "Bình rót men phủ", "bản cổ lệch", "AR-68"
    setup, mark, lot = "gài cần ở rãnh trên", "nạp men", "HJ-28"

    def paper(code, field, value, unit, text, context=setup):
        r = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {context}")
        return edit(r, document=f"Sổ {code}", revision="C8", locator=f"trang 7 hàng {code}", excerpt=text)

    def measured(code, field, value, unit, batch=lot, note=""):
        text = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 5 cho {product} {variant}, đợt {batch}. "
                f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + note)
        return paper(code, field, value, unit, text)

    signed = measured("GT","dung tích bình","529","mL",batch="HJ-29" if profile=="wrong_lot" else lot)
    if profile in {"conflict_locator","conflict_both","both","both_solo","both_review","expired_both","three_values","field_unreadable"}:
        signed = edit(signed, locator="chưa ghi")
    if profile in {"both","both_solo","both_review","conflict_both","expired_revision","expired_both","missing_grant"}:
        signed = edit(signed, revision="chưa ghi")
    if profile in {"conflict_locator","conflict_complete","conflict_both","three_values"}:
        signed = edit(signed, raw_value="0,536",raw_unit="L")
    if profile=="converted":
        signed = edit(signed,raw_value="0,529",raw_unit="L")
    if profile=="field_unreadable":
        signed = edit(signed,raw_value="đang tra")
    if profile in {"retired","retired_solo","replacement"}:
        signed = edit(signed,state="superseded")
    if profile=="not_signed":
        signed = edit(signed,excerpt=signed["excerpt"].replace("đã đối soát và ký phát hành","chưa đối soát và ký phát hành"))
    docs = [signed,
            paper("QP","hiệu lực số đo","đình chỉ sử dụng số đo","",
                  f"Lệnh ngày 3 tháng 5: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
            paper("JK","màu vòng nắp","nâu hạt dẻ","","Vòng nắp có mặt ngoài màu nâu hạt dẻ khi đã bóc giấy.","vòng nắp"),
            paper("EA","khối lượng đai rời","53","g","Đai rời nặng 53 g khi khô, đã tháo kẹp.","đai rời")]
    if profile not in {"both_solo","retired_solo"}:
        note = (" Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu "
                + ("GT" if profile=="both_review" else "FQ-7") + ".")
        docs.append(measured("PS","dung tích và khối lượng","0,542" if profile=="three_values" else "0,529","L",note=note))
    if profile=="replacement":
        docs.append(measured("RN","dung tích bình","529","mL"))
    if profile!="missing_grant":
        docs.append(paper("UM","quyền dùng lại số đo","cho phép dùng lại số đo","",
                          f"Từ ngày 5 tháng 5 đến hết ngày 12 tháng 5, cho đợt {lot}, cho phép dùng lại số đo ở vạch {mark} "
                          f"khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."))
    day=16 if profile.startswith("expired") else 9
    question=f"{product} {variant} ({sku}), đợt {lot}, ngày {day}/5. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question+=" Tôi cũng cần màu của vòng nắp và khối lượng của đai rời."
    req=dict(base["input_for"](question,docs),case_id=f"DEV-GLAZEPOUR-{profile}-{int(compound)}")
    if profile=="denied":
        req["policy"]=dict(req["policy"],rules=[])
    return req


def ticket_text(advice):
    ticket,=advice["next_actions"]
    return ticket["action"], ticket["resume_condition"]


class SignedRecordTests(unittest.TestCase):
    def test_internal_dispute_reports_both_operands_privately(self):
        for profile in ("conflict_locator","conflict_both","three_values","conflict_complete"):
            with self.subTest(profile=profile):
                adv=advise(fixture(profile,False))
                reply=adv["customer_reply"]
                for term in ("GT","ô số","dòng ký","chưa thống nhất"):
                    self.assertIn(term,reply)
                for text in ticket_text(adv):
                    for term in ("0,536 L","536 mL","529 mL","Sổ GT","đơn vị","revision","vị trí"):
                        self.assertIn(term,text)
                    self.assertEqual(text.count("chốt một lần"),1)
                    self.assertNotIn("lấy dòng ký riêng",text)
                    if profile=="conflict_complete":
                        self.assertIn("bản đính chính đã ký",text)
                    if profile=="three_values":
                        self.assertIn("0,542 L",text)
                        self.assertIn("PS",text)

    def test_existing_signature_with_two_missing_references(self):
        for profile in ("both","both_solo","expired_both"):
            with self.subTest(profile=profile):
                adv=advise(fixture(profile,True))
                for text in (adv["customer_reply"],*ticket_text(adv)):
                    for term in ("GT","revision","vị trí","đã ký"):
                        self.assertIn(term,text)
                    self.assertNotIn("thiếu dòng ký riêng",text)
                    self.assertNotIn("lấy dòng ký riêng",text)
        held=advise(fixture("both_review",False))
        self.assertIn("rà soát",held["next_actions"][0]["resume_condition"])

    def test_retired_and_replacement(self):
        for profile in ("retired","retired_solo"):
            resume=ticket_text(advise(fixture(profile,False)))[1]
            for term in ("hiện hành","GT · Sổ GT · C8 · trang 7 hàng GT","đã bị thay thế"):
                self.assertIn(term,resume)
        advice=advise(fixture("replacement",False))
        self.assertEqual(advice["claims"][0]["source_ids"],["RN","UM"])

    def test_expired_permission_has_one_promise_and_one_expiry(self):
        for profile in ("expired_revision","expired_both"):
            with self.subTest(profile=profile):
                reply=advise(fixture(profile,True))["customer_reply"]
                self.assertEqual(reply.count("ngày 12 tháng 5"),1)
                self.assertEqual(reply.count("ngày 16 tháng 5"),1)
                for term in ("tôi sẽ báo","GT","revision","đã ký","UM","quyền","vạch nạp men","HJ-28","sau lệnh QP"):
                    self.assertIn(term,reply if term!="tôi sẽ báo" else reply.lower())
                if profile=="expired_revision":
                    self.assertIn("trang 7 hàng GT",reply)

    def test_decision_binding_and_qualified_components(self):
        for profile in PROFILES:
            for compound in (False,True):
                with self.subTest(profile=profile,compound=compound):
                    req=fixture(profile,compound)
                    adv=advise(req)
                    self.assertEqual(adv,advise(dict(req,records=req["records"][::-1])))
                    numeric=[c for c in adv["claims"] if c["calculation"]]
                    if profile in QUOTABLE:
                        c,=numeric
                        self.assertEqual((adv["decision"],c["calculation"]["result"],c["source_ids"]),
                                         ("ANSWER","529",["RN" if profile=="replacement" else "GT","UM"]))
                    else:
                        self.assertFalse(numeric)
                        self.assertNotRegex(adv["customer_reply"],r"\b(?:0[,.])?(?:529|536|542)\s*(?:mL|L)\b")
                    for term in ("nâu hạt dẻ khi đã bóc giấy","53 g khi khô, đã tháo kẹp"):
                        self.assertEqual(term in adv["customer_reply"],compound and profile!="denied")


if __name__=="__main__":
    unittest.main()
