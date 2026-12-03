"""Public DEV for a Catalog handoff after a dated measuring stop."""
from pathlib import Path
import runpy
import unittest

base = runpy.run_path(str(Path(__file__).with_name("test_stop_reopening.py")))
edit, advise = base["edit"], base["advise"]
PROFILES = ("retired", "setup", "locator", "revision", "both_missing", "complete", "alternative",
            "old_locator", "wrong_mark_locator", "wrong_batch_locator", "future_locator",
            "expired_locator", "new_stop_locator", "conflict_locator", "sheet_and_permit_locator",
            "foreign_sku", "foreign_variant", "two_incomplete")
SID, DOC, REV, LOC = "AX", "Giấy mở lại sau kiểm định", "R14", "trang 5, khoản 7"
SETUP, OTHER = "gài cốc ở ngàm ngoài", "gỡ cốc khỏi ngàm ngoài"
FIELD = "vị trí điều khoản mở lại"


def fixture(profile, compound=True):
    underlying = {"retired": "revoked", "setup": "other_setup", "conflict_locator": "conflict_after",
                  "wrong_mark_locator": "wrong_mark", "wrong_batch_locator": "wrong_batch",
                  "future_locator": "future", "new_stop_locator": "newer_stop",
                  "sheet_and_permit_locator": "missing_sheet_locator"}.get(profile, "after")
    req = base["fixture"](underlying, compound)
    # Change the product identity in both the brief and every cited field, keeping the signed records coherent.
    def rebrand(text):
        return text.replace("LX-85", "XN-47").replace("Bộ dẫn nhựa", "Bộ chia mẫu").replace("bộ dẫn nhựa", "bộ chia mẫu")

    req["question"] = rebrand(req["question"])
    req["case_id"] = f"DEV-PERMIT-{profile}-{int(compound)}"
    rows = {r["source_id"]: edit(r, sku="XN-47", scope=rebrand(r["scope"]), excerpt=rebrand(r["excerpt"]))
            for r in req["records"]}
    origin = rows.pop("VM")
    permit = edit(origin, source_id=SID, document=DOC, revision=REV, locator=LOC)
    if profile in ("locator", "both_missing", "alternative", "old_locator", "wrong_mark_locator",
                   "wrong_batch_locator", "future_locator", "expired_locator", "new_stop_locator",
                   "conflict_locator", "sheet_and_permit_locator", "two_incomplete"):
        permit = edit(permit, locator="chưa xác định")
    if profile in ("revision", "both_missing"):
        permit = edit(permit, revision="TBD")
    if profile == "alternative":
        rows["OK"] = edit(permit, source_id="OK", locator="trang 8, khoản 4")
    if profile == "two_incomplete":
        rows["OB"] = edit(permit, source_id="OB", revision="TBD")
    if profile == "old_locator":
        permit = edit(permit, excerpt=permit["excerpt"].replace(base["DAY_AFTER"], "ngày 8 tháng 9"))
    if profile == "expired_locator":
        permit = edit(permit, excerpt=permit["excerpt"].replace(base["DAY_AFTER"], base["DAY_AFTER"]+" đến hết ngày 14 tháng 9"))
    if profile in ("foreign_sku", "foreign_variant"):
        permit = edit(permit, state="superseded", **({"sku":"YY-47"} if profile=="foreign_sku" else
                      {"scope":permit["scope"].replace("bản mép cong", "bản mép thẳng")}))
    rows[SID] = permit
    req["records"] = list(rows.values())
    return req


class PermitTraceTests(unittest.TestCase):
    def test_six_reviewed_cases(self):
        for profile in ("revoked", "other_setup", "missing_grant_locator"):
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    out = advise(base["fixture"](profile, compound))
                    action, = out["next_actions"]
                    self.assertEqual(out["decision"], "PARTIAL" if compound else "HOLD")
                    self.assertNotIn("614", out["customer_reply"])
                    if profile == "missing_grant_locator":
                        for line in (out["customer_reply"], action["action"], action["resume_condition"]):
                            for item in (FIELD, "VM", "M3", "vạch kiểm sâu", "sau lệnh QS"):
                                self.assertIn(item, line)
                            self.assertNotIn("thiếu revision", line)
                        self.assertIn("đối chiếu", action["resume_condition"])
                    else:
                        for item in ("VM · Hồ sơ GP · M3 · trang 7, ô 3",
                                     *(("đã bị thay thế",) if profile=="revoked" else (SETUP, OTHER))):
                            self.assertIn(item, action["action"])
                        self.assertNotIn("VM", out["customer_reply"])

    def test_development_controls(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=req["records"][::-1])))
                    ready = profile in ("complete", "alternative")
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if compound else "HOLD")
                    reply, action = out["customer_reply"], out["next_actions"][0]
                    self.assertEqual("614 mL" in reply, ready)
                    for part in (base["dev"]["COLOR"], base["dev"]["MASS"]):
                        self.assertEqual(part in reply, compound)
                    if ready:
                        claim, = (c for c in out["claims"] if "QS" in c["source_ids"])
                        self.assertEqual(set(claim["source_ids"]), {"QS", "OK" if profile=="alternative" else SID})
                        continue
                    self.assertEqual(action["role"], "catalog_owner")
                    fields = (reply, action["action"], action["resume_condition"])
                    if profile in ("locator", "conflict_locator", "sheet_and_permit_locator", "two_incomplete", "both_missing"):
                        for line in fields:
                            self.assertIn(FIELD, line)
                            self.assertIn(SID, line)
                            if profile != "both_missing":
                                self.assertIn(REV, line)
                                self.assertNotIn("thiếu revision", line.partition(" Hồ sơ: ")[0])
                        if profile == "conflict_locator":
                            self.assertIn("LK", action["resume_condition"])
                            self.assertIn("QS", action["resume_condition"])
                        if profile == "sheet_and_permit_locator":
                            self.assertIn("vị trí dòng kết luận", action["resume_condition"])
                    if profile in ("revision", "both_missing"):
                        for line in fields:
                            self.assertIn("revision", line)
                            if profile == "revision":
                                self.assertNotIn(FIELD, line)
                    if profile in ("retired", "setup"):
                        for part in (SID, DOC, REV, LOC, *(("đã bị thay thế",) if profile=="retired" else (SETUP, OTHER))):
                            self.assertIn(part, action["action"])
                    if profile in ("foreign_sku", "foreign_variant"):
                        self.assertNotIn(SID, action["action"])
                    if profile in ("old_locator", "wrong_mark_locator", "wrong_batch_locator", "future_locator",
                                   "expired_locator", "new_stop_locator"):
                        for line in fields:
                            self.assertNotIn(FIELD, line)


if __name__ == "__main__":
    unittest.main()
