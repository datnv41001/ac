"""Public development cases for traceable Catalog work on a rejected measurement."""
from pathlib import Path
import re
import runpy
import unittest

dev = runpy.run_path(str(Path(__file__).with_name("test_signed_reading.py")))
advise, edit = dev["advise"], dev["edit"]
TARGETS = ("foreign_history", "future", "other_batch", "unsigned", "wrong_value", "wrong_setup",
           "missing_revision", "forwarded_copy", "revoked")
PROFILES = TARGETS + ("signed", "revoked_plus_current", "missing_permit", "two_defects",
                      "unparsed_notice", "foreign_archive_only", "extra_stop", "second_measure",
                      "equivalent_quote", "wrong_dimension")


def fixture(profile, compound=True):
    origin = {"revoked_plus_current":"revoked", "foreign_archive_only":"revoked", "missing_permit":"wrong_value",
              "two_defects":"other_batch", "unparsed_notice":"wrong_value", "second_measure":"wrong_value",
              "equivalent_quote":"signed", "wrong_dimension":"signed"}.get(profile, profile)
    req = dev["fixture"](origin, True, compound)
    # Word boundaries keep batch identifiers distinct from document IDs.
    words = {"LX-85":"XZ-36", "LX-58":"XZ-63", "KC-28":"MR-42", "KC-82":"MR-24",
             "KC":"UL", "PX":"PN", "DN":"TL", "599":"648", "589":"657", "585":"636",
             "Bộ dẫn nhựa":"Bộ chia hồ", "bộ dẫn nhựa":"bộ chia hồ", "ngày 17 tháng 8":"ngày 21 tháng 8",
             "ngày 18 tháng 8":"ngày 23 tháng 8"}
    pattern = re.compile(r"(?<![\w-])(?:"+"|".join(re.escape(k) for k in words)+r")(?![\w-])")
    def remap(text):
        return pattern.sub(lambda m: words[m[0]], text)
    req["case_id"] = f"DEV-MINUTE-{profile}-{int(compound)}"
    req["question"] = remap(req["question"])
    rows = {}
    for source in req["records"]:
        row = edit(source, **{k:remap(source[k]) for k in ("sku","source_id","scope","excerpt","raw_value","document","locator")})
        if row["source_id"]=="UL":
            row = edit(row, revision="ấn bản Q12" if origin!="missing_revision" else "chưa rõ",
                       locator="trang 9, mục 6")
        rows[row["source_id"]] = row
    minute = rows["UL"]
    if profile=="missing_permit":
        del rows["GP"]
    if profile=="two_defects":
        rows["UL"] = edit(minute, excerpt=minute["excerpt"].replace("đã đối soát", "chưa đối soát"))
    if profile=="unparsed_notice":
        rows["UL"] = edit(minute, excerpt=minute["excerpt"]+" Đình chỉ dùng số đo ở cả hai vạch.")
    if profile=="foreign_archive_only":
        rows["UL"] = edit(minute, sku="XZ-63")
    if profile in ("equivalent_quote","wrong_dimension"):
        unit_value = "0.648 L" if profile=="equivalent_quote" else "648 mét vuông"
        rows["UL"] = edit(minute, excerpt=minute["excerpt"].replace("648 mL",unit_value))
    if profile in ("revoked_plus_current", "second_measure"):
        rows["DS"] = edit(rows["TL"], source_id="DS", state="current")
    req["records"] = list(rows.values())
    return req


def assert_issue(test, profile, out, req):
    rows = req["records"]
    orig = req["case_id"].startswith("DEV-SETTLE-")
    minute = next(r for r in rows if r["source_id"]==("KC" if orig else "UL"))
    sid = minute["source_id"]
    history_id, other_sku = ("PX","LX-58") if orig else ("PN","XZ-63")
    asked, future = ("ngày 17 tháng 8","ngày 18 tháng 8") if orig else ("ngày 21 tháng 8","ngày 23 tháng 8")
    batch, other = ("KC-28","KC-82") if orig else ("MR-42","MR-24")
    quoted = "589" if orig else "657"
    terms = {
        "foreign_history": ((history_id, other_sku), (history_id, other_sku, minute["sku"])),
        "future": ((future, asked), (future, asked)),
        "other_batch": ((other, batch), (other, batch)),
        "unsigned": (("chưa", "ký"), ("đối soát", "ký", "phát hành")),
        "wrong_value": (("trích đoạn", "giá trị"), (minute["raw_value"]+" mL", quoted+" mL", "đính chính")),
        "wrong_setup": ((dev["SETUP"], "gỡ cốc khỏi ngàm ngoài"), (dev["SETUP"], "gỡ cốc khỏi ngàm ngoài")),
        "missing_revision": (("phiên bản",), ("phiên bản", "phát hành")),
        "forwarded_copy": (("chuyển tin",), ("chính thức", "vị trí")),
        "revoked": (("đã bị thay thế",), ("đã bị thay thế", "hiện hành")),
    }
    reply = out["customer_reply"]
    action, = out["next_actions"]
    test.assertEqual(action["role"], "catalog_owner")
    test.assertIn(" · ".join(minute[k] for k in ("source_id","document","revision","locator")), action["action"])
    test.assertIn(sid, reply)
    for line, words in ((reply,terms[profile][0]), (action["action"],terms[profile][1])):
        for word in words:
            test.assertIn(word, line)
    for number in (minute["raw_value"], quoted, "585" if orig else "636"):
        test.assertNotIn(number+" mL", reply)
    test.assertNotIn("đo lại", action["action"])
    test.assertNotIn("hoặc đo ", action["action"])


class SettlementTraceTests(unittest.TestCase):
    def test_all_four_question_forms_for_each_finding(self):
        for profile in TARGETS:
            for first in (False, True):
                for compound in (False, True):
                    with self.subTest(profile=profile, first=first, compound=compound):
                        req=dev["fixture"](profile,first,compound)
                        out=advise(req)
                        self.assertEqual(out["decision"], "PARTIAL" if compound else "HOLD")
                        assert_issue(self,profile,out,req)

    def test_new_evidence_and_independent_controls(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile,compound=compound):
                    req=fixture(profile,compound)
                    out=advise(req)
                    self.assertEqual(out,advise(dict(req,records=list(reversed(req["records"])))))
                    ready=profile in ("signed","revoked_plus_current","equivalent_quote")
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if compound else "HOLD")
                    reply=out["customer_reply"]
                    self.assertEqual("648 ml" in reply.casefold(),ready)
                    self.assertEqual(dev["COLOR"] in reply,compound)
                    self.assertEqual(dev["MASS"] in reply,compound)
                    if profile in TARGETS:
                        assert_issue(self,profile,out,req)
                    action=out["next_actions"][0]
                    if profile=="missing_permit":
                        self.assertIn("văn bản cho phép",action["action"])
                        self.assertIn("đính chính",action["resume_condition"])
                    if profile=="two_defects":
                        self.assertIn("MR-24",reply)
                        self.assertIn("chưa",reply)
                        for field in ("action","resume_condition"):
                            self.assertIn("ký phát hành cho đúng đợt MR-42",action[field])
                            self.assertNotIn("ký phát hành cho UL",action[field])
                    if profile in ("foreign_archive_only","revoked_plus_current"):
                        self.assertNotIn("UL ·",action["action"])
                    if profile=="unparsed_notice":
                        self.assertIn("cả hai vạch",reply)
                        self.assertIn("kết luận đo đã chỉnh sửa",reply)
                        self.assertIn("sau lệnh dừng trên UL ngày 21 tháng 8",reply)
                        self.assertNotIn("khi có phiếu cho phép dùng lại số đo",reply)
                        self.assertIn("sau lệnh dừng",action["resume_condition"])
                        self.assertNotIn("đã được xác nhận",action["action"])
                    if profile=="second_measure":
                        self.assertIn("UL",action["action"])
                        self.assertIn("648 mL [DS · Hồ sơ TL · V8 · phần 2, ô TL]",action["action"])
                        self.assertNotIn("Làm rõ phạm vi",action["action"])
                        self.assertNotIn("657 mL",reply)
                    if profile in ("equivalent_quote","wrong_dimension"):
                        self.assertNotIn("hai số khác nhau",reply)
                    if profile=="equivalent_quote":
                        self.assertEqual(action["role"],"sales")
                        claim = out["claims"][0]
                        self.assertEqual(claim["source_ids"],["UL","GP"])
                        self.assertEqual(claim["calculation"]["result"],"648")
                        self.assertIn("0.648 L",claim["text"])
                    if profile=="wrong_dimension":
                        self.assertIn("đơn vị mét vuông",reply)
                        for field in ("action","resume_condition"):
                            for term in ("648 mL","648 mét vuông","đính chính đã ký","đơn vị dung tích"):
                                self.assertIn(term,action[field])

    def test_equivalent_reading_still_needs_signed_current_scope_and_release(self):
        for profile in ("unsigned","future","other_batch","revoked","wrong_setup"):
            with self.subTest(profile=profile):
                req = fixture(profile, False)
                req["records"] = [
                    edit(r, excerpt=r["excerpt"].replace("648 mL", "0,648 L"))
                    if r["source_id"] == "UL" else r for r in req["records"]]
                self.assertEqual(advise(req)["decision"], "HOLD")
        req = fixture("equivalent_quote", False)
        req["records"] = [r for r in req["records"] if r["source_id"] != "GP"]
        self.assertEqual(advise(req)["decision"], "HOLD")


if __name__ == "__main__":
    unittest.main()
