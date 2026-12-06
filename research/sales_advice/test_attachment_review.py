"""DEV controls for pending attachment review and expired out-of-mark permissions."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_form_effectivity.py")))
common = parent["common"]
profiles = {
    "two_exclusions": "expired_other_mark", "still_in_period": "other_mark",
    "attachment": "different_rider", "located_attachment": "different_rider",
    "attachment_first": "different_rider", "attachment_missing_right": "different_rider",
    "attachment_two_exclusions": "different_rider", "unknown_clause": "different_rider",
    "reading_no_locator": "different_rider", "last_day": "last_day", "next_day": "next_day",
    "no_policy": "denied",
}
names = {
    "FP-824": "AF-296", "Bình chia men bóng": "Bình chia dầu phủ", "LP-639": "CB-752",
    "FM": "TR", "VD": "GH", "NT": "UW", "JG": "DS", "763": "824", "91": "83",
    "xanh ngọc": "đỏ nâu", "tháng 10": "tháng 4", "15/10": "15/4", "16/10": "16/4",
}
pattern = re.compile("|".join(map(re.escape, names)))
attachment = "Trưởng ca còn kiểm hồ sơ đính kèm."


def rename(text):
    return pattern.sub(lambda m: names[m[0]], text)


def fixture(profile, compound):
    req = parent["fixture"](profiles[profile], compound)
    records = []
    for original in req["records"]:
        row = {k: rename(v) for k, v in original.items() if k != "record_sha256"}
        if row["source_id"] == "GH":
            if profile == "attachment_missing_right":
                continue
            if profile == "attachment_two_exclusions":
                row["excerpt"] = row["excerpt"].replace("ở vạch cấp", "ở vạch tràn").replace("hết ngày 15", "hết ngày 14")
        if row["source_id"] == "UW":
            if profile == "located_attachment":
                row["locator"] = "trang 6 khoản 3"
            if profile == "attachment_first":
                row["excerpt"] = row["excerpt"].replace(" " + attachment, "").replace(
                    "Chờ phân xử cả nhật ký đo.", "Trưởng ca đang kiểm tài liệu đính kèm. Chờ phân xử cả nhật ký đo.")
            if profile == "unknown_clause":
                row["excerpt"] = row["excerpt"].replace(attachment, "Trưởng ca đã trả lại một tài liệu chưa rõ nội dung.")
        if row["source_id"] == "TR" and profile == "reading_no_locator":
            row["locator"] = "chưa ghi"
        row["record_sha256"] = common["digest"](row)
        records.append(row)
    return dict(req, case_id=f"DEV-COATING-{profile}-{int(compound)}", records=records, question=rename(req["question"]))


class AttachmentReviewTests(unittest.TestCase):
    def test_decisions_and_supported_claims(self):
        for profile in profiles:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = common["engine"].advise(req)
                    self.assertEqual(out, common["engine"].advise(dict(req, records=req["records"][::-1])))
                    ready = profile == "last_day"
                    attrs = compound and profile != "no_policy"
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    for term, expected in (("824 mL", ready), ("đỏ nâu", attrs), ("83 g", attrs)):
                        self.assertEqual(term in out["customer_reply"], expected)
                    if profile == "still_in_period":
                        self.assertNotIn("hết hiệu lực", out["customer_reply"])
                    if profile == "unknown_clause":
                        self.assertNotIn("đang kiểm", out["customer_reply"])

    def test_work_and_release_conditions(self):
        for profile in ("two_exclusions", "attachment", "located_attachment", "attachment_first",
                        "attachment_missing_right", "attachment_two_exclusions", "reading_no_locator"):
            with self.subTest(profile=profile):
                out = common["engine"].advise(fixture(profile, False))
                ticket, = out["next_actions"]
                self.assertEqual(ticket["role"], "catalog_owner")
                for field in (out["customer_reply"], ticket["action"], ticket["resume_condition"]):
                    for term in ("UW", "TR", "15 tháng 4"):
                        self.assertIn(term, field)
                    if profile in ("two_exclusions", "attachment_two_exclusions"):
                        for term in ("GH", "vạch tràn", "14 tháng 4", "vạch cấp", "DS ngày 8 tháng 4"):
                            self.assertIn(term, field)
                        self.assertNotIn("còn trong thời hạn", field)
                    if profile != "two_exclusions":
                        for term in ("trưởng ca", "đính kèm", "nguồn thay"):
                            self.assertIn(term, field.lower())
                if profile in ("two_exclusions", "attachment_two_exclusions"):
                    self.assertIn("mục 3, dòng ký", ticket["action"])
                if profile == "located_attachment":
                    self.assertIn("trang 6 khoản 3", ticket["action"])
                if profile == "reading_no_locator":
                    self.assertIn("vị trí dòng ký", ticket["action"])
                if profile == "attachment_missing_right":
                    self.assertIn("thiếu văn bản mở lại", out["customer_reply"])


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, c) for p in profiles for c in (False, True)], ensure_ascii=False))
    else:
        unittest.main()
