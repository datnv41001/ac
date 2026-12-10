"""Development dossier pairs. All records are synthetic."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_signed_dossier.py")))
engine = parent["engine"]
profiles = {
    "concurrent": "duplicate_grant", "overlap": "duplicate_grant",
    "alternate": "missing_line", "late_log": "future_reading", "different": "dispute",
    "missing_setup": "open_scope", "suspension": "unknown_clause",
    "other_journal": "wrong_memo", "signature_identity": "wrong_identity",
    "alternate_mass": "missing_line", "alternate_unlocated": "future_reading",
    "alternate_wrong_lot": "missing_line", "alternate_expired": "missing_line",
    "ambiguous_grant": "duplicate_grant", "matched": "equal", "written": "memo",
}
ready = {"concurrent","overlap","alternate","late_log","matched","written"}
names = {"GB-318":"CP-746","GB-319":"CP-747","Bình rót hồ giấy":"Bầu chia nước pha màu",
         "MT-246":"NV-491","lắp vòng ở nấc cao":"lắp chốt ở nấc giữa","rót chuẩn":"chia màu",
         "457":"628","461":"634","43 g":"39 g","xanh than":"vàng nhạt","Sổ trạm Bắc":"Sổ trạm Đông",
         "TL":"NP","GR":"AZ","GS":"AZB","DL":"VL","KL":"BB","QD":"CD"}
def fixture(profile, compound):
    raw = json.dumps(parent["fixture"](profiles[profile], compound),ensure_ascii=False)
    data = json.loads(re.sub("|".join(map(re.escape,names)),lambda m:names[m[0]],raw))
    rows = {r["source_id"]:r for r in data["records"]}
    rows["CN"]["raw_value"]="39"
    if profile=="overlap":
        rows["AZB"]["excerpt"]=rows["AZB"]["excerpt"].replace("Cấp ngày 7/6","Cấp ngày 9/6")
    if profile=="alternate_mass":
        rows["VL"].update(raw_unit="g",excerpt=rows["VL"]["excerpt"].replace("0,628 L","0,628 g"))
    if profile=="alternate_unlocated":
        rows["VL"]["locator"]="chưa ghi vị trí"
    if profile=="alternate_wrong_lot":
        rows["VL"]["excerpt"]=rows["VL"]["excerpt"].replace("NV-491","NV-490")
    if profile=="alternate_expired":
        rows["AZ"]["excerpt"]=rows["AZ"]["excerpt"].replace("hết 20/6","hết 19/6")
    if profile=="ambiguous_grant":
        rows["AZB"]["excerpt"]+=" Tạm dừng dùng quyền này cho tới khi có thông báo."
    data["case_id"]=f"DEV-PIGMENT-{profile}-{compound}"
    for r in data["records"]:
        r["record_sha256"]=engine["canonical_hash"]({k:v for k,v in r.items() if k!="record_sha256"})
    return data

class Clearance(unittest.TestCase):
    def test_dossier(self):
        for p in profiles:
            for compound in (0,1):
                with self.subTest(profile=p,compound=compound):
                    data=fixture(p,compound)
                    result=engine["advise"](data)
                    answer=result["customer_reply"]
                    self.assertEqual(result["decision"],"ANSWER" if p in ready else "PARTIAL" if compound else "HOLD")
                    self.assertEqual("628 mL" in answer,p in ready)
                    if p not in ready:
                        self.assertNotRegex(answer,r"\d\s*(mL|L)\b")
                    if compound:
                        self.assertIn("vàng nhạt",answer)
                        self.assertIn("39 g",answer)
                    action,=result["next_actions"]
                    if p in ready:
                        self.assertEqual(action["role"],"sales")
                        ids=result["claims"][0]["source_ids"]
                        if p in ("concurrent","overlap"):
                            self.assertTrue({"AZ","AZB"}<=set(ids))
                        if p in ("alternate","late_log"):
                            self.assertIn("VL",ids)
                            self.assertNotIn("NP",ids)
                    for field in ("action","resume_condition"):
                        text=action[field]
                        if p=="different":
                            self.assertIn("Catalog chốt",text)
                            self.assertNotIn("và dòng ký NP",text)
                            self.assertEqual(text.count("đối soát"),1)
                        if p=="suspension":
                            self.assertIn("lệnh mới",text)
                        if p=="other_journal":
                            self.assertIn("Nhật ký khác",text)
                            self.assertNotIn("999 mL",text)
                        if p=="signature_identity":
                            self.assertIn("CP-746",text)
                            self.assertIn("CP-747",text)
                    if p=="missing_setup":
                        self.assertEqual(action["role"],"customer")
                        self.assertIn("chốt",action["action"])
                        self.assertIn("nấc",action["action"])
if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,w) for p in profiles for w in (0,1)],ensure_ascii=False))
    else:
        unittest.main()
