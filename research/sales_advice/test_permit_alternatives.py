"""Synthetic rinse-tank controls for disputed targets and per-document stop chronology."""
import json
from pathlib import Path
import runpy
import sys
import unittest

previous = runpy.run_path(str(Path(__file__).with_name("test_permit_day_order.py")))
common = previous["base"]
PROFILES = ("unrelated", "reading_named", "permit_named", "stop_named", "open_scope", "malformed", "no_locator",
            "reading_link", "permit_link", "competing_line", "wrong_scope", "expired", "two_orders",
            "old_substitute", "valid_substitute", "no_policy")


def fixture(profile, compound):
    template = {"two_orders": "two_stops", "old_substitute": "same_unknown", "valid_substitute": "same_unknown",
                "expired": "expired", "no_policy": "denied"}.get(profile, "wrong_target")
    req = previous["fixture"](template, compound)
    replacements = {"LK-284":"RP-356", "Bồn chia nước màu":"Bồn pha dung dịch", "VA-608":"CH-702",
                    "781":"654", "48 g":"52 g", "lam nhạt":"xanh rêu", "CP":"JG", "DX":"VT", "FG":"FL",
                    "MB":"NS", "TS":"KH", "DH":"BM", "NX":"RQ", "UY":"SW", "HM":"ZA"}
    def rename(s):
        for old,new in replacements.items():
            s=s.replace(old, new)
        return s
    rows=[]
    for rec in req["records"]:
        r={k:rename(v) for k,v in rec.items() if k!="record_sha256"}
        code=r["source_id"]
        if code=="ZA":
            r["raw_value"]="52"
        if code=="FL":
            r["raw_value"]={"reading_named":"rút NS","permit_named":"rút KH","stop_named":"rút BM",
                            "open_scope":"rút hết","malformed":"rút VT hoặc NS"}.get(profile,"rút VT")
            if profile=="no_locator":
                r["locator"]="chưa ghi"
            if profile=="wrong_scope":
                r["excerpt"]=r["excerpt"].replace("CH-702","CH-701")
        if profile=="reading_link" and code=="NS" or profile=="permit_link" and code=="KH":
            r["document"]+=" theo VT"
        rows.append(r)
        if code=="NS" and profile=="competing_line":
            rows.append(dict(r,source_id="VT",raw_value="662",document="Biên bản đo độc lập",excerpt=r["excerpt"].replace("654","662")))
        if code=="KH" and profile in ("old_substitute","valid_substitute"):
            signed="6" if profile=="old_substitute" else "11"
            rows.append(dict(r,source_id="AQ",document="Quyền bổ sung",revision="Q4",locator="trang 9, điều AQ",
                             excerpt=r["excerpt"].replace("ngày 8 tháng",f"ngày {signed} tháng")))
    for r in rows:
        r["record_sha256"]=common["digest"](r)
    return dict(req,case_id=f"DEV-RINSE-{profile}-{int(compound)}",question=rename(req["question"]),records=rows)


class PermitAlternativesTests(unittest.TestCase):
    def test_selected_document_and_what_sales_can_report(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile,compound=compound):
                    req=fixture(profile,compound)
                    out=common["engine"].advise(req)
                    self.assertEqual(out,common["engine"].advise(dict(req,records=req["records"][::-1])))
                    ready=profile in ("unrelated","valid_substitute","no_locator","wrong_scope","stop_named")
                    attrs=compound and profile!="no_policy"
                    self.assertEqual(out["decision"],"ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    reply=out["customer_reply"]
                    self.assertEqual("654 mL" in reply,ready)
                    self.assertEqual("xanh rêu" in reply,attrs)
                    self.assertEqual("52 g" in reply,attrs)
                    if ready:
                        claim,=[c for c in out["claims"] if c["calculation"]]
                        self.assertEqual(claim["source_ids"],["NS","AQ" if profile=="valid_substitute" else "KH"])
                    if profile=="two_orders":
                        ticket,=out["next_actions"]
                        existing,alternate=ticket["resume_condition"].split("hoặc xác thực")
                        self.assertIn("RQ",existing)
                        self.assertNotIn("BM",existing)
                        for code in ("RQ","BM"):
                            self.assertIn(code,alternate)
                    if profile=="old_substitute":
                        ticket,=out["next_actions"]
                        for term in ("AQ", "Q4", "trang 9, điều AQ","ngày 6 tháng 11","trước","ngày 8 tháng 11"):
                            self.assertIn(term,ticket["action"])


if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in PROFILES for c in (False,True)],ensure_ascii=False))
    else:
        unittest.main()
