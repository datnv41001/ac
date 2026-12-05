"""DEV controls for day-specific permissions and simultaneous signed readings."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
PROFILES = (
    "calibration", "equal", "reverse_units", "two_conditions", "split_notes", "seal_only",
    "unclassified", "bound", "alternative_permit", "early", "future", "wrong_mark",
    "absent", "trace_missing", "third_reading", "foreign", "clean", "denied",
)


def fixture(profile, compound):
    product, variant, sku = "Bình chia sáp giấy", "bản đai thấp", "LK-83"
    setup, lot, mark = "gài khóa ở rãnh trên", "CF-24", "chia sáp"

    def row(code, field, value, unit, quote, part=setup):
        r = base["row"](code, field, value, unit, sku=sku, scope=f"{product}, {variant}, {part}")
        return edit(r, document="Sổ " + code, revision="B6", locator=f"trang 8 ô {code}", excerpt=quote)

    def signed(code, quantity, value, unit, note="", batch=lot):
        text = (f"Catalog đã đối soát và ký phát hành kết luận ngày 2 tháng 7 cho {product} {variant}, đợt {batch}. "
                f"Khi {setup}, {quantity} đến vạch {mark} được chốt là {value} {unit}.")
        return row(code, quantity, value, unit, text + note)

    def permit(code, start, level=mark):
        return row(code, "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                   f"Từ ngày {start} tháng 7 đến hết ngày 28 tháng 7, cho đợt {lot}, cho phép dùng lại số đo "
                   f"ở vạch {level} khi {setup}. Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")

    volume, mixed = "dung tích bình", "dung tích và khối lượng"
    stop_left = " Ngừng dùng kết luận DK cho tới khi có xác minh."
    stop_right = " Ngừng dùng kết luận VJ cho tới khi có xác minh."
    calibration = " Chờ xác minh điều kiện hiệu chuẩn riêng của cấu hình."
    seal = " Cần kiểm tra niêm phong của lô hàng."
    bound = " Cần rà soát hồ sơ. Việc rà soát này chỉ áp dụng cho phiếu ZL."
    notes = {
        "calibration": stop_left+calibration, "equal": stop_left+calibration,
        "reverse_units": calibration+stop_left, "two_conditions": seal+stop_left+calibration,
        "split_notes": stop_left+calibration, "seal_only": stop_left+seal,
        "unclassified": stop_left+seal+" Chờ xác minh phụ lục riêng của biểu mẫu.",
        "bound": stop_left+stop_right+bound, "alternative_permit": stop_left+stop_right+bound,
        "foreign": stop_left, "clean": "",
    }
    left = ("0,612", "L") if profile=="reverse_units" else ("612", "mL")
    right = ("599", "mL") if profile=="reverse_units" else ("0,612" if profile=="equal" else "0,599", "L")
    rows = [
        signed("DK",volume,*left),
        edit(signed("QP",mixed,"526","mL",notes.get(profile,stop_left+stop_right)),raw_value="528"),
        edit(signed("BW",volume,"498","g"),raw_value="499",raw_unit="mL"),
        row("NG","hiệu lực số đo","đình chỉ sử dụng số đo","",
            f"Lệnh ngày 8 tháng 7: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {lot} khi {setup}."),
        row("AC","màu nắp","xanh lơ","","Nắp màu xanh lơ khi đã bóc màng.","nắp"),
        row("CB","khối lượng đai","43","g","Đai nặng 43 g khi khô, đã gỡ móc.","đai"),
    ]
    if profile != "clean":
        rows.append(signed("VJ",volume,*right,batch="CF-42" if profile=="foreign" else lot))
    if profile == "split_notes":
        rows.append(signed("KU",mixed,"525","mL",seal))
    if profile == "third_reading":
        rows.append(signed("MY",volume,"0,617","L"))
    if profile != "absent":
        p = permit("ZL", {"early":5, "future":22}.get(profile,11), "phủ sáp" if profile=="wrong_mark" else mark)
        rows.append(edit(p, locator="chưa ghi") if profile=="trace_missing" else p)
    if profile == "alternative_permit":
        rows.append(permit("EF",12))
    question = f"{product} {variant} ({sku}), đợt {lot}, ngày 20/7. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của nắp và khối lượng của đai."
    result = dict(base["input_for"](question,rows),case_id=f"DEV-PAPERWAX-{profile}-{int(compound)}")
    if profile == "denied":
        result["policy"] = dict(result["policy"],rules=[])
    return result


class ConditionalReadingTests(unittest.TestCase):
    def test_only_compare_eligible_distinct_values(self):
        for profile in ("calibration","equal","reverse_units","two_conditions","split_notes","seal_only"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile,False))
                ticket, = out["next_actions"]
                for text in (ticket["action"],ticket["resume_condition"]):
                    self.assertIn("ZL",text)
                    self.assertIn("VJ",text)
                    self.assertNotIn("BW",text)
                    self.assertEqual(text.count("đối soát"),int(profile!="equal"))
                    if profile!="equal":
                        for term in ("cùng đủ điều kiện", "lệch 13 mL", "DK · Sổ DK · B6 · trang 8 ô DK",
                                     "VJ · Sổ VJ · B6 · trang 8 ô VJ", "giá trị, đơn vị, revision và vị trí"):
                            self.assertIn(term,text)
                if profile in ("two_conditions","split_notes","seal_only"):
                    for text in (out["customer_reply"],ticket["action"],ticket["resume_condition"]):
                        self.assertIn("niêm phong",text)
                        self.assertIn("CF-24",text)
                        if profile!="seal_only":
                            self.assertIn("hiệu chuẩn",text)
                    if profile=="split_notes":
                        self.assertIn("KU · Sổ KU · B6 · trang 8 ô KU",ticket["resume_condition"])

    def test_distinguish_permissions_from_measurements(self):
        for profile, token in (("bound","rà soát ZL"), ("early","trước lệnh"), ("future","22 tháng 7"),
                               ("wrong_mark","phủ sáp"), ("absent","quyền"), ("trace_missing","vị trí")):
            with self.subTest(profile=profile):
                out=advise(fixture(profile,False))
                task,=out["next_actions"]
                for text in (out["customer_reply"],task["action"],task["resume_condition"]):
                    for term in (token,"DK","VJ","ngày 20 tháng 7"):
                        self.assertIn(term,text)
                    self.assertNotIn("BW",text)
                    self.assertNotIn("528 mL",text)
                    self.assertNotIn("526 mL",text)
                for text in (task["action"],task["resume_condition"]):
                    self.assertIn("dòng độc lập",text)
                    self.assertIn("cùng được dùng lại",text)
                    self.assertIn("lệch 13 mL",text)
                    self.assertEqual(text.count("đối soát"),1)
                    if profile=="bound":
                        self.assertIn("theo QP",text)

    def test_order_independent_claims_and_policy(self):
        for profile in PROFILES:
            for compound in (False,True):
                with self.subTest(profile=profile,compound=compound):
                    req=fixture(profile,compound)
                    out=advise(req)
                    self.assertEqual(out,advise(dict(req,records=list(reversed(req["records"])))))
                    calculated=[c for c in out["claims"] if c["calculation"]]
                    if profile in ("third_reading","clean"):
                        c,=calculated
                        code,value=("MY","617") if profile=="third_reading" else ("DK","612")
                        self.assertEqual(c["calculation"]["result"],value)
                        self.assertEqual(set(c["source_ids"]),{code,"ZL"})
                        self.assertEqual(out["decision"],"ANSWER")
                    else:
                        self.assertFalse(calculated)
                        self.assertEqual(out["decision"],"PARTIAL" if compound and profile!="denied" else "HOLD")
                        self.assertNotRegex(out["customer_reply"],r"\b(?:612|599|0,599|0,612|617)\s*(?:mL|L)\b")
                    if profile=="alternative_permit":
                        self.assertIn("EF",out["next_actions"][0]["resume_condition"])
                        self.assertNotIn("rà soát ZL",out["next_actions"][0]["resume_condition"])
                    for term in ("xanh lơ khi đã bóc màng","43 g khi khô, đã gỡ móc"):
                        self.assertEqual(term in out["customer_reply"], compound and profile!="denied")


if __name__ == "__main__":
    unittest.main()
