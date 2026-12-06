"""Synthetic DEV comparison of title-only indexes, pending references and wrong lots."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
PROFILES = ("index_only", "pending_conflict", "wrong_lot", "pending_only", "pending_equal",
            "explicit_only", "locator_dependency", "expired", "index_missing_locator", "direct_ban",
            "permission_linked", "missing_order_locator", "no_policy")


def fixture(profile, compound):
    sku, product, variant = "BN-62", "Bình pha màu", "bản quai cong"
    lot, setup = "HY-32", "gài chốt ở nấc ngoài"

    def row(code, field, value, unit, excerpt, title=None, part=setup):
        src = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {part}")
        return edit(src, document=title or f"Phiếu {code}", revision="D6", locator=f"trang 5 ô {code}", excerpt=excerpt)

    def reading(code, field, value, unit, title=None, batch=lot, note=""):
        return row(code, field, value, unit, f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 7 "
                   f"cho {product} {variant}, đợt {batch}. Khi {setup}, {field} đến vạch pha "
                   f"được chốt là {value} {unit}.{note}", title)

    title = "Sổ LC (mục tra YN)"
    if profile.startswith("pending") or profile == "missing_order_locator":
        title = "Sổ LC (chờ xác minh YN)"
    elif profile in ("explicit_only", "wrong_lot"):
        title = "Sổ LC theo YN"
    first = reading("LC", "dung tích bình", "802", "mL", title)
    if profile == "locator_dependency":
        first = edit(first, locator="trang 5 ô LC theo YN")
    if profile == "index_missing_locator":
        first = edit(first, locator="chưa ghi")
    second = reading("BK", "dung tích bình", "0,802" if profile == "pending_equal" else "0,819", "L",
                     batch="HY-42" if profile == "wrong_lot" else lot)
    if profile not in ("pending_conflict", "wrong_lot", "missing_order_locator", "pending_equal"):
        second = edit(second, state="superseded")
    banned = "LC" if profile == "direct_ban" else "YN"
    order = reading("TF", "dung tích và khối lượng", "318", "mL", note=f" Không được sử dụng kết luận {banned}.")
    if profile == "missing_order_locator":
        order = edit(order, locator="chưa ghi")
    expiry = 10 if profile == "expired" else 20
    permit = row("VP", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                 f"Từ ngày 7 tháng 7 đến hết ngày {expiry} tháng 7, cho đợt {lot}, cho phép dùng lại số đo "
                 f"ở vạch pha khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.",
                 "Phiếu VP theo YN" if profile == "permission_linked" else "Phiếu VP")
    docs = [first, second, order, permit,
            row("GX", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                f"Lệnh ngày 4 tháng 7: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
            row("NE", "màu nắp", "đỏ gạch", "", "Nắp màu đỏ gạch khi đã bóc màng.", part="nắp"),
            row("UB", "khối lượng đai", "38", "g", "Đai nặng 38 g khi khô, đã gỡ móc.", part="đai")]
    question = f"{product} {variant} ({sku}), đợt {lot}, ngày 11/7. Khi {setup}, đến vạch pha là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của nắp và khối lượng của đai."
    req = dict(base["input_for"](question, docs), case_id=f"DEV-COLORBATH-{profile}-{int(compound)}")
    if profile == "no_policy":
        req["policy"] = dict(req["policy"], rules=[])
    return req


class ReferenceScopeTests(unittest.TestCase):
    def test_pure_index_can_use_the_only_current_signed_reading(self):
        out = advise(fixture("index_only", True))
        self.assertEqual(out["decision"], "ANSWER")
        claim, = [c for c in out["claims"] if c["calculation"]]
        self.assertEqual((claim["calculation"]["result"], set(claim["source_ids"])), ("802", {"LC", "VP"}))
        self.assertEqual([t["role"] for t in out["next_actions"]], ["sales"])

    def test_pending_conflict_routes_both_branches_with_existing_permission(self):
        out = advise(fixture("pending_conflict", False))
        self.assertEqual(out["decision"], "HOLD")
        for term in ("LC", "BK", "chưa thống nhất", "Quyền VP đã đủ", "YN"):
            self.assertIn(term, out["customer_reply"])
        ticket, = out["next_actions"]
        for text in (ticket["action"], ticket["resume_condition"]):
            for term in ("chờ xác minh YN", "phụ thuộc YN", "dòng độc lập BK", "802 mL [LC", "0,819 L [BK",
                         "lệch 17 mL", "trang 5 ô TF", "trang 5 ô VP", "revision và vị trí"):
                self.assertIn(term, text)
            self.assertEqual(text.count("đối soát"), 1)

    def test_catalog_can_locate_the_wrong_lot_and_keep_its_number_private(self):
        out = advise(fixture("wrong_lot", True))
        ticket, = out["next_actions"]
        for term in ("BK · Phiếu BK · D6 · trang 5 ô BK", "HY-42", "HY-32"):
            self.assertIn(term, ticket["action"])
        self.assertNotIn("HY-42", ticket["resume_condition"])
        self.assertNotIn("HY-42", out["customer_reply"])

    def test_compound_scope_authority_and_source_order(self):
        for p in PROFILES:
            for c in (False, True):
                with self.subTest(profile=p, compound=c):
                    req = fixture(p, c)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=req["records"][::-1])))
                    ready = p in ("index_only", "pending_equal")
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if c and p != "no_policy" else "HOLD")
                    if not ready:
                        self.assertFalse(any(claim["calculation"] for claim in out["claims"]))
                        self.assertNotRegex(out["customer_reply"], r"(?:802|819|0,819)\s*(?:L|mL)")
                    for term in ("đỏ gạch khi đã bóc màng", "38 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in out["customer_reply"], c and p != "no_policy")


if __name__ == "__main__":
    unittest.main()
