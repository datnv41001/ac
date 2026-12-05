"""Public synthetic DEV controls for reopening a selected volume reading."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
PROFILES = (
    "both", "split_orders", "equal_stopped", "foreign", "foreign_primary",
    "calibration", "calibration_first", "no_permit", "early_permit", "bound_permit",
    "other_clause", "independent_third", "clean", "future_permit", "wrong_mark", "denied",
)


def fixture(profile, compound):
    product, variant, sku = "Bình chia dầu in", "bản tay khóa", "FW-62"
    setup, lot, mark = "gài lẫy ở rãnh giữa", "DP-45", "chia dầu"

    def row(code, field, value, unit, quote, part=setup):
        raw = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {part}")
        return edit(raw, document=f"Sổ {code}", revision="J4", locator=f"trang 7 dòng {code}", excerpt=quote)

    def signed(code, field, value, unit, supplement="", batch=lot):
        return row(code, field, value, unit,
                   f"Catalog đã đối soát và ký phát hành kết luận ngày 4 tháng 8 cho {product} {variant}, đợt {batch}. "
                   f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + supplement)

    def stop(code):
        return f" Ngừng dùng kết luận {code} cho tới khi có xác minh."

    volume, mixed = "dung tích bình", "dung tích và khối lượng"
    first = signed("PN", volume, "573", "mL", batch="DP-54" if profile=="foreign_primary" else lot)
    second = signed("SU", volume, "0,573" if profile=="equal_stopped" else "0,581", "L",
                    batch="DP-54" if profile=="foreign" else lot)
    check = " Cần xác minh điều kiện hiệu chuẩn của cấu hình."
    note = stop("PN") + stop("SU")
    if profile in ("foreign", "split_orders"):
        note = stop("PN")
    elif profile == "foreign_primary":
        note = stop("SU")
    elif profile in ("calibration", "calibration_first", "other_clause"):
        note = check + stop("PN") if profile=="calibration_first" else stop("PN") + check
        if profile == "other_clause":
            note += " Chờ xác minh niêm phong riêng của lô hàng."
    elif profile == "bound_permit":
        note += " Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu EL."
    elif profile == "clean":
        note = ""
    form = edit(signed("YD", mixed, "561", "mL", note), raw_value="565")
    order = row("NM", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                f"Lệnh ngày 9 tháng 8: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}.")
    rows = [first, form, order, edit(signed("JL", volume, "554", "g"), raw_value="556", raw_unit="mL"),
            row("CE", "màu nắp", "xám tro", "", "Nắp màu xám tro khi đã bóc màng.", "nắp"),
            row("MB", "khối lượng đai", "59", "g", "Đai nặng 59 g khi khô, đã gỡ móc.", "đai")]
    if profile != "clean":
        rows.append(second)
    if profile == "split_orders":
        rows.append(signed("WX", mixed, "563", "mL", stop("SU")))
    if profile == "independent_third":
        rows.append(signed("HZ", volume, "587", "mL"))
    if profile != "no_permit":
        start = {"future_permit":19, "early_permit":6}.get(profile, 11)
        level = "chia phụ" if profile=="wrong_mark" else mark
        rows.append(row("EL", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                        f"Từ ngày {start} tháng 8 đến hết ngày 23 tháng 8, cho đợt {lot}, cho phép dùng lại số đo "
                        f"ở vạch {level} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."))
    query = f"{product} {variant} ({sku}), đợt {lot}, ngày 18/8. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        query += " Tôi cũng cần màu của nắp và khối lượng của đai."
    request = dict(base["input_for"](query, rows), case_id=f"DEV-INKOIL-{profile}-{int(compound)}")
    if profile == "denied":
        request["policy"] = dict(request["policy"], rules=[])
    return request


class ReadingReinstatementTests(unittest.TestCase):
    def test_one_reinstatement_or_one_independent_reading(self):
        for profile in ("both", "split_orders", "equal_stopped"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                task, = out["next_actions"]
                for text in (out["customer_reply"], task["action"], task["resume_condition"]):
                    for term in ("PN", "SU", "EL", "văn bản", "dòng độc lập"):
                        self.assertIn(term, text)
                    self.assertNotIn("JL", text)
                for text in (task["action"],task["resume_condition"]):
                    self.assertIn("giá trị, đơn vị, revision và vị trí", text)
                    self.assertIn("YD · Sổ YD · J4 · trang 7 dòng YD", text)
                    if profile == "split_orders":
                        self.assertIn("WX · Sổ WX · J4 · trang 7 dòng WX", text)
                    if profile == "equal_stopped":
                        self.assertNotIn("đối soát", text)
                    else:
                        self.assertIn("cùng được dùng lại và vẫn lệch", text)
                        self.assertEqual(text.count("đối soát"), 1)

    def test_foreign_lot_or_calibration(self):
        for profile in ("foreign", "foreign_primary", "calibration", "calibration_first"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                task, = out["next_actions"]
                for text in (out["customer_reply"], task["action"], task["resume_condition"]):
                    self.assertIn("EL", text)
                    self.assertNotIn("JL", text)
                    self.assertNotIn("565 mL", text)
                for text in (task["action"], task["resume_condition"]):
                    if profile.startswith("foreign"):
                        foreign = "PN" if profile=="foreign_primary" else "SU"
                        self.assertIn(f"{foreign} · Sổ {foreign} · J4 · trang 7 dòng {foreign}", text)
                        self.assertIn("DP-54", text)
                        self.assertIn("DP-45", text)
                        self.assertNotIn("đối soát", text)
                    else:
                        for term in ("hiệu chuẩn", "SU", "không áp dụng", "đã đáp ứng", "văn bản",
                                     "gài lẫy ở rãnh giữa"):
                            self.assertIn(term, text)
                        self.assertIn("hiệu chuẩn", out["customer_reply"])

    def test_scope_rights_independent_properties_and_order(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    request = fixture(profile, compound)
                    out = advise(request)
                    self.assertEqual(advise(dict(request,records=list(reversed(request["records"])))), out)
                    volumes = [c for c in out["claims"] if c["calculation"]]
                    if profile in ("independent_third","clean"):
                        self.assertEqual(out["decision"], "ANSWER")
                        claim, = volumes
                        expected = ("HZ","587") if profile=="independent_third" else ("PN","573")
                        self.assertEqual(set(claim["source_ids"]), {expected[0], "EL"})
                        self.assertEqual(claim["calculation"]["result"], expected[1])
                    else:
                        self.assertFalse(volumes)
                        self.assertEqual(out["decision"], "PARTIAL" if compound and profile!="denied" else "HOLD")
                        self.assertNotRegex(out["customer_reply"], r"\b(?:573|581|587|0,581)\s*(?:L|mL)\b")
                    for term in ("xám tro khi đã bóc màng", "59 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in out["customer_reply"], compound and profile!="denied")


if __name__ == "__main__":
    unittest.main()
