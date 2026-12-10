"""Offline development cases for corrected, replacement and conditional signed evidence."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

base = runpy.run_path(str(Path(__file__).with_name("test_annex_resolution.py")))
engine = base["engine"]
profiles = {
    "mass_only": "signed_mass", "mass_repaired": "ready", "mass_with_replacement": "signed_mass",
    "missing_location": "unlocated_difference", "unconfirmed_grant": "wrong_grant_and_difference",
    "both_pending": "wrong_grant_and_difference", "same_after_conversion": "annex_verified",
    "equal_missing_location": "annex_verified", "equal_wrong_grant": "annex_wrong_grant",
    "both_signed": "annex_dispute", "incomplete_reference": "unsigned_volume",
}
names = {"Bình định lượng màu phủ": "Bầu định lượng dầu in", "EB-246": "LC-583",
         "BX-741": "TR-436", "HV": "YK", "KM": "RA", "AP": "CE", "JB": "TW",
         "729": "642", "734": "651"}

def fixture(profile, wording):
    raw = json.dumps(base["fixture"](profiles[profile], wording), ensure_ascii=False)
    req = json.loads(re.sub("|".join(map(re.escape, names)), lambda m: names[m[0]], raw))
    req["case_id"] = f"DEV-OIL-{profile}-{wording}"
    records = {r["source_id"]: r for r in req["records"]}
    primary, annex = records["YK"], records["CE"]
    primary.update(revision="G4", locator="trang 3 dòng 8")
    annex["revision"] = "M7"
    if profile in ("missing_location", "both_pending", "equal_missing_location"):
        annex["locator"] = "chưa xác định"
    else:
        annex["locator"] = "trang 6 dòng 2"
    if profile in ("unconfirmed_grant", "both_pending", "same_after_conversion",
                   "equal_missing_location", "equal_wrong_grant", "both_signed", "missing_location"):
        value = annex["raw_value"]
        annex.update(raw_value="0,"+value, raw_unit="L",
                     excerpt=annex["excerpt"].replace(value+" mL", "0,"+value+" L"))
    if profile == "mass_with_replacement":
        req["records"].append(dict(primary, source_id="PX", document="Phiếu PX",
                                   locator="trang 9 dòng 4", revision="F3",
                                   excerpt=primary["excerpt"].replace("642 g", "646 mL"), raw_value="646"))
    for row in req["records"]:
        del row["record_sha256"]
        row["record_sha256"] = engine["canonical_hash"](row)
    return req

class SignedSources(unittest.TestCase):
    def test_scoped_delivery(self):
        for p in profiles:
            for w in range(3):
                with self.subTest(profile=p, wording=w):
                    req = fixture(p, w)
                    out = engine["advise"](req)
                    self.assertEqual(out, engine["advise"](dict(req, records=req["records"][::-1])))
                    ready = p in ("mass_repaired","mass_with_replacement","same_after_conversion")
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if w else "HOLD")
                    reply = out["customer_reply"]
                    if ready:
                        self.assertIn("646 mL" if p == "mass_with_replacement" else "642 mL", reply)
                    else:
                        self.assertNotRegex(reply, r"\d\s*(?:mL|L)\b")
                    self.assertEqual("xám bạc sau khi tháo tem giấy" in reply, bool(w))
                    self.assertEqual("68 g khi khô và đã tháo vít" in reply, bool(w))
                    task, = out["next_actions"]
                    self.assertEqual(task["role"], "sales" if ready else "catalog_owner")
                    for field in ("action","resume_condition"):
                        msg = task[field]
                        if p == "mass_only":
                            self.assertIn("642 g", msg)
                            self.assertIn("revision và vị trí của dòng đính chính", msg)
                            self.assertIn("tên tài liệu, revision và vị trí của dòng thay", msg)
                        if p in ("missing_location","unconfirmed_grant","both_pending"):
                            pivot = msg.index("đối soát một lần")
                            for term in ("tra vị trí",) if p == "missing_location" else ("TW", "RA"):
                                self.assertIn(term, msg[:pivot])
                            if p == "both_pending":
                                self.assertIn("tra vị trí", msg[:pivot])
                            self.assertEqual(msg.count("đối soát một lần"),1)
                            self.assertIn("sau quy đổi", msg[:pivot])
                            for term in ("642 mL [YK · Phiếu YK · G4 · trang 3 dòng 8]",
                                         "0,651 L [CE · Phiếu CE · M7", "lệch 9 mL"):
                                self.assertIn(term, msg[pivot:])
                        if p.startswith("equal_") or ready:
                            self.assertNotIn("đối soát một lần",msg)

if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p,w) for p in profiles for w in range(3)],ensure_ascii=False))
    else:
        unittest.main()
