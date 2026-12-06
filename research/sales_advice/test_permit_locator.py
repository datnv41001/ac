"""Synthetic DEV for existing permits with incomplete clause citations."""
from pathlib import Path
import runpy
import unittest

prior = runpy.run_path(str(Path(__file__).with_name("test_withdrawal_review.py")))
edit = prior["base"]["edit"]
advise = prior["base"]["advise"]
PROFILES = ("locator", "restored", "absent", "expired", "other_mark", "linked",
            "other_lot", "later_stop", "substitute", "after_stop_locator", "no_policy")


def fixture(profile, compound):
    req = prior["fixture"]("untraced_permit", compound)
    replace = {"Bình chia nước màu": "Ca rót dầu bóng", "ZT-75": "KV-96", "DA-412": "TB-143",
               "PM": "GD", "AC": "NZ", "XT": "VD", "JL": "KP", "E3":"H4",
               "tháng 10": "tháng 2", "18/10": "18/2", "714":"657", "vạch rót":"vạch định mức"}
    def rename(s):
        for a,b in replace.items():
            s = s.replace(a,b)
        return s
    rows = [edit(r, **{k:rename(v) for k,v in r.items() if isinstance(v,str) and k!="record_sha256"})
            for r in req["records"]]
    permit = next(r for r in rows if r["source_id"]=="NZ")
    order = next(r for r in rows if r["source_id"]=="VD")
    rows.remove(permit)
    if profile=="restored":
        permit = edit(permit, locator="trang 3, mục mở lại")
    if profile=="expired":
        permit = edit(permit, excerpt=permit["excerpt"].replace("25 tháng", "16 tháng"))
    if profile=="other_mark":
        permit = edit(permit, excerpt=permit["excerpt"].replace("vạch định mức", "vạch xả"))
    if profile=="other_lot":
        permit = edit(permit, excerpt=permit["excerpt"].replace("TB-143", "TB-149"))
    if profile=="linked":
        permit = edit(permit, document="Phiếu NZ theo KP")
    if profile in ("later_stop","after_stop_locator"):
        when = "11" if profile=="later_stop" else "4"
        rows[rows.index(order)] = edit(order, excerpt=order["excerpt"].replace("20 tháng", when+" tháng"))
    if profile=="substitute":
        rows.append(edit(permit, source_id="KC", document="Phiếu KC", locator="trang 5, mục KC"))
    if profile!="absent":
        rows.append(permit)
    if profile=="no_policy":
        req = dict(req, policy=prior["base"]["fixture"]("no_policy", compound)["policy"])
    return dict(req, records=rows, question=rename(req["question"]), case_id=f"DEV-VARNISHCUP-{profile}-{int(compound)}")


class PermitLocatorTests(unittest.TestCase):
    def test_scoped_permission_and_provenance(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    ret = advise(req)
                    self.assertEqual(ret, advise(dict(req, records=list(reversed(req["records"])))))
                    can_report = profile in ("restored","substitute")
                    self.assertEqual(ret["decision"], "ANSWER" if can_report else
                                     "PARTIAL" if compound and profile!="no_policy" else "HOLD")
                    self.assertEqual("657 mL" in ret["customer_reply"], can_report)
                    self.assertEqual("41 g" in ret["customer_reply"], compound and profile!="no_policy")
                    if can_report:
                        claim, = [c for c in ret["claims"] if c["calculation"]]
                        self.assertEqual(claim["source_ids"], ["GD","KC" if profile=="substitute" else "NZ"])
                        continue
                    self.assertNotRegex(ret["customer_reply"], r"\d[\d,.]*\s*(?:mL|L)\b")
                    if profile=="no_policy":
                        self.assertFalse(ret["claims"])
                        continue
                    job, = ret["next_actions"]
                    self.assertEqual(job["role"], "catalog_owner")
                    if profile=="linked":
                        reply = ret["customer_reply"]
                        self.assertIn("NZ bản H4",reply)
                        self.assertIn("độc lập với KP",reply)
                        self.assertIn("vị trí điều khoản",reply)
                        continue
                    if profile not in ("locator","after_stop_locator"):
                        self.assertNotIn("NZ bản H4",ret["customer_reply"])
                        continue
                    for value in (ret["customer_reply"], job["action"], job["resume_condition"]):
                        for word in ("NZ bản H4","vị trí","điều khoản","ngày 18 tháng 2"):
                            self.assertIn(word,value)
                    for value in (job["action"], job["resume_condition"]):
                        for word in ("GD","TB-143","vạch định mức","cài lưới vào rãnh ngoài"):
                            self.assertIn(word,value)
                        self.assertIn("Chỉ",value)
                        self.assertIn("không xác thực được NZ",value)
                    self.assertNotIn("còn thiếu quyền báo số",ret["customer_reply"])


if __name__ == "__main__":
    unittest.main()
