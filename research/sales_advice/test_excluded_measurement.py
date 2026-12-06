"""DEV controls for the identity and signing status of an excluded measurement."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

prior = runpy.run_path(str(Path(__file__).with_name("test_supplement_scope.py")))
common = prior["common"]
profiles = {"foreign_mark_and_lot": "off_mark_other_lot", "foreign_lot": "off_mark_other_lot",
            "foreign_mark": "off_mark", "planned": "off_mark_unsigned", "planned_same_mark": "off_mark_unsigned",
            "no_statement": "off_mark_unsigned", "withdrawn_record": "off_mark_unsigned",
            "different": "different", "equivalent": "equivalent", "no_supplement_id": "unidentified",
            "ready": "last_day", "denied": "denied"}
terms = {"KR-617": "DL-429", "Bình chia dầu lau khuôn": "Bình chia dầu ép mẫu",
         "PN-274": "TR-216", "PN-275": "TR-219", "ZE": "BS", "NV": "VX", "HB": "DE",
         "PL": "QC", "GM": "JW", "C7": "V5", "trang 8 dòng 2": "trang 9 mục 5",
         "643": "578", "0,651": "0,586", "vàng nhạt": "đỏ cam", "72 g": "67 g",
         "tháng 3": "tháng 6", "15/3": "15/6", "16/3": "16/6"}
tokens = re.compile("|".join(map(re.escape, terms)))


def rename(text):
    return tokens.sub(lambda m: terms[m[0]], text)


def fixture(profile, compound):
    req = prior["fixture"](profiles[profile], compound)
    records = []
    for original in req["records"]:
        row = {k: rename(v) for k, v in original.items() if k != "record_sha256"}
        if row["source_id"] == "JW":
            if profile == "foreign_lot":
                row["excerpt"] = row["excerpt"].replace("vạch tràn", "vạch cấp")
            if profile == "planned_same_mark":
                row["excerpt"] = "Dự kiến đo ở vạch cấp; chưa được ký xác nhận."
            if profile == "no_statement":
                row["excerpt"] = "Biểu mẫu tham khảo."
            if profile == "withdrawn_record":
                row["state"] = "superseded"
        if row["source_id"] == "CD":
            row["raw_value"] = "67"
        row["record_sha256"] = common["digest"](row)
        records.append(row)
    return dict(req, case_id=f"DEV-PRESS-{profile}-{int(compound)}",
                records=records, question=rename(req["question"]))


class ExcludedMeasurementTests(unittest.TestCase):
    def test_exclusions_and_release(self):
        for profile in profiles:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = common["engine"].advise(req)
                    self.assertEqual(out, common["engine"].advise(dict(req, records=req["records"][::-1])))
                    reply = out["customer_reply"]
                    attrs = compound and profile != "denied"
                    ready = profile == "ready"
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    for term, present in (("578 mL", ready), ("đỏ cam", attrs), ("67 g", attrs)):
                        self.assertEqual(term in reply, present)
                    self.assertNotIn("0,586", reply)
                    if ready or profile == "denied":
                        continue
                    task, = out["next_actions"]
                    ticket, resume = task["action"], task["resume_condition"]
                    self.assertEqual(task["role"], "catalog_owner")
                    for term in ("BS", "phiếu đo bổ sung", "VX", "DE", "nguồn thay"):
                        self.assertIn(term, ticket)
                    for term in ("TR-216", "15 tháng 6", "QC ngày 8 tháng 6", "vạch cấp", "nấc trên"):
                        self.assertIn(term, resume)
                    if profile.startswith(("planned", "foreign")):
                        for term in ("JW · Phiếu đo JW · V5 · trang 9 mục 5", "0,586 L"):
                            self.assertIn(term, ticket)
                        self.assertNotIn("JW", resume)
                    if profile in ("foreign_mark_and_lot", "foreign_lot"):
                        for term in ("TR-219", "TR-216", "dòng ký ghi"):
                            self.assertIn(term, ticket)
                        self.assertEqual("vạch tràn" in ticket, profile == "foreign_mark_and_lot")
                    elif profile.startswith("planned"):
                        for term in ("ô số", "dự kiến", "chưa"):
                            self.assertIn(term, ticket.lower())
                        self.assertNotIn("dòng ký ghi 0,586", ticket)
                    elif profile in ("no_statement", "withdrawn_record"):
                        for term in ("JW · Phiếu đo JW · V5 · trang 9 mục 5", "0,586 L"):
                            self.assertIn(term, ticket)
                        if profile == "withdrawn_record":
                            self.assertIn("bản đã bị thay thế", ticket)
                            self.assertIn("chưa có dòng ký", ticket)
                        else:
                            self.assertIn("Biểu mẫu tham khảo", ticket)
                            self.assertIn("chưa chứng minh có dòng đo đã ký cho vạch cấp của đợt TR-216", ticket)
                        self.assertNotIn("JW", resume)
                    elif profile == "no_supplement_id":
                        self.assertNotIn("JW", ticket)
                    elif profile == "equivalent":
                        self.assertIn("cùng dung tích", ticket)
                        self.assertNotIn("đối soát", ticket)
                    elif profile == "different":
                        self.assertIn("Chỉ đối soát một lần nếu", ticket)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, c) for p in profiles for c in (False, True)], ensure_ascii=False))
    else:
        unittest.main()
