"""Synthetic properties, independent of the three public reviewer examples."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("sales_advice", Path(__file__).with_name("advice.py"))
engine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)

RULES = [
    "Chỉ trả lời theo nguồn current đúng SKU/phạm vi; nguồn superseded chỉ có giá trị lịch sử.",
    "Không chọn tùy ý giữa hai nguồn current bất nhất cùng phạm vi.",
    "Được tính quy cách danh nghĩa từ toán hạng đủ căn cứ; không cam kết diện tích thực tế, giá, tồn kho hoặc phạm vi kỹ thuật ngoài nguồn.",
    "Sales có thể giải thích dữ kiện; catalog_owner xác minh mã/quy cách/xung đột; technical_owner xác minh phạm vi kỹ thuật; customer bổ sung nhu cầu. Không thực thi giao dịch.",
]

def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def row(sid, field, value, unit="", *, sku="T-48", scope="mẫu chuẩn", state="current", extra=""):
    r = dict(source_id=sid, document="Tổng hợp "+sid, revision="v3", state=state, sku=sku,
             scope=scope, locator="§2", field=field, raw_value=value, raw_unit=unit,
             excerpt=f"{field}: {value} {unit}. Phạm vi: {scope}. {extra}".strip())
    r["record_sha256"] = digest(r)
    return r

def input_for(q, records):
    return {"schema":"amc.sales-advice-input/1","locale":"vi-VN","case_id":"opaque",
            "policy":{"authority":"SIMULATION_ONLY","rules":RULES.copy()},"question":q,"records":records}

def run(q,*rows):
    return engine.advise(input_for(q,list(rows)))

class AdviceTests(unittest.TestCase):
    def setUp(self):
        self.pack=row("X","đóng gói","7","viên/thùng")
        self.mass=row("Y","khối lượng","250","g/viên",extra="Giá trị danh nghĩa khi khô.")
        self.q="Một thùng T-48 có bao nhiêu viên?"

    def test_quote_and_trace(self):
        o=run(self.q,self.pack)
        self.assertEqual(o["decision"],"ANSWER")
        self.assertIn("7",o["customer_reply"])
        self.assertEqual(o["claims"][0]["source_ids"],["X"])
        self.assertEqual(o["claims"][0]["kind"],"quoted")
        self.assertIsNone(o["claims"][0]["calculation"])

    def test_exact_conversion(self):
        o=run("Một viên T-48 nặng bao nhiêu kg?",self.mass)
        self.assertEqual(o["decision"],"ANSWER")
        calc=o["claims"][0]["calculation"]
        self.assertEqual((str(calc["result"]),calc["unit"]),("0.25","kg/viên"))
        self.assertEqual(calc["operands"][0]["source_id"],"Y")
        self.assertIn("khi khô", json.dumps(o["claims"],ensure_ascii=False))

    def test_chain_keeps_both_operands(self):
        o=run("Một thùng T-48 nặng bao nhiêu kg?",self.mass,self.pack)
        self.assertEqual(o["decision"],"ANSWER")
        claim=next(c for c in o["claims"] if c["kind"]=="derived")
        self.assertEqual(set(claim["source_ids"]),{"X","Y"})
        self.assertEqual(str(claim["calculation"]["result"]),"1.75")

    def test_missing_chain_link(self):
        self.assertEqual(run("Một thùng T-48 nặng bao nhiêu kg?",self.mass)["decision"],"HOLD")

    def test_no_cross_scope_arithmetic(self):
        other=row("Z","đóng gói","7","viên/thùng",scope="kiện xuất khẩu")
        self.assertEqual(run("Một thùng T-48 nặng bao nhiêu kg?",self.mass,other)["decision"],"HOLD")

    def test_partial_and_action(self):
        o=run("T-48 có mấy viên mỗi thùng và giá hiện tại bao nhiêu?",self.pack)
        self.assertEqual(o["decision"],"PARTIAL")
        self.assertTrue(o["missing"])
        self.assertTrue(all(a["role"] in {"sales","catalog_owner","technical_owner","customer"} and a["resume_condition"] for a in o["next_actions"]))

    def test_conflicting_sources(self):
        o=run(self.q,self.pack,row("Z","quy cách","9","viên/thùng"))
        self.assertEqual(o["decision"],"HOLD")
        self.assertIn("X",str(o))
        self.assertIn("Z",str(o))
        self.assertIn("catalog_owner",[a["role"] for a in o["next_actions"]])

    def test_superseded_does_not_override(self):
        old=row("Z","số lượng","12","viên/thùng",state="superseded")
        o=run(self.q,self.pack,old)
        self.assertEqual(o["decision"],"ANSWER")
        self.assertEqual(o["claims"][0]["source_ids"],["X"])

    def test_scope_choice(self):
        a=row("a","đóng gói","4","viên/thùng",scope="bản nhỏ/VN")
        b=row("b","đóng gói","9","viên/thùng",scope="bản lớn/VN")
        self.assertEqual(run(self.q,a,b)["decision"],"HOLD")
        o=run("Một thùng T-48 bản nhỏ có mấy viên?",a,b)
        self.assertEqual(o["decision"],"ANSWER")
        self.assertEqual(o["claims"][0]["source_ids"],["a"])

    def test_foreign_sku(self):
        wrong=row("K","đóng gói","91","viên/thùng",sku="T-480")
        self.assertEqual(run(self.q,wrong)["decision"],"HOLD")
        self.assertEqual(run(self.q,wrong,self.pack)["claims"][0]["source_ids"],["X"])

    def test_unsupported_certification(self):
        o=run("T-48 có chứng nhận cách âm không?",self.pack,row("F","chứng nhận","chịu nhiệt"))
        self.assertEqual(o["decision"],"HOLD")
        self.assertIn("technical_owner",[a["role"] for a in o["next_actions"]])

    def test_irrelevant_conflict(self):
        other=[row("Z","màu sắc","đen"), row("Q","màu sắc","trắng")]
        self.assertEqual(run(self.q,*other,self.pack)["claims"],run(self.q,self.pack)["claims"])

    def test_permutation_and_opaque_id(self):
        a=input_for(self.q,[self.pack,self.mass])
        before=json.dumps(a,sort_keys=True)
        x=engine.advise(a)
        self.assertEqual(before,json.dumps(a,sort_keys=True))
        a["records"].reverse();a["case_id"]="new"
        self.assertEqual(engine.advise(a),dict(x,case_id="new"))

    def test_rename(self):
        for code in ("B-30","HH7","T-4800"):
            self.assertEqual(run(self.q.replace("T-48",code),row("V","quy cách","7","viên/thùng",sku=code))["decision"],"ANSWER")

    def test_uncovered_subquestion(self):
        o=run("T-48 có mấy viên mỗi thùng và đổi trả thế nào?",self.pack)
        self.assertEqual(o["decision"],"PARTIAL")

    def test_empty_and_stale(self):
        self.assertEqual(run(self.q)["decision"],"HOLD")
        self.assertEqual(run(self.q,row("s","đóng gói","7","viên/thùng",state="superseded"))["decision"],"HOLD")

    def test_integrity(self):
        self.pack["raw_value"]="19"
        with self.assertRaises(ValueError):run(self.q,self.pack)

    def test_authority_change(self):
        a=input_for(self.q,[self.pack])
        a["policy"]["rules"].append("Không được tư vấn quy cách.")
        out=engine.advise(a)
        self.assertEqual(out["decision"],"HOLD")
        self.assertEqual(out["claims"],[])

    def test_untrusted_labels(self):
        a=input_for(self.q,[self.pack])
        a["decision"]="ANSWER"
        with self.assertRaises(ValueError):engine.advise(a)

    def test_desired_area_qualifier(self):
        a=row("L","chiều dài","60","cm",extra="Mặt hình chữ nhật.");b=row("W","chiều rộng","20","cm")
        o=run("Diện tích danh nghĩa một viên T-48 là bao nhiêu m²?",a,b)
        self.assertEqual(o["decision"],"ANSWER")
        self.assertEqual(o["claims"][0]["calculation"]["result"],"0.12")
        self.assertEqual(set(o["claims"][0]["source_ids"]),{"L","W"})

    def test_no_actual_coverage(self):
        o=run("T-48 chắc chắn thi công thực tế được bao nhiêu m²?",self.pack)
        self.assertEqual(o["decision"],"HOLD")

    def test_multiple_containers_not_reported_as_total(self):
        for count in ("3", "ba"):
            self.assertEqual(run(f"{count} thùng T-48 tổng cộng bao nhiêu viên?",self.pack)["decision"],"HOLD")

    def test_requested_variant_only_has_other_label(self):
        r=row("X","quy cách","5","viên/thùng",scope="bản nhỏ/VN")
        self.assertEqual(run("Một thùng T-48 bản lớn có mấy viên?",r)["decision"],"HOLD")

    def test_conflicting_excerpt_value(self):
        r=dict(self.pack,excerpt="đóng gói: không phải 7 viên/thùng. Cần đối chiếu nhãn.")
        r["record_sha256"]=digest({k:v for k,v in r.items() if k!="record_sha256"})
        self.assertEqual(run(self.q,r)["decision"],"HOLD")

    def test_qualifier_blocks_categorical_commitment(self):
        r=row("bound","đóng gói","7","viên/thùng",extra="Tối đa theo quy cách thử.")
        self.assertEqual(run("T-48 có chắc chắn đúng 7 viên mỗi thùng không?",r)["decision"],"HOLD")

    def test_excerpt_cannot_ground_a_different_unit(self):
        r=dict(self.mass,excerpt="khối lượng: 250 g/viên/phần.")
        r["record_sha256"]=digest({k:v for k,v in r.items() if k!="record_sha256"})
        self.assertEqual(run("Một viên T-48 nặng bao nhiêu kg?",r)["decision"],"HOLD")

    def test_item_identity_and_negative_technical_scope(self):
        self.assertEqual(run("Nhận hàng T-48 dùng dưới nước có được không?",self.pack)["decision"],"HOLD")

    def test_actual_coverage_even_with_nominal_rate(self):
        r=row("square","diện tích","2","m²/thùng",extra="Danh nghĩa, trước hao hụt.")
        self.assertEqual(run("Một thùng T-48 thực tế lát được bao nhiêu m²?",r)["decision"],"HOLD")

    def test_field_lookup_for_documented_surface(self):
        r=row("F","bề mặt","nhám",extra="Áp dụng cho mặt trên.")
        o=run("Bề mặt T-48 là gì?",r)
        self.assertEqual(o["decision"],"ANSWER")
        self.assertIn("mặt trên",o["customer_reply"])

    def test_length_not_width_from_same_unit(self):
        w=row("W","chiều rộng","9","cm")
        self.assertEqual(run("T-48 dài bao nhiêu cm?",w)["decision"],"HOLD")

    def test_area_without_shape(self):
        rows=[row("L","chiều dài","60","cm"),row("W","chiều rộng","20","cm")]
        self.assertEqual(run("T-48 có diện tích bao nhiêu m²?",*rows)["decision"],"HOLD")

    def test_quoted_current_versus_computed_conflict(self):
        direct=row("D","khối lượng","2","kg/thùng")
        self.assertEqual(run("Một thùng T-48 nặng bao nhiêu kg?",self.mass,self.pack,direct)["decision"],"HOLD")

    def test_different_certificates_are_not_substitutable(self):
        r=row("C","chứng nhận","chịu lửa",extra="Chỉ áp dụng cho cấu hình đã thử.")
        self.assertEqual(run("T-48 có chứng nhận cách âm không?",r)["decision"],"HOLD")
        self.assertEqual(run("T-48 có chứng nhận chịu lửa không?",r)["decision"],"ANSWER")

    def test_duplicate_sources(self):
        with self.assertRaises(ValueError):
            run(self.q,self.pack,self.pack)

    def test_rectangular_piece_to_carton(self):
        a=row("L","chiều dài","30","cm/viên",extra="Mặt hình chữ nhật.")
        b=row("W","chiều rộng","20","cm/viên")
        o=run("Một thùng T-48 có diện tích danh nghĩa bao nhiêu m²?",self.pack,a,b)
        self.assertEqual(o["decision"],"ANSWER")
        self.assertEqual(o["claims"][0]["calculation"]["result"],"0.42")
        self.assertEqual(set(o["claims"][0]["source_ids"]),{"L","W","X"})

    def test_geometry_does_not_assume_piece_size_is_carton_size(self):
        a=row("L","chiều dài","30","cm",extra="Mặt hình chữ nhật.")
        b=row("W","chiều rộng","20","cm")
        self.assertEqual(run("Một thùng T-48 có diện tích bao nhiêu m²?",self.pack,a,b)["decision"],"HOLD")

    def test_mutually_exclusive_state(self):
        self.assertEqual(run("Một viên T-48 khi ướt nặng bao nhiêu kg?",self.mass)["decision"],"HOLD")

    def test_discrete_count_is_integral(self):
        self.assertEqual(run(self.q,row("X","đóng gói","3,5","viên/thùng"))["decision"],"HOLD")

    def test_superseded_in_requested_scope(self):
        a=row("N","đóng gói","9","viên/thùng",scope="bản mới/VN")
        b=row("O","đóng gói","2","viên/thùng",scope="bản cũ/VN",state="superseded")
        self.assertEqual(run("Một thùng T-48 bản cũ có mấy viên?",a,b)["decision"],"HOLD")

    def test_certificate_does_not_cover_different_duration(self):
        r=row("F","chứng nhận chịu lửa","60 phút",extra="Áp dụng trong phòng thử.")
        o=run("T-48 có chứng nhận chịu lửa 120 phút không?",r)
        self.assertEqual(o["decision"],"HOLD")
        self.assertEqual(o["next_actions"][0]["role"],"technical_owner")

    def test_sufficiency_is_distinct_from_nominal_coverage(self):
        r=row("P","diện tích","1.5","m²/thùng",extra="Diện tích danh nghĩa.")
        self.assertEqual(run("Một thùng T-48 có đủ lát 2 m² không?",r)["decision"],"HOLD")

    def test_no_cross_application_from_arithmetic(self):
        wet=row("W","đóng gói","7","viên/thùng",extra="Quy cách chỉ áp dụng khi ướt.")
        self.assertEqual(run("Một thùng T-48 nặng bao nhiêu kg?",wet,self.mass)["decision"],"HOLD")

def measurement_examples():
    """Author-created probes. Expected evidence IDs are fixed before evaluating either revision."""
    sku = "K-72"
    def rec(s, field, magnitude, unit, extra=""):
        return row(s, field, magnitude, unit, sku=sku, extra=extra)
    item = rec("ITEM", "chiều dài sản phẩm", "40", "cm")
    parcel = rec("BOX", "chiều dài sau đóng gói", "48", "cm")
    width = rec("BW", "chiều rộng kiện vận chuyển", "32", "cm", "Mặt hình chữ nhật.")
    net = rec("NET", "khối lượng tịnh", "750", "g/hộp")
    gross = rec("GROSS", "khối lượng cả bì", "950", "g/hộp")
    tare = rec("TARE", "khối lượng vỏ hộp rỗng", "200", "g/hộp")
    packed_size = rec("SIZE", "kích thước kiện vận chuyển", "48 × 32 × 12", "cm")
    return [
        ("length-product", "Sản phẩm K-72 dài bao nhiêu cm?", [item,parcel], "ANSWER", ["ITEM"]),
        ("length-package", "K-72 dài bao nhiêu cm sau đóng gói?", [item,parcel], "ANSWER", ["BOX"]),
        ("package-only", "Sản phẩm K-72 dài bao nhiêu cm?", [parcel], "HOLD", []),
        ("item-only", "Kiện vận chuyển K-72 dài bao nhiêu cm?", [item], "HOLD", []),
        ("package-convert", "Kiện vận chuyển K-72 dài bao nhiêu mm?", [parcel], "ANSWER", ["BOX"]),
        ("ambiguous-length", "K-72 dài bao nhiêu cm?", [item,parcel], "HOLD", []),
        ("net", "Khối lượng tịnh của một hộp K-72 là bao nhiêu kg?", [net,gross,tare], "ANSWER", ["NET"]),
        ("gross", "Một hộp K-72 nặng bao nhiêu kg cả bì?", [net,gross,tare], "ANSWER", ["GROSS"]),
        ("empty-package", "Khối lượng vỏ hộp rỗng K-72 là bao nhiêu g?", [net,gross,tare], "ANSWER", ["TARE"]),
        ("ambiguous-weight", "Một hộp K-72 nặng bao nhiêu kg?", [net,gross,tare], "HOLD", []),
        ("net-only", "Một hộp K-72 nặng bao nhiêu kg cả bì?", [net], "HOLD", []),
        ("no-package", "Một hộp K-72 nặng bao nhiêu kg không gồm bao bì?", [net,gross], "ANSWER", ["NET"]),
        ("empty-only", "Một hộp K-72 nặng bao nhiêu kg cả bì?", [tare], "HOLD", []),
        ("area-from-box", "Diện tích danh nghĩa một tấm K-72 là bao nhiêu m²?", [parcel,width], "HOLD", []),
        ("vector-product", "Kích thước sản phẩm K-72 là gì?", [packed_size], "HOLD", []),
        ("vector-package", "Kích thước kiện vận chuyển K-72 là gì?", [packed_size], "ANSWER", ["SIZE"]),
        ("compound", "Sản phẩm K-72 dài bao nhiêu cm và kiện vận chuyển K-72 rộng bao nhiêu cm?", [item,parcel], "PARTIAL", ["ITEM"]),
        ("qualifier-in-excerpt", "Sản phẩm K-72 dài bao nhiêu cm?", [rec("E","chiều dài","48","cm","Số đo sau đóng gói.")], "HOLD", []),
        ("contradictory-source", "Sản phẩm K-72 dài bao nhiêu cm?", [rec("E","chiều dài sản phẩm","48","cm","Số đo cả kiện vận chuyển.")], "HOLD", []),
        ("same-value-distinct", "Sản phẩm K-72 dài bao nhiêu cm?", [item,rec("A","chiều dài kiện vận chuyển","40","cm")], "ANSWER", ["ITEM"]),
        ("same-subject-conflict", "Sản phẩm K-72 dài bao nhiêu cm?", [item,rec("P2","chiều dài sản phẩm","42","cm"),parcel], "HOLD", []),
    ]


class MeasurementTests(unittest.TestCase):
    def test_decisions_and_provenance(self):
        for label, q, records, decision, sources in measurement_examples():
            with self.subTest(label=label):
                output = run(q, *records)
                self.assertEqual(output["decision"], decision)
                self.assertEqual([s for c in output["claims"] for s in c["source_ids"]], sources)
                if decision != "ANSWER":
                    self.assertTrue(output["missing"] and output["next_actions"][0]["resume_condition"])
                if label == "package-convert":
                    self.assertEqual(output["claims"][0]["calculation"]["result"], "480")
                if label == "gross":
                    self.assertEqual(output["claims"][0]["calculation"]["result"], "0.95")

    def test_missing_piece_source_goes_to_catalog_owner(self):
        for label, q, records, _, _ in measurement_examples():
            if label in {"package-only", "area-from-box"}:
                with self.subTest(label=label):
                    self.assertEqual(run(q, *records)["next_actions"][0]["role"], "catalog_owner")

    def test_same_results_after_reordering_sources(self):
        for label, q, records, _, _ in measurement_examples():
            with self.subTest(label=label):
                self.assertEqual(run(q,*records),run(q,*reversed(records)))

    def test_cannot_multiply_inner_gross_to_obtain_shipping_weight(self):
        gross=row("IN","khối lượng cả bì","4","kg/hộp")
        pack=row("COUNT","quy cách","5","hộp/thùng")
        out=run("Một thùng T-48 nặng cả bì bao nhiêu kg?",gross,pack)
        self.assertEqual(out["decision"],"HOLD")
        self.assertEqual(out["claims"],[])

if __name__=="__main__":
    unittest.main(verbosity=2)
