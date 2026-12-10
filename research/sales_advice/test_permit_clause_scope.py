"""Synthetic DEV controls for the location of a restriction and the signed mark."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

base = runpy.run_path(str(Path(__file__).with_name("test_countercheck_remedy.py")))
engine = base["engine"]
profiles = ("separate", "same_section", "same_line", "equivalent_location", "incomplete_location",
            "missing_location", "wider_stop", "expired", "not_yet_open", "measure_conflict",
            "wrong_mark", "correct_mark", "wrong_lot", "missing_reading")
ready = {"separate","same_section","correct_mark"}
names = {"HT-459":"KV-386","Bình chia dịch tráng men":"Cốc rót sáp tạo khuôn","VD-583":"SX-864",
         "VD-580":"SX-861","cấp men":"rót sáp","vạch rửa":"vạch xả phụ","715":"562","721":"570",
         "QT":"SR","NH":"VX","BM":"ZY","TK":"FA","đỏ gạch":"xanh lục","41 g":"47 g"}

def fixture(profile,w):
    parent_profile = {"wrong_mark":"other_mark","wrong_lot":"wrong_batch","correct_mark":"current"}.get(profile,"different_location")
    raw = json.dumps(base["fixture"](parent_profile,w),ensure_ascii=False)
    d = json.loads(re.sub("|".join(map(re.escape,names)),lambda x:names[x[0]],raw))
    rows = {r["source_id"]:r for r in d["records"]}
    rows["CN"]["raw_value"]="47"
    positions={"same_section":"mục 4 dòng 9", "same_line":"mục 4 dòng 2",
               "equivalent_location":"mục 04, dòng 02", "incomplete_location":"mục 4",
               "missing_location":"chưa có vị trí"}
    if profile in positions:
        rows["ZY"]["locator"]=positions[profile]
    if profile=="wider_stop":
        rows["ZY"]["excerpt"]+=" Lệnh này áp dụng cho mọi quyền của đợt."
    if profile=="expired":
        rows["FA"]["excerpt"]=rows["FA"]["excerpt"].replace("hết 20/6","hết 19/6")
    if profile=="not_yet_open":
        rows["FA"]["excerpt"]=rows["FA"]["excerpt"].replace("Cấp ngày 7/6","Cấp ngày 21/6")
    if profile=="measure_conflict":
        rows["VX"].update(raw_value="0,570", excerpt=rows["VX"]["excerpt"].replace("0,562 L","0,570 L"))
    if profile=="missing_reading":
        d["records"].remove(rows["SR"])
        rows["VX"]["locator"]="chưa xác định"
    d["case_id"]=f"DEV-WAX-{profile}-{w}"
    if w:
        d["records"].reverse()
    for r in d["records"]:
        r["record_sha256"]=engine["canonical_hash"]({k:v for k,v in r.items() if k!="record_sha256"})
    return d

class ClauseScope(unittest.TestCase):
    def test_customer_and_catalog(self):
        for profile in profiles:
            for w in (0,1):
                with self.subTest(profile=profile, compound=w):
                    d=fixture(profile,w)
                    o=engine["advise"](d)
                    report=profile in ready
                    self.assertEqual(o["decision"],"ANSWER" if report else "PARTIAL" if w else "HOLD")
                    reply=o["customer_reply"]
                    self.assertEqual("562 mL" in reply,report)
                    if not report:
                        self.assertNotRegex(reply,r"\d\s*(?:mL|L)\b")
                    if w:
                        self.assertIn("xanh lục",reply)
                        self.assertIn("47 g",reply)
                    action,=o["next_actions"]
                    self.assertEqual(action["role"],"sales" if report else "catalog_owner")
                    if report:
                        self.assertIn("FA",o["claims"][0]["source_ids"])
                        self.assertNotIn("ZY",o["claims"][0]["source_ids"])
                    for key in ("action","resume_condition"):
                        text=action[key]
                        if profile=="wrong_mark":
                            for term in ("VX","F7","mục 6 dòng 3","vạch xả phụ","vạch rót sáp","SX-864","quyền FA"):
                                self.assertIn(term,text)
                            self.assertNotIn("phạm vi hoặc xuất xứ",text)
                        if profile=="measure_conflict":
                            self.assertIn("8 mL",text)
                            self.assertEqual(text.count("đối soát"),1)
                            self.assertIn("Giữ quyền FA",text)
                        if profile in {"same_line","equivalent_location"}:
                            self.assertIn("bản gốc",text)
if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,w) for p in profiles for w in (0,1)],ensure_ascii=False))
    else:
        unittest.main()
