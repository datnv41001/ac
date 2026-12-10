"""DEV cases for choosing signed measurements and recovering a dependent reading."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
PROFILES = (
    "first_depends", "second_depends", "both_agree", "both_differ", "one_current",
    "missing_location", "equal_missing_location", "incidental_code", "untraced_dependency",
    "suffix", "expired", "linked_permit", "third_disagrees", "third_agrees",
    "stale_linked", "no_permit", "retired_ban", "denied",
)


def fixture(profile, compound):
    product, variant, sku = "Bình chia sơn lót", "bản quai xoay", "KN-48"
    setup, lot, mark = "gài chốt ở nấc ngoài", "PT-36", "chia sơn"

    def row(code, field, value, unit, excerpt, *, document=None, part=setup):
        src = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {part}")
        return edit(src, document=document or "Sổ " + code, revision="R8", locator="trang 7 ô " + code,
                    excerpt=excerpt)

    def signed(code, value, unit, *, linked=False, field="dung tích bình", note=""):
        quote = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 11 cho {product} {variant}, đợt {lot}. "
                 f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + note)
        return row(code, field, value, unit, quote, document="Sổ " + code + (" theo PY" if linked else ""))

    first = signed("MN", "687", "mL", linked=profile not in
                   {"second_depends", "missing_location", "equal_missing_location", "retired_ban"})
    if profile in {"suffix", "incidental_code"}:
        first = edit(first, document="Sổ MN theo PY-2" if profile == "suffix" else "Sổ MN (mục tra PY)")
    equal = profile in {"both_agree", "equal_missing_location", "retired_ban"}
    second = signed("BV", "0,687" if equal else "0,703", "L",
                    linked=profile in {"second_depends", "both_agree", "both_differ"})
    if profile == "one_current":
        second = edit(second, state="superseded")
    if profile == "stale_linked":
        first = edit(first, state="superseded")
    order = signed("CX", "406", "mL", field="dung tích và khối lượng", note=" Không được sử dụng kết luận PY.")
    if profile in {"missing_location", "equal_missing_location", "untraced_dependency"}:
        order = edit(order, locator="chưa ghi")
    if profile == "retired_ban":
        order = edit(order, state="superseded")
    docs = [first, second, order,
            row("GS", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                f"Lệnh ngày 5 tháng 11: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
            row("NN", "màu nắp", "nâu nhạt", "", "Nắp màu nâu nhạt khi đã bóc màng.", part="nắp"),
            row("LT", "khối lượng đai", "37", "g", "Đai nặng 37 g khi khô, đã gỡ móc.", part="đai")]
    if profile != "no_permit":
        end = 16 if profile == "expired" else 25
        docs.append(row("LA", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                        f"Từ ngày 10 tháng 11 đến hết ngày {end} tháng 11, cho đợt {lot}, cho phép dùng lại số đo "
                        f"ở vạch {mark} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.",
                        document="Sổ LA theo PY" if profile == "linked_permit" else "Sổ LA"))
    if profile in {"third_disagrees", "third_agrees"}:
        docs.append(signed("FD", "710" if profile == "third_disagrees" else "703", "mL"))
    question = f"{product} {variant} ({sku}), đợt {lot}, ngày 18/11. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](question, docs), case_id=f"DEV-PRIMERBASE-{profile}-{int(compound)}")
    if profile == "denied":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class ReadingIndependenceTests(unittest.TestCase):
    def test_independent_measurement_wins_with_valid_permission(self):
        for profile, value, ids in (
            ("first_depends", "703", {"BV","LA"}), ("second_depends", "687", {"MN","LA"}),
            ("untraced_dependency", "703", {"BV","LA"}),
            ("third_agrees", "703", {"BV","FD","LA"}), ("stale_linked", "703", {"BV","LA"}),
        ):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, True))
                self.assertEqual(out["decision"], "ANSWER")
                claim, = [c for c in out["claims"] if c["calculation"]]
                self.assertEqual(set(claim["source_ids"]), ids)
                self.assertEqual(claim["calculation"]["result"], value)
                self.assertEqual([a["role"] for a in out["next_actions"]], ["sales"])

    def test_compare_only_independent_disagreement(self):
        for profile, nums, difference in (("missing_location", ("687 mL", "0,703 L"), "16"),
                                          ("third_disagrees", ("710 mL", "0,703 L"), "7")):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                self.assertIn("chưa thống nhất", out["customer_reply"])
                ticket, = out["next_actions"]
                for field in ("action", "resume_condition"):
                    text = ticket[field]
                    self.assertEqual(text.count("đối soát"), 1)
                    for term in (*nums, f"lệch {difference} mL", "LA", "revision và vị trí"):
                        self.assertIn(term, text)
                    if profile == "missing_location":
                        for term in ("chỉ tra vị trí", "CX", "R8", "nếu phải dựa vào lệnh về PY"):
                            self.assertIn(term, text)
                        self.assertNotIn("tra revision", text)
                    else:
                        self.assertNotIn("687 mL", text)

    def test_one_selected_line_before_replacement(self):
        for profile in ("both_agree", "both_differ", "one_current"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, True))
                for term in ("MN", "BV", "PY", "LA"):
                    self.assertIn(term, out["customer_reply"])
                if profile == "one_current":
                    self.assertIn("bị thay thế", out["customer_reply"])
                ticket, = out["next_actions"]
                for field in ("action", "resume_condition"):
                    text = ticket[field]
                    for term in ("Sổ MN theo PY", "R8 · trang 7 ô MN", "độc lập", "thay thế", "LA"):
                        self.assertIn(term, text)
                    if profile != "one_current":
                        self.assertIn("Sổ BV theo PY", text)
                        self.assertIn("một dòng", text)
                    else:
                        self.assertIn("bị thay thế", text)

    def test_scope_permission_and_independent_attributes(self):
        ready = {"first_depends", "second_depends", "third_agrees", "stale_linked",
                 "equal_missing_location", "retired_ban", "untraced_dependency"}
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=req["records"][::-1])))
                    expected = "ANSWER" if profile in ready else "PARTIAL" if compound and profile != "denied" else "HOLD"
                    self.assertEqual(out["decision"], expected)
                    if expected != "ANSWER":
                        self.assertFalse(any(c["calculation"] for c in out["claims"]))
                        self.assertNotRegex(out["customer_reply"], r"\b(?:687|703|710|0,687|0,703)\s*(?:mL|L)\b")
                    for term in ("nâu nhạt khi đã bóc màng", "37 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in out["customer_reply"], compound and profile != "denied")


if __name__ == "__main__":
    unittest.main()
