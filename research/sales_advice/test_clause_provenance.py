"""Development fixtures for independent review of a measuring record and its permission."""
import json
from pathlib import Path
import runpy
import sys
import unittest

base = runpy.run_path(str(Path(__file__).with_name("test_withdrawal_followup.py")))
common = base["common"]
PROFILES = {
    "foreign_trace": "bad_permit", "two_locators": "missing_reading_trace",
    "two_clauses": "opaque", "either_target": "two_targets", "reversed_clauses": "opaque",
    "journal_only": "opaque", "unknown_rider": "opaque", "located_clauses": "opaque",
    "reading_untraced": "opaque", "permit_expired": "bad_permit",
    "permit_wrong_mark": "bad_permit", "missing_revision": "missing_reading_trace",
    "independent_line": "current", "linked_permission": "both", "outside_directive": "foreign",
    "denied": "no_policy",
}
RENAME = {"VC-694":"ZT-516", "Bình châm dầu":"Bình rót sáp ong", "UV-619":"HD-817", "UV-614":"HD-812",
          "GF":"KA","VB":"JL","TA":"FT","RQ":"NP","CP":"BZ","DU":"ES","913":"867","927":"881",
          "15/7":"15/3", "tháng 7":"tháng 3", "xanh lam":"đỏ gạch","83":"69"}

def fixture(profile, compound):
    req = base["fixture"](PROFILES[profile], compound)
    def rename(s):
        for old,new in RENAME.items():
            s=s.replace(old,new)
        return s

    for row in req["records"]:
        del row["record_sha256"]
        row.update({k:rename(v) for k,v in row.items()})
        if row["source_id"]=="FT":
            permission="Chờ phân xử cả các giấy phép khác."
            journal="Chờ phân xử cả nhật ký đo."
            if profile=="reversed_clauses":
                row["excerpt"]=row["excerpt"].replace(permission+" "+journal,journal+" "+permission)
            if profile=="journal_only":
                row["excerpt"]=row["excerpt"].replace(" "+permission,"")
            if profile=="unknown_rider":
                row["excerpt"]+=" Chưa thống nhất phạm vi phụ lục."
            if profile=="located_clauses":
                row["locator"]="trang 7 khoản 4"
        if row["source_id"]=="JL":
            if profile=="reading_untraced":
                row["locator"]="chưa ghi"
            if profile=="missing_revision":
                row["revision"]="chưa ghi"
        if row["source_id"]=="KA":
            if profile=="permit_expired":
                row["excerpt"]=row["excerpt"].replace("hết ngày 15","hết ngày 14")
            if profile=="permit_wrong_mark":
                row["excerpt"]=row["excerpt"].replace("vạch cấp","vạch tràn")
        row["record_sha256"]=common["digest"](row)
    return dict(req,case_id=f"DEV-WAX-{profile}-{int(compound)}",question=rename(req["question"]))

class ClauseProvenanceTests(unittest.TestCase):
    def test_eight_replies_and_standalone_tickets(self):
        for profile in ("foreign_trace","two_locators","two_clauses","either_target"):
            for compound in (False,True):
                with self.subTest(profile=profile,compound=compound):
                    out=common["engine"].advise(fixture(profile,compound))
                    action,=out["next_actions"]
                    self.assertEqual(action["role"],"catalog_owner")
                    for text in (out["customer_reply"], action["action"], action["resume_condition"]):
                        required={
                            "foreign_trace":("JL","KA","HD-817","vị trí"),
                            "two_locators":("JL","FT","KA","vị trí"),
                            "two_clauses":("nhật ký","giấy phép","JL","KA"),
                            "either_target":("NP","BZ","JL","KA","đích"),
                        }[profile]
                        for token in required:
                            self.assertIn(token,text)
                        if profile=="foreign_trace":
                            self.assertNotIn("NP",text)
                            self.assertNotIn("BZ",text)
                    if profile=="either_target":
                        for token in ("Nếu rút BZ","Nếu rút NP","sổ","Giữ quyền KA"):
                            self.assertIn(token,action["action"])
    def test_scope_and_first_answer(self):
        for profile in PROFILES:
            for compound in (False,True):
                with self.subTest(profile=profile,compound=compound):
                    req=fixture(profile,compound)
                    out=common["engine"].advise(req)
                    self.assertEqual(out,common["engine"].advise(dict(req,records=req["records"][::-1])))
                    ready=profile=="independent_line"
                    attrs=compound and profile!="denied"
                    self.assertEqual(out["decision"],"ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    self.assertEqual("867 mL" in out["customer_reply"],ready)
                    self.assertEqual("69 g" in out["customer_reply"],attrs)
                    self.assertEqual("đỏ gạch" in out["customer_reply"],attrs)
                    if ready:
                        self.assertEqual(out["claims"][0]["source_ids"],["JL","KA"])
                    ticket=out["next_actions"][0]["action"]
                    if profile=="journal_only":
                        self.assertIn("Giữ quyền KA",ticket)
                        self.assertNotIn("điều khoản giấy phép",ticket)
                    if profile=="located_clauses":
                        self.assertIn("trang 7 khoản 4",ticket)
                        self.assertNotIn("Tra vị trí",ticket)
                    if profile in ("unknown_rider","missing_revision","permit_expired","permit_wrong_mark"):
                        self.assertNotIn("Giữ dòng đo JL",ticket)
                        self.assertNotIn("Giữ quyền KA",ticket)
                    if profile=="reversed_clauses":
                        self.assertIn("nhật ký",ticket)
                        self.assertIn("giấy phép",ticket)

if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in PROFILES for c in (False,True)],ensure_ascii=False))
    else:
        unittest.main()
