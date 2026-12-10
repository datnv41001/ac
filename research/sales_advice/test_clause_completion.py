"""Offline DEV for the Sales completion and the two independent evidence checks."""
import json
from pathlib import Path
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_clause_remedies.py")))
common = parent["common"]
PROFILES = {
    "trace": "journal_trace", "only_revision": "journal_trace", "only_locator": "journal_trace",
    "last_day": "last_day", "day_before": "last_day", "day_after": "expired_day",
    "cited": "unknown_text", "located": "unknown_text", "order_swapped": "unknown_text",
    "opaque": "unknown_text", "untraced_reading": "unknown_text", "expired_grant": "unknown_text",
    "permit_clause_only":"revision_only", "denied":"no_policy",
}
RENAME = {"RM-729":"DG-861", "Bình chia men gốm":"Bình chia sơn lót", "LT-592":"CS-781","LT-589":"CS-778",
          "PM":"BR","HV":"GV","DG":"NZ","KX":"UV","QL":"HD","SY":"AD","756":"692","773":"711",
          "tháng 6":"tháng 5", "15/6":"15/5","16/6":"16/5","tím than":"xám bạc","94":"82"}

def fixture(profile,compound):
    # Replace the product identifier last so that its prefix is not renamed as a document.
    req=parent["fixture"](PROFILES[profile],compound)
    def rename(text):
        for old,new in reversed(list(RENAME.items())):
            text=text.replace(old,new)
        return text
    for row in req["records"]:
        del row["record_sha256"]
        row.update({k:rename(v) for k,v in row.items()})
        if row["source_id"]=="BR":
            if profile=="only_revision": row["locator"]="trang 6 dòng 3"
            if profile=="only_locator": row["revision"]="P7"
            if profile=="untraced_reading": row["locator"]="chưa ghi"
        if row["source_id"]=="NZ":
            if profile=="located": row["locator"]="trang 7 khoản 3"
            if profile=="order_swapped":
                a="Chưa thống nhất phạm vi phụ lục."
                b="Phạm vi riêng chưa xác định theo biên bản khác."
                row["excerpt"]=row["excerpt"].replace(a+" "+b,b+" "+a)
            if profile=="opaque": row["excerpt"]+=" Chưa xác định quyền với hồ sơ còn lại."
        if row["source_id"]=="GV" and profile=="expired_grant":
            row["excerpt"]=row["excerpt"].replace("hết ngày 15","hết ngày 14")
        row["record_sha256"]=common["digest"](row)
    question=rename(req["question"])
    if profile=="day_before": question=question.replace("15/5","14/5")
    return dict(req,case_id=f"DEV-PRIMER-{profile}-{int(compound)}",question=question)

class CompletionTests(unittest.TestCase):
    def test_first_return(self):
        for p in PROFILES:
            for c in (False,True):
                with self.subTest(profile=p,compound=c):
                    req=fixture(p,c)
                    out=common["engine"].advise(req)
                    self.assertEqual(out,common["engine"].advise(dict(req,records=req["records"][::-1])))
                    ready=p in ("last_day","day_before")
                    attrs=c and p!="denied"
                    self.assertEqual(out["decision"],"ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    self.assertEqual("692 mL" in out["customer_reply"],ready)
                    self.assertEqual("xám bạc" in out["customer_reply"],attrs)
                    self.assertEqual("82 g" in out["customer_reply"],attrs)
                    if ready:
                        self.assertEqual(out["claims"][0]["source_ids"],["BR","GV"])
    def test_standalone_fields(self):
        for p in ("trace","only_revision","only_locator","last_day","day_before","cited","located","order_swapped","untraced_reading"):
            for c in (False,True):
                with self.subTest(profile=p,compound=c):
                    out=common["engine"].advise(fixture(p,c))
                    action,=out["next_actions"]
                    task,end=action["action"],action["resume_condition"]
                    if p in ("trace","only_revision","only_locator"):
                        for term in ("BR","nhật ký","GV","dòng thay đã ký"):
                            self.assertIn(term,task)
                        self.assertNotIn("Chỉ xin dòng",task)
                        self.assertEqual(task.count("dòng thay"),1)
                        self.assertIn("Nếu thiếu",task)
                    elif p in ("last_day","day_before"):
                        self.assertEqual(action["role"],"sales")
                        for t in (task,end):
                            self.assertNotIn("Catalog",t)
                            self.assertNotIn("UV",t)
                            self.assertIn("692 mL",t)
                        if c: self.assertIn("xám bạc",task)
                    else:
                        for t in (out["customer_reply"],task,end):
                            for term in ("NZ","biên bản","phụ lục","BR","GV"):
                                self.assertIn(term,t)
                        if p=="located":
                            self.assertIn("trang 7 khoản 3",task)
                            self.assertNotIn("Tra vị trí",task)
                        if p=="untraced_reading": self.assertIn("vị trí dòng",task)
                        self.assertIn("15 tháng 5",end)
if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in PROFILES for c in (False,True)],ensure_ascii=False))
    else:
        unittest.main()
