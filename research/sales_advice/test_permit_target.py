"""DEV questions about the target of a local grant suspension."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_permit_line_date.py")))
engine = parent["engine"]
profiles = ("overlap", "boundary", "outside", "other_section", "same_section", "other_book",
            "other_edition", "book_and_edition", "reversed_range", "book_conflict",
            "batch_wide", "unrestricted")
ready = {"outside","other_section","unrestricted"}
names = {"CK-618":"PV-752","Bình định lượng sơn lót":"Ca pha màu in","DB-492":"NC-651",
         "pha sơn":"pha màu","937":"624","BX":"LU","RS":"KA","TD":"MT",
         "14/5":"11/8","7/5":"6/8","2/5":"2/8","3/5":"3/8","xanh ngọc":"đỏ cam"}

def fixture(profile, compound):
    raw = json.dumps(parent["fixture"]("batch_stop" if profile=="batch_wide" else "line_range",compound),ensure_ascii=False)
    d = json.loads(re.sub(r"\b(?:"+"|".join(map(re.escape,names))+r")\b",lambda m:names[m[0]],raw))
    d["case_id"]=f"DEV-INK-{profile}-{compound}"
    rows={r["source_id"]:r for r in d["records"]}
    stop, grant = rows["LU"], rows["KA"]
    grant["locator"]="mục 5 dòng 7"
    stop["locator"]={"overlap":"dòng 6–9", "boundary":"dòng 4-7", "outside":"dòng 8–10",
                     "other_section":"mục 6 dòng 6–9","same_section":"mục 5 dòng 6–9",
                     "reversed_range":"dòng 9–6"}.get(profile,"dòng 12")
    if profile in {"other_book","book_and_edition","book_conflict"}:
        stop["document"]="Sổ bàn giao quyền"
    if profile in {"other_edition","book_and_edition"}:
        stop["revision"]="F9"
    if profile=="book_conflict":
        rows["VX"]["raw_value"]="0,628"
        rows["VX"]["excerpt"]=rows["VX"]["excerpt"].replace("0,624 L","0,628 L")
    if profile=="unrestricted":
        d["records"].remove(stop)
    if compound:
        d["records"].reverse()
    for row in d["records"]:
        row["record_sha256"]=engine["canonical_hash"]({k:v for k,v in row.items() if k!="record_sha256"})
    return d

class PermitTarget(unittest.TestCase):
    def test_disposition_and_followup(self):
        for profile in profiles:
            for compound in (0,1):
                with self.subTest(profile=profile,compound=compound):
                    result=engine["advise"](fixture(profile,compound))
                    reply=result["customer_reply"]
                    ticket,=result["next_actions"]
                    answer=profile in ready
                    self.assertEqual(result["decision"],"ANSWER" if answer else "PARTIAL" if compound else "HOLD")
                    self.assertEqual(ticket["role"],"sales" if answer else "catalog_owner")
                    self.assertEqual("624 mL" in reply,answer)
                    if compound:
                        self.assertIn("đỏ cam",reply)
                        self.assertIn("47 g",reply)
                    if answer:
                        self.assertTrue({"MT","KA"} <= set(result["claims"][0]["source_ids"]))
                        self.assertNotIn("LU",result["claims"][0]["source_ids"])
                    else:
                        self.assertNotRegex(reply,r"\d\s*(?:mL|L)\b")
                    if profile in {"overlap","boundary","same_section","other_book","other_edition","book_and_edition"}:
                        for text in (ticket["action"],ticket["resume_condition"]):
                            for term in ("LU","KA","mục 5 dòng 7","Giữ dòng ký MT","hiệu lực riêng","quyền thay","DG 2/8"):
                                self.assertIn(term,text)
                        self.assertIn("624 mL",ticket["resume_condition"])
                        self.assertIn("KA",reply)
                        self.assertIn("LU",reply)
                        if profile in {"other_book","book_and_edition"}:
                            self.assertIn("Sổ bàn giao quyền",reply)
                            self.assertIn("cùng một quyền",ticket["action"])
                        if profile in {"other_edition","book_and_edition"}:
                            self.assertIn("F9",reply)
                            self.assertIn("thay thế",ticket["action"])
                    if profile=="book_conflict":
                        self.assertIn("đối soát",ticket["action"])
                        self.assertNotIn("báo 624 mL",ticket["resume_condition"])
                    if profile=="batch_wide":
                        self.assertIn("ngoại lệ",ticket["resume_condition"])

if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in profiles for c in (0,1)],ensure_ascii=False))
    else:
        unittest.main()
