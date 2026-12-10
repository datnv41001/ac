"""DEV checks for missing, expired and still-usable grants under an annex."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_clause_scope.py")))
common = parent["common"]
profiles = {
    "old_grant": "all_three", "missing_grant": "no_grant", "unknown_target": "unparsed_clause",
    "known_locator": "unparsed_clause", "different_order": "unparsed_clause",
    "missing_both": "no_grant", "present_wrong_mark": "cited_only", "unknown_without_grant": "no_grant",
    "other_text": "unparsed_clause", "last_day": "day_of_expiry", "next_day": "after_expiry",
    "no_policy": "no_policy",
}
names = {
    "FN-482": "VR-735", "Bình chia dầu bóng": "Bình chia hồ lót", "PK-374": "KM-418",
    "ST": "EZ", "WX": "HQ", "LM": "RX", "CY": "BK", "837": "614", "87 g": "78 g",
    "87": "78", "xanh rêu": "vàng nhạt", "tháng 9": "tháng 7", "15/9": "15/7", "16/9": "16/7",
}
pattern = re.compile("|".join(map(re.escape, names)))
unknown = "Văn bản còn có một lệnh mới chưa xác định đối tượng."


def rename(text):
    return pattern.sub(lambda match: names[match[0]], text)


def fixture(profile, compound):
    request = parent["fixture"](profiles[profile], compound)
    records = []
    for original in request["records"]:
        row = {k: rename(v) for k, v in original.items() if k != "record_sha256"}
        if row["source_id"] == "RX":
            if profile == "known_locator":
                row["locator"] = "trang 7 điều 4"
            if profile == "unknown_without_grant":
                row["excerpt"] += " " + unknown
            if profile == "other_text":
                row["excerpt"] = row["excerpt"].replace(unknown, "Biểu mẫu đã đổi; hiệu lực chưa rõ.")
            if profile == "different_order":
                row["excerpt"] = row["excerpt"].replace(" " + unknown, "").replace(
                    "Chờ phân xử cả nhật ký đo.", unknown + " Chờ phân xử cả nhật ký đo.")
        if row["source_id"] == "EZ" and profile == "missing_both":
            row.update(revision="chưa ghi", locator="chưa ghi")
        if row["source_id"] == "HQ" and profile == "present_wrong_mark":
            row["excerpt"] = row["excerpt"].replace("ở vạch cấp", "ở vạch tràn")
        row["record_sha256"] = common["digest"](row)
        records.append(row)
    return dict(request, case_id=f"DEV-SIZING-{profile}-{int(compound)}", records=records,
                question=rename(request["question"]))


class AnnexAuthorityTests(unittest.TestCase):
    def test_decision_and_visible_claims(self):
        for profile in profiles:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = common["engine"].advise(req)
                    self.assertEqual(out, common["engine"].advise(dict(req, records=req["records"][::-1])))
                    ready = profile == "last_day"
                    attrs = compound and profile != "no_policy"
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    for fact, expected in (("614 mL", ready), ("78 g", attrs), ("vàng nhạt", attrs)):
                        self.assertEqual(fact in out["customer_reply"], expected)
                    if profile == "present_wrong_mark":
                        self.assertNotIn("thiếu văn bản mở lại", out["customer_reply"])

    def test_standalone_ownership(self):
        for profile in ("old_grant", "missing_grant", "missing_both", "unknown_target",
                        "different_order", "known_locator", "unknown_without_grant"):
            with self.subTest(profile=profile):
                out = common["engine"].advise(fixture(profile, False))
                action, = out["next_actions"]
                self.assertEqual(action["role"], "catalog_owner")
                fields = (out["customer_reply"], action["action"], action["resume_condition"])
                for field in fields:
                    for term in ("EZ", "RX", "biên bản", "15 tháng 7"):
                        self.assertIn(term, field)
                    if profile == "old_grant":
                        self.assertEqual(field.count("HQ"), 1)
                    if profile in ("missing_grant", "missing_both", "unknown_without_grant"):
                        self.assertIn("văn bản mở lại", field)
                        self.assertIn("BK ngày 8 tháng 7", field)
                        self.assertNotIn("HQ", field)
                    if profile in ("unknown_target", "known_locator", "different_order", "unknown_without_grant"):
                        for term in ("lệnh mới", "đối tượng", "nguồn thay"):
                            self.assertIn(term, field.lower())
                if profile == "known_locator":
                    self.assertIn("trang 7 điều 4", action["action"])
                if profile == "missing_both":
                    self.assertIn("revision và vị trí", action["action"])


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, c) for p in profiles for c in (False, True)], ensure_ascii=False))
    else:
        unittest.main()
