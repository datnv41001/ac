"""Synthetic DEV controls for document scope and incidental warehouse facts."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

prior = runpy.run_path(str(Path(__file__).with_name("test_returned_document.py")))
common = prior["common"]
profiles = {
    "minutes_only": "incomplete_annex", "minutes_located": "incomplete_annex",
    "question": "unconfirmed_return", "question_first": "unconfirmed_return",
    "box": "unrelated_return", "box_with_rider": "unrelated_return",
    "both_events": "pending_and_returned", "both_no_right": "pending_and_returned",
    "returned": "returned", "valid": "valid", "expired": "outside_period", "denied": "denied",
}
terms = {"NK-384": "LM-258", "Bình chia dung dịch đánh bóng": "Bình chia dầu đánh bóng",
         "KS-239": "PR-482", "BN": "HT", "KP": "VC", "LD": "RS", "ZX": "DF",
         "867": "712", "xanh lá": "xám tro", "97 g": "76 g",
         "tháng 7": "tháng 5", "15/7": "15/5", "16/7": "16/5"}
tokens = re.compile("|".join(map(re.escape, terms)))


def rename(text):
    return tokens.sub(lambda match: terms[match[0]], text)


def fixture(profile, compound):
    req = prior["fixture"](profiles[profile], compound)
    records = []
    for record in req["records"]:
        row = {k: rename(v) for k, v in record.items() if k != "record_sha256"}
        if row["source_id"] == "HT":
            if profile == "minutes_located":
                row["locator"] = "trang 8 khoản 4"
            elif profile == "question_first":
                question = "Trưởng ca có trả lại tài liệu hay không?"
                text = row["excerpt"].removesuffix(" " + question)
                row["excerpt"] = text.replace("Chờ phân xử cả nhật ký đo.", question + " Chờ phân xử cả nhật ký đo.")
            elif profile == "box_with_rider":
                row["excerpt"] += " Chờ kiểm hiệu lực của phiếu đo bổ sung."
        if row["source_id"] == "RS" and profile == "both_no_right":
            continue
        if row["source_id"] == "CD":
            row["raw_value"] = "76"
        row["record_sha256"] = common["digest"](row)
        records.append(row)
    return dict(req, case_id=f"DEV-LUBRICANT-{profile}-{int(compound)}",
                records=records, question=rename(req["question"]))


class DocumentScopeTests(unittest.TestCase):
    def test_independent_claims_and_scope(self):
        for profile in profiles:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = common["engine"].advise(req)
                    self.assertEqual(out, common["engine"].advise(dict(req, records=req["records"][::-1])))
                    attrs = compound and profile != "denied"
                    reply = out["customer_reply"]
                    self.assertEqual(out["decision"], "ANSWER" if profile == "valid" else "PARTIAL" if attrs else "HOLD")
                    for term, present in (("712 mL", profile == "valid"), ("76 g", attrs), ("xám tro", attrs)):
                        self.assertEqual(term in reply, present, term)
                    if profile in ("valid", "expired", "denied"):
                        continue
                    ticket, = out["next_actions"]
                    self.assertEqual(ticket["role"], "catalog_owner")
                    if profile == "box_with_rider":
                        self.assertNotIn("thủ kho", ticket["action"])
                        continue
                    for field in (reply, ticket["action"], ticket["resume_condition"]):
                        for term in ("HT", "VC", "biên bản", "nguồn thay"):
                            self.assertIn(term, field)
                        if profile.startswith("minutes"):
                            self.assertIn("trưởng ca đã trả lại", field)
                            self.assertNotIn("phụ lục", field)
                        if profile.startswith("question"):
                            self.assertIn("có trả", field)
                        if profile == "box":
                            for word in ("hộp", "trả lại"):
                                self.assertNotIn(word, field)
                    if profile == "minutes_located":
                        self.assertIn("trang 8 khoản 4", ticket["action"])
                    if profile.startswith("question"):
                        for term in ("Nếu có", "nếu không"):
                            self.assertIn(term.lower(), ticket["action"].lower())
                    if profile.startswith("both"):
                        self.assertIn("từng việc", reply)
                        self.assertEqual(reply.count("biên bản"), 1)
                    if profile == "both_no_right":
                        self.assertIn("thiếu văn bản mở lại", reply)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, c) for p in profiles for c in (False, True)], ensure_ascii=False))
    else:
        unittest.main()
