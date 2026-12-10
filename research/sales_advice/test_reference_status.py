"""DEV controls for unlocated reference cells with incompatible units or retired revisions."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_reference_locator.py")))
common = parent["common"]
profiles = {
    "grams": "mass_cell", "kilograms": "mass_cell", "retired": "old_cell", "retired_mass": "old_cell",
    "retired_other_sku": "old_cell", "retired_other_setup": "old_cell", "volume": "unlocated",
    "located": "located", "difference": "conflict", "same": "equivalent", "ready": "permitted", "denied": "no_policy",
}
terms = {"PR-462": "TM-845", "Bình chia dầu phủ vải": "Bình chia dầu dưỡng da",
         "JM": "FD", "RF": "MK", "CW": "YX", "PK": "LV", "ZM": "SL", "VB-325": "RN-418",
         "R9": "J3", "0,639": "0,817", "627": "805", "xám bạc": "đỏ gạch", "64 g": "69 g",
         "tháng 9": "tháng 2", "15/9": "15/2", "16/9": "16/2"}
tokens = re.compile("|".join(map(re.escape, terms)))


def fixture(profile, compound):
    prototype = parent["fixture"](profiles[profile], compound)
    def rename(text):
        return tokens.sub(lambda match: terms[match[0]], text)
    records = []
    for source in prototype["records"]:
        row = {k: rename(v) for k, v in source.items() if k != "record_sha256"}
        if row["source_id"] == "CD":
            row["raw_value"] = "69"
        if row["source_id"] == "FD":
            if profile == "kilograms":
                row.update(raw_unit="kg", raw_value="0,001")
            elif profile == "retired_mass":
                row["raw_unit"] = "g"
            elif profile == "retired_other_sku":
                row["sku"] = "TM-846"
            elif profile == "retired_other_setup":
                row["scope"] = row["scope"].replace("nấc trên", "nấc giữa")
        row["record_sha256"] = common["digest"](row)
        records.append(row)
    return dict(prototype, records=records, question=rename(prototype["question"]),
                case_id=f"DEV-BALM-{profile}-{int(compound)}")


class ReferenceStatusTests(unittest.TestCase):
    def test_ticket_and_customer(self):
        for profile in profiles:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    result = common["engine"].advise(req)
                    self.assertEqual(result, common["engine"].advise(dict(req, records=req["records"][::-1])))
                    ready = profile == "ready"
                    attrs = compound and profile != "denied"
                    self.assertEqual(result["decision"], "ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    reply = result["customer_reply"]
                    for term, expected in (("805 mL", ready), ("đỏ gạch", attrs), ("69 g", attrs)):
                        self.assertEqual(term in reply, expected)
                    for value in ("0,817", "0,001"):
                        self.assertNotIn(value, reply)
                    if ready or profile == "denied":
                        continue
                    task, = result["next_actions"]
                    action = task["action"]
                    self.assertIn("quyền LV", action)
                    self.assertIn("SL ngày 8 tháng 2", task["resume_condition"])
                    if profile in ("grams", "kilograms", "retired", "retired_mass"):
                        for term in ("FD bản J3", "thiếu vị trí", "tham khảo", "nếu YX dẫn đến FD"):
                            self.assertIn(term, action)
                        self.assertNotIn("FD", task["resume_condition"])
                        if profile != "retired":
                            self.assertIn("0,001 kg" if profile == "kilograms" else "0,817 g", action)
                            self.assertIn("khối lượng", action)
                            self.assertIn("so với MK", action)
                        if profile.startswith("retired"):
                            for term in ("đã bị thay thế", "Chỉ tìm bản hiện hành", "cần nguồn thay"):
                                self.assertIn(term, action)
                            self.assertNotIn("dòng dung tích đã ký trên FD", action)
                        else:
                            self.assertIn("vị trí và dòng dung tích đã ký trên FD", action)
                            self.assertIn("Catalog cần dùng FD", action)
                    elif profile in ("retired_other_sku", "retired_other_setup"):
                        self.assertNotIn("FD", action)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, c) for p in profiles for c in (False, True)], ensure_ascii=False))
    else:
        unittest.main()
