"""DEV cases for conditional lookup of an unlocated reference-only volume cell."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_reference_cell.py")))
common = parent["common"]
profiles = {
    "unlocated": "no_locator", "alternate_wording": "no_locator", "other_sku": "no_locator",
    "other_setup": "no_locator", "mass_cell": "no_locator", "old_cell": "no_locator",
    "located": "reference", "conflict": "different", "equivalent": "equivalent",
    "permitted": "ready", "no_policy": "denied",
}
terms = {"HG-538": "PR-462", "Bình chia dầu phủ giấy": "Bình chia dầu phủ vải",
         "LS": "JM", "EK": "CW", "NF": "RF", "AH": "PK", "BT": "ZM", "CM-315": "VB-325",
         "K8": "R9", "trang 7 dòng 3": "trang 6 dòng 4", "769": "627", "0,778": "0,639",
         "xanh ngọc": "xám bạc", "63 g": "64 g", "tháng 7": "tháng 9", "15/7": "15/9", "16/7": "16/9"}
tokens = re.compile("|".join(map(re.escape, terms)))


def fixture(profile, compound):
    original = parent["fixture"](profiles[profile], compound)
    def rename(value):
        return tokens.sub(lambda match: terms[match[0]], value)
    records = []
    for source in original["records"]:
        row = {k: rename(v) for k, v in source.items() if k != "record_sha256"}
        if row["source_id"] == "CD":
            row["raw_value"] = "64"
        if row["source_id"] == "JM":
            if profile == "alternate_wording":
                row.update(locator="chưa xác định", excerpt="Tài liệu chỉ để tham khảo.")
            elif profile == "other_sku":
                row["sku"] = "PR-463"
            elif profile == "other_setup":
                row["scope"] = row["scope"].replace("nấc trên", "nấc giữa")
            elif profile == "mass_cell":
                row["raw_unit"] = "g"
            elif profile == "old_cell":
                row["state"] = "superseded"
        row["record_sha256"] = common["digest"](row)
        records.append(row)
    return dict(original, records=records, question=rename(original["question"]),
                case_id=f"DEV-FABRIC-{profile}-{int(compound)}")


class ReferenceLocatorTests(unittest.TestCase):
    def test_conditional_lookup(self):
        for profile in profiles:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = common["engine"].advise(req)
                    self.assertEqual(out, common["engine"].advise(dict(req, records=req["records"][::-1])))
                    reply = out["customer_reply"]
                    permitted = profile == "permitted"
                    attrs = compound and profile != "no_policy"
                    self.assertEqual(out["decision"], "ANSWER" if permitted else "PARTIAL" if attrs else "HOLD")
                    for term, expected in (("627 mL", permitted), ("xám bạc", attrs), ("64 g", attrs)):
                        self.assertEqual(term in reply, expected)
                    self.assertNotIn("0,639", reply)
                    if permitted or profile == "no_policy":
                        continue
                    task, = out["next_actions"]
                    action = task["action"]
                    self.assertEqual(task["role"], "catalog_owner")
                    self.assertIn("quyền PK", action)
                    self.assertIn("ZM ngày 8 tháng 9", task["resume_condition"])
                    condition = "Chỉ tra vị trí và dòng ký trên JM nếu CW dẫn đến JM hoặc Catalog cần dùng JM"
                    if profile in ("unlocated", "alternate_wording"):
                        for term in ("JM bản R9", "thiếu vị trí", "0,639 L", "tham khảo", "so với RF", condition):
                            self.assertIn(term, action)
                        self.assertEqual(action.count(condition), 1)
                        self.assertNotIn("JM", task["resume_condition"])
                    else:
                        self.assertNotIn(condition, action)
                    if profile == "mass_cell":
                        for term in ("JM bản R9 thiếu vị trí", "0,639 g", "khối lượng", "so với RF",
                                     "dòng dung tích đã ký trên JM nếu CW dẫn đến JM hoặc Catalog cần dùng JM"):
                            self.assertIn(term, action)
                    if profile == "old_cell":
                        for term in ("JM bản R9 đã bị thay thế", "thiếu vị trí", "0,639 L chỉ để tham khảo",
                                     "Chỉ tìm bản hiện hành nếu CW dẫn đến JM hoặc Catalog cần nguồn thay"):
                            self.assertIn(term, action)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, c) for p in profiles for c in (False, True)], ensure_ascii=False))
    else:
        unittest.main()
