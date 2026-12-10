"""Two independent prerequisites to report a volume; include single-prerequisite controls."""
from pathlib import Path
import runpy
import unittest

base = runpy.run_path(str(Path(__file__).with_name("test_basis_routing.py")))
PROFILES = ("both_depend", "renamed_pair", "other_linked", "permit_linked", "replacement", "other_ready", "no_policy")


def fixture(profile, compound):
    original = base["fixture"]("both_depend" if profile == "renamed_pair" else profile, compound)
    names = {"AX-83": "JG-69", "Bình chia men lót": "Bình chia màu phủ", "RT-82": "PL-24",
             "NX": "MB", "LF": "SR", "UA": "TP", "CX": "DH", "15/9": "18/9",
             "793": "653", "811": "671"}
    if profile == "renamed_pair":
        names.update(LF="VK", UA="GN")

    def rename(value):
        if isinstance(value, str):
            for old, new in names.items():
                value = value.replace(old, new)
        return value

    records = [base["edit"](row, **{key: rename(val) for key, val in row.items() if key != "record_sha256"})
               for row in original["records"]]
    return dict(original, case_id=f"DEV-COATING-{profile}-{int(compound)}",
                records=records, question=rename(original["question"]))


class DualClearanceTests(unittest.TestCase):
    def test_customer_requires_both_independent_documents_even_when_replaced(self):
        for profile, measurement, permit in (("both_depend", "SR", "TP"), ("renamed_pair", "VK", "GN")):
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    result = base["advise"](req)
                    self.assertEqual(result, base["advise"](dict(req, records=req["records"][::-1])))
                    self.assertEqual(result["decision"], "PARTIAL" if compound else "HOLD")
                    reply = result["customer_reply"]
                    self.assertIn("xác nhận đủ hai điều kiện", reply)
                    self.assertIn(f"Dòng đo ({measurement} hoặc phiếu đo thay thế) phải độc lập với MB.", reply)
                    self.assertIn(f"Quyền báo số ({permit} hoặc văn bản thay thế) cũng phải độc lập với MB", reply)
                    self.assertIn("ngày 18 tháng 9 sau lệnh DH ngày 3 tháng 9", reply)
                    self.assertNotIn("653", reply)
                    for term in ("xanh rêu khi đã bóc màng", "29 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in reply, compound)

    def test_independent_options_and_scope(self):
        for profile in ("other_linked", "permit_linked", "replacement", "other_ready", "no_policy"):
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    result = base["advise"](fixture(profile, compound))
                    self.assertNotIn("xác nhận đủ hai điều kiện", result["customer_reply"])
                    measured = [claim for claim in result["claims"] if claim["calculation"]]
                    if profile in ("replacement", "other_ready"):
                        claim, = measured
                        value, grant = ("653", "TZ") if profile == "replacement" else ("671", "TP")
                        self.assertEqual(set(claim["source_ids"]), {"SR", grant})
                        self.assertEqual(claim["calculation"]["result"], value)
                    else:
                        self.assertFalse(measured)
                        self.assertEqual(result["decision"], "PARTIAL" if compound and profile != "no_policy" else "HOLD")


if __name__ == "__main__":
    unittest.main()
