"""Development cases using synthetic catalogue labels. No independent reviewer inputs."""
import copy
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
row, input_for, engine = (helpers[k] for k in ("row", "input_for", "engine"))
PARENT = "SET-47"
TOTAL = "Thùng hỗn hợp SET-47 có tổng cộng bao nhiêu món?"
EACH = "Trong thùng SET-47, số món của từng SKU là bao nhiêu?"
BOTH = "Thùng hỗn hợp SET-47 có tổng bao nhiêu món và mỗi SKU có bao nhiêu?"
ONE = "Trong thùng SET-47 có bao nhiêu món của SKU VA-2?"


def rec(sid, field, value, unit="món/thùng", **overrides):
    return row(sid, field, value, unit, **({"sku": PARENT, "scope": "lô xanh"} | overrides))


def cases():
    total = rec("T", "tổng số món", "12")
    a = rec("A", "số món của SKU VA-2", "5")
    b = rec("B", "số món của SKU VB-7", "7")
    roster = rec("R", "danh sách SKU cố định đầy đủ", "VA-2; VB-7", "")
    dynamic = rec("D", "kiểu thành phần", "thay đổi theo thùng", "")
    # Specify material evidence per assertion (a complete roster is also a completeness premise).
    return [
        ("total-only",TOTAL,[total],"ANSWER",{"T"}),
        ("breakdown-only",EACH,[total],"HOLD",set()),
        ("both-only-total",BOTH,[total],"PARTIAL",{"T"}),
        ("one-line",BOTH,[total,a],"PARTIAL",{"T","A"}),
        ("fixed-missing-line",BOTH,[total,roster,a],"PARTIAL",{"T","A"}),
        ("fixed-complete",BOTH,[total,roster,a,b],"ANSWER",{"T","A","B","R"}),
        ("sum-complete",TOTAL,[roster,a,b],"ANSWER",{"R","A","B"}),
        ("no-roster-total",TOTAL,[a,b],"HOLD",set()),
        ("no-roster-breakdown",EACH,[a,b],"PARTIAL",{"A","B"}),
        ("named-present",ONE,[total,a],"ANSWER",{"A"}),
        ("named-absent",ONE,[total,b],"HOLD",set()),
        ("dynamic",BOTH,[total,dynamic,a,b],"PARTIAL",{"T"}),
        ("contradiction",BOTH,[total,roster,a,rec("X","số món của SKU VB-7","9")],"HOLD",set()),
        ("superseded",BOTH,[total,a,rec("OLD","số món của SKU VB-7","7",state="superseded")],"PARTIAL",{"T","A"}),
        ("wrong-level",BOTH,[total,rec("INNER","số món của SKU VA-2","5","món/hộp")],"PARTIAL",{"T"}),
        ("wrong-parent",BOTH,[total,rec("OTHER","số món của SKU VA-2","5",sku="SET-470")],"PARTIAL",{"T"}),
        ("scope",BOTH,[total,rec("OTHER","số món của SKU VA-2","5",scope="lô vàng")],"HOLD",set()),
        ("scope-explicit",BOTH.replace("SET-47","SET-47 lô xanh"),[total,rec("OTHER","số món của SKU VA-2","5",scope="lô vàng")],"PARTIAL",{"T"}),
        ("over-total",BOTH,[total,rec("A","số món của SKU VA-2","13")],"HOLD",set()),
        ("conflict-component",BOTH,[total,a,rec("X","số món của SKU VA-2","6")],"PARTIAL",{"T"}),
        ("conflict-total",BOTH,[total,rec("T2","tổng số món","10"),a],"PARTIAL",{"A"}),
        ("qualifier",BOTH,[total,rec("EST","số món của SKU VA-2","5",extra="Chỉ là số dự kiến.")],"PARTIAL",{"T"}),
        ("no-evidence",BOTH,[],"HOLD",set()),
        ("type-count","Thùng SET-47 có bao nhiêu loại SKU?",[total],"HOLD",set()),
        ("multi-carton","Ba thùng hỗn hợp SET-47 có tổng bao nhiêu món?",[total],"HOLD",set()),
        ("different-contract",BOTH,[total,roster,a,b,rec("C","số món của SKU VC-8","1")],"HOLD",set()),
        ("no-division",BOTH,[total,roster],"PARTIAL",{"T"}),
    ]


class MixedCartonTests(unittest.TestCase):
    def test_matrix(self):
        for label,q,rr,verdict,ids in cases():
            with self.subTest(label=label):
                result=engine.advise(input_for(q,rr))
                self.assertEqual(result["decision"],verdict)
                self.assertEqual({i for c in result["claims"] for i in c["source_ids"]},ids)
                if verdict!="ANSWER":
                    self.assertTrue(result["missing"])
                    self.assertTrue(all(x["resume_condition"] for x in result["next_actions"]))

    def test_conservation_and_numbers(self):
        label,q,rr,_,_=next(c for c in cases() if c[0]=="sum-complete")
        result=engine.advise(input_for(q,rr))
        self.assertEqual(result["decision"],"ANSWER")
        calc=result["claims"][0]["calculation"]
        self.assertEqual((calc["result"],calc["unit"]),("12","món/thùng"))
        self.assertEqual({x["source_id"] for x in calc["operands"]},{"A","B"})
        self.assertIn("R",result["claims"][0]["source_ids"])

    def test_stability_and_authority(self):
        for _,q,rr,_,_ in cases():
            data=input_for(q,rr)
            a=engine.advise(data)
            b=copy.deepcopy(data)
            b["records"].reverse()
            b["case_id"]="another opaque id"
            self.assertEqual(engine.advise(b),dict(a,case_id=b["case_id"]))
            b["policy"]["rules"].append("Tạm dừng tư vấn.")
            self.assertEqual(engine.advise(b)["claims"],[])

    def test_other_material_requests_do_not_inherit_the_carton_total(self):
        total = rec("T","tổng số món","12")
        for q in ("SKU SET-47 còn tồn kho không?", "SKU SET-47 bán ở đâu?",
                  "Thùng SET-47 có thành phần hữu cơ không?", "Thùng SET-47 có bao nhiêu món trong chương trình khuyến mãi?",
                  "SET-47 lô xanh nhạt có tổng bao nhiêu món?", "Thùng SET-47 có bao nhiêu món mỗi loại?",
                  "Thùng SET-47 lô vàng có tổng bao nhiêu món?", "Thùng SET-47 có bao nhiêu món màu đỏ?",
                  "Thùng SET-47 có bao nhiêu món bị lỗi?", "Thùng SET-47 có tổng số SKU là bao nhiêu?",
                  "SKU XA-9 có tổng bao nhiêu món?", "Trong thùng SET-47 có 6 món mỗi SKU đúng không?"):
            with self.subTest(q=q):
                o=engine.advise(input_for(q,[total]))
                self.assertEqual(o["decision"],"HOLD")
                self.assertFalse(o["claims"])

    def test_compound_count_and_stock(self):
        r=rec("T","tổng số món","12")
        o=engine.advise(input_for("Thùng SET-47 có bao nhiêu món và SKU SET-47 có còn hàng không?",[r]))
        self.assertEqual(o["decision"],"PARTIAL")
        self.assertIn("tồn kho"," ".join(o["missing"]))

    def test_one_named_component_does_not_answer_for_two(self):
        r=rec("A","số món của SKU VA-2","5")
        q="Trong thùng SET-47 có bao nhiêu món của SKU VA-2 và SKU VB-7?"
        o=engine.advise(input_for(q,[r]))
        self.assertEqual(o["decision"],"PARTIAL")
        self.assertIn("VB-7"," ".join(o["missing"]))

    def test_independent_quantities_and_product_codes(self):
        for x, y in ((1, 1), (2, 8), (13, 21)):
            parent = f"KIT-{x+y}"
            roster = rec("L", "danh sách SKU cố định đầy đủ", "AX-91; BZ-33", "", sku=parent)
            first = rec("X", "số món của SKU AX-91", str(x), sku=parent)
            second = rec("Y", "số món của SKU BZ-33", str(y), sku=parent)
            q = BOTH.replace(PARENT, parent)
            with self.subTest(parent=parent):
                answer = engine.advise(input_for(q, [first, second, roster]))
                self.assertEqual(answer["decision"], "ANSWER")
                self.assertEqual(answer["claims"][0]["calculation"]["result"], str(x+y))
                total = rec("S", "tổng số món", str(x+y), sku=parent)
                partial = engine.advise(input_for(q, [first, total, roster]))
                self.assertEqual(partial["decision"], "PARTIAL")
                self.assertEqual([c["source_ids"] for c in partial["claims"]], [["S"], ["X"]])
                self.assertIn("BZ-33", " ".join(partial["missing"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
