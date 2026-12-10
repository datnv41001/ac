"""New synthetic DEV. Compare the business payload with and without a recap."""
from itertools import product
from pathlib import Path
import runpy
import unittest

shared = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
SKU = "GS-72"
SCOPE = "bàn soi gốm, bản mặt mờ"
REMOVED = "sau khi tháo cả bốn chân"
POSE = "mặt bàn đặt nằm ngang"
HEIGHT = "chiều cao toàn bàn"
MEASUREMENT = f"Chiều cao toàn bàn là 276 mm {REMOVED}, {POSE}."
RECAP = {"front":"Vui lòng nhắc lại giúp em cả hai trường vừa hỏi",
         "back":"Nhắc lại hai mục trên giúp tôi nhé",
         "hear":"Cho em nghe lại đúng hai thông tin vừa hỏi"}
BASE = "Với bàn soi gốm bản mặt mờ, mã vách lót là gì và màu viền bàn là gì?"


def source(sid, field, value, excerpt, unit="", *, scope=SCOPE, state="current"):
    row = shared["row"](sid, field, value, unit, sku=SKU, scope=scope, state=state)
    row["excerpt"] = excerpt
    row["record_sha256"] = shared["digest"]({k:v for k,v in row.items() if k != "record_sha256"})
    return row


def fixtures(conflict, measured):
    alternate = "bàn soi gốm, bản mặt bóng"
    rows = [source("U","mã vách lót","ST-13","Mã vách lót là ST-13."),
            source("V","mã vách lót","TX-95","Mã vách lót là TX-95.",scope=SCOPE if conflict else alternate),
            source("K","màu viền bàn","đỏ gạch","Viền bàn màu đỏ gạch, chỉ ở cạnh dài."),
            source("L",HEIGHT,"589","Chiều cao toàn bàn là 589 mm khi lắp đủ chân.","mm"),
            source("S",HEIGHT,"198",f"Chiều cao toàn bàn là 198 mm {REMOVED}, {POSE}.","mm",scope=alternate)]
    if measured:
        rows.append(source("D",HEIGHT,"276",MEASUREMENT,"mm"))
    return rows


def request(style, conflict, mode):
    req = RECAP[style] if style else ""
    height = f"cho biết {HEIGHT} {REMOVED}"
    if mode != "recap":
        req = req + " và " + height if req else height
    question = (f"{BASE} {req} ({SKU})." if req else BASE.replace("?", f" ({SKU})?"))
    return shared["input_for"](question, fixtures(conflict, mode=="measured"))


def matrix():
    return product(RECAP, (False,True), ("recap","measured","missing"))


class QualifiedReadingTests(unittest.TestCase):
    def verify(self, out, conflict, mode):
        missing = mode == "missing"
        self.assertEqual(out["decision"], "PARTIAL" if conflict or missing else "ANSWER")
        ids = [c["source_ids"] for c in out["claims"]]
        self.assertCountEqual(ids, [["K"]] + ([] if conflict else [["U"]]) + ([["D"]] if mode=="measured" else []))
        reply = out["customer_reply"]
        self.assertIn("đỏ gạch, chỉ ở cạnh dài",reply)
        if mode == "measured":
            self.assertIn(MEASUREMENT,reply)
        for wrong in ("589 mm","198 mm","TX-95","làm rõ thông tin"):
            self.assertNotIn(wrong,reply.casefold() if wrong.islower() else reply)
        self.assertEqual(len(out["missing"]),int(conflict)+int(missing))
        actions = out["next_actions"]
        if conflict or missing:
            self.assertEqual([a["role"] for a in actions],["catalog_owner"]*(int(conflict)+int(missing)))
        else:
            self.assertEqual([a["role"] for a in actions],["sales"])
            self.assertIn("Giải thích quy cách",actions[0]["action"])
        if conflict:
            ticket, = [a for a in actions if "phân xử" in a["action"]]
            for term in ("ST-13 [U · Tổng hợp U · v3 · §2]","TX-95 [V · Tổng hợp V · v3 · §2]",SKU,SCOPE):
                self.assertIn(term,ticket["action"])
        if missing:
            ticket, = [a for a in actions if "phân xử" not in a["action"]]
            for term in (SKU,SCOPE,REMOVED,HEIGHT):
                self.assertIn(term,ticket["action"])

    def test_matrix_and_literal_recap_equivalence(self):
        for style, conflict, mode in matrix():
            with self.subTest(style=style,conflict=conflict,mode=mode):
                out = shared["engine"].advise(request(style,conflict,mode))
                self.verify(out,conflict,mode)
                self.assertEqual(out, shared["engine"].advise(request(None,conflict,mode)))

    def test_pose_in_question_matches_the_documented_pose(self):
        for pose, allowed in (("mặt bàn nằm ngang",True), ("mặt bàn dựng đứng",False),
                              ("mặt bàn úp xuống",False)):
            req = request(None,False,"measured")
            req["question"] = req["question"].replace(REMOVED, f"{REMOVED}, {pose}")
            with self.subTest(pose=pose):
                out = shared["engine"].advise(req)
                self.assertEqual(any(c["source_ids"]==["D"] for c in out["claims"]),allowed)
                if not allowed:
                    self.assertIn(pose,out["next_actions"][0]["action"])

    def test_no_join_across_sentences_or_negative_evidence(self):
        for text in (MEASUREMENT.replace("cả bốn","hai"), MEASUREMENT.replace("mặt bàn","mặt chân"),
                     MEASUREMENT.replace("mặt bàn đặt nằm ngang","chưa xác nhận số đo"),
                     MEASUREMENT.rstrip(".") + ", số đo chưa xác minh.",
                     MEASUREMENT.replace("sau khi tháo","trước khi tháo"),
                     f"Chiều cao toàn bàn là 276 mm khi đủ chân. {REMOVED}, {POSE}."):
            with self.subTest(text=text):
                req = request(None,False,"missing")
                req["records"].append(source("D",HEIGHT,"276",text,"mm"))
                self.verify(shared["engine"].advise(req),False,"missing")

    def test_stale_measurement_does_not_ground_a_reply(self):
        req = request(None,False,"missing")
        req["records"].append(source("D",HEIGHT,"276",MEASUREMENT,"mm",state="superseded"))
        self.verify(shared["engine"].advise(req),False,"missing")

    def test_recap_with_commercial_request_keeps_sales_assignment(self):
        req = request("back",True,"recap")
        req["question"] = req["question"].replace(f"({SKU})",f"và báo giá bán ({SKU})")
        out = shared["engine"].advise(req)
        sell, = [a for a in out["next_actions"] if a["role"]=="sales"]
        self.assertIn("giá",sell["action"])
        self.assertEqual(len(out["missing"]),2)

    def test_identity_and_authority_checked_even_for_polite_recap(self):
        req = request("hear",False,"measured")
        for q in (req["question"].replace(SKU,"GS-720"), req["question"].replace(SKU,SKU+" / GS-73")):
            self.assertEqual(shared["engine"].advise(dict(req,question=q))["claims"],[])
        req["policy"]["authority"] = "expired"
        self.assertEqual(shared["engine"].advise(req)["claims"],[])

    def test_prefixed_removal_and_other_orientation_of_measurement(self):
        req = request(None,False,"missing")
        row = source("D",HEIGHT,"276",f"Sau khi tháo cả bốn chân, {POSE}, chiều cao toàn bàn là 276 mm.","mm")
        req["records"].append(row)
        out = shared["engine"].advise(req)
        self.assertIn(row["excerpt"],out["customer_reply"])
        self.assertEqual(out["decision"],"ANSWER")

    def test_same_state_competing_measurements_stay_with_catalog(self):
        req = request(None,False,"measured")
        req["records"].append(source("I",HEIGHT,"278",MEASUREMENT.replace("276","278"),"mm"))
        out = shared["engine"].advise(req)
        self.assertEqual(out["decision"],"PARTIAL")
        self.assertNotIn("276 mm",out["customer_reply"])
        self.assertNotIn("278 mm",out["customer_reply"])
        ticket, = out["next_actions"]
        for detail in ("phân xử", POSE, "276 mm [D · Tổng hợp D · v3 · §2]", "278 mm [I · Tổng hợp I · v3 · §2]"):
            self.assertIn(detail,ticket["action"])

    def test_explicit_orientation_is_not_lost_after_a_comma(self):
        for condition, allowed in (("với mặt bàn nằm ngang",True),("với mặt bàn dựng đứng",False),
                                   ("trừ khi mặt bàn nằm ngang",False),("xoay mặt bàn thẳng đứng",False)):
            req = request(None,False,"measured")
            req["question"] = req["question"].replace(REMOVED, REMOVED+", "+condition)
            with self.subTest(condition=condition):
                out = shared["engine"].advise(req)
                self.assertEqual(any(c["source_ids"]==["D"] for c in out["claims"]),allowed)
                if not allowed:
                    self.assertIn(condition,out["next_actions"][0]["action"])

    def test_comma_and_sequence_keep_substantive_followups(self):
        for joiner in (", ", " rồi ", " sau đó "):
            req = request("hear",True,"measured")
            req["question"] = req["question"].replace(" và cho biết", joiner+"cho biết")
            with self.subTest(joiner=joiner):
                self.verify(shared["engine"].advise(req), True,"measured")

    def test_repeat_different_subject_is_not_a_content_free_recap(self):
        req = request("back",False,"recap")
        req["question"] = req["question"].replace(RECAP["back"], "Đọc lại cho tôi giá bán vừa hỏi")
        out = shared["engine"].advise(req)
        self.assertEqual(out["decision"],"PARTIAL")
        self.assertIn("giá",out["next_actions"][0]["action"])

    def test_pose_before_removal_must_also_match(self):
        req = request(None,False,"measured")
        for position, allowed in (("nằm ngang",True),("dựng đứng",False),("nghiêng",False)):
            q = BASE + f" Cho biết {HEIGHT} khi mặt bàn {position}, {REMOVED} ({SKU})?"
            with self.subTest(position=position):
                out = shared["engine"].advise(dict(req,question=q))
                self.assertEqual(any(c["source_ids"]==["D"] for c in out["claims"]),allowed)
                if not allowed:
                    self.assertIn("mặt bàn "+position,out["next_actions"][0]["action"])


if __name__ == "__main__":
    unittest.main()
