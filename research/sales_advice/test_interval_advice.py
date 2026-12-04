"""Offline DEV: a starch dispenser with separately dated readings and permissions."""
from pathlib import Path
import runpy
import unittest

helpers = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
base, edit = helpers["common"], helpers["edit"]
advise = base["engine"].advise
MARK, SETUP, LOT = "lấy hồ", "gài vòng ở nấc giữa", "UM-63"
DATES = {
    "inclusive": "ngày 17 tháng 3 trở về trước", "inclusive_stop": "18/3 trở về trước",
    "inclusive_after": "từ ngày 17 tháng 3 trở đi", "strict_before": "trước ngày 17 tháng 3",
    "strict_after": "sau ngày 17 tháng 3", "exclude": "ngoại trừ ngày 17 hoặc ngày 19/3",
    "mark_choice": "ngày 17 tháng 3 hoặc vạch xả", "relative_end": "từ 17/3 đến cuối tuần tới",
    "reversed": "từ 20/3 đến 17/3", "resolved": "từ 17 đến 20/3",
    "wrong_grant": "từ 17 đến 20/3", "no_locator": "từ 17 đến 20/3",
    "expires": "từ 17 đến 21/3", "next_asked_later": "ngày 17, 18 và 21/3",
    "no_stop": "từ 17 đến 20/3", "no_reading": "ngày 17 tháng 3 trở về trước",
    "different_setup": "từ 17 đến 20/3", "single": "ngày 17 tháng 3",
    "range_start": "từ tuần sau đến 20/3", "ambiguous_setup": "ngày 17 tháng 3 trở về trước",
}
PROFILES = tuple(DATES)


def fixture(profile, compound):
    def row(key, field, value, unit, excerpt, scope=SETUP):
        r = base["row"](key, field, value, unit, sku="CK-65", scope="Bình chia hồ, bản nắp lệch, "+scope)
        return edit(r, document="Sổ "+key, revision="P3", locator="tờ 2 ô "+key, excerpt=excerpt)
    rows = [
        row("GM", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
            f"Từ ngày 3 tháng 3, đợt {LOT}, đình chỉ dùng số đo tại vạch xả và vạch {MARK} khi {SETUP}."),
        row("HC", "màu móc bên", "vàng nhạt", "",
            "Móc bên có mặt hướng về giá màu vàng nhạt. Màu này chỉ áp dụng cho mặt đó, khi lớp giấy đã bóc.", "móc bên"),
        row("LC", "khối lượng rọ nhựa rời", "81", "g",
            "Rọ nhựa rời nặng 81 g khi khô, đã tháo chốt đồng.", "rọ nhựa rời"),
    ]
    if profile != "no_reading":
        rows.append(row("KG", "dung tích bình hồ", "924", "mL",
                        f"Catalog đã đối soát và ký phát hành kết luận ngày 5 tháng 3 cho bình chia hồ bản nắp lệch, đợt {LOT}. "
                        f"Khi {SETUP}, dung tích bình hồ đến vạch {MARK} được chốt là 0,924 L."))
    def grant(key, day, mark, until="", scope=SETUP):
        return row(key,"quyền dùng lại số đo","cho phép dùng lại số đo","",
                   f"Từ ngày {day} tháng 3{until}, cho đợt {LOT}, cho phép dùng lại số đo ở vạch {mark} khi {scope}. "
                   "Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.", scope)
    rows.append(grant("TK",8,MARK))
    if profile != "no_stop":
        rows.append(row("DQ","hiệu lực số đo","đình chỉ sử dụng số đo","",
                        f"Lệnh ngày 18 tháng 3: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {LOT} khi {SETUP}."))
    new = grant("PV",20,"xả" if profile=="wrong_grant" else MARK,
                " đến hết ngày 20 tháng 3" if profile=="expires" else "",
                "gài vòng ở nấc thấp" if profile=="different_setup" else SETUP)
    rows.append(edit(new,locator="chưa rõ") if profile=="no_locator" else new)
    q = f"Bình chia hồ bản nắp lệch (CK-65), lô {LOT}, {DATES[profile]}. Khi {SETUP}, đến vạch {MARK} là bao nhiêu mL?"
    if profile == "ambiguous_setup":
        q = q.replace("Khi "+SETUP, "Khi không "+SETUP)
    if compound:
        q += " Tôi cũng cần màu của móc bên và khối lượng của rọ nhựa rời."
    req = base["input_for"](q, rows)
    return dict(req,case_id=f"DEV-STARCH-{profile}-{int(compound)}")


class IntervalAdviceTests(unittest.TestCase):
    def test_confirmed_date_range_keeps_the_intervening_stop(self):
        req = fixture("relative_end", True)
        pending = advise(req)
        question, = [a for a in pending["next_actions"] if a["role"] == "customer"]
        self.assertIn("ngày kết thúc", question["action"])
        confirmed = advise(dict(req, question=req["question"].replace("cuối tuần tới", "20/3")))
        ticket, = confirmed["next_actions"]
        self.assertEqual(ticket["role"], "catalog_owner")
        self.assertIn("ngày 18 tháng 3 và ngày 19 tháng 3", ticket["resume_condition"])
        volume = [c for c in confirmed["claims"] if c["calculation"]]
        self.assertEqual([c["source_ids"] for c in volume], [["KG","TK"], ["KG","PV"]])
        self.assertIn("ngày 17 tháng 3", volume[0]["text"])
        self.assertIn("ngày 20 tháng 3", volume[1]["text"])

    def test_days_and_customer_questions(self):
        ready = {
            "inclusive": [17], "inclusive_after":[17], "relative_end":[17], "resolved":[17,20],
            "wrong_grant":[17], "no_locator":[17], "expires":[17,20], "next_asked_later":[17,21],
            "no_stop":[17,18,19,20], "different_setup":[17], "single":[17], "range_start":[20],
        }
        for profile in PROFILES:
            for compound in (False,True):
                with self.subTest(profile=profile,compound=compound):
                    req = fixture(profile,compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req,records=req["records"][::-1])))
                    volume = " ".join(c["text"] for c in out["claims"] if c["calculation"])
                    for day in range(17,22):
                        self.assertEqual(f"ngày {day} tháng 3" in volume, day in ready.get(profile,[]))
                    self.assertEqual("924 mL" in out["customer_reply"], bool(ready.get(profile)))
                    self.assertEqual("vàng nhạt" in out["customer_reply"],compound)
                    self.assertEqual("81 g khi khô, đã tháo chốt đồng" in out["customer_reply"],compound)
                    actions = out["next_actions"]
                    requests = [a for a in actions if a["role"]=="customer"]
                    if profile in ("inclusive","inclusive_stop","no_reading","inclusive_after"):
                        req_day, = requests
                        self.assertIn("ngày kết thúc" if profile=="inclusive_after" else "ngày bắt đầu",req_day["action"])
                        self.assertNotIn("ngày đầu và ngày cuối",req_day["action"])
                    if profile in ("exclude","mark_choice"):
                        request, = requests
                        self.assertNotIn("phạm vi",request["action"])
                        for token in (("loại","ngày 17","ngày 19") if profile=="exclude" else ("vạch xả", "vạch lấy hồ","ngày 17","ngày khác")):
                            self.assertIn(token,request["action"])
                    if profile in ("relative_end","range_start","reversed","strict_after","strict_before","inclusive"):
                        request, = requests
                        for token in ("từng ngày","phiếu đo","lệnh dừng","mở lại"):
                            self.assertIn(token,request["resume_condition"])
                    tickets = [a for a in actions if a["role"]=="catalog_owner"]
                    if profile in ("inclusive_stop","no_reading"):
                        ticket, = tickets
                        self.assertIn("ngày 18" if profile=="inclusive_stop" else "ngày 17",ticket["action"])
                        self.assertEqual("lấy phiếu đo" in ticket["action"],profile=="no_reading")

    def test_customer_can_distinguish_the_interruption_from_recovery(self):
        for profile in ("resolved","next_asked_later","expires","no_locator","wrong_grant","different_setup"):
            with self.subTest(profile=profile):
                out = advise(fixture(profile,False))
                reply = out["customer_reply"]
                confirmed = profile in ("resolved","next_asked_later","expires")
                self.assertEqual("PV mở lại" in reply,confirmed)
                if confirmed:
                    self.assertIn("PV mở lại",reply)
                    self.assertIn("từ ngày 20 tháng 3",reply[reply.index("PV mở lại"):])
                    self.assertIn("Riêng ngày 18 tháng 3",reply)
                    self.assertNotIn("Văn bản mở lại chưa có hiệu lực sau lệnh ngừng mới nhất.",reply)
                    if profile=="expires":
                        self.assertIn("đến hết ngày 20 tháng 3",reply)
                self.assertFalse(any("lấy phiếu đo" in a["action"] for a in out["next_actions"]))


if __name__ == "__main__":
    unittest.main()
