"""DEV evidence for a dosing vessel with disputed withdrawal scope."""
from pathlib import Path
import json
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_permit_alternatives.py")))
common = parent["common"]
PROFILES = ("no_locator", "wrong_scope", "stop_named", "reading_named", "permit_named", "reading_link",
            "permit_link", "competing_line", "malformed", "open_scope", "expired_at_stop", "other_stop",
            "outside_lot_reading", "untraceable_grant", "unsigned_competitor", "unknown_clause",
            "linked_elsewhere", "both_linked", "no_policy")
READY = {"no_locator", "wrong_scope", "stop_named", "unsigned_competitor"}


def fixture(profile, compound):
    template = {"expired_at_stop":"stop_named", "other_stop":"stop_named", "outside_lot_reading":"wrong_scope",
                "untraceable_grant":"no_locator", "unsigned_competitor":"competing_line",
                "unknown_clause":"no_locator", "linked_elsewhere":"reading_link", "both_linked":"reading_link"}.get(profile,profile)
    req = parent["fixture"](template,compound)
    words={"RP-356":"GL-482", "Bồn pha dung dịch":"Bình chia nước rửa", "CH-702":"PH-428", "CH-701":"PH-425",
           "654":"827","662":"839","52 g":"76 g","xanh rêu":"vàng nghệ","FL":"DC","NS":"PK","KH":"WA",
           "JG":"LK","VT":"HX","BM":"BT","SW":"RK","ZA":"CD"}
    def rename(text):
        for a,b in words.items():
            text=text.replace(a,b)
        return text
    rows=[]
    for source in req["records"]:
        row={k:rename(v) for k,v in source.items() if k!="record_sha256"}
        code=row["source_id"]
        if code=="CD":
            row["raw_value"]="76"
        if code=="WA" and profile=="expired_at_stop":
            row["excerpt"]=row["excerpt"].replace("hết ngày 15","hết ngày 14")
        if code=="WA" and profile=="untraceable_grant":
            row["locator"]="chưa ghi"
        if code=="PK" and profile=="outside_lot_reading":
            row["excerpt"]=row["excerpt"].replace("PH-428","PH-425")
        if code=="HX" and profile=="unsigned_competitor":
            row["state"]="superseded"
        if code=="DC" and profile=="unknown_clause":
            row["excerpt"]+=" Chờ phân xử cả các giấy phép khác."
        if code=="PK" and profile=="linked_elsewhere":
            row["document"]+=" và theo CT"
        if code=="WA" and profile=="both_linked":
            row["document"]+=" theo HX"
        if code=="BT" and profile=="other_stop":
            rows.append(dict(row,source_id="DK",excerpt=row["excerpt"].replace("8 tháng","14 tháng")))
        rows.append(row)
    for row in rows:
        row["record_sha256"]=common["digest"](row)
    return dict(req,case_id=f"DEV-WASH-{profile}-{int(compound)}",question=rename(req["question"]),records=rows)


class WithdrawalScopeTests(unittest.TestCase):
    def test_decisions_sources_and_independent_attributes(self):
        for profile in PROFILES:
            for compound in (False,True):
                with self.subTest(profile=profile,compound=compound):
                    req=fixture(profile,compound)
                    out=common["engine"].advise(req)
                    self.assertEqual(out,common["engine"].advise(dict(req,records=req["records"][::-1])))
                    ready=profile in READY
                    attrs=compound and profile!="no_policy"
                    self.assertEqual(out["decision"],"ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    reply=out["customer_reply"]
                    self.assertEqual("827 mL" in reply,ready)
                    self.assertNotIn("839 mL",reply)
                    self.assertEqual("vàng nghệ" in reply,attrs)
                    self.assertEqual("76 g" in reply,attrs)
                    if ready:
                        volume,=[c for c in out["claims"] if c["calculation"]]
                        self.assertEqual(volume["source_ids"],["PK","WA"])
                    task,=out["next_actions"]
                    if profile=="competing_line":
                        self.assertEqual(task["action"].lower().count("đối soát"),1)
                        for value in ("827 mL","839 mL","HX","PK","WA","DC","revision","vị trí"):
                            self.assertIn(value,task["action"])
                        self.assertIn("hai dòng",reply.lower())
                    if profile in ("reading_named","reading_link","malformed","permit_named","permit_link","open_scope"):
                        for value in ("PK","WA","DC"):
                            self.assertIn(value,task["action"])
                            self.assertIn(value,task["resume_condition"])
                        self.assertNotIn("đối soát",task["action"].lower())


if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in PROFILES for c in (False,True)],ensure_ascii=False))
    else:
        unittest.main()
