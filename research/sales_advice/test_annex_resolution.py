"""DEV only: independent source, changed product and signed annex permutations."""
import json
import re
import runpy
import sys
import unittest
from pathlib import Path

base = runpy.run_path(str(Path(__file__).with_name("test_dated_dossier.py")))
engine = base["engine"]
profiles = ("ready", "annex", "annex_retired", "annex_locator", "annex_dispute", "annex_wrong_grant",
            "signed_mass", "wrong_sku", "equal_litres", "unlocated_difference", "unsigned_volume",
            "wrong_grant_and_difference", "unverified_origin")
names = {"HU-518": "EB-246", "HU-519": "EB-247", "LU-381": "BX-741", "LG": "HV", "EU": "KM",
         "ZC": "AP", "GG": "JB", "S2": "N8", "813": "729", "817": "734",
         "Khay định lượng mực in": "Bình định lượng màu phủ"}

def fixture(p, w):
    parent = {"equal_litres": "annex_verified", "unlocated_difference": "annex_dispute",
              "unsigned_volume": "annex", "wrong_grant_and_difference": "annex_wrong_grant"}.get(p, p)
    data = json.dumps(base["fixture"](parent, w), ensure_ascii=False)
    req = json.loads(re.sub("|".join(map(re.escape, names)), lambda m: names[m[0]], data))
    req["case_id"] = f"DEV-COATING-{p}-{w}"
    for r in req["records"]:
        if r["source_id"] == "AP":
            if p == "equal_litres":
                r.update(raw_value="0,729", raw_unit="L", excerpt=r["excerpt"].replace("729 mL", "0,729 L"))
            if p == "unlocated_difference":
                r["locator"] = "chưa xác định"
            if p == "unsigned_volume":
                r.update(raw_value="410", raw_unit="mL")
            if p == "wrong_grant_and_difference":
                r.update(raw_value="734", excerpt=r["excerpt"].replace("729 mL", "734 mL"))
        del r["record_sha256"]
        r["record_sha256"] = engine["canonical_hash"](r)
    return req

class AnnexTests(unittest.TestCase):
    def test_current_and_conditional(self):
        for p in profiles:
            for w in range(3):
                with self.subTest(p=p, w=w):
                    req = fixture(p, w)
                    out = engine["advise"](req)
                    self.assertEqual(out, engine["advise"](dict(req, records=req["records"][::-1])))
                    ready = p in ("ready", "equal_litres")
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if w else "HOLD")
                    reply = out["customer_reply"]
                    self.assertEqual("729 mL" in reply, ready)
                    self.assertNotIn("734", reply)
                    self.assertEqual("xám bạc sau khi tháo tem giấy" in reply, bool(w))
                    self.assertEqual("68 g khi khô và đã tháo vít" in reply, bool(w))
                    task, = out["next_actions"]
                    for field in ("action", "resume_condition"):
                        text = task[field]
                        if p in ("annex", "annex_retired", "unsigned_volume", "unlocated_difference", "wrong_grant_and_difference"):
                            self.assertEqual(text.count("đối soát một lần"), 1)
                            self.assertIn("sau quy đổi", text)
                        if p == "unsigned_volume":
                            self.assertIn("410 mL", text)
                        if p in ("annex_locator", "unlocated_difference"):
                            self.assertIn("AP bản N8", text)
                        if p in ("annex_wrong_grant", "wrong_grant_and_difference"):
                            for term in ("JB", "KM", "mục 7"):
                                self.assertIn(term, text)
                        if p == "wrong_sku":
                            for term in ("EB-247", "EB-246"):
                                self.assertIn(term, text)
                        if p == "signed_mass":
                            for term in ("729 g", "729 mL", "đính chính"):
                                self.assertIn(term, text)
                            self.assertNotIn("dẫn nguồn đã rút", text)
                    for q, phrase in (("annex_locator", "vị trí"), ("annex_dispute", "hai dòng"),
                                      ("annex_wrong_grant", "JB"), ("wrong_sku", "EB-247"), ("signed_mass", "khối lượng")):
                        if p == q:
                            self.assertIn(phrase, reply)

if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, w) for p in profiles for w in range(3)], ensure_ascii=False))
    else:
        unittest.main()
