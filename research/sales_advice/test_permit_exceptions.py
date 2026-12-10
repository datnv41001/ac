"""DEV product cases for authority scope, locator completeness and signed dates."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

base = runpy.run_path(str(Path(__file__).with_name("test_permit_clause_scope.py")))
profiles = ("local", "same_line", "section_only", "line_only", "no_locator", "batch_stop",
            "batch_stop_no_locator", "inverted", "inverted_first", "future_valid",
            "expired", "batch_stop_inverted")
rename = {"KV-386":"MT-527", "Cốc rót sáp tạo khuôn":"Ca chia dầu phủ", "SX-864":"DR-671",
          "rót sáp":"cấp dầu", "562":"483", "ZY":"WR", "FA":"HP", "SR":"NL",
          "20/6":"18/7", "21/6":"19/7", "19/6":"17/7", "7/6":"8/7", "4/6":"5/7",
          "2/6":"3/7","tháng 6":"tháng 7","20 tháng":"18 tháng","xanh lục":"vàng nhạt"}

def fixture(profile, compound):
    pattern = {"section_only":"incomplete_location", "no_locator":"missing_location",
               "batch_stop":"wider_stop", "batch_stop_no_locator":"wider_stop",
               "batch_stop_inverted":"wider_stop","inverted":"not_yet_open",
               "inverted_first":"not_yet_open","expired":"expired","same_line":"same_line"}.get(profile,"separate")
    data = json.dumps(base["fixture"](pattern,compound),ensure_ascii=False)
    obj = json.loads(re.sub("|".join(map(re.escape,rename)),lambda m:rename[m[0]],data))
    # The wire question may express the day using slashes or long-form dates.
    obj["case_id"]=f"DEV-OIL-{profile}-{compound}"
    rows={r["source_id"]:r for r in obj["records"]}
    if profile=="line_only":
        rows["WR"]["locator"]="dòng 5"
    if profile=="batch_stop_no_locator":
        rows["WR"]["locator"]="chưa có vị trí"
    if profile=="batch_stop_inverted":
        rows["HP"]["excerpt"]=rows["HP"]["excerpt"].replace("Cấp ngày 8/7","Cấp ngày 19/7")
    if profile=="inverted_first":
        rows["WR"]["source_id"]="AA"
    if profile=="future_valid":
        rows["HP"]["excerpt"]=rows["HP"]["excerpt"].replace("Cấp ngày 8/7","Cấp ngày 19/7").replace("hết 18/7","hết 23/7")
    for r in rows.values():
        r["record_sha256"]=base["engine"]["canonical_hash"]({k:v for k,v in r.items() if k!="record_sha256"})
    return obj

class GrantRemedies(unittest.TestCase):
    def test_permission_followup(self):
        for profile in profiles:
            for c in (0,1):
                with self.subTest(profile=profile,compound=c):
                    result=base["engine"]["advise"](fixture(profile,c))
                    ready=profile=="local"
                    self.assertEqual(result["decision"],"ANSWER" if ready else "PARTIAL" if c else "HOLD")
                    reply=result["customer_reply"]
                    self.assertEqual("483 mL" in reply,ready)
                    if c:
                        self.assertIn("vàng nhạt",reply)
                        self.assertIn("47 g",reply)
                    action,=result["next_actions"]
                    for text in (action["action"],action["resume_condition"]):
                        if not ready:
                            self.assertIn("Giữ dòng ký NL",text)
                        if profile in {"section_only","line_only","no_locator"}:
                            missing={"section_only":"số dòng trong mục 4","line_only":"số mục của dòng 5","no_locator":"cả mục và dòng"}[profile]
                            for term in (missing,"WR","HP","mục 4 dòng 2","Nếu","18 tháng 7"):
                                self.assertIn(term,text)
                            self.assertIn("WR",reply)
                        if profile.startswith("batch_stop"):
                            for term in ("mọi quyền","DR-671","văn bản gỡ lệnh","ngoại lệ","thẩm quyền"):
                                self.assertIn(term,text)
                            self.assertIn("ngoại lệ",reply)
                        if profile in {"inverted","inverted_first","batch_stop_inverted"}:
                            for term in ("19/7","18/7","bản gốc","HP","đính chính"):
                                self.assertIn(term,text)
                            self.assertIn("19/7",reply)
                        if profile=="future_valid":
                            self.assertNotIn("mâu thuẫn",text)
if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in profiles for c in (0,1)],ensure_ascii=False))
    else:
        unittest.main()
