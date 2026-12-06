"""Synthetic Sales DEV for a signed reading, its citation, and dated clearance."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
PROFILES = ("ready", "locator", "expired", "both_missing", "no_permit", "new_grant", "linked_grant",
            "direct_stop", "pending_title", "two_values", "unit_error", "no_policy")


def fixture(profile, compound):
    sku, name, variant = "TD-78", "Bình chia dịch phủ", "bản tay gập"
    lot, setup, mark = "SL-34", "gài chốt ở nấc trong", "phủ"

    def row(code, field, value, unit, quote, *, document=None, part=setup, locator=None):
        record = base["row"](code, field, value, unit, sku=sku, scope=f"{name}, {variant}, {part}")
        return edit(record, document=document or "Phiếu " + code, revision="P7",
                    locator=locator or f"trang 8 ô {code}", excerpt=quote)

    def signed(code, field, value, unit, *, title=None, note="", locator=None):
        quote = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 10 cho {name} {variant}, "
                 f"đợt {lot}. Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}.{note}")
        return row(code, field, value, unit, quote, document=title, locator=locator)

    gap = profile in ("locator", "both_missing", "direct_stop", "pending_title", "two_values",
                      "linked_grant", "unit_error", "no_policy")
    title = "Phiếu FK (chờ xác minh NZ)" if profile == "pending_title" else "Phiếu FK (mục tra NZ)"
    first = signed("FK", "dung tích bình", "0,674", "L", title=title, locator="chưa ghi" if gap else None)
    if profile == "unit_error":
        first = edit(first, raw_unit="g")
    second = signed("AE", "dung tích bình", "693", "mL")
    if profile != "two_values":
        second = edit(second, state="superseded")
    blocked = "FK" if profile == "direct_stop" else "NZ"
    papers = [first, second, signed("WX", "dung tích và khối lượng", "426", "mL",
                                    note=f" Không được sử dụng kết luận {blocked}."),
              row("GT", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                  f"Lệnh ngày 4 tháng 10: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
              row("EU", "màu nắp", "lam nhạt", "", "Nắp màu lam nhạt khi đã bóc màng.", part="nắp"),
              row("ZP", "khối lượng đai", "47", "g", "Đai nặng 47 g khi khô, đã gỡ móc.", part="đai")]
    if profile != "no_permit":
        expiry = 15 if profile in ("expired", "both_missing", "new_grant") else 20
        def grant(code, start, end):
            return row(code, "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                       f"Từ ngày {start} tháng 10 đến hết ngày {end} tháng 10, cho đợt {lot}, cho phép dùng lại "
                       f"số đo ở vạch {mark} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.",
                       document=f"Phiếu {code} theo NZ" if profile == "linked_grant" else f"Phiếu {code}")
        papers.append(grant("HX", 9, expiry))
        if profile == "new_grant":
            papers.append(grant("BU", 16, 22))
    question = f"{name} {variant} ({sku}), đợt {lot}, ngày 16/10. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](question, papers), case_id=f"DEV-COATINGCUP-{profile}-{int(compound)}")
    if profile == "no_policy":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class IndexClearanceTests(unittest.TestCase):
    def test_signed_value_stays_inside_catalog_until_locator_verified(self):
        out = advise(fixture("locator", True))
        reply = out["customer_reply"]
        for term in ("vị trí", "dòng", "FK", "P7", "HX đã đủ", "16 tháng 10"):
            self.assertIn(term, reply)
        self.assertNotIn("674", reply)
        job, = out["next_actions"]
        for text in (job["action"], job["resume_condition"]):
            for term in ("vị trí", "xác thực", "0,674 L", "P7", "FK", "HX", "trang 8 ô HX", "SL-34"):
                self.assertIn(term, text)
            self.assertNotIn("xác nhận nguồn độc lập đủ căn cứ và quyền", text)

    def test_expired_clearance_only_requires_permission_after_stop(self):
        out = advise(fixture("expired", True))
        task, = out["next_actions"]
        for text in (task["action"], task["resume_condition"]):
            for term in ("Phiếu FK (mục tra NZ)", "trang 8 ô FK", "vạch phủ", "nấc trong", "SL-34",
                         "ngày 16 tháng 10", "GT ngày 4 tháng 10", "HX", "15 tháng 10"):
                self.assertIn(term, text)
            self.assertNotIn("nếu chứng từ định dùng có dẫn mã này", text)
        self.assertNotIn("674", out["customer_reply"])

    def test_independent_permission_and_no_signed_value_leak(self):
        for profile in PROFILES:
            for form in (False, True):
                with self.subTest(profile=profile, compound=form):
                    data = fixture(profile, form)
                    out = advise(data)
                    self.assertEqual(out, advise(dict(data, records=data["records"][::-1])))
                    ready = profile in ("ready", "new_grant")
                    expected = "ANSWER" if ready else "PARTIAL" if form and profile!="no_policy" else "HOLD"
                    self.assertEqual(out["decision"], expected)
                    calculated = [c for c in out["claims"] if c["calculation"]]
                    if ready:
                        claim, = calculated
                        self.assertEqual(claim["calculation"]["result"], "674")
                        self.assertEqual(set(claim["source_ids"]), {"FK", "BU" if profile=="new_grant" else "HX"})
                    else:
                        self.assertFalse(calculated)
                        self.assertNotRegex(out["customer_reply"], r"(?:674|693)\s*(?:L|mL)")
                    for term in ("lam nhạt khi đã bóc màng", "47 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in out["customer_reply"], form and profile!="no_policy")

    def test_missing_both_cannot_call_the_expired_grant_valid(self):
        out = advise(fixture("both_missing", False))
        task, = out["next_actions"]
        self.assertNotIn("HX đã đủ", out["customer_reply"])
        for text in (task["action"], task["resume_condition"]):
            for term in ("FK", "vị trí", "GT ngày 4 tháng 10", "ngày 16 tháng 10", "quyền"):
                self.assertIn(term, text)


if __name__ == "__main__":
    unittest.main()
