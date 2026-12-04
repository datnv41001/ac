"""DEV for signed reading clearance. All dossiers and customer questions are synthetic."""
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
edit, base = common["edit"], common["common"]
advise = base["engine"].advise
NAME, VARIANT, SKU, LOT = "Bình chia mực", "bản đế tròn", "EK-42", "LG-72"
MARK, SETUP = "chia mực", "gắn chốt ở nấc giữa"
PROFILES = (
    "clean", "matching", "stop_signed", "verify_signed", "independent_note", "unknown_note",
    "foreign_batch", "future_note", "two_mixed", "wrong_unit", "internal_mismatch", "different",
    "missing_position", "missing_revision", "missing_both", "no_grant", "note_no_grant",
    "wrong_variant_marks", "uncertain_setup", "ambiguous_name", "policy", "no_clean",
    "second_signed", "opposing_signed", "expired", "missing_position_and_mismatch",
    "note_and_discrepancy", "renewed_mark_permit", "replacement", "replacement_expired", "replacement_other_mark",
)


def fixture(profile, compound):
    def row(code, field, value, unit, quote, scope=SETUP):
        record = base["row"](code, field, value, unit, sku=SKU, scope=f"{NAME}, {VARIANT}, {scope}")
        return edit(record, excerpt=quote, document="Phiếu " + code, revision="K8", locator="trang 7 ô " + code)

    def sheet(code, field, value, unit, *, note="", mark=MARK, lot=LOT, day=1, independent=False):
        observation = f"Khi {SETUP}, {field} đến vạch {mark} được chốt là {value} {unit}"
        if independent:
            quote = f"Đo và ký xác nhận ngày {day} tháng 9 cho lô {lot}: {observation}. Phiếu kiểm độc lập, còn hiệu lực."
        else:
            quote = f"Catalog đã đối soát và ký phát hành kết luận ngày {day} tháng 9 cho {NAME} {VARIANT}, đợt {lot}. {observation}."
        return row(code, field, value, unit, quote.rstrip(".") + ", " + note[2:] if note.startswith(", ") else quote + note)

    metric, mixed = "dung tích bình", "dung tích và khối lượng"
    records = [
        row("DK", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
            f"Lệnh ngày 3 tháng 9: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {LOT} khi {SETUP}."),
        row("PK", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
            f"Từ ngày 6 tháng 9 đến hết ngày 8 tháng 9, cho đợt {LOT}, cho phép dùng lại số đo ở vạch {MARK} khi {SETUP}. "
            "Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."),
        row("AD","màu quai rời","đen mờ","","Quai rời có mặt hướng ra ngoài màu đen mờ. Màu này chỉ áp dụng cho mặt đó, khi lớp giấy đã bóc.","quai rời"),
        row("CG","khối lượng chân đế","74","g","Chân đế nặng 74 g khi khô, đã tháo đệm cao su.","chân đế"),
    ]
    replacement = profile.startswith("replacement")
    if profile != "no_clean":
        clean = sheet("JT", metric, "634", "mL")
        records.append(edit(clean,state="superseded") if replacement else clean)
    if replacement:
        records.append(sheet("WM",metric,"688","mL",mark="rửa" if profile=="replacement_other_mark" else MARK,
                             day=5,independent=True))
    if profile in ("second_signed","opposing_signed"):
        records.append(sheet("WC",metric,"634" if profile=="second_signed" else "640","mL",independent=True))
    notes = {"stop_signed":" Ngừng dùng kết luận JT cho tới khi có xác minh.",
             "verify_signed":", cần xác minh trước khi dùng số JT.",
             "unknown_note":" Chờ tổ trưởng rà lại biên bản.",
             "independent_note":" Phải kiểm tra trước khi sử dụng phiếu JT.",
             "note_no_grant":" Ngừng dùng kết luận JT cho tới khi có xác minh.",
             "second_signed":" Ngừng dùng kết luận JT cho tới khi có xác minh.",
             "note_and_discrepancy":", cần xác minh trước khi dùng số JT.",
             "renewed_mark_permit":" Ngừng dùng kết luận JT cho tới khi có xác minh.",
             "foreign_batch":" Ngừng dùng kết luận JT cho tới khi có xác minh.",
             "future_note":" Ngừng dùng kết luận JT cho tới khi có xác minh."}
    if profile not in ("clean","wrong_variant_marks","uncertain_setup","ambiguous_name","policy"):
        paper = sheet("RP",mixed,"0,642" if profile=="different" else "0,634",
                      "kg" if profile=="wrong_unit" else "L",note=notes.get(profile,""),
                      lot="LC-83" if profile=="foreign_batch" else LOT,day=9 if profile=="future_note" else 2,
                      independent=profile=="independent_note")
        if profile in ("internal_mismatch","missing_position_and_mismatch","note_and_discrepancy"):
            paper=edit(paper,raw_value="0,649")
        if profile in ("missing_position","missing_both","missing_position_and_mismatch"):
            paper=edit(paper,locator="chưa rõ")
        if profile in ("missing_revision","missing_both"):
            paper=edit(paper,revision="chưa rõ")
        if replacement:
            records.append(edit(paper,state="superseded",excerpt=paper["excerpt"]+" Ngừng dùng kết luận JT cho tới khi có xác minh."))
        else:
            records.append(paper)
    if profile=="renewed_mark_permit":
        permit=next(r for r in records if r["source_id"]=="PK")
        records.append(edit(permit,source_id="NY",document="Thông báo NY",revision="K9",locator="điều 4",
                            excerpt=permit["excerpt"].replace("ngày 6 tháng", "ngày 7 tháng")))
    if profile=="two_mixed":
        records.append(sheet("ZX",mixed,"0,651","L"))
    if profile=="ambiguous_name":
        records.append(sheet("YR",metric,"590","mL",mark=MARK+" ước tính"))
    if profile in ("no_grant","note_no_grant"):
        records=[r for r in records if r["source_id"]!="PK"]
    variant="bản đế vuông" if profile=="wrong_variant_marks" else VARIANT
    mark=MARK+" và vạch rửa" if profile=="wrong_variant_marks" else MARK
    setup="ước tính không "+SETUP if profile=="uncertain_setup" else SETUP
    ask="ước tính là bao nhiêu" if profile=="ambiguous_name" else "là bao nhiêu"
    day=10 if profile in ("expired","replacement_expired") else 8
    q=f"{NAME} {variant} ({SKU}), lô {LOT}, ngày {day}/9. Khi {setup}, đến vạch {mark} {ask} mL?"
    if compound:
        q+=" Tôi cũng cần màu của quai rời và khối lượng của chân đế."
    result=dict(base["input_for"](q,records),case_id=f"DEV-INK-{profile}-{int(compound)}")
    if profile=="policy":
        result["policy"]=dict(result["policy"],rules=[])
    return result


class ClearanceTests(unittest.TestCase):
    def test_instruction_on_reading(self):
        for p in ("stop_signed","verify_signed","independent_note","second_signed","note_no_grant",
                  "note_and_discrepancy","renewed_mark_permit"):
            with self.subTest(profile=p):
                result=advise(fixture(p,True))
                self.assertFalse(any(c["calculation"] for c in result["claims"]))
                self.assertIn("JT",result["customer_reply"])
                self.assertIn("RP",result["customer_reply"])
                for text in (result["next_actions"][0]["action"],result["next_actions"][0]["resume_condition"]):
                    for word in ("JT","RP","được dùng lại","thay thế","đã ký","revision","vị trí","quyền"):
                        self.assertIn(word,text)
                    if p=="note_and_discrepancy":
                        for word in ("0,649 L","0,634 L","chốt"):
                            self.assertIn(word,text)
                self.assertIn("được dùng lại",result["customer_reply"])
                self.assertIn("thay thế",result["customer_reply"])

    def test_operand_and_resolution(self):
        for profile,terms in (("different",("0,642 L","RP","634 mL","JT")),
                              ("two_mixed",("0,651 L","ZX","634 mL","JT")),
                              ("internal_mismatch",("0,649 L","0,634 L","RP","JT")),
                              ("wrong_unit",("kg","RP","JT"))):
            with self.subTest(profile=profile):
                result=advise(fixture(profile,False))
                for text in (result["next_actions"][0]["action"],result["next_actions"][0]["resume_condition"]):
                    for word in (*terms,"chốt","giá trị","đơn vị","revision","vị trí"):
                        self.assertIn(word,text)

    def test_missing_provenance_is_not_automatic_remeasurement(self):
        for p,terms in (("missing_position",("vị trí",)),("missing_revision",("revision",)),
                        ("missing_both",("revision","vị trí")),("missing_position_and_mismatch",("0,649 L","0,634 L"))):
            with self.subTest(profile=p):
                f=advise(fixture(p,True))
                for t in terms:
                    self.assertIn(t,f["next_actions"][0]["action"])
                if p!="missing_position_and_mismatch":
                    self.assertIn("thiếu",f["customer_reply"])
                    condition=f["next_actions"][0]["resume_condition"]
                    for word in ("RP","JT","chỉ thị","quyền"):
                        self.assertIn(word,condition)
                    self.assertNotIn("lấy dòng đo",condition)

    def test_narrow_questions_and_owner(self):
        f=advise(fixture("ambiguous_name",True))
        for m in ("vạch chia mực","vạch chia mực ước tính"):
            self.assertIn(m,f["next_actions"][0]["action"])
        self.assertIn("ngày 8 tháng 9",f["next_actions"][0]["resume_condition"])
        f=advise(fixture("uncertain_setup",False))
        self.assertIn("ngày 8 tháng 9",f["next_actions"][0]["resume_condition"])
        f=advise(fixture("wrong_variant_marks",True))
        self.assertIn("riêng từng vạch",f["next_actions"][0]["resume_condition"])
        f=advise(fixture("policy",True))
        self.assertIn("Tôi sẽ kiểm tra quyền tư vấn",f["customer_reply"])

    def test_authority_scope_order_and_conditions(self):
        for p in PROFILES:
            for compound in (False,True):
                with self.subTest(profile=p,compound=compound):
                    inp=fixture(p,compound)
                    f=advise(inp)
                    self.assertEqual(f,advise(dict(inp,records=list(reversed(inp["records"])))))
                    volume=[c for c in f["claims"] if c["calculation"]]
                    self.assertEqual(bool(volume),p in ("clean","matching","foreign_batch","future_note","replacement"))
                    if volume:
                        expected=("688",["WM","PK"]) if p=="replacement" else ("634",["JT","PK"])
                        self.assertEqual((volume[0]["calculation"]["result"],volume[0]["source_ids"]),expected)
                    for term in ("đen mờ","74 g khi khô, đã tháo đệm cao su"):
                        self.assertEqual(term in f["customer_reply"],compound and p not in ("wrong_variant_marks","policy"))


if __name__ == "__main__":
    unittest.main()
