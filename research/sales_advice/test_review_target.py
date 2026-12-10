"""DEV fixture and contract checks for a review on a distinct document."""
from pathlib import Path
import runpy
import unittest

previous = runpy.run_path(str(Path(__file__).with_name("test_review_scope.py")))
base, edit, advise = previous["base"], previous["edit"], previous["advise"]
PROFILES = (
    "plain", "third", "own_locator_missing", "third_locator_missing", "own_question",
    "third_question", "question_expired", "reading_named", "grant_named", "grant_title",
    "no_reading_locator", "no_grant", "wrong_lot", "different", "pending",
    "other_stop", "unspecified", "unattached", "no_revision", "denied",
)
QUOTABLE = {"plain", "third", "own_locator_missing", "third_locator_missing", "no_revision"}


def fixture(profile, compound):
    product, variant, sku = "Bình rót sáp", "bản miệng hẹp", "ZT-46"
    setup, lot, mark = "gài vòng ở nấc giữa", "CM-38", "rót sáp"

    def row(code, field, value, unit, excerpt, context=setup):
        record = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {context}")
        return edit(record, document=f"Sổ {code}", revision="K3", locator=f"trang 5 dòng {code}", excerpt=excerpt)

    def reading(code, field, value, unit, note="", batch=lot):
        excerpt = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 7 cho {product} {variant}, đợt {batch}. "
                   f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}.")
        return row(code, field, value, unit, excerpt + note)

    pending = " Cần rà soát hồ sơ."
    restrict = " Việc rà soát này chỉ áp dụng cho phiếu "
    target = {"own_locator_missing":"này", "own_question":"HB?", "third_question":"QT-6?",
              "question_expired":"HB?", "reading_named":"VK", "grant_named":"NM",
              "grant_title":"QT-6", "unspecified":"kia"}.get(profile, "QT-6")
    note = pending + restrict + target + ("" if target.endswith("?") else ".")
    if profile == "other_stop":
        note += " Ngừng dùng phiếu VK cho tới khi có xác minh."
    if profile == "unattached":
        note = pending + " Cần kiểm tra hồ sơ khác." + restrict + "QT-6."
    signed = reading("VK", "dung tích bình", "842", "mL", batch="CM-39" if profile=="wrong_lot" else lot)
    if profile == "no_reading_locator":
        signed = edit(signed, locator="chưa ghi")
    mixed = reading("HB", "dung tích và khối lượng", "0,851" if profile=="different" else "0,842", "L", note)
    if profile in ("own_locator_missing","third_locator_missing","different"):
        mixed = edit(mixed, locator="chưa ghi")
    elif profile == "no_revision":
        mixed = edit(mixed, revision="chưa ghi")
    elif profile == "pending":
        mixed = edit(mixed, raw_value="đang tra")
    docs = [signed, row("LB", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                        f"Lệnh ngày 3 tháng 7: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
            row("CP", "màu vòng nắp", "tím than", "", "Vòng nắp có mặt ngoài màu tím than khi đã bóc giấy.", "vòng nắp"),
            row("DX", "khối lượng đai rời", "57", "g", "Đai rời nặng 57 g khi khô, đã tháo kẹp.", "đai rời")]
    if profile != "plain":
        docs.append(mixed)
    if profile != "no_grant":
        permit = row("NM","quyền dùng lại số đo","cho phép dùng lại số đo","",
                     f"Từ ngày 5 tháng 7 đến hết ngày 9 tháng 7, cho đợt {lot}, cho phép dùng lại số đo ở vạch {mark} "
                     f"khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")
        docs.append(edit(permit, document="Phiếu QT-6") if profile=="grant_title" else permit)
    day = 10 if profile=="question_expired" else 8
    question = f"{product} {variant} ({sku}), đợt {lot}, ngày {day}/7. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của vòng nắp và khối lượng của đai rời."
    packet = dict(base["input_for"](question,docs),case_id=f"DEV-WAXJUG-{profile}-{int(compound)}")
    if profile=="denied":
        packet["policy"]=dict(packet["policy"],rules=[])
    return packet


class ReviewTargetTests(unittest.TestCase):
    def test_quote_only_an_independent_reading_with_current_permission(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile,compound=compound):
                    req=fixture(profile,compound)
                    advice=advise(req)
                    self.assertEqual(advice,advise(dict(req,records=list(reversed(req["records"])))))
                    claims=[c for c in advice["claims"] if c["calculation"]]
                    reply=advice["customer_reply"]
                    if profile in QUOTABLE:
                        claim,=claims
                        self.assertEqual((advice["decision"],claim["calculation"]["result"],claim["source_ids"]),
                                         ("ANSWER","842",["VK","NM"]))
                        self.assertEqual([a["role"] for a in advice["next_actions"]],["sales"])
                        self.assertIn("ngày 8 tháng 7: 842 mL",reply)
                    else:
                        self.assertFalse(claims)
                        self.assertNotRegex(reply,r"\b(?:0[,.])?(?:842|851)\s*(?:mL|L)\b")
                    for component in ("mặt ngoài màu tím than khi đã bóc giấy","57 g khi khô, đã tháo kẹp"):
                        self.assertEqual(component in reply,compound and profile!="denied")

    def test_questions_remain_open_and_state_both_paths(self):
        for make,profile,local,signed,grant in (
                (previous["fixture"],"scope_question","MP","RN","PG"),
                (fixture,"own_question","HB","VK","NM"),(fixture,"third_question","QT-6","VK","NM"),
                (fixture,"question_expired","HB","VK",None)):
            for compound in (False, True):
                with self.subTest(profile=profile,compound=compound):
                    result=advise(make(profile,compound))
                    self.assertEqual(result["decision"],"PARTIAL" if compound else "HOLD")
                    ticket,=result["next_actions"]
                    self.assertEqual(ticket["role"],"catalog_owner")
                    for text in (result["customer_reply"],ticket["action"],ticket["resume_condition"]):
                        self.assertIn("chỉ áp dụng cho "+local,text)
                        self.assertIn("ràng buộc "+signed,text)
                        self.assertIn("được dùng lại "+signed,text)
                        if grant:
                            self.assertIn("dòng ký "+signed+" và "+grant,text)
                        else:
                            self.assertIn("sau khi có quyền",text)
                            self.assertNotIn("báo ngay",text)
                    for text in (ticket["action"],ticket["resume_condition"]):
                        self.assertIn("?",text)

    def test_restriction_on_an_authority_document_is_not_an_unrelated_target(self):
        for profile in ("grant_named","grant_title"):
            with self.subTest(profile=profile):
                result=advise(fixture(profile,False))
                self.assertEqual(result["decision"],"HOLD")
                action,=result["next_actions"]
                for t in (action["action"],action["resume_condition"]):
                    self.assertIn("trang 5 dòng NM",t)
                    self.assertIn("rà soát",t)


if __name__=="__main__":
    unittest.main()
