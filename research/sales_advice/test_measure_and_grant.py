"""A choice of evidence cannot waive the independent, dated grant."""
import json
from pathlib import Path
import runpy
import sys
import unittest

base = runpy.run_path(str(Path(__file__).with_name("test_one_reading.py")))
engine = base["engine"]
profiles = ("expired", "last_day", "new_grant_only", "primary_only", "replacement_only",
            "primary_and_grant", "replacement_and_grant", "both_and_batch_stop")


def fixture(profile, form):
    raw = json.dumps(base["fixture"]("draft_expired", form), ensure_ascii=False)
    for old, new in (("TP-681", "FR-347"), ("ca định lượng nhũ tương", "ca đong dịch lọc"),
                     ("vạch chia mẻ", "vạch nạp bình"), ("NT-38", "BL-83"), ("743", "684"),
                     ("vàng nhạt", "xanh lam"), ("51 g", "47 g"), ('"51"', '"47"'),
                     ("27/7", "21/10"), ("25/7", "20/10"), ("17/7", "12/10"),
                     ("9/7", "7/10"), ("4/7", "3/10")):
        raw = raw.replace(old, new)
    data = json.loads(raw)
    rows = {r["source_id"]: r for r in data["records"]}
    if profile == "last_day":
        data["question"] = data["question"].replace("21/10", "20/10")
    if profile in {"new_grant_only", "primary_and_grant", "replacement_and_grant", "both_and_batch_stop"}:
        rows["HG"]["excerpt"] = rows["HG"]["excerpt"].replace("đến hết 20/10", "đến hết 22/10")
    if profile in {"primary_only", "primary_and_grant", "both_and_batch_stop"}:
        rows["RP"]["locator"] = "trang 7 dòng 3"
    if profile in {"replacement_only", "replacement_and_grant"}:
        rows["AC"]["excerpt"] = rows["AC"]["excerpt"].replace("chưa ký", "đã ký")
    if profile in {"primary_only", "primary_and_grant", "both_and_batch_stop"}:
        data["records"].remove(rows["AC"])
    if profile == "both_and_batch_stop":
        batch_stop = base["parent"]["parent"]["fixture"]("stopped_lot", form)
        notice = next(r for r in batch_stop["records"] if r["source_id"] == "XA")
        rows["XA"]["excerpt"] = rows["XA"]["excerpt"].split(". ", 1)[0] + ". " + notice["excerpt"].split(". ", 1)[1]
    for old, new in (("RP","BV"), ("RE","DS"), ("HG","LP"), ("AC","VL")):
        rows[old]["source_id"] = new
    rows["RP"]["revision"] = "J6"
    for row in data["records"]:
        row["record_sha256"] = engine["canonical_hash"]({k:v for k,v in row.items() if k!="record_sha256"})
    data["case_id"] = f"DEV-FILTRATE-{profile}-{form}"
    return data


class MeasureAndGrant(unittest.TestCase):
    def test_each_route_needs_both_evidence_and_authority(self):
        for profile in profiles:
            for form in (0, 1):
                with self.subTest(profile=profile, form=form):
                    result = engine["advise"](fixture(profile, form))
                    ready = profile in {"primary_and_grant", "replacement_and_grant"}
                    reply = result["customer_reply"]
                    self.assertEqual(result["decision"], "ANSWER" if ready else "PARTIAL" if form else "HOLD")
                    self.assertEqual("684 mL" in reply, ready)
                    self.assertEqual("xanh lam sau khi tháo màng" in reply, bool(form))
                    self.assertEqual("47 g khi khô" in reply, bool(form))
                    if profile == "expired":
                        self.assertIn("BV J6", reply)
                        self.assertIn("hoặc lấy một dòng dung tích hiện hành đã ký", reply)
                        self.assertIn("BL-83", reply)
                        self.assertIn(". Dù dùng dòng nào, tôi chỉ báo số khi có quyền mới cho vạch nạp bình ngày 21/10, được cấp sau DS ngày 3/10.", reply)
                    if profile in {"last_day", "new_grant_only"}:
                        self.assertNotIn("quyền mới", reply)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, f) for p in profiles for f in (0, 1)], ensure_ascii=False))
    else:
        unittest.main()
