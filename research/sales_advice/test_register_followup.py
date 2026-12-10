"""Synthetic paired questions about a glaze dispenser and its authorization register."""
import json
from pathlib import Path
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_register_notice.py")))
engine = parent["engine"]
profiles = ("ready", "one_dispute", "unlocated_section", "backward_bounds", "stopped_lot",
            "lot_and_dispute", "expired_and_dispute", "other_mark", "revoked", "missing_position",
            "separate_unverified", "named_stop", "unknown_and_dispute", "missing_revision",
            "similar_serial", "unverified_reading")
origins = dict(zip(profiles, ("separate", "dispute", "missing_section", "reversed", "batch",
                              "batch", "expired", "wrong_mark", "negated", "untraced",
                              "different_book", "named", "uncertain", "untraced", "negated", "separate"), strict=True))


def fixture(profile, compound):
    text = json.dumps(parent["fixture"](origins[profile], compound), ensure_ascii=False)
    for old, new in (("DW-219","ZY-482"), ("ca pha màu in","bình định lượng men"),
                     ("CM-83","KX-91"), ("618","826"), ("631","835"), ("WH-38","TA-64"),
                     ("18/8","23/5"), ("17/8","22/5"), ("12/8","15/5"), ("5/8","8/5"),
                     ("2/8","3/5"), ("tím nhạt","xanh rêu"), ("36 g","51 g")):
        text = text.replace(old, new)
    data = json.loads(text)
    rows = {r["source_id"]:r for r in data["records"]}
    rows["GW"]["raw_value"] = "51"
    if profile in ("lot_and_dispute","unknown_and_dispute","expired_and_dispute"):
        rows["SK"]["raw_value"] = "0,835"
        rows["SK"]["excerpt"] = rows["SK"]["excerpt"].replace("0,826","0,835")
    if profile=="missing_revision":
        rows["XA"].update(locator="mục 3 dòng 8", revision="chưa rõ")
    if profile=="similar_serial":
        rows["XA"]["excerpt"] = rows["XA"]["excerpt"].replace("không được dùng TA-64.", "không được dùng TA-64-X.")
    if profile=="unverified_reading":
        rows["ML"]["locator"] = "chưa rõ"
    for row in rows.values():
        row["record_sha256"] = engine["canonical_hash"]({k:v for k,v in row.items() if k!="record_sha256"})
    data["case_id"] = f"DEV-GLAZE-{profile}-{compound}"
    return data


class RegisterFollowup(unittest.TestCase):
    def test_remaining_action(self):
        for profile in profiles:
            for compound in (0,1):
                with self.subTest(profile=profile,compound=compound):
                    out = engine["advise"](fixture(profile, compound))
                    ready = profile in {"ready", "similar_serial", "unverified_reading"}
                    self.assertEqual(out["decision"], "ANSWER" if ready else "PARTIAL" if compound else "HOLD")
                    reply = out["customer_reply"]
                    ticket, = out["next_actions"]
                    self.assertEqual("xanh rêu" in reply, bool(compound))
                    self.assertEqual("51 g" in reply, bool(compound))
                    self.assertEqual("826 mL" in reply,ready)
                    if ready:
                        self.assertEqual(ticket["role"],"sales")
                        if profile == "unverified_reading":
                            volume, = (c for c in out["claims"] if c["kind"] == "derived")
                            self.assertTrue({"SK", "UK"}.issubset(volume["source_ids"]))
                            self.assertNotIn("ML", volume["source_ids"])
                            self.assertIn("trang 11, dòng 2", reply)
                            self.assertEqual(out["missing"], [])
                        continue
                    follow = reply.split("Tôi sẽ báo")[-1].lower()
                    self.assertNotIn("và dòng ký đủ căn cứ",follow)
                    if "dispute" in profile:
                        self.assertIn("đối soát",follow)
                        self.assertIn("chốt",follow)
                    if profile=="one_dispute":
                        self.assertNotIn("quyền",follow)
                    if profile in ("stopped_lot","lot_and_dispute"):
                        self.assertIn("ngoại lệ",follow)
                        self.assertIn("23/5",follow)
                        self.assertRegex(ticket["action"],r"quyền.*hiệu lực.*23/5")
                    for field in ("action","resume_condition"):
                        text=ticket[field].lower()
                        if profile=="unlocated_section":
                            self.assertIn("mục chứa dải",text)
                        if profile=="backward_bounds":
                            self.assertIn("hai đầu",text)
                            self.assertIn("bản gốc",text)
                        if profile=="revoked":
                            self.assertIn("ta-64",text)
                            self.assertNotIn("dùng quyền riêng nếu",text)
                        if profile in ("missing_position","missing_revision"):
                            self.assertIn("vị trí" if profile=="missing_position" else "revision",text)
                            self.assertNotIn("tra dải",text)
                            self.assertNotIn("và hiệu lực của",text)
                            self.assertIn("ta-64",follow)
                            self.assertNotIn("và quyền dùng giấy",follow)
                            self.assertNotIn("điều khoản của điều khoản",follow)
                        if profile=="other_mark":
                            self.assertIn("vạch tràn",text)
                        if profile=="expired_and_dispute":
                            self.assertIn("22/5",text)

if __name__ == "__main__":
    if sys.argv[1:]==["--fixtures"]:
        print(json.dumps([fixture(p,c) for p in profiles for c in (0,1)],ensure_ascii=False))
    else:
        unittest.main()
