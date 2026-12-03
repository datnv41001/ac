"""Public synthetic DEV for tracing which stop and which measurement Catalog can use."""
from itertools import product
from pathlib import Path
import runpy
import unittest

common = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
engine = common["engine"]
NAME, VARIANT, ALT_VARIANT = "Bình chiết hương", "bản quai liền", "bản quai gập"
SKU, ALT_SKU = "TH-92", "TH-47"
SETUP = "gắn phễu ở cổ bình"
BATCHES = ("NK-56", "L37")
MARKS, VALUES = ("pha", "pha loãng"), ("346", "722")
METRIC = "dung tích chia hương"
COLOR = "Đai đáy màu nâu mật, chỉ áp dụng cho mép trong."
MASS = "Phễu rời nặng 38 g khi khô và đã tháo vòng."
PROFILES = ("ready", "change_batch", "need_sheet", "change_batch_need_both",
            "other_variant", "other_sku", "both_id_fields", "change_batch_variant",
            "missing", "other_family", "valid_and_unrelated", "no_right")
PAIR = {"ready","change_batch","need_sheet","change_batch_need_both","change_batch_variant"}
SWITCH = {"change_batch","change_batch_need_both","change_batch_variant"}
BAD_VARIANT = {"other_variant","both_id_fields","change_batch_variant"}
BAD_SKU = {"other_sku","both_id_fields"}
NEED_SHEET = BAD_VARIANT | BAD_SKU | {"need_sheet","change_batch_need_both","missing","other_family"}
NEED_AUTH = SWITCH | {"no_right"}

def edit(row, **fields):
    row = dict(row, **fields)
    row["record_sha256"] = common["digest"]({k:v for k,v in row.items() if k != "record_sha256"})
    return row

def record(sid, title, rev, loc, field, value, unit, excerpt, scope=SETUP, **fields):
    row = common["row"](sid,field,value,unit,sku=SKU,scope=f"{NAME}, {VARIANT}, {scope}")
    return edit(row,document=title,revision=rev,locator=loc,excerpt=excerpt,**fields)

def request(index,profile,extra):
    mark = MARKS[index]
    stops = [record(sid,doc,rev,loc,"hiệu lực số đo","ngừng dùng số đo ở cả hai vạch","",
                    f"Đợt {batch}, từ ngày {day} tháng 6, ngừng dùng số đo ở cả hai vạch.")
             for sid,doc,rev,loc,batch,day in (
                 ("SX","Thông báo kho","n6","dòng 11",BATCHES[0],2),
                 ("HY","Lệnh kiểm lô","k2","mục 5",BATCHES[1],4))]
    rows = stops if profile in PAIR else stops[:1]
    if profile!="no_right":
        rows.append(record("CM","Giấy cho dùng","c4","ô C","quyền dùng lại số đo","cho phép dùng lại số đo","",
                           f"Đợt {BATCHES[0]}, từ ngày 8 tháng 6, cho phép dùng lại số đo đến vạch {mark} "
                           f"trên {NAME.lower()} {VARIANT}, khi {SETUP}."))
    if profile not in ("need_sheet","change_batch_need_both","missing"):
        sku = ALT_SKU if profile in BAD_SKU or profile=="other_family" else SKU
        variant = ALT_VARIANT if profile in BAD_VARIANT else VARIANT
        family = "Bình ép mực" if profile=="other_family" else NAME
        value = "938" if profile in BAD_SKU | BAD_VARIANT or profile=="other_family" else VALUES[index]
        sheet = record("MB","Biên bản định lượng","p9","trang 3, ô B","dung tích chia hương",value,"mL",
                       f"Khi {SETUP}, {METRIC} đến vạch {mark} là {value} mL.",sku=sku)
        rows.append(edit(sheet,scope=f"{family}, {variant}, {SETUP}"))
        if profile=="valid_and_unrelated":
            rows.append(edit(sheet,sku=ALT_SKU,source_id="ZZ"))
    rows += [record("MD","Mẫu màu","x3","ô M","màu đai","nâu mật","",COLOR,"cả khi gắn và tháo phễu"),
             record("PK","Sổ cân","w2","ô K","khối lượng phễu rời","38","g",MASS,"phễu rời đi kèm")]
    batch = BATCHES[int(profile in SWITCH)]
    q = (f"{NAME} {VARIANT} ({SKU}), tính đến ngày 13 tháng 6 của đợt {batch}, khi {SETUP}, "
         f"{METRIC} đến vạch {mark} là bao nhiêu?")
    if extra:
        q += " Đai đáy màu gì và phễu rời nặng bao nhiêu?"
    data = common["input_for"](q,rows)
    data["case_id"] = f"DEV-BATCH-{index}-{profile}-{int(extra)}"
    return data

def matrix():
    return product(range(2),PROFILES,(False,True))

STOP_REFS = ("SX · Thông báo kho · n6 · dòng 11","HY · Lệnh kiểm lô · k2 · mục 5")
SHEET_REF = "MB · Biên bản định lượng · p9 · trang 3, ô B"

class TicketTests(unittest.TestCase):
    def verify(self,out,index,profile,extra):
        pending = profile in NEED_SHEET | NEED_AUTH
        self.assertEqual(out["decision"], ("PARTIAL" if extra else "HOLD") if pending else "ANSWER")
        action, = out["next_actions"]
        ticket = action["action"]
        self.assertEqual(action["role"],"catalog_owner" if pending else "sales")
        reply = out["customer_reply"]
        self.assertEqual(VALUES[index]+" mL" in reply,not pending)
        self.assertEqual(COLOR in reply,extra)
        self.assertEqual(MASS in reply,extra)
        self.assertNotIn("938",reply+ticket)
        if pending:
            self.assertEqual("văn bản cho phép" in ticket, profile in NEED_AUTH)
            self.assertEqual("phiếu đo hiện hành" in ticket, profile in NEED_SHEET)
        if profile in PAIR and pending:
            chosen = int(profile in SWITCH)
            self.assertIn(STOP_REFS[chosen]+" (áp dụng cho đợt "+BATCHES[chosen],ticket)
            self.assertIn(STOP_REFS[1-chosen]+" (thuộc đợt "+BATCHES[1-chosen]+", ngoài đợt "+BATCHES[chosen]+")",ticket)
        if profile in BAD_SKU | BAD_VARIANT:
            self.assertIn(SHEET_REF+" (",ticket)
            note=ticket.split(SHEET_REF+" (",1)[1].split(")",1)[0]
            if profile in BAD_SKU:
                self.assertIn(f"ghi SKU {ALT_SKU}, cần SKU {SKU}",note)
            if profile in BAD_VARIANT:
                self.assertIn(f"ghi {ALT_VARIANT}, cần {VARIANT}",note)
            self.assertFalse(any("MB" in c["source_ids"] for c in out["claims"]))
        if profile in ("other_family","missing","need_sheet","change_batch_need_both"):
            self.assertNotIn(SHEET_REF,ticket)

    def test_matrix(self):
        for factors in matrix():
            with self.subTest(factors=factors):
                self.verify(engine.advise(request(*factors)),*factors)

    def test_switch_preserves_record_bytes(self):
        for pair in (("ready","change_batch"),("need_sheet","change_batch_need_both")):
            a,b=(request(0,p,True) for p in pair)
            self.assertEqual(a["records"],b["records"])
            self.assertEqual(a["question"].replace(BATCHES[0],BATCHES[1]),b["question"])

    def test_future_or_unverified_local_stop_never_labelled_applicable(self):
        for old,new in (("ngày 2","ngày 18"),("ngừng dùng","kiểm tra lại")):
            req=request(1,"need_sheet",True)
            source=req["records"][0]
            req["records"][0]=edit(source,excerpt=source["excerpt"].replace(old,new))
            ticket=engine.advise(req)["next_actions"][0]["action"]
            self.assertNotIn(STOP_REFS[0]+" (áp dụng", ticket)

    def test_conflicting_target_sheets_keep_catalog_work_on_target(self):
        req = request(1,"valid_and_unrelated",True)
        measured = next(row for row in req["records"] if row["source_id"]=="MB")
        req["records"].append(edit(measured, source_id="AB",raw_value="725",
                                   excerpt=measured["excerpt"].replace("722","725")))
        result = engine.advise(req)
        self.assertEqual(result["decision"],"PARTIAL")
        ticket = result["next_actions"][0]["action"]
        self.assertIn("722 mL",ticket)
        self.assertIn("725 mL",ticket)
        self.assertNotIn("ZZ ·",ticket)
        self.assertNotIn("722 mL",result["customer_reply"])

    def test_exclude_irrelevant_foreign_measurements(self):
        req=request(1,"other_sku",True)
        sheet=next(r for r in req["records"] if r["source_id"]=="MB")
        for sid,fields in (
            ("X1",{"state":"superseded"}),
            ("X2",{"excerpt":sheet["excerpt"].replace(MARKS[1], MARKS[0])}),
            ("X3",{"raw_value":"990"}),
            ("X4",{"field":"khối lượng phễu rời"}),
            ("X5",{"scope":sheet["scope"].replace(SETUP,"tháo phễu khỏi bình")}),
            ("X6",{"scope":sheet["scope"].replace(NAME,"Bình mẫu khác")}),
            ("X7",{"raw_unit":"g","excerpt":sheet["excerpt"].replace("mL","g")}),
            ("X8",{"excerpt":sheet["excerpt"].replace("938","số cần kiểm"), "raw_value":"số cần kiểm"})):
            req["records"].append(edit(sheet,source_id=sid,**fields))
        a=engine.advise(req)
        self.verify(a,1,"other_sku",True)
        self.assertEqual(a,engine.advise(dict(req,records=req["records"][::-1])))
        for i in range(1,9):
            self.assertNotIn(f"X{i} ·",a["next_actions"][0]["action"])

if __name__ == "__main__":
    unittest.main()
