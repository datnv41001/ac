"""New synthetic DEV: batch-specific authority and an independent graduated reading."""
from itertools import product
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
engine = common["engine"]
NAME, VARIANT, SKU = "Bình chia men", "bản quai vuông", "GM-82"
SETUP, METRIC = "lắp lõi ở rãnh giữa", "dung tích định lượng"
MARKS, AMOUNTS = ("tráng", "tráng sâu"), ("375", "610")
BATCH, DAY = "KX-71", "ngày 19 tháng 9"
COLOR = "Đai đáy màu lam nhạt, chỉ áp dụng cho mép trong."
MASS = "Lõi rời nặng 57 g khi khô và đã tháo đệm."
PROFILES = ("complete", "last_day", "newer_release", "foreign_stop", "permit_missing", "sheet_missing", "both_missing", "foreign_mark",
            "expired", "future", "foreign_batch", "wrong_setup", "stale_sheet", "sibling_sheet", "older_release")
NO_PERMIT = {"permit_missing", "both_missing", "foreign_mark", "expired", "future", "foreign_batch", "older_release"}
NO_SHEET = {"sheet_missing", "both_missing", "wrong_setup", "stale_sheet", "sibling_sheet"}


def change(row, **changes):
    row = dict(row, **changes)
    row["record_sha256"] = common["digest"]({k:v for k,v in row.items() if k!="record_sha256"})
    return row


def record(sid, doc, field, val, unit, excerpt, setup=SETUP, state="current"):
    row = common["row"](sid, field, val, unit, sku=SKU, scope=f"{NAME}, {VARIANT}, {setup}", state=state)
    return change(row, document=doc, revision="r3", locator="ô " + sid, excerpt=excerpt)


def request(index, profile, extra):
    mark = MARKS[index]
    stop = record("ST", "Sổ lệnh", "hiệu lực số đo", "ngừng dùng số đo ở cả hai vạch", "",
                  f"Đợt {BATCH}, từ ngày 6 tháng 9, ngừng dùng số đo ở cả hai vạch.")
    records = [stop]
    if profile not in ("permit_missing","both_missing"):
        allowed_mark = MARKS[1-index] if profile=="foreign_mark" else mark
        batch = "Z23" if profile=="foreign_batch" else BATCH
        start = 23 if profile=="future" else 4 if profile=="older_release" else 12
        end = " đến hết ngày 18 tháng 9" if profile=="expired" else ""
        if profile=="last_day":
            end = " đến hết " + DAY
        excerpt = (f"Đợt {batch}, từ ngày {start} tháng 9{end}, cho phép dùng lại số đo đến vạch "
                   f"{allowed_mark} trên {NAME.lower()} {VARIANT}, khi {SETUP}.")
        records.append(record("QP","Văn bản mở lại","quyền dùng lại số đo","cho phép dùng lại ở vạch nêu trong văn bản","",excerpt))
    if profile in ("newer_release","foreign_stop"):
        other_order = (stop["excerpt"].replace("ngày 6", "ngày 10") if profile=="newer_release" else
                       stop["excerpt"].replace(BATCH, "H86").replace("ngày 6", "ngày 18"))
        records.append(change(stop,source_id="ST2",revision="r4",excerpt=other_order))
    if profile not in ("sheet_missing","both_missing"):
        target = 1-index if profile=="sibling_sheet" else index
        config = "tháo lõi khỏi bình" if profile=="wrong_setup" else SETUP
        reading = f"Khi {config}, {METRIC} đến vạch {MARKS[target]} là {AMOUNTS[target]} mL."
        records.append(record("PM","Phiếu đo chia men",METRIC,AMOUNTS[target],"mL",reading,config,
                              "superseded" if profile=="stale_sheet" else "current"))
    records.extend([record("CL","Bảng màu","màu đai","lam nhạt","",COLOR,"cả khi lắp và tháo lõi"),
                    record("WG","Biên bản cân","khối lượng lõi rời","57","g",MASS,"lõi rời đi kèm")])
    question = (f"{NAME} {VARIANT} ({SKU}), tính đến {DAY} của đợt {BATCH}, khi {SETUP}, "
                f"{METRIC} đến vạch {mark} là bao nhiêu?")
    if extra:
        question += " Đai đáy màu gì và lõi rời nặng bao nhiêu?"
    req=common["input_for"](question,records)
    req["case_id"]=f"DEV-RELEASE-{index}-{profile}-{int(extra)}"
    return req


def matrix():
    return product(range(2), PROFILES, (False, True))


class ReleaseTests(unittest.TestCase):
    def verify(self, out, index, profile, extra):
        need_permit, need_sheet = profile in NO_PERMIT, profile in NO_SHEET
        pending = need_permit or need_sheet
        self.assertEqual(out["decision"], ("PARTIAL" if extra else "HOLD") if pending else "ANSWER")
        reply = out["customer_reply"]
        self.assertEqual(COLOR in reply, extra)
        self.assertEqual(MASS in reply, extra)
        self.assertNotIn("trên nhãn",reply)
        self.assertEqual(AMOUNTS[index]+" mL" in reply,not pending)
        self.assertNotIn(AMOUNTS[1-index]+" mL",reply)
        ids={sid for c in out["claims"] for sid in c["source_ids"]}
        self.assertEqual(ids, ({"WG","CL"} if extra else set()) | (set() if pending else {"PM","QP"}))
        action,=out["next_actions"]
        self.assertEqual(action["role"], "catalog_owner" if pending else "sales")
        if not pending:
            self.assertIn("vạch "+MARKS[index],reply)
            return
        for field in ("action","resume_condition"):
            self.assertIn(MARKS[index],action[field])
            self.assertIn(BATCH,action[field])
        task=action["action"]
        self.assertIn(SETUP,task)
        self.assertIn(SKU,task)
        self.assertIn("ST · Sổ lệnh · r3 · ô ST",task)
        self.assertEqual("văn bản cho phép" in task,need_permit)
        self.assertEqual("phiếu đo hiện hành" in task,need_sheet)
        self.assertNotIn("xin phiếu màu",task)

    def test_matrix(self):
        for args in matrix():
            with self.subTest(args=args):
                self.verify(engine.advise(request(*args)),*args)

    def test_sku_and_batch_identifiers_can_collide(self):
        req=request(0,"complete",True)
        req["records"].append(change(req["records"][-1],source_id="OT",sku=BATCH))
        self.verify(engine.advise(req),0,"complete",True)
        for suffix in (" SKU XY-70?", " SKU "+BATCH+"?", " XY-70?"):
            bad=engine.advise(dict(req,question=req["question"] + suffix))
            self.assertEqual(bad["decision"],"HOLD")
            self.assertEqual(bad["next_actions"][0]["role"],"customer")
        for q in (req["question"].replace(SKU,"N48"),req["question"].replace("("+SKU+")","")):
            self.assertFalse(engine.advise(dict(req,question=q))["claims"])

    def test_invalid_or_unbound_dates_never_release(self):
        req=request(0,"complete",True)
        for q in (req["question"].replace(DAY,"ngày 31 tháng 9"),
                  req["question"].replace(f"tính đến {DAY} của đợt {BATCH}, ",""),
                  req["question"].replace(BATCH,"P44")):
            out=engine.advise(dict(req,question=q))
            self.assertFalse(any("PM" in c["source_ids"] for c in out["claims"]))

    def test_newer_or_simultaneous_stop_denies_release(self):
        req=request(1,"complete",True)
        stop=req["records"][0]
        for day in (12,17):
            req["records"][0]=change(stop,excerpt=stop["excerpt"].replace("ngày 6",f"ngày {day}"))
            self.verify(engine.advise(req),1,"older_release",True)

    def test_reference_cannot_grant_rights_from_wrong_scope_or_text(self):
        req=request(0,"complete",True)
        permit=req["records"][1]
        for edit in (dict(state="superseded"),dict(sku="ALT-64"),dict(scope=permit["scope"].replace(SETUP,"tháo lõi khỏi bình")),
                     dict(excerpt=permit["excerpt"].replace(VARIANT,"bản quai thấp")),
                     dict(excerpt=permit["excerpt"].replace("cho phép","chưa cho phép")),
                     dict(excerpt=permit["excerpt"]+" Chưa được báo khách."),
                     dict(raw_value="chưa cho phép")):
            with self.subTest(edit=edit):
                req["records"][1]=change(permit,**edit)
                self.verify(engine.advise(req),0,"permit_missing",True)

    def test_conflicting_measurements_preserve_permit_and_hide_values(self):
        req=request(1,"complete",True)
        source=req["records"][2]
        req["records"].append(change(source,source_id="P2",raw_value="620",excerpt=source["excerpt"].replace("610","620")))
        out=engine.advise(req)
        self.assertEqual(out["decision"],"PARTIAL")
        task,=out["next_actions"]
        self.assertIn("610 mL",task["action"])
        self.assertIn("620 mL",task["action"])
        self.assertNotIn("văn bản cho phép",task["action"])
        self.assertNotIn("610 mL",out["customer_reply"])

    def test_reordering_and_batch_role_not_specific_to_code_shape(self):
        req=request(0,"complete",True)
        out=engine.advise(req)
        self.assertEqual(out,engine.advise(dict(req,records=list(reversed(req["records"])))))
        for token in ("N48","AB912","RC-09"):
            q=req["question"].replace(BATCH,token)
            rows=[change(r,excerpt=r["excerpt"].replace(BATCH,token)) for r in req["records"]]
            self.assertEqual(engine.advise(dict(req,question=q,records=rows))["decision"],"ANSWER")

    def test_window_inclusive_and_future_stop(self):
        req=request(0,"expired",True)
        for day, allowed in ((11,False),(12,True),(18,True),(19,False)):
            q=req["question"].replace(DAY,f"ngày {day} tháng 9")
            self.assertEqual(engine.advise(dict(req,question=q))["decision"],"ANSWER" if allowed else "PARTIAL")
        req=request(1,"complete",True)
        stop=req["records"][0]
        req["records"].append(change(stop,source_id="L4",excerpt=stop["excerpt"].replace("ngày 6","ngày 20")))
        self.verify(engine.advise(req),1,"complete",True)

    def test_volume_without_unique_mark_or_asof_cannot_use_generic_path(self):
        req=request(0,"complete",True)
        for question in (req["question"].replace(" đến vạch tráng", ""),
                         req["question"].replace("đến vạch tráng","đến vạch tráng hoặc vạch tráng sâu"),
                         req["question"].replace("của đợt", "và tính đến ngày 11 tháng 9 của đợt"),
                         req["question"].replace("đợt "+BATCH,"đợt "+BATCH+" hoặc đợt R89")):
            out=engine.advise(dict(req,question=question))
            self.assertFalse(any("PM" in c["source_ids"] for c in out["claims"]))

    def test_batch_id_still_works_as_an_explicit_sku(self):
        req=request(1,"complete",True)
        q=req["question"].replace(SKU,"N48")
        rows=[change(r,sku="N48") for r in req["records"]]
        out=engine.advise(dict(req,question=q,records=rows))
        self.assertEqual(out["decision"],"ANSWER")
        self.assertIn(AMOUNTS[1]+" mL",out["customer_reply"])

    def test_context_order_does_not_change_reading_or_ticket(self):
        for profile in ("complete", "permit_missing"):
            req=request(0,profile,True)
            old=f"tính đến {DAY} của đợt {BATCH}, "
            question=f"Đợt {BATCH}, tính đến {DAY}, " + req["question"].replace(old,"")
            self.assertEqual(engine.advise(req),engine.advise(dict(req,question=question)))

    def test_detached_fields_do_not_inherit_a_missing_permission(self):
        req=request(1,"both_missing",True)
        q=req["question"].replace(f"{METRIC} đến vạch {MARKS[1]} là bao nhiêu? ", "")
        out=engine.advise(dict(req,question=q))
        self.assertEqual(out["decision"],"ANSWER")
        self.assertEqual(out["missing"],[])
        self.assertIn(MASS,out["customer_reply"])

    def test_missing_sheet_and_wrong_scope_cannot_reuse_number_from_release_text(self):
        req=request(1,"sheet_missing",True)
        doc=req["records"][1]
        req["records"][1]=change(doc,excerpt=doc["excerpt"] + " Số dự kiến 910 mL.")
        out=engine.advise(req)
        self.assertNotIn("910",out["customer_reply"])
        self.assertEqual(out["decision"],"PARTIAL")


if __name__ == "__main__":
    unittest.main()
