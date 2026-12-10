"""DEV comparisons on a new product. Verify source dimensions, scope and dated permission."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_review_scope.py")))
base, edit, advise = helpers["base"], helpers["edit"], helpers["advise"]

MASS_CASES = (
    "cell_below", "cell_above", "cell_fraction", "cell_equal", "mass_column", "zero_cell",
    "wrong_batch", "wrong_mark", "retired_mixed", "inconsistent_mixed", "no_mixed_locator", "multiple",
)
EXPIRED = ("expired_difference", "expired_equal", "expired_both_refs", "expired_revision")
PROFILES = ("ready", "last_day", "replacement", *MASS_CASES, *EXPIRED, "no_grant", "current_difference", "denied")


def fixture(profile, compound):
    product, variant, sku = "Bình rót dầu vẽ", "bản đáy vuông", "PF-83"
    setup, mark, lot = "gài chốt ở rãnh giữa", "chia dầu", "LD-74"

    def row(code, field, value, unit, text, component=setup):
        record = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {component}")
        return edit(record, document=f"Sổ {code}", revision="C7", locator=f"trang 5 ô {code}", excerpt=text)

    def reading(code, field, value, unit, batch=lot, line_mark=mark, note=""):
        text = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 7 cho {product} {variant}, đợt {batch}. "
                f"Khi {setup}, {field} đến vạch {line_mark} được chốt là {value} {unit}." + note)
        return row(code, field, value, unit, text)

    if profile in MASS_CASES:
        primary = reading("FV", "dung tích bình", "847", "g")
        value, unit = {"cell_above": ("0,851", "L"), "cell_fraction": ("846,25", "mL"),
                       "cell_equal": ("847", "mL"), "mass_column": ("830", "g"), "zero_cell": ("0", "mL")}.get(profile, ("830", "mL"))
        primary = edit(primary, raw_value=value, raw_unit=unit, locator="chưa ghi")
    else:
        primary = reading("FV", "dung tích bình", "847", "mL")
        if profile in (*EXPIRED, "no_grant", "current_difference"):
            primary = edit(primary, raw_value="đang tra", locator="chưa ghi")
        if profile in ("expired_revision", "expired_both_refs"):
            locator = "trang 5 ô FV" if profile == "expired_revision" else "chưa ghi"
            primary = edit(primary, revision="chưa ghi", locator=locator)
    records = [primary, row("NT", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                           f"Lệnh ngày 5 tháng 7: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
               row("YW", "màu nắp", "xanh ngọc", "", "Nắp màu xanh ngọc khi đã gỡ màng.", "nắp"),
               row("NF", "khối lượng đai", "32", "g", "Đai nặng 32 g khi khô, đã tháo móc.", "đai")]
    if profile == "replacement":
        records[0] = edit(primary, state="superseded")
        records.append(reading("VP", "dung tích bình", "847", "mL"))
    dispute = profile in ("expired_difference", "expired_both_refs", "expired_revision", "no_grant", "current_difference")
    note = " Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu TZ-4."
    mixed = reading("LC", "dung tích và khối lượng", "0,852" if dispute else "0,847", "L",
                    "LD-75" if profile == "wrong_batch" else lot,
                    "rót phụ" if profile == "wrong_mark" else mark, note)
    if profile == "retired_mixed":
        mixed = edit(mixed, state="superseded")
    elif profile == "inconsistent_mixed":
        mixed = edit(mixed, raw_value="0,849")
    elif profile == "no_mixed_locator":
        mixed = edit(mixed, locator="chưa ghi")
    records.append(mixed)
    if profile == "multiple":
        records.append(reading("UX", "dung tích và khối lượng", "839", "mL", note=note))
    if profile != "no_grant":
        end = 14 if profile in EXPIRED else 18 if profile == "last_day" else 22
        records.append(row("GK", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                           f"Từ ngày 8 tháng 7 đến hết ngày {end} tháng 7, cho đợt {lot}, cho phép dùng lại số đo ở vạch {mark} "
                           f"khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."))
    q = f"{product} {variant} ({sku}), đợt {lot}, ngày 18/7. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        q += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](q, records), case_id=f"DEV-PAINTOIL-{profile}-{int(compound)}")
    if profile == "denied":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class VolumeReconciliationTests(unittest.TestCase):
    def test_compare_only_volume_operands_and_preserve_citations(self):
        for profile, delta in (("cell_below", "17"), ("cell_above", "4"), ("cell_fraction", "0,75"), ("multiple", "17")):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, True))
                ticket, = out["next_actions"]
                for term in ("Nếu chọn FV", "dòng ký 847 g", "0,847 L", "LC · Sổ LC · C7 · trang 5 ô LC",
                             "847 mL", f"lệch {delta} mL", "dòng dung tích đã ký"):
                    self.assertIn(term, ticket["action"])
                if profile == "multiple":
                    self.assertIn("UX · Sổ UX · C7 · trang 5 ô UX", ticket["action"])
                    self.assertIn("lệch 9 mL", ticket["action"])
                self.assertNotIn("lệch", ticket["resume_condition"])

    def test_equal_or_unverified_sources_supply_no_dispute_magnitude(self):
        for profile in ("cell_equal", "mass_column", "zero_cell", "wrong_batch", "wrong_mark", "retired_mixed",
                        "inconsistent_mixed", "no_mixed_locator"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                self.assertFalse([c for c in out["claims"] if c["calculation"]])
                if profile == "zero_cell":
                    self.assertNotIn("lệch 847 mL", out["next_actions"][0]["action"])
                self.assertNotIn("lệch 17 mL", out["next_actions"][0]["action"])
                self.assertNotIn("lệch 0 mL", out["next_actions"][0]["action"])

    def test_single_expiry_promise_includes_the_dispute_and_its_scope(self):
        for profile in ("expired_difference", "expired_both_refs", "expired_revision"):
            with self.subTest(profile=profile):
                reply = advise(fixture(profile, True))["customer_reply"]
                self.assertEqual(reply.count("ngày 14 tháng 7"), 1)
                self.assertEqual(reply.count("ngày 18 tháng 7"), 1)
                self.assertEqual(reply.count("Tôi sẽ báo"), 1)
                promise = reply.split("Tôi sẽ báo", 1)[1]
                for term in ("FV", "đối soát", "LC", "chốt", "quyền", "NT", "chia dầu", "gài chốt ở rãnh giữa", "LD-74"):
                    self.assertIn(term, promise)
                missing = {"expired_difference": "vị trí", "expired_both_refs": "revision và vị trí",
                           "expired_revision": "revision"}[profile]
                self.assertIn("tra " + missing, promise)
        reply = advise(fixture("expired_equal", False))["customer_reply"]
        self.assertNotIn("chênh lệch", reply)
        self.assertNotIn("LC", reply)

    def test_answers_independent_attributes_and_source_order(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=list(reversed(req["records"])))))
                    claims = [c for c in out["claims"] if c["calculation"]]
                    if profile in ("ready", "last_day", "replacement"):
                        claim, = claims
                        self.assertEqual(claim["source_ids"], ["VP" if profile == "replacement" else "FV", "GK"])
                        self.assertEqual(claim["calculation"]["result"], "847")
                    else:
                        self.assertFalse(claims)
                        self.assertNotRegex(out["customer_reply"], r"(830|839|846|847|851|852)")
                    for term in ("xanh ngọc khi đã gỡ màng", "32 g khi khô, đã tháo móc"):
                        self.assertEqual(term in out["customer_reply"], compound and profile != "denied")


if __name__ == "__main__":
    unittest.main()
