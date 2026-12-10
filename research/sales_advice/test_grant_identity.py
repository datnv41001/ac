"""DEV evidence for conditional revision checks and a complete Sales promise."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_permit_target.py")))
engine = parent["engine"]
profiles = ("books", "editions", "books_editions", "books_conflict", "editions_conflict",
            "both_conflict", "range_conflict", "both_range", "separate_line",
            "authorized", "batch_stop", "books_equal_units")
models = {"books":"other_book","editions":"other_edition","books_editions":"book_and_edition",
          "books_conflict":"book_conflict","editions_conflict":"other_edition",
          "both_conflict":"book_and_edition","range_conflict":"overlap","both_range":"book_and_edition",
          "separate_line":"outside","authorized":"unrestricted","batch_stop":"batch_wide",
          "books_equal_units":"other_book"}
names = {"PV-752":"BX-493","Ca pha màu in":"Bình chia dầu bóng","NC-651":"QS-582",
         "vạch pha màu":"vạch cấp dầu bóng","624":"583","628":"591","LU":"VF","KA":"HC",
         "VX":"GN","MT":"PL","Sổ bàn giao quyền":"Sổ bàn giao ca","Quyền trạm":"Sổ cấp quyền",
         "11/8":"16/9","6/8":"7/9","2/8":"3/9","3/8":"4/9","đỏ cam":"xanh lam"}

def fixture(profile, compound):
    raw=json.dumps(parent["fixture"](models[profile],compound),ensure_ascii=False)
    d=json.loads(re.sub(r"\b(?:"+"|".join(map(re.escape,names))+r")\b",lambda m:names[m[0]],raw))
    d["case_id"]=f"DEV-VARNISH-{profile}-{compound}"
    rows={r["source_id"]:r for r in d["records"]}
    measure=rows["GN"]
    if profile in {"editions_conflict","both_conflict","range_conflict"}:
        measure["excerpt"]=measure["excerpt"].replace("0,583 L","0,591 L")
        measure["raw_value"]="0,591"
    if profile=="both_range":
        rows["VF"]["locator"]="dòng 4–9"
    if profile=="books_equal_units":
        measure["excerpt"]=measure["excerpt"].replace("0,583 L","583 mL")
        measure.update(raw_value="583",raw_unit="mL")
    if compound:
        d["records"].reverse()
    for r in d["records"]:
        r["record_sha256"]=engine["canonical_hash"]({k:v for k,v in r.items() if k!="record_sha256"})
    return d

class GrantIdentity(unittest.TestCase):
    def test_review_and_measurement_gates(self):
        for profile in profiles:
            for compound in (0,1):
                with self.subTest(profile=profile,compound=compound):
                    result=engine["advise"](fixture(profile,compound))
                    reply=result["customer_reply"]
                    task,=result["next_actions"]
                    ready=profile in {"authorized","separate_line"}
                    self.assertEqual(result["decision"],"ANSWER" if ready else "PARTIAL" if compound else "HOLD")
                    self.assertEqual(task["role"],"sales" if ready else "catalog_owner")
                    self.assertEqual("583 mL" in reply,ready)
                    if compound:
                        self.assertIn("xanh lam",reply)
                        self.assertIn("47 g",reply)
                    if not ready:
                        self.assertNotRegex(reply,r"\d\s*(?:mL|L)\b")
                    if profile.endswith("conflict"):
                        self.assertIn("16 tháng 9",reply)
                        self.assertIn("quyền",reply)
                        self.assertIn("chốt",reply)
                        self.assertIn("đối soát",reply)
                        self.assertIn("PL",reply)
                        self.assertIn("GN",reply)
                        self.assertNotIn("báo 583 mL",task["resume_condition"])
                    if profile in {"books_editions","both_conflict","both_range"}:
                        for text in (reply,task["action"],task["resume_condition"]):
                            for term in ("VF","HC","F9","F7","dẫn chiếu"):
                                self.assertIn(term,text)
                            self.assertNotIn("đồng thời tra quan hệ thay thế",text)
                        if not profile.endswith("conflict"):
                            self.assertIn("báo 583 mL",task["resume_condition"])
                    if profile=="books_equal_units":
                        self.assertNotIn("đối soát",reply)
                        self.assertIn("báo 583 mL",task["resume_condition"])
                    if profile=="batch_stop":
                        self.assertIn("ngoại lệ",task["resume_condition"])

if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in profiles for c in (0,1)],ensure_ascii=False))
    else:
        unittest.main()
