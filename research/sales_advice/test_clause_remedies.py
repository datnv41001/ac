"""DEV fixtures for release handoffs on a separate synthetic product."""
import json
from pathlib import Path
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_clause_provenance.py")))
common = parent["common"]
PROFILES = {
    "journal": "journal_only", "two_paths": "reading_untraced", "both_fields": "missing_revision",
    "expired": "permit_expired", "other_mark": "permit_wrong_mark", "annex": "unknown_rider",
    "expired_other_mark": "permit_expired", "located_annex": "unknown_rider",
    "unknown_text": "unknown_rider", "journal_trace": "journal_only", "revision_only": "missing_revision",
    "expired_day": "independent_line", "last_day": "independent_line", "no_policy": "denied",
}
RENAME = {"ZT-516":"RM-729","Bình rót sáp ong":"Bình chia men gốm","HD-817":"LT-592","HD-812":"LT-589",
          "JL":"PM","KA":"HV","FT":"DG","BZ":"KX","NP":"QL","ES":"SY","867":"756","881":"773",
          "15/3":"15/6","tháng 3":"tháng 6","đỏ gạch":"tím than","69":"94"}

def fixture(profile, compound):
    req=parent["fixture"](PROFILES[profile],compound)
    def rename(text):
        for before,after in RENAME.items():
            text=text.replace(before,after)
        return text
    for row in req["records"]:
        del row["record_sha256"]
        row.update({k:rename(v) for k,v in row.items()})
        if row["source_id"]=="DG":
            if profile=="located_annex":
                row["locator"]="trang 9 khoản 5"
            if profile=="unknown_text":
                row["excerpt"]+=" Phạm vi riêng chưa xác định theo biên bản khác."
        if row["source_id"]=="PM":
            if profile=="journal_trace":
                row["revision"]=row["locator"]="chưa ghi"
            if profile=="revision_only":
                row["locator"]="trang 6 dòng 2"
        if profile=="expired_other_mark" and row["source_id"]=="HV":
            row["excerpt"]=row["excerpt"].replace("vạch cấp","vạch tràn")
        row["record_sha256"]=common["digest"](row)
    question=rename(req["question"])
    if profile=="expired_day":
        question=question.replace("15/6","16/6")
    return dict(req,case_id=f"DEV-GLAZE-{profile}-{int(compound)}",question=question)

class ClauseRemedies(unittest.TestCase):
    def test_sources_and_delivery(self):
        for p in PROFILES:
            for c in (False,True):
                with self.subTest(profile=p,compound=c):
                    req=fixture(p,c)
                    obj=common["engine"].advise(req)
                    self.assertEqual(obj,common["engine"].advise(dict(req,records=req["records"][::-1])))
                    ready=p=="last_day"
                    attrs=c and p!="no_policy"
                    self.assertEqual(obj["decision"],"ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    self.assertEqual("756 mL" in obj["customer_reply"],ready)
                    self.assertEqual("tím than" in obj["customer_reply"],attrs)
                    self.assertEqual("94 g" in obj["customer_reply"],attrs)
                    if ready:
                        self.assertEqual(obj["claims"][0]["source_ids"],["PM","HV"])

    def test_verified_and_missing_parts(self):
        for p in ("journal","two_paths","both_fields","expired","other_mark","annex"):
            for c in (False,True):
                with self.subTest(profile=p,compound=c):
                    obj=common["engine"].advise(fixture(p,c))
                    reply=obj["customer_reply"]
                    task,=obj["next_actions"]
                    action,end=task["action"],task["resume_condition"]
                    if p=="journal":
                        for t in (reply,end):
                            self.assertIn("HV đã đủ",t)
                            self.assertIn("nhật ký",t)
                        self.assertNotIn("hai căn cứ",end)
                    if p=="two_paths":
                        self.assertEqual(end.count("dòng thay"),1)
                        for term in ("PM","vị trí","nhật ký","HV","SY"):
                            self.assertIn(term,end)
                        self.assertIn("PM",reply)
                    if p=="both_fields":
                        for term in ("revision","vị trí","PM","DG","HV"):
                            self.assertIn(term,action)
                            self.assertIn(term,reply)
                    if p in ("expired","other_mark"):
                        for t in (reply,action,end):
                            self.assertIn("LT-592",t)
                            self.assertNotIn("QL",t)
                            self.assertNotIn("KX",t)
                        self.assertIn("SY",end)
                        self.assertIn("14 tháng 6" if p=="expired" else "vạch tràn",reply)
                    if p=="annex":
                        for t in (reply,action,end):
                            for term in ("phụ lục","DG","PM","HV"):
                                self.assertIn(term,t)
                        self.assertIn("vị trí",action)
    def test_combined_and_incomplete_evidence(self):
        for p in ("expired_other_mark","located_annex","unknown_text","journal_trace","revision_only"):
            with self.subTest(profile=p):
                obj=common["engine"].advise(fixture(p,False))
                t=obj["next_actions"][0]["action"]
                self.assertEqual(obj["decision"],"HOLD")
                if p=="expired_other_mark":
                    self.assertIn("vạch tràn",t)
                    self.assertIn("hết hiệu lực",t)
                if p=="located_annex":
                    self.assertIn("trang 9 khoản 5",t)
                    self.assertNotIn("Tra vị trí",t)
                if p=="journal_trace":
                    self.assertIn("Giữ quyền HV",t)
                    self.assertIn("revision và vị trí",t)
                if p=="revision_only":
                    self.assertIn("revision",t)
                    self.assertIn("trang 6 dòng 2",t)
                if p=="unknown_text":
                    self.assertNotIn("HV đã đủ",obj["customer_reply"])

if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in PROFILES for c in (False,True)],ensure_ascii=False))
    else:
        unittest.main()
