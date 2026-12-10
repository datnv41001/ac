"""Synthetic DEV for source substitutions and independent review of a dated grant."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_review_scope.py")))
base, edit, advise = helpers["base"], helpers["edit"], helpers["advise"]
PROFILES = (
    "ready", "mass_ml", "mass_l", "mass_other", "mass_only", "pending",
    "replacement", "replacement_missing", "replacement_expired", "replacement_wrong_lot",
    "both", "grant_first", "three_reviews", "grant_only", "line_only",
    "expired", "expiry_boundary", "pending_no_grant", "expired_dispute", "denied",
)


def fixture(profile, compound):
    product, variant, sku = "Bình chia màu nước", "bản miệng loe", "MK-61"
    setup, mark, lot = "gài khóa ở rãnh ngoài", "pha màu", "LD-53"

    def row(code, field, value, unit, text, component=setup):
        record = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {component}")
        return edit(record, document=f"Sổ {code}", revision="R4", locator=f"trang 7 ô {code}", excerpt=text)

    def reading(code, field, value, unit, batch=lot, note=""):
        text = (f"Catalog đã đối soát và ký phát hành kết luận ngày 3 tháng 11 cho {product} {variant}, đợt {batch}. "
                f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + note)
        return row(code, field, value, unit, text)

    mass = profile.startswith("mass_")
    single = reading("TR", "dung tích bình", "694", "g" if mass else "mL")
    if profile not in ("ready", "expiry_boundary", "denied"):
        single = edit(single, locator="chưa ghi", raw_value="đang tra")
    if mass and profile != "mass_only":
        value, unit = {"mass_ml": ("694", "mL"), "mass_l": ("0,694", "L"),
                       "mass_other": ("681", "mL")}[profile]
        single = edit(single, raw_value=value, raw_unit=unit)
    records = [single, row("ZS", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                           f"Lệnh ngày 6 tháng 11: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
               row("YW", "màu nắp", "tím nhạt", "", "Nắp màu tím nhạt khi đã gỡ màng.", "nắp"),
               row("NF", "khối lượng đai", "28", "g", "Đai nặng 28 g khi khô, đã tháo móc.", "đai")]
    if profile.startswith("replacement"):
        records[0] = edit(single, state="superseded")
        records.append(reading("JH", "dung tích bình", "694", "mL",
                               "LD-54" if profile=="replacement_wrong_lot" else lot))
    obligations = {
        "both": (("AZ","TR"), ("BM","PG")), "grant_first": (("AZ","PG"), ("BM","TR")),
        "three_reviews": (("AZ","TR"), ("BM","PG"), ("XC","TR")),
        "grant_only": (("AZ","PG"),), "line_only": (("AZ","TR"),),
    }.get(profile, (("AZ","FC-2"),))
    for code, target in obligations:
        note = f" Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu {target}."
        records.append(reading(code, "dung tích và khối lượng", "0,697" if profile=="expired_dispute" else "0,694", "L", note=note))
    if profile not in ("replacement_missing", "pending_no_grant"):
        end = 12 if profile in ("replacement_expired", "expired", "expired_dispute") else 16
        records.append(row("PG", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                           f"Từ ngày 9 tháng 11 đến hết ngày {end} tháng 11, cho đợt {lot}, cho phép dùng lại số đo ở vạch {mark} "
                           f"khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."))
    q = f"{product} {variant} ({sku}), đợt {lot}, ngày 16/11. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        q += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](q, records), case_id=f"DEV-WATERCOLOUR-{profile}-{int(compound)}")
    if profile=="denied":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class GrantFollowupTests(unittest.TestCase):
    def test_ticket_cites_cell_and_actual_signed_unit(self):
        for profile,printed in (("mass_ml","694 mL"), ("mass_l","0,694 L"), ("mass_other","681 mL")):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, True))
                task, = out["next_actions"]
                for term in ("ô số "+printed, "dòng ký 694 g","TR · Sổ TR · R4","đơn vị dung tích","thay thế"):
                    self.assertIn(term, task["action"])
                self.assertNotIn("694", out["customer_reply"])

    def test_standalone_condition_names_current_and_retired_source(self):
        for profile in ("replacement_missing","replacement_expired"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                text = out["next_actions"][0]["resume_condition"]
                for term in ("JH · Sổ JH · R4 · trang 7 ô JH","TR · Sổ TR · R4", "đã bị thay thế", "ZS","ngày 16 tháng 11"):
                    self.assertIn(term,text)
                self.assertNotIn("694",out["customer_reply"])

    def test_both_directives_then_one_date_check(self):
        for profile in ("both","grant_first","three_reviews"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                ticket, = out["next_actions"]
                for text in (ticket["action"],ticket["resume_condition"]):
                    reading_note,grant_note = ("BM","AZ") if profile=="grant_first" else ("AZ","BM")
                    primary, gate = text.split("Dù dùng dòng đo gốc hay nguồn đo thay thế")
                    self.assertIn(f"trang 7 ô {reading_note}",primary)
                    self.assertIn("trước khi dùng TR",primary)
                    if profile=="three_reviews":
                        self.assertIn("trang 7 ô XC",primary)
                    self.assertNotIn("kiểm quyền",primary)
                    for term in (f"trang 7 ô {grant_note}", "trang 7 ô PG", "rà soát", "ngày 16 tháng 11"):
                        self.assertIn(term,gate)
                    self.assertEqual(text.count("kiểm quyền"),1)

    def test_one_followup_keeps_scope_and_does_not_hide_dispute(self):
        reply = advise(fixture("expired",True))["customer_reply"]
        self.assertEqual(reply.count("ngày 12 tháng 11"),1)
        self.assertEqual(reply.count("ngày 16 tháng 11"),1)
        for word in ("vị trí","xác thực","TR","quyền","ZS","pha màu","gài khóa ở rãnh ngoài","LD-53"):
            self.assertIn(word,reply)
        dispute = advise(fixture("expired_dispute",False))["customer_reply"]
        self.assertIn("AZ",dispute)

    def test_answers_permissions_independent_parts_and_order(self):
        for profile in PROFILES:
            for compound in (False,True):
                with self.subTest(profile=profile,compound=compound):
                    req=fixture(profile,compound)
                    out=advise(req)
                    self.assertEqual(out,advise(dict(req,records=list(reversed(req["records"])))))
                    claims=[c for c in out["claims"] if c["calculation"]]
                    if profile in ("ready","replacement","expiry_boundary"):
                        c,=claims
                        self.assertEqual(c["source_ids"],["JH" if profile=="replacement" else "TR","PG"])
                        self.assertEqual(c["calculation"]["result"],"694")
                    else:
                        self.assertFalse(claims)
                        self.assertNotIn("694",out["customer_reply"])
                    for term in ("tím nhạt khi đã gỡ màng","28 g khi khô, đã tháo móc"):
                        self.assertEqual(term in out["customer_reply"],compound and profile!="denied")


if __name__ == "__main__":
    unittest.main()
