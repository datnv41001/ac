"""Fresh DEV for dated Sales promises on a wax dispenser."""
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = common["common"], common["edit"]
advise = base["engine"].advise
PRODUCT = "Bình chia sáp"
SETUP, MARK, LOT = "đặt chốt ở rãnh trên", "rót sáp", "BN-47"
DATES = {
    "neg_before": "7/6 trở về trước", "neg_one": "ngày 7 tháng 6",
    "neg_after": "ngày 7 tháng 6 trở đi", "two_unknowns": "7/6 trở về trước",
    "expires": "từ 7 đến 11/6", "only_expired": "ngày 11 tháng 6",
    "renewed": "từ 7 đến 11/6", "later_stop": "ngày 11 tháng 6",
    "wrong_mark": "ngày 11 tháng 6", "no_locator": "từ 7 đến 10/6",
    "no_revision": "ngày 10 tháng 6", "no_citation": "ngày 10 tháng 6",
    "future_incomplete": "ngày 9 tháng 6", "foreign": "ngày 10 tháng 6",
    "complete": "ngày 10 tháng 6", "no_reading": "ngày 11 tháng 6",
}
PROFILES = tuple(DATES)


def fixture(profile, compound):
    def row(key, field, value, unit, excerpt, scope=SETUP):
        record = base["row"](key, field, value, unit, sku="PX-71", scope=f"{PRODUCT}, bản tay ngắn, {scope}")
        return edit(record, document=f"Phiếu {key}", revision="H4", locator=f"trang 4 ô {key}", excerpt=excerpt)

    def grant(key, day, mark, end="", lot=LOT):
        return row(key, "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                   f"Từ ngày {day} tháng 6{end}, cho đợt {lot}, cho phép dùng lại số đo ở vạch {mark} khi {SETUP}. "
                   "Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.")

    def stop(key, day):
        return row(key, "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                   f"Lệnh ngày {day} tháng 6: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {LOT} khi {SETUP}.")

    limited = profile in ("expires", "only_expired", "renewed", "later_stop", "wrong_mark", "no_reading")
    release = grant("RB", 10, "xả" if profile == "wrong_mark" else MARK,
                    " đến hết ngày 10 tháng 6" if limited else "",
                    "BN-33" if profile == "foreign" else LOT)
    if profile in ("no_locator", "future_incomplete", "foreign", "no_citation"):
        release = edit(release, locator="chưa rõ")
    if profile in ("no_citation", "no_revision"):
        release = edit(release, revision="chưa rõ")
    rows = [stop("GT", 2), grant("UP", 5, MARK), stop("ZE", 8), release,
            row("XO", "màu tai bên", "xanh lục", "",
                "Tai bên có mặt hướng về giá màu xanh lục. Màu này chỉ áp dụng cho mặt đó, khi lớp giấy đã bóc.", "tai bên"),
            row("PL", "khối lượng kẹp nhựa rời", "64", "g",
                "Kẹp nhựa rời nặng 64 g khi khô, đã tháo vòng đồng.", "kẹp nhựa rời")]
    if profile != "no_reading":
        rows.append(row("NK", "dung tích bình sáp", "657", "mL",
                        f"Catalog đã đối soát và ký phát hành kết luận ngày 3 tháng 6 cho bình chia sáp bản tay ngắn, đợt {LOT}. "
                        f"Khi {SETUP}, dung tích bình sáp đến vạch {MARK} được chốt là 0,657 L."))
    if profile == "renewed":
        rows.append(grant("FR", 11, MARK))
    if profile == "later_stop":
        rows.append(stop("ZY", 11))
    setup = ("không " if profile.startswith("neg_") or profile == "two_unknowns" else "") + SETUP
    mark = MARK + (" hoặc vạch xả" if profile == "two_unknowns" else "")
    question = f"{PRODUCT} bản tay ngắn (PX-71), lô {LOT}, {DATES[profile]}. Khi {setup}, đến vạch {mark} là bao nhiêu mL?"
    if compound:
        question += " Tôi cũng cần màu của tai bên và khối lượng của kẹp nhựa rời."
    return dict(base["input_for"](question, rows), case_id=f"DEV-WAX-{profile}-{int(compound)}")


class PermissionFollowupTests(unittest.TestCase):
    def test_excluded_position_and_missing_boundary(self):
        for profile, boundary in (("neg_before","ngày bắt đầu"), ("neg_after","ngày kết thúc"), ("neg_one",None)):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, True))
                request, = out["next_actions"]
                self.assertEqual(request["role"], "customer")
                self.assertIn("chốt", request["action"].lower())
                self.assertIn("vị trí", request["action"].lower())
                for word in ("ngày bắt đầu", "ngày kết thúc"):
                    self.assertEqual(word in request["action"], word == boundary)
                self.assertNotRegex(request["action"], "vạch|đợt|phạm vi")
                self.assertIn("cấu hình thực tế", request["resume_condition"])
                self.assertIn("phiếu đo", request["resume_condition"])
                self.assertIn("quyền", request["resume_condition"])
                if boundary:
                    self.assertIn("từng ngày", request["resume_condition"])

    def test_stop_and_expiry_are_separate_customer_promises(self):
        for compound in (False, True):
            out = advise(fixture("expires", compound))
            tickets = [a for a in out["next_actions"] if a["role"] == "catalog_owner"]
            self.assertEqual(len(tickets), 2)
            reply = out["customer_reply"]
            promises = [s for s in reply.split(". ") if "Catalog" in s and "quyền" in s]
            self.assertTrue(any(all(x in s for x in ("ZE","ngày 8 tháng 6","ngày 9 tháng 6")) for s in promises), reply)
            self.assertTrue(any(all(x in s for x in ("RB","hết hạn","ngày 11 tháng 6")) for s in promises), reply)

    def test_explain_actual_missing_citation_to_buyer(self):
        for profile, need in (("no_locator","vị trí điều khoản"), ("no_revision","revision"),
                              ("no_citation","vị trí điều khoản")):
            with self.subTest(profile=profile):
                out = advise(fixture(profile, False))
                self.assertTrue(any(all(v in sentence for v in (need, "RB", "ngày 10 tháng 6"))
                                    for sentence in out["customer_reply"].split(". ")))
                if profile == "no_locator":
                    self.assertIn("bản H4", out["customer_reply"])
                    self.assertNotIn("chỉ có hiệu lực từ ngày 10", out["customer_reply"])
                if profile == "no_citation":
                    self.assertIn("revision",out["customer_reply"])

    def test_day_authority_and_independent_fields(self):
        supported = {"expires": [7, 10], "renewed": [7, 10, 11], "complete": [10], "no_locator": [7]}
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile,compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=req["records"][::-1])))
                    claims = [c for c in out["claims"] if c["calculation"]]
                    for day in range(7, 12):
                        quoted = any(f"ngày {day} tháng 6" in c["text"] for c in claims)
                        self.assertEqual(quoted, day in supported.get(profile, []))
                    self.assertEqual("657 mL" in out["customer_reply"], bool(claims))
                    self.assertEqual("xanh lục" in out["customer_reply"], compound)
                    self.assertEqual("64 g khi khô, đã tháo vòng đồng" in out["customer_reply"], compound)
                    if profile in ("foreign","future_incomplete"):
                        self.assertNotIn("bổ sung vị trí điều khoản",out["customer_reply"])
                    if profile in ("later_stop","wrong_mark","renewed"):
                        self.assertNotIn("sau khi RB hết hạn",out["customer_reply"])
                    if profile == "two_unknowns":
                        self.assertEqual(out["next_actions"][0]["role"], "customer")


if __name__ == "__main__":
    unittest.main()
