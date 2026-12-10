"""DEV fixtures for independently readable register handoffs on another product."""
import json
from pathlib import Path
import re
import runpy
import sys
import unittest

parent = runpy.run_path(str(Path(__file__).with_name("test_register_scope.py")))
engine = parent["engine"]
profiles = ("ready", "absent", "pending", "retired", "expired", "dispute",
            "unnamed", "unrelated_archive", "named_archive", "other_reference")
words = {"PG-348": "SR-629", "Bình pha màu sân khấu": "Bình chia men gốm", "bản vòi thấp": "bản miệng dẹt",
         "PT-248": "GT-376", "DE": "KA", "QM": "BC", "CT": "LS", "TC": "FM", "DS": "CY",
         "UV": "HR", "V4": "T7", "mục 3": "trang 8 mục 2", "458": "716", "0,469": "0,723",
         "0,527": "0,609", "tháng 6": "tháng 9", "22 tháng 6": "24 tháng 9", "21 tháng 6": "23 tháng 9",
         "đỏ san hô": "xanh rêu", "42": "53", "rãnh trong": "rãnh trên"}
tokens = re.compile("|".join(map(re.escape, sorted(words, key=len, reverse=True))))


def fixture(profile, wording):
    base = {"unnamed": "pending", "unrelated_archive": "ready", "named_archive": "pending",
            "other_reference": "pending"}.get(profile, profile)
    data = parent["fixture"](base, wording)
    def rename(text):
        return tokens.sub(lambda m: words[m[0]], text)
    records = [{k: rename(v) for k, v in r.items() if k != "record_sha256"} for r in data["records"]]
    by_id = {r["source_id"]: r for r in records}
    if profile == "unnamed":
        by_id["LS"]["excerpt"] = (by_id["LS"]["excerpt"].partition(". ")[0] +
            ". Chờ xác định phiếu đo bổ sung mà biên bản dẫn. Trước khi dùng nhật ký KA, quyền báo số hoặc nguồn thay "
            "cho đợt GT-376, Catalog phải đối chiếu phụ lục và biên bản để xác định phiếu, phạm vi và hiệu lực.")
    if profile == "named_archive":
        by_id["FM"]["state"] = "superseded"
    if profile == "other_reference":
        records.append(dict(by_id["FM"], source_id="FMX", document="Phiếu FMX", raw_unit="kg"))
    if profile == "unrelated_archive":
        records.append(dict(by_id["KA"], source_id="CX", document="Phiếu CX", state="superseded", sku="SR-620"))
    for r in records:
        r["record_sha256"] = engine["canonical_hash"](r)
    return dict(data, records=records, question=rename(data["question"]), case_id=f"DEV-GLAZE-{profile}-{wording}")


class RegisterHandoffTests(unittest.TestCase):
    def test_standalone_fields(self):
        for profile in profiles:
            for wording in range(3):
                with self.subTest(profile=profile, wording=wording):
                    data = fixture(profile, wording)
                    result = engine["advise"](data)
                    self.assertEqual(result, engine["advise"](dict(data, records=list(reversed(data["records"])))))
                    usable = profile in ("ready", "unrelated_archive")
                    self.assertEqual(result["decision"], "ANSWER" if usable else "PARTIAL" if wording else "HOLD")
                    reply = result["customer_reply"]
                    self.assertEqual("716 mL" in reply, usable)
                    self.assertEqual("xanh rêu" in reply, bool(wording))
                    self.assertEqual("53 g" in reply, bool(wording))
                    task, = result["next_actions"]
                    resume = task["resume_condition"]
                    self.assertNotIn("FMX", resume)
                    if profile == "absent":
                        for text in (task["action"], resume):
                            for term in ("bổ sung", "văn bản mở lại", "xác thực", "revision", "vị trí điều khoản",
                                         "24 tháng 9", "CY ngày 5 tháng 9", "KA"):
                                self.assertIn(term, text)
                            self.assertNotIn("văn bản hiện có", text)
                    elif profile in ("pending", "other_reference"):
                        for term in ("FM bản T7", "vị trí", "dòng dung tích đã ký", "0,609 g", "phép so"):
                            self.assertIn(term, resume)
                    elif profile == "named_archive":
                        self.assertIn("bản hiện hành", resume)
                        self.assertIn("FM bản T7", resume)
                    elif profile == "retired":
                        for term in ("KA", "T7", "trang 8 mục 2", "đã bị thay thế", "hiện hành", "BC"):
                            self.assertIn(term, resume)
                        self.assertNotIn("từ phiếu hiện có", resume)
                    elif profile == "unnamed":
                        self.assertNotIn("FM bản T7", resume)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixtures"]:
        print(json.dumps([fixture(p, w) for p in profiles for w in range(3)], ensure_ascii=False))
    else:
        unittest.main()

