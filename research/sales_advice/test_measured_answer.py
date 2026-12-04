"""Public DEV: syrup dispenser. Vary what is uncertain and which paper authorizes a reply."""
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = common["common"], common["edit"]
advise = base["engine"].advise
NAME, VARIANT, MISSING, SKU = "Bình chia siro", "bản cổ thấp", "bản cổ cao", "CB-37"
LOT, SETUP, MARK = "KM-59", "gài vòng ở nấc trên", "rót siro"
PROFILES = (
    "estimate", "estimate_short", "estimate_no_right", "estimate_missing_sheet", "estimate_neg_setup",
    "equivalent", "equivalent_reverse", "mixed_only", "different_amount", "bad_unit", "raw_mismatch",
    "extra_clause", "superseded_sheet", "different_batch", "later_stop", "conflicting_clean",
    "wrong_variant", "other_day_variant", "two_marks_variant", "component_first_variant", "policy_denied",
    "mark_named_estimate", "mixed_note_comma", "multiple_mixed", "unverified_mixed", "compatible_without_permission",
)


def fixture(profile, compound):
    def row(sid, field, val, unit, quote, scope=SETUP):
        source = base["row"](sid,field,val,unit,sku=SKU,scope=f"{NAME}, {VARIANT}, {scope}")
        return edit(source,document="Biên bản "+sid,revision="S6",locator="phần 5 dòng "+sid,excerpt=quote)

    def sheet(sid,field,val,unit,lot=LOT):
        return row(sid,field,val,unit,
                   f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 8 cho {NAME} {VARIANT}, đợt {lot}. "
                   f"Khi {SETUP}, {field} đến vạch {MARK} được chốt là {val} {unit}.")

    def stop(sid,day):
        return row(sid,"hiệu lực số đo","đình chỉ sử dụng số đo","",
                   f"Lệnh ngày {day} tháng 8: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {LOT} khi {SETUP}.")

    permit=row("AL","quyền dùng lại số đo","cho phép dùng lại số đo","",
               f"Từ ngày 9 tháng 8 đến hết ngày 11 tháng 8, cho đợt {LOT}, cho phép dùng lại số đo ở vạch {MARK} khi {SETUP}. "
               "Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")
    rows=[stop("IN",5),permit,
          row("DI","màu đai bên","nâu nhạt","","Đai bên có mặt hướng về giá màu nâu nhạt. Màu này chỉ áp dụng cho mặt đó, khi lớp giấy đã bóc.","đai bên"),
          row("LO","khối lượng nắp rời","63","g","Nắp rời nặng 63 g khi khô, đã tháo chốt nhựa.","nắp rời")]
    if profile not in ("mixed_only","estimate_missing_sheet"):
        clean=sheet("VN","dung tích bình","916","mL")
        rows.append(edit(clean,state="superseded") if profile=="superseded_sheet" else clean)
    amount = "0,921" if profile=="different_amount" else "0,916"
    if profile in ("equivalent","equivalent_reverse","mixed_only","different_amount","bad_unit","raw_mismatch",
                   "extra_clause","superseded_sheet","different_batch","later_stop","conflicting_clean",
                   "mixed_note_comma","multiple_mixed","unverified_mixed","compatible_without_permission"):
        field = "khối lượng và dung tích" if profile=="equivalent_reverse" else "dung tích và khối lượng"
        mixed=sheet("XM",field,amount,"kg" if profile=="bad_unit" else "L","KM-85" if profile=="different_batch" else LOT)
        if profile=="raw_mismatch":
            mixed=edit(mixed,raw_value="0,950")
        if profile=="extra_clause":
            mixed=edit(mixed,excerpt=mixed["excerpt"]+" Ngừng dùng kết luận VN cho tới khi có xác minh.")
        if profile=="mixed_note_comma":
            mixed=edit(mixed,excerpt=mixed["excerpt"].rstrip(".")+", cần xác minh trước khi dùng số VN.")
        if profile=="unverified_mixed":
            mixed=edit(mixed,locator="chưa rõ")
        rows.append(mixed)
        if profile=="multiple_mixed":
            rows.append(sheet("QS",field,"0,922","L"))
    if profile=="later_stop":
        rows.append(stop("GS",10))
    if profile=="conflicting_clean":
        rows.append(sheet("WC","dung tích bình","920","mL"))
    variant = MISSING if profile in ("wrong_variant","other_day_variant","two_marks_variant","component_first_variant") else VARIANT
    day = 12 if profile in ("estimate_no_right","other_day_variant","compatible_without_permission") else 11
    setup = "ước tính không "+SETUP if profile=="estimate_neg_setup" else SETUP
    mark = MARK+" và vạch rửa" if profile=="two_marks_variant" else MARK
    ask = "ước tính là bao nhiêu" if profile.startswith("estimate") and profile!="estimate_neg_setup" else "là bao nhiêu"
    if profile=="estimate_short":
        ask="ước tính bao nhiêu"
    if profile=="mark_named_estimate":
        mark=MARK+" ước tính"
        rows.append(sheet("TE","dung tích bình","810","mL",lot=LOT))
        rows[-1]=edit(rows[-1],excerpt=rows[-1]["excerpt"].replace("vạch "+MARK+" được","vạch "+mark+" được"))
    q=f"{NAME} {variant} ({SKU}), lô {LOT}, ngày {day}/8. "
    if profile=="component_first_variant":
        q+="Cho biết màu của thân bình. "
    q+=f"Khi {setup}, đến vạch {mark} {ask} mL?"
    if compound:
        q+=" Tôi cũng cần màu của đai bên và khối lượng của nắp rời."
    obj=dict(base["input_for"](q,rows),case_id=f"DEV-SYRUP-{profile}-{int(compound)}")
    if profile=="policy_denied":
        obj["policy"]=dict(obj["policy"],rules=[])
    return obj


class MeasuredAnswerTests(unittest.TestCase):
    def test_signed_answer_even_if_buyer_uses_estimate_or_mixed_record_agrees(self):
        for p in ("estimate","estimate_short","equivalent","equivalent_reverse","different_batch"):
            for compound in (False,True):
                with self.subTest(p=p,compound=compound):
                    f=advise(fixture(p,compound))
                    self.assertEqual(f["decision"],"ANSWER")
                    c,=[c for c in f["claims"] if c["calculation"]]
                    self.assertEqual(c["source_ids"],["VN","AL"])
                    self.assertIn("ngày 11 tháng 8: 916 mL",f["customer_reply"])
                    if p!="different_batch":
                        self.assertIn("VN",f["customer_reply"])
                        self.assertIn("AL",f["customer_reply"])
                    self.assertEqual([a["role"] for a in f["next_actions"]],["sales"])

    def test_unsafe_evidence_or_uncertain_configuration_never_releases_the_number(self):
        for p in ("estimate_no_right","estimate_missing_sheet","estimate_neg_setup","mixed_only","different_amount",
                  "bad_unit","raw_mismatch","extra_clause","superseded_sheet","later_stop","conflicting_clean",
                  "mixed_note_comma","multiple_mixed","unverified_mixed","compatible_without_permission","mark_named_estimate"):
            with self.subTest(p=p):
                f=advise(fixture(p,True))
                self.assertFalse(any(c["calculation"] for c in f["claims"]))
                self.assertNotRegex(f["customer_reply"],r"(916|920|921) mL")
                self.assertIn("63 g khi khô, đã tháo chốt nhựa",f["customer_reply"])
                if p!="mark_named_estimate":
                    self.assertEqual(f["next_actions"][0]["role"],"customer" if p=="estimate_neg_setup" else "catalog_owner")

    def test_variant_ticket_and_return_condition_stand_alone(self):
        for p in ("wrong_variant","other_day_variant","two_marks_variant","component_first_variant"):
            for compound in (False,True):
                with self.subTest(p=p,compound=compound):
                    f=advise(fixture(p,compound))
                    self.assertEqual(f["decision"],"HOLD")
                    self.assertFalse(f["claims"])
                    a,=f["next_actions"]
                    self.assertEqual(a["role"],"catalog_owner")
                    for part in ("action","resume_condition"):
                        for term in (SKU,MISSING,LOT,SETUP,MARK,"phiếu đo","quyền","ngày 12 tháng 8" if p=="other_day_variant" else "ngày 11 tháng 8"):
                            self.assertIn(term,a[part])
                        self.assertEqual("vạch rửa" in a[part],p=="two_marks_variant")
                    for field in ("màu đai bên","khối lượng nắp rời"):
                        for text in (a["action"],a["resume_condition"],f["customer_reply"]):
                            self.assertEqual(field in text,compound)
                    if p=="component_first_variant":
                        self.assertIn("màu thân bình",a["action"])
                    self.assertNotRegex(f["customer_reply"],"nâu nhạt|63 g|916 mL")
                    if compound:
                        for term in ("mặt quan sát","điều kiện cân"):
                            self.assertIn(term,a["action"])
                            self.assertIn(term,a["resume_condition"])

    def test_output_invariant_under_source_reordering_and_missing_authority(self):
        for p in PROFILES:
            with self.subTest(p=p):
                obj=fixture(p,True)
                f=advise(obj)
                self.assertEqual(f,advise(dict(obj,records=list(reversed(obj["records"])))))
                if p=="policy_denied":
                    self.assertFalse(f["claims"])
                    self.assertEqual(f["next_actions"][0]["role"],"sales")

    def test_missing_variant_cannot_turn_commercial_questions_into_catalog_authority(self):
        obj=fixture("wrong_variant",False)
        f=advise(dict(obj,question=obj["question"]+" Tôi cũng cần tồn kho."))
        self.assertEqual(f["decision"],"HOLD")
        self.assertFalse(f["claims"])
        for a in f["next_actions"]:
            self.assertNotIn("Sales được báo riêng tồn kho",a["resume_condition"])


if __name__ == "__main__":
    unittest.main()
