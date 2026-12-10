"""Synthetic DEV records for an index entry, a dependency and an independent signed basis."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
PROFILES = (
    "explicit", "order_no_location", "order_no_revision", "swapped_dependency",
    "index", "index_missing_location", "index_extra_conflict", "index_equal",
    "index_only", "suffix_code", "ambiguous_title", "permit_linked",
    "permit_expired", "permit_missing", "wrong_batch", "no_policy",
)


def fixture(profile, compound):
    product, variant, sku = "Bình chia dịch tráng", "bản quai gập", "CP-84"
    setup, lot, mark = "gài chốt ở nấc trong", "DX-45", "tráng"

    def row(code, field, value, unit, excerpt, *, title=None, part=setup):
        src = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {part}")
        return edit(src, document=title or "Phiếu " + code, revision="R5",
                    locator="trang 9 ô " + code, excerpt=excerpt)

    def reading(code, value, unit, title, *, batch=lot, field="dung tích bình", note=""):
        excerpt = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 4 cho {product} {variant}, "
                   f"đợt {batch}. Khi {setup}, {field} đến vạch {mark} được chốt là {value} {unit}.{note}")
        return row(code, field, value, unit, excerpt, title=title)

    first_title = "Phiếu QR theo AJ"
    if profile.startswith("index"):
        first_title = "Phiếu QR (mục tra AJ)"
    elif profile == "suffix_code":
        first_title = "Phiếu QR theo AJ-2"
    elif profile == "ambiguous_title":
        first_title = "Phiếu QR (chờ xác minh AJ)"
    elif profile == "swapped_dependency":
        first_title = "Phiếu QR"
    first = reading("QR", "751" if profile == "index_equal" else "736", "mL", first_title)
    second = reading("DN", "0,751", "L", "Phiếu DN theo AJ" if profile == "swapped_dependency" else "Phiếu DN",
                     batch="DX-46" if profile == "wrong_batch" else lot)
    if profile == "index_only":
        second = edit(second, state="superseded")
    order = reading("HT", "408", "mL", "Phiếu HT", field="dung tích và khối lượng",
                    note=" Không được sử dụng kết luận AJ.")
    if profile in {"order_no_location", "index_missing_location", "swapped_dependency", "permit_expired"}:
        order = edit(order, locator="chưa ghi")
    if profile == "order_no_revision":
        order = edit(order, revision="chưa ghi")
    docs = [first, second, order,
            row("ZK", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                f"Lệnh ngày 5 tháng 4: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
            row("QB", "màu nắp", "xanh nhạt", "", "Nắp màu xanh nhạt khi đã bóc màng.", part="nắp"),
            row("VT", "khối lượng đai", "43", "g", "Đai nặng 43 g khi khô, đã gỡ móc.", part="đai")]
    if profile != "permit_missing":
        end = 14 if profile == "permit_expired" else 23
        docs.append(row("GV", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                        f"Từ ngày 9 tháng 4 đến hết ngày {end} tháng 4, cho đợt {lot}, cho phép dùng lại số đo "
                        f"ở vạch {mark} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.",
                        title="Phiếu GV theo AJ" if profile == "permit_linked" else "Phiếu GV"))
    if profile == "index_extra_conflict":
        docs.append(reading("JN", "759", "mL", "Phiếu JN"))
    q = f"{product} {variant} ({sku}), đợt {lot}, ngày 17/4. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        q += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](q, docs), case_id=f"DEV-RINSEBATH-{profile}-{int(compound)}")
    if profile == "no_policy":
        req["policy"] = dict(req["policy"], rules=[])
    return req


READY = {p: ("751", {"DN", "GV"}) for p in ("explicit", "order_no_location", "order_no_revision", "index_equal")}
READY["swapped_dependency"] = ("736", {"QR", "GV"})
READY["index_only"] = ("736", {"QR", "GV"})


class ReferenceMeaningTests(unittest.TestCase):
    def test_use_only_independent_signed_basis(self):
        for profile, (value, sources) in READY.items():
            with self.subTest(profile=profile):
                out = advise(fixture(profile, True))
                self.assertEqual(out["decision"], "ANSWER")
                claim, = [c for c in out["claims"] if c["calculation"]]
                self.assertEqual((claim["calculation"]["result"], set(claim["source_ids"])), (value, sources))
                self.assertEqual([t["role"] for t in out["next_actions"]], ["sales"])
                self.assertFalse(out["missing"])

    def test_index_is_not_a_proven_dependency(self):
        for profile in ("index", "index_missing_location"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                self.assertEqual(out["decision"], "HOLD")
                self.assertIn("chưa thống nhất", out["customer_reply"])
                ticket, = out["next_actions"]
                for field in ("action", "resume_condition"):
                    text = ticket[field]
                    for term in ("736 mL [QR", "0,751 L [DN", "lệch 15 mL", "trang 9 ô QR",
                                 "trang 9 ô DN", "revision và vị trí", "mục tra AJ", "quyền GV"):
                        self.assertIn(term, text)
                    self.assertEqual(text.count("đối soát"), 1)
                    self.assertIn("phụ thuộc AJ", text)

    def test_third_signed_measurement_is_not_lost(self):
        out = advise(fixture("index_extra_conflict", False))
        self.assertEqual(out["decision"], "HOLD")
        for field in ("action", "resume_condition"):
            text = out["next_actions"][0][field]
            for term in ("0,751 L [DN", "759 mL [JN", "736 mL [QR"):
                self.assertIn(term, text)
            self.assertEqual(text.count("đối soát"), 1)

    def test_scope_dates_and_unrelated_attributes(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=req["records"][::-1])))
                    expected = "ANSWER" if profile in READY else "PARTIAL" if compound and profile != "no_policy" else "HOLD"
                    self.assertEqual(out["decision"], expected)
                    if profile not in READY:
                        self.assertFalse(any(c["calculation"] for c in out["claims"]))
                        self.assertNotRegex(out["customer_reply"], r"\b(?:736|751|759|0,751)\s*(?:mL|L)\b")
                    for term in ("xanh nhạt khi đã bóc màng", "43 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in out["customer_reply"], compound and profile != "no_policy")


if __name__ == "__main__":
    unittest.main()
