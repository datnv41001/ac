"""Synthetic essential-oil dispenser dossiers for disagreement and policy handoff."""
from pathlib import Path
import runpy
import unittest

shared = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = shared["common"], shared["edit"]
advise = base["engine"].advise
SKU, NAME, VARIANT = "LA-76", "Bình chia tinh dầu", "bản cổ vuông"
LOT, MARK, SETUP = "PB-38", "chia hương", "gài nút ở rãnh giữa"
PROFILES = (
    "clean", "equivalent", "cross", "internal", "internal_position", "both_conflicts",
    "note", "note_internal", "note_cross", "note_expired", "note_sibling_lot",
    "note_future", "note_superseded", "two_signed", "signed_and_mixed", "three_values",
    "different_unit", "unreadable", "no_clean", "no_clean_internal", "no_grant",
    "no_policy", "partial_policy", "wrong_authority", "stale_clean",
)


def fixture(profile, compound):
    def row(code, field, value, unit, quote, scope=SETUP):
        r = base["row"](code, field, value, unit, sku=SKU, scope=f"{NAME}, {VARIANT}, {scope}")
        return edit(r, document="Sổ " + code, revision="H4", locator="mục 3 dòng " + code, excerpt=quote)

    def sheet(code, field, value, unit, *, lot=LOT, day=2, note=""):
        quote = (f"Catalog đã đối soát và ký phát hành kết luận ngày {day} tháng 4 cho {NAME} {VARIANT}, đợt {lot}. "
                 f"Khi {SETUP}, {field} đến vạch {MARK} được chốt là {value} {unit}.")
        return row(code, field, value, unit, quote + note)

    rows = [
        row("RS","hiệu lực số đo","đình chỉ sử dụng số đo","",
            f"Lệnh ngày 4 tháng 4: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {LOT} khi {SETUP}."),
        row("OL","quyền dùng lại số đo","cho phép dùng lại số đo","",
            f"Từ ngày 8 tháng 4 đến hết ngày 10 tháng 4, cho đợt {LOT}, cho phép dùng lại số đo ở vạch {MARK} khi {SETUP}. "
            "Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."),
        row("TB","màu tai cài","vàng nhạt","","Tai cài có mặt hướng về giá màu vàng nhạt. Màu này chỉ áp dụng cho mặt đó, khi lớp giấy đã bóc.","tai cài"),
        row("GH","khối lượng nắp rót","81","g","Nắp rót nặng 81 g khi khô, đã tháo vòng đệm.","nắp rót"),
    ]
    if profile not in ("no_clean", "no_clean_internal"):
        signed = sheet("UZ","dung tích bình","527","mL")
        rows.append(edit(signed,state="superseded") if profile=="stale_clean" else signed)
    if profile in ("two_signed","signed_and_mixed","three_values"):
        rows.append(sheet("DF","dung tích bình","539","mL",day=3))
    if profile not in ("clean","two_signed","no_policy","partial_policy","wrong_authority"):
        different = profile in ("cross","both_conflicts","note_cross","three_values")
        paper = sheet("MX","dung tích và khối lượng","0,541" if different else "0,527",
                      "kg" if profile=="different_unit" else "L",
                      lot="PB-64" if profile=="note_sibling_lot" else LOT,
                      day=12 if profile=="note_future" else 3,
                      note=" Ngừng dùng kết luận UZ cho tới khi có xác minh." if profile.startswith("note") else "")
        if profile in ("internal","internal_position","both_conflicts","note_internal","no_clean_internal"):
            paper = edit(paper,raw_value="0,558")
        if profile=="internal_position":
            paper = edit(paper,locator="chưa rõ")
        if profile=="unreadable":
            paper = edit(paper,raw_value="đang tra")
        if profile=="note_superseded":
            paper = edit(paper,state="superseded")
        rows.append(paper)
    if profile=="no_grant":
        rows = [r for r in rows if r["source_id"]!="OL"]
    day = 11 if profile=="note_expired" else 9
    q = f"{NAME} {VARIANT} ({SKU}), lô {LOT}, ngày {day}/4. Khi {SETUP}, đến vạch {MARK} là bao nhiêu mL?"
    if compound:
        q += " Tôi cũng cần màu của tai cài và khối lượng của nắp rót."
    data = dict(base["input_for"](q,rows),case_id=f"DEV-AROMA-{profile}-{int(compound)}")
    if profile in ("no_policy","partial_policy"):
        data["policy"]["rules"] = data["policy"]["rules"][:0 if profile=="no_policy" else 2]
    if profile=="wrong_authority":
        data["policy"]["authority"] = "UNCONFIRMED"
    return data


class ReadingDiscrepancyTests(unittest.TestCase):
    def test_describe_the_actual_disagreements_without_disclosing_the_amounts(self):
        for p in ("cross","internal","internal_position","note_internal","note_cross","both_conflicts","no_clean_internal"):
            with self.subTest(profile=p):
                f=advise(fixture(p,True))
                reply=f["customer_reply"]
                self.assertNotRegex(reply,r"(527|539|541|558)\s*(mL|L)")
                if p in ("cross","both_conflicts","note_cross"):
                    for term in ("MX","UZ","cùng phạm vi","khác"):
                        self.assertIn(term,reply)
                if p in ("internal","internal_position","note_internal","both_conflicts","no_clean_internal"):
                    for term in ("trường số","dòng ký","MX"):
                        self.assertIn(term,reply)
                if p=="internal_position":
                    self.assertIn("thiếu vị trí",reply)
                if p.startswith("note"):
                    self.assertIn("UZ được dùng lại",reply)
                    self.assertIn("thay thế",reply)
                    self.assertIn("đối soát",reply)

    def test_signed_dispute_resolved_in_evidence_order(self):
        for p in ("two_signed","signed_and_mixed","three_values"):
            with self.subTest(profile=p):
                f=advise(fixture(p,False))
                a,=f["next_actions"]
                self.assertEqual(a["role"],"catalog_owner")
                for text in (a["action"],a["resume_condition"]):
                    for term in ("527 mL","539 mL","mục 3 dòng UZ","mục 3 dòng DF","revision","vị trí","chỉ bổ sung chứng từ nếu"):
                        self.assertIn(term,text)
                    self.assertLess(text.index("đối soát"),text.index("chỉ bổ sung chứng từ nếu"))
                    self.assertNotIn("lấy dòng đo đã ký",text)
                    if p=="three_values":
                        self.assertIn("0,541 L",text)

    def test_missing_or_invalid_operands_do_not_establish_a_numeric_disagreement(self):
        internal=advise(fixture("internal",False))
        self.assertNotIn("cho số khác nhau",internal["customer_reply"])
        missing=advise(fixture("unreadable",False))
        self.assertIn("chưa xác minh được",missing["customer_reply"])
        self.assertNotIn("cho số khác nhau",missing["customer_reply"])
        solo=advise(fixture("no_clean_internal",False))
        self.assertNotIn("phiếu đo UZ",solo["customer_reply"])
        for key in ("action","resume_condition"):
            self.assertIn("0,558 L",solo["next_actions"][0][key])
            self.assertIn("0,527 L",solo["next_actions"][0][key])

    def test_policy_resume_has_actor_authority_and_field_level_check(self):
        for p in ("no_policy","partial_policy","wrong_authority"):
            with self.subTest(profile=p):
                f=advise(fixture(p,True))
                self.assertEqual(f["decision"],"HOLD")
                self.assertEqual(f["claims"],[])
                a,=f["next_actions"]
                self.assertEqual(a["role"],"sales")
                for term in ("Sales","thẩm quyền","quy tắc","từng","phiếu đo","quyền","ngày"):
                    self.assertIn(term,a["resume_condition"])

    def test_scoped_authority_components_and_source_order(self):
        for p in PROFILES:
            for compound in (False,True):
                with self.subTest(profile=p,compound=compound):
                    request=fixture(p,compound)
                    f=advise(request)
                    self.assertEqual(f,advise(dict(request,records=list(reversed(request["records"])))))
                    volume=[c for c in f["claims"] if c["calculation"]]
                    self.assertEqual(bool(volume),p in ("clean","equivalent","note_sibling_lot","note_future","note_superseded"))
                    if volume:
                        self.assertEqual(volume[0]["source_ids"],["UZ","OL"])
                        self.assertEqual(volume[0]["calculation"]["result"],"527")
                    else:
                        self.assertNotRegex(f["customer_reply"],r"(527|539|541|558)\s*(mL|L)")
                    for term in ("vàng nhạt","81 g khi khô, đã tháo vòng đệm"):
                        self.assertEqual(term in f["customer_reply"],compound and p not in ("no_policy","partial_policy","wrong_authority"))
                    if p in ("equivalent","different_unit","unreadable","no_clean","stale_clean"):
                        self.assertNotIn("cho số khác",f["customer_reply"])


if __name__ == "__main__":
    unittest.main()
