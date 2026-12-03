"""Public DEV. Vary order dates, source identity, release scope and measurement independently."""
from pathlib import Path
import runpy
import unittest


dev = runpy.run_path(str(Path(__file__).with_name("test_signed_reading.py")))
advise, edit = dev["advise"], dev["edit"]
MARK, BATCH = dev["MARK"], dev["BATCH"]
STOP_DAY = "ngày 12 tháng 9"
DAY_AFTER = "ngày 13 tháng 9"
AS_OF = "ngày 15 tháng 9"
PROFILES = ("before", "same_day", "after", "wrong_mark", "wrong_batch", "future",
            "revoked", "no_grant", "missing_grant_locator", "missing_sheet_locator",
            "newer_stop", "newer_reopen", "measurement_conflict", "conflict_after", "other_setup")


def fixture(profile, compound=True):
    req = dev["fixture"]("extra_stop", True, compound)
    req["case_id"] = f"DEV-REOPEN-{profile}-{int(compound)}"
    req["question"] = req["question"].replace(dev["DAY"], AS_OF)
    rows = {r["source_id"]: r for r in req["records"]}
    old = rows["GP"]
    rows["GP"] = edit(old, excerpt=old["excerpt"].replace("ngày 6 tháng 8", "ngày 5 tháng 9"))
    signed = rows.pop("KC")
    rows["QS"] = edit(signed, source_id="QS", revision="B7", locator="trang 3, dòng 2",
                      raw_value="614", excerpt=signed["excerpt"].replace(dev["DAY"], STOP_DAY)
                      .replace("599 mL", "614 mL"))
    if profile not in ("before", "no_grant", "measurement_conflict"):
        day = {"same_day": STOP_DAY, "future": "ngày 16 tháng 9",
               "newer_reopen": AS_OF}.get(profile, DAY_AFTER)
        quote = old["excerpt"].replace("ngày 6 tháng 8", day)
        if profile == "wrong_batch":
            quote = quote.replace(BATCH, "KC-92")
        if profile == "wrong_mark":
            quote = quote.replace("vạch " + MARK, "vạch kiểm")
        scope = old["scope"]
        if profile == "other_setup":
            quote = quote.replace(dev["SETUP"], "gỡ cốc khỏi ngàm ngoài")
            scope = scope.replace(dev["SETUP"], "gỡ cốc khỏi ngàm ngoài")
        rows["VM"] = edit(old, source_id="VM", excerpt=quote, scope=scope, revision="M3",
                          locator="N/A" if profile == "missing_grant_locator" else "trang 7, ô 3",
                          state="superseded" if profile == "revoked" else "current")
    if profile == "no_grant":
        del rows["GP"]
    if profile == "missing_sheet_locator":
        rows["QS"] = edit(rows["QS"], locator="chưa xác định")
    if profile in ("newer_stop", "newer_reopen"):
        stop = rows["TB"]
        rows["ND"] = edit(stop, source_id="ND", excerpt=stop["excerpt"].replace("ngày 2 tháng 8", "ngày 14 tháng 9"))
    if profile in ("measurement_conflict", "conflict_after"):
        sheet = rows["PX"]
        rows["LK"] = edit(sheet, source_id="LK", state="current", raw_value="617",
                          excerpt=sheet["excerpt"].replace("585 mL", "617 mL"))
    req["records"] = list(rows.values())
    return req


class StopReopeningTests(unittest.TestCase):
    def check_gate_text(self, result, source, date, mark):
        action, = result["next_actions"]
        self.assertEqual(action["role"], "catalog_owner")
        for line in (result["customer_reply"], action["action"], action["resume_condition"]):
            for fragment in ("văn bản", "mở lại", "vạch " + mark, "sau lệnh", source, date):
                self.assertIn(fragment, line)
        self.assertIn("Sales chỉ", action["resume_condition"])
        self.assertNotIn("đã được xác nhận", action["action"])

    def test_public_four_regressions(self):
        for first in (False, True):
            for compound in (False, True):
                with self.subTest(first=first, compound=compound):
                    out = advise(dev["fixture"]("extra_stop", first, compound))
                    self.check_gate_text(out, "KC", dev["DAY"], MARK)
                    self.assertIn("ngày 6 tháng 8, trước lệnh", out["next_actions"][0]["action"])
                    self.assertNotIn("599", out["customer_reply"])

    def test_timeline_and_independent_fields(self):
        for profile in PROFILES:
            for compound in (True, False):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=req["records"][::-1])))
                    ready = profile in ("after", "newer_reopen")
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if compound else "HOLD")
                    reply = out["customer_reply"]
                    self.assertEqual("614 mL" in reply, ready)
                    self.assertNotIn("617 mL", reply)
                    self.assertEqual(dev["COLOR"] in reply, compound)
                    self.assertEqual(dev["MASS"] in reply, compound)
                    if ready:
                        claim, = (c for c in out["claims"] if "QS" in c["source_ids"])
                        self.assertEqual(set(claim["source_ids"]), {"QS", "VM"})
                    elif profile in ("conflict_after", "measurement_conflict"):
                        line = out["next_actions"][0]["resume_condition"]
                        for word in ("QS", "LK", "đơn vị", "revision", "vị trí"):
                            self.assertIn(word, line)
                        if profile == "measurement_conflict":
                            self.check_gate_text(out, "QS", STOP_DAY, MARK)
                    elif profile == "missing_sheet_locator":
                        self.assertIn("vị trí dòng kết luận", out["next_actions"][0]["resume_condition"])
                    elif profile == "newer_stop":
                        self.check_gate_text(out, "ND", "ngày 14 tháng 9", MARK)
                    else:
                        self.check_gate_text(out, "QS", STOP_DAY, MARK)


if __name__ == "__main__":
    unittest.main()
