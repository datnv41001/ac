"""DEV controls for independent measurements, incomplete citations and scoped permits."""
from pathlib import Path
import runpy
import unittest

previous = runpy.run_path(str(Path(__file__).with_name("test_independent_row.py")))
advise, edit = previous["advise"], previous["edit"]
PROFILES = ("equal_linked", "other_linked", "permit_linked", "missing_both_positions",
            "permit_expired", "wrong_mark", "equal", "other_ready", "unequal", "no_policy",
            "both_depend", "replacement", "different_values_linked", "alternative_lot")


def fixture(profile, compound):
    base = {"both_depend":"other_linked", "replacement":"permit_linked",
            "different_values_linked":"equal_linked", "alternative_lot":"missing_both_positions"}
    req = previous["fixture"](base.get(profile,profile),compound)
    words = {"NQ-74":"AX-83","Bình chia nhũ":"Bình chia men lót","ET-64":"RT-82","MR":"NX",
             "DV":"LF","KP":"UA","RN":"HQ","JT":"CX","JL":"SZ","0,456":"0,793","456":"793",
             "468":"811","trang 7":"trang 4","R4":"K6","14/9":"15/9"}
    def rename(value):
        if isinstance(value,str):
            for old,new in words.items():
                value=value.replace(old,new)
        return value
    rows=[]
    for row in req["records"]:
        fields={k:rename(v) for k,v in row.items() if k!="record_sha256"}
        if profile=="both_depend" and fields["source_id"]=="UA":
            fields["document"]="Phiếu UA theo NX"
        if profile=="different_values_linked" and fields["source_id"]=="LF":
            fields.update(raw_value="811",excerpt=fields["excerpt"].replace("793 mL","811 mL"))
        if profile=="alternative_lot" and fields["source_id"]=="LF":
            fields["excerpt"]=fields["excerpt"].replace("RT-82","RT-83")
        rows.append(edit(row,**fields))
        if profile=="replacement" and fields["source_id"]=="UA":
            rows.append(edit(rows[-1],source_id="TZ",document="Sổ TZ",locator="mục 8 ô TZ"))
    return dict(req,question=rename(req["question"]),records=rows,case_id=f"DEV-PRIMER-{profile}-{int(compound)}")


class BasisRoutingTests(unittest.TestCase):
    def test_customer_and_ticket_route(self):
        routes = {
            "equal_linked":("LF theo NX", "xác thực dòng", "0,793 L", "UA"),
            "other_linked":("LF theo NX", "độc lập với NX", "trang 4 ô LF", "UA"),
            "missing_both_positions":("vị trí dòng", "793 mL", "LF", "Nếu viện lệnh", "UA"),
            "permit_linked":("UA theo NX", "độc lập với NX", "trang 4 ô LF", "quyền thay thế"),
            "permit_expired":("hết hiệu lực", "12 tháng 9", "trang 4 ô LF", "vạch nhũ"),
            "wrong_mark":("vạch xả", "trang 4 ô LF", "vạch nhũ", "CX ngày 3 tháng 9")}
        for profile,(public,*internal) in routes.items():
            with self.subTest(profile=profile):
                out=advise(fixture(profile,True))
                self.assertIn(public,out["customer_reply"])
                self.assertNotRegex(out["customer_reply"],"793|811")
                job,=out["next_actions"]
                for text in (job["action"],job["resume_condition"]):
                    for term in (*internal,"RT-82","ngày 15 tháng 9"):
                        self.assertIn(term,text)
                    if profile in ("permit_linked","permit_expired","wrong_mark"):
                        self.assertNotIn("vị trí dòng ký",text)

    def test_source_order_and_authority(self):
        for profile in PROFILES:
            for compound in (False,True):
                with self.subTest(profile=profile,compound=compound):
                    req=fixture(profile,compound)
                    out=advise(req)
                    self.assertEqual(out,advise(dict(req,records=req["records"][::-1])))
                    expected={"equal":("793","UA"),"other_ready":("811","UA"),"replacement":("793","TZ")}
                    calculated=[c for c in out["claims"] if c["calculation"]]
                    if profile in expected:
                        value,permit=expected[profile]
                        claim,=calculated
                        self.assertEqual(set(claim["source_ids"]),{"LF",permit})
                        self.assertEqual(claim["calculation"]["result"],value)
                    else:
                        self.assertFalse(calculated)
                        self.assertNotRegex(out["customer_reply"],"793|811")
                    if profile == "different_values_linked":
                        for text in (out["next_actions"][0]["action"],out["next_actions"][0]["resume_condition"]):
                            self.assertIn("18 mL",text)
                            self.assertEqual(text.count("đối soát một lần"),1)
                    for term in ("xanh rêu khi đã bóc màng","29 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in out["customer_reply"],compound and profile!="no_policy")


if __name__=="__main__":
    unittest.main()
