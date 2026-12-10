"""DEV series for a numeric cell that cannot establish a current signed reading."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

prior = runpy.run_path(str(Path(__file__).with_name("test_excluded_measurement.py")))
common = prior["common"]
profiles = {
    "reference": "no_statement", "retired_plan": "withdrawn_record", "retired_reference": "no_statement",
    "other_sku": "withdrawn_record", "other_setup": "withdrawn_record", "other_metric": "withdrawn_record",
    "no_locator": "no_statement", "planned": "planned", "different": "different",
    "equivalent": "equivalent", "ready": "ready", "denied": "denied",
}
terms = {
    "DL-429": "HG-538", "Bình chia dầu ép mẫu": "Bình chia dầu phủ giấy", "TR-216": "CM-315",
    "JW": "LS", "VX": "NF", "DE": "AH", "BS": "EK", "QC": "BT", "V5": "K8",
    "trang 9 mục 5": "trang 7 dòng 3", "578": "769", "0,586": "0,778",
    "đỏ cam": "xanh ngọc", "67 g": "63 g", "tháng 6": "tháng 7", "15/6": "15/7", "16/6": "16/7",
}
tokens = re.compile("|".join(map(re.escape, terms)))


def fixture(profile, compound):
    prototype = prior["fixture"](profiles[profile], compound)
    def rename(value):
        return tokens.sub(lambda m: terms[m[0]], value)
    records = []
    for original in prototype["records"]:
        row = {k: rename(v) for k, v in original.items() if k != "record_sha256"}
        if row["source_id"] == "CD":
            row["raw_value"] = "63"
        if row["source_id"] == "LS":
            if profile == "retired_reference":
                row["state"] = "superseded"
            elif profile == "other_sku":
                row["sku"] = "HG-539"
            elif profile == "other_setup":
                row["scope"] = row["scope"].replace("nấc trên", "nấc giữa")
            elif profile == "other_metric":
                row["field"] = "khối lượng phễu"
            elif profile == "no_locator":
                row["locator"] = "chưa rõ"
        row["record_sha256"] = common["digest"](row)
        records.append(row)
    return dict(prototype, records=records, question=rename(prototype["question"]),
                case_id=f"DEV-COAT-{profile}-{int(compound)}")


class ReferenceCellTests(unittest.TestCase):
    def test_catalog_and_customer(self):
        for profile in profiles:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = common["engine"].advise(req)
                    self.assertEqual(out, common["engine"].advise(dict(req, records=req["records"][::-1])))
                    ready = profile == "ready"
                    attrs = compound and profile != "denied"
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    reply = out["customer_reply"]
                    for word, expected in (("769 mL", ready), ("xanh ngọc", attrs), ("63 g", attrs)):
                        self.assertEqual(word in reply, expected)
                    self.assertNotIn("0,778", reply)
                    if ready or profile == "denied":
                        continue
                    task, = out["next_actions"]
                    text, resume = task["action"], task["resume_condition"]
                    self.assertEqual(task["role"], "catalog_owner")
                    for word in ("EK", "phiếu đo bổ sung", "NF", "AH", "15 tháng 7", "BT ngày 8 tháng 7"):
                        self.assertIn(word, text)
                    if profile in ("reference", "retired_plan", "retired_reference"):
                        for word in ("LS · Phiếu đo LS · K8 · trang 7 dòng 3", "0,778 L", "vạch cấp", "CM-315"):
                            self.assertIn(word, text)
                        self.assertEqual("đã bị thay thế" in text, profile.startswith("retired"))
                        if profile == "retired_plan":
                            self.assertIn("chưa có dòng ký", text)
                            self.assertIn("vạch tràn", text)
                        else:
                            self.assertIn("Biểu mẫu tham khảo", text)
                            self.assertIn("chưa chứng minh", text)
                        self.assertNotIn("LS", resume)
                    elif profile == "no_locator":
                        for term in ("LS bản K8 thiếu vị trí nguồn", "Ô 0,778 L chỉ để tham khảo, chưa dùng để so với NF",
                                     "Chỉ tra vị trí và dòng ký trên LS nếu EK dẫn đến LS hoặc Catalog cần dùng LS"):
                            self.assertIn(term, text)
                        self.assertNotIn("LS", resume)
                    elif profile in ("other_sku", "other_setup", "other_metric"):
                        self.assertNotIn("Phiếu đo LS", text)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, c) for p in profiles for c in (False, True)], ensure_ascii=False))
    else:
        unittest.main()
