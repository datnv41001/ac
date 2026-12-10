"""DEV cases on a different vessel, with signed evidence, dates and provenance controls."""
import json
from pathlib import Path
import runpy
import sys
import unittest

baseline = runpy.run_path(str(Path(__file__).with_name("test_withdrawal_scope.py")))
common = baseline["common"]
profiles = {
    "both": "both_linked", "expired": "expired_at_stop", "foreign": "outside_lot_reading",
    "permits": "unknown_clause", "multiple": "linked_elsewhere", "current": "stop_named",
    "another_stop": "other_stop", "opaque": "unknown_clause", "bad_permit": "outside_lot_reading",
    "two_targets": "linked_elsewhere", "missing_reading_trace": "unknown_clause",
    "other_stop_expired": "expired_at_stop", "no_policy": "no_policy",
}

def fixture(profile, compound):
    req = baseline["fixture"](profiles[profile], compound)
    replacements = {"Bình chia nước rửa":"Bình châm dầu", "GL-482":"VC-694", "PH-428":"UV-619",
                    "PH-425":"UV-614", "827":"913", "839":"927", "tháng 11":"tháng 7", "15/11":"15/7",
                    "vàng nghệ":"xanh lam", "76":"83", "WA":"GF", "PK":"VB", "DC":"TA",
                    "BT":"DU", "HX":"RQ", "CT":"XY", "LK":"CP"}
    def rename(value):
        for a,b in replacements.items():
            value = value.replace(a,b)
        return value
    rows = []
    for original in req["records"]:
        row = {k:rename(v) for k,v in original.items() if k!="record_sha256"}
        code = row["source_id"]
        if profile=="opaque" and code=="TA":
            row["excerpt"] += " Chờ phân xử cả nhật ký đo."
        if profile=="bad_permit" and code=="GF":
            row["locator"] = "chưa ghi"
        if profile=="two_targets" and code=="VB":
            row["document"] = row["document"].replace("theo XY","theo CP")
        if profile=="missing_reading_trace" and code=="VB":
            row["locator"] = "chưa ghi"
        if profile=="other_stop_expired" and code=="DU":
            rows.append(dict(row,source_id="XT",excerpt=row["excerpt"].replace("8 tháng","13 tháng")))
        rows.append(row)
    for row in rows:
        row["record_sha256"] = common["digest"](row)
    return dict(req, case_id=f"DEV-OILER-{profile}-{int(compound)}",question=rename(req["question"]),records=rows)

class WithdrawalFollowupTests(unittest.TestCase):
    def test_delivery_and_independent_attributes(self):
        for profile in profiles:
            for compound in (False,True):
                with self.subTest(profile=profile,compound=compound):
                    req = fixture(profile,compound)
                    obj = common["engine"].advise(req)
                    self.assertEqual(obj, common["engine"].advise(dict(req,records=req["records"][::-1])))
                    ready = profile=="current"
                    attrs = compound and profile!="no_policy"
                    self.assertEqual(obj["decision"],"ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    self.assertEqual("913 mL" in obj["customer_reply"],ready)
                    self.assertEqual("xanh lam" in obj["customer_reply"],attrs)
                    self.assertEqual("83 g" in obj["customer_reply"],attrs)

    def test_ticket_and_promise(self):
        for profile in ("both","expired","foreign","permits","multiple"):
            for compound in (False,True):
                with self.subTest(profile=profile,compound=compound):
                    obj = common["engine"].advise(fixture(profile,compound))
                    reply = obj["customer_reply"]
                    action, = obj["next_actions"]
                    self.assertEqual(action["role"],"catalog_owner")
                    if profile=="both":
                        self.assertEqual(reply.count("RQ"),1)
                        self.assertIn("GF",reply)
                        self.assertIn("VB",reply)
                    for text in (action["action"],action["resume_condition"]):
                        if profile=="expired":
                            for item in ("VB","GF","14 tháng 7","15 tháng 7","DU còn hiệu lực","DU bị rút"):
                                self.assertIn(item,text)
                        if profile=="foreign":
                            for item in ("VB","GF","UV-619","UV-614","vị trí","revision"):
                                self.assertIn(item,text)
                            self.assertNotIn("RQ",text)
                            self.assertNotIn("CP",text)
                        if profile=="permits":
                            for item in ("VB","GF","TA","vị trí","ràng buộc","15 tháng 7","DU"):
                                self.assertIn(item,text)
                        if profile=="multiple":
                            for item in ("VB/GF","Nếu chỉ rút CP","Nếu rút RQ","TA","XY chỉ là nguồn dẫn","độc lập","trang 4"):
                                self.assertIn(item,text)
                            self.assertNotIn("rút XY",text)
    def test_unverified_bases_are_never_promised_as_kept(self):
        for p in ("opaque","bad_permit","two_targets","missing_reading_trace","other_stop_expired"):
            with self.subTest(profile=p):
                result=common["engine"].advise(fixture(p,False))
                self.assertEqual(result["decision"],"HOLD")
                ticket=result["next_actions"][0]["action"]
                if p=="bad_permit": self.assertNotIn("Giữ quyền GF",ticket)
                if p=="missing_reading_trace": self.assertNotIn("Giữ dòng đo VB",ticket)
                if p=="other_stop_expired": self.assertNotIn("chỉ cần quyền còn hiệu lực",ticket)

if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in profiles for c in (False,True)],ensure_ascii=False))
    else:
        unittest.main()
