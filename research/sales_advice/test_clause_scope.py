"""Sales DEV controls for expiry, unknown annex scope and untraceable measurements."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_clause_completion.py")))
common = parent["common"]
profiles = {
    "expired": "expired_grant", "residual": "opaque", "unlocated": "untraced_reading",
    "all_three": "opaque", "located_annex": "opaque", "missing_revision": "untraced_reading",
    "unparsed_clause": "opaque", "no_grant": "expired_grant", "day_of_expiry": "last_day",
    "after_expiry": "day_after", "cited_only": "cited", "no_policy": "denied",
}
terms = {
    "Bình chia sơn lót": "Bình chia dầu bóng", "DG-861": "FN-482", "CS-781": "PK-374",
    "BR": "ST", "GV": "WX", "NZ": "LM", "AD": "CY", "UV": "QA", "HD": "NJ",
    "tháng 5": "tháng 9", "15/5": "15/9", "16/5": "16/9", "692": "837",
    "xám bạc": "xanh rêu", "82": "87",
}
pattern = re.compile("|".join(re.escape(key) for key in terms))


def rename(text):
    return pattern.sub(lambda match: terms[match[0]], text)


def fixture(profile, compound):
    request = parent["fixture"](profiles[profile], compound)
    records = []
    for original in request["records"]:
        row = {k: rename(v) for k, v in original.items() if k != "record_sha256"}
        if row["source_id"] == "WX":
            if profile == "no_grant":
                continue
            if profile == "all_three":
                row["excerpt"] = row["excerpt"].replace("hết ngày 15", "hết ngày 14")
        if row["source_id"] == "LM":
            if profile == "located_annex":
                row["locator"] = "trang 6 khoản 2"
            if profile == "unparsed_clause":
                row["excerpt"] += " Văn bản còn có một lệnh mới chưa xác định đối tượng."
        if row["source_id"] == "ST":
            if profile == "all_three":
                row["locator"] = "chưa ghi"
            if profile == "missing_revision":
                row.update(locator="trang 8 dòng 4", revision="chưa ghi")
        row["record_sha256"] = common["digest"](row)
        records.append(row)
    return dict(request, case_id=f"DEV-VARNISH-{profile}-{int(compound)}",
                question=rename(request["question"]), records=records)


class ClauseScopeTests(unittest.TestCase):
    def test_decision_and_independent_claims(self):
        for profile in profiles:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    request = fixture(profile, compound)
                    result = common["engine"].advise(request)
                    self.assertEqual(result, common["engine"].advise(dict(request, records=request["records"][::-1])))
                    ready = profile == "day_of_expiry"
                    attrs = compound and profile != "no_policy"
                    self.assertEqual(result["decision"], "ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    for term, expected in (("837 mL", ready), ("xanh rêu", attrs), ("87 g", attrs)):
                        self.assertEqual(term in result["customer_reply"], expected)
                    if ready:
                        self.assertEqual(result["claims"][0]["source_ids"], ["ST", "WX"])

    def test_separate_instructions_for_each_missing_prerequisite(self):
        for profile in ("expired", "residual", "unlocated", "all_three", "located_annex", "missing_revision"):
            with self.subTest(profile=profile):
                result = common["engine"].advise(fixture(profile, False))
                action, = result["next_actions"]
                self.assertEqual(action["role"], "catalog_owner")
                task, resume = action["action"], action["resume_condition"]
                for field in (task, resume):
                    for term in ("LM", "biên bản", "phụ lục", "ST", "WX", "15 tháng 9"):
                        self.assertIn(term, field)
                    if profile in ("expired", "all_three"):
                        for term in ("14 tháng 9", "quyền mới", "CY ngày 8 tháng 9", "PK-374", "vạch cấp"):
                            self.assertIn(term, field)
                        self.assertNotIn("dùng lại WX", field)
                    if profile in ("residual", "all_three", "located_annex"):
                        for term in ("hồ sơ còn lại", "nguồn thay"):
                            self.assertIn(term, field)
                    if profile in ("unlocated", "all_three", "missing_revision"):
                        self.assertIn("dòng thay đã ký", field)
                        self.assertIn("không xác thực được", field)
                        self.assertIn("revision" if profile == "missing_revision" else "vị trí", field)
                if profile == "located_annex":
                    self.assertIn("trang 6 khoản 2", task)
                    self.assertNotIn("Tra vị trí", task)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, c) for p in profiles for c in (False, True)], ensure_ascii=False))
    else:
        unittest.main()
