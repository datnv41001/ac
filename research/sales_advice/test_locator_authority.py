"""DEV for a missing signed locator combined with a source restriction."""
from pathlib import Path
import runpy
import unittest

prior = runpy.run_path(str(Path(__file__).with_name("test_index_clearance.py")))
advise, edit = prior["advise"], prior["edit"]
PROFILES = ("ready", "expired", "direct_stop", "linked_grant", "pending_title", "two_values",
            "unit_error", "replacement_grant", "both_linked", "incomplete_order", "equal", "no_policy")


def fixture(profile, compound):
    base_profile = {"replacement_grant": "linked_grant", "both_linked": "pending_title",
                    "incomplete_order": "direct_stop", "equal": "two_values"}.get(profile, profile)
    req = prior["fixture"](base_profile, compound)
    # Vary the product, citations and magnitudes together, retaining the signed schema.
    words = {"TD-78": "RF-92", "Bình chia dịch phủ": "Bình định lượng men", "SL-34": "LP-52",
             "FK": "DR", "AE": "VS", "WX": "BM", "NZ": "JQ", "HX": "TH", "P7": "C4",
             "0,674": "0,527", "693": "548", "trang 8": "trang 3"}
    def rename(value):
        if isinstance(value, str):
            for before, after in words.items():
                value = value.replace(before, after)
        return value
    req["question"] = rename(req["question"])
    rows = []
    for row in req["records"]:
        fields = {k: rename(v) for k,v in row.items() if k != "record_sha256"}
        if profile == "both_linked" and fields["source_id"] == "TH":
            fields["document"] = "Phiếu TH theo JQ"
        if profile == "incomplete_order" and fields["source_id"] == "BM":
            fields["locator"] = "chưa ghi"
        if profile == "equal" and fields["source_id"] == "VS":
            fields.update(raw_value="527", excerpt=fields["excerpt"].replace("548", "527"))
        rows.append(edit(row, **fields))
        if profile == "replacement_grant" and fields["source_id"] == "TH":
            rows.append(edit(rows[-1], source_id="ZA", document="Phiếu ZA", locator="mục 9 ô ZA"))
    return dict(req, records=rows, case_id=f"DEV-GLAZEMETER-{profile}-{int(compound)}")


class LocatorAuthorityTests(unittest.TestCase):
    def test_qualified_recovery_routes(self):
        expectations = {
            "direct_stop": ("BM", "loại DR", "độc lập", "TH"),
            "linked_grant": ("0,527 L", "vị trí", "TH", "độc lập với JQ", "quyền thay thế"),
            "pending_title": ("0,527 L", "vị trí", "phụ thuộc JQ", "thay thế", "TH"),
            "two_values": ("0,527 L", "548 mL", "lệch 21 mL", "đối soát một lần", "VS", "TH"),
            "unit_error": ("cột ghi g", "0,527 L", "vị trí", "xác thực", "TH")}
        for profile, terms in expectations.items():
            with self.subTest(profile=profile):
                out = advise(fixture(profile, True))
                self.assertEqual(out["decision"], "PARTIAL")
                self.assertNotRegex(out["customer_reply"], "527|548")
                task, = out["next_actions"]
                for text in (task["action"], task["resume_condition"]):
                    for term in terms:
                        self.assertIn(term, text)
                    self.assertEqual(text.count("đối soát một lần"), int(profile=="two_values"))

    def test_authority_and_policy_controls(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                case = fixture(profile, True)
                out = advise(case)
                self.assertEqual(out, advise(dict(case,records=case["records"][::-1])))
                if profile in ("ready", "equal"):
                    self.assertIn("527 mL", out["customer_reply"])
                else:
                    self.assertNotRegex(out["customer_reply"], "527|548")
                if profile == "replacement_grant":
                    for action in out["next_actions"]:
                        self.assertIn("ZA", action["resume_condition"])
                if profile == "both_linked":
                    text = out["next_actions"][0]["resume_condition"]
                    self.assertIn("phụ thuộc JQ", text)
                    self.assertIn("quyền thay thế", text)
                if profile == "equal":
                    self.assertNotIn("đối soát một lần", out["next_actions"][0]["action"])
                if profile == "no_policy":
                    self.assertFalse(out["claims"])


if __name__ == "__main__":
    unittest.main()
