"""Countercheck remedies and conditional permit excerpts, on a separate synthetic product."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_dossier_clearance.py")))
engine = parent["engine"]
profiles = {
    "mass":"alternate_mass", "unlocated":"alternate_unlocated", "wrong_batch":"alternate_wrong_lot",
    "restricted":"ambiguous_grant", "current":"alternate", "future":"late_log", "concurrent":"concurrent",
    "expired":"alternate_expired", "reading_conflict":"different", "written":"written",
    "restrict_plus_mass":"ambiguous_grant", "missing_trace_expired":"alternate_unlocated",
    "different_location":"ambiguous_grant", "other_mark":"alternate_wrong_lot",
}
names = {"CP-746":"HT-459","Bầu chia nước pha màu":"Bình chia dịch tráng men",
         "NV-491":"VD-583","NV-490":"VD-580","chia màu":"cấp men","628":"715","634":"721",
         "AZB":"BM","AZ":"TK","VL":"NH","NP":"QT","BB":"PX","CD":"CY","Sổ trạm Đông":"Sổ trạm men",
         "vàng nhạt":"đỏ gạch","39 g":"41 g"}
def fixture(profile, compound):
    data=parent["fixture"](profiles[profile],compound)
    serialized=json.dumps(data,ensure_ascii=False)
    data=json.loads(re.sub("|".join(map(re.escape,names)),lambda m:names[m[0]],serialized))
    rows={r["source_id"]:r for r in data["records"]}
    rows["CN"]["raw_value"]="41"
    if profile=="restrict_plus_mass":
        data["records"].remove(rows["QT"])
        rows["NH"].update(raw_unit="g",excerpt=rows["NH"]["excerpt"].replace("0,715 L","0,715 g"))
    if profile=="missing_trace_expired":
        rows["TK"]["excerpt"]=rows["TK"]["excerpt"].replace("hết 20/6","hết 19/6")
    if profile=="different_location":
        rows["BM"]["locator"]="mục 7 dòng 5"
    if profile=="other_mark":
        rows["NH"]["excerpt"]=rows["NH"]["excerpt"].replace("VD-580","VD-583").replace("vạch cấp men","vạch rửa")
    data["case_id"]=f"DEV-ENAMEL-{profile}-{compound}"
    data["records"].reverse()
    for row in data["records"]:
        row["record_sha256"]=engine["canonical_hash"]({k:v for k,v in row.items() if k!="record_sha256"})
    return data

class CountercheckRemedy(unittest.TestCase):
    def test_countercheck_and_authority(self):
        for profile in profiles:
            for w in (0,1):
                with self.subTest(profile=profile,compound=w):
                    output=engine["advise"](fixture(profile,w))
                    ready=profile in {"current","future","concurrent","written","different_location"}
                    self.assertEqual(output["decision"],"ANSWER" if ready else "PARTIAL" if w else "HOLD")
                    reply=output["customer_reply"]
                    self.assertEqual("715 mL" in reply,ready)
                    if not ready:
                        self.assertNotRegex(reply,r"\d\s*(?:mL|L)\b")
                    if w:
                        self.assertIn("đỏ gạch",reply)
                        self.assertIn("41 g",reply)
                    ticket,=output["next_actions"]
                    self.assertEqual(ticket["role"],"sales" if ready else "catalog_owner")
                    for field in ("action","resume_condition"):
                        task=ticket[field]
                        if profile in {"mass","wrong_batch","unlocated","restrict_plus_mass","missing_trace_expired"}:
                            self.assertNotIn("Lấy dòng hiện hành đã ký độc lập",task)
                            self.assertNotIn("Xác thực QT",task)
                            self.assertIn("Chỉ khi",task)
                            self.assertIn("CY",task)
                            if profile=="wrong_batch":
                                for ref in ("VD-580","VD-583","NH","F7","mục 6 dòng 3"):
                                    self.assertIn(ref,task)
                            if profile=="mass":
                                self.assertIn("0,715 g",task)
                            if profile=="unlocated":
                                self.assertIn("vị trí",task)
                                self.assertIn("TK",task)
                            if profile=="missing_trace_expired":
                                self.assertIn("hết hạn",task)
                        if profile in {"restricted","restrict_plus_mass"}:
                            for ref in ("bản gốc","BM","TK","mở lại"):
                                self.assertIn(ref,task)
                            self.assertNotIn("chưa có quyền độc lập",task)
                        if profile=="different_location":
                            self.assertNotIn("cùng vị trí",task)
                        if profile=="other_mark":
                            self.assertNotIn("sai đợt",task)
if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,w) for p in profiles for w in (0,1)],ensure_ascii=False))
    else:
        unittest.main()
