"""DEV cases for returned documents, pending review and independent scope of a grant."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_attachment_review.py")))
common = parent["common"]
profiles = {
    "returned": "unknown_clause", "returned_located": "unknown_clause",
    "returned_without_grant": "attachment_missing_right", "returned_exclusions": "attachment_two_exclusions",
    "missing_grant": "attachment_missing_right", "exclusions": "attachment_two_exclusions",
    "pending_and_returned": "attachment", "unconfirmed_return": "unknown_clause",
    "incomplete_annex": "unknown_clause", "unrelated_return": "unknown_clause",
    "valid": "last_day", "outside_period": "next_day", "denied": "no_policy",
}
names = {
    "AF-296": "NK-384", "Bình chia dầu phủ": "Bình chia dung dịch đánh bóng", "CB-752": "KS-239",
    "TR": "KP", "GH": "LD", "UW": "BN", "DS": "ZX", "824": "867", "83 g": "97 g",
    "đỏ nâu": "xanh lá", "tháng 4": "tháng 7", "15/4": "15/7", "16/4": "16/7",
}
tokens = re.compile("|".join(map(re.escape, names)))
returned = "Trưởng ca đã trả lại một tài liệu chưa rõ nội dung."
pending = parent["attachment"]


def rename(text):
    return tokens.sub(lambda m: names[m[0]], text)


def fixture(profile, compound):
    req = parent["fixture"](profiles[profile], compound)
    records = []
    for original in req["records"]:
        row = {k: rename(v) for k, v in original.items() if k != "record_sha256"}
        if row["source_id"] == "BN":
            excerpt = row["excerpt"]
            if profile == "returned_located":
                row["locator"] = "trang 7 mục 2"
                excerpt = excerpt.replace(returned, "Trưởng ca đã trả lại hồ sơ chưa rõ nội dung.")
            elif profile in ("returned_without_grant", "returned_exclusions"):
                excerpt = excerpt.replace(pending, returned)
            elif profile == "pending_and_returned":
                excerpt += " " + returned
            elif profile == "unconfirmed_return":
                excerpt = excerpt.replace(returned, "Trưởng ca có trả lại tài liệu hay không?")
            elif profile == "unrelated_return":
                excerpt = excerpt.replace(returned, "Thủ kho đã trả lại hộp đựng.")
            elif profile == "incomplete_annex":
                excerpt = excerpt.replace(" Chưa thống nhất phạm vi phụ lục.", "")
            row["excerpt"] = excerpt
        if row["source_id"] == "CD" and row["raw_value"] == "83":
            row["raw_value"] = "97"
        row["record_sha256"] = common["digest"](row)
        records.append(row)
    return dict(req, case_id=f"DEV-POLISH-{profile}-{int(compound)}", records=records, question=rename(req["question"]))


class ReturnedDocumentTests(unittest.TestCase):
    def test_returns_and_permission(self):
        for profile in profiles:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    result = common["engine"].advise(req)
                    self.assertEqual(result, common["engine"].advise(dict(req, records=req["records"][::-1])))
                    reply = result["customer_reply"]
                    attrs = compound and profile != "denied"
                    self.assertEqual(result["decision"], "ANSWER" if profile == "valid" else "PARTIAL" if attrs else "HOLD")
                    for term, present in (("867 mL", profile == "valid"), ("xanh lá", attrs), ("97 g", attrs)):
                        self.assertEqual(term in reply, present, term)
                    if profile in ("valid", "denied", "outside_period"):
                        continue
                    action, = result["next_actions"]
                    self.assertEqual(action["role"], "catalog_owner")
                    if profile == "incomplete_annex":
                        for field in (reply, action["action"], action["resume_condition"]):
                            self.assertIn("trưởng ca đã trả lại", field)
                            self.assertIn("biên bản", field)
                            self.assertNotIn("phụ lục", field)
                        continue
                    if profile in ("unconfirmed_return", "unrelated_return"):
                        self.assertNotIn("trưởng ca đã trả lại", reply.lower())
                        continue
                    has_return = "returned" in profile
                    for field in (reply, action["action"], action["resume_condition"]):
                        for term in ("BN", "KP", "biên bản", "nguồn thay"):
                            self.assertIn(term, field)
                        if has_return:
                            self.assertIn("trưởng ca đã trả lại", field.lower())
                        if profile == "pending_and_returned":
                            self.assertIn("đang kiểm", field)
                    self.assertEqual(reply.count("biên bản"), 1)
                    if profile == "returned_located":
                        self.assertIn("trang 7 mục 2", action["action"])
                    if profile in ("exclusions", "returned_exclusions", "missing_grant", "returned_without_grant"):
                        for term in ("vạch cấp", "KS-239", "nấc trên", "15 tháng 7", "ZX ngày 8 tháng 7"):
                            self.assertIn(term, reply)
                        if "exclusions" in profile:
                            for term in ("LD", "vạch tràn", "14 tháng 7"):
                                self.assertIn(term, reply)
                        else:
                            self.assertIn("thiếu văn bản mở lại", reply)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, c) for p in profiles for c in (False, True)], ensure_ascii=False))
    else:
        unittest.main()
