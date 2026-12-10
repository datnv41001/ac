"""New DEV dossier. No holdout files, case IDs or answers are read."""
import json
import runpy
import sys
import unittest
from pathlib import Path

engine = runpy.run_path(str(Path(__file__).with_name("advice.py")))
name, variant, setup, lot = "Bình pha màu sân khấu", "bản vòi thấp", "khóa đế ở rãnh trong", "PT-248"
day = "ngày 22 tháng 6"
scope = f"{name}, {variant}"
origin = "ước lượng giữa kỳ"


def fixture(profile, wording):
    records = []

    def add(code, label, value, unit, excerpt, part=setup, **kw):
        row = dict(source_id=code, document="Phiếu " + code, revision="V4", locator="mục 3",
                   field=label, raw_value=value, raw_unit=unit, excerpt=excerpt, state="current",
                   scope=f"{scope}, {part}", sku="PG-348")
        row.update(kw)
        row["record_sha256"] = engine["canonical_hash"](row)
        records.append(row)

    tail = ("Phụ lục đã đối chiếu xong. Cho dùng các dòng dung tích đã ký đúng phạm vi và quyền độc lập còn hiệu lực. "
            "Phiếu tham khảo nếu có chỉ được truy thêm khi cần chọn nguồn thay.")
    if profile == "pending":
        tail = (f"Biên bản dẫn đích danh Phiếu TC. Catalog phải tra phụ lục và biên bản để xác thực chứng từ này "
                f"trước khi cho dùng nhật ký DE, quyền báo số hoặc nguồn thay cho đợt {lot}.")
    add("CT", "chỉ thị sử dụng nguồn", "phạm vi nhật ký", "",
        f"Ngày 2 tháng 6, rút kết luận {origin} của đợt {lot} khỏi căn cứ đo và cấp quyền. {tail}")
    add("DS", "hiệu lực số đo", "ngừng báo số", "",
        f"Từ ngày 5 tháng 6, ngừng dùng số đo để tư vấn cả hai vạch của đợt {lot}, {setup}. "
        "Muốn báo khách cần quyền mở lại sau lệnh cho vạch và cấu hình đang hỏi.")
    limit = "ngày 21 tháng 6" if profile == "expired" else day
    if profile != "absent":
        add("QM", "quyền dùng lại số đo", "cho phép báo số", "",
            f"Quyết định cấp và bắt đầu hiệu lực ngày 9 tháng 6, đến hết {limit}. Mở lại quyền báo dung tích "
            f"cho vạch nạp, {setup}, {variant}, đợt {lot}. Ký từ thẩm định độc lập với {origin}.")
    add("DE", "dung tích bình", "458", "mL", f"Ngày 4 tháng 6, Catalog ký dòng đo trực tiếp bằng bộ chuẩn riêng, "
        f"độc lập với {origin}: {scope}, đợt {lot}, khi {setup}, dung tích đến vạch nạp là 458 mL.",
        state="superseded" if profile == "retired" else "current")
    if profile == "dispute":
        add("UV", "dung tích bình", "0,469", "L", f"Ngày 7 tháng 6, Catalog ký dòng kiểm độc lập: {scope}, "
            f"đợt {lot}, khi {setup}, dung tích đến vạch nạp là 0,469 L.")
    add("TC", "dung tích bình", "0,527", "g", "Ô in sẵn chỉ dùng làm tham khảo. Trích đoạn này không có xác nhận đo.",
        locator="chưa xác định")
    add("MA", "màu vòng hãm", "đỏ san hô", "", "Vòng hãm màu đỏ san hô khi đã bóc lớp giấy bảo vệ.", "vòng hãm")
    add("KL", "khối lượng nắp rời", "42", "g", "Nắp rời nặng 42 g khi khô và đã tháo dây giữ.", "nắp rời")
    questions = [f"Cho tôi dung tích tới vạch nạp {day} của {name} (PG-348), {variant}, đợt {lot}, khi {setup}.",
                 f"Trong đợt {lot}, nếu {setup}, dung tích đến vạch nạp của {name} {variant} (PG-348) cho {day} là bao nhiêu?",
                 f"Đến 22 tháng 6, {name} {variant} mã PG-348 của đợt {lot} có dung tích tới vạch nạp bao nhiêu khi {setup}?"]
    question = questions[wording % 3]
    if wording == 1:
        question += " Ghi giúp màu của vòng hãm và nắp rời nặng bao nhiêu trong điều kiện trên phiếu."
    if wording == 2:
        question += " Cho biết thêm màu vòng hãm và khối lượng của nắp rời theo điều kiện kiểm tra."
    return dict(schema="amc.sales-advice-input/1", case_id=f"DEV-PAINT-{profile}-{wording}", locale="vi-VN",
                question=question, records=records, policy=dict(authority=engine["AUTHORITY"], rules=sorted(engine["RULES"])))


profiles = ("ready", "pending", "expired", "absent", "dispute", "retired")


class RegisterScopeTests(unittest.TestCase):
    def test_both_bases_and_date_are_required(self):
        changes = [
            ("DE", "excerpt", "độc lập với " + origin, "dựa trên " + origin),
            ("DE", "excerpt", "đợt " + lot, "đợt PT-249"),
            ("DE", "excerpt", "vạch nạp", "vạch xả"),
            ("DE", "raw_unit", "mL", "g"),
            ("DE", "locator", "mục 3", "chưa xác định"),
            ("QM", "excerpt", "độc lập với " + origin, "dựa trên " + origin),
            ("QM", "excerpt", "ngày 9 tháng", "ngày 5 tháng"),
            ("QM", "excerpt", "vạch nạp", "vạch xả"),
            ("QM", "excerpt", variant, "bản vòi cao"),
            ("QM", "excerpt", lot, "PT-249"),
            ("CT", "locator", "mục 3", "chưa xác định"),
            ("CT", "excerpt", "đã đối chiếu xong", "chưa đối chiếu xong"),
        ]
        for code, field, old, new in changes:
            with self.subTest(code=code, field=field, new=new):
                req = fixture("ready", 1)
                row = next(r for r in req["records"] if r["source_id"] == code)
                self.assertIn(old, row[field])
                row[field] = row[field].replace(old, new)
                del row["record_sha256"]
                row["record_sha256"] = engine["canonical_hash"](row)
                result = engine["advise"](req)
                self.assertEqual(result["decision"], "PARTIAL")
                self.assertEqual({s for c in result["claims"] for s in c["source_ids"]}, {"MA", "KL"})
                self.assertEqual([a["role"] for a in result["next_actions"]], ["catalog_owner"])

    def test_delivery(self):
        for profile in profiles:
            for wording in range(3):
                with self.subTest(profile=profile, wording=wording):
                    data = fixture(profile, wording)
                    result = engine["advise"](data)
                    ready = profile == "ready"
                    self.assertEqual(result["decision"], "ANSWER" if ready else "PARTIAL" if wording else "HOLD")
                    reply = result["customer_reply"]
                    self.assertEqual("458 mL" in reply, ready)
                    self.assertEqual("42 g khi khô và đã tháo dây giữ" in reply, bool(wording))
                    self.assertEqual("đỏ san hô khi đã bóc lớp giấy bảo vệ" in reply, bool(wording))
                    action, = result["next_actions"]
                    self.assertEqual(action["role"], "sales" if ready else "catalog_owner")
                    for term in {"ready": ("DE", "QM"), "expired": ("DS", day), "absent": ("DS", day),
                                 "dispute": ("DE", "UV", "0,469"), "retired": ("QM",),
                                 "pending": ("CT", "TC", "0,527 g", "phụ lục", "biên bản")}[profile]:
                        self.assertIn(term, action["action"])
                    self.assertEqual(result, engine["advise"](dict(data, records=data["records"][::-1])))


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, w) for p in profiles for w in range(3)], ensure_ascii=False))
    else:
        unittest.main()

