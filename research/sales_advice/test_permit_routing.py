"""DEV dossier for individually reviewed permits and competing signed volumes."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_review_scope.py")))
base, edit, advise = helpers["base"], helpers["edit"], helpers["advise"]
PROFILES = ("ready", "valid_alternate", "missing_locator", "missing_revision", "missing_both",
            "expired_unlocated", "foreign_unlocated", "pre_stop_unlocated", "no_grant", "dual_review",
            "two_notes_same_permit", "review_and_incomplete", "scope_question", "unknown_scope",
            "unclear_and_stopped", "signed_conflict", "conflict_reviewed_only", "equivalent",
            "new_stop", "renewed", "third_permit", "two_independent", "repeated_binding", "denied")


def fixture(profile, compound):
    product, variant, sku = "Bình định lượng hồ in", "bản cổ ngắn", "LS-67"
    setup, mark, lot = "gài vòng ở rãnh trên", "chia hồ", "AS-46"

    def record(code, field, value, unit, text, part=setup):
        row = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {part}")
        return edit(row, document=f"Phiếu {code}", revision="T4", locator=f"trang 7 dòng {code}", excerpt=text)

    def reading(code, field, value, unit, note=""):
        return record(code, field, value, unit,
                      f"Catalog đã đối soát và ký phát hành kết luận ngày 3 tháng 8 cho {product} {variant}, đợt {lot}. "
                      f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + note)

    def permit(code, begin, end, batch=lot):
        return record(code, "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                      f"Từ ngày {begin} tháng 8 đến hết ngày {end} tháng 8, cho đợt {batch}, cho phép dùng lại số đo "
                      f"ở vạch {mark} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")

    def order(code, day):
        return record(code, "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                      f"Lệnh ngày {day} tháng 8: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}.")

    review = " Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu "
    note = review + ("này." if profile == "ready" else "HU.")
    if profile in ("dual_review", "third_permit", "review_and_incomplete"):
        note += review + "DZ."
    if profile in ("scope_question", "unclear_and_stopped"):
        note = review + "HU?"
    if profile == "unclear_and_stopped":
        note += " Ngừng dùng kết luận VR cho tới khi có xác minh."
    if profile == "unknown_scope":
        note = " Cần đối chiếu ý nghĩa của điều khoản trước khi báo."
    docs = [reading("VR", "dung tích bình", "706", "mL"),
            edit(reading("FC", "dung tích và khối lượng", "0,701", "L", note), raw_value="0,702"),
            edit(reading("QX", "dung tích bình", "697", "g"), raw_value="694", raw_unit="mL"),
            order("KS", 5),
            record("CN", "màu nắp", "xám nhạt", "", "Nắp màu xám nhạt khi đã bóc màng.", "nắp"),
            record("DK", "khối lượng đai", "42", "g", "Đai nặng 42 g khi khô, đã gỡ móc.", "đai")]
    if profile != "no_grant":
        docs.append(permit("HU", 7, 19))
    if profile not in ("ready", "no_grant", "conflict_reviewed_only"):
        alternate = permit("DZ", 4 if profile == "pre_stop_unlocated" else 11,
                           11 if profile == "expired_unlocated" else 20,
                           "AS-49" if profile == "foreign_unlocated" else lot)
        if profile in ("missing_locator", "missing_both", "expired_unlocated", "foreign_unlocated",
                       "pre_stop_unlocated", "review_and_incomplete", "repeated_binding"):
            alternate = edit(alternate, locator="chưa ghi")
        if profile in ("missing_revision", "missing_both"):
            alternate = edit(alternate, revision="chưa ghi")
        docs.append(alternate)
    if profile in ("signed_conflict", "conflict_reviewed_only", "equivalent"):
        docs.append(reading("TS", "dung tích bình", "0,706" if profile=="equivalent" else "0,713", "L"))
    if profile in ("two_notes_same_permit", "repeated_binding"):
        docs.append(reading("FL", "dung tích và khối lượng", "702", "mL", review+"HU."))
    if profile in ("new_stop", "renewed"):
        docs.append(order("PF", 12))
    if profile in ("third_permit", "renewed", "two_independent"):
        docs.append(permit("NV", 13, 18))
    question = f"{product} {variant} ({sku}), đợt {lot}, ngày 14/8. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](question, docs), case_id=f"DEV-PASTE-{profile}-{int(compound)}")
    if profile == "denied":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class PermitRoutingTests(unittest.TestCase):
    def test_eligible_trace_repairs_are_alternatives(self):
        for profile, missing in (("missing_locator", "vị trí điều khoản"), ("missing_revision", "revision"),
                                 ("missing_both", "revision")):
            ticket, = advise(fixture(profile, False))["next_actions"]
            for field in ("action", "resume_condition"):
                with self.subTest(profile=profile, field=field):
                    text = ticket[field]
                    for word in ("hoặc", "HU", "DZ", missing, "VR", "FC"):
                        self.assertIn(word, text)
                    self.assertNotIn("Chỉ báo theo dòng đã xác thực với quyền HU", text)
        for profile in ("foreign_unlocated", "pre_stop_unlocated", "expired_unlocated"):
            self.assertNotIn("nếu chọn DZ", advise(fixture(profile, False))["next_actions"][0]["resume_condition"])

    def test_missing_named_permit_and_multiple_reviews(self):
        ticket, = advise(fixture("no_grant", False))["next_actions"]
        for field in ("action", "resume_condition"):
            for word in ("HU", "FC", "rà soát", "độc lập", "KS"):
                self.assertIn(word, ticket[field])
        for profile in ("dual_review", "unknown_scope", "scope_question", "review_and_incomplete"):
            out = advise(fixture(profile, False))
            for field in ("action", "resume_condition"):
                with self.subTest(profile=profile, field=field):
                    text = out["next_actions"][0][field]
                    for word in ("DZ", "HU", "FC", "hoặc"):
                        self.assertIn(word, text)
                    self.assertNotIn("quyền DZ, HU", text)
                    if profile == "review_and_incomplete":
                        self.assertIn("vị trí", text)
                        self.assertIn("rà soát DZ", text)
            if profile != "review_and_incomplete":
                self.assertNotIn("DZ, HU", out["customer_reply"])

    def test_one_reconciliation(self):
        for profile in ("signed_conflict", "conflict_reviewed_only"):
            out = advise(fixture(profile, False))
            for field in ("action", "resume_condition"):
                text = out["next_actions"][0][field]
                self.assertIn("706 mL", text)
                self.assertIn("0,713 L", text)
                self.assertEqual(text.count("đối soát"), 1)
                for term in ("revision", "vị trí", "HU"):
                    self.assertIn(term, text)
                for term in ("0,702", "QX ·", "697 g"):
                    self.assertNotIn(term, text)

    def test_multiple_notes_on_selected_permit(self):
        ticket, = advise(fixture("repeated_binding", False))["next_actions"]
        for field in ("action", "resume_condition"):
            text = ticket[field]
            route = next(part for part in text.split(" hoặc ") if "rà soát HU" in part)
            for doc in ("FC ·", "FL ·"):
                self.assertIn(doc, route)
            self.assertIn("vị trí điều khoản mở lại trên văn bản DZ", text)

    def test_decisions_and_provenance(self):
        permits = {"ready":"HU", "valid_alternate":"DZ", "equivalent":"DZ", "renewed":"NV",
                   "third_permit":"NV", "two_notes_same_permit":"DZ", "two_independent":"DZ"}
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=list(reversed(req["records"])))))
                    volumes = [c for c in out["claims"] if c["calculation"]]
                    if profile in permits:
                        claim, = volumes
                        self.assertEqual(claim["calculation"]["result"], "706")
                        self.assertEqual(set(claim["source_ids"]),
                                         ({"VR","TS"} if profile=="equivalent" else {"VR"}) | {permits[profile]})
                    else:
                        self.assertFalse(volumes)
                        self.assertNotRegex(out["customer_reply"], r"\b(?:706|713|0,713)\s*(?:mL|L)\b")
                    for token in ("xám nhạt khi đã bóc màng", "42 g khi khô, đã gỡ móc"):
                        self.assertEqual(token in out["customer_reply"], compound and profile != "denied")


if __name__ == "__main__":
    unittest.main()
