"""Synthetic DEV for document references on a measurement or a dated permit."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
PROFILES = (
    "reading", "second_reading", "permit", "independent_permit", "combined", "all_linked",
    "untraced", "untraced_equal", "untraced_link", "similar", "expired", "wrong_mark",
    "retired_alternative", "untraced_disagreement_permit", "no_locator", "linked_disagreement",
    "retired_order", "denied",
)


def fixture(profile, compound):
    product, variant, sku = "Bình chia hồ giấy", "bản quai gập", "UF-53"
    setup, lot, mark = "gài vòng ở rãnh trong", "CK-27", "chia hồ"

    def record(code, field, value, unit, excerpt, *, part=setup, linked=False):
        body = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {part}")
        return edit(body, document="Phiếu " + code + (" theo UX" if linked else ""),
                    revision="V4", locator="trang 8 ô " + code, excerpt=excerpt)

    def signed(code, field, value, unit, *, linked=False, note=""):
        excerpt = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 7 cho {product} {variant}, đợt {lot}. "
                   f"Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}." + note)
        return record(code, field, value, unit, excerpt, linked=linked)

    left = signed("DV", "dung tích bình", "572", "mL",
                  linked=profile in {"reading", "combined", "all_linked", "expired", "wrong_mark",
                                     "retired_alternative", "untraced_link", "linked_disagreement", "denied"})
    if profile == "similar":
        left = edit(left, document="Phiếu DV theo UX-2")
    differs = profile in {"untraced", "untraced_disagreement_permit", "linked_disagreement", "no_locator"}
    right = signed("KL", "dung tích bình", "0,586" if differs else "0,572", "L",
                   linked=profile in {"second_reading", "all_linked"})
    if profile == "retired_alternative":
        right = edit(right, state="superseded")
    order = signed("AH", "dung tích và khối lượng", "333", "mL", note=" Không được sử dụng kết luận UX.")
    if profile.startswith("untraced"):
        order = edit(order, revision="chưa ghi")
    if profile == "no_locator":
        order = edit(order, locator="chưa ghi")
    if profile == "retired_order":
        order = edit(order, state="superseded")

    def permit(code, linked=False):
        location = "xả đáy" if profile == "wrong_mark" else mark
        end = 13 if profile == "expired" else 24
        excerpt = (f"Từ ngày 10 tháng 7 đến hết ngày {end} tháng 7, cho đợt {lot}, cho phép dùng lại số đo "
                   f"ở vạch {location} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")
        return record(code, "quyền dùng lại số đo", "cho phép dùng lại số đo", "", excerpt, linked=linked)

    docs = [left, right, order, permit("MT", profile in {"permit", "independent_permit", "combined",
                                                         "untraced_disagreement_permit"}),
            record("RD", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                   f"Lệnh ngày 5 tháng 7: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
            record("LN", "màu nắp", "tím nhạt", "", "Nắp màu tím nhạt khi đã bóc màng.", part="nắp"),
            record("NG", "khối lượng đai", "35", "g", "Đai nặng 35 g khi khô, đã gỡ móc.", part="đai")]
    if profile == "independent_permit":
        docs.append(permit("RP"))
    question = f"{product} {variant} ({sku}), đợt {lot}, ngày 16/7. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](question, docs), case_id=f"DEV-PAPERSIZING-{profile}-{int(compound)}")
    if profile == "denied":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class IndependentBasisTests(unittest.TestCase):
    def test_release_uses_only_independent_measurement_and_authority(self):
        for profile, ids in {
            "reading": {"KL", "MT"}, "second_reading": {"DV", "MT"},
            "independent_permit": {"DV", "KL", "RP"}, "similar": {"DV", "KL", "MT"},
            "untraced_equal": {"DV", "KL", "MT"}, "untraced_link": {"KL", "MT"},
        }.items():
            with self.subTest(profile=profile):
                result = advise(fixture(profile, True))
                self.assertEqual(result["decision"], "ANSWER")
                claim, = [c for c in result["claims"] if c["calculation"]]
                self.assertEqual(set(claim["source_ids"]), ids)
                self.assertEqual(claim["calculation"]["result"], "572")
                self.assertEqual([t["role"] for t in result["next_actions"]], ["sales"])
                if profile in ("reading", "second_reading", "independent_permit", "untraced_link"):
                    for field in ("action", "resume_condition"):
                        for name in ids:
                            self.assertIn("trang 8 ô " + name, result["next_actions"][0][field])
                self.assertFalse(any(key.startswith("_") for key in claim))

    def test_reference_on_permit_only(self):
        result = advise(fixture("permit", False))
        ticket, = result["next_actions"]
        for text in (result["customer_reply"], ticket["action"], ticket["resume_condition"]):
            for term in ("MT", "UX", "AH", "thay thế", "ngày 16 tháng 7"):
                self.assertIn(term, text)
            self.assertNotIn("đối soát", text)
        for field in ("action", "resume_condition"):
            self.assertIn("trang 8 ô MT", ticket[field])
            self.assertIn("trang 8 ô AH", ticket[field])
            self.assertIn("sau lệnh RD", ticket[field])
            self.assertIn("572 mL", ticket[field])
            self.assertIn("0,572 L", ticket[field])

    def test_disagreement_survives_missing_order_revision(self):
        result = advise(fixture("untraced", True))
        self.assertEqual(result["decision"], "PARTIAL")
        self.assertIn("chưa thống nhất", result["customer_reply"])
        ticket, = result["next_actions"]
        for field in ("action", "resume_condition"):
            text = ticket[field]
            self.assertEqual(text.count("đối soát"), 1)
            for term in ("572 mL", "0,586 L", "lệch 14 mL", "trang 8 ô DV", "trang 8 ô KL",
                         "revision", "trang 8 ô AH", "UX", "MT"):
                self.assertIn(term, text)
            self.assertNotIn("tra vị trí", text)

    def test_controls_order_and_independent_attributes(self):
        releases = {"reading", "second_reading", "independent_permit", "similar", "untraced_equal",
                    "untraced_link", "retired_order", "linked_disagreement"}
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=req["records"][::-1])))
                    decision = "ANSWER" if profile in releases else "PARTIAL" if compound and profile != "denied" else "HOLD"
                    self.assertEqual(out["decision"], decision)
                    if profile == "linked_disagreement":
                        claim, = [c for c in out["claims"] if c["calculation"]]
                        self.assertEqual(set(claim["source_ids"]), {"KL", "MT"})
                        self.assertEqual(claim["calculation"]["result"], "586")
                    if decision != "ANSWER":
                        self.assertFalse(any(c["calculation"] for c in out["claims"]))
                        self.assertNotRegex(out["customer_reply"], r"\b(?:572|586|0,572|0,586)\s*(?:mL|L)\b")
                    for term in ("tím nhạt khi đã bóc màng", "35 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in out["customer_reply"], compound and profile != "denied")


if __name__ == "__main__":
    unittest.main()
