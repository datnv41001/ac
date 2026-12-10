"""Synthetic DEV. Only the generic SALES-ADVICE/1 fixture helpers are reused."""
from itertools import product
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
SKU = "BM-68"
SCOPE = "bục trưng mẫu sợi, bản ghép tầng"
HEIGHT = "chiều cao toàn bục"
STATE = "sau khi tháo cả bốn chân"
RECAP = "Nhắc lại giúp em hai mục trên nhé"


def source(sid, field, value, excerpt, unit="", scope=SCOPE):
    row = helpers["row"](sid, field, value, unit, sku=SKU, scope=scope)
    row["excerpt"] = excerpt
    row["record_sha256"] = helpers["digest"]({k:v for k,v in row.items() if k != "record_sha256"})
    return row


def fixtures(conflict, measured=False):
    other = "bục trưng mẫu sợi, bản đơn tầng"
    records = [
        source("P", "mã vách ngăn", "VC-63", "Mã vách ngăn là VC-63."),
        source("T", "mã vách ngăn", "SG-84", "Mã vách ngăn là SG-84.", scope=SCOPE if conflict else other),
        source("F", "màu chân trước", "xanh ô liu", "Chân trước màu xanh ô liu, chỉ ở miếng bọc."),
        source("H", HEIGHT, "562", "Chiều cao toàn bục là 562 mm khi lắp đủ bốn chân.", "mm"),
        source("J", HEIGHT, "223", "Chiều cao toàn bục là 223 mm sau khi tháo cả bốn chân.", "mm", other),
    ]
    if measured:
        records.append(source("M", HEIGHT, "391", "Chiều cao toàn bục là 391 mm sau khi tháo cả bốn chân.", "mm"))
    return records


def request(position, conflict, mode):
    ref = f"({SKU})"
    name = SCOPE.replace(", bản", " bản")
    if position != "end":
        name += (" " if position=="spaced" else "") + ref
    base = f"Với {name}, mã vách ngăn là gì và màu chân trước là gì?"
    followup = {"recap":RECAP, "missing":"Nếu tháo cả bốn chân, chiều cao toàn bục còn bao nhiêu",
                "measured":"Chiều cao toàn bục là bao nhiêu sau khi tháo cả bốn chân"}[mode]
    text = base + " " + followup + (" " + ref if position=="end" else "") + ("." if mode=="recap" else "?")
    return helpers["input_for"](text, fixtures(conflict, measured=mode=="measured"))


def matrix():
    return product(("spaced","tight","end"), (False,True), ("recap","missing","measured"))


class MeasureRecapTests(unittest.TestCase):
    def verify(self, out, conflict, mode):
        absent = mode == "missing"
        self.assertEqual(out["decision"], "PARTIAL" if conflict or absent else "ANSWER")
        claims = [s for c in out["claims"] for s in c["source_ids"]]
        self.assertCountEqual(claims, ["F"] + ([] if conflict else ["P"]) + (["M"] if mode=="measured" else []))
        reply = out["customer_reply"]
        self.assertIn("xanh ô liu, chỉ ở miếng bọc", reply)
        self.assertNotIn("223", reply)
        self.assertNotIn("562", reply)
        self.assertNotIn("SG-84", reply)
        if mode == "measured":
            self.assertIn("391 mm " + STATE, reply)
        self.assertEqual(len(out["missing"]), int(conflict) + int(absent))
        actions = out["next_actions"]
        catalog = [a for a in actions if a["role"] == "catalog_owner"]
        self.assertEqual(len(catalog), int(conflict) + int(absent))
        if catalog:
            self.assertEqual(actions, catalog)
        if conflict:
            ticket, = [a for a in catalog if "phân xử" in a["action"]]
            for literal in ("VC-63 [P · Tổng hợp P · v3 · §2]", "SG-84 [T · Tổng hợp T · v3 · §2]", SKU, SCOPE):
                self.assertIn(literal, ticket["action"])
        if absent:
            ticket, = [a for a in catalog if "phân xử" not in a["action"]]
            for text in (reply, ticket["action"], ticket["resume_condition"]):
                for literal in (HEIGHT, STATE, SKU, "bản ghép tầng"):
                    self.assertIn(literal, text)
            self.assertIn("đo", ticket["action"])

    def test_cli_matrix_contract(self):
        for pos, conflict, mode in matrix():
            with self.subTest(pos=pos, conflict=conflict, mode=mode):
                self.verify(helpers["engine"].advise(request(pos,conflict,mode)),conflict,mode)

    def test_recap_with_bound_sku_is_a_business_noop(self):
        for conflict in (False,True):
            req = request("end", conflict, "recap")
            reference = dict(req, question=req["question"].split("?")[0] + f" ({SKU})?")
            for suffix in (f"({SKU}).", f"(  {SKU.lower()} )!", f"({SKU})?"):
                with self.subTest(conflict=conflict,suffix=suffix):
                    modified = dict(req, question=req["question"].replace(f"({SKU}).",suffix))
                    self.assertEqual(helpers["engine"].advise(modified), helpers["engine"].advise(reference))

    def test_substantive_request_and_unknown_reference_survive(self):
        req = request("end", False, "recap")
        q = req["question"].replace(RECAP, RECAP + ", còn giá bán là bao nhiêu")
        out = helpers["engine"].advise(dict(req,question=q))
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertTrue(any(a["role"]=="sales" and "giá" in a["action"] for a in out["next_actions"]))
        q = req["question"].replace(SKU,"BM-680")
        self.assertEqual(helpers["engine"].advise(dict(req,question=q))["claims"], [])

    def test_exact_removal_and_variant_required(self):
        req = request("spaced", False, "missing")
        for excerpt in ("Chiều cao toàn bục là 288 mm sau khi tháo hai chân.",
                        "Chiều cao toàn bục là 288 mm trước khi tháo cả bốn chân.",
                        "Chưa xác nhận chiều cao toàn bục là 288 mm sau khi tháo cả bốn chân.",
                        "Chiều cao toàn bục là 288 mm khi lắp. Sau khi tháo cả bốn chân chưa đo.",
                        "Chiều cao toàn bục là 288 mm sau khi tháo cả bốn chân phía trước."):
            with self.subTest(excerpt=excerpt):
                row = source("Q", HEIGHT, "288", excerpt, "mm")
                self.verify(helpers["engine"].advise(dict(req,records=req["records"]+[row])), False, "missing")

    def test_alternative_configuration_is_preserved(self):
        req = request("tight", False, "missing")
        q = req["question"].replace("tháo cả bốn chân", "tháo hai chân phía sau")
        out = helpers["engine"].advise(dict(req,question=q))
        ticket, = out["next_actions"]
        for text in (out["customer_reply"], ticket["action"], ticket["resume_condition"]):
            self.assertIn("sau khi tháo hai chân phía sau",text)
            self.assertNotIn("562",text)

    def test_denied_policy_precedes_configuration_and_recap(self):
        req = request("end",False,"measured")
        req["policy"]["authority"] = "expired"
        out = helpers["engine"].advise(req)
        self.assertEqual((out["decision"],out["claims"]), ("HOLD",[]))

    def test_combined_configuration_does_not_reuse_single_change_measurement(self):
        req = request("end",False,"measured")
        for question in (
            f"Với {SKU}, nếu tháo cả bốn chân và gập mặt bục, chiều cao toàn bục còn bao nhiêu?",
            f"Chiều cao toàn bục của bản ghép tầng ({SKU}) là bao nhiêu sau khi tháo cả bốn chân và gập mặt bục?",
        ):
            with self.subTest(question=question):
                if "bản ghép tầng" not in question:
                    question = question.replace(SKU, "bản ghép tầng ("+SKU+")")
                out = helpers["engine"].advise(dict(req,question=question))
                self.assertEqual(out["claims"],[])
                ticket, = out["next_actions"]
                self.assertEqual(ticket["role"], "catalog_owner")
                self.assertIn(STATE + " và gập mặt bục",ticket["action"])

    def test_disputed_measurement_preserves_state_and_both_receipts(self):
        req = request("end",True,"measured")
        req["records"].append(source("N",HEIGHT,"377","Sau khi tháo cả bốn chân, chiều cao toàn bục là 377 mm.","mm"))
        out = helpers["engine"].advise(req)
        self.assertEqual(out["decision"], "PARTIAL")
        self.assertEqual([c["source_ids"] for c in out["claims"]], [["F"]])
        self.assertNotIn("377",out["customer_reply"])
        self.assertNotIn("391",out["customer_reply"])
        ticket, = [a for a in out["next_actions"] if HEIGHT in a["action"]]
        for term in ("phân xử", STATE, HEIGHT, SKU, SCOPE, "391 mm [M · Tổng hợp M · v3 · §2]",
                     "377 mm [N · Tổng hợp N · v3 · §2]"):
            self.assertIn(term, ticket["action"])

    def test_negated_removal_keeps_its_meaning(self):
        req = request("tight",False,"missing")
        out = helpers["engine"].advise(dict(req, question=req["question"].replace("Nếu tháo","Nếu chưa tháo")))
        self.assertEqual(out["decision"],"PARTIAL")
        action, = out["next_actions"]
        self.assertIn("khi chưa tháo cả bốn chân",action["action"])
        self.assertNotIn("sau khi chưa tháo",action["action"])

    def test_recap_keeps_following_real_requests(self):
        req = request("end",True,"recap")
        q = req["question"]+" Chân sau cố định có màu gì?"
        out = helpers["engine"].advise(dict(req,question=q))
        self.assertEqual(len(out["next_actions"]),2)
        self.assertEqual({a["role"] for a in out["next_actions"]},{"catalog_owner"})
        self.assertTrue(any("chân sau cố định" in m for m in out["missing"]))


if __name__ == "__main__":
    unittest.main()
