"""DEV checks for partial clause addresses and an inclusive permit window."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_permit_exceptions.py")))
engine = parent["base"]["engine"]
profiles = ("different_line", "possible_same_line", "different_section", "possible_same_section",
            "line_range", "other_document", "other_revision", "batch_stop", "future_window",
            "first_day", "last_day", "day_after")
ready = {"different_line", "different_section", "first_day", "last_day"}
names = {"MT-527":"CK-618","Ca chia dầu phủ":"Bình định lượng sơn lót","DR-671":"DB-492",
         "cấp dầu":"pha sơn","483":"937","WR":"BX","HP":"RS","NL":"TD",
         "18/7":"14/5","19/7":"15/5","23/7":"19/5","8/7":"7/5","5/7":"2/5","3/7":"3/5",
         "vàng nhạt":"xanh ngọc"}

def fixture(profile, compound):
    model = {"batch_stop":"batch_stop","future_window":"future_valid"}.get(profile,"local")
    raw = json.dumps(parent["fixture"](model,compound),ensure_ascii=False)
    # Only replace whole names and source IDs; the authority enum is unchanged.
    d = json.loads(re.sub(r"\b(?:" + "|".join(map(re.escape,names)) + r")\b",lambda m:names[m[0]],raw))
    d["case_id"] = f"DEV-PRIMER-{profile}-{compound}"
    rows = {r["source_id"]:r for r in d["records"]}
    stop, grant = rows["BX"], rows["RS"]
    grant["locator"]="mục 8 dòng 3"
    stop["locator"]={"different_section":"mục 7","possible_same_section":"mục 08",
                     "possible_same_line":"dòng 03","line_range":"dòng 2–5"}.get(profile,"dòng 09")
    if profile=="other_document":
        stop["document"]="Sổ quyền bổ sung"
    if profile=="other_revision":
        stop["revision"]="F8"
    if profile in {"first_day","last_day","day_after"}:
        d["records"].remove(stop)
        if profile=="first_day":
            grant["excerpt"]=grant["excerpt"].replace("Cấp ngày 7/5","Cấp ngày 14/5")
        if profile=="day_after":
            grant["excerpt"]=grant["excerpt"].replace("hết 14/5","hết 13/5")
    if compound:
        d["records"].reverse()
    for row in d["records"]:
        row["record_sha256"]=engine["canonical_hash"]({k:v for k,v in row.items() if k!="record_sha256"})
    return d

class LineAndDate(unittest.TestCase):
    def test_sales_and_catalog(self):
        for profile in profiles:
            for compound in (0,1):
                with self.subTest(profile=profile,compound=compound):
                    out=engine["advise"](fixture(profile,compound))
                    answer=profile in ready
                    self.assertEqual(out["decision"],"ANSWER" if answer else "PARTIAL" if compound else "HOLD")
                    reply=out["customer_reply"]
                    self.assertEqual("937 mL" in reply,answer)
                    if compound:
                        self.assertIn("xanh ngọc",reply)
                        self.assertIn("47 g",reply)
                    task,=out["next_actions"]
                    self.assertEqual(task["role"],"sales" if answer else "catalog_owner")
                    if answer:
                        ids=out["claims"][0]["source_ids"]
                        self.assertTrue({"TD","RS"} <= set(ids))
                        self.assertNotIn("BX",ids)
                    else:
                        self.assertNotRegex(reply,r"\d\s*(?:mL|L)\b")
                    if profile=="future_window":
                        for text in (reply,task["action"],task["resume_condition"]):
                            for word in ("RS","15/5","19/5","14 tháng 5"):
                                self.assertIn(word,text)
                            self.assertNotIn("đính chính",text)
                        for text in (task["action"],task["resume_condition"]):
                            for word in ("Giữ dòng ký TD","mục 8 dòng 3","quyền khác","DG 2/5"):
                                self.assertIn(word,text)
                    if profile in {"possible_same_line","possible_same_section"}:
                        missing="số mục" if profile=="possible_same_line" else "số dòng"
                        self.assertIn(missing,task["action"])
                    if profile=="batch_stop":
                        self.assertIn("ngoại lệ",task["resume_condition"])

if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in profiles for c in (0,1)],ensure_ascii=False))
    else:
        unittest.main()
