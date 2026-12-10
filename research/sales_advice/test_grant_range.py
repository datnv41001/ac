"""DEV checks for the order of work when two registers could record separate rights."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_grant_identity.py")))
engine = parent["engine"]
profiles = ("both_range","book_range","section_known","reversed","same_register",
            "diff_measure","batch_stop","authorized")
names = {"BX-493":"KP-381","Bình chia dầu bóng":"Ca chia mực phủ","QS-582":"DV-683",
         "vạch cấp dầu bóng":"vạch cấp mực","VF":"BG","HC":"QP","PL":"ST","GN":"XM",
         "583":"742","591":"751","16/9":"21/3","7/9":"8/3","3/9":"4/3","4/9":"5/3",
         "xanh lam":"đỏ mận"}

def fixture(profile,compound):
    model={"batch_stop":"batch_stop","authorized":"authorized","diff_measure":"both_conflict"}.get(profile,"both_range")
    raw=json.dumps(parent["fixture"](model,compound),ensure_ascii=False)
    d=json.loads(re.sub(r"\b(?:"+"|".join(map(re.escape,names))+r")\b",lambda m:names[m[0]],raw))
    d["case_id"]=f"DEV-COATING-{profile}-{compound}"
    rows={r["source_id"]:r for r in d["records"]}
    if profile not in {"batch_stop","authorized"}:
        stop,grant=rows["BG"],rows["QP"]
        stop["locator"]={"section_known":"mục 2 dòng 3–8","reversed":"dòng 8–3"}.get(profile,"dòng 3–8")
        grant["locator"]="mục 2 dòng 6"
        if profile in {"book_range","same_register"}:
            stop["revision"]=grant["revision"]
        if profile=="same_register":
            stop["document"]=grant["document"]
    if compound:
        d["records"].reverse()
    for r in d["records"]:
        r["record_sha256"]=engine["canonical_hash"]({k:v for k,v in r.items() if k!="record_sha256"})
    return d

class GrantRange(unittest.TestCase):
    def test_sequence(self):
        for profile in profiles:
            for c in (0,1):
                with self.subTest(profile=profile,compound=c):
                    out=engine["advise"](fixture(profile,c))
                    reply=out["customer_reply"]
                    ticket,=out["next_actions"]
                    ready=profile=="authorized"
                    self.assertEqual(out["decision"],"ANSWER" if ready else "PARTIAL" if c else "HOLD")
                    self.assertEqual("742 mL" in reply,ready)
                    if c:
                        self.assertIn("đỏ mận",reply)
                        self.assertIn("47 g",reply)
                    if not ready:
                        self.assertNotRegex(reply,r"\d\s*(?:mL|L)\b")
                    if profile=="batch_stop":
                        self.assertIn("ngoại lệ",ticket["resume_condition"])
                    elif profile=="same_register":
                        self.assertIn("tra mục và điều khoản",ticket["action"])
                        self.assertNotIn("hai sổ",ticket["action"])
                    elif not ready:
                        for text in (ticket["action"],ticket["resume_condition"]):
                            before,sep,after=text.partition("Nếu QP còn hiệu lực riêng")
                            self.assertTrue(sep)
                            self.assertIn("hai quyền riêng",before)
                            self.assertNotIn("đồng thời tra",before)
                            self.assertNotIn("xác minh lại địa chỉ",before)
                            self.assertIn("Chỉ khi",after)
                            self.assertIn("đích",after)
                            self.assertIn("dòng",after)
                            self.assertIn("QP",after)
                        if profile=="diff_measure":
                            self.assertIn("chốt",reply)
                            self.assertNotIn("báo 742 mL",ticket["resume_condition"])
                        else:
                            self.assertIn("742 mL theo dòng ký ST",ticket["resume_condition"])

if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in profiles for c in (0,1)],ensure_ascii=False))
    else:
        unittest.main()
