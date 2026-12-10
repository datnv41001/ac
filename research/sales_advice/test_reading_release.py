"""DEV controls for signed reading reuse, unresolved notes and superseding stop orders."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_review_scope.py")))
base, edit, advise = helpers["base"], helpers["edit"], helpers["advise"]
PROFILES = ("current", "alternate", "locator_and_review", "revision_and_review", "both_fields",
            "question_stop", "reversed_clauses", "separate_notes", "only_one_permit", "no_mass",
            "stopped_then_renewed", "later_order", "on_order_day", "future_order", "replacement",
            "other_mark", "other_lot", "missing_new_position", "actual_dispute", "uncertain_grant", "denied")


def fixture(profile, compound):
    name, variant, sku = "Bình chia mực lót", "bản quai thấp", "TR-59"
    setup, lot, mark = "gài chốt ở nấc giữa", "KB-48", "chia mực"
    day = 12 if profile == "on_order_day" else 15

    def record(code, field, value, unit, text, part=setup):
        row = base["row"](code, field, value, unit, sku=sku, scope=f"{name}, {variant}, {part}")
        return edit(row, document=f"Sổ {code}", revision="C5", locator=f"trang 4 dòng {code}", excerpt=text)

    def reading(code, field, value, symbol, note=""):
        return record(code, field, value, symbol,
                      f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 4 cho {name} {variant}, đợt {lot}. "
                      f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {symbol}." + note)

    def grant(code, start, level=mark, batch=lot):
        return record(code, "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                      f"Từ ngày {start} tháng 4 đến hết ngày 20 tháng 4, cho đợt {batch}, cho phép dùng lại số đo "
                      f"ở vạch {level} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")

    def order(code, start):
        return record(code, "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                      f"Lệnh ngày {start} tháng 4: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}.")

    prefix = " Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu "
    suspend = " Ngừng dùng kết luận PH cho tới khi có xác minh."
    question = prefix + "BT?"
    note = prefix + "BT."
    if profile == "current":
        note = prefix + "này."
    elif profile in ("locator_and_review", "revision_and_review", "both_fields"):
        note += prefix + "JF."
    elif profile in ("question_stop", "only_one_permit", "no_mass", "stopped_then_renewed"):
        note = question + suspend
    elif profile == "reversed_clauses":
        note = suspend + question
    elif profile in ("separate_notes", "uncertain_grant"):
        note = question
    docs = [reading("PH", "dung tích bình", "684", "mL"),
            edit(reading("LC", "dung tích và khối lượng", "0,676", "L", note), raw_value="0,678"),
            order("DE", 4), grant("BT", 6),
            record("CN", "màu nắp", "xanh lam", "", "Nắp màu xanh lam khi đã bóc màng.", "nắp"),
            record("VG", "khối lượng đai", "54", "g", "Đai nặng 54 g khi khô, đã gỡ móc.", "đai")]
    if profile != "no_mass":
        docs.append(edit(reading("YK", "dung tích bình", "679", "g"), raw_value="681", raw_unit="mL"))
    if profile == "separate_notes":
        docs.append(reading("HF", "dung tích và khối lượng", "676", "mL", suspend))
    if profile not in ("current","only_one_permit"):
        j = grant("JF", 9)
        if profile in ("locator_and_review","both_fields"):
            j = edit(j, locator="chưa ghi")
        if profile in ("revision_and_review","both_fields"):
            j = edit(j, revision="chưa ghi")
        docs.append(j)
    if profile in ("later_order","on_order_day","replacement","other_mark","other_lot","missing_new_position",
                   "actual_dispute","future_order","stopped_then_renewed"):
        docs.append(order("KD", 16 if profile == "future_order" else 12))
    if profile in ("replacement","other_mark","other_lot","missing_new_position","stopped_then_renewed"):
        renewal = grant("NT", 13, "chia phụ" if profile == "other_mark" else mark, "KB-62" if profile == "other_lot" else lot)
        docs.append(edit(renewal, locator="chưa ghi") if profile == "missing_new_position" else renewal)
    if profile == "actual_dispute":
        docs.append(reading("EX", "dung tích bình", "691", "mL"))
    query = f"{name} {variant} ({sku}), đợt {lot}, ngày {day}/4. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        query += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](query, docs), case_id=f"DEV-PRIMING-{profile}-{int(compound)}")
    if profile == "denied":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class ReadingReleaseTests(unittest.TestCase):
    def test_customer_can_choose_between_review_and_trace(self):
        for profile, fields in (("locator_and_review", ("vị trí",)), ("revision_and_review", ("revision",)),
                                ("both_fields", ("revision","vị trí"))):
            with self.subTest(profile=profile):
                reply = advise(fixture(profile, False))["customer_reply"]
                self.assertEqual(reply.count("Tôi sẽ báo"), 1)
                for word in ("rà soát BT","hoặc","JF","rà soát JF","ngày 15 tháng 4",*fields):
                    self.assertIn(word, reply)

    def test_known_stop_survives_an_open_question(self):
        for profile in ("question_stop", "reversed_clauses", "separate_notes", "only_one_permit", "no_mass",
                        "stopped_then_renewed"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                t, = out["next_actions"]
                for text in (out["customer_reply"], t["action"], t["resume_condition"]):
                    for word in ("BT?", "LC", "PH", "văn bản", "độc lập", "ngày 15 tháng 4"):
                        self.assertIn(word, text)
                    self.assertNotIn("phân xử", text)
                    self.assertNotIn("YK", text)
                if profile == "separate_notes":
                    self.assertIn("HF", t["action"])
                if profile == "stopped_then_renewed":
                    self.assertIn("NT", t["resume_condition"])

    def test_stopped_permissions_leave_verified_reading_intact(self):
        for profile in ("later_order","on_order_day","other_mark","other_lot","missing_new_position"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                t, = out["next_actions"]
                for text in (out["customer_reply"], t["resume_condition"], t["action"]):
                    for word in ("PH", "KD", "ngày 12 tháng 4"):
                        self.assertIn(word, text)
                    self.assertNotIn("YK", text)
                    self.assertNotIn("phân xử", text)
                for field in ("action","resume_condition"):
                    for word in ("PH · Sổ PH · C5 · trang 4 dòng PH", "LC", "rà soát BT"):
                        self.assertIn(word, t[field])
                    if profile=="missing_new_position":
                        self.assertIn("vị trí điều khoản mở lại trên văn bản NT",t[field])

    def test_volume_claims_policy_and_independent_attributes(self):
        expected = {"current":"BT", "alternate":"JF", "future_order":"JF", "replacement":"NT"}
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req,records=list(reversed(req["records"])))))
                    volumes = [c for c in out["claims"] if c["calculation"]]
                    if profile in expected:
                        c, = volumes
                        self.assertEqual(c["source_ids"], ["PH",expected[profile]])
                        self.assertEqual(c["calculation"]["result"],"684")
                    else:
                        self.assertFalse(volumes)
                        self.assertNotRegex(out["customer_reply"], r"\b(?:684|691|0,676)\s*(?:mL|L)\b")
                    for attr in ("xanh lam khi đã bóc màng","54 g khi khô, đã gỡ móc"):
                        self.assertEqual(attr in out["customer_reply"], compound and profile!="denied")
                    if profile=="actual_dispute":
                        for value in ("684 mL","691 mL"):
                            self.assertIn(value,out["next_actions"][0]["action"])


if __name__ == "__main__":
    unittest.main()
