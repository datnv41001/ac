"""Synthetic DEV for the provenance of an independently reportable measurement."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
PROFILES = ("equal", "unequal", "unknown_clause", "other_ready", "other_wrong_lot",
            "other_retired", "permit_expired", "permit_linked", "other_linked", "wrong_mark",
            "no_policy", "missing_both_positions", "equal_linked")


def fixture(profile, compound):
    product, variant, sku = "Bình chia nhũ", "bản tay cong", "NQ-74"
    setup, lot = "gài chốt ở nấc ngoài", "ET-64"
    direct = profile in ("unknown_clause", "other_ready", "other_wrong_lot", "other_retired",
                         "permit_linked", "other_linked", "missing_both_positions")
    def row(code, field, value, unit, excerpt, *, part=setup, locator=None, title=None):
        record = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {part}")
        return edit(record, document=title or f"Phiếu {code}", revision="R4",
                    locator=locator or f"trang 7 ô {code}", excerpt=excerpt)

    def signed(code, field, value, unit, lot, *, note="", **kwargs):
        return row(code, field, value, unit, f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 9 "
                   f"cho {product} {variant}, đợt {lot}. Khi {setup}, {field} đến vạch nhũ "
                   f"được chốt là {value} {unit}.{note}", **kwargs)

    pending = signed("MR", "dung tích bình", "0,456", "L", lot, locator="chưa ghi", title="Sổ MR (mục tra JL)")
    alt = signed("DV", "dung tích bình", "468" if profile in ("unequal", "other_ready") else "456", "mL",
                 "ET-65" if profile=="other_wrong_lot" else lot,
                 title="Phiếu DV theo MR" if profile in ("other_linked", "equal_linked") else "Phiếu DV")
    if profile in ("unknown_clause","other_retired"):
        alt = edit(alt, state="superseded")
    ban = signed("RN", "dung tích và khối lượng", "135", "mL", lot,
                 note=" Không được sử dụng kết luận " + ("MR" if direct else "JL") + ".",
                 locator="chưa ghi" if direct else None)
    if profile=="missing_both_positions":
        alt = edit(alt, locator="chưa ghi")
    stop = row("JT", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
               f"Lệnh ngày 3 tháng 9: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}.")
    mark = "xả" if profile=="wrong_mark" else "nhũ"
    end = 12 if profile=="permit_expired" else 21
    grant = row("KP", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                f"Từ ngày 6 tháng 9 đến hết ngày {end} tháng 9, cho đợt {lot}, cho phép dùng lại số đo ở vạch "
                f"{mark} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.",
                title="Phiếu KP theo MR" if profile=="permit_linked" else None)
    records = [pending,alt,ban,stop,grant,
               row("CN","màu nắp","xanh rêu","","Nắp màu xanh rêu khi đã bóc màng.",part="nắp"),
               row("KV","khối lượng đai","29","g","Đai nặng 29 g khi khô, đã gỡ móc.",part="đai")]
    q = f"{product} {variant} ({sku}), đợt {lot}, ngày 14/9. Khi {setup}, đến vạch nhũ là bao nhiêu mL?"
    if compound:
        q += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](q, records), case_id=f"DEV-EMULSION-{profile}-{int(compound)}")
    if profile=="no_policy":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class IndependentRowTests(unittest.TestCase):
    def test_ready_uses_only_independent_row_and_current_permission(self):
        for profile,value in (("equal","456"),("other_ready","468")):
            for form in (False,True):
                with self.subTest(profile=profile,compound=form):
                    out = advise(fixture(profile, form))
                    self.assertEqual(out["decision"], "ANSWER")
                    claim, = [c for c in out["claims"] if c["calculation"]]
                    self.assertEqual(set(claim["source_ids"]), {"DV","KP"})
                    self.assertEqual(claim["calculation"]["result"], value)
                    self.assertIn("ngày 14 tháng 9",out["customer_reply"])
                    task, = out["next_actions"]
                    self.assertEqual(task["role"], "sales")
                    for text in (task["action"],task["resume_condition"]):
                        for term in ("trang 7 ô DV","trang 7 ô KP"):
                            self.assertIn(term,text)
                        self.assertNotIn("Catalog",text)

    def test_order_locator_and_measurement_locator_are_separate(self):
        for form in (True,False):
            out = advise(fixture("unknown_clause",form))
            for term in ("RN","R4","vị trí điều khoản","KP đã đủ"):
                self.assertIn(term,out["customer_reply"])
            job, = out["next_actions"]
            for text in (job["action"],job["resume_condition"]):
                for term in ("vị trí điều khoản","RN","R4","MR","dòng độc lập","KP","dùng lại MR","vị trí dòng ký"):
                    self.assertIn(term,text)
                self.assertNotIn("chỉ thị còn lại",text)
            self.assertNotRegex(out["customer_reply"], "456|468")

    def test_other_controls_and_order_invariance(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                req = fixture(profile,True)
                out = advise(req)
                self.assertEqual(advise(dict(req,records=req["records"][::-1])),out)
                if profile not in ("equal","other_ready"):
                    self.assertNotRegex(out["customer_reply"], "456|468")
                    self.assertFalse(any(c["calculation"] for c in out["claims"]))
                for qualifier in ("xanh rêu khi đã bóc màng","29 g khi khô, đã gỡ móc"):
                    self.assertEqual(qualifier in out["customer_reply"],profile!="no_policy")


if __name__ == "__main__":
    unittest.main()
