"""Synthetic DEV for a dye dispenser. Dates, rights and observations vary independently."""
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = common["common"], common["edit"]
advise = base["engine"].advise
MARK, OTHER, SETUP, LOT = "chiết màu", "vệ sinh", "lắp van ở rãnh trong", "GL-38"
PROFILES = (
    "citation", "reverse_citation", "expires", "missing_reading", "wrong_mark",
    "wrong_live", "renewed", "stop_again", "different_batch", "future_reading",
    "missing_both", "valid", "two_unknowns", "two_fixed_date", "both_requested",
    "single_mark", "other_negation", "future_only", "both_confirmed", "explicit_color", "mixed_metric",
)


def fixture(profile, compound):
    def row(key, field, value, unit, excerpt, scope=SETUP):
        r = base["row"](key, field, value, unit, sku="UV-46", scope="Bồn chia nước màu, bản đáy vát, "+scope)
        return edit(r, document="Sổ "+key, revision="K5", locator="trang 6 ô "+key, excerpt=excerpt)

    def stop(key, day):
        return row(key, "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                   f"Lệnh ngày {day} tháng 5: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {LOT} khi {SETUP}.")

    def permit(key, first, mark=MARK, last=None, lot=LOT):
        limit = f" đến hết ngày {last} tháng 5" if last else ""
        return row(key, "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                   f"Từ ngày {first} tháng 5{limit}, cho đợt {lot}, cho phép dùng lại số đo ở vạch {mark} khi {SETUP}. "
                   "Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")

    lot = "GL-55" if profile=="different_batch" else LOT
    other_mark = profile in ("wrong_mark","wrong_live")
    limited = profile not in ("citation","reverse_citation","missing_both","wrong_live")
    reopen = permit("LF",18, OTHER if other_mark else MARK, 18 if limited else None, lot)
    if profile in ("citation","reverse_citation","missing_both"):
        reopen = edit(reopen, locator="chưa rõ")
    rows = [stop("GI",1),permit("UA",4),stop("NP",16),reopen,
            row("MX","màu móc dưới","tím nhạt","",
                "Móc dưới có mặt hướng về giá màu tím nhạt. Màu này chỉ áp dụng cho mặt đó, khi lớp giấy đã bóc.","móc dưới"),
            row("TU","khối lượng ống rời","45","g",
                "Ống rời nặng 45 g khi khô, đã tháo chốt nhôm.","ống rời")]
    if profile not in ("missing_reading","missing_both"):
        signed = 20 if profile=="future_reading" else 3
        rows.append(row("QN","dung tích bồn màu","641","mL",
                        f"Catalog đã đối soát và ký phát hành kết luận ngày {signed} tháng 5 cho bồn chia nước màu bản đáy vát, đợt {LOT}. "
                        f"Khi {SETUP}, dung tích bồn màu đến vạch {MARK} được chốt là 0,641 L."))
    if profile=="renewed":
        rows.append(permit("LH",19))
    if profile=="stop_again":
        rows.append(stop("VZ",19))
    dates = {"citation":"từ 15 đến 18/5", "reverse_citation":"ngày 18, 17 và 16/5",
             "two_unknowns":"15/5 trở về trước", "both_requested":"15/5 trở về trước",
             "two_fixed_date":"ngày 15/5", "single_mark":"15/5 trở về trước",
             "valid":"ngày 18/5", "missing_both":"ngày 18/5","future_only":"ngày 17/5",
             "both_confirmed":"từ 15 đến 18/5", "explicit_color":"ngày 18/5", "mixed_metric":"ngày 18/5"}
    neg = profile in ("two_unknowns","two_fixed_date","both_requested","single_mark","other_negation")
    marks = MARK
    if profile in ("two_unknowns","two_fixed_date","other_negation"):
        marks += " hoặc vạch "+OTHER
    elif profile in ("both_requested","both_confirmed"):
        marks += " và vạch "+OTHER
    setup = "không "+SETUP if neg else SETUP
    question = (f"Bồn chia nước màu bản đáy vát (UV-46), lô {LOT}, {dates.get(profile,'ngày 19/5')}. "
                f"Khi {setup}, đến vạch {marks} là bao nhiêu mL?")
    if profile=="other_negation":
        question = question.replace("Khi không", "Khi ước tính không")
    if profile=="explicit_color":
        question = question.replace("Khi ", "Cho biết màu của thân bồn. Khi ")
    if profile=="mixed_metric":
        rows = [edit(r,field="dung tích và khối lượng",excerpt=r["excerpt"].replace("dung tích bồn màu", "dung tích và khối lượng"))
                if r["source_id"]=="QN" else r for r in rows]
    if compound:
        question += " Tôi cũng cần màu của móc dưới và khối lượng của ống rời."
    return dict(base["input_for"](question,rows),case_id=f"DEV-DYE-{profile}-{int(compound)}")


class DatedFollowupTests(unittest.TestCase):
    def test_separate_permissions_cover_each_blocked_day(self):
        for profile in ("citation","reverse_citation"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile,False))
                promises = [s for s in out["customer_reply"].split(". ") if "Catalog" in s]
                self.assertTrue(any(all(t in s for t in ("NP","quyền","ngày 16 tháng 5","ngày 17 tháng 5")) for s in promises))
                self.assertTrue(any(all(t in s for t in ("LF","vị trí","ngày 18 tháng 5")) for s in promises))

    def test_expired_right_vs_another_mark(self):
        for profile in ("expires","missing_reading","wrong_mark","stop_again"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                reply = out["customer_reply"]
                self.assertNotIn("Văn bản mở lại chưa có hiệu lực sau lệnh ngừng mới nhất.", reply)
                self.assertIn("ngày 18 tháng 5", reply)
                ticket, = out["next_actions"]
                if profile=="wrong_mark":
                    for tok in ("LF", "vạch vệ sinh", "ngày 18 tháng 5", "vạch chiết màu"):
                        self.assertIn(tok, reply)
                        self.assertIn(tok, ticket["action"])
                    self.assertIn("LF · Sổ LF · K5 · trang 6 ô LF", ticket["action"])
                if profile=="stop_again":
                    self.assertIn("VZ", ticket["resume_condition"])

    def test_last_promise_requires_both_pieces_of_evidence(self):
        for profile in ("missing_reading","future_reading","missing_both"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                final = out["customer_reply"].rstrip(".").split(". ")[-1]
                for tok in ("phiếu đo", "đã ký", "quyền", "ngày", "NP"):
                    self.assertIn(tok,final)
                self.assertFalse(out["claims"])
                if profile=="missing_both":
                    self.assertIn("vị trí điều khoản", out["customer_reply"])

    def test_ask_for_the_actual_unresolved_selectors(self):
        for profile in ("two_unknowns","two_fixed_date","both_requested","single_mark"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, True))
                a, = out["next_actions"]
                self.assertEqual(a["role"],"customer")
                self.assertIn("vị trí",a["action"])
                self.assertIn("van",a["action"])
                self.assertNotRegex(a["action"],"đợt|ngày kết thúc|phạm vi")
                self.assertEqual("ngày bắt đầu" in a["action"],profile!="two_fixed_date")
                choice = profile in ("two_unknowns","two_fixed_date")
                self.assertEqual("cả hai" in a["action"], choice)
                if choice:
                    for word in ("vạch chiết màu","vạch vệ sinh"):
                        self.assertIn(word,a["action"])
                if profile!="single_mark":
                    for word in ("phiếu đo","từng vạch","quyền","từng ngày"):
                        self.assertIn(word,a["resume_condition"])

    def test_authority_and_invariant_claims(self):
        expected = {"citation":[15], "renewed":[19], "valid":[18], "both_confirmed":[15,18], "explicit_color":[18]}
        for profile in PROFILES:
            for compound in (False,True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile,compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req,records=req["records"][::-1])))
                    volume = [c for c in out["claims"] if c["calculation"]]
                    for d in range(15,21):
                        self.assertEqual(any(f"ngày {d} tháng 5" in c["text"] for c in volume),d in expected.get(profile,[]))
                    self.assertEqual("641 mL" in out["customer_reply"],bool(volume))
                    self.assertEqual("tím nhạt" in out["customer_reply"],compound)
                    self.assertEqual("45 g khi khô, đã tháo chốt nhôm" in out["customer_reply"],compound)
                    if profile=="other_negation":
                        self.assertFalse(volume)
                    if profile=="both_confirmed":
                        self.assertNotIn("customer", [a["role"] for a in out["next_actions"]])
                        self.assertTrue(all(f"vạch {MARK}" in c["text"] for c in volume))
                        self.assertTrue(any(f"vạch {OTHER}" in a["resume_condition"] for a in out["next_actions"]))


if __name__ == "__main__":
    unittest.main()
