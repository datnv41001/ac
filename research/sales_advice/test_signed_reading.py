"""Synthetic public DEV for signed readings, report locators and independent component facts."""
from pathlib import Path
import runpy
import unittest

dev = runpy.run_path(str(Path(__file__).with_name("test_batch_scope.py")))
edit, common = dev["edit"], dev["common"]
advise = common["engine"].advise
SKU, NAME, VARIANT = "LX-85", "Bộ dẫn nhựa", "bản mép cong"
SETUP, MARK, FIELD = "gài cốc ở ngàm ngoài", "kiểm sâu", "dung tích nhận nhựa"
BATCH, DAY = "KC-28", "ngày 17 tháng 8"
COLOR = "Bờ chắn màu xám bạc, chỉ áp dụng cho mép ngoài."
MASS = "Cốc rời nặng 61 g khi khô và đã tháo vít."
PROFILES = ("signed", "locator", "pending", "dispute", "no_permit", "wrong_permit", "one",
            "equivalent", "foreign_history", "future", "other_batch", "unsigned", "revoked",
            "wrong_value", "extra_stop", "signed_conflict", "wrong_location_note", "official_missing_locator",
            "moved_clauses", "three_archived", "locator_reworded", "locator_no_permit", "wrong_setup",
            "missing_revision", "forwarded_copy")


def fixture(profile, field_first=False, compound=True):
    scope = f"{NAME}, {VARIANT}, "
    target = FIELD + " đến vạch " + MARK
    def row(sid, field, value, unit, quote, scoped=SETUP, **changes):
        rec = common["row"](sid,field,value,unit,sku=SKU,scope=scope+scoped)
        return edit(rec, document="Hồ sơ " + sid, revision="V8", locator="phần 2, ô " + sid,
                    excerpt=quote, **changes)
    def reading(sid, value, unit="mL", state="current"):
        return row(sid, FIELD, value, unit, f"Khi {SETUP}, {target} là {value} {unit}.",state=state)
    def signed(sid="KC"):
        quote=(f"Hai phiếu PX và DN đã được lưu lịch sử. Catalog đã đối soát và ký chốt cho "
               f"{NAME.lower()} {VARIANT}, đợt {BATCH}, {DAY}. Khi {SETUP}, {target} được báo là 599 mL.")
        return edit(row(sid,FIELD,"599","mL",quote),document="Biên bản duyệt định lượng")
    hist = [reading("PX","585",state="superseded"), reading("DN","599",state="superseded")]
    grant_mark = "kiểm" if profile=="wrong_permit" else MARK
    records=[row("TB","hiệu lực số đo","ngừng dùng số đo ở cả hai vạch","",
                 f"Đợt {BATCH}, từ ngày 2 tháng 8, ngừng dùng số đo ở cả hai vạch."),
             row("BC","màu bờ chắn","xám bạc","",COLOR,"bờ chắn"),
             row("CG","khối lượng cốc rời","61","g",MASS,"cốc rời đi kèm")]
    if profile not in ("no_permit","locator_no_permit"):
        records.append(row("GP","quyền dùng lại số đo","cho phép dùng lại số đo","",
                           f"Đợt {BATCH}, từ ngày 6 tháng 8, cho phép dùng lại số đo đến vạch {grant_mark} "
                           f"trên {NAME.lower()} {VARIANT}, khi {SETUP}."))
    if profile in ("one","equivalent","dispute"):
        records.append(reading("PX","599"))
        if profile=="equivalent":
            records.append(reading("DN","0.599","L"))
        if profile=="dispute":
            records.append(reading("DN","585"))
    else:
        if profile=="foreign_history":
            hist[0]=edit(hist[0],sku="LX-58")
        records.extend(hist)
        if profile in ("locator","pending","wrong_location_note","locator_reworded","locator_no_permit"):
            pending = profile=="pending"
            status="chưa phát hành kết luận" if pending else "thiếu vị trí dòng kết luận"
            quote=(f"Catalog sẽ đối soát PX, DN ở vạch {MARK}, đợt {BATCH}, {DAY}. Mới ghi lịch xử lý, "
                   "chưa phát hành kết luận, chưa chốt giá trị để báo số." if pending else
                   f"Catalog đã đối soát PX, DN. Bản chuyển tin chép kết quả 599 mL từ biên bản chốt dung tích "
                   f"bản V9 cho vạch {MARK}, đợt {BATCH}, {DAY}. Bản chuyển tin thiếu vị trí dòng kết luận "
                   "trong biên bản chính thức; chưa được dùng để báo số. Cần lấy vị trí nguồn chốt.")
            if profile=="wrong_location_note":
                quote=quote.replace("vạch "+MARK+",","vạch trên,")
            if profile=="locator_reworded":
                quote=quote.replace("Catalog đã đối soát PX, DN.","Catalog đã đối soát hai phiếu PX và DN.").replace(
                    "Bản chuyển tin chép kết quả","Phiếu dẫn lại kết quả").replace("Bản chuyển tin thiếu","Phiếu chưa có")
            records.append(row("TN","tiến độ xử lý",status,"",quote))
        else:
            doc=signed()
            replacements={"future":(DAY,"ngày 18 tháng 8"),"other_batch":(BATCH,"KC-82"),
                          "unsigned":("đã đối soát","chưa đối soát"),"wrong_value":("599 mL","589 mL")}
            if profile in replacements:
                doc=edit(doc,excerpt=doc["excerpt"].replace(*replacements[profile]))
            if profile=="extra_stop":
                doc=edit(doc,excerpt=doc["excerpt"]+" Ngừng dùng số đo ở cả hai vạch.")
            if profile=="revoked":
                doc=edit(doc,state="superseded")
            if profile=="official_missing_locator":
                doc=edit(doc, locator="chưa xác định")
            if profile=="missing_revision":
                doc=edit(doc, revision="TBD")
            if profile=="forwarded_copy":
                doc=edit(doc, document="Phiếu chuyển tin")
            if profile=="wrong_setup":
                doc=edit(doc, excerpt=doc["excerpt"].replace(SETUP,"gỡ cốc khỏi ngàm ngoài"))
            if profile=="moved_clauses":
                hist_line, decision, observation=doc["excerpt"].split(". ")
                doc=edit(doc,excerpt=decision.replace("đối soát và ký chốt","ký xác nhận kết quả đối soát")
                         +". "+hist_line+". "+observation)
            if profile=="three_archived":
                records.append(reading("LT","594",state="superseded"))
                doc=edit(doc,excerpt=doc["excerpt"].replace("Hai phiếu PX và DN","Các phiếu PX, LT và DN"))
            records.append(doc)
            if profile=="signed_conflict":
                records.append(reading("BK","603"))
    name=f"{NAME} {VARIANT} ({SKU})"
    q=(f"Tôi cần {target} của {name} cho đợt {BATCH}, {DAY}, khi {SETUP}." if field_first else
       f"{name}, khi {SETUP}, {target} là bao nhiêu cho đợt {BATCH}, {DAY}?")
    if compound:
        q+=" Cho tôi cả màu bờ chắn và khối lượng của cốc rời."
    req=common["input_for"](q,records)
    req["case_id"]=f"DEV-SETTLE-{profile}-{int(field_first)}-{int(compound)}"
    return req


class SignedReadingTests(unittest.TestCase):
    def test_other_sku_variant_and_mark_cannot_supply_the_signed_result(self):
        for change in ("sku","variant","mark","copied_revision"):
            with self.subTest(change=change):
                req=fixture("signed",True,True)
                for i,row in enumerate(req["records"]):
                    if row["source_id"]!="KC":
                        continue
                    if change=="sku":
                        updated=edit(row,sku="LX-58")
                    elif change=="variant":
                        updated=edit(row,scope=row["scope"].replace(VARIANT,"bản mép thẳng"))
                    elif change=="mark":
                        updated=edit(row,excerpt=row["excerpt"].replace("vạch "+MARK,"vạch ngoài"))
                    else:
                        updated=edit(row,locator="N/A")
                    req["records"][i]=updated
                result=advise(req)
                self.assertEqual(result["decision"],"PARTIAL")
                self.assertNotIn("599",result["customer_reply"])
                self.assertEqual({sid for c in result["claims"] for sid in c["source_ids"]},{"BC","CG"})

    def test_value_and_document_ids_are_read_from_the_record(self):
        req=fixture("signed",True,True)
        for i,row in enumerate(req["records"]):
            if row["source_id"]=="KC":
                req["records"][i]=edit(row,source_id="SR",raw_value="613",locator="mục Z, dòng 4",
                                       excerpt=row["excerpt"].replace("599 mL","613 mL"))
        result=advise(req)
        self.assertEqual(result["decision"],"ANSWER")
        volume,=[c for c in result["claims"] if "SR" in c["source_ids"]]
        self.assertEqual(set(volume["source_ids"]),{"SR","GP"})
        self.assertIn("613 mL",volume["text"])
        self.assertNotIn("599 mL",result["customer_reply"])

    def test_profiles(self):
        for profile in PROFILES:
            for field_first in (False,True):
                for compound in (False,True):
                    with self.subTest(profile=profile,field_first=field_first,compound=compound):
                        req=fixture(profile,field_first,compound)
                        out=advise(req)
                        ok=profile in ("signed","one","equivalent","moved_clauses","three_archived")
                        self.assertEqual(out["decision"],"ANSWER" if ok else "PARTIAL" if compound else "HOLD")
                        self.assertEqual(out,advise(dict(req,records=req["records"][::-1])))
                        self.assertEqual(COLOR in out["customer_reply"],compound)
                        self.assertEqual(MASS in out["customer_reply"],compound)
                        claim_ids={sid for c in out["claims"] for sid in c["source_ids"]}
                        self.assertEqual(claim_ids & {"BC","CG"},{"BC","CG"} if compound else set())
                        self.assertEqual("GP" in claim_ids,ok)
                        if ok:
                            self.assertTrue(any("599" in c["text"] for c in out["claims"]))
                            if profile=="equivalent":
                                self.assertTrue(claim_ids & {"PX","DN"})
                            else:
                                self.assertIn("PX" if profile=="one" else "KC",claim_ids)
                        else:
                            for value in ("585","599","603"):
                                self.assertNotIn(value,out["customer_reply"])
                        action,=out["next_actions"]
                        self.assertEqual(action["role"],"sales" if ok else "catalog_owner")
                        if profile in ("locator","official_missing_locator","locator_reworded","locator_no_permit"):
                            for key in ("action","resume_condition"):
                                self.assertIn("vị trí",action[key])
                                self.assertIn("biên bản",action[key].casefold())
                                self.assertNotIn("đo lại",action[key])
                                self.assertNotIn("phân xử",action[key])
                            self.assertIn("V8" if profile=="official_missing_locator" else "V9",action["action"])
                            self.assertIn("KC ·" if profile=="official_missing_locator" else "TN ·",action["action"])
                            self.assertEqual("Xác minh văn bản" in action["action"],profile=="locator_no_permit")
                        if profile=="wrong_location_note":
                            self.assertNotIn("V9",action["action"])
                        if profile=="pending":
                            self.assertIn("phát hành",action["action"])
                        if profile in ("dispute","signed_conflict"):
                            for sid in (("PX","DN") if profile=="dispute" else ("KC","BK")):
                                self.assertIn(sid,action["resume_condition"])
                        if profile in ("no_permit","wrong_permit"):
                            self.assertIn("văn bản cho phép",action["action"])
                            self.assertNotIn("Đối soát phiếu đo",action["action"])


if __name__ == "__main__":
    unittest.main()
