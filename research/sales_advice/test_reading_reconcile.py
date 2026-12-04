"""Synthetic DEV. Pending cells, signed lines and several distinct sources for one mark."""
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = common["common"], common["edit"]
advise = base["engine"].advise
SKU, NAME, VARIANT = "DK-83", "Bình chia nước men", "bản cổ tròn"
SETUP, LOT, MARK = "gài lẫy ở rãnh ngoài", "LM-14", "châm men"
PROFILES = (
    "signed", "equivalent", "pending", "pending_signed_differs", "empty", "unknown_text", "zero_signed",
    "only_mixed_mismatch", "only_mixed_pending", "only_mixed_pending_note", "only_mixed_ok", "stale_single",
    "two_signed", "three_lines", "four_lines", "mixed_matches_one", "multi_internal", "multi_missing_locator",
    "multi_stop", "unknown_grant", "third_other_lot", "third_other_mark", "third_superseded",
    "pending_foreign", "expired", "bad_policy",
)


def fixture(profile, compound):
    def row(code, field, value, unit, quote, scope=SETUP):
        r = base["row"](code, field, value, unit, sku=SKU, scope=f"{NAME}, {VARIANT}, {scope}")
        return edit(r, document="Sổ "+code, revision="M7", locator="mục 4 ô "+code, excerpt=quote)

    def sheet(code, field, value, unit, *, lot=LOT, mark=MARK, suffix=""):
        quote = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 5 cho {NAME} {VARIANT}, đợt {lot}. "
                 f"Khi {SETUP}, {field} đến vạch {mark} được chốt là {value} {unit}.")
        return row(code,field,value,unit,quote+suffix)

    mixed, single = "dung tích và khối lượng", "dung tích bình"
    docs = [
        row("TS","hiệu lực số đo","đình chỉ sử dụng số đo","",
            f"Lệnh ngày 3 tháng 5: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {LOT} khi {SETUP}."),
        row("MO","quyền dùng lại số đo","cho phép dùng lại số đo","",
            f"Từ ngày 6 tháng 5 đến hết ngày 9 tháng 5, cho đợt {LOT}, cho phép dùng lại số đo ở vạch {MARK} khi {SETUP}. "
            "Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."),
        row("CV","màu vòng nắp","xanh rêu","","Vòng nắp có mặt hướng về giá màu xanh rêu. Màu này chỉ áp dụng cho mặt đó, khi lớp giấy đã bóc.","vòng nắp"),
        row("QP","khối lượng đai rời","52","g","Đai rời nặng 52 g khi khô, đã tháo chốt gỗ.","đai rời"),
    ]
    if not profile.startswith("only_mixed"):
        clean = sheet("HN",single,"482","mL")
        docs.append(edit(clean,state="superseded") if profile=="stale_single" else clean)
    multi = profile.startswith("multi") or profile in ("three_lines","four_lines","two_signed","mixed_matches_one","unknown_grant")
    if multi:
        docs.append(sheet("BY",single,"495","mL"))
    if profile not in ("signed","two_signed","bad_policy"):
        signed = "0,507" if (multi and profile!="mixed_matches_one") or profile=="pending_signed_differs" else "0,482"
        if profile=="zero_signed":
            signed="0"
        note = " Ngừng dùng kết luận HN cho tới khi có xác minh." if profile in ("multi_stop","only_mixed_pending_note") else ""
        combined = sheet("RX",mixed,signed,"L",lot="LM-55" if profile in ("third_other_lot","pending_foreign") else LOT,
                         mark="tráng" if profile=="third_other_mark" else MARK,suffix=note)
        if profile.startswith("pending") or profile in ("only_mixed_pending","only_mixed_pending_note"):
            combined=edit(combined,raw_value="đang tra")
        elif profile in ("empty","unknown_text"):
            combined=edit(combined,raw_value="" if profile=="empty" else "nội bộ 972 mL")
        elif profile in ("only_mixed_mismatch","multi_internal","stale_single"):
            combined=edit(combined,raw_value="0,519")
        elif profile=="zero_signed":
            combined=edit(combined,raw_value="0,482")
        if profile=="multi_missing_locator":
            combined=edit(combined,locator="chưa rõ")
        if profile=="third_superseded":
            combined=edit(combined,state="superseded")
        docs.append(combined)
    if profile=="four_lines":
        docs.append(sheet("ZY",mixed,"0,511","L"))
    if profile=="unknown_grant":
        docs=[r for r in docs if r["source_id"]!="MO"]
    day=10 if profile=="expired" else 8
    question=f"{NAME} {VARIANT} ({SKU}), lô {LOT}, ngày {day}/5. Khi {SETUP}, đến vạch {MARK} là bao nhiêu mL?"
    if compound:
        question+=" Tôi cũng cần màu của vòng nắp và khối lượng của đai rời."
    obj=dict(base["input_for"](question,docs),case_id=f"DEV-GLAZEPOT-{profile}-{int(compound)}")
    if profile=="bad_policy":
        obj["policy"]=dict(obj["policy"],rules=[])
    return obj


class ReadingReconcileTests(unittest.TestCase):
    def test_pending_field_is_distinct_from_the_signed_line(self):
        for p in ("pending","pending_signed_differs","only_mixed_pending","empty","unknown_text","zero_signed"):
            with self.subTest(profile=p):
                f=advise(fixture(p,True))
                reply=f["customer_reply"]
                self.assertNotIn("972",reply)
                if p=="zero_signed":
                    self.assertIn("dòng ký chưa",reply)
                    self.assertNotIn("dòng ký đã",reply)
                else:
                    self.assertIn("dòng ký đã",reply)
                    self.assertIn("ô số",reply)
                    self.assertEqual("đang tra" in reply,p in ("pending","pending_signed_differs","only_mixed_pending"))
                if p=="pending_signed_differs":
                    self.assertIn("HN",reply)
                    self.assertIn("khác",reply)

    def test_missing_single_purpose_line_and_other_issue_both_reach_buyer(self):
        for p in ("only_mixed_mismatch","only_mixed_pending","only_mixed_pending_note","stale_single"):
            with self.subTest(profile=p):
                reply=advise(fixture(p,True))["customer_reply"]
                self.assertIn("ghi chung",reply)
                self.assertIn("dòng ký riêng cho dung tích",reply)
                if p in ("only_mixed_mismatch","stale_single"):
                    self.assertIn("trường số khác dòng ký",reply)

    def test_one_adjudication_per_ticket_and_return_condition(self):
        for p in ("three_lines","four_lines","multi_internal","multi_missing_locator","multi_stop","unknown_grant"):
            with self.subTest(profile=p):
                a,=advise(fixture(p,False))["next_actions"]
                for t in (a["action"],a["resume_condition"]):
                    for term in ("482 mL","495 mL","0,507 L","HN","BY","RX","M7","đơn vị","revision","vị trí"):
                        self.assertIn(term,t)
                    self.assertEqual(t.count("đối soát"),1)
                    self.assertEqual(t.count("chốt"),1)
                    self.assertEqual(t.count("482 mL ["),1)
                    self.assertEqual(t.count("495 mL ["),1)
                    self.assertIn("chỉ bổ sung chứng từ nếu",t)
                    if p=="four_lines":
                        self.assertIn("0,511 L",t)
                    if p=="multi_internal":
                        self.assertIn("0,519 L",t)
                    if p=="multi_stop":
                        self.assertIn("được dùng lại",t)
                        self.assertIn("thay thế",t)
                    if p=="multi_missing_locator":
                        self.assertIn("bổ sung vị trí",t)

    def test_decision_scope_independence_and_order(self):
        for p in PROFILES:
            for c in (False,True):
                with self.subTest(profile=p,compound=c):
                    req=fixture(p,c)
                    f=advise(req)
                    self.assertEqual(f,advise(dict(req,records=list(reversed(req["records"])))))
                    volume=[v for v in f["claims"] if v["calculation"]]
                    self.assertEqual(bool(volume),p in ("signed","equivalent","third_other_mark","third_other_lot","third_superseded","pending_foreign"))
                    if volume:
                        self.assertEqual((volume[0]["source_ids"],volume[0]["calculation"]["result"]),(["HN","MO"],"482"))
                    else:
                        self.assertNotRegex(f["customer_reply"],r"\b(?:\d+[.,])?(?:482|495|507|511|519|972)\s*(?:mL|L)\b")
                    for tok in ("xanh rêu","52 g khi khô, đã tháo chốt gỗ"):
                        self.assertEqual(tok in f["customer_reply"],c and p!="bad_policy")


if __name__ == "__main__":
    unittest.main()
