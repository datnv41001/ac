"""Synthetic DEV for individual calendar days on an enamel sampling tank."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
DATES = {
    "grant_or": "12 hoặc 13/9", "grant_and": "ngày 12 và 13 tháng 9",
    "signed_or": "ngày 13 tháng 9 hay ngày 12 tháng 9",
    "stop_or": "12/9 hoặc 13/9", "stop_and": "12/9 và 13/9",
    "stop_between": "từ ngày 12 tháng 9 đến ngày 14 tháng 9",
    "list": "ngày 12, 14 và 17/9", "extra": "ngày 12 tháng 9 hoặc ngày 14 tháng 9, cũng có thể ngày 17 tháng 9",
    "month_end": "từ 30/9 đến 2/10", "invalid_plus": "ngày 31 tháng 9 hoặc ngày 12 tháng 9",
    "relative_plus": "ngày 12 tháng 9 hoặc tuần sau", "only_relative": "tuần sau",
    "mixed_gaps": "ngày 12 tháng 9, ngày 13 tháng 9 hoặc tuần sau",
    "range_all": "từ 12 đến 14/9", "invalid_only": "ngày 31 tháng 9",
    "reversed_range": "từ ngày 14 tháng 9 đến ngày 12 tháng 9",
    "relative_range": "từ ngày 12 tháng 9 đến tuần sau",
    "excluded": "trừ ngày 12 tháng 9 hoặc ngày 13 tháng 9",
    "unbounded": "sau ngày 12 tháng 9", "other_mark": "ngày 12 tháng 9 hoặc vạch tràn",
    "repeated": "ngày 12 tháng 9 hoặc ngày 12 tháng 9",
    "relative_weekend": "ngày 12 tháng 9 hoặc cuối tuần tới",
    "open_tail": "ngày 12 tháng 9 trở về trước",
}
PROFILES = tuple(DATES)
SKU, LOT = "SG-58", "TJ-43"
SETUP, MARK = "gài lẫy ở rãnh thấp", "lấy men"
SCOPE = "Bể lấy mẫu, bản quai hẹp"


def fixture(profile, compound):
    def row(key, field, value, unit, excerpt, scope=SETUP):
        record = base["row"](key, field, value, unit, sku=SKU, scope=SCOPE+", "+scope)
        return edit(record, document="Phiếu "+key, revision="F6", locator="mục 8 dòng "+key, excerpt=excerpt)

    signed_day = 13 if profile == "signed_or" else 4
    grant_day = 13 if profile in ("grant_or", "grant_and", "mixed_gaps") else 7
    rows = [
        row("DC", "dung tích bể lấy mẫu", "718", "mL",
            f"Catalog đã đối soát và ký phát hành kết luận ngày {signed_day} tháng 9 cho bể lấy mẫu bản quai hẹp, đợt {LOT}. "
            f"Khi {SETUP}, dung tích bể lấy mẫu đến vạch {MARK} được chốt là 0,718 L."),
        row("GS", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
            f"Từ ngày 2 tháng 9, đợt {LOT}, đình chỉ dùng số đo tại vạch tràn và vạch {MARK} khi {SETUP}."),
        row("MN", "màu móc bên", "nâu nhạt", "",
            "Móc bên có mặt hướng về giá màu nâu nhạt. Màu này chỉ áp dụng cho mặt đó, khi lớp giấy đã bóc.", "móc bên"),
        row("KN", "khối lượng rổ tre rời", "76", "g", "Rổ tre rời nặng 76 g khi khô, đã tháo móc đồng.", "rổ tre rời"),
    ]
    def permission(key, day):
        return row(key, "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                   f"Từ ngày {day} tháng 9, cho đợt {LOT}, cho phép dùng lại số đo ở vạch {MARK} khi {SETUP}. "
                   "Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")
    rows.append(permission("MQ", grant_day))
    if profile in ("stop_between", "stop_or", "stop_and"):
        rows.append(row("DV", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                        f"Lệnh ngày 13 tháng 9: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {LOT} khi {SETUP}."))
    if profile == "stop_between":
        rows.append(permission("HQ", 14))
    q = f"Bể lấy mẫu bản quai hẹp ({SKU}), lô {LOT}, {DATES[profile]}. Khi {SETUP}, đến vạch {MARK} là bao nhiêu mL?"
    if compound:
        q += " Tôi cũng cần màu của móc bên và khối lượng của rổ tre rời."
    obj = base["input_for"](q, rows)
    obj["case_id"] = f"DEV-SAMPLER-{profile}-{int(compound)}"
    return obj


class DailyEvidenceTests(unittest.TestCase):
    def test_known_days_and_owners(self):
        dates = {
            "grant_or": [13], "grant_and": [13], "signed_or": [13], "stop_or": [12], "stop_and": [12],
            "stop_between": [12, 14], "list": [12, 14, 17], "extra": [12, 14, 17],
            "range_all": [12, 13, 14], "mixed_gaps": [13], "relative_plus": [12], "invalid_plus": [12],
            "repeated": [12], "month_end": [30], "relative_range": [12], "relative_weekend": [12], "open_tail": [12],
        }
        catalog = {"grant_or","grant_and","signed_or","stop_or","stop_and","stop_between","mixed_gaps"}
        clear = {"list","extra","month_end","range_all","repeated"}
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    request = fixture(profile, compound)
                    out = advise(request)
                    self.assertEqual(out, advise(dict(request,records=list(reversed(request["records"])))))
                    expected = dates.get(profile, [])
                    claims = [c for c in out["claims"] if "DC" in c["source_ids"]]
                    quote = " ".join(c["text"] for c in claims)
                    self.assertEqual("718 mL" in quote, bool(expected))
                    for day in (12,13,14,17,30):
                        self.assertEqual(f"ngày {day} tháng 9" in quote, day in expected)
                    if profile == "month_end":
                        self.assertTrue(all(f"ngày {d} tháng 10" in quote for d in (1,2)))
                    for c in claims:
                        self.assertEqual(c["calculation"]["result"], "718")
                        self.assertTrue({"HQ","MQ"} & set(c["source_ids"]))
                    roles = {a["role"] for a in out["next_actions"]}
                    self.assertEqual("catalog_owner" in roles, profile in catalog)
                    self.assertEqual("customer" in roles, profile not in clear | catalog or profile=="mixed_gaps")
                    self.assertEqual(out["decision"], "ANSWER" if profile in clear else "PARTIAL" if expected or compound else "HOLD")
                    self.assertEqual("nâu nhạt" in out["customer_reply"], compound)
                    self.assertEqual("76 g khi khô, đã tháo móc đồng" in out["customer_reply"], compound)
                    if profile in catalog:
                        action, = [a for a in out["next_actions"] if a["role"]=="catalog_owner"]
                        blocked = 13 if profile.startswith("stop") else 12
                        self.assertIn(f"ngày {blocked} tháng 9",action["resume_condition"])
                        if profile == "signed_or":
                            self.assertIn("Quyền dùng lại đúng phạm vi đã có",action["action"])
                            self.assertNotIn("xác nhận văn bản cấp",action["action"])
                        else:
                            self.assertIn("Phiếu đo đúng phạm vi đã có",action["action"])
                            self.assertNotIn("lấy phiếu đo",action["action"])
                            if profile.startswith("stop"):
                                self.assertIn("DV",action["resume_condition"])
                    if profile in ("mixed_gaps","relative_plus","only_relative","invalid_plus","invalid_only","relative_range"):
                        action, = [a for a in out["next_actions"] if a["role"]=="customer"]
                        self.assertIn("31 tháng 9" if "invalid" in profile else "tuần sau",action["action"])
                        self.assertNotIn("cấu hình",action["action"])
                    if profile == "relative_weekend":
                        self.assertIn("cuối tuần tới",out["next_actions"][0]["action"])

    def test_scope_and_policy_are_still_required(self):
        req = fixture("list",False)
        for data in (dict(req, question=req["question"].replace(SETUP,"không "+SETUP)),
                     dict(req, policy=dict(req["policy"],authority="UNVERIFIED"))):
            self.assertFalse(advise(data)["claims"])


if __name__ == "__main__":
    unittest.main()
