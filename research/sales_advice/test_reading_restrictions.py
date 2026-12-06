"""DEV evidence for a ban, a conditional suspension and an unlocated clause."""
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = common["common"], common["edit"]
advise = base["engine"].advise

PROFILES = ("ban", "ban_first", "both_stopped", "both_equal", "locator", "ban_locator",
            "late_permission", "retired_order", "no_permission", "equal_current", "denied",
            "ban_only", "both_banned", "unbound_target", "unresolved_clause", "ban_without_permission")


def fixture(profile, compound):
    item, variant, sku = "Bình chia màu giấy", "bản quai vuông", "YH-63"
    lot, setup, mark = "MQ-42", "gài vòng ở rãnh giữa", "chia màu"

    def row(code, field, value, unit, excerpt, part=setup):
        obj = base["row"](code, field, value, unit, sku=sku, scope=f"{item}, {variant}, {part}")
        return edit(obj, document="Sổ "+code, revision="T4", locator="trang 7 ô "+code, excerpt=excerpt)

    def measured(code, field, value, unit, notes=""):
        return row(code, field, value, unit,
                   f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 9 cho {item} {variant}, đợt {lot}. "
                   f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + notes)

    stop = " Ngừng dùng kết luận PF cho tới khi có xác minh."
    pending = " Điều khoản bổ sung vẫn chờ xác minh. Cần kiểm tra phụ lục của biểu mẫu."
    ban = " Không được sử dụng kết luận LS."
    instructions = stop + pending
    if profile in ("ban", "ban_locator"):
        instructions += ban
    elif profile == "ban_first":
        instructions = ban + pending + stop
    elif profile in ("both_stopped", "both_equal", "late_permission", "no_permission"):
        instructions += " Ngừng dùng kết luận LS cho tới khi có xác minh."
    elif profile in ("ban_only", "ban_without_permission"):
        instructions = ban
    elif profile == "both_banned":
        instructions = ban + " Không được dùng phiếu PF."
    elif profile == "unbound_target":
        instructions = " Không được dùng phiếu DT."
    elif profile == "unresolved_clause":
        instructions = ban + " Phải kiểm tra biên bản riêng trước khi chọn kết luận."
    note = edit(measured("HQ", "dung tích và khối lượng", "508", "mL", instructions), raw_value="511")
    if profile in ("locator", "ban_locator"):
        note = edit(note, locator="chưa ghi")
    if profile in ("retired_order", "equal_current"):
        note = edit(note, state="superseded")
    first = measured("PF", "dung tích bình", "642", "mL")
    if profile == "retired_order":
        first = edit(first, state="superseded")
    second = measured("LS", "dung tích bình", "0,642" if profile in ("equal_current", "both_equal") else "0,657", "L")
    start = 22 if profile == "late_permission" else 12
    grant = row("DT", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                f"Từ ngày {start} tháng 9 đến hết ngày 27 tháng 9, cho đợt {lot}, cho phép dùng lại số đo "
                f"ở vạch {mark} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")
    rows = [first, second, note, row("VS", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
            f"Lệnh ngày 9 tháng 9: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
            row("ZA", "màu nắp", "xanh rêu", "", "Nắp màu xanh rêu khi đã bóc màng.", "nắp"),
            row("WB", "khối lượng đai", "43", "g", "Đai nặng 43 g khi khô, đã gỡ móc.", "đai")]
    if profile not in ("no_permission", "ban_without_permission"):
        rows.append(grant)
    question = f"{item} {variant} ({sku}), đợt {lot}, ngày 18/9. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](question, rows), case_id=f"DEV-PAPERDYE-{profile}-{int(compound)}")
    if profile == "denied":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class ReadingRestrictionTests(unittest.TestCase):
    def fields(self, case):
        out = advise(fixture(case, False))
        ticket, = out["next_actions"]
        self.assertEqual(ticket["role"], "catalog_owner")
        return out["customer_reply"], ticket["action"], ticket["resume_condition"]

    def test_prohibited_reading_is_excluded_from_every_route(self):
        for profile in ("ban", "ban_first", "ban_locator"):
            for text in self.fields(profile):
                with self.subTest(profile=profile):
                    self.assertRegex(text, r"(cấm (?:dùng )?|loại )LS")
                    for anchor in ("HQ", "PF", "phụ lục", "điều khoản", "DT", "ngày 18 tháng 9"):
                        self.assertIn(anchor, text)
                    self.assertNotIn("đối soát", text)
                    self.assertNotIn("0,657", text)
                    self.assertNotIn("Catalog HQ ·", text)
                    self.assertRegex(text, r"(Nếu chọn PF|nếu dùng PF)\b")

    def test_locate_the_order_before_interpreting_scope(self):
        for text in self.fields("locator"):
            self.assertIn("vị trí điều khoản", text)
            for term in ("Sổ HQ bản T4", "LS", "điều khoản", "phụ lục", "MQ-42", "DT"):
                self.assertIn(term, text)
            self.assertNotIn("trang 7 ô HQ", text)
        for text in self.fields("locator")[1:]:
            self.assertIn("lệch 15 mL", text)
            self.assertEqual(text.count("đối soát"), 1)

    def test_reopen_only_selected_line_before_conditional_comparison(self):
        for case in ("both_stopped", "both_equal", "no_permission", "late_permission"):
            reply, ticket, resume = self.fields(case)
            for field in (reply, ticket, resume):
                self.assertIn("dòng được chọn", field)
                self.assertIn("văn bản", field)
                self.assertIn("phụ lục", field)
                self.assertNotIn("Catalog nếu chọn", field)
            for field in (ticket, resume):
                self.assertEqual(field.count("đối soát"), int(case != "both_equal"))
                if case != "both_equal":
                    self.assertIn("cùng được mở lại", field)
                    self.assertIn("lệch 15 mL", field)
                if case == "both_stopped":
                    self.assertIn("DT", field)
                if case == "late_permission":
                    self.assertIn("22 tháng 9", field)

    def test_releases_and_independent_properties(self):
        for p in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=p, compound=compound):
                    req = fixture(p, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=req["records"][::-1])))
                    claims = [c for c in out["claims"] if c["calculation"]]
                    if p in ("retired_order", "equal_current", "ban_only"):
                        claim, = claims
                        self.assertEqual(out["decision"], "ANSWER")
                        self.assertEqual(claim["calculation"]["result"], "657" if p == "retired_order" else "642")
                        self.assertTrue({"PF" if p == "ban_only" else "LS", "DT"} <= set(claim["source_ids"]))
                        if p == "ban_only":
                            self.assertNotIn("LS", claim["source_ids"])
                    else:
                        self.assertFalse(claims)
                        self.assertEqual(out["decision"], "PARTIAL" if compound and p != "denied" else "HOLD")
                        self.assertNotRegex(out["customer_reply"], r"\b(?:642|657|0,657|0,642)\s*(?:mL|L)\b")
                    for term in ("xanh rêu khi đã bóc màng", "43 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in out["customer_reply"], compound and p != "denied")


if __name__ == "__main__":
    unittest.main()
