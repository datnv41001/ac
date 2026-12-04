"""Synthetic DEV controls for resolving the scope of a mixed-paper review."""
from pathlib import Path
import runpy
import unittest

previous = runpy.run_path(str(Path(__file__).with_name("test_note_scope.py")))
base, edit, advise = previous["base"], previous["edit"], previous["advise"]
PROFILES = (
    "local", "self_named", "ambiguous", "separate", "unknown_target", "stopped",
    "different", "pending", "missing_right", "expired", "no_single", "other_stop",
    "noisy", "scope_question", "ambiguous_expired", "local_difference", "local_pending", "missing_location", "empty_policy",
)
QUOTABLE = {"local", "self_named", "unknown_target", "missing_location"}


def fixture(profile, compound):
    name, variant, sku = "Bình san mực", "bản miệng tròn", "KV-84"
    setup, lot, mark = "gài vòng ở rãnh giữa", "BR-27", "san mực"
    def row(code, field, value, unit, excerpt, context=setup):
        item = base["row"](code, field, value, unit, sku=sku, scope=f"{name}, {variant}, {context}")
        return edit(item, document=f"Sổ {code}", revision="P4", locator=f"mục 6 dòng {code}", excerpt=excerpt)

    def reading(code, field, value, unit, note=""):
        statement = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 4 cho {name} {variant}, đợt {lot}. "
                     f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}.")
        return row(code, field, value, unit, statement + note)

    review = " Chờ tổ trưởng rà soát biên bản."
    local = review + " Việc rà soát này chỉ áp dụng cho phiếu này."
    locator = " Chờ đối chiếu vị trí dòng ký trên phiếu này."
    stop = " Ngừng dùng kết luận RN cho tới khi có xác minh."
    notes = {"ambiguous": review, "ambiguous_expired": review, "self_named": review + " Việc rà soát này chỉ áp dụng cho phiếu MP.",
             "unknown_target": review + " Việc rà soát này chỉ áp dụng cho phiếu HD.",
             "separate": review + " Việc rà soát này chỉ áp dụng cho phiếu RN.",
             "stopped": locator + stop, "other_stop": local + stop,
             "noisy": review + " Tên biểu mẫu ghi MP.",
             "scope_question": review + " Việc rà soát này chỉ áp dụng cho phiếu MP?",
             "different": locator, "pending": locator}
    value = "0,529" if profile in ("different", "local_difference") else "0,514"
    mixed = reading("MP", "dung tích và khối lượng", value, "L", notes.get(profile, local))
    if profile in ("pending", "local_pending"):
        mixed = edit(mixed, raw_value="đang tra")
    if profile == "missing_location":
        mixed = edit(mixed, locator="chưa ghi")
    docs = [mixed, row("DZ", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                       f"Lệnh ngày 3 tháng 4: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
            row("YT", "màu vòng nắp", "xanh rêu", "", "Vòng nắp có mặt ngoài màu xanh rêu khi đã bóc giấy.", "vòng nắp"),
            row("UA", "khối lượng đai rời", "52", "g", "Đai rời nặng 52 g khi khô, đã tháo kẹp.", "đai rời")]
    if profile != "no_single":
        docs.append(reading("RN", "dung tích bình", "514", "mL"))
    if profile != "missing_right":
        docs.append(row("PG", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                        f"Từ ngày 5 tháng 4 đến hết ngày 9 tháng 4, cho đợt {lot}, cho phép dùng lại số đo ở vạch {mark} "
                        f"khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này."))
    day = 11 if profile in ("expired", "ambiguous_expired") else 8
    question = f"{name} {variant} ({sku}), đợt {lot}, ngày {day}/4. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của vòng nắp và khối lượng của đai rời."
    request = dict(base["input_for"](question, docs), case_id=f"DEV-INKJUG-{profile}-{int(compound)}")
    if profile == "empty_policy":
        request["policy"] = dict(request["policy"], rules=[])
    return request


def pv_scope_receipt(compound, has_permission):
    req = previous["fixture"]("unparsed", compound)
    records = [edit(r, excerpt=r["excerpt"] + " Việc rà soát này chỉ áp dụng cho phiếu FD.") if
               r["source_id"] == "FD" else r for r in req["records"] if has_permission or r["source_id"] != "LM"]
    return dict(req, case_id=f"DEV-COLORPOT-CONFIRMED-{int(has_permission)}-{int(compound)}", records=records)


class ReviewScopeTests(unittest.TestCase):
    def test_authorized_and_unresolved(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    result = advise(req)
                    self.assertEqual(result, advise(dict(req, records=list(reversed(req["records"])))))
                    volumes = [c for c in result["claims"] if c["calculation"]]
                    reply = result["customer_reply"]
                    if profile in QUOTABLE:
                        claim, = volumes
                        self.assertEqual((claim["source_ids"], claim["calculation"]["result"]), (["RN", "PG"], "514"))
                        self.assertEqual(result["decision"], "ANSWER")
                        self.assertIn("514 mL", reply)
                        self.assertEqual([a["role"] for a in result["next_actions"]], ["sales"])
                    else:
                        self.assertFalse(volumes)
                        self.assertNotRegex(reply, r"\b(?:0[,.])?(?:514|529)\s*(?:mL|L)\b")
                    for fact in ("mặt ngoài màu xanh rêu khi đã bóc giấy", "52 g khi khô, đã tháo kẹp"):
                        self.assertEqual(fact in reply, compound and profile != "empty_policy")

    def test_clarification_belongs_to_the_right_source(self):
        for product, mixed, single, grant in ((previous["fixture"], "FD", "SH", "LM"), (fixture, "MP", "RN", "PG")):
            name = "unparsed" if mixed == "FD" else "ambiguous"
            for compound in (False, True):
                with self.subTest(mixed=mixed, compound=compound):
                    result = advise(product(name, compound))
                    action, = result["next_actions"]
                    for t in (result["customer_reply"], action["action"], action["resume_condition"]):
                        for term in ("chỉ áp dụng cho " + mixed, "ràng buộc " + single, single, grant):
                            self.assertIn(term, t)
                    self.assertIn("rà soát biên bản", action["action"])
                    self.assertEqual(action["role"], "catalog_owner")

    def test_single_reconciliation_after_the_locator(self):
        for profile in ("pending", "different", "bad_cell", "cross_value"):
            source = fixture if profile in ("pending", "different") else previous["fixture"]
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    result = advise(source(profile, compound))
                    action, = result["next_actions"]
                    for t in (action["action"], action["resume_condition"]):
                        self.assertLess(t.index("vị trí dòng ký"), t.index("đối chiếu"))
                        self.assertEqual(t.count("giá trị, đơn vị, revision và vị trí"), 1)
                        self.assertEqual(t.count("683 mL" if source is previous["fixture"] else "514 mL"), 1)
                        self.assertIn("đang tra" if profile in ("pending", "bad_cell") else
                                      ("0,691 L" if profile == "cross_value" else "0,529 L"), t)

    def test_stop_does_not_impose_mixed_locator_on_alternative(self):
        for product in (previous["fixture"], fixture):
            for compound in (False, True):
                with self.subTest(product=product.__module__, compound=compound):
                    ticket, = advise(product("stopped", compound))["next_actions"]
                    for t in (ticket["action"], ticket["resume_condition"]):
                        self.assertIn("được dùng lại", t)
                        self.assertIn("thay thế", t)
                        self.assertNotIn("xác minh vị trí dòng ký ghi gộp", t)

    def test_pv72_explicit_scope_is_decisive_only_with_permission(self):
        for compound in (False, True):
            for has_right in (True, False):
                with self.subTest(compound=compound, has_right=has_right):
                    result = advise(pv_scope_receipt(compound, has_right))
                    self.assertEqual("683 mL" in result["customer_reply"], has_right)
                    if has_right:
                        self.assertIn("ngày 7 tháng 9", result["customer_reply"])
                        self.assertEqual(result["claims"][0]["source_ids"], ["SH", "LM"])

    def test_resolution_does_not_discard_other_constraints(self):
        for profile, required in (("separate", "xác nhận đã rà soát"), ("other_stop", "được dùng lại"),
                                  ("ambiguous_expired", "chỉ báo theo dòng ký RN sau khi có quyền"),
                                  ("local_difference", "0,529 L"), ("local_pending", "đang tra")):
            with self.subTest(profile=profile):
                ticket, = advise(fixture(profile, False))["next_actions"]
                for t in (ticket["action"], ticket["resume_condition"]):
                    self.assertIn(required, t)


if __name__ == "__main__":
    unittest.main()
