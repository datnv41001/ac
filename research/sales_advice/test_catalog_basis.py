"""Synthetic catalog decision records. All documents, locators and identifiers are DEV."""
from itertools import product
from pathlib import Path
import runpy
import unittest

base = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
engine = base["engine"]
NAME, VARIANT, SKU = "Cốc chia dầu", "bản quai dẹt", "BV-74"
SETUP, OTHER = "gắn vòi ở khe trước", "tháo vòi khỏi cốc"
MARKS, AMOUNTS = ("chiết", "chiết cao"), ("420", "755")
METRIC, BATCH = "dung tích định lượng", "VT-85"
COLOR = "Đai đáy màu xám, chỉ áp dụng cho mép ngoài."
MASS = "Vòi rời nặng 29 g khi khô và đã tháo vòng."
PROFILES = ("ok", "no_grant", "no_reading", "no_evidence", "foreign_mark", "expired",
            "future", "foreign_batch", "older", "wrong_setup", "sibling", "stale", "two_rejected")
PERMIT = {"no_grant","no_evidence","foreign_mark","expired","future","foreign_batch","older","two_rejected"}
SHEET = {"no_reading","no_evidence","wrong_setup","sibling","stale","two_rejected"}

def changed(row, **fields):
    row = dict(row, **fields)
    row["record_sha256"] = base["digest"]({k:v for k,v in row.items() if k != "record_sha256"})
    return row

def row(sid, doc, revision, loc, field, value, unit, excerpt, setup=SETUP, state="current"):
    source = base["row"](sid, field, value, unit, sku=SKU, scope=f"{NAME}, {VARIANT}, {setup}", state=state)
    return changed(source, document=doc, revision=revision, locator=loc, excerpt=excerpt)

def request(index, profile, extra):
    mark = MARKS[index]
    stop = row("LD","Nhật ký dừng","s7","dòng 8","hiệu lực số đo","ngừng dùng số đo ở cả hai vạch","",
               f"Đợt {BATCH}, từ ngày 9 tháng 11, ngừng dùng số đo ở cả hai vạch.")
    records = [stop]
    if profile not in ("no_grant", "no_evidence"):
        batch = "G27" if profile in ("foreign_batch","two_rejected") else BATCH
        target = MARKS[1-index] if profile=="foreign_mark" else mark
        start = {"older":3, "future":24}.get(profile,14)
        end = " đến hết ngày 19 tháng 11" if profile=="expired" else ""
        records.append(row("GC","Giấy cấp lại","g2","mục C7","quyền dùng lại số đo","cho phép dùng lại số đo","",
                           f"Đợt {batch}, từ ngày {start} tháng 11{end}, cho phép dùng lại số đo đến vạch "
                           f"{target} trên {NAME.lower()} {VARIANT}, khi {SETUP}."))
    if profile not in ("no_reading", "no_evidence"):
        j = 1-index if profile=="sibling" else index
        setup = OTHER if profile in ("wrong_setup","two_rejected") else SETUP
        state = "superseded" if profile=="stale" else "current"
        records.append(row("MD","Biên bản chia dầu","m8","trang 4 dòng 2",METRIC,AMOUNTS[j],"mL",
                           f"Khi {setup}, {METRIC} đến vạch {MARKS[j]} là {AMOUNTS[j]} mL.",setup,state))
    records.extend([row("DA","Mẫu đai","b1","ô 4","màu đai","xám","",COLOR,"cả khi gắn và tháo vòi"),
                    row("VO","Phiếu cân","v5","dòng 7","khối lượng vòi rời","29","g", MASS,"vòi rời đi kèm")])
    question = (f"{NAME} {VARIANT} ({SKU}), tính đến ngày 21 tháng 11 của đợt {BATCH}, khi {SETUP}, "
                f"{METRIC} đến vạch {mark} là bao nhiêu?")
    if extra:
        question += " Đai đáy màu gì và vòi rời nặng bao nhiêu?"
    req = base["input_for"](question, records)
    req["case_id"] = f"DEV-BASIS-{index}-{profile}-{int(extra)}"
    return req

def matrix():
    return product(range(2), PROFILES, (False,True))

GRANT_REF = "GC · Giấy cấp lại · g2 · mục C7"
MEAS_REF = "MD · Biên bản chia dầu · m8 · trang 4 dòng 2"
STOP_REF = "LD · Nhật ký dừng · s7 · dòng 8"

class TicketTests(unittest.TestCase):
    def verify(self, out, index, profile, extra):
        permit, sheet = profile in PERMIT, profile in SHEET
        pending = permit or sheet
        self.assertEqual(out["decision"], ("PARTIAL" if extra else "HOLD") if pending else "ANSWER")
        reply = out["customer_reply"]
        self.assertEqual(AMOUNTS[index]+" mL" in reply, not pending)
        self.assertEqual(COLOR in reply, extra)
        self.assertEqual(MASS in reply, extra)
        action, = out["next_actions"]
        self.assertEqual(action["role"], "catalog_owner" if pending else "sales")
        if not pending:
            return
        ticket = action["action"]
        self.assertEqual("văn bản cho phép" in ticket, permit)
        self.assertEqual("phiếu đo hiện hành" in ticket, sheet)
        self.assertIn(STOP_REF,ticket)
        grant_reason = {"foreign_mark":"chỉ cho phép dùng lại ở vạch "+MARKS[1-index],
                        "future":"chỉ có hiệu lực từ ngày 24 tháng 11", "expired":"đã hết hiệu lực sau ngày 19 tháng 11",
                        "foreign_batch":"ghi đợt G27","two_rejected":"ghi đợt G27",
                        "older":"ngày 3 tháng 11"}.get(profile)
        if grant_reason:
            self.assertIn(GRANT_REF + " (" + grant_reason, ticket)
            if profile=="older":
                self.assertIn("trước lệnh ngừng " + STOP_REF + " ngày 9 tháng 11",ticket)
        sheet_reason = {"wrong_setup":"ghi cấu hình "+OTHER,"two_rejected":"ghi cấu hình "+OTHER,
                        "stale":"đã bị thay thế","sibling":"đo đến vạch "+MARKS[1-index]}.get(profile)
        if sheet_reason:
            self.assertIn(MEAS_REF + " (" + sheet_reason, ticket)
            self.assertNotIn(AMOUNTS[index]+" mL",ticket)
            self.assertNotIn(AMOUNTS[1-index]+" mL",ticket)
        if profile in ("no_evidence","no_reading"):
            self.assertNotIn(MEAS_REF,ticket)
        if profile in ("no_evidence","no_grant"):
            self.assertNotIn(GRANT_REF,ticket)

    def test_matrix(self):
        for factors in matrix():
            with self.subTest(factors=factors):
                self.verify(engine.advise(request(*factors)),*factors)

    def test_only_same_identity_and_metric_enter_ticket(self):
        req = request(1,"stale",True)
        r = req["records"][2]
        req["records"].extend([changed(r,source_id="X1",sku="VB-32"),
                               changed(r,source_id="X2",scope=r["scope"].replace(VARIANT,"bản cổ tròn")),
                               changed(r,source_id="X3",field="đường kính"),
                               changed(r,source_id="X4",excerpt="Chưa ghi nhận số đo."),
                               changed(r,source_id="X5",field=METRIC+" đến vạch "+MARKS[0])])
        result = engine.advise(req)
        self.verify(result,1,"stale",True)
        self.assertEqual(result,engine.advise(dict(req,records=list(reversed(req["records"])))))
        for sid in ("X1","X2","X3","X4","X5"):
            self.assertNotIn(sid+" ·",result["next_actions"][0]["action"])
        self.assertNotIn("MD",{sid for c in result["claims"] for sid in c["source_ids"]})

    def test_latest_applicable_stop_and_tie(self):
        req = request(0,"older",True)
        stop, grant = req["records"][:2]
        latest = changed(stop,source_id="LK",document="Lệnh kế tiếp",revision="s8",locator="ô 12",
                         excerpt=stop["excerpt"].replace("ngày 9","ngày 15"))
        req["records"] += [latest, changed(stop,source_id="NG",excerpt=stop["excerpt"].replace(BATCH,"G27").replace("ngày 9","ngày 18"))]
        for day,word in ((3,"trước"),(15,"cùng ngày với")):
            req["records"][1] = changed(grant,excerpt=grant["excerpt"].replace("ngày 3",f"ngày {day}"))
            report = engine.advise(req)
            self.assertIn(f"ngày {day} tháng 11, {word} lệnh ngừng LK · Lệnh kế tiếp · s8 · ô 12 ngày 15 tháng 11",
                          report["next_actions"][0]["action"])
            self.assertEqual(report,engine.advise(dict(req,records=list(reversed(req["records"])))))

if __name__ == "__main__":
    unittest.main()
