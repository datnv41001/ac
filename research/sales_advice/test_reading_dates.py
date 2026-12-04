"""Public DEV for a dye bath, with dated permissions and signed measurements."""
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
edit = common["edit"]
base = common["common"]
advise = base["engine"].advise
MARK, SETUP, SKU = "pha chàm", "khép van ở nấc giữa", "NT-86"
PROFILES = ("dates", "short", "reversed", "later_grant", "later_stop", "later_measure", "invalid_day",
            "foreign", "superseded", "both_exclusions", "unrelated", "replacement", "other_setup",
            "both_blocked", "range", "other_choice", "extra_day", "both_requested", "both_cross_stop")


def fixture(profile, compound):
    product, variant, batch = "Bồn pha sợi", "bản gờ cong", "UV-34"
    def row(sid, field, value, unit, wording, scope=SETUP, **changes):
        record = base["row"](sid, field, value, unit, sku=SKU, scope=f"{product}, {variant}, {scope}")
        return edit(record, document="Nhật ký " + sid, revision="C7", locator="mục 4, dòng " + sid,
                    excerpt=wording, **changes)
    date_text = {
        "short": "ngày 25 hoặc 26/4", "reversed": "ngày 26 tháng 4 hoặc ngày 25 tháng 4",
        "invalid_day": "ngày 25 tháng 4 hoặc ngày 31 tháng 4",
        "range": "từ ngày 25 tháng 4 đến ngày 26 tháng 4",
        "other_choice": "ngày 25 tháng 4 hoặc ngày 26 tháng 4 hoặc tuần sau",
        "extra_day": "ngày 25 tháng 4 hoặc ngày 26 tháng 4, cũng có thể ngày 29 tháng 4",
        "both_requested": "25 và 26/4", "both_cross_stop": "ngày 25 tháng 4 và ngày 26 tháng 4",
    }.get(profile, "ngày 25 tháng 4 hoặc ngày 26 tháng 4")
    if profile in ("foreign", "superseded", "both_exclusions", "unrelated", "replacement", "other_setup"):
        date_text = "ngày 25 tháng 4"
    question = (f"{product} {variant} ({SKU}), lô {batch}, {date_text}. "
                f"Khi {SETUP}, ở vạch {MARK} là bao nhiêu mL?")
    if compound:
        question += " Tôi cũng cần màu của móc bên và khối lượng của rọ sợi rời."
    grant_day = 26 if profile == "later_grant" else 10
    measure_day = 26 if profile == "later_measure" else 8
    reading = row("PX", "dung tích bồn pha", "863", "mL",
                  f"Catalog đã đối soát và ký phát hành kết luận ngày {measure_day} tháng 4 cho "
                  f"{product.lower()} {variant}, đợt {batch}. Khi {SETUP}, dung tích bồn pha đến vạch {MARK} được chốt là 0,863 L.")
    rows = [row("CX", "màu móc bên", "tím nhạt", "",
                "Móc bên có mặt hướng về giá màu tím nhạt. Màu này chỉ áp dụng cho mặt đó, khi lớp giấy đã bóc.", "móc bên"),
            row("LX", "khối lượng rọ sợi rời", "62", "g",
                "Rọ sợi rời nặng 62 g khi khô, đã tháo quai inox.", "rọ sợi rời"),
            row("NX", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                f"Từ ngày 3 tháng 4, đợt {batch}, đình chỉ dùng số đo tại vạch xả và vạch {MARK} khi {SETUP}.")]
    if profile != "both_blocked":
        rows.append(row("QX", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                        f"Từ ngày {grant_day} tháng 4, cho đợt {batch}, cho phép dùng lại số đo ở vạch {MARK} khi {SETUP}. "
                        "Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."))
    if profile in ("later_stop", "both_cross_stop"):
        rows.append(row("ZX", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                        f"Lệnh ngày 26 tháng 4: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {batch} khi {SETUP}."))
    if profile in ("foreign", "both_exclusions", "unrelated", "other_setup"):
        reading = edit(reading, sku="NT-68")
    if profile in ("superseded", "replacement", "both_exclusions"):
        reading = edit(reading, state="superseded")
    if profile == "unrelated":
        reading = edit(reading, excerpt=reading["excerpt"].replace(MARK, "nhuộm thô"))
    if profile == "other_setup":
        reading = edit(reading, scope=reading["scope"].replace(SETUP, "khép van ở nấc cuối"))
    if profile == "replacement":
        rows.append(edit(reading, source_id="RX", state="current", revision="C8"))
    req = base["input_for"](question, rows + [reading])
    req["case_id"] = f"DEV-DYEBATH-{profile}-{int(compound)}"
    return req


class ReadingDatesTests(unittest.TestCase):
    def test_scope_admission_on_each_day(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=req["records"][::-1])))
                    ready = profile in ("dates", "short", "reversed", "replacement", "both_requested", "range", "extra_day")
                    partial_day = profile in ("both_cross_stop","later_grant","later_stop","later_measure","invalid_day","other_choice")
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if compound or partial_day else "HOLD")
                    reply = out["customer_reply"]
                    self.assertEqual("863 mL" in reply, ready or partial_day)
                    self.assertEqual("tím nhạt" in reply, compound)
                    self.assertEqual("62 g" in reply, compound)
                    action, = out["next_actions"]
                    if ready:
                        self.assertEqual(action["role"], "sales")
                        if profile != "replacement":
                            for day in (25, 26):
                                self.assertIn(f"ngày {day} tháng 4", reply)
                        if profile == "extra_day":
                            self.assertIn("ngày 29 tháng 4",reply)
                    elif profile in ("invalid_day", "other_choice"):
                        self.assertEqual(action["role"], "customer")
                        self.assertIn("31 tháng 4" if profile=="invalid_day" else "tuần sau",action["action"])
                        self.assertNotIn("cấu hình", action["action"])
                        self.assertIn("ngày 25 tháng 4",out["claims"][0]["text"])
                        self.assertEqual("ngày 26 tháng 4" in out["claims"][0]["text"],profile=="other_choice")
                    elif profile == "both_blocked":
                        self.assertEqual(action["role"], "catalog_owner")
                        self.assertNotIn("lấy phiếu đo", action["action"])
                    elif partial_day:
                        stop = profile in ("both_cross_stop","later_stop")
                        admitted, withheld = (25,26) if stop else (26,25)
                        self.assertIn(f"ngày {admitted} tháng 4: 863 mL",reply)
                        self.assertNotIn(f"ngày {withheld} tháng 4",out["claims"][0]["text"])
                        self.assertEqual(action["role"],"catalog_owner")
                        self.assertIn(f"ngày {withheld} tháng 4",action["resume_condition"])
                        if stop:
                            self.assertIn("ZX",action["resume_condition"])
                        if profile == "later_measure":
                            self.assertIn("Quyền dùng lại đúng phạm vi đã có.",action["action"])
                        else:
                            self.assertIn("Phiếu đo đúng phạm vi đã có.",action["action"])

    def test_excluded_evidence_is_only_on_catalog_ticket(self):
        for profile in ("foreign", "superseded", "both_exclusions", "unrelated", "other_setup", "replacement"):
            with self.subTest(profile=profile):
                req = fixture(profile, True)
                out = advise(req)
                action, = out["next_actions"]
                trace = "PX · Nhật ký PX · C7 · mục 4, dòng PX"
                relevant = profile in ("foreign", "superseded", "both_exclusions")
                self.assertEqual(trace in action["action"], relevant)
                self.assertEqual("NT-68" in action["action"], profile in ("foreign", "both_exclusions"))
                self.assertEqual("đã bị thay thế" in action["action"], profile in ("superseded", "both_exclusions"))
                self.assertNotIn(trace, out["customer_reply"])
                self.assertNotIn("PX", {sid for c in out["claims"] for sid in c["source_ids"]})
                if relevant:
                    self.assertIn("Quyền dùng lại đúng phạm vi đã có", action["action"])


if __name__ == "__main__":
    unittest.main()
