"""Stand-alone return conditions for public DEV measurement disputes."""
from pathlib import Path
import runpy
import unittest

dev = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
advise, edit = dev["engine"].advise, dev["edit"]


def fixture(profile="valid_and_unrelated", values=(("AB", "725", "mL"),), dated=True):
    req = dev["request"](1, profile, True)
    if not dated:
        req["question"] = req["question"].replace("tính đến ngày 13 tháng 6 của đợt NK-56, ", "")
        req["records"] = [r for r in req["records"] if r["source_id"] not in ("SX", "CM")]
    sheet = next(r for r in req["records"] if r["source_id"] == "MB")
    for sid, value, unit in values:
        req["records"].append(edit(sheet, source_id=sid, document="Phiếu cân đong " + sid,
                                   revision="r7", locator="mục 3", raw_value=value, raw_unit=unit,
                                   excerpt=sheet["excerpt"].replace("722 mL", value + " " + unit)))
    return req


class ResumeTests(unittest.TestCase):
    def check_condition(self, output, ids):
        action, = output["next_actions"]
        self.assertEqual(action["role"], "catalog_owner")
        condition = action["resume_condition"]
        for text in ("Sales chỉ được báo số", "sau khi Catalog", "đối soát", "phiếu đo",
                     "chốt giá trị được báo", "đơn vị", "revision", "vị trí", "nguồn",
                     "TH-92", "vạch pha loãng", "bản quai liền", dev["SETUP"], *ids):
            self.assertIn(text, condition)
        for excluded in ("ZZ", "722 mL", "725 mL"):
            self.assertNotIn(excluded, condition)
        return condition

    def test_two_disputed_sheets_and_request_scope(self):
        req = fixture()
        other = next(r for r in req["records"] if r["source_id"] == "AB")
        req["records"].append(edit(other, source_id="OT", excerpt=other["excerpt"].replace("pha loãng", "pha")))
        result = advise(req)
        condition = self.check_condition(result, ("AB", "MB"))
        for term in ("hai phiếu", "đợt NK-56", "ngày 13 tháng 6"):
            self.assertIn(term, condition)
        self.assertNotIn("OT", condition)
        self.assertEqual(result, advise(dict(req, records=req["records"][::-1])))

    def test_missing_permission_and_dispute_are_both_required(self):
        condition = self.check_condition(advise(fixture("no_right")), ("MB", "AB"))
        self.assertIn("văn bản cho phép", condition)
        self.assertIn("sau lệnh đình chỉ", condition)

    def test_three_distinct_sources(self):
        req = fixture(values=(("AB", "725", "mL"), ("GH", "724", "mL")))
        condition = self.check_condition(advise(req), ("AB", "MB", "GH"))
        self.assertNotIn("hai phiếu", condition)

    def test_without_dated_release(self):
        condition = self.check_condition(advise(fixture(dated=False)), ("MB", "AB"))
        self.assertNotIn("đợt", condition)

    def test_equivalent_units_do_not_create_a_dispute(self):
        result = advise(fixture(values=(("AB", "0.722", "L"),)))
        self.assertEqual(result["decision"], "ANSWER")
        self.assertEqual([a["role"] for a in result["next_actions"]], ["sales"])


if __name__ == "__main__":
    unittest.main()
