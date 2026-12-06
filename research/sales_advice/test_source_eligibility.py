"""Synthetic paired Sales questions about the eligibility of a reading or its permit."""
from pathlib import Path
import runpy
import unittest


common = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = common["common"], common["edit"]
advise = base["engine"].advise
PROFILES = ("permit_banned", "one_reading_no_permit", "record_check", "all_readings_banned",
            "clause_location", "alternative_permit", "alternative_too_late", "equal_no_permit",
            "equal_alternative", "single_allowed", "all_banned_no_permit", "both_kinds",
            "independent_reading", "unknown_target", "unknown_clause", "retired_order", "denied")


def fixture(profile, compound):
    product, variant, sku = "Bình chia dầu in", "bản quai dài", "MR-62"
    lot, setup, mark = "KL-56", "gài then ở rãnh ngoài", "chia dầu"

    def row(code, field, value, unit, quote, part=setup):
        item = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {part}")
        return edit(item, document="Phiếu "+code, revision="P5", locator="trang 4 ô "+code, excerpt=quote)

    def signed(code, field, value, unit, notes=""):
        return row(code, field, value, unit,
                   f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 10 cho {product} {variant}, đợt {lot}. "
                   f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + notes)

    def permit(code, start):
        return row(code, "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                   f"Từ ngày {start} tháng 10 đến hết ngày 28 tháng 10, cho đợt {lot}, cho phép dùng lại số đo "
                   f"ở vạch {mark} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")

    ban_reading = " Không được dùng phiếu NG."
    ban_permit = " Không được sử dụng kết luận WA."
    if profile in ("permit_banned", "alternative_permit", "alternative_too_late", "equal_no_permit", "equal_alternative"):
        instruction = ban_permit
    elif profile in ("all_readings_banned", "all_banned_no_permit", "independent_reading"):
        instruction = ban_reading + " Không được dùng phiếu KF."
    elif profile == "record_check":
        instruction = " Cần đối chiếu biên bản riêng trước khi chọn kết luận." + ban_reading
    elif profile == "clause_location":
        instruction = (" Ngừng dùng kết luận KF cho tới khi có xác minh. Cần kiểm tra phụ lục của biểu mẫu."
                       " Điều khoản bổ sung vẫn chờ xác minh." + ban_reading)
    elif profile == "both_kinds":
        instruction = ban_reading + ban_permit
    elif profile == "unknown_target":
        instruction = " Không được dùng phiếu ZX."
    elif profile == "unknown_clause":
        instruction = ban_reading + " Chờ hướng dẫn đặc biệt của tổ trưởng."
    else:
        instruction = ban_reading
    note = signed("RD", "dung tích và khối lượng", "532", "mL", instruction)
    if profile == "clause_location":
        note = edit(note, locator="chưa ghi")
    if profile == "retired_order":
        note = edit(note, state="superseded")
    eq = profile in ("equal_no_permit", "equal_alternative", "retired_order")
    docs = [signed("KF", "dung tích bình", "798", "mL"),
            signed("NG", "dung tích bình", "0,798" if eq else "0,816", "L"), note,
            row("DX", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                f"Lệnh ngày 6 tháng 10: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
            row("LB", "màu nắp", "vàng nhạt", "", "Nắp màu vàng nhạt khi đã bóc màng.", "nắp"),
            row("OC", "khối lượng đai", "41", "g", "Đai nặng 41 g khi khô, đã gỡ móc.", "đai")]
    if profile not in ("one_reading_no_permit", "all_banned_no_permit"):
        docs.append(permit("WA", 13))
    if profile in ("alternative_permit", "alternative_too_late", "equal_alternative"):
        docs.append(permit("UX", 23 if profile == "alternative_too_late" else 14))
    if profile == "independent_reading":
        docs.append(signed("FE", "dung tích bình", "792", "mL"))
    question = f"{product} {variant} ({sku}), đợt {lot}, ngày 21/10. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của nắp và khối lượng của đai."
    request = dict(base["input_for"](question, docs), case_id=f"DEV-PRINTINGOIL-{profile}-{int(compound)}")
    if profile == "denied":
        request["policy"] = dict(request["policy"], rules=[])
    return request


class SourceEligibilityTests(unittest.TestCase):
    def fields(self, profile):
        out = advise(fixture(profile, False))
        ticket, = out["next_actions"]
        self.assertEqual(ticket["role"], "catalog_owner")
        return out["customer_reply"], ticket["action"], ticket["resume_condition"]

    def test_banned_permit_does_not_resolve_conflicting_readings(self):
        for profile in ("permit_banned", "alternative_permit", "alternative_too_late"):
            reply, action, resume = self.fields(profile)
            for field in (reply, action, resume):
                for anchor in ("WA", "KF", "NG", "21 tháng 10"):
                    self.assertIn(anchor, field)
            for field in (action, resume):
                self.assertEqual(field.count("đối soát"), 1)
                for anchor in ("798 mL", "0,816 L", "18 mL", "trang 4 ô KF", "trang 4 ô NG", "revision và vị trí"):
                    self.assertIn(anchor, field)
                if profile == "alternative_permit":
                    self.assertIn("UX", field)
                    self.assertNotIn("xin quyền", field)
                else:
                    self.assertIn("thay thế", field)
                    self.assertIn("6 tháng 10", field)

    def test_measurement_and_permission_gaps_are_separate(self):
        for field in self.fields("one_reading_no_permit"):
            self.assertIn("KF", field)
            self.assertIn("quyền", field)
            self.assertNotIn("nguồn độc lập", field)
            self.assertNotIn("chỉ thị còn lại", field)
        for field in self.fields("record_check"):
            for term in ("biên bản riêng", "KF", "WA", "RD", "NG"):
                self.assertIn(term, field)
        for field in self.fields("all_readings_banned"):
            for anchor in ("NG", "KF", "độc lập", "WA"):
                self.assertIn(anchor, field)
            self.assertNotIn("chỉ thị còn lại", field)
            self.assertNotIn("xác nhận quyền", field)

    def test_sentence_after_exclusion(self):
        for field in self.fields("clause_location")[1:]:
            self.assertIn(". Tra vị trí điều khoản", field)

    def test_independent_sources_and_permission_are_bound(self):
        expected = {"equal_alternative": ("798", "UX"), "single_allowed": ("798", "WA"),
                    "retired_order": ("798", "WA"), "independent_reading": ("792", "WA")}
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    result = advise(req)
                    self.assertEqual(result, advise(dict(req, records=req["records"][::-1])))
                    claims = [c for c in result["claims"] if c["calculation"]]
                    if profile in expected:
                        self.assertEqual(result["decision"], "ANSWER")
                        self.assertEqual(len(claims), 1)
                        value, grant = expected[profile]
                        self.assertEqual(claims[0]["calculation"]["result"], value)
                        self.assertIn(grant, claims[0]["source_ids"])
                        if profile == "equal_alternative":
                            self.assertNotIn("WA", claims[0]["source_ids"])
                        if profile == "independent_reading":
                            self.assertFalse({"KF", "NG"} & set(claims[0]["source_ids"]))
                    else:
                        self.assertFalse(claims)
                        self.assertEqual(result["decision"], "PARTIAL" if compound and profile != "denied" else "HOLD")
                        self.assertNotRegex(result["customer_reply"], r"\b(?:798|816|0,816|0,798)\s*(?:mL|L)\b")
                    for term in ("vàng nhạt khi đã bóc màng", "41 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in result["customer_reply"], compound and profile != "denied")


if __name__ == "__main__":
    unittest.main()
