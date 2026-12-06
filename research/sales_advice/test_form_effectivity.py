"""Synthetic Sales DEV for grant scope and a form with undetermined effectivity."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_annex_authority.py")))
common = parent["common"]
profiles = {
    "other_mark": "present_wrong_mark", "pending_form": "other_text",
    "located_form": "other_text", "form_wrong_mark": "other_text", "form_no_grant": "other_text",
    "form_no_reading_locator": "other_text", "moved_form": "other_text",
    "different_rider": "other_text", "expired_other_mark": "present_wrong_mark",
    "last_day": "last_day", "next_day": "next_day", "denied": "no_policy",
}
names = {
    "VR-735": "FP-824", "Bình chia hồ lót": "Bình chia men bóng", "KM-418": "LP-639",
    "EZ": "FM", "HQ": "VD", "RX": "NT", "BK": "JG", "614": "763", "78": "91",
    "vàng nhạt": "xanh ngọc", "tháng 7": "tháng 10", "15/7": "15/10", "16/7": "16/10",
}
pattern = re.compile("|".join(map(re.escape, names)))
form_statement = "Biểu mẫu đã đổi; hiệu lực chưa rõ."


def rename(value):
    return pattern.sub(lambda m: names[m[0]], value)


def fixture(profile, compound):
    request = parent["fixture"](profiles[profile], compound)
    records = []
    for source in request["records"]:
        row = {k: rename(v) for k, v in source.items() if k != "record_sha256"}
        if row["source_id"] == "VD":
            if profile == "form_no_grant":
                continue
            if profile == "form_wrong_mark":
                row["excerpt"] = row["excerpt"].replace("ở vạch cấp", "ở vạch tràn")
            if profile == "expired_other_mark":
                row["excerpt"] = row["excerpt"].replace("hết ngày 15", "hết ngày 14")
        if row["source_id"] == "NT":
            if profile == "located_form":
                row["locator"] = "trang 2 khoản 5"
            if profile == "moved_form":
                row["excerpt"] = row["excerpt"].replace(" " + form_statement, "").replace(
                    "Chờ phân xử cả nhật ký đo.", form_statement + " Chờ phân xử cả nhật ký đo.")
            if profile == "different_rider":
                row["excerpt"] = row["excerpt"].replace(form_statement, "Trưởng ca còn kiểm hồ sơ đính kèm.")
        if row["source_id"] == "FM" and profile == "form_no_reading_locator":
            row["locator"] = "chưa ghi"
        row["record_sha256"] = common["digest"](row)
        records.append(row)
    return dict(request, case_id=f"DEV-ENAMEL-{profile}-{int(compound)}", records=records,
                question=rename(request["question"]))


class FormEffectivityTests(unittest.TestCase):
    def test_decisions_and_independent_facts(self):
        for profile in profiles:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = common["engine"].advise(req)
                    self.assertEqual(out, common["engine"].advise(dict(req, records=req["records"][::-1])))
                    ready = profile == "last_day"
                    attrs = compound and profile != "denied"
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    for term, expected in (("763 mL", ready), ("xanh ngọc", attrs), ("91 g", attrs)):
                        self.assertEqual(term in out["customer_reply"], expected)
                    if profile in ("different_rider", "expired_other_mark"):
                        self.assertNotIn("còn trong thời hạn", out["customer_reply"])
                        self.assertNotIn("biểu mẫu đã đổi", out["customer_reply"].lower())

    def test_each_field_can_be_used_on_its_own(self):
        for profile in ("other_mark", "pending_form", "located_form", "form_wrong_mark", "form_no_grant",
                        "form_no_reading_locator", "moved_form"):
            with self.subTest(profile=profile):
                out = common["engine"].advise(fixture(profile, False))
                ticket, = out["next_actions"]
                self.assertEqual(ticket["role"], "catalog_owner")
                for field in (out["customer_reply"], ticket["action"], ticket["resume_condition"]):
                    for term in ("FM", "15 tháng 10", "NT"):
                        self.assertIn(term, field)
                    if profile in ("other_mark", "form_wrong_mark"):
                        for term in ("VD", "vạch tràn", "vạch cấp", "JG ngày 8 tháng 10"):
                            self.assertIn(term, field)
                        self.assertNotIn("dùng VD khi", field)
                    if profile != "other_mark":
                        for term in ("biểu mẫu", "hiệu lực", "nguồn thay"):
                            self.assertIn(term, field.lower())
                if profile in ("other_mark", "form_wrong_mark"):
                    self.assertIn("mục 3, dòng ký", ticket["action"])
                if profile == "located_form":
                    self.assertIn("trang 2 khoản 5", ticket["action"])
                if profile == "form_no_grant":
                    self.assertIn("thiếu văn bản mở lại", out["customer_reply"])


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, c) for p in profiles for c in (False, True)], ensure_ascii=False))
    else:
        unittest.main()
