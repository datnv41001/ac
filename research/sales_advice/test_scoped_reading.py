"""Public DEV. A ceramic glazing pot with detachable parts and dated mark evidence."""
from pathlib import Path
import runpy
import unittest

base = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
edit, common = base["edit"], base["common"]
advise = common["engine"].advise
NAME, VAR, SKU = "Bình tráng men", "bản vành thấp", "JP-74"
SETUP, OTHER = "siết vòng gốm ở nấc hai", "siết vòng gốm ở nấc ba"
MARK, LOT, METRIC = "rót men", "TG-56", "dung tích bể men"
COLOR = "Móc bên có mặt hướng về giá màu đỏ gạch. Màu này chỉ áp dụng cho mặt đó, khi lớp giấy đã bóc."
MASS = "Rọ tre rời nặng 53 g khi khô, đã tháo quai inox."
PROFILES = ("ready", "near", "wrong_dimension", "no_permit", "permit_wrong_mark", "permit_wrong_lot",
            "permit_future", "new_stop", "both", "wrong_mark", "wrong_setup", "no_reading", "two_agree",
            "two_disagree", "unsigned", "foreign_sku", "missing_locator", "ambiguous_date", "revoked",
            "permit_wrong_setup", "permit_missing_locator", "same_day", "future_measure", "second_grant")
READY = {"ready", "two_agree", "second_grant"}


def fixture(profile, compound):
    def row(sid, field, value, unit, excerpt, scope=SETUP, **changes):
        r = common["row"](sid, field, value, unit, sku=SKU, scope=f"{NAME}, {VAR}, {scope}")
        return edit(r, document="Sổ xưởng " + sid, revision="B4", locator="trang 3, ô " + sid,
                    excerpt=excerpt, **changes)
    question = (f"Khi {SETUP}, tôi nên ghi bao nhiêu mL ở vạch {MARK} vào sổ ca? "
                f"Tôi đang cầm {NAME} {VAR} ({SKU}), lô {LOT}, ngày 22 tháng 11.")
    if compound:
        question += " Xin ghi thêm màu của móc bên và khối lượng của rọ tre rời vào hai ô còn lại."
    rows = [
        row("CT", "màu móc bên", "đỏ gạch", "", COLOR, scope="móc bên"),
        row("LT", "khối lượng rọ tre rời", "53", "g", MASS, scope="rọ tre rời"),
        row("TG", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
            f"Từ ngày 5 tháng 11, đợt {LOT}, đình chỉ dùng số đo tại vạch xả men và vạch {MARK} khi {SETUP}."),
    ]
    issued = {"permit_future": "ngày 23 tháng 11", "same_day": "ngày 5 tháng 11"}.get(profile,"ngày 12 tháng 11")
    lot = "TG-65" if profile == "permit_wrong_lot" else LOT
    mark = "xả men" if profile == "permit_wrong_mark" else MARK
    if profile != "no_permit":
        grant_setup = OTHER if profile == "permit_wrong_setup" else SETUP
        rows.append(row("CH", "quyền dùng lại số đo", "cho phép dùng lại số đo", "",
                    f"Từ {issued}, cho đợt {lot}, cho phép dùng lại số đo ở vạch {mark} khi {grant_setup}. "
                    "Chỉ mở lại cho vạch và đợt ghi ở điều khoản này.",scope=grant_setup))
        if profile == "permit_missing_locator":
            rows[-1] = edit(rows[-1], locator="chưa rõ")
        if profile == "second_grant":
            rows.append(edit(rows[-1], source_id="EX", excerpt=rows[-1]["excerpt"].replace(MARK, "xả men")))
    if profile in ("new_stop", "both"):
        rows.append(row("KD", "hiệu lực số đo", "đình chỉ sử dụng số đo", "",
                    f"Lệnh ngày 15 tháng 11: kể từ ngày này đình chỉ số đo ở cả hai vạch của đợt {LOT} khi {SETUP}."))
    if profile != "no_reading":
        quote = {"near":"1,4272 L", "wrong_dimension":"1427 cm²", "both":"1,429 L"}.get(profile, "1,427 L")
        status = "chưa" if profile=="unsigned" else "đã"
        used_mark = "xả men" if profile=="wrong_mark" else MARK
        used_setup = OTHER if profile=="wrong_setup" else SETUP
        doc = row("DM", METRIC, "1427", "mL",
                  f"Catalog {status} đối soát và ký phát hành kết luận ngày 9 tháng 11 cho {NAME.lower()} {VAR}, đợt {LOT}. "
                  f"Khi {used_setup}, {METRIC} đến vạch {used_mark} được chốt là {quote}.")
        if profile == "foreign_sku":
            doc = edit(doc, sku="JP-47")
        if profile == "revoked":
            doc = edit(doc, state="superseded")
        if profile == "missing_locator":
            doc = edit(doc, locator="chưa rõ")
        if profile == "future_measure":
            doc = edit(doc, excerpt=doc["excerpt"].replace("ngày 9", "ngày 29"))
        rows.append(doc)
    if profile in ("two_agree", "two_disagree"):
        amount = "1427" if profile=="two_agree" else "1421"
        rows.append(row("HG", METRIC, amount, "mL", f"Đo và ký xác nhận ngày 10 tháng 11 cho đợt {LOT}: "
                        f"khi {SETUP}, {METRIC} đến vạch {MARK} là {amount} mL. Phiếu kiểm độc lập, còn hiệu lực."))
    if profile == "ambiguous_date":
        question = question.replace("ngày 22 tháng 11", "ngày 22 tháng 11 hoặc ngày 23 tháng 11")
    req = common["input_for"](question, rows)
    req["case_id"] = f"DEV-GLAZE-{profile}-{int(compound)}"
    return req


class ScopedReadingTests(unittest.TestCase):
    def test_narrative_and_catalog_scope_have_independent_boundaries(self):
        questions = (
            f"Bàn pha đang ghi {NAME} {VAR} ({SKU}) cho ca chiều, đợt {LOT}, ngày 22 tháng 11. "
            f"Nước chạm vạch {MARK} là bao nhiêu mL khi {SETUP}?",
            f"Ngày 22 tháng 11, lô {LOT}: trên {NAME} {VAR} ({SKU}), khi {SETUP}, "
            f"lấy bao nhiêu mL làm dung tích ở vạch {MARK}?",
            f"Chuyển {NAME} {VAR} ({SKU}) sang bàn mới, đợt {LOT}, ngày 22 tháng 11. "
            f"Dung tích tại vạch {MARK} ứng với lúc {SETUP} là bao nhiêu?",
            f"Đợt {LOT}, ngày 22 tháng 11, {NAME} {VAR} ({SKU}) khi {SETUP}, "
            f"dung tích đến vạch {MARK} là bao nhiêu, còn màu móc bên và khối lượng rọ tre rời?",
        )
        for i,question in enumerate(questions):
            with self.subTest(question=question):
                req=fixture("ready",False)
                out=advise(dict(req,question=question))
                self.assertEqual(out["decision"], "ANSWER")
                self.assertIn("1427 mL",out["customer_reply"])
                self.assertEqual(COLOR in out["customer_reply"], i==3)
                self.assertEqual(MASS in out["customer_reply"], i==3)

    def test_do_not_override_setup_qualifiers_scope_or_policy(self):
        req=fixture("ready",False)
        for before,after in ((SETUP, SETUP+" phụ"), (MARK, MARK+" dự phòng"), (SKU,"JP-47"),
                             (SETUP,"không "+SETUP),("đợt","ngoại trừ đợt"),(VAR,VAR+" dài")):
            with self.subTest(change=after):
                q=req["question"].replace(before,after) if before!="đợt" else req["question"].replace("lô","ngoại trừ lô")
                self.assertFalse(advise(dict(req,question=q))["claims"])
        denied=advise(dict(req,policy=dict(req["policy"],authority="UNVERIFIED")))
        self.assertFalse(denied["claims"])
        # Nor can an altered observation pass the record-integrity boundary.
        req["records"][-1]["excerpt"]+=" Đính chính."
        with self.assertRaisesRegex(ValueError,"record_digest"):
            advise(req)

    def test_paired_documents_and_supplementary_qualifiers(self):
        req=fixture("ready",True)
        dm=next(r for r in req["records"] if r["source_id"]=="DM")
        for alternative in (edit(dm,excerpt=dm["excerpt"]+" Không dùng số này."),
                            edit(dm,raw_value="1426"),
                            edit(dm,excerpt=dm["excerpt"].replace("1,427 L","1,427 kg"))):
            with self.subTest(excerpt=alternative["excerpt"]):
                out=advise(dict(req,records=[alternative if x["source_id"]=="DM" else x for x in req["records"]]))
                self.assertEqual(out["decision"],"PARTIAL")
                self.assertEqual({s for c in out["claims"] for s in c["source_ids"]},{"CT","LT"})
        out=advise(dict(req,question=req["question"].replace("màu của móc bên","màu của móc bên phía trong")))
        self.assertNotIn(COLOR,out["customer_reply"])
        self.assertIn(MASS,out["customer_reply"])

    def test_conversion_uses_signed_operand_and_requested_dimension(self):
        req = fixture("ready", False)
        claim, = advise(req)["claims"]
        self.assertEqual(claim["calculation"]["operands"], [{"source_id":"DM","value":"1,427","unit":"L"}])
        self.assertEqual((claim["calculation"]["result"], claim["calculation"]["unit"]), ("1427", "mL"))
        converted = advise(dict(req, question=req["question"].replace("mL", "L")))
        self.assertIn("1,427 L",converted["customer_reply"])
        wrong = advise(dict(req, question=req["question"].replace("mL", "kg")))
        self.assertFalse(wrong["claims"])

    def test_unknown_stop_and_negated_color_cannot_supply_evidence(self):
        req=fixture("ready",True)
        for idx,row in enumerate(req["records"]):
            if row["source_id"]=="CT":
                req["records"][idx]=edit(row,excerpt=COLOR.replace("màu đỏ gạch","không phải màu đỏ gạch"))
            if row["source_id"]=="TG":
                req["records"][idx]=edit(row,excerpt=row["excerpt"].replace("và vạch","đến vạch"))
        out=advise(req)
        self.assertEqual(out["decision"],"PARTIAL")
        self.assertEqual([c["source_ids"] for c in out["claims"]],[["LT"]])

    def test_dated_documents_and_independent_component_fields(self):
        for profile in PROFILES:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = advise(req)
                    self.assertEqual(out, advise(dict(req, records=req["records"][::-1])))
                    ready = profile in READY
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if compound else "HOLD")
                    reply = out["customer_reply"]
                    self.assertEqual("1427 mL" in reply, ready)
                    self.assertEqual(COLOR in reply, compound)
                    self.assertEqual(MASS in reply, compound)
                    if ready:
                        volume, = [c for c in out["claims"] if "DM" in c["source_ids"]]
                        self.assertEqual(set(volume["source_ids"]), {"DM","CH","HG"} if profile=="two_agree" else {"DM","CH"})
                        self.assertEqual([x["role"] for x in out["next_actions"]], ["sales"])
                    else:
                        act, = out["next_actions"]
                        self.assertNotIn("1427", reply)
                        self.assertNotIn("1421", reply)
                        if profile != "ambiguous_date":
                            self.assertEqual(act["role"], "catalog_owner")
                        if profile in ("new_stop","both"):
                            self.assertIn("KD", act["resume_condition"])
                            self.assertIn("15 tháng 11", act["resume_condition"])
                        if profile == "both":
                            self.assertIn("đính chính", act["resume_condition"])
                        if profile == "two_disagree":
                            for s in ("1427 mL", "1421 mL", "DM", "HG", "B4", "trang 3"):
                                self.assertIn(s, act["action"])
                        if profile in ("no_permit","permit_wrong_lot","permit_wrong_mark","permit_wrong_setup",
                                       "permit_missing_locator","permit_future","same_day","new_stop"):
                            self.assertNotIn("lấy phiếu đo",act["action"])
                            self.assertNotIn("đính chính",act["action"])
                            self.assertIn("DM",act["action"])
                            self.assertIn("đúng vạch "+MARK,act["resume_condition"])
                        if profile in ("wrong_dimension","near","wrong_mark","wrong_setup","future_measure","missing_locator"):
                            self.assertNotIn("xác nhận văn bản",act["action"])
                            self.assertIn("DM",act["action"])
                            self.assertIn("Quyền dùng lại đúng phạm vi đã có.",act["action"])
                        if profile == "wrong_mark":
                            self.assertIn("vạch xả men",act["action"])
                        if profile == "wrong_setup":
                            self.assertIn(OTHER,act["action"])
                        if profile == "permit_missing_locator":
                            for word in ("vị trí", "CH", "TG", "5 tháng 11"):
                                self.assertIn(word,act["resume_condition"])


if __name__ == "__main__":
    unittest.main()
