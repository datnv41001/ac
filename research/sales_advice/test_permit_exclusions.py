"""Synthetic controls for a disputed permit, its known locator and temporal boundaries."""
from pathlib import Path
import runpy
import unittest

base = runpy.run_path(str(Path(__file__).with_name("test_permit_provenance.py")))
advise, edit = base["advise"], base["edit"]
PROFILES = ("located","unknown_location","wrong_lot","expired","before_stop","same_day_stop",
            "last_valid_day","starts_tomorrow","located_no_revision","replacement","replacement_expired",
            "verified","denied")


def fixture(profile, compound):
    parent = {"unknown_location":"both_open","wrong_lot":"wrong_lot","expired":"expired",
              "before_stop":"after_stop","replacement":"substitute","replacement_expired":"substitute_expired",
              "verified":"cleared","denied":"policy_missing"}.get(profile,"located")
    req = base["fixture"](parent,compound)
    words = {"Bình chia dịch hồ":"Ca chia sáp phủ", "FH-52":"DP-78", "NG-762":"BH-526",
             "NG-760":"BH-525","SR":"KB","MX":"TF","VD":"RC","AB":"GX","LU":"PQ","P6":"C9",
             "trang 5, dòng mở quyền":"mục 4, trang 8","tháng 5":"tháng 8","18/5":"18/8","492":"539"}
    def rename(s):
        for a,b in words.items():
            s=s.replace(a,b)
        return s
    rows=[edit(r,**{k:rename(v) for k,v in r.items() if isinstance(v,str) and k!="record_sha256"})
          for r in req["records"]]
    for i,r in enumerate(rows):
        if r["source_id"]=="TF":
            if profile=="located_no_revision":
                rows[i]=edit(r,revision="chưa ghi")
            if profile=="last_valid_day":
                rows[i]=edit(r,excerpt=r["excerpt"].replace("25 tháng","18 tháng"))
            if profile=="starts_tomorrow":
                rows[i]=edit(r,excerpt=r["excerpt"].replace("ngày 7 tháng","ngày 19 tháng"))
        if r["source_id"]=="RC" and profile=="same_day_stop":
            rows[i]=edit(r,excerpt=r["excerpt"].replace("20 tháng","7 tháng"))
    return dict(req,case_id=f"DEV-WAXCUP-{profile}-{int(compound)}",question=rename(req["question"]),records=rows)


class PermitExclusionTests(unittest.TestCase):
    def test_first_returns(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile,compound=compound):
                    req=fixture(profile,compound)
                    out=advise(req)
                    self.assertEqual(out,advise(dict(req,records=req["records"][::-1])))
                    reply=out["customer_reply"]
                    allowed=profile in ("replacement","verified")
                    self.assertEqual(out["decision"],"ANSWER" if allowed else "PARTIAL" if compound and profile!="denied" else "HOLD")
                    self.assertEqual("539 mL" in reply,allowed)
                    self.assertEqual("41 g" in reply,compound and profile!="denied")
                    if allowed:
                        claim,=[c for c in out["claims"] if c["calculation"]]
                        self.assertEqual(claim["source_ids"],["KB","PQ" if profile=="replacement" else "TF"])
                        continue
                    self.assertNotRegex(reply,r"\d[\d.,]*\s*(?:mL|L)\b")
                    if profile in ("located","last_valid_day","located_no_revision"):
                        self.assertIn("mục 4, trang 8",reply)
                        self.assertIn("độc lập với GX",reply)
                        self.assertNotIn("xác thực vị trí",reply)
                        self.assertEqual("revision" in reply.split("quyền thay thế")[0],profile=="located_no_revision")
                    if profile=="unknown_location":
                        self.assertIn("xác thực vị trí",reply)
                    reasons={"wrong_lot":("BH-525","BH-526"),"expired":("hết hiệu lực sau ngày 17 tháng 8",),
                             "before_stop":("ngày 7 tháng 8, trước lệnh ngừng","RC","ngày 14 tháng 8"),
                             "same_day_stop":("cùng ngày với lệnh ngừng","RC"),
                             "starts_tomorrow":("chỉ có hiệu lực từ ngày 19 tháng 8",)}
                    if profile in reasons:
                        task,=out["next_actions"]
                        for value in (task["action"],task["resume_condition"]):
                            for token in ("TF","KB","ngày 18 tháng 8",*reasons[profile]):
                                self.assertIn(token,value)
                            self.assertNotIn("tìm vị trí điều khoản",value)


if __name__ == "__main__":
    unittest.main()
