"""Technical DEV for routing work to the owner of a measurement, grant or note."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_review_scope.py")))
base, edit, advise = helpers["base"], helpers["edit"], helpers["advise"]
PROFILES = ("ready", "last_day", "missing_grant", "expired", "wrong_mark_grant", "later_stop", "foreign",
            "no_locator", "no_revision", "neither_reference", "unlocated_mismatch", "source_stop",
            "grant_review", "source_question", "grant_question", "both_reviews", "unknown_clause",
            "actual_dispute", "equivalent_substitute", "substitute_missing_grant", "grant_with_alternative",
            "retired", "denied")


def fixture(profile, compound):
    product, variant, sku = "Bình rót dầu bóng", "bản vòi gấp", "BQ-75"
    setup, mark, lot = "gài van ở rãnh giữa", "chia dầu", "DB-64"

    def row(code, field, value, unit, text, component=setup):
        item = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {component}")
        return edit(item, document=f"Sổ {code}", revision="H6", locator=f"trang 8 ô {code}", excerpt=text)

    def reading(code, field, value, unit, batch=lot, note=""):
        text = (f"Catalog đã đối soát và ký phát hành kết luận ngày 3 tháng 2 cho {product} {variant}, đợt {batch}. "
                f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + note)
        return row(code, field, value, unit, text)

    signed = reading("SA", "dung tích bình", "632", "mL", "DB-69" if profile == "foreign" else lot)
    if profile in ("no_locator", "neither_reference", "unlocated_mismatch"):
        signed = edit(signed, locator="chưa ghi")
    if profile in ("no_revision", "neither_reference"):
        signed = edit(signed, revision="chưa ghi")
    if profile == "unlocated_mismatch":
        signed = edit(signed, raw_value="628")
    if profile == "retired":
        signed = edit(signed, state="superseded")
    stop = " Ngừng dùng kết luận SA cho tới khi có xác minh."
    review = " Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu "
    note = {"source_stop": stop, "equivalent_substitute": stop, "substitute_missing_grant": stop,
            "grant_review": review+"RH.", "grant_with_alternative": review+"RH.", "source_question": review+"SA?",
            "grant_question": review+"RH?", "both_reviews": stop+review+"RH.",
            "unknown_clause": " Cần kiểm tra nghĩa của điều khoản trước khi báo."}.get(profile, review+"ZT-4.")
    mixed = edit(reading("QT", "dung tích và khối lượng", "0,615", "L", note=note), raw_value="0,619")
    docs = [signed, mixed, edit(reading("EH", "dung tích bình", "615", "g"), raw_value="609", raw_unit="mL"),
            row("LK", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                f"Lệnh ngày 4 tháng 2: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
            row("AD", "màu nắp", "vàng nhạt", "", "Nắp màu vàng nhạt khi đã bóc màng.", "nắp"),
            row("CZ", "khối lượng đai", "39", "g", "Đai nặng 39 g khi khô, đã gỡ móc.", "đai")]
    if profile not in ("missing_grant", "substitute_missing_grant"):
        end = 11 if profile == "last_day" else 9 if profile == "expired" else 18
        grant_mark = "rót phụ" if profile == "wrong_mark_grant" else mark
        docs.append(row("RH", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                        f"Từ ngày 6 tháng 2 đến hết ngày {end} tháng 2, cho đợt {lot}, cho phép dùng lại số đo ở vạch {grant_mark} "
                        f"khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."))
    if profile == "actual_dispute":
        docs.append(reading("BD", "dung tích bình", "637", "mL"))
    if profile in ("equivalent_substitute", "substitute_missing_grant", "grant_with_alternative"):
        docs.append(reading("BD", "dung tích bình", "0,632", "L"))
    if profile == "later_stop":
        docs.append(row("NF", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                        f"Lệnh ngày 10 tháng 2: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."))
    q = f"{product} {variant} ({sku}), đợt {lot}, ngày 11/2. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        q += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](q, docs), case_id=f"DEV-VARNISH-{profile}-{int(compound)}")
    if profile == "denied":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class SignedBasisTests(unittest.TestCase):
    def test_scope_before_clearance(self):
        for profile in ("missing_grant", "expired", "wrong_mark_grant", "later_stop", "foreign"):
            with self.subTest(profile=profile):
                task, = advise(fixture(profile, False))["next_actions"]
                self.assertIn("SA · Sổ SA · H6 · trang 8 ô SA", task["resume_condition"])
                self.assertIn("ngày 11 tháng 2", task["resume_condition"])
                if profile == "foreign":
                    for field in ("action", "resume_condition"):
                        self.assertIn("DB-69", task[field])
                        self.assertIn("DB-64", task[field])
                if profile == "later_stop":
                    self.assertIn("NF", task["resume_condition"])

    def test_authenticate_existing_line_only(self):
        for profile in ("no_locator", "no_revision", "neither_reference"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                ticket, = out["next_actions"]
                for text in (out["customer_reply"], ticket["action"], ticket["resume_condition"]):
                    self.assertIn("SA", text)
                    self.assertIn("RH", text)
                    self.assertNotIn("QT", text)
                    self.assertNotIn("EH", text)
                if profile != "no_revision":
                    self.assertIn("vị trí", ticket["resume_condition"])
                if profile != "no_locator":
                    self.assertIn("revision", ticket["resume_condition"])

    def test_only_the_bound_document_needs_review(self):
        for profile in ("source_stop", "grant_review", "source_question", "grant_question", "both_reviews"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, True))
                task, = out["next_actions"]
                for text in (out["customer_reply"], task["action"], task["resume_condition"]):
                    for doc in ("SA", "QT", "RH"):
                        self.assertIn(doc, text)
                    self.assertNotIn("EH", text)
                    self.assertNotIn("0,615", text)
                if profile in ("source_stop", "both_reviews"):
                    self.assertIn("được dùng lại", task["resume_condition"])
                if profile in ("grant_review", "both_reviews"):
                    self.assertIn("rà soát", task["resume_condition"])
                    self.assertIn("đổi nguồn đo", task["resume_condition"])
                if "question" in profile:
                    self.assertIn("ngoài phạm vi", task["resume_condition"])

    def test_claims_and_reordered_inputs(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=list(reversed(req["records"])))))
                    volumes = [c for c in out["claims"] if c["calculation"]]
                    if profile in ("ready", "last_day", "equivalent_substitute"):
                        basis = "BD" if profile == "equivalent_substitute" else "SA"
                        self.assertEqual([(c["calculation"]["result"], c["source_ids"]) for c in volumes],
                                         [("632", [basis, "RH"])])
                    else:
                        self.assertFalse(volumes)
                        self.assertNotRegex(out["customer_reply"], r"(609|615|619|628|632|637)\s*(mL|L|g)")
                    for attr in ("vàng nhạt khi đã bóc màng", "39 g khi khô, đã gỡ móc"):
                        self.assertEqual(attr in out["customer_reply"], compound and profile != "denied")

    def test_substitute_carries_its_own_reference_and_shared_grant(self):
        waiting, = advise(fixture("substitute_missing_grant", False))["next_actions"]
        self.assertIn("BD · Sổ BD · H6 · trang 8 ô BD", waiting["resume_condition"])
        self.assertNotIn("trang 8 ô SA", waiting["resume_condition"])
        reviewed, = advise(fixture("grant_with_alternative", False))["next_actions"]
        self.assertIn("khi đổi nguồn đo mà vẫn dùng RH", reviewed["resume_condition"])
        self.assertNotIn("phân xử", reviewed["action"])


if __name__ == "__main__":
    unittest.main()
