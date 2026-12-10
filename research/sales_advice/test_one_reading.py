"""Sales can resume with one verified measurement and a valid grant."""
import json
from pathlib import Path
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_traced_alternative.py")))
engine = parent["engine"]
profiles = {
    "draft_check": "alternate_unsigned", "outside_batch": "alternate_wrong_lot",
    "weighing": "alternate_wrong_unit", "draft_expired": "alternate_unsigned",
    "two_exclusions": "alternate_wrong_lot", "both_unlocated": "both_locators_missing",
    "dated_grant_expired": "expired_grant", "policy_gap": "bad_policy",
    "unapproved_policy": "alternate", "ready_check": "alternate",
    "two_signed_conflict": "two_traced_disagree", "ready_primary": "primary_only",
}


def fixture(profile, form):
    data = parent["fixture"](profiles[profile], form)
    if profile=="draft_expired":
        expired = parent["fixture"]("expired_grant", form)
        grant = next(r for r in expired["records"] if r["source_id"]=="UK")
        data["records"] = [grant if r["source_id"]=="UK" else r for r in data["records"]]
    raw = json.dumps(data, ensure_ascii=False)
    for old, new in (("QA-573","TP-681"), ("bình lấy mẫu siro","ca định lượng nhũ tương"),
                     ("HX-72","NT-38"), ("HX-73","NT-39"), ("vạch san mẫu","vạch chia mẻ"),
                     ("672","743"), ("679","758"), ("xám bạc","vàng nhạt"),
                     ("26/7","27/7")):
        raw = raw.replace(old,new)
    data = json.loads(raw)
    records = {r["source_id"]:r for r in data["records"]}
    if profile=="two_exclusions":
        other = dict(records["SK"],source_id="WF",raw_unit="g")
        other["excerpt"] = other["excerpt"].replace("NT-39","NT-38").replace(" L."," g.")
        records["WF"] = other
    if profile=="unapproved_policy":
        data["policy"]["authority"] = "UNCONFIRMED"
    for key,new in (("ML","RP"),("SK","AC"),("UK","HG")):
        records[key]["source_id"] = new
    records["ML"]["revision"]="D9"
    data["records"] = list(reversed(records.values()))
    for row in data["records"]:
        row["record_sha256"] = engine["canonical_hash"]({k:v for k,v in row.items() if k!="record_sha256"})
    data["case_id"] = f"DEV-EMULSION-{profile}-{form}"
    return data


class OneReading(unittest.TestCase):
    def test_choice_and_resumption(self):
        for profile in profiles:
            for form in (0,1):
                with self.subTest(profile=profile,form=form):
                    out = engine["advise"](fixture(profile,form))
                    ticket, = out["next_actions"]
                    reply = out["customer_reply"]
                    ready = profile in ("ready_check","ready_primary")
                    policy = profile in ("policy_gap","unapproved_policy")
                    self.assertEqual(out["decision"],"ANSWER" if ready else "PARTIAL" if form and not policy else "HOLD")
                    self.assertEqual("vàng nhạt" in reply,bool(form and not policy))
                    self.assertEqual("51 g" in reply,bool(form and not policy))
                    self.assertEqual("743 mL" in reply,ready)
                    if policy:
                        self.assertEqual(ticket["role"],"sales")
                        for word in ("chính sách","thẩm quyền","4 quy tắc"):
                            self.assertIn(word,ticket["action"])
                    if profile in ("draft_check","outside_batch","weighing","draft_expired","two_exclusions"):
                        self.assertEqual(ticket["role"],"catalog_owner")
                        for message in (reply,ticket["action"],ticket["resume_condition"]):
                            for word in ("vị trí","RP","D9","hoặc","đã ký","NT-38"):
                                self.assertIn(word,message)
                        for wrong in {"draft_check":["chưa ký"],"outside_batch":["NT-39"],
                                      "weighing":["kg"],"draft_expired":["chưa ký"],
                                      "two_exclusions":["NT-39","WF"]}[profile]:
                            self.assertIn(wrong,ticket["action"])
                        if profile=="draft_expired":
                            self.assertIn("27/7",ticket["resume_condition"])
                            self.assertNotIn("Giữ quyền",ticket["action"])
                        else:
                            self.assertIn("Giữ quyền HG",ticket["action"])
                        self.assertNotRegex(reply,r"\d\s*(?:mL|L)\b")
                    if profile=="two_signed_conflict":
                        self.assertIn("đối soát một lần",ticket["action"])
                    if ready:
                        self.assertEqual(ticket["role"],"sales")


if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in profiles for c in (0,1)],ensure_ascii=False))
    else:
        unittest.main()
