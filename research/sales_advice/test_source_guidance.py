"""Synthetic DEV cases for a pending instruction and an unlisted prohibited source."""
from pathlib import Path
import runpy
import unittest


common = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = common["common"], common["edit"]
advise = base["engine"].advise
PROFILES = ("instruction", "instruction_first", "other_owner", "instruction_no_grant", "absent",
            "equivalent", "missing_grant", "expired_grant", "linked_reading", "linked_permit",
            "similar_code", "untraced_order", "retired_order", "denied")


def fixture(profile, compound):
    product, sku, variant = "Bình chia nước men", "QH-76", "bản quai ngắn"
    setup, lot, mark = "gài vòng ở nấc giữa", "TK-59", "chia men"

    def row(code, field, value, unit, quote, part=setup):
        record = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {part}")
        return edit(record, document="Phiếu "+code, revision="N7", locator="trang 6 ô "+code, excerpt=quote)

    def signed(code, field, value, unit, notes=""):
        return row(code, field, value, unit,
                   f"Catalog đã đối soát và ký phát hành kết luận ngày 3 tháng 8 cho {product} {variant}, đợt {lot}. "
                   f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + notes)

    ban = " Không được dùng phiếu TY."
    guidance = " Đang chờ hướng dẫn riêng của trưởng ca."
    if profile == "other_owner":
        guidance = " Chờ hướng dẫn của bộ phận kỹ thuật."
    if profile in ("instruction", "instruction_no_grant", "other_owner"):
        instructions = ban + guidance
    elif profile == "instruction_first":
        instructions = guidance + ban
    else:
        instructions = " Không được sử dụng kết luận WQ."
    note = signed("BS", "dung tích và khối lượng", "465", "mL", instructions)
    if profile == "retired_order":
        note = edit(note, state="superseded")
    if profile == "untraced_order":
        note = edit(note, revision="chưa ghi")
    same = profile in ("equivalent", "linked_reading", "linked_permit", "similar_code", "retired_order")
    first = signed("JD", "dung tích bình", "634", "mL")
    second = signed("TY", "dung tích bình", "0,634" if same else "0,651", "L")
    if profile in ("linked_reading","similar_code"):
        first = edit(first, document="Phiếu JD theo "+("WQ" if profile=="linked_reading" else "WQ-2"))
    end = 15 if profile == "expired_grant" else 26
    grant = row("EM", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                f"Từ ngày 10 tháng 8 đến hết ngày {end} tháng 8, cho đợt {lot}, cho phép dùng lại số đo "
                f"ở vạch {mark} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")
    if profile == "linked_permit":
        grant = edit(grant, document="Phiếu EM theo WQ")
    docs = [first, second, note,
            row("GL", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                f"Lệnh ngày 6 tháng 8: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
            row("CS", "màu nắp", "đỏ gạch", "", "Nắp màu đỏ gạch khi đã bóc màng.", "nắp"),
            row("HX", "khối lượng đai", "32", "g", "Đai nặng 32 g khi khô, đã gỡ móc.", "đai")]
    if profile not in ("instruction_no_grant", "missing_grant"):
        docs.append(grant)
    q = f"{product} {variant} ({sku}), đợt {lot}, ngày 19/8. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        q += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](q, docs), case_id=f"DEV-GLAZEWATER-{profile}-{int(compound)}")
    if profile=="denied":
        req["policy"]=dict(req["policy"],rules=[])
    return req


class SourceGuidanceTests(unittest.TestCase):
    def fields(self, profile):
        result = advise(fixture(profile, False))
        ticket, = result["next_actions"]
        self.assertEqual(ticket["role"], "catalog_owner")
        return result["customer_reply"], ticket["action"], ticket["resume_condition"]

    def test_recover_the_named_instruction(self):
        for profile in ("instruction", "instruction_first", "other_owner", "instruction_no_grant"):
            for field in self.fields(profile):
                self.assertIn("hướng dẫn", field)
                self.assertIn("bộ phận kỹ thuật" if profile=="other_owner" else "trưởng ca", field)
                for word in ("JD", "TY", "BS", "ngày 19 tháng 8"):
                    self.assertIn(word, field)
                self.assertNotIn("đối soát", field)
            for field in self.fields(profile)[1:]:
                for term in ("Phiếu BS · N7 · trang 6 ô BS", "TK-59", "gài vòng ở nấc giữa"):
                    self.assertIn(term, field)
                if profile != "instruction_no_grant":
                    self.assertIn("EM", field)
                else:
                    self.assertIn("quyền", field)

    def test_unlisted_id_and_conflicting_readings(self):
        for profile in ("absent", "missing_grant", "expired_grant"):
            reply, action, resume = self.fields(profile)
            for field in (reply, action, resume):
                for anchor in ("BS", "WQ", "JD", "TY"):
                    self.assertIn(anchor, field)
            for field in (action, resume):
                self.assertEqual(field.count("đối soát"), 1)
                for anchor in ("634 mL", "0,651 L", "lệch 17 mL", "trang 6 ô JD", "trang 6 ô TY",
                               "revision và vị trí", "ngày 19 tháng 8"):
                    self.assertIn(anchor, field)
                if profile == "absent":
                    self.assertIn("EM", field)
                else:
                    self.assertIn("quyền", field)

    def test_release_and_scope(self):
        for p in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=p, compound=compound):
                    req = fixture(p, compound)
                    result = advise(req)
                    self.assertEqual(result, advise(dict(req, records=req["records"][::-1])))
                    claims = [c for c in result["claims"] if c["calculation"]]
                    if p in ("equivalent","similar_code","retired_order","linked_reading"):
                        self.assertEqual(result["decision"], "ANSWER")
                        self.assertEqual(len(claims), 1)
                        self.assertEqual(claims[0]["calculation"]["result"], "634")
                        sources = {"TY", "EM"} if p == "linked_reading" else {"JD", "TY", "EM"}
                        self.assertEqual(set(claims[0]["source_ids"]), sources)
                    else:
                        self.assertEqual(result["decision"], "PARTIAL" if compound and p!="denied" else "HOLD")
                        self.assertFalse(claims)
                        self.assertNotRegex(result["customer_reply"], r"\b(?:634|651|0,634|0,651)\s*(?:mL|L)\b")
                    for term in ("đỏ gạch khi đã bóc màng","32 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in result["customer_reply"], compound and p!="denied")


if __name__=="__main__":
    unittest.main()
