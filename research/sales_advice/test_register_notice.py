"""Development examples for separately registered stop notices and signed readings."""
import json
import runpy
import sys
import unittest
from pathlib import Path

engine = runpy.run_path(str(Path(__file__).with_name("advice.py")))
profiles = ("separate", "range_out", "range_in", "different_book", "missing_section",
            "different_revision", "reversed", "named", "batch", "uncertain",
            "dispute", "expired", "wrong_mark", "untraced", "negated")


def fixture(profile, compound):
    sku = "DW-219"
    scope = "ca pha màu in, bản đai kép, chốt ngang ở khấc hai"
    place = f"{sku}, {scope}, đợt CM-83, vạch rót khuôn"
    book = "Sổ duyệt màu"
    records = []

    def row(code, doc, rev, locator, field, value, unit, excerpt, part=""):
        r = dict(source_id=code, document=doc, revision=rev, state="current", sku=sku,
                 scope=scope + part, locator=locator, field=field, raw_value=value, raw_unit=unit,
                 excerpt=excerpt)
        r["record_sha256"] = engine["canonical_hash"](r)
        records.append(r)

    row("ML","Phiếu đong","C2","trang 2, ô G","dung tích sử dụng","618","mL",
        f"Catalog đã ký dòng đo riêng của {place}, xác nhận 618 mL theo chuẩn đong độc lập.")
    value = "0,631" if profile == "dispute" else "0,618"
    row("SK","Nhật ký cân đong","T4","trang 11, dòng 2","dòng đối chứng đã ký",value,"L",
        f"Dòng dung tích đối chứng đã ký, có hiệu lực cho {place}. Kết quả {value} L.")
    row("RE","Quyết định đầu kỳ","H3","trang 2","lệnh dừng tư vấn","dừng","",
        f"Từ 2/8, dừng báo dung tích cho {place} cho tới khi được cấp quyền đúng phạm vi sau lệnh.")
    permit_place = place.replace("vạch rót khuôn","vạch tràn") if profile=="wrong_mark" else place
    end = "17/8" if profile=="expired" else "18/8"
    row("UK",book,"G5","mục 2 dòng 7","quyền tư vấn","mở lại","",
        f"Cho phép Sales báo dung tích của {permit_place}. Giấy số WH-38 cấp ngày 5/8, hiệu lực đến hết {end}, được duyệt độc lập với sổ chuyển ca và nguồn thử máy.")
    notice = "Dừng dùng các quyền được ghi trong dải địa chỉ của thông báo này cho tới khi có văn bản mở lại."
    separate = "Chỉ tạm dừng giấy WH-38-X. Hai giấy WH-38-X và WH-38 được cấp riêng. Giấy WH-38 tiếp tục có hiệu lực theo kỳ hạn riêng."
    if profile in ("separate","dispute","expired","wrong_mark","untraced","negated"):
        notice = separate
    if profile=="negated":
        notice += " Đính chính: không được dùng WH-38."
    if profile=="named":
        notice = "Tạm dừng cả giấy mang số WH-38 trong sổ phát hành. Chỉ báo lại khi có văn bản mở lại giấy đó hoặc có quyền khác đúng phạm vi cấp sau thông báo."
    if profile=="batch":
        notice = "Tạm dừng tất cả quyền trong đợt này. Chỉ báo khi có văn bản gỡ lệnh hoặc văn bản ngoại lệ có thẩm quyền cho đợt và có quyền đúng ngày hỏi."
    if profile=="uncertain":
        notice = "Chưa xác định bản sao ở dải dòng này có phải giấy WH-38 hay không. Tạm dừng quyền ghi tại dải này, đối chiếu sổ gốc để xác định đích trước khi phát số."
    locator = {"range_out":"mục 3 dòng 6–9","missing_section":"dòng 6–9","reversed":"mục 2 dòng 9–6","untraced":"chưa rõ"}.get(profile,"mục 2 dòng 6–9")
    row("XA","Sổ kho" if profile=="different_book" else book,"T2" if profile=="different_revision" else "G5",
        locator,"thông báo về quyền","đích lệnh","",f"Ngày 12/8, với {place}. {notice}")
    row("GC","Bảng màu","R2","ô 3","màu chốt báo","tím nhạt","","Chốt báo màu tím nhạt sau khi tháo màng.",", chốt báo")
    row("GW","Phiếu cân","R3","ô 1","khối lượng đế rời","36","g","Đế rời nặng 36 g khi khô.",", đế rời")
    if compound:
        records.reverse()
    question = f"Ngày 18/8, {place}, dung tích bao nhiêu?"
    if compound:
        question += " Cho biết màu chốt báo và khối lượng đế rời."
    return dict(schema="amc.sales-advice-input/1",locale="vi-VN",case_id=f"DEV-INK-{profile}-{compound}",
                policy=dict(authority=engine["AUTHORITY"],rules=sorted(engine["RULES"])),question=question,records=records)


class RegisterNotice(unittest.TestCase):
    def test_missing_component_does_not_hide_volume(self):
        data = fixture("separate", 1)
        data["records"] = [r for r in data["records"] if r["source_id"] != "GC"]
        result = engine["advise"](data)
        self.assertEqual(result["decision"], "PARTIAL")
        self.assertIn("618 mL", result["customer_reply"])
        self.assertIn("36 g", result["customer_reply"])
        self.assertEqual(len(result["next_actions"]), 1)
        self.assertIn("màu", result["next_actions"][0]["action"])

    def test_invalid_policy_does_not_enter_register(self):
        data = fixture("separate", 1)
        data["policy"]["rules"].pop()
        result = engine["advise"](data)
        self.assertEqual(result["decision"], "HOLD")
        self.assertEqual(result["claims"], [])

    def test_advice(self):
        for profile in profiles:
            for compound in (0,1):
                with self.subTest(profile=profile,compound=compound):
                    data = fixture(profile,compound)
                    out = engine["advise"](data)
                    ready = profile in {"separate","range_out"}
                    self.assertEqual(out["decision"],"ANSWER" if ready else "PARTIAL" if compound else "HOLD")
                    self.assertEqual("618 mL" in out["customer_reply"],ready)
                    self.assertEqual("tím nhạt" in out["customer_reply"],bool(compound))
                    self.assertEqual("36 g" in out["customer_reply"],bool(compound))
                    ticket, = out["next_actions"]
                    self.assertEqual(ticket["role"],"sales" if ready else "catalog_owner")
                    if profile in {"missing_section","reversed","different_book","different_revision","uncertain"}:
                        for t in (ticket["action"], ticket["resume_condition"]):
                            self.assertIn("đích",t)
                            self.assertIn("XA",t)
                            self.assertIn("UK",t)
                    if profile=="dispute":
                        self.assertEqual(ticket["action"].lower().count("đối soát"),1)
                        self.assertIn("0,631 L",ticket["action"])
                        self.assertIn("13 mL",ticket["action"])
                    if profile=="batch":
                        self.assertIn("ngoại lệ",ticket["resume_condition"])
                    if not ready:
                        self.assertIn("18/8",ticket["resume_condition"])


if __name__=="__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in profiles for c in (0,1)],ensure_ascii=False))
    else:
        unittest.main()
