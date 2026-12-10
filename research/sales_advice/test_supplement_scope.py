"""DEV cases for one scoped Sales follow-up and traceable off-mark exclusions."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

prior = runpy.run_path(str(Path(__file__).with_name("test_supplement_validity.py")))
common = prior["common"]
profiles = {
    "missing": "no_permission", "expired": "expired_permission", "off_mark": "other_mark",
    "off_mark_missing": "other_mark", "off_mark_expired": "other_mark",
    "off_mark_other_lot": "other_mark", "off_mark_unsigned": "other_mark",
    "equivalent": "equivalent", "different": "different", "unidentified": "unidentified",
    "last_day": "ready", "denied": "denied",
}
terms = {
    "TC-593": "KR-617", "Bình chia dầu bảo quản": "Bình chia dầu lau khuôn", "BX-365": "PN-274",
    "MQ": "ZE", "AP": "NV", "LK": "HB", "NZ": "PL", "FY": "GM", "B4": "C7",
    "trang 3 dòng 6": "trang 8 dòng 2", "829": "643", "0,834": "0,651", "xanh rêu": "vàng nhạt",
    "68 g": "72 g", "tháng 11": "tháng 3", "15/11": "15/3", "16/11": "16/3",
}
tokens = re.compile("|".join(map(re.escape, terms)))


def rename(text):
    return tokens.sub(lambda match: terms[match[0]], text)


def fixture(profile, compound):
    req = prior["fixture"](profiles[profile], compound)
    rows = []
    for record in req["records"]:
        row = {k: rename(v) for k, v in record.items() if k != "record_sha256"}
        if row["source_id"] == "HB":
            if profile == "off_mark_missing":
                continue
            if profile == "off_mark_expired":
                row["excerpt"] = row["excerpt"].replace("đến hết ngày 15", "đến hết ngày 14")
        if row["source_id"] == "GM":
            if profile == "off_mark_other_lot":
                row["excerpt"] = row["excerpt"].replace("PN-274", "PN-275")
            elif profile == "off_mark_unsigned":
                row["excerpt"] = "Dự kiến ghi dung tích cho vạch tràn, chưa có dòng ký."
        if row["source_id"] == "CD":
            row["raw_value"] = "72"
        row["record_sha256"] = common["digest"](row)
        rows.append(row)
    return dict(req, case_id=f"DEV-MOULD-{profile}-{int(compound)}", records=rows,
                question=rename(req["question"]))


class SupplementScopeTests(unittest.TestCase):
    def test_exclusion_and_permission_followup(self):
        for profile in profiles:
            for compound in (False, True):
                with self.subTest(profile=profile, compound=compound):
                    req = fixture(profile, compound)
                    out = common["engine"].advise(req)
                    self.assertEqual(out, common["engine"].advise(dict(req, records=req["records"][::-1])))
                    reply = out["customer_reply"]
                    attrs = compound and profile != "denied"
                    ready = profile == "last_day"
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if attrs else "HOLD")
                    for term, expected in (("643 mL", ready), ("vàng nhạt", attrs), ("72 g", attrs)):
                        self.assertEqual(term in reply, expected)
                    self.assertNotIn("0,651", reply)
                    if ready or profile == "denied":
                        continue
                    action, = out["next_actions"]
                    ticket = action["action"]
                    self.assertEqual(action["role"], "catalog_owner")
                    for field in (ticket, action["resume_condition"]):
                        for term in ("ZE", "phiếu đo bổ sung", "15 tháng 3", "PL ngày 8 tháng 3", "NV"):
                            self.assertIn(term, field)
                    if profile in ("missing", "expired", "off_mark_missing", "off_mark_expired"):
                        for term in ("phụ lục", "biên bản"):
                            self.assertEqual(reply.count(term), 1, reply)
                        for term in ("phiếu đo bổ sung", "vạch cấp", "PN-274", "nấc trên", "15 tháng 3", "PL ngày 8 tháng 3"):
                            self.assertIn(term, reply)
                        self.assertIn("thiếu văn bản mở lại" if "missing" in profile else "14 tháng 3", reply)
                    if profile in ("off_mark", "off_mark_missing", "off_mark_expired"):
                        for term in ("GM · Phiếu đo GM · C7 · trang 8 dòng 2", "0,651 L", "vạch tràn", "vạch cấp", "NV", "nguồn thay"):
                            self.assertIn(term, ticket)
                        self.assertNotIn("GM", action["resume_condition"])
                    elif profile.startswith("off_mark"):
                        for term in ("GM · Phiếu đo GM · C7 · trang 8 dòng 2", "0,651 L", "vạch tràn"):
                            self.assertIn(term, ticket)
                        if profile == "off_mark_other_lot":
                            self.assertIn("đợt PN-275, khách hỏi đợt PN-274", ticket)
                        else:
                            self.assertIn("ô số ghi", ticket)
                            self.assertIn("chưa có dòng ký", ticket)
                        self.assertNotIn("GM", action["resume_condition"])
                    if profile == "equivalent":
                        self.assertIn("cùng dung tích", ticket)
                        self.assertNotIn("đối soát", ticket)
                    if profile == "different":
                        self.assertIn("Chỉ đối soát một lần nếu", ticket)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, c) for p in profiles for c in (False, True)], ensure_ascii=False))
    else:
        unittest.main()
