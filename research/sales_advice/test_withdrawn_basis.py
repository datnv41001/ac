"""Fresh DEV dossiers with independently selectable measurement and permit evidence."""
import runpy
from pathlib import Path
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_independent_row.py")))
advise = helpers["advise"]
edit = helpers["edit"]
make_row = helpers["base"]["row"]
PROFILES = ("ready", "reading_only", "permit_only", "both_derived", "replacement", "wrong_mark",
            "expired", "cell_mismatch", "title_depends", "unknown_note", "conflict", "missing_locator",
            "future_order", "wrong_lot", "no_policy", "unresolved_stop")


def fixture(profile, compound):
    product, variant, sku = "Khay rót dịch phủ", "bản tay vát", "QM-91"
    setup, lot, mark = "cài lưới vào rãnh ngoài", "FT-321", "hồi"
    name = f"{product} {variant}"
    def row(code, field, value, unit, quote, *, part=setup, title=None):
        raw = make_row(code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {part}")
        return edit(raw, document=title or f"Phiếu {code}", revision="E3", locator=f"trang 6, dòng {code}", excerpt=quote)
    dependent_read = profile in ("permit_only", "both_derived", "replacement")
    dependent_grant = profile in ("reading_only", "both_derived", "replacement")
    def reading(code, dependent, amount="685"):
        note = ("Dòng ký này chép kết quả từ FC và phụ thuộc vào kết luận đó." if dependent else
                "Phép đo được thực hiện trực tiếp tại bàn cân đong và ký từ sổ đo riêng.")
        if profile == "unknown_note":
            note += " Chưa xác nhận mức đã ghi."
        return row(code, "dung tích bình", "681" if profile == "cell_mismatch" else amount, "mL",
                   f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 8 cho {name}, đợt {lot}. "
                   f"Khi {setup}, dung tích đến vạch {mark} được chốt là {amount} mL. {note}",
                   title=f"Biên bản {code}" + (" theo FC" if dependent or profile == "title_depends" else ""))
    def permit(code, dependent):
        note = ("Quyết định này dựa duy nhất trên FC." if dependent else
                "Quyết định dựa trên biên bản thẩm tra riêng của người cấp quyền.")
        return row(code, "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                   f"Từ ngày 7 tháng 8 đến hết ngày {10 if profile=='expired' else 25} tháng 8, "
                   f"cho đợt {'FT-320' if profile=='wrong_lot' else lot}, cho phép dùng lại số đo ở vạch "
                   f"{'xả' if profile=='wrong_mark' else mark} khi {setup}. {note}")
    rows = [
        row("FC", "dung tích bình", "707", "mL", f"Dòng ký ban đầu của đợt {lot} ghi 707 mL đến vạch {mark} khi {setup}."),
        row("HL", "chỉ thị sử dụng nguồn", "dừng FC", "",
            f"Ngày 3 tháng 8, Catalog rút kết luận FC cho {name}, đợt {lot}. "
            "Không được sử dụng kết luận FC hoặc lấy nó làm căn cứ cấp quyền báo số. Chỉ thị này vẫn còn hiệu lực."),
        row("RY", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
            f"Lệnh ngày {20 if profile=='future_order' else 5} tháng 8: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}; "
            + ("còn một điều khoản khác chưa rõ." if profile=="unresolved_stop" else "muốn báo khách phải có quyền dùng lại đúng phạm vi.")),
        reading("BK", dependent_read), permit("UW", dependent_grant),
        row("PG", "màu nắp", "xanh lam", "", "Nắp màu xanh lam sau khi tháo áo bảo vệ.", part="nắp"),
        row("XV", "khối lượng đai", "41", "g", "Đai nặng 41 g khi khô, đã tháo khóa cài.", part="đai")]
    if profile == "replacement":
        rows.extend([reading("CK", False), permit("RN", False)])
    if profile == "conflict":
        rows.append(reading("NZ", False, "692"))
    if profile == "missing_locator":
        rows[3] = edit(rows[3], locator="chưa ghi")
    question = f"Với {name} ({sku}) đợt {lot}, khi {setup} thì đến vạch {mark} chứa bao nhiêu mL vào ngày 18/8?"
    if compound:
        question += " Cho tôi cả màu nắp và khối lượng đai rời theo điều kiện kiểm tra."
    template = helpers["fixture"]("no_policy" if profile=="no_policy" else "equal", False)
    return dict(template, case_id=f"DEV-COATINGPAN-{profile}-{int(compound)}", records=rows, question=question)


class WithdrawnBasisTests(unittest.TestCase):
    def test_unknown_authority_or_changed_mark_cannot_release_number(self):
        def with_edit(req, code, **fields):
            return dict(req, records=[edit(r, **fields) if r["source_id"] == code else r for r in req["records"]])
        req = fixture("ready", True)
        rows = {r["source_id"]: r for r in req["records"]}
        for bad in (with_edit(req, "HL", revision="chưa ghi"),
                    with_edit(req, "UW", document="Phiếu UW theo FC"),
                    with_edit(req, "UW", excerpt=rows["UW"]["excerpt"]+" Chưa xác minh thêm điều khoản ngoại lệ."),
                    with_edit(req, "BK", excerpt=rows["BK"]["excerpt"].replace("đợt FT-321","đợt FT-320")),
                    with_edit(req, "BK", state="superseded")):
            result = advise(bad)
            self.assertEqual(result["decision"], "PARTIAL")
            self.assertEqual({s for c in result["claims"] for s in c["source_ids"]}, {"PG","XV"})
        renamed = dict(req, records=[edit(r, excerpt=r["excerpt"].replace("vạch hồi", "vạch hồi chứa"))
                                     for r in req["records"]])
        result = advise(renamed)
        self.assertEqual(result["decision"], "ANSWER")
        self.assertIn("vạch hồi chứa", result["customer_reply"])

    def test_independent_sources_and_scoped_attributes(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    result = advise(req)
                    self.assertEqual(result, advise(dict(req, records=req["records"][::-1])))
                    expected = ("ANSWER" if profile in ("ready","replacement","future_order") else
                                "PARTIAL" if compound and profile!="no_policy" else "HOLD")
                    self.assertEqual(result["decision"], expected)
                    reply = result["customer_reply"]
                    self.assertNotIn("vạch hồi chứa", reply)
                    self.assertEqual("685 mL" in reply, expected == "ANSWER")
                    claims = [c for c in result["claims"] if c["calculation"]]
                    if expected == "ANSWER":
                        claim, = claims
                        ids = ("CK","RN") if profile=="replacement" else ("BK","UW")
                        self.assertEqual(set(claim["source_ids"]), set(ids))
                    else:
                        self.assertFalse(claims)
                    for text in ("xanh lam sau khi tháo áo bảo vệ", "41 g khi khô, đã tháo khóa cài"):
                        self.assertEqual(text in reply, compound and profile!="no_policy")
                    if profile in ("reading_only","permit_only","both_derived"):
                        task, = result["next_actions"]
                        self.assertEqual(task["role"], "catalog_owner")
                        for k in ("action","resume_condition"):
                            self.assertEqual("xác minh dòng đo" in task[k].lower(), profile!="reading_only")
                            self.assertEqual("xác minh quyền" in task[k].lower(), profile!="permit_only")
                            for word in ("FC", "FT-321", "18 tháng 8", "vạch hồi"):
                                self.assertIn(word, task[k])
                    if profile in ("cell_mismatch","missing_locator"):
                        task, = result["next_actions"]
                        for k in ("action", "resume_condition"):
                            self.assertIn("BK", task[k])
                            self.assertIn("UW", task[k])
                            self.assertNotIn("xác minh quyền", task[k])
                            if profile == "cell_mismatch":
                                self.assertIn("681 mL", task[k])
                                self.assertIn("685 mL", task[k])
                            else:
                                self.assertIn("bổ sung vị trí", task[k])
                                self.assertNotIn("phiếu thay thế", task[k])


if __name__ == "__main__":
    unittest.main()
