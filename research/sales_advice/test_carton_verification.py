"""Synthetic DEV: follow the buyer link and read the corresponding Catalog task."""
from html.parser import HTMLParser
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_editor_claim.py")))
f = helpers["fixtures"]
scope = helpers["scope"]
ReviewDesk, Refused = helpers["ReviewDesk"], helpers["Refused"]


class BuyerPage(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links, self.sections, self.active, self.tags = [], {}, None, []
        self.feed(html.decode("utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append(tag)
        if tag == "a":
            self.links.append(attrs.get("href"))
        if tag == "section" and "id" in attrs:
            self.active = attrs["id"]
            assert self.active not in self.sections
            self.sections[self.active] = []

    def handle_endtag(self, tag):
        if tag == "section":
            self.active = None

    def handle_data(self, data):
        if self.active:
            self.sections[self.active].append(data)


class CartonVerificationTests(unittest.TestCase):
    def setUp(self):
        self.data = helpers["catalog"]("fixed-missing-line")
        self.grants = {r: {"roles": [r], "scope": scope} for r in ("editor", "qa", "sales")}

    def flow(self, data, product="SET-47"):
        desk = ReviewDesk("dev-verify", product, scope)
        advice = f["engine"].advise(data)
        text = advice["customer_reply"]
        draft = desk.submit(data, scope, text, None, "editor", self.grants)
        desk.approve(draft, data, scope, "qa", self.grants)
        sale = desk.receive(draft, data, scope, "sales", self.grants)
        page = BuyerPage(draft["html"])
        self.assertEqual(len(page.links), 1)
        self.assertTrue(page.links[0].startswith("#"))
        target = page.links[0][1:]
        self.assertIn(target, page.sections)
        self.assertTrue({"form", "script", "input", "select"}.isdisjoint(page.tags))
        return draft, sale, " ".join(page.sections[target])

    def test_partial_links_to_exact_lot_and_unverified_component(self):
        draft, sale, target = self.flow(self.data)
        for term in ("SET-47", "lô xanh", "VB-7", "bảng kê"):
            self.assertIn(term, target)
        self.assertNotIn("7 món", target)
        self.assertNotIn("Tổng hợp R", draft["html"].decode())
        self.assertEqual(sale["decision"], "PARTIAL")
        self.assertEqual([c["source_ids"] for c in sale["claims"]], [["T"], ["A"]])

    def test_catalog_receives_document_revision_locator_and_membership_only(self):
        action = f["engine"].advise(self.data)["next_actions"][0]
        self.assertEqual(action["role"], "catalog_owner")
        for value in ("Tổng hợp R", "v3", "§2", "thành phần", "VB-7"):
            self.assertIn(value, action["action"])
        self.assertIn("số món", action["resume_condition"])

    def test_revised_roster_changes_page_and_internal_reference(self):
        roster = f["rec"]("PACK-REF", "danh sách SKU cố định đầy đủ", "VA-2; VC-8", "")
        roster.update(document="Danh mục nội bộ", revision="v9", locator="dòng 15")
        roster["record_sha256"] = f["engine"].canonical_hash({k:v for k,v in roster.items() if k!="record_sha256"})
        self.data["records"][1] = roster
        draft, sale, target = self.flow(self.data)
        self.assertIn("VC-8", target)
        self.assertNotIn("VB-7", target)
        action = sale["next_actions"][0]["action"]
        for value in ("PACK-REF", "Danh mục nội bộ", "v9", "dòng 15", "VC-8"):
            self.assertIn(value, action)
        self.assertNotIn("PACK-REF", draft["html"].decode())

    def test_revoked_out_of_scope_or_disputed_roster_cannot_ground_a_task(self):
        for variant in ("superseded", "wrong-lot", "conflicting"):
            with self.subTest(variant=variant):
                data = helpers["catalog"]("fixed-missing-line")
                roster = data["records"][1]
                if variant == "conflicting":
                    data["records"].append(f["rec"]("R2", f["engine"].CARTON_ROSTER, "VA-2; VC-8", ""))
                else:
                    if variant == "superseded":
                        roster["state"] = "superseded"
                    else:
                        data["question"] = data["question"].replace("SET-47", "SET-47 lô xanh")
                        roster["scope"] = "lô vàng"
                    roster["record_sha256"] = f["engine"].canonical_hash({k:v for k,v in roster.items() if k!="record_sha256"})
                _, sale, target = self.flow(data)
                action = sale["next_actions"][0]["action"]
                self.assertNotIn("Tổng hợp R", action)
                self.assertNotIn("VB-7", target)
                self.assertNotIn("lô vàng", target)

    def test_hold_never_picks_a_lot_and_complete_points_to_supported_counts(self):
        for label in ("no-evidence", "scope", "fixed-complete"):
            with self.subTest(label=label):
                _, sale, target = self.flow(helpers["catalog"](label))
                self.assertIn("SET-47", target)
                if sale["decision"] == "HOLD":
                    self.assertIn("mã lô", target)
                    self.assertNotIn("7 món", target)
                else:
                    self.assertEqual(sale["decision"], "ANSWER")
                    self.assertIn("VB-7", target)
                    self.assertIn("7 món/thùng", target)

    def test_non_fixture_identifiers_and_escaped_label(self):
        product, lot = "PACK-99", "lô tím <em>mẫu</em>"
        rows = [f["rec"]("TOT", "tổng số món", "14", sku=product, scope=lot),
                f["rec"]("LIST", f["engine"].CARTON_ROSTER, "ZX-2; MA-3", "", sku=product, scope=lot)]
        data = f["input_for"](f["BOTH"].replace("SET-47", product), rows)
        draft, _, target = self.flow(data, product)
        for term in (product, lot, "MA-3", "ZX-2"):
            self.assertIn(term, target)
        self.assertNotIn(b"<em>", draft["html"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
