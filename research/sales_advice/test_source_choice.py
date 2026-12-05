"""Synthetic DEV on an independent signed source alongside a disputed or unlocated mixed form."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_review_scope.py")))
base, edit, advise = helpers["base"], helpers["edit"], helpers["advise"]
PROFILES = (
    "zero", "zero_litres", "zero_without_peer", "zero_foreign_peer", "difference", "location",
    "difference_location", "unit_equivalent", "independent_zero", "independent_difference",
    "independent_location", "independent_without_mixed", "independent_missing_grant", "expired",
    "wrong_lot", "unlocated_alternative", "retired", "two_independent_values", "restricted_source",
    "restricted_grant", "unclear_note", "denied",
)
READY = {"independent_zero", "independent_difference", "independent_location", "independent_without_mixed"}


def fixture(profile, compound):
    product, variant, sku = "Bình rót sơn lót", "bản cổ vuông", "JH-64"
    setup, mark, lot = "gài chốt ở rãnh trong", "chia sơn", "SD-32"

    def row(code, field, value, unit, excerpt, component=setup):
        record = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {component}")
        return edit(record, document=f"Sổ {code}", revision="B8", locator=f"trang 4 ô {code}", excerpt=excerpt)

    def reading(code, field, value, unit, batch=lot, note=""):
        statement = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 9 cho {product} {variant}, đợt {batch}. "
                     f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + note)
        return row(code, field, value, unit, statement)

    zero = profile.startswith("zero") or profile == "independent_zero"
    primary = edit(reading("BH", "dung tích bình", "576", "g"), raw_value="0" if zero else "564",
                   raw_unit="L" if profile == "zero_litres" else "mL", locator="chưa ghi")
    records = [primary, row("TV", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                            f"Lệnh ngày 3 tháng 9: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
               row("RC", "màu nắp", "đỏ gạch", "", "Nắp màu đỏ gạch khi đã gỡ màng.", "nắp"),
               row("FE", "khối lượng đai", "47", "g", "Đai nặng 47 g khi khô, đã tháo móc.", "đai")]
    note = {"restricted_source": " Ngừng dùng kết luận NX cho tới khi có xác minh.",
            "restricted_grant": " Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu UG.",
            "unclear_note": " Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu NX?"}.get(
                profile, " Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu DR-4.")
    mixed = reading("WY", "dung tích và khối lượng", "0,576", "L",
                    batch="SD-93" if profile == "zero_foreign_peer" else lot, note=note)
    if not zero and profile not in ("location", "independent_location", "unit_equivalent"):
        mixed = edit(mixed, raw_value="578,5", raw_unit="mL")
    if profile == "unit_equivalent":
        mixed = edit(mixed, raw_value="576", raw_unit="mL")
    if profile in ("location", "difference_location", "independent_location"):
        mixed = edit(mixed, locator="chưa ghi")
    if profile not in ("zero_without_peer", "independent_without_mixed"):
        records.append(mixed)
    if profile not in {"zero", "zero_litres", "zero_without_peer", "zero_foreign_peer", "difference", "location",
                       "difference_location", "unit_equivalent"}:
        alternative = reading("NX", "dung tích bình", "589", "mL", batch="SD-93" if profile=="wrong_lot" else lot)
        if profile == "unlocated_alternative":
            alternative = edit(alternative, locator="chưa ghi")
        if profile == "retired":
            alternative = edit(alternative, state="superseded")
        records.append(alternative)
        if profile == "two_independent_values":
            records.append(reading("EA", "dung tích bình", "593", "mL"))
    if profile != "independent_missing_grant":
        end = 12 if profile == "expired" else 18
        records.append(row("UG", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                           f"Từ ngày 5 tháng 9 đến hết ngày {end} tháng 9, cho đợt {lot}, cho phép dùng lại số đo ở vạch {mark} "
                           f"khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."))
    q = f"{product} {variant} ({sku}), đợt {lot}, ngày 16/9. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        q += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](q, records), case_id=f"DEV-PRIMER-{profile}-{int(compound)}")
    if profile == "denied":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class SourceChoiceTests(unittest.TestCase):
    def test_zero_is_explained_before_comparison(self):
        for profile in ("zero", "zero_litres", "zero_foreign_peer", "zero_without_peer"):
            with self.subTest(profile=profile):
                task = advise(fixture(profile, False))["next_actions"][0]["action"]
                self.assertIn("ký hiệu", task)
                if profile in ("zero", "zero_litres"):
                    self.assertLess(task.index("ký hiệu"), task.index("0,576 L"))
                    self.assertIn("WY · Sổ WY · B8 · trang 4 ô WY", task)
                else:
                    self.assertNotIn("0,576 L", task)
                self.assertNotIn("lệch 576 mL", task)

    def test_tasks_are_conditional_on_using_the_mixed_form(self):
        for profile in ("location", "difference", "difference_location"):
            out = advise(fixture(profile, True))
            for field in ("action", "resume_condition"):
                with self.subTest(profile=profile, field=field):
                    ticket = out["next_actions"][0][field]
                    branch = ticket.split("Nếu dùng WY", 1)[-1]
                    self.assertNotEqual(ticket, branch)
                    if "difference" in profile:
                        for term in ("578,5 mL", "0,576 L", "2,5 mL"):
                            self.assertIn(term, branch)
                    if "location" in profile:
                        self.assertIn("vị trí", branch)
                    self.assertIn("WY · Sổ WY · B8", branch)
                    self.assertIn("nguồn độc lập", branch)
                    self.assertIn("báo ngay", branch)
                    self.assertIn("UG", branch)

    def test_independent_signed_volume_still_needs_matching_scope_and_permission(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=list(reversed(req["records"])))))
                    values = [c for c in out["claims"] if c["calculation"]]
                    if profile in READY:
                        self.assertEqual(out["decision"], "ANSWER")
                        self.assertEqual([(c["calculation"]["result"], c["source_ids"]) for c in values],
                                         [("589", ["NX", "UG"])])
                        self.assertIn("589 mL", out["customer_reply"])
                        self.assertEqual([a["role"] for a in out["next_actions"]], ["sales"])
                    else:
                        self.assertFalse(values)
                        self.assertNotRegex(out["customer_reply"], r"(564|576|578|589|593)\s*(?:mL|L|g)")
                    for fact in ("đỏ gạch khi đã gỡ màng", "47 g khi khô, đã tháo móc"):
                        self.assertEqual(fact in out["customer_reply"], compound and profile != "denied")


if __name__ == "__main__":
    unittest.main()
