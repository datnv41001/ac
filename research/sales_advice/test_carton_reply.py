"""Customer wording, source integrity and work assignment for mixed-carton advice."""
from pathlib import Path
import runpy
import unittest

f = runpy.run_path(str(Path(__file__).with_name("test_mixed.py")))
rec, make, advise = f["rec"], f["input_for"], f["engine"].advise
BOTH = f["BOTH"]


def sample(name):
    _, question, rows, _, _ = next(c for c in f["cases"]() if c[0] == name)
    return advise(make(question, rows))


class CustomerReplyTests(unittest.TestCase):
    def test_answer_distinguishes_parent_total_and_children_with_scope_once(self):
        o = sample("fixed-complete")
        reply = o["customer_reply"]
        self.assertIn("12 món", reply)
        self.assertIn("VA-2 có 5 món", reply)
        self.assertIn("VB-7 có 7 món", reply)
        self.assertEqual((reply.count("SET-47"), reply.count("lô xanh")), (1, 1))
        self.assertEqual(o["claims"][0]["source_ids"], ["T"])

    def test_missing_line_is_named_and_assigned(self):
        o = sample("fixed-missing-line")
        self.assertIn("VB-7", o["customer_reply"])
        self.assertNotIn("7 món", o["customer_reply"])
        a = o["next_actions"][0]
        self.assertEqual(a["role"], "catalog_owner")
        for value in ("VB-7", "SET-47", "lô xanh", "bảng kê"):
            self.assertIn(value, a["action"])
        self.assertIn("VB-7", a["resume_condition"])

    def test_conflict_is_disclosed_without_internal_reference(self):
        rows = [rec("DOC-PRIVATE-10","tổng số món","12"), rec("REF-INTERNAL-A","số món của SKU VA-2","5"),
                rec("REF-INTERNAL-B","số món của SKU VA-2","6")]
        o = advise(make(BOTH, rows))
        self.assertEqual(o["decision"], "PARTIAL")
        self.assertIn("khác nhau", o["customer_reply"])
        self.assertIn("VA-2", o["customer_reply"])
        self.assertNotIn("5 món", o["customer_reply"])
        self.assertNotIn("6 món", o["customer_reply"])
        for source_id in ("REF-INTERNAL-A","REF-INTERNAL-B"):
            self.assertNotIn(source_id, o["customer_reply"])
            self.assertIn(source_id, o["next_actions"][0]["action"])

    def test_disputed_total_does_not_suppress_independent_component(self):
        o = sample("conflict-total")
        self.assertIn("khác nhau", o["customer_reply"])
        self.assertIn("VA-2 có 5 món", o["customer_reply"])
        self.assertNotIn("12 món", o["customer_reply"])
        self.assertNotIn("10 món", o["customer_reply"])
        self.assertIn("tổng số món", o["next_actions"][0]["resume_condition"])

    def test_unusable_unit_is_not_reported_as_two_disagreeing_sources(self):
        o = sample("wrong-level")
        self.assertNotIn("khác nhau", o["customer_reply"])
        self.assertNotIn("5 món", o["customer_reply"])
        self.assertIn("12 món", o["customer_reply"])

    def test_source_conditions_and_other_intents_survive(self):
        o = sample("dynamic")
        self.assertIn("có thể đổi giữa các thùng", o["customer_reply"])
        self.assertNotIn("VA-2 có", o["customer_reply"])
        q = BOTH + " Và giá hiện tại bao nhiêu?"
        o = advise(make(q, [rec("T","tổng số món","12")]))
        self.assertEqual(o["decision"], "PARTIAL")
        self.assertIn("giá", o["customer_reply"])
        self.assertEqual({a["role"] for a in o["next_actions"]}, {"catalog_owner", "sales"})

    def test_derived_total_preserves_basis_and_operands(self):
        o = sample("sum-complete")
        self.assertIn("bảng kê đầy đủ", o["customer_reply"])
        self.assertIn("12 món", o["customer_reply"])
        self.assertEqual(o["claims"][0]["source_ids"], ["R","A","B"])

    def test_successive_offline_snapshots(self):
        first = sample("fixed-missing-line")
        complete = sample("fixed-complete")
        revoked = sample("superseded")
        self.assertEqual([x["decision"] for x in (first, complete, revoked)], ["PARTIAL","ANSWER","PARTIAL"])
        self.assertIn("VB-7 có 7 món", complete["customer_reply"])
        self.assertNotIn("7 món", revoked["customer_reply"])
        self.assertNotIn("7 món", first["customer_reply"])

    def test_missing_roster_not_closed_by_only_fixing_one_conflict(self):
        o = sample("conflict-component")
        self.assertIn("danh sách đầy đủ", " ".join(a["resume_condition"] for a in o["next_actions"]))

    def test_rephrasing_never_drops_scope_or_merges_unrelated_facts(self):
        subject = "KIT-24"
        domain = "lô tím / chỉ dùng cho quầy mẫu"
        rows = [rec("X","tổng số món","18",sku=subject,scope=domain),
                rec("Y","số món của SKU M-22","13",sku=subject,scope=domain)]
        o = advise(make(BOTH.replace(f["PARENT"],subject),rows))
        self.assertIn(domain, o["customer_reply"])
        self.assertIn("M-22 có 13 món", o["customer_reply"])
        self.assertEqual(o["customer_reply"].count(subject),1)
        self.assertNotIn("5 món", o["customer_reply"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
