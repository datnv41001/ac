"""DEV: a document locator, a signed-line locator and permit scope are distinct evidence."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_signed_source.py")))
engine = parent["engine"]
profiles = {"both_differ": "both_pending", "both_equal": "both_pending", "revision_and_permit": "both_pending",
            "unsigned_different": "incomplete_reference", "unsigned_equal": "incomplete_reference",
            "unsigned_mass": "incomplete_reference", "retired_reference": "incomplete_reference",
            "located_signed": "same_after_conversion", "only_locator": "equal_missing_location",
            "only_permit": "equal_wrong_grant", "signed_dispute": "both_signed"}
rename = {"Bầu định lượng dầu in": "Bình định lượng keo phủ", "LC-583": "BK-694", "TR-436": "LC-421",
          "YK": "VH", "CE": "SX", "RA": "QN", "TW": "CB", "DN": "FP", "M7": "H4",
          "642": "581", "651": "594", "410": "325"}

def fixture(p,w):
    raw = json.dumps(parent["fixture"](profiles[p],w),ensure_ascii=False)
    req = json.loads(re.sub("|".join(map(re.escape,rename)),lambda m:rename[m[0]],raw))
    req["case_id"] = f"DEV-GLUE-{p}-{w}"
    row = next(r for r in req["records"] if r["source_id"]=="SX")
    if p=="both_equal":
        row.update(raw_value="0,581",excerpt=row["excerpt"].replace("0,594 L","0,581 L"))
    if p=="revision_and_permit":
        row.update(revision="chưa xác định", locator="trang 5 ô 2")
    if p.startswith("unsigned") or p=="retired_reference":
        row["locator"] = "trang 11 ô 4"
        if p=="unsigned_equal":
            row["raw_value"]="581"
        if p=="unsigned_mass":
            row["raw_unit"]="g"
        if p=="retired_reference":
            row["state"]="superseded"
    for r in req["records"]:
        del r["record_sha256"]
        r["record_sha256"]=engine["canonical_hash"](r)
    return req

class AnnexEvidenceTests(unittest.TestCase):
    def test_delivery(self):
        for p in profiles:
            for w in range(3):
                with self.subTest(p=p,w=w):
                    req=fixture(p,w)
                    out=engine["advise"](req)
                    self.assertEqual(out,engine["advise"](dict(req,records=req["records"][::-1])))
                    ready=p=="located_signed"
                    self.assertEqual(out["decision"],"ANSWER" if ready else "PARTIAL" if w else "HOLD")
                    reply=out["customer_reply"]
                    if ready:
                        self.assertIn("581 mL",reply)
                    else:
                        self.assertNotRegex(reply,r"\d\s*(?:mL|L)\b")
                    self.assertEqual("xám bạc sau khi tháo tem giấy" in reply,bool(w))
                    self.assertEqual("68 g khi khô và đã tháo vít" in reply,bool(w))
                    if p in ("both_differ","both_equal","revision_and_permit"):
                        promise=reply.split("Tôi ",1)[1]
                        for term in ("revision" if p=="revision_and_permit" else "vị trí", "SX","QN","quyền thay"):
                            self.assertIn(term,promise)
                        self.assertEqual(promise.count("đối soát một lần"),int(p!="both_equal"))
                        if p!="both_equal":
                            self.assertIn("sau quy đổi",promise)
                    task,=out["next_actions"]
                    for field in ("action","resume_condition"):
                        msg=task[field]
                        if p.startswith("unsigned"):
                            for term in ("trang 11 ô 4","SX","vị trí thực tế của dòng ký","văn bản","theo FP"):
                                self.assertIn(term,msg)
                            self.assertNotIn("Xác thực dòng dung tích đã ký tại",msg)
                            self.assertEqual(msg.count("đối soát một lần"),1)
                        if p=="retired_reference":
                            self.assertIn("đã bị thay thế",msg)
                        if p in ("both_equal","only_permit","only_locator"):
                            self.assertNotIn("đối soát một lần",msg)

if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,w) for p in profiles for w in range(3)],ensure_ascii=False))
    else:
        unittest.main()
