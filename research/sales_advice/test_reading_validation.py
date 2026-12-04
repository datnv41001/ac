"""Synthetic DEV for pending reading fields, three-way evidence and dated authority."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_review_scope.py")))
base, edit, advise = helpers["base"], helpers["edit"], helpers["advise"]

PROFILES = (
    "ready", "converted", "pending", "pending_alone", "pending_both_refs", "pending_no_right",
    "pending_different", "three_distinct", "mixed_matches_signed", "missing_right",
    "right_expired", "pending_unsigned", "pending_wrong_lot", "wrong_unit", "binding_note", "denied",
)


def fixture(profile, compound):
    product, variant, sku = "Bình chia hồ vải", "bản cổ vuông", "DH-42"
    setup, lot, mark = "gài lẫy ở khe dưới", "FT-35", "chia hồ"

    def record(code, field, value, unit, excerpt, component=setup):
        row = base["row"](code, field, value, unit, sku=sku,
                          scope=f"{product}, {variant}, {component}")
        return edit(row, document=f"Sổ {code}", revision="V7", locator=f"trang 5 dòng {code}", excerpt=excerpt)

    def line(code, field, value, unit, batch=lot, note=""):
        return record(code, field, value, unit,
                      f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 8 cho {product} {variant}, đợt {batch}. "
                      f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + note)

    primary = line("NK", "dung tích bình", "481", "mL", "FT-36" if profile == "pending_wrong_lot" else lot)
    if profile.startswith("pending") or profile in ("binding_note", "wrong_unit"):
        primary = edit(primary, raw_value="đang tra", locator="chưa ghi")
    if profile == "pending_unsigned":
        primary = edit(primary, excerpt=primary["excerpt"].replace("đã đối soát", "chưa đối soát"))
    if profile == "wrong_unit":
        primary = edit(primary, raw_unit="g")
    if profile in ("pending_both_refs", "missing_right", "right_expired"):
        primary = edit(primary, revision="chưa ghi")
    if profile in ("three_distinct", "mixed_matches_signed"):
        primary = edit(primary, raw_value="0,487", raw_unit="L", locator="chưa ghi")
    if profile == "converted":
        primary = edit(primary, raw_value="0,481", raw_unit="L")

    records = [primary, record("KB", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                               f"Lệnh ngày 4 tháng 8: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
               record("JF", "màu nắp", "xanh rêu", "", "Nắp màu xanh rêu khi bóc màng.", "nắp"),
               record("EW", "khối lượng tay cầm", "67", "g", "Tay cầm nặng 67 g khi khô, đã tháo dây.", "tay cầm")]
    if profile != "pending_alone":
        target = "NK" if profile == "binding_note" else "HR-4"
        records.append(line("BT", "dung tích và khối lượng",
                            "0,493" if profile in ("three_distinct", "pending_different") else "0,481", "L",
                            note=f" Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu {target}."))
    if profile not in ("missing_right", "pending_no_right"):
        records.append(record("GA", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                              f"Từ ngày 8 tháng 8 đến hết ngày 14 tháng 8, cho đợt {lot}, cho phép dùng lại số đo ở vạch {mark} "
                              f"khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."))
    day = 16 if profile == "right_expired" else 11
    question = f"{product} {variant} ({sku}), đợt {lot}, ngày {day}/8. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của nắp và khối lượng của tay cầm."
    req = dict(base["input_for"](question, records), case_id=f"DEV-FABRICPASTE-{profile}-{int(compound)}")
    if profile == "denied":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class ReadingValidationTests(unittest.TestCase):
    def test_pending_cell_does_not_erase_signed_line(self):
        for profile in ("pending", "pending_alone", "pending_both_refs", "pending_no_right", "pending_different"):
            with self.subTest(profile=profile):
                result = advise(fixture(profile, False))
                reply = result["customer_reply"]
                action, = result["next_actions"]
                for text in (reply, action["action"], action["resume_condition"]):
                    for term in ("đang tra", "vị trí", "dòng", "đã ký", "NK"):
                        self.assertIn(term, text)
                    self.assertNotIn("lấy dòng ký riêng", text)
                    if profile == "pending_both_refs":
                        self.assertIn("revision", text)
                for text in (action["action"], action["resume_condition"]):
                    for term in ("481 mL", "xác thực", "không xác thực", "đơn vị"):
                        self.assertIn(term, text)
                    if profile == "pending_different":
                        self.assertIn("0,493 L", text)
                        self.assertIn("BT", text)
                    if profile == "pending_no_right":
                        self.assertIn("sau lệnh KB", text)
                    else:
                        self.assertIn("GA", text)

    def test_third_distinct_source_reaches_customer(self):
        for compound in (False, True):
            with self.subTest(compound=compound):
                out = advise(fixture("three_distinct", compound))
                reply = out["customer_reply"]
                for term in ("ô số", "dòng ký", "NK", "phiếu gộp BT", "cùng lần đối soát"):
                    self.assertIn(term.casefold(), reply.casefold())
                self.assertNotIn("cũng ghi", advise(fixture("mixed_matches_signed", compound))["customer_reply"])
                ticket, = out["next_actions"]
                for text in (ticket["action"], ticket["resume_condition"]):
                    for term in ("0,487 L", "481 mL", "0,493 L", "chốt một lần"):
                        self.assertIn(term, text)

    def test_one_dated_promise(self):
        for profile, day in (("missing_right", 11), ("right_expired", 16)):
            with self.subTest(profile=profile):
                reply = advise(fixture(profile, True))["customer_reply"]
                for term in ("trang 5 dòng NK", "revision", "quyền", "sau lệnh KB", "vạch chia hồ", "gài lẫy ở khe dưới", "FT-35"):
                    self.assertIn(term, reply)
                self.assertEqual(reply.lower().count("tôi sẽ báo"), 1)
                self.assertNotIn("Tôi chỉ báo lại khi", reply)
                self.assertEqual(reply.count(f"ngày {day} tháng 8"), 1)

    def test_decisions_sources_and_scopes(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=req["records"][::-1])))
                    numeric = [c for c in out["claims"] if c["calculation"]]
                    if profile in ("ready", "converted"):
                        claim, = numeric
                        self.assertEqual((claim["calculation"]["result"], claim["source_ids"]), ("481", ["NK", "GA"]))
                    else:
                        self.assertFalse(numeric)
                        self.assertNotRegex(out["customer_reply"], r"\b(?:0[,.])?(?:481|487|493)\s*(?:mL|L)\b")
                    for term in ("xanh rêu khi bóc màng", "67 g khi khô, đã tháo dây"):
                        self.assertEqual(term in out["customer_reply"], compound and profile != "denied")
                    if profile == "binding_note":
                        self.assertIn("rà soát", out["next_actions"][0]["resume_condition"])
                    if profile in ("pending_unsigned", "pending_wrong_lot", "wrong_unit"):
                        self.assertNotIn("xác thực dòng đã ký ghi 481 mL", out["next_actions"][0]["action"])


if __name__ == "__main__":
    unittest.main()
