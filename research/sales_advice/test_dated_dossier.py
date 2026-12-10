"""Synthetic short-date dossiers. No study inputs are loaded."""
from pathlib import Path
import json
import runpy
import sys
import unittest

engine = runpy.run_path(str(Path(__file__).with_name("advice.py")))
name = "Khay định lượng mực in"
sku = "HU-518"
variant = "bản cổ thẳng"
setup = "khóa cần ở nấc giữa"
batch = "LU-381"
origin = "số nháp trên bảng mẫu"
header = f"{name}, {variant}"
identity = f"{name} ({sku}), {variant}"
scope = f"{identity}, đợt {batch}, khi {setup}"
profiles = ("ready", "missing_grant", "wrong_mark", "wrong_batch", "expired", "same_day",
            "dispute", "equivalent", "retired", "replacement", "annex", "annex_retired",
            "unverified_origin", "wrong_sku", "signed_mass", "missing_both",
            "annex_verified", "annex_locator", "annex_dispute", "annex_wrong_grant")


def fixture(profile, wording):
    records = []

    def row(code, label, value, unit, excerpt, *, part=setup, state="current", locator="mục 7"):
        record = dict(source_id=code, document="Phiếu " + code, revision="S2", locator=locator,
                      field=label, raw_value=value, raw_unit=unit, excerpt=excerpt, state=state,
                      sku=sku, scope=f"{header}, {part}")
        record["record_sha256"] = engine["canonical_hash"](record)
        records.append(record)

    annex = profile.startswith("annex")
    detail = ("Phụ lục dẫn đích danh Phiếu ZC. Phải kiểm bản hiện hành, vị trí và dòng dung tích đã ký "
              "của chính phiếu này trước khi dùng sổ LG, quyền EU hoặc nguồn thay. Nếu không có dòng ký thì "
              "cần kết luận bằng văn bản của Catalog cho phép dùng căn cứ độc lập. Chỉ đối soát khi hai dòng "
              "đủ căn cứ còn lệch sau quy đổi." if annex else
              "Biên bản đã kết thúc rà soát, cho phép dùng các dòng ký độc lập và quyền độc lập còn hiệu lực. "
              "Sổ tham khảo chỉ truy thêm nếu cần chọn nguồn thay.")
    row("DN", "chỉ thị sử dụng nguồn", "phạm vi căn cứ", "",
        f"Rút {origin} của đợt {batch} khỏi căn cứ đo và cấp quyền. {detail}")
    row("QT", "hiệu lực số đo", "dừng tư vấn", "", f"Từ 3/2, ngừng dùng số đo của mọi vạch trên {scope}. "
        "Muốn báo lại phải có quyền được cấp sau lệnh cho đúng phạm vi.")
    if profile not in ("missing_grant", "missing_both"):
        mark = "ngoài" if profile == "wrong_mark" else "chuẩn"
        lot = batch + "A" if profile == "wrong_batch" else batch
        start = "3/2" if profile == "same_day" else "6/2"
        end = "18/2" if profile == "expired" else "19/2"
        row("EU", "quyền dùng lại số đo", "mở lại", "", f"Cấp và có hiệu lực từ {start} đến hết {end}. "
            f"Cho Sales báo số ở vạch {mark} của {header}, {setup}, đợt {lot}. Thẩm tra độc lập với {origin}.")
    def measurement(code, value, unit, retired=False):
        written = scope.replace(sku, "HU-519") if profile == "wrong_sku" else scope
        basis = "dựa trên" if profile == "unverified_origin" else "độc lập với"
        signed_unit = "g" if profile == "signed_mass" else unit
        row(code, "dung tích sử dụng", value, unit, f"Ngày 2/2, Catalog ký xác nhận dung tích trực tiếp ở vạch chuẩn, "
            f"{written} là {value} {signed_unit}. Đo theo bộ chuẩn riêng, {basis} {origin}.",
            state="superseded" if retired else "current")
    measurement("LG", "813", "mL", profile in ("retired", "replacement", "missing_both"))
    if profile in ("replacement", "dispute", "equivalent"):
        measurement("DB", "0,813" if profile == "equivalent" else "0,821", "L")
    if profile in ("annex_verified", "annex_locator", "annex_dispute", "annex_wrong_grant"):
        n = "817" if profile == "annex_dispute" else "813"
        permit = "GG" if profile == "annex_wrong_grant" else "EU"
        row("ZC", "dung tích đối chứng", n, "mL", f"Dòng dung tích hiện hành do Catalog ký theo phép đo độc lập với "
            f"{origin} cho vạch chuẩn, {scope}: {n} mL. Đã đối chiếu phụ lục, xác thực đúng vị trí dòng ký là "
            f"điều kiện cuối để dùng sổ LG và quyền {permit}.", locator="chưa xác định" if profile == "annex_locator" else "mục 7")
    else:
        row("ZC", "ô trên biểu mẫu", "614", "g", "Ô in sẵn là trị số tham khảo. Không có dòng đo dung tích được ký xác nhận.",
            locator="chưa xác định", state="superseded" if profile == "annex_retired" else "current")
    row("AV", "màu chốt gập", "xám bạc", "", "Chốt gập màu xám bạc sau khi tháo tem giấy.", part="chốt gập")
    row("BR", "khối lượng lá chắn rời", "68", "g", "Lá chắn rời nặng 68 g khi khô và đã tháo vít.", part="lá chắn rời")
    question = [f"Nhờ báo dung tích ở vạch chuẩn cho ngày 19/2: {scope}.",
                f"Ngày 19/2, {scope} chứa được bao nhiêu tới vạch chuẩn?",
                f"Với {scope}, tôi được báo dung tích đến vạch chuẩn là bao nhiêu vào 19/2?"][wording]
    if wording:
        question += " Xin cho biết thêm màu chốt gập và khối lượng lá chắn rời theo đúng điều kiện kiểm tra."
    return dict(schema="amc.sales-advice-input/1", case_id=f"DEV-INK-{profile}-{wording}", locale="vi-VN",
                question=question, records=records, policy=dict(authority=engine["AUTHORITY"], rules=sorted(engine["RULES"])))


class DossierTests(unittest.TestCase):
    def test_independent_gates(self):
        for source, old, new in (
                ("QT", "3/2", "31/2"), ("QT", sku, "HU-519"),
                ("EU", variant, "bản cổ rộng"), ("EU", setup, "khóa cần ở nấc trên"),
                ("EU", "Thẩm tra độc lập", "Chưa thẩm tra độc lập"),
                ("LG", "vạch chuẩn", "vạch phụ"), ("LG", "2/2", "20/2"),
                ("DN", "đã kết thúc", "chưa kết thúc"), ("DN", batch, "LU-382")):
            with self.subTest(source=source, new=new):
                req = fixture("ready", 2)
                row = next(r for r in req["records"] if r["source_id"] == source)
                self.assertIn(old, row["excerpt"])
                row["excerpt"] = row["excerpt"].replace(old, new)
                del row["record_sha256"]
                row["record_sha256"] = engine["canonical_hash"](row)
                result = engine["advise"](req)
                self.assertEqual(result["decision"], "PARTIAL")
                self.assertEqual({s for c in result["claims"] for s in c["source_ids"]}, {"AV", "BR"})
                self.assertNotIn("813", result["customer_reply"])

    def test_delivery(self):
        for p in profiles:
            for w in range(3):
                with self.subTest(p=p, w=w):
                    req = fixture(p, w)
                    result = engine["advise"](req)
                    self.assertEqual(result, engine["advise"](dict(req, records=req["records"][::-1])))
                    usable = p in ("ready", "replacement", "equivalent", "annex_verified")
                    self.assertEqual(result["decision"], "ANSWER" if usable else "PARTIAL" if w else "HOLD")
                    reply = result["customer_reply"]
                    self.assertEqual("813 mL" in reply, usable and p != "replacement")
                    self.assertEqual("821 mL" in reply, p == "replacement")
                    self.assertEqual("xám bạc sau khi tháo tem giấy" in reply, bool(w))
                    self.assertEqual("68 g khi khô và đã tháo vít" in reply, bool(w))
                    ticket, = result["next_actions"]
                    self.assertEqual(ticket["role"], "sales" if usable else "catalog_owner")
                    for key in ("action", "resume_condition"):
                        field = ticket[key]
                        if p == "missing_grant":
                            for term in ("LG", "QT", "văn bản mở lại", "19 tháng 2"):
                                self.assertIn(term, field)
                        if p == "retired":
                            for term in ("LG", "đã bị thay thế", "EU"):
                                self.assertIn(term, field)
                        if p == "dispute":
                            for term in ("LG", "DB", "813", "0,821", "EU"):
                                self.assertIn(term, field)
                        if p in ("annex", "annex_retired"):
                            for term in ("ZC", "614 g", "vị trí", "dòng dung tích đã ký"):
                                self.assertIn(term, field)
                        if p == "annex_locator":
                            self.assertIn("vị trí", field)
                            self.assertNotIn("Nếu thiếu dòng ký", field)
                        if p == "annex_dispute":
                            for term in ("813", "817", "đối soát một lần"):
                                self.assertIn(term, field)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, w) for p in profiles for w in range(3)], ensure_ascii=False))
    else:
        unittest.main()
