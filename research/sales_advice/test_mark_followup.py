"""Synthetic DEV for a resin dispenser with independently scoped facts and permissions."""
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = common["common"], common["edit"]
advise = base["engine"].advise
PRODUCT, VARIANT, SKU = "Ca cấp nhựa", "bản quai cong", "NR-54"
SETUP, MARK, OTHER, LOT = "gài chốt ở nấc dưới", "cấp nhựa", "xả đáy", "BM-28"
PROFILES = ("body_first", "body_last", "body_known", "body_stale", "expired_and_body",
            "estimated_choice", "estimated_single", "estimate_quantity", "mixed",
            "mixed_with_clean", "mixed_other_mark", "mixed_other_lot", "mixed_future",
            "mixed_other_sku", "mixed_expired", "two_marks", "two_levels",
            "only_permission_other", "only_reading_other", "wrong_variant", "body_polite", "two_sparse")


def fixture(profile, compound):
    def row(sid, field, value, unit, quote, scope=SETUP, **kwargs):
        item = base["row"](sid,field,value,unit,sku=SKU,scope=f"{PRODUCT}, {VARIANT}, {scope}")
        return edit(item, document="Sổ "+sid, revision="J7", locator="mục 2 dòng "+sid, excerpt=quote, **kwargs)

    def signed(sid, mark, amount, unit, *, field="dung tích ca", lot=LOT, day=3, **kwargs):
        return row(sid,field,amount,unit,
                   f"Catalog đã đối soát và ký phát hành kết luận ngày {day} tháng 7 cho {PRODUCT} {VARIANT}, đợt {lot}. "
                   f"Khi {SETUP}, {field} đến vạch {mark} được chốt là {amount} {unit}.", **kwargs)

    def permit(sid, mark, day):
        return row(sid,"quyền dùng lại số đo","cho phép dùng lại số đo","",
                   f"Từ ngày {day} tháng 7 đến hết ngày 14 tháng 7, cho đợt {LOT}, cho phép dùng lại số đo ở vạch {mark} khi {SETUP}. "
                   "Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")

    def stop(sid, day):
        return row(sid,"hiệu lực số đo","đình chỉ sử dụng số đo","",
                   f"Lệnh ngày {day} tháng 7: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {LOT} khi {SETUP}.")

    start = f"{PRODUCT} {VARIANT} ({SKU}), lô {LOT}, "
    when = "ngày 14/7"
    mark, setup = MARK, SETUP
    body = "Cho biết màu của thân ca."
    body_ask = profile.startswith("body_") or profile=="expired_and_body"
    rows = [stop("NA",1),permit("UL",MARK,4),stop("TP",12),permit("VO",MARK,14),
            row("DI","màu móc treo","xanh lam","","Móc treo có mặt hướng về giá màu xanh lam. Màu này chỉ áp dụng cho mặt đó, khi lớp giấy đã bóc.","móc treo"),
            row("LO","khối lượng cốc rời","57","g","Cốc rời nặng 57 g khi khô, đã tháo chốt thép.","cốc rời")]
    if profile not in ("mixed","mixed_expired"):
        rows.append(signed("BT",MARK,"783","mL"))
    if profile.startswith("mixed"):
        wrong_sku = profile=="mixed_other_sku"
        rows.append(signed("CX",OTHER if profile=="mixed_other_mark" else MARK,"0,783","L",
                           field="khối lượng và dung tích",lot="BM-39" if profile=="mixed_other_lot" else LOT,
                           day=17 if profile=="mixed_future" else 3,sku="NR-85" if wrong_sku else SKU))
    if profile in ("body_known","body_stale"):
        rows.append(row("HD","màu thân ca","đỏ gạch","","Thân ca màu đỏ gạch khi lớp lót đã tháo.","thân ca",
                        state="superseded" if profile=="body_stale" else "current"))
    if profile in ("expired_and_body","mixed_expired"):
        when="ngày 15/7"
    if profile.startswith("estimated"):
        setup="ước tính không "+SETUP
        if profile=="estimated_choice":
            mark += " hay vạch "+OTHER
    if profile in ("two_marks","two_levels","only_permission_other","only_reading_other","two_sparse"):
        mark += " và vạch "+OTHER
        when="từ 11 đến 14/7"
        if profile=="two_sparse":
            when="ngày 11, 13 và 14/7"
        if profile in ("two_levels","only_reading_other"):
            rows.append(signed("OM",OTHER,"422","mL"))
        if profile in ("two_levels","only_permission_other"):
            rows.append(permit("NY",OTHER,14))
    question = start + when + ". "
    if body_ask and profile!="body_last":
        question += body+" "
    question += f"Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if profile=="body_last":
        question += " "+body
    if profile=="body_polite":
        question = question.replace("Cho biết màu của thân ca.","Tôi cũng cần màu của thân ca.")
    if profile=="estimate_quantity":
        question=question.replace("là bao nhiêu", "ước tính là bao nhiêu")
    if profile=="wrong_variant":
        question=question.replace(VARIANT,"bản quai thẳng")
    if compound:
        question += " Tôi cũng cần màu của móc treo và khối lượng của cốc rời."
    return dict(base["input_for"](question,rows),case_id=f"DEV-RESIN-{profile}-{int(compound)}")


class MarkFollowupTests(unittest.TestCase):
    def test_property_request_can_be_answered_or_assigned_independently(self):
        for p in ("body_first","body_last","body_known","body_stale","expired_and_body","body_polite"):
            with self.subTest(p=p):
                first=advise(fixture(p,False))
                reply=first["customer_reply"]
                self.assertEqual("783 mL" in reply,p!="expired_and_body")
                self.assertEqual("đỏ gạch" in reply,p=="body_known")
                self.assertNotIn("xanh lam",reply)
                tickets=first["next_actions"]
                if p!="body_known":
                    a,=[a for a in tickets if "màu thân ca" in a["action"]]
                    self.assertEqual(a["role"],"catalog_owner")
                    self.assertIn("màu thân ca",a["resume_condition"])
                    self.assertIn(SKU, a["action"])
                    self.assertIn(VARIANT, a["resume_condition"])
                    self.assertNotIn("quyền",a["resume_condition"])
                    self.assertFalse(any(a["role"]=="customer" for a in tickets))
                else:
                    self.assertEqual(first["decision"],"ANSWER")
                    self.assertIn("lớp lót đã tháo",reply)

    def test_uncertain_actual_setup(self):
        for p in ("estimated_choice","estimated_single"):
            with self.subTest(p=p):
                first=advise(fixture(p,True))
                a,=first["next_actions"]
                self.assertEqual(a["role"],"customer")
                self.assertIn("chốt",a["action"])
                self.assertIn("vị trí",a["action"])
                self.assertNotRegex(a["action"],"ngày|đợt|phạm vi")
                self.assertEqual("cả hai" in a["action"],p=="estimated_choice")
                for v in ("quyền","phiếu đo",LOT,"cấu hình"):
                    self.assertIn(v,a["resume_condition"])
                self.assertNotIn("783 mL",first["customer_reply"])

    def test_only_same_scope_mixed_signed_measurement_is_referred(self):
        for p in ("mixed","mixed_with_clean","mixed_expired","mixed_other_mark","mixed_other_lot","mixed_future","mixed_other_sku"):
            with self.subTest(p=p):
                first=advise(fixture(p,False))
                blocked=p in ("mixed","mixed_expired")
                self.assertEqual("783 mL" in first["customer_reply"],not blocked)
                if blocked:
                    a,=first["next_actions"]
                    for v in ("CX","khối lượng","dung tích"):
                        self.assertIn(v,first["customer_reply"])
                    self.assertIn("CX · Sổ CX · J7 · mục 2 dòng CX",a["action"])
                    self.assertIn("dung tích",a["resume_condition"])
                    self.assertEqual("Quyền dùng lại đúng phạm vi đã có." in a["action"],p!="mixed_expired")
                    self.assertNotIn("0,783 L",first["customer_reply"])

    def test_two_marks_each_keep_their_own_readings_and_rights(self):
        for p in ("two_marks","two_levels","only_permission_other","only_reading_other","two_sparse"):
            with self.subTest(p=p):
                first=advise(fixture(p,True))
                blocks=first["customer_reply"].split("\n\n")
                sections={m:next(b for b in blocks if b.startswith("Vạch "+m+" —")) for m in (MARK,OTHER)}
                self.assertIn("783 mL",sections[MARK])
                self.assertNotIn("422 mL",sections[MARK])
                self.assertNotIn("783 mL",sections[OTHER])
                self.assertIn("TP",sections[MARK])
                self.assertEqual("422 mL" in sections[OTHER],p=="two_levels")
                self.assertEqual(sections[OTHER].count("phiếu đo đã ký và quyền"),1 if p in ("two_marks","only_permission_other","two_sparse") else 0)
                if p=="two_marks":
                    self.assertIn("từ ngày 11 tháng 7 đến hết ngày 14 tháng 7",sections[OTHER])
                if p=="two_sparse":
                    self.assertIn("ngày 11 tháng 7, ngày 13 tháng 7 và ngày 14 tháng 7",sections[OTHER])
                    self.assertNotIn("ngày 12 tháng 7",sections[OTHER])
                self.assertNotIn("cấu hình thực tế",first["customer_reply"])
                self.assertTrue(all(a["role"]=="catalog_owner" for a in first["next_actions"]))

    def test_no_claim_on_unsupported_estimate_or_variant_and_qualifiers_preserved(self):
        for p in PROFILES:
            for compound in (False,True):
                with self.subTest(p=p,compound=compound):
                    obj=fixture(p,compound)
                    first=advise(obj)
                    self.assertEqual(first,advise(dict(obj,records=obj["records"][::-1])))
                    if p=="wrong_variant":
                        self.assertNotIn("783 mL",first["customer_reply"])
                    if p=="estimate_quantity":
                        self.assertIn("ngày 14 tháng 7: 783 mL",first["customer_reply"])
                    if p!="wrong_variant":
                        self.assertEqual("57 g khi khô, đã tháo chốt thép" in first["customer_reply"],compound)
                        self.assertEqual("xanh lam" in first["customer_reply"],compound)


if __name__ == "__main__":
    unittest.main()
