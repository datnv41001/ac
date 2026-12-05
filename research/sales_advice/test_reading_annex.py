"""Synthetic DEV for linked form annexes, lot seals and incomplete permits."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
PROFILES = ("paired", "split", "reverse", "equal", "annex_only", "opaque", "locator",
            "revision", "both_missing", "other_permit", "wrong_day", "replacement",
            "clean", "third", "denied")

def fixture(profile, compound):
    product, variant, sku = "Bình chia mực lụa", "bản tay ngắn", "PR-56"
    setup, lot, mark = "gài khóa ở rãnh giữa", "MG-28", "chia mực"

    def row(sid, field, val, unit, quote, part=setup):
        rec = base["row"](sid,field,val,unit,sku=sku,scope=f"{product}, {variant}, {part}")
        return edit(rec,document=f"Sổ {sid}",revision="K7",locator=f"trang 5 ô {sid}",excerpt=quote)

    def signed(sid, metric, val, unit, note=""):
        txt = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 5 cho {product} {variant}, đợt {lot}. "
               f"Khi {setup}, {metric} đến vạch {mark} được chốt là {val} {unit}.")
        return row(sid,metric,val,unit,txt+note)

    def permit(sid, start):
        return row(sid,"quyền dùng lại số đo","cho phép dùng lại số đo","",
                   f"Từ ngày {start} tháng 5 đến hết ngày 25 tháng 5, cho đợt {lot}, cho phép dùng lại số đo "
                   f"ở vạch {mark} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")

    first = " Ngừng dùng kết luận UR cho tới khi có xác minh."
    second = " Ngừng dùng kết luận CA cho tới khi có xác minh."
    annex = " Cần kiểm tra phụ lục của biểu mẫu."
    seal = " Chờ xác minh niêm phong riêng của đợt hàng."
    notes = {"paired":first+seal+annex, "split":first+annex, "reverse":annex+seal+first,
             "equal":first+annex+seal, "annex_only":first+annex,
             "opaque":first+annex+" Điều khoản khác còn chờ xác nhận.", "clean":""}
    volume, mixed = "dung tích bình", "dung tích và khối lượng"
    rows = [signed("UR",volume,"678","mL"),
            edit(signed("NF",mixed,"531","mL",notes.get(profile,first+second)),raw_value="535"),
            edit(signed("BW",volume,"489","g"),raw_value="496",raw_unit="mL"),
            row("BD","hiệu lực số đo","đình chỉ sử dụng số đo","",
                f"Lệnh ngày 5 tháng 5: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
            row("VC","màu nắp","nâu hạt","","Nắp màu nâu hạt khi đã bóc màng.","nắp"),
            row("PJ","khối lượng đai","38","g","Đai nặng 38 g khi khô, đã gỡ móc.","đai")]
    if profile != "clean":
        rows.append(signed("CA",volume,"0,678" if profile=="equal" else "0,689","L"))
    if profile == "split":
        rows.append(signed("XB",mixed,"533","mL",seal))
    if profile == "third":
        rows.append(signed("KY",volume,"0,695","L"))
    p = permit("AL",16 if profile=="wrong_day" else 9)
    if profile in ("locator","revision","both_missing","other_permit","replacement"):
        fields = {}
        if profile != "revision":
            fields["locator"] = "chưa ghi"
        if profile in ("revision","both_missing"):
            fields["revision"] = "chưa ghi"
        p = edit(p,**fields)
    rows.append(p)
    if profile in ("other_permit","replacement"):
        rows.append(permit("FZ",17 if profile=="other_permit" else 8))
    q = f"{product} {variant} ({sku}), đợt {lot}, ngày 14/5. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        q += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](q,rows),case_id=f"DEV-SILKINK-{profile}-{int(compound)}")
    if profile == "denied":
        req["policy"] = dict(req["policy"],rules=[])
    return req


class ReadingAnnexTests(unittest.TestCase):
    def test_each_condition_follows_its_source(self):
        for profile in ("paired","split","reverse","equal","annex_only"):
            with self.subTest(profile=profile):
                out=advise(fixture(profile,False))
                t,=out["next_actions"]
                for text in (out["customer_reply"],t["action"],t["resume_condition"]):
                    self.assertIn("phụ lục",text)
                    self.assertIn("CA",text)
                    self.assertNotIn("BW",text)
                    if profile!="annex_only":
                        self.assertIn("niêm phong",text)
                        self.assertIn("MG-28",text)
                for text in (t["action"],t["resume_condition"]):
                    self.assertIn("dùng dòng CA với AL",text)
                    self.assertIn("NF · Sổ NF · K7 · trang 5 ô NF",text)
                    if profile=="split":
                        self.assertIn("XB · Sổ XB · K7 · trang 5 ô XB",text)
                    self.assertEqual(text.count("đối soát"),int(profile!="equal"))
                    if profile!="equal":
                        for word in ("UR đã được mở lại","cùng đủ điều kiện","lệch 11 mL","revision và vị trí"):
                            self.assertIn(word,text)
                    self.assertNotIn("531 mL",text)

    def test_permit_trace_once_per_field(self):
        for profile in ("locator","revision","both_missing","other_permit"):
            with self.subTest(profile=profile):
                out=advise(fixture(profile,True))
                t,=out["next_actions"]
                for text in (out["customer_reply"],t["action"],t["resume_condition"]):
                    if profile!="revision":
                        self.assertEqual(text.count("vị trí điều khoản mở lại"),1)
                    if profile in ("revision","both_missing"):
                        self.assertEqual(text.count("revision phát hành"),1)
                    else:
                        self.assertIn("K7",text)
                    for token in ("AL","ngày 9 tháng 5","ngày 14 tháng 5"):
                        self.assertIn(token,text)
                    if profile=="other_permit":
                        self.assertIn("17 tháng 5",text)

    def test_authority_order_and_partial_answers(self):
        for profile in PROFILES:
            for compound in (False,True):
                with self.subTest(profile=profile,compound=compound):
                    req=fixture(profile,compound)
                    out=advise(req)
                    self.assertEqual(out,advise(dict(req,records=list(reversed(req["records"])))))
                    calculated=[c for c in out["claims"] if c["calculation"]]
                    if profile in ("clean","third"):
                        self.assertEqual(out["decision"],"ANSWER")
                        claim,=calculated
                        key,val=("UR","678") if profile=="clean" else ("KY","695")
                        self.assertEqual(set(claim["source_ids"]),{key,"AL"})
                        self.assertEqual(claim["calculation"]["result"],val)
                    else:
                        self.assertFalse(calculated)
                        self.assertEqual(out["decision"],"PARTIAL" if compound and profile!="denied" else "HOLD")
                        self.assertNotRegex(out["customer_reply"],r"(?:678|689|695|0,689|0,678)\s*(?:mL|L)\b")
                    for term in ("nâu hạt khi đã bóc màng","38 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in out["customer_reply"],compound and profile!="denied")
                    if profile=="replacement":
                        self.assertIn("FZ",out["next_actions"][0]["resume_condition"])
                        self.assertNotIn("tra vị trí",out["next_actions"][0]["resume_condition"])

if __name__=="__main__":
    unittest.main()
