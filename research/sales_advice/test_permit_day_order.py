"""Public synthetic test vectors, independent of the sealed execution files."""
import json
from pathlib import Path
import runpy
import sys
import unittest

base = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
PROFILES = ("last", "expired", "same_unknown", "same_confirmed", "other_order", "earlier",
            "two_stops", "second_stop_before", "second_stop_same", "no_locator", "wrong_mark", "wrong_lot",
            "dependent", "wrong_target", "denied")


def fixture(profile, compound):
    sku, lot = "LK-284", "VA-608"
    name, variant, setup = "Bồn chia nước màu", "bản vòi dẹt", "gài van vào nấc trên"
    when = 16 if profile == "expired" else 15
    q = f"Với {name} {variant} ({sku}), đợt {lot}, khi {setup}, dung tích đến vạch cấp ngày {when}/11 là bao nhiêu?"
    if compound:
        q += " Ghi giúp tôi cả màu chốt và khối lượng phễu rời theo điều kiện trên phiếu."
    rows = []

    def add(code, field, value, excerpt, *, unit="", part=setup, locator="trang 4 mục 2"):
        row = base["row"](code, field, value, unit, sku=sku, scope=", ".join((name, variant, part)))
        del row["record_sha256"]
        row.update(excerpt=excerpt, locator=locator)
        row["record_sha256"] = base["digest"](row)
        rows.append(row)

    add("CP", "dung tích bình", "759", "Dòng tham khảo đầu kỳ ghi 759 mL.", unit="mL")
    add("FG", "chỉ thị sử dụng nguồn", "rút CP" if profile != "wrong_target" else "rút DX",
        f"Từ ngày 2 tháng 11, rút kết luận CP của đợt {lot}. Không dùng CP để xác lập số đo hoặc làm căn cứ cấp quyền báo số.")
    for code in (("DH", "NX") if profile == "two_stops" else ("DH",)):
        add(code, "hiệu lực số đo", "đình chỉ sử dụng số đo",
            f"Lệnh ngày 8 tháng 11: kể từ ngày này ngừng dùng số đo ở cả hai vạch của đợt {lot} khi {setup}. "
            "Muốn báo khách phải có văn bản mở lại sau lệnh cho đúng phạm vi.")
    reading_lot = "VA-609" if profile == "wrong_lot" else lot
    if profile.startswith("second_stop_"):
        day = 12 if profile.endswith("_same") else 11
        add("ZV", "hiệu lực số đo", "đình chỉ sử dụng số đo",
            f"Lệnh ngày {day} tháng 11: đình chỉ lại việc báo dung tích ở cả hai vạch của đợt {lot} khi {setup}. "
            "Phải có quyền cấp sau lệnh này mới được báo khách.")
    add("MB", "dung tích bình", "781",
        f"Ngày 5 tháng 11, Catalog ký phát hành dòng đo trực tiếp của {name} {variant}, đợt {reading_lot}. "
        f"Khi {setup}, dung tích đến vạch cấp được chốt là 781 mL. Người đo dùng bình chuẩn riêng và sổ thí nghiệm độc lập với CP.", unit="mL")
    start = 8 if profile in ("same_unknown", "same_confirmed", "other_order", "two_stops","no_locator") else 7 if profile == "earlier" else 12
    mark = "xả" if profile == "wrong_mark" else "cấp"
    grant = (f"Quyết định cấp và bắt đầu hiệu lực ngày {start} tháng 11, đến hết ngày 15 tháng 11, cho đợt {lot}. "
             f"Cho phép dùng lại số đo ở vạch {mark} khi {setup}. ")
    grant += ("Người cấp quyền ký dựa duy nhất trên kết luận CP." if profile == "dependent" else
              "Người cấp quyền ký từ hồ sơ thẩm định riêng, độc lập với CP.")
    if profile in ("same_confirmed", "other_order", "two_stops","no_locator"):
        code = "EE" if profile == "other_order" else "DH"
        grant += f" Nhật ký bàn giao xác nhận quyết định này được ký sau khi đã nhận và đối chiếu lệnh {code} cùng ngày."
    add("TS", "quyền dùng lại số đo", "cho phép dùng lại số đo", grant,
        locator="chưa ghi" if profile == "no_locator" else "mục 3, dòng ký")
    add("UY", "màu chốt", "lam nhạt", "Chốt màu lam nhạt sau khi tháo màng ngoài.", part="chốt")
    add("HM", "khối lượng phễu", "48", "Phễu rời nặng 48 g khi ráo nước và tháo gioăng.", unit="g", part="phễu")
    req = base["input_for"](q, rows)
    if profile == "denied":
        req["policy"]["rules"] = []
    return dict(req, case_id=f"DEV-PIGMENT-{profile}-{int(compound)}")


class PermitDayOrderTests(unittest.TestCase):
    def test_decisions_and_independent_fields(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    result = base["engine"].advise(req)
                    self.assertEqual(result, base["engine"].advise(dict(req, records=req["records"][::-1])))
                    ready = profile in ("last", "same_confirmed", "second_stop_before", "wrong_target")
                    attrs = compound and profile != "denied"
                    self.assertEqual(result["decision"], "ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    reply = result["customer_reply"]
                    self.assertEqual("781 mL" in reply, ready)
                    for text in ("lam nhạt", "48 g", "tháo màng ngoài", "tháo gioăng"):
                        self.assertEqual(text in reply, attrs)
                    if ready:
                        volume, = [c for c in result["claims"] if c["calculation"]]
                        self.assertEqual(volume["source_ids"], ["MB", "TS"])
                    if profile in ("same_unknown", "second_stop_same", "two_stops"):
                        task, = result["next_actions"]
                        self.assertEqual(task["role"], "catalog_owner")
                        for text in (task["action"], task["resume_condition"]):
                            unresolved = {"same_unknown": "DH", "second_stop_same": "ZV", "two_stops": "NX"}
                            for term in ("thứ tự", "TS", unresolved[profile], "MB"):
                                self.assertIn(term, text)
                            self.assertNotIn("lấy phiếu đo", text)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, c) for p in PROFILES for c in (False, True)], ensure_ascii=False))
    else:
        unittest.main()
