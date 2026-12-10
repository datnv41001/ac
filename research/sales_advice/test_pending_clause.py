"""DEV pairs for the difference between a pending clause and a disputed measurement."""
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = common["common"], common["edit"]
advise = base["engine"].advise

PROFILES = ("same_sheet", "other_sheet", "reverse", "unsigned_detail", "equal",
            "different_units", "later_grant", "missing_locator", "other_directive",
            "two_stops", "usable_right", "both_current", "agree_current", "denied")

def fixture(profile, compound):
    product, variant, sku = "Bình chia hồ nhãn", "bản quai thấp", "HN-45"
    setup, lot, mark = "gài chốt ở rãnh trong", "JG-26", "chia hồ"

    def row(code, field, value, unit, quote, part=setup):
        raw = base["row"](code,field,value,unit,sku=sku,scope=f"{product}, {variant}, {part}")
        return edit(raw,document="Sổ "+code,revision="M2",locator="trang 8 ô "+code,excerpt=quote)

    def signed(code, field, value, unit, notes=""):
        quote = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 6 cho {product} {variant}, đợt {lot}. "
                 f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}.")
        return row(code,field,value,unit,quote+notes)

    volume, mixed = "dung tích bình", "dung tích và khối lượng"
    stop = " Ngừng dùng kết luận RV cho tới khi có xác minh."
    annex = " Cần kiểm tra phụ lục của biểu mẫu."
    waiting = " Điều khoản bổ sung vẫn chờ xác minh."
    order = stop+annex+waiting
    if profile=="reverse":
        order=waiting+annex+stop
    elif profile=="other_sheet":
        order=stop+annex
    elif profile=="unsigned_detail":
        order=stop+" Điều khoản khác đang chờ xác nhận."
    elif profile=="other_directive":
        order+=" Không được sử dụng kết luận ME."
    elif profile=="two_stops":
        order+=" Ngừng dùng kết luận ME cho tới khi có xác minh."

    left=("0,724","L") if profile=="different_units" else ("724","mL")
    right=("737","mL") if profile=="different_units" else ("0,724" if profile in ("equal","agree_current") else "0,737","L")
    left_row=signed("RV",volume,*left)
    note=edit(signed("AT",mixed,"552","mL",order),raw_value="557")
    mass=edit(signed("CY",volume,"459","g"),raw_value="461",raw_unit="mL")
    if profile in ("usable_right","both_current","agree_current"):
        note, mass = edit(note,state="superseded"), edit(mass,state="superseded")
    if profile=="usable_right":
        left_row=edit(left_row,state="superseded")
    if profile=="missing_locator":
        note=edit(note,locator="chưa ghi")
    when=18 if profile=="later_grant" else 10
    rows=[left_row, signed("ME",volume,*right), note, mass,
          row("KG","hiệu lực số đo","đình chỉ sử dụng số đo","",
              f"Lệnh ngày 7 tháng 6: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
          row("BY","quyền dùng lại số đo","cho phép dùng lại số đo","",
              f"Từ ngày {when} tháng 6 đến hết ngày 27 tháng 6, cho đợt {lot}, cho phép dùng lại số đo "
              f"ở vạch {mark} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."),
          row("LC","màu nắp","tím nhạt","","Nắp màu tím nhạt khi đã bóc màng.","nắp"),
          row("OM","khối lượng đai","36","g","Đai nặng 36 g khi khô, đã gỡ móc.","đai")]
    if profile=="other_sheet":
        rows.append(signed("PK",mixed,"544","mL",waiting))
    q=f"{product} {variant} ({sku}), đợt {lot}, ngày 16/6. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        q+=" Tôi cũng cần màu của nắp và khối lượng của đai."
    req=dict(base["input_for"](q,rows),case_id=f"DEV-LABELPASTE-{profile}-{int(compound)}")
    if profile=="denied":
        req["policy"]=dict(req["policy"],rules=[])
    return req


class PendingClauseTests(unittest.TestCase):
    def test_scope_precedes_numeric_reconciliation(self):
        for profile in ("same_sheet","other_sheet","reverse","unsigned_detail","equal","different_units","later_grant"):
            with self.subTest(profile=profile):
                result=advise(fixture(profile,False))
                ticket,=result["next_actions"]
                self.assertEqual(ticket["role"],"catalog_owner")
                for text in (result["customer_reply"],ticket["action"],ticket["resume_condition"]):
                    for term in ("điều khoản","chờ xác nhận","ME","JG-26","rãnh trong","ngày 16 tháng 6"):
                        self.assertIn(term,text)
                    self.assertNotIn("CY",text)
                    self.assertNotIn("557 mL",text)
                    self.assertNotIn("552 mL",text)
                    if profile!="unsigned_detail":
                        self.assertIn("phụ lục",text)
                    if profile=="other_sheet":
                        self.assertIn("PK",text)
                    if profile=="later_grant":
                        self.assertIn("18 tháng 6",text)
                for text in (ticket["action"],ticket["resume_condition"]):
                    self.assertIn("nội dung",text)
                    self.assertIn("AT · Sổ AT · M2 · trang 8 ô AT",text)
                    self.assertIn("ME · Sổ ME · M2 · trang 8 ô ME",text)
                    self.assertEqual(text.count("đối soát"),int(profile!="equal"))
                    if profile!="equal":
                        for term in ("RV đã được mở lại","cùng đủ điều kiện","lệch 13 mL","revision và vị trí"):
                            self.assertIn(term,text)
                    if profile!="later_grant":
                        self.assertIn("dùng dòng ME với BY",text)
                    if profile=="other_sheet":
                        self.assertIn("PK · Sổ PK · M2 · trang 8 ô PK",text)

    def test_only_current_evidence_supports_release(self):
        for profile in PROFILES:
            for compound in (False,True):
                with self.subTest(profile=profile,compound=compound):
                    req=fixture(profile,compound)
                    result=advise(req)
                    self.assertEqual(result,advise(dict(req,records=list(reversed(req["records"])))))
                    claims=[c for c in result["claims"] if c["calculation"]]
                    if profile in ("usable_right","agree_current"):
                        self.assertEqual(result["decision"],"ANSWER")
                        claim,=claims
                        self.assertEqual(claim["calculation"]["result"],"737" if profile=="usable_right" else "724")
                        self.assertTrue({"ME","BY"} <= set(claim["source_ids"]))
                        if profile=="usable_right":
                            self.assertNotIn("RV",claim["source_ids"])
                    else:
                        self.assertFalse(claims)
                        self.assertEqual(result["decision"],"PARTIAL" if compound and profile!="denied" else "HOLD")
                        self.assertNotRegex(result["customer_reply"],r"\b(?:724|737|0,724|0,737)\s*(?:mL|L)\b")
                    for term in ("tím nhạt khi đã bóc màng","36 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in result["customer_reply"],compound and profile!="denied")

if __name__=="__main__":
    unittest.main()
