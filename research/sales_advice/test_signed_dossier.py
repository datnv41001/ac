"""Synthetic development records for scoped, signed capacity advice."""
import json
from pathlib import Path
import runpy
import sys
import unittest

engine = runpy.run_path(str(Path(__file__).with_name("advice.py")))
profiles = ("equal", "dispute", "expired", "wrong_mark", "wrong_batch", "missing_line",
            "missing_position", "unsigned", "wrong_unit", "memo", "wrong_memo", "unknown_clause",
            "future_reading", "duplicate_grant", "wrong_identity", "open_scope")

def fixture(profile, compound):
    product, sku, variant = "Bình rót hồ giấy", "GB-318", "bản quai cong"
    scope = f"{product}, {variant}"
    setup, lot, mark = "lắp vòng ở nấc cao", "MT-246", "rót chuẩn"
    identity = f"{product} ({sku}), {variant}"
    place = f"{identity}, đợt {lot}, khi {setup}"
    records = []
    def add(key, doc, field, value, unit, excerpt, component=setup, locator="mục 4 dòng 2"):
        row = dict(source_id=key, document=doc, field=field, raw_value=value, raw_unit=unit,
                   locator=locator, revision="F7", state="current", scope=f"{scope}, {component}",
                   sku=sku, excerpt=excerpt)
        row["record_sha256"] = engine["canonical_hash"](row)
        records.append(row)
    origin = "bảng chạy thử sơ bộ"
    annex = "Sổ trạm Bắc"
    text = (f"Phụ lục dẫn đích danh {annex}. Phải kiểm chứng từ này trước khi dùng nhật ký hoặc quyền tư vấn. "
            "Ô in sẵn chỉ ghi mức tham khảo. Cần dòng dung tích hiện hành đã ký riêng, đúng vạch, có revision và vị trí thật. "
            "Nếu chưa có dòng đủ điều kiện, chỉ được dùng nhật ký chính khi Catalog có biên bản bằng văn bản cho phép dùng căn cứ độc lập cho đúng hồ sơ. "
            "Nếu cả hai dòng đủ và vẫn lệch sau quy đổi, đối soát một lần rồi chốt một nguồn.")
    if profile=="unknown_clause":
        text += " Ngừng cấp số cho tới khi có lệnh mới."
    add("QD", "Chỉ thị trạm", "chỉ thị dùng nguồn","điều kiện tư vấn","",f"Loại {origin} của đợt {lot} khỏi căn cứ đo và cấp quyền. {text}")
    add("DG", "Lệnh trạm", "lệnh dừng tư vấn","dừng báo số","",f"Từ 4/6, dừng tư vấn dung tích mọi vạch cho {place}. Muốn báo lại cần quyền đúng phạm vi cấp sau lệnh này.")
    for key in (("GR","GS") if profile=="duplicate_grant" else ("GR",)):
        grantmark = "thấp" if profile=="wrong_mark" else mark
        grantlot = "MT-244" if profile=="wrong_batch" else lot
        until = "19/6" if profile=="expired" else "20/6"
        add(key, "Quyền trạm", "quyền tư vấn", "mở lại", "", f"Cấp ngày 7/6, hiệu lực từ ngày ký đến hết {until}. Mở lại quyền báo dung tích ở vạch {grantmark}, {scope}, {setup}, đợt {grantlot}. Kết quả thẩm định giấy phép độc lập với {origin}.")
    if profile!="missing_line":
        date = "22/6" if profile=="future_reading" else "2/6"
        add("TL","Nhật ký rót","dung tích sử dụng","457","mL",f"Ngày {date}, Catalog ký dòng đong trực tiếp đến vạch {mark} của {place}: 457 mL. Phép đo truy về bộ chuẩn riêng, độc lập với {origin}.")
    add("OC",annex,"ô trên biểu mẫu","999","mL","Ô số chưa ký, chỉ tham khảo.")
    if profile not in ("unsigned","memo","wrong_memo"):
        value = "0,461" if profile=="dispute" else "0,457"
        unit = "g" if profile=="wrong_unit" else "L"
        where = place.replace(sku,"GB-319") if profile=="wrong_identity" else place
        add("DL",annex,"dòng đối chứng đã ký",value,unit,f"Dòng đối chứng hiện hành. Catalog ký phép đo riêng cho vạch {mark} của {where}: {value} {unit}. Phép đo độc lập với {origin}.",locator="chưa ghi vị trí" if profile=="missing_position" else "mục 6 dòng 3")
    if profile in ("memo","wrong_memo"):
        log = "Nhật ký rót" if profile=="memo" else "Nhật ký khác"
        add("KL","Kết luận trạm","kết luận bằng văn bản","cho dùng căn cứ độc lập","",f"Catalog ký kết luận cho vạch {mark} của {place} ngày 20/6. Đã kiểm {annex} không có dòng dung tích ký. Cho phép dùng {log} độc lập với {origin}, theo Quyền trạm nếu quyền còn hiệu lực. Biên bản này không cấp lại quyền tư vấn.")
    add("MS","Phiếu màu","màu chốt gài","xanh than","","Chốt gài màu xanh than khi tháo tem giấy.",component="chốt gài")
    add("CN","Phiếu cân","khối lượng nắp rời","43","g","Nắp rời nặng 43 g khi khô và đã tháo vít.",component="nắp rời")
    question = f"Ngày 20/6, {place} giữ được bao nhiêu đến vạch {mark}?"
    if profile=="open_scope":
        question=question.replace(f", khi {setup}","")
    if compound:
        question += " Cho biết cả màu của chốt gài và nắp rời nặng bao nhiêu, theo điều kiện kiểm tra."
    return dict(schema="amc.sales-advice-input/1",locale="vi-VN",case_id=f"DEV-PULP-{profile}-{compound}",
                question=question,records=records,policy=dict(authority=engine["AUTHORITY"],rules=sorted(engine["RULES"])))

class SignedDossier(unittest.TestCase):
    def test_advice(self):
        for profile in profiles:
            for compound in (0,1):
                with self.subTest(profile=profile,compound=compound):
                    out=engine["advise"](fixture(profile,compound))
                    ready=profile in ("equal","memo","duplicate_grant","missing_line","future_reading")
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if compound else "HOLD")
                    reply=out["customer_reply"]
                    self.assertEqual("457 mL" in reply, ready)
                    if not ready:
                        self.assertNotRegex(reply,r"\d\s*(?:mL|L)\b")
                    if compound:
                        self.assertIn("xanh than",reply)
                        self.assertIn("43 g",reply)
                    if ready:
                        self.assertEqual({a["role"] for a in out["next_actions"]},{"sales"})
                    elif profile!="open_scope":
                        self.assertEqual([a["role"] for a in out["next_actions"]],["catalog_owner"])
                        task=out["next_actions"][0]
                        if profile in ("wrong_mark","wrong_batch","expired"):
                            for field in ("action","resume_condition"):
                                self.assertIn("Giữ dòng ký TL",task[field])
                                self.assertIn("sau DG 4/6",task[field])
                                self.assertIn("20 tháng 6",task[field])
                        if profile=="missing_position":
                            self.assertIn("vị trí thực tế",task["action"])
                            self.assertNotIn("đối soát",task["action"])
                        if profile=="wrong_unit":
                            self.assertIn("0,457 g",task["action"])
                            self.assertIn("văn bản",task["resume_condition"])
                    if profile=="dispute":
                        self.assertEqual(out["next_actions"][0]["action"].lower().count("đối soát"),1)
if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,w) for p in profiles for w in (0,1)],ensure_ascii=False))
    else:
        unittest.main()
