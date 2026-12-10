"""One dated clearance, independently signed readings, and incomplete source addresses."""
import json
from pathlib import Path
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_register_followup.py")))
engine = parent["engine"]
profiles = ("alternate", "unlocated_differs", "primary_only", "both_locators_missing",
            "alternate_unsigned", "alternate_wrong_lot", "alternate_superseded",
            "alternate_wrong_unit", "expired_grant", "batch_stop", "two_traced_disagree",
            "only_unlocated", "different_document_order", "bad_policy")


def fixture(profile, compound):
    template = {"expired_grant": "expired_and_dispute", "batch_stop": "stopped_lot"}.get(profile, "ready")
    raw = json.dumps(parent["fixture"](template, compound), ensure_ascii=False)
    for old, new in (("ZY-482","QA-573"),("bình định lượng men","bình lấy mẫu siro"),("KX-91","HX-72"),
                     ("826","672"), ("835","679"), ("vạch rót khuôn","vạch san mẫu"),
                     ("xanh rêu","xám bạc"), ("23/5","26/7"), ("22/5","25/7"),
                     ("15/5","17/7"), ("8/5","9/7"), ("3/5","4/7")):
        raw = raw.replace(old,new)
    data = json.loads(raw)
    rows = {r["source_id"]:r for r in data["records"]}
    primary, alt = rows["ML"], rows["SK"]
    primary["locator"] = "chưa xác định"
    alt.update(document="Sổ đo thể tích", revision="Q8", locator="trang 9, dòng 4")
    if profile in ("unlocated_differs","two_traced_disagree"):
        primary.update(raw_value="679", excerpt=primary["excerpt"].replace("672 mL","679 mL"))
    if profile in ("primary_only","two_traced_disagree"):
        primary["locator"] = "trang 1, dòng 8"
    if profile in ("both_locators_missing","primary_only"):
        alt["locator"] = "chưa rõ"
    if profile == "alternate_unsigned":
        alt["excerpt"] = alt["excerpt"].replace("đã ký","chưa ký")
    if profile == "alternate_wrong_lot":
        alt["excerpt"] = alt["excerpt"].replace("HX-72","HX-73")
    if profile == "alternate_superseded":
        alt["state"] = "superseded"
    if profile == "alternate_wrong_unit":
        alt.update(raw_unit="kg", excerpt=alt["excerpt"].replace(" L."," kg."))
    if profile == "expired_grant":
        alt.update(raw_value="0,672", excerpt=alt["excerpt"].replace("0,679 L","0,672 L"))
    if profile == "only_unlocated":
        data["records"].remove(alt)
    if profile == "different_document_order":
        data["records"] = data["records"][2:] + data["records"][:2]
        alt["source_id"] = "KT"
    if profile == "bad_policy":
        data["policy"]["rules"].pop()
    for r in data["records"]:
        r["record_sha256"] = engine["canonical_hash"]({k:v for k,v in r.items() if k!="record_sha256"})
    data["case_id"] = f"DEV-SYRUP-{profile}-{compound}"
    return data


class TracedAlternative(unittest.TestCase):
    def test_one_current_line_and_authority(self):
        for profile in profiles:
            for form in (0,1):
                with self.subTest(profile=profile,compound=form):
                    data = fixture(profile, form)
                    result = engine["advise"](data)
                    ready = profile in {"alternate","unlocated_differs","primary_only","different_document_order"}
                    decision = "ANSWER" if ready else "PARTIAL" if form and profile!="bad_policy" else "HOLD"
                    self.assertEqual(result["decision"],decision)
                    reply = result["customer_reply"]
                    self.assertEqual("672 mL" in reply,ready)
                    self.assertEqual("xám bạc" in reply,bool(form and profile!="bad_policy"))
                    self.assertEqual("51 g" in reply,bool(form and profile!="bad_policy"))
                    if not ready:
                        self.assertNotRegex(reply,r"\d\s*(?:mL|L)\b")
                        if profile in {"expired_grant","batch_stop"}:
                            task, = result["next_actions"]
                            self.assertIn("26/7",task["resume_condition"])
                            self.assertNotIn("ML",task["action"])
                        if profile=="two_traced_disagree":
                            self.assertIn("đối soát một lần",result["next_actions"][0]["action"])
                        continue
                    ticket, = result["next_actions"]
                    self.assertEqual(ticket["role"],"sales")
                    self.assertFalse(result["missing"])
                    claim, = (c for c in result["claims"] if c["kind"]=="derived")
                    selected = "ML" if profile=="primary_only" else "KT" if profile=="different_document_order" else "SK"
                    excluded = "SK" if selected=="ML" else "ML"
                    self.assertIn(selected,claim["source_ids"])
                    self.assertIn("UK",claim["source_ids"])
                    self.assertNotIn(excluded,claim["source_ids"])
                    self.assertNotIn(excluded,ticket["action"])
                    self.assertEqual([p["source_id"] for p in claim["calculation"]["operands"]],[selected])
                    self.assertIn("trang 1, dòng 8" if selected=="ML" else "trang 9, dòng 4",reply)

if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in profiles for c in (0,1)],ensure_ascii=False))
    else:
        unittest.main()
