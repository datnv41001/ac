"""DEV controls for dated permission and qualified measurement recovery."""
from pathlib import Path
import re
import runpy
import unittest

base = runpy.run_path(str(Path(__file__).with_name("test_withdrawn_basis.py")))
PROFILES = ("before", "on_stop", "after_stop", "no_permit", "untraced_permit", "second_stop",
            "unresolved_stop", "unknown_note", "title_depends", "missing_locator", "cell_mismatch")


def fixture(profile, compound):
    parent = profile if profile in base["PROFILES"] else "future_order"
    req = base["fixture"](parent, compound)
    replacements = {"Khay rót dịch phủ": "Bình chia nước màu", "QM-91": "ZT-75", "FT-321": "DA-412",
                    "BK": "PM", "UW": "AC", "FC": "JL", "RY": "XT", "685": "714", "681": "712",
                    "tháng 8": "tháng 10", "18/8": "18/10", "vạch hồi": "vạch rót"}
    def rename(s):
        for old, new in replacements.items():
            s = s.replace(old, new)
        return s
    edit = base["edit"]
    rows = [edit(r, **{k: rename(v) for k,v in r.items() if isinstance(v, str) and k!="record_sha256"})
            for r in req["records"]]
    if profile == "no_permit":
        rows = [r for r in rows if r["source_id"]!="AC"]
    if profile == "untraced_permit":
        rows = [edit(r, locator="chưa ghi") if r["source_id"]=="AC" else r for r in rows]
    if profile == "second_stop":
        order = next(r for r in rows if r["source_id"]=="XT")
        rows.append(edit(order, source_id="UL", document="Lệnh UL", excerpt=order["excerpt"].replace("20 tháng", "12 tháng")))
    day = {"on_stop": "20/10", "after_stop": "21/10"}.get(profile, "18/10")
    return dict(req, records=rows, case_id=f"DEV-DYEVESSEL-{profile}-{int(compound)}",
                question=rename(req["question"]).replace("18/10", day))


class WithdrawalReviewTests(unittest.TestCase):
    def test_first_returns(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    result = base["advise"](req)
                    self.assertEqual(result, base["advise"](dict(req, records=req["records"][::-1])))
                    reply = result["customer_reply"]
                    action, = result["next_actions"]
                    self.assertEqual("714 mL" in reply, profile=="before")
                    self.assertEqual("41 g" in reply, compound)
                    self.assertEqual("xanh lam" in reply, compound)
                    self.assertEqual(result["decision"], "ANSWER" if profile=="before" else
                                     "PARTIAL" if compound else "HOLD")
                    if profile=="before":
                        self.assertEqual(action["role"], "sales")
                        claim, = [c for c in result["claims"] if c["calculation"]]
                        self.assertEqual(claim["source_ids"], ["PM", "AC"])
                        self.assertNotIn("sau lệnh", claim["text"])
                        continue
                    self.assertNotRegex(reply, r"\d[\d,.]*\s*(?:mL|L)\b")
                    self.assertEqual(action["role"], "catalog_owner")
                    for word in {"unknown_note":["chưa xác nhận", "PM"], "missing_locator":["vị trí", "PM"],
                                 "unresolved_stop":["điều khoản","XT","AC"], "cell_mismatch":["ô số","dòng ký"]}.get(profile,[]):
                        self.assertIn(word,reply)
                    for field in ("action","resume_condition"):
                        for word in {"unknown_note":["xác nhận","PM","AC"],"title_depends":["sổ gốc","JL","PM","AC"],
                                     "unresolved_stop":["điều khoản","XT","AC","trang 6"],"cell_mismatch":["712 mL","714 mL"],
                                     "missing_locator":["vị trí","PM","AC"]}.get(profile,[]):
                            self.assertIn(word,action[field])


if __name__ == "__main__":
    unittest.main()
