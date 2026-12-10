"""DEV cases for a real volume dispute and the separate authority to report it."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
PROFILES = (
    "post_stop", "without_mass", "absent_permit", "two_reviews", "third_reading",
    "new_permission", "missing_permit_position", "wrong_mark_permit", "future_stop",
    "equivalent", "equivalent_reopened", "other_batch_reopened", "single_reopened",
    "scope_question", "reading_stopped", "denied",
)


def fixture(profile, compound):
    name, variant, sku = "Bình định lượng men lót", "bản quai ngang", "AG-91"
    setup, mark, batch = "gài van ở nấc ngoài", "chia men", "VH-52"

    def row(code, field, value, unit, excerpt, part=setup):
        item = base["row"](code, field, value, unit, sku=sku, scope=f"{name}, {variant}, {part}")
        return edit(item, document="Phiếu " + code, revision="R8", locator="trang 5 dòng " + code,
                    excerpt=excerpt)

    def measured(code, field, value, unit, note="", lot=batch):
        statement = (f"Catalog đã đối soát và ký phát hành kết luận ngày 3 tháng 7 cho {name} {variant}, đợt {lot}. "
                     f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}.")
        return row(code, field, value, unit, statement + note)

    def permit(code, start, level=mark):
        return row(code, "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                   f"Từ ngày {start} tháng 7 đến hết ngày 21 tháng 7, cho đợt {batch}, cho phép dùng lại số đo "
                   f"ở vạch {level} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")

    def stop(code, day):
        return row(code, "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                   f"Lệnh ngày {day} tháng 7: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {batch} khi {setup}.")

    review = " Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu "
    note = review + ("RK?" if profile == "scope_question" else "RK.")
    if profile == "reading_stopped":
        note += " Ngừng dùng kết luận MA cho tới khi có xác minh."
    records = [
        measured("MA", "dung tích bình", "826", "mL"),
        edit(measured("BN", "dung tích và khối lượng", "809", "mL", note), raw_value="812"),
        stop("KL", 4), stop("HU", 18 if profile == "future_stop" else 11),
        permit("JB", 9),
        row("CV", "màu nắp", "đỏ gạch", "", "Nắp màu đỏ gạch khi đã bóc màng.", "nắp"),
        row("GT", "khối lượng đai", "38", "g", "Đai nặng 38 g khi khô, đã gỡ móc.", "đai"),
    ]
    if profile != "single_reopened":
        value = "0,826" if profile in ("equivalent", "equivalent_reopened") else "0,834"
        lot = "VH-57" if profile == "other_batch_reopened" else batch
        records.append(measured("UV", "dung tích bình", value, "L", lot=lot))
    if profile != "absent_permit":
        records.append(permit("RK", 6))
    if profile != "without_mass":
        records.append(edit(measured("CY", "dung tích bình", "807", "g"), raw_value="813", raw_unit="mL"))
    if profile == "third_reading":
        records.append(measured("SZ", "dung tích bình", "829", "mL"))
    if profile == "two_reviews":
        records.append(measured("FL", "dung tích và khối lượng", "816", "mL", review + "JB."))
    if profile in ("new_permission", "missing_permit_position", "wrong_mark_permit",
                   "equivalent_reopened", "other_batch_reopened", "single_reopened"):
        grant = permit("XE", 12, "chia phụ" if profile == "wrong_mark_permit" else mark)
        records.append(edit(grant, locator="chưa ghi") if profile == "missing_permit_position" else grant)
    question = f"{name} {variant} ({sku}), đợt {batch}, ngày 16/7. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của nắp và khối lượng của đai."
    request = dict(base["input_for"](question, records), case_id=f"DEV-GLAZEBASE-{profile}-{int(compound)}")
    if profile == "denied":
        request["policy"] = dict(request["policy"], rules=[])
    return request


class SignedDisputeTests(unittest.TestCase):
    def test_customer_and_catalog_have_distinct_jobs(self):
        for profile in ("post_stop", "without_mass", "absent_permit", "two_reviews", "third_reading",
                        "missing_permit_position", "wrong_mark_permit"):
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    result = advise(fixture(profile, compound))
                    reply = result["customer_reply"]
                    for term in ("MA", "UV", "chưa thống nhất", "ngày 16 tháng 7", "HU ngày 11 tháng 7"):
                        self.assertIn(term, reply)
                    for term in ("BN", "CY", "826 mL", "0,834 L", "834 mL"):
                        self.assertNotIn(term, reply)
                    self.assertEqual(reply.count("Tôi sẽ báo"), 1)
                    ticket, = result["next_actions"]
                    self.assertEqual(ticket["role"], "catalog_owner")
                    for text in (ticket["action"], ticket["resume_condition"]):
                        self.assertEqual(text.count("đối soát"), 1)
                        for term in ("826 mL [MA · Phiếu MA · R8 · trang 5 dòng MA]",
                                     "0,834 L [UV · Phiếu UV · R8 · trang 5 dòng UV]",
                                     "giá trị, đơn vị, revision và vị trí", "ngày 16 tháng 7", "HU ngày 11 tháng 7",
                                     "chia men", "VH-52", "gài van ở nấc ngoài", "nếu chọn RK, rà soát RK theo BN"):
                            self.assertIn(term, text)
                        for term in ("CY", "809 mL", "812 mL", "807 g"):
                            self.assertNotIn(term, text)
                        if profile == "two_reviews":
                            self.assertIn("nếu chọn JB, rà soát JB theo FL", text)
                        if profile == "third_reading":
                            self.assertIn("829 mL [SZ · Phiếu SZ · R8 · trang 5 dòng SZ]", text)
                        if profile == "missing_permit_position":
                            self.assertIn("vị trí điều khoản mở lại trên văn bản XE", text)

    def test_active_right_does_not_resolve_dispute_and_note_cannot_clear_a_stop(self):
        for profile in ("new_permission", "future_stop", "scope_question", "reading_stopped"):
            with self.subTest(profile=profile):
                result = advise(fixture(profile, False))
                self.assertEqual(result["decision"], "HOLD")
                ticket, = result["next_actions"]
                for text in (ticket["action"], ticket["resume_condition"]):
                    for term in ("826 mL", "0,834 L"):
                        self.assertIn(term, text)
                    if profile == "new_permission":
                        self.assertIn("XE", text)
                    if profile == "reading_stopped":
                        self.assertIn("MA", text)
                        self.assertIn("dùng lại", text)

    def test_decisions_sources_and_question_order(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    result = advise(req)
                    self.assertEqual(result, advise(dict(req, records=list(reversed(req["records"])))))
                    publishable = profile in ("equivalent_reopened", "other_batch_reopened", "single_reopened")
                    expected = "ANSWER" if publishable else "PARTIAL" if compound and profile != "denied" else "HOLD"
                    self.assertEqual(result["decision"], expected)
                    volumes = [c for c in result["claims"] if c["calculation"]]
                    if publishable:
                        volume, = volumes
                        self.assertEqual(volume["calculation"]["result"], "826")
                        self.assertIn("XE", volume["source_ids"])
                    else:
                        self.assertFalse(volumes)
                    for term in ("đỏ gạch khi đã bóc màng", "38 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in result["customer_reply"], compound and profile != "denied")


if __name__ == "__main__":
    unittest.main()
