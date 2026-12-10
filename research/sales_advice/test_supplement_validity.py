"""DEV controls for a cited supplementary measurement awaiting validity review."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

prior = runpy.run_path(str(Path(__file__).with_name("test_document_scope.py")))
common = prior["common"]
profiles = ("unidentified", "located", "reordered", "no_permission", "expired_permission",
            "equivalent", "different", "other_mark", "no_rider", "ready", "denied")
terms = {"LM-258": "TC-593", "Bình chia dầu đánh bóng": "Bình chia dầu bảo quản",
         "PR-482": "BX-365", "HT": "MQ", "VC": "AP", "RS": "LK", "DF": "NZ",
         "712": "829", "xám tro": "xanh rêu", "76 g": "68 g", "tháng 5": "tháng 11",
         "15/5": "15/11", "16/5": "16/11"}
tokens = re.compile("|".join(map(re.escape, terms)))
rider = "Chờ kiểm hiệu lực của phiếu đo bổ sung."


def rename(text):
    return tokens.sub(lambda match: terms[match[0]], text)


def fixture(profile, compound):
    template = {"no_rider": "box", "ready": "valid", "denied": "denied"}.get(profile, "box_with_rider")
    req = prior["fixture"](template, compound)
    rows = []
    for original in req["records"]:
        row = {k: rename(v) for k, v in original.items() if k != "record_sha256"}
        if row["source_id"] == "MQ":
            if profile == "located":
                row["locator"] = "trang 7 khoản 2"
            elif profile == "reordered":
                row["excerpt"] = row["excerpt"].removesuffix(" " + rider).replace(
                    "Thủ kho đã trả lại hộp đựng.", rider + " Thủ kho đã trả lại hộp đựng.")
        if row["source_id"] == "LK":
            if profile == "no_permission":
                continue
            if profile == "expired_permission":
                row["excerpt"] = row["excerpt"].replace("đến hết ngày 15", "đến hết ngày 14")
        if row["source_id"] == "CD":
            row["raw_value"] = "68"
        rows.append(row)
        if row["source_id"] == "AP" and profile in ("equivalent", "different", "other_mark"):
            value = "0,829" if profile == "equivalent" else "0,834"
            second = dict(row, source_id="FY", document="Phiếu đo FY", revision="B4",
                          locator="trang 3 dòng 6", raw_value=value, raw_unit="L",
                          excerpt=row["excerpt"].replace("829 mL", value + " L"))
            if profile == "other_mark":
                second["excerpt"] = second["excerpt"].replace("vạch cấp", "vạch tràn")
            rows.append(second)
    for row in rows:
        row["record_sha256"] = common["digest"](row)
    return dict(req, case_id=f"DEV-PRESERVE-{profile}-{int(compound)}", records=rows,
                question=rename(req["question"]))


class SupplementValidityTests(unittest.TestCase):
    def test_scoped_authority_and_work(self):
        for profile in profiles:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    result = common["engine"].advise(req)
                    self.assertEqual(result, common["engine"].advise(dict(req, records=req["records"][::-1])))
                    reply = result["customer_reply"]
                    attrs = compound and profile != "denied"
                    ready = profile == "ready"
                    self.assertEqual(result["decision"], "ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    for term, present in (("829 mL", ready), ("xanh rêu", attrs), ("68 g", attrs)):
                        self.assertEqual(term in reply, present, term)
                    self.assertNotIn("0,834", reply)
                    if profile in ("ready", "denied", "no_rider"):
                        self.assertNotIn("phiếu đo bổ sung", reply)
                        continue
                    action, = result["next_actions"]
                    ticket, resume = action["action"], action["resume_condition"]
                    self.assertEqual(action["role"], "catalog_owner")
                    for field in (reply, ticket, resume):
                        for term in ("MQ", "phiếu đo bổ sung", "hiệu lực", "15 tháng 11"):
                            self.assertIn(term, field)
                        self.assertNotIn("trả hộp", field)
                    for term in ("phụ lục", "biên bản", "phạm vi", "AP", "nguồn thay"):
                        self.assertIn(term, ticket)
                    for term in ("BX-365", "vạch cấp", "nấc trên", "NZ ngày 8 tháng 11"):
                        self.assertIn(term, resume)
                    if profile == "located":
                        self.assertIn("trang 7 khoản 2", ticket)
                    if profile in ("equivalent", "different"):
                        self.assertIn("FY", ticket)
                        self.assertIn("0,834" if profile == "different" else "0,829", ticket)
                        self.assertIn("đối soát" if profile == "different" else "cùng dung tích", ticket)
                        if profile == "equivalent":
                            self.assertNotIn("đối soát", ticket)
                    elif profile == "other_mark":
                        for term in ("FY · Phiếu đo FY · B4 · trang 3 dòng 6", "0,834 L", "vạch tràn"):
                            self.assertIn(term, ticket)
                        self.assertNotIn("FY", resume)
                    if profile == "expired_permission":
                        self.assertIn("14 tháng 11", ticket)
                    if profile == "no_permission":
                        self.assertIn("thiếu văn bản mở lại", ticket)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, c) for p in profiles for c in (False, True)], ensure_ascii=False))
    else:
        unittest.main()
