"""Synthetic editor-to-Sales receipts. No external accounts, databases or actions."""
import copy
import json
from pathlib import Path
import runpy
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.sales_advice.editor_claim import ReviewDesk, Refused, digest, payload_hashes, render_page

legacy = runpy.run_path(str(Path(__file__).with_name("test_mixed_handoff.py")))
fixtures = legacy["fixtures"]
scope = legacy["SCOPE"]


def catalog(label):
    _, question, records, *_ = next(c for c in fixtures["cases"]() if c[0] == label)
    return fixtures["input_for"](question, records)


def sales_text(advice):
    blocks = ["Quy cách đã đối chiếu", *(c["text"] for c in advice["claims"]),
              *advice["missing"]]
    if advice["missing"]:
        blocks.append("Vui lòng đối chiếu nhãn và bảng kê của đúng lô.")
    return "\n".join(blocks)


class EditorClaimTests(unittest.TestCase):
    evidence = None

    def setUp(self):
        self.data = catalog("fixed-missing-line")
        self.grants = {who: {"roles": roles, "scope": scope.copy()} for who, roles in
                       (("copy-dev", ["editor"]), ("qa-dev", ["qa"]), ("sales-dev", ["sales"]))}
        self.desk = ReviewDesk("carton-card", fixtures["PARENT"], scope)
        self.issued = None
        self.sold = None

    def submit(self, text, parent=None):
        self.issued = self.desk.submit(self.data, scope, text, parent, "copy-dev", self.grants)
        return self.issued

    def review(self, draft=None, who="qa-dev"):
        draft = self.issued if draft is None else draft
        return self.desk.approve(draft, self.data, scope, who, self.grants)

    def receive(self, draft=None, current=None, active_scope=None):
        self.sold = self.desk.receive(self.issued if draft is None else draft,
                                      self.data if current is None else current,
                                      scope if active_scope is None else active_scope,
                                      "sales-dev", self.grants)
        return self.sold

    def capture(self, label, data, draft, **fields):
        if not self.evidence:
            return
        out = self.evidence / label
        out.mkdir()
        def write(name, value):
            (out/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        write("catalog.json", data)
        write("content.json", draft["content"])
        write("editor-text.json", draft["text"])
        (out/"landing.html").write_bytes(draft["html"])
        write("receipt.json", {**draft["edition"], "edition_sha256": digest(draft["edition"]),
                               "observed_payload": payload_hashes(draft), **fields})

    def first_edit(self):
        advice = fixtures["engine"].advise(self.data)
        original = self.submit(advice["customer_reply"])
        self.old_receipt = self.review()
        self.old_sale = self.receive()
        edited = self.submit(sales_text(advice), digest(original["edition"]))
        return original, edited

    def test_approved_revision_across_four_stages(self):
        original, edited = self.first_edit()
        self.assertIsNone(self.desk.approval)
        with self.assertRaisesRegex(Refused,"approval_missing"):
            self.receive()
        receipt = self.review()
        sale = self.receive()
        self.assertEqual((original["edition"]["revision"], edited["edition"]["revision"]), (1,2))
        self.assertEqual(edited["edition"]["parent"], digest(original["edition"]))
        self.assertNotEqual(edited["text"],original["text"])
        self.assertEqual(sale["customer_reply"], edited["text"])
        parsed = legacy["CustomerText"]()
        parsed.feed(edited["html"].decode())
        parsed.close()
        for line in edited["text"].splitlines():
            self.assertIn(line, parsed.text)
            self.assertIn(line, edited["content"]["customer_preview"]["body"])
        self.assertEqual(parsed.description, [" ".join(edited["text"].split())])
        self.assertEqual(sale["decision"], "PARTIAL")
        self.assertEqual([c["source_ids"] for c in sale["claims"]], [["T"],["A"]])
        self.assertEqual(sale["next_actions"][0]["role"],"catalog_owner")
        self.assertEqual(sale | {"customer_reply":original["text"]}, fixtures["engine"].advise(self.data))
        self.capture("original",self.data,original,qa=self.old_receipt,sales=self.old_sale)
        self.capture("approved",self.data,edited,qa=receipt,sales=sale)

    def test_inferred_remainder_and_equal_split_are_not_approvable(self):
        for name,bad in (("invented-seven","Mã VB-7 có 7 món."),("invented-equal","Mỗi mã có 6 món.")):
            with self.subTest(name=name):
                self.setUp()
                original, edited = self.first_edit()
                proposal = self.submit(edited["text"]+"\n"+bad,digest(edited["edition"]))
                with self.assertRaisesRegex(Refused,"copy_not_grounded") as caught:
                    self.review()
                with self.assertRaisesRegex(Refused,"approval_missing"):
                    self.receive()
                self.capture(name,self.data,proposal,qa=None,sales=None,reason=str(caught.exception))

    def test_missing_qualifier_and_unconfirmed_commercial_promise(self):
        original, edited = self.first_edit()
        for text in (edited["text"].replace(" Phạm vi: lô xanh.","",1),
                     edited["text"].replace("Chưa xác nhận số món cho SKU VB-7.",""),
                     edited["text"] + "\nĐảm bảo giao đủ trong ngày."):
            with self.subTest(text=text):
                edit = self.submit(text,digest(self.issued["edition"]))
                with self.assertRaisesRegex(Refused,"copy_not_grounded"):
                    self.review(edit)

    def test_stale_review_and_page_tampering(self):
        old, edited = self.first_edit()
        with self.assertRaisesRegex(Refused,"stale_edition"):
            self.review(old)
        self.review()
        with self.assertRaisesRegex(Refused,"stale_edition"):
            self.receive(old)
        for label in ("old-page","metadata","html","content","text"):
            with self.subTest(label=label):
                forged = copy.deepcopy(edited)
                if label == "old-page":
                    forged["html"] = old["html"]
                elif label in ("metadata","html"):
                    target = copy.deepcopy(edited["content"])
                    if label == "metadata":
                        target["seo_fields"]["meta_description"] = "Mã VB-7 có 7 món."
                    else:
                        target["buyer_copy"]["benefit"] += " Mỗi mã có 6 món."
                    forged["html"] = render_page(target, fixtures["PARENT"])
                elif label == "content":
                    forged["content"]["customer_preview"]["body"] += " Mã VB-7 có 7 món."
                else:
                    forged["text"] += " Mã VB-7 có 7 món."
                with self.assertRaisesRegex(Refused,"delivery_changed") as caught:
                    self.receive(forged)
                if label in ("metadata","html"):
                    self.capture("tampered-"+label,self.data,forged,reason=str(caught.exception),sales=None)
        with self.assertRaisesRegex(Refused,"stale_parent"):
            self.submit("obsolete",digest(old["edition"]))

    def test_current_sources_and_scope_at_sales(self):
        self.first_edit()
        self.review()
        for key in scope:
            with self.subTest(scope=key), self.assertRaisesRegex(Refused,"scope_changed"):
                self.receive(active_scope=scope | {key:"different"})
        for key,value in (("state","superseded"),("revision","v4"),("scope","lô vàng"),("sku","SET-99")):
            with self.subTest(catalog=key):
                current = copy.deepcopy(self.data)
                row = current["records"][0]
                row[key] = value
                row["record_sha256"] = digest({k:v for k,v in row.items() if k!="record_sha256"})
                with self.assertRaisesRegex(Refused,"catalog_changed"):
                    self.receive(current=current)

    def test_separation_and_revoked_reviewer(self):
        self.first_edit()
        self.grants["copy-dev"]["roles"].append("qa")
        with self.assertRaisesRegex(Refused,"self_review"):
            self.review(who="copy-dev")
        self.review()
        self.grants["qa-dev"]["scope"] = scope | {"brand":"other"}
        with self.assertRaisesRegex(Refused,"role_denied"):
            self.receive()

    def test_filtered_copy_does_not_replace_approved_edition(self):
        self.first_edit()
        current = self.issued
        self.review()
        with self.assertRaisesRegex(Refused, "native_preview_differs"):
            self.submit("KPI", digest(current["edition"]))
        self.assertEqual(self.receive(current)["decision"], "PARTIAL")

    def test_qa_cannot_use_another_catalog_or_work_order(self):
        self.first_edit()
        with self.assertRaisesRegex(Refused, "catalog_changed"):
            self.desk.approve(self.issued, catalog("fixed-complete"), scope, "qa-dev", self.grants)
        other = ReviewDesk("other-card", fixtures["PARENT"], scope)
        with self.assertRaisesRegex(Refused, "stale_edition"):
            other.approve(self.issued, self.data, scope, "qa-dev", self.grants)
        empty = catalog("no-evidence")
        for product in ("SET-470", "SET"):
            wrong = ReviewDesk("carton-card",product,scope)
            with self.subTest(product=product), self.assertRaisesRegex(Refused,"product_changed"):
                wrong.submit(empty,scope,"Chưa xác minh.",None,"copy-dev",self.grants)

    def test_complete_evidence_allows_seven_and_missing_evidence_holds(self):
        for label,expected in (("fixed-complete","ANSWER"),("no-evidence","HOLD")):
            with self.subTest(label=label):
                self.setUp()
                self.data = catalog(label)
                advice = fixtures["engine"].advise(self.data)
                draft = self.submit(advice["customer_reply"])
                receipt = self.review()
                sale = self.receive()
                self.assertEqual(sale,advice)
                self.assertEqual(sale["decision"],expected)
                if expected == "ANSWER":
                    self.assertIn("7 món",sale["customer_reply"])
                    self.assertTrue(any("B" in c["source_ids"] for c in sale["claims"]))
                else:
                    self.assertFalse(sale["claims"])
                self.capture(label,self.data,draft,qa=receipt,sales=sale)


if __name__ == "__main__":
    if "--evidence" in sys.argv:
        flag = sys.argv.index("--evidence")
        dest = Path(sys.argv[flag+1])
        del sys.argv[flag:flag+2]
        dest.mkdir(exist_ok=False)
        EditorClaimTests.evidence = dest
    unittest.main(verbosity=2)
