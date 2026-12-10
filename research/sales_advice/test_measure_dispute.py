"""Synthetic DEV for the customer's answer and the separate Catalog decision."""
import itertools
from pathlib import Path
import runpy
import unittest

shared = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
SKU = "CN-58"
SCOPE = "bàn cân nhãn, bản lắp ghép"
HEIGHT = "chiều cao toàn bàn"
REMOVAL = "sau khi tháo cả bốn chân"
POSE = "mặt bàn nằm ngang"
LEAD = "Bàn cân nhãn bản lắp ghép dùng mã tấm kê nào và màu chân trước là màu gì?"
RECAP = "Đọc lại hai thông tin ấy cho mình nhé"
FOLLOWUPS = {"plain": "Chiều cao toàn bàn là bao nhiêu sau khi tháo cả bốn chân và mặt bàn nằm ngang",
             "inverted": "Chiều cao toàn bàn là bao nhiêu khi mặt bàn nằm ngang sau khi tháo cả bốn chân",
             "joined": RECAP + ", rồi cho biết chiều cao toàn bàn sau khi tháo cả bốn chân, mặt bàn nằm ngang",
             "recap": RECAP}


def record(sid, field, value, unit, excerpt, revision, locator, **options):
    row = shared["row"](sid, field, value, unit, sku=SKU, scope=options.pop("scope", SCOPE), **options)
    row.update(excerpt=excerpt, revision=revision, locator=locator)
    row["record_sha256"] = shared["digest"]({k:v for k,v in row.items() if k != "record_sha256"})
    return row


def measurement(sid, value, unit, revision, locator, pose=POSE, **options):
    text = f"Chiều cao toàn bàn là {value} {unit} {REMOVAL}, {pose}."
    return record(sid, HEIGHT, value, unit, text, revision, locator, **options)


def request(style, code_dispute, mode):
    records = [record("TR","mã tấm kê","XP-56","","Mã tấm kê là XP-56.","T4","mục K"),
               record("MG","màu chân trước","xanh ngọc","","Chân trước màu xanh ngọc, chỉ ở viền.","A5","mục C")]
    if code_dispute:
        records.append(record("VT","mã tấm kê","FK-17","","Mã tấm kê là FK-17.","V1","mục D"))
    if mode != "absent":
        records.append(measurement("DX","314","mm","Z6","dòng 15"))
    if mode == "disputed":
        records.append(measurement("BY","32,8","cm","I8","trang 4 ô B"))
    if mode == "equivalent":
        records.append(measurement("BY","31,4","cm","I8","trang 4 ô B"))
    q = f"{LEAD} {FOLLOWUPS[style]} ({SKU})?" if style else LEAD.replace("?",f" ({SKU})?")
    return shared["input_for"](q, records)


def matrix():
    return itertools.product(FOLLOWUPS, (False,True), ("disputed","equivalent","absent"))


class MeasurementDisputeTests(unittest.TestCase):
    def verify(self, out, style, code_dispute, mode):
        asks_height = style != "recap"
        contested = asks_height and mode == "disputed"
        missing = asks_height and mode == "absent"
        self.assertEqual(out["decision"],"PARTIAL" if contested or missing or code_dispute else "ANSWER")
        claims = [s for c in out["claims"] for s in c["source_ids"]]
        self.assertIn("MG",claims)
        self.assertEqual("TR" in claims,not code_dispute)
        self.assertIn("chỉ ở viền",out["customer_reply"])
        self.assertEqual(len(out["missing"]),int(code_dispute)+int(contested or missing))
        if contested or missing or code_dispute:
            self.assertEqual([a["role"] for a in out["next_actions"]], ["catalog_owner"]*len(out["missing"]))
        if asks_height and mode == "equivalent":
            self.assertTrue({"DX","BY"} & set(claims))
            self.assertIn(POSE,out["customer_reply"])
        if code_dispute:
            ticket, = [a for a in out["next_actions"] if "mã tấm kê" in a["action"]]
            for detail in ("XP-56 [TR · Tổng hợp TR · T4 · mục K]","FK-17 [VT · Tổng hợp VT · V1 · mục D]"):
                self.assertIn(detail,ticket["action"])
        if contested or missing:
            work, = [a for a in out["next_actions"] if HEIGHT in a["action"]]
            for detail in (SKU,SCOPE,REMOVAL,POSE):
                self.assertIn(detail,work["action"])
            if missing:
                self.assertIn("đo và ghi",work["action"])
            else:
                msg, = [m for m in out["missing"] if HEIGHT in m]
                self.assertIn("chưa thống nhất",msg)
                self.assertIn(msg,out["customer_reply"])
                for detail in ("phân xử","314 mm [DX · Tổng hợp DX · Z6 · dòng 15]",
                               "32,8 cm [BY · Tổng hợp BY · I8 · trang 4 ô B]"):
                    self.assertIn(detail,work["action"])
                self.assertNotIn("đo và ghi",work["action"])
                self.assertIn("giá trị áp dụng",work["resume_condition"])
                for detail in ("314","32,8","Z6","I8"):
                    self.assertNotIn(detail,out["customer_reply"])
                self.assertFalse({"DX","BY"} & set(claims))

    def test_customer_and_catalog_on_new_product(self):
        for args in matrix():
            with self.subTest(args=args):
                self.verify(shared["engine"].advise(request(*args)), *args)

    def test_recap_with_final_sku_adds_no_task(self):
        for conflict in (True,False):
            self.assertEqual(shared["engine"].advise(request("recap",conflict,"absent")),
                             shared["engine"].advise(request(None,conflict,"absent")))

    def test_source_order_does_not_change_disputed_alternatives(self):
        req = request("plain", False, "disputed")
        actual = shared["engine"].advise(req)
        self.assertEqual(actual,shared["engine"].advise(dict(req,records=list(reversed(req["records"])))))

    def test_nonmatching_and_superseded_rows_are_not_alternatives(self):
        req = request("plain",False,"disputed")
        for row in (measurement("N1","284","mm","v2","p3",pose="mặt bàn nghiêng"),
                    measurement("N2","715","mm","v5","p8",state="superseded"),
                    measurement("N3","398","mm","v4","p1",scope="bàn cân nhãn, bản nguyên khối")):
            req["records"].append(row)
        out = shared["engine"].advise(req)
        self.verify(out,"plain",False,"disputed")
        for wrong in ("284","715","398"):
            self.assertNotIn(wrong,str(out))

    def test_distinct_or_unknown_poses_do_not_establish_conflict(self):
        req = request("plain", False, "single")
        req["question"] = req["question"].replace(" và mặt bàn nằm ngang","")
        for excerpt in ("Chiều cao toàn bàn là 488 mm sau khi tháo cả bốn chân, mặt bàn dựng đứng.",
                        "Chiều cao toàn bàn là 488 mm sau khi tháo cả bốn chân."):
            with self.subTest(excerpt=excerpt):
                other = record("KV",HEIGHT,"488","mm",excerpt,"H5","ô 8")
                out = shared["engine"].advise(dict(req,records=req["records"]+[other]))
                self.assertNotIn("chưa thống nhất",out["customer_reply"])
                self.assertIn("tư thế",out["customer_reply"])
                self.assertNotIn("488",out["customer_reply"])

    def test_recap_with_actual_price_question_keeps_one_sales_task(self):
        req = request("recap",False,"single")
        req["question"] = req["question"].replace(f" ({SKU})?",f", rồi báo giá bán ({SKU})?")
        out = shared["engine"].advise(req)
        action, = out["next_actions"]
        self.assertEqual(action["role"],"sales")
        self.assertIn("giá",action["action"])
        self.assertEqual(len(out["missing"]),1)

    def test_invalid_digest_never_enters_customer_or_catalog_evidence(self):
        req = request("plain", False, "disputed")
        req["records"][-1]["locator"] = "trang khác"
        with self.assertRaisesRegex(ValueError,"^record_digest$"):
            shared["engine"].advise(req)

    def test_only_height_asked_one_dispute_and_no_supported_answer(self):
        req = request("plain",False,"disputed")
        req["question"] = req["question"].replace(LEAD, SCOPE.replace(",","") + ":")
        out = shared["engine"].advise(req)
        self.assertEqual((out["decision"],out["claims"]),("HOLD",[]))
        self.assertIn("Hai phiếu hiện hành chưa thống nhất",out["customer_reply"])
        action, = out["next_actions"]
        self.assertEqual(action["role"],"catalog_owner")
        self.assertTrue(all(s in action["action"] for s in ("314 mm","32,8 cm","Z6","I8")))


if __name__ == "__main__":
    unittest.main()
