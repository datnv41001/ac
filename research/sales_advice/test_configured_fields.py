"""DEV: tea infuser with a removable filter, alternative capacities and independent facts."""
from itertools import product
from pathlib import Path
import runpy
import unittest

shared = runpy.run_path(str(Path(__file__).with_name("test_advice.py")))
SKU, BASE = "UT-53", "Bình ủ trà, bản thành đôi"
IN = "lắp lõi lọc ở nấc giữa"
OUT = "rút lõi lọc khỏi bình"
BOTH = "cả khi lắp và rút lõi lọc"
FIELD = "dung tích hữu ích"
LEVEL = FIELD + " đến vạch pha"
CONDITION = "rỗng, khô và không có nút chặn"
MASS = "khối lượng thân lõi lọc đi kèm khi " + CONDITION
CASES = ("conflict","equal","stale","other_state","absent","removed")
FORMS = ("base","recap","plus","recap_plus")


def row(sid,field,value,unit,scope,excerpt,state="current",base=BASE):
    r = shared["row"](sid,field,value,unit,sku=SKU,scope=base+", "+scope,state=state)
    r.update(document="Sổ "+sid,revision="r"+sid,locator="ô "+sid,excerpt=excerpt)
    r["record_sha256"] = shared["digest"]({k:v for k,v in r.items() if k!="record_sha256"})
    return r


def volume(sid,value,unit,scope,state="current",base=BASE):
    return row(sid,FIELD,value,unit,scope,f"Khi {scope}, {LEVEL} là {value} {unit}.",state,base)


def request(mode,form):
    mount = OUT if mode=="removed" else IN
    rows = [volume("DA","2,7","L",IN,"superseded" if mode=="absent" else "current"),
            volume("QT","2700" if mode=="equal" else "3150","mL",
                   OUT if mode in ("other_state","absent","removed") else IN,
                   "superseded" if mode=="stale" else "current"),
            row("MB","màu đệm tay cầm","tím nhạt","",BOTH,
                "Đệm tay cầm màu tím nhạt, chỉ áp dụng cho lớp đệm ngoài."),
            row("KL","khối lượng thân lõi lọc","146","g","lõi lọc rời đi kèm",
                f"Thân lõi lọc đi kèm nặng 146 g khi {CONDITION}."),
            volume("KH","8","L",IN,base="Bình ủ trà, bản một lớp")]
    main = f"Với bình ủ trà bản thành đôi, khi {mount}, {LEVEL} là bao nhiêu và đệm tay cầm màu gì"
    tails = {"base":"", "recap":"? Nhắc lại hai thông tin ấy giúp em nhé",
             "plus":"? Cho tôi biết thêm "+MASS, "recap_plus":"? Đọc lại hai mục trên và cho biết thêm "+MASS}
    return shared["input_for"](f"{main}{tails[form]} ({SKU})?",rows)


def matrix():
    return product(CASES,FORMS)


class ConfiguredTests(unittest.TestCase):
    def verify(self,out,mode,form):
        pending = mode in ("conflict","absent")
        self.assertEqual(out["decision"], "PARTIAL" if pending else "ANSWER")
        ids = [sid for claim in out["claims"] for sid in claim["source_ids"]]
        self.assertIn("MB",ids)
        self.assertIn("chỉ áp dụng cho lớp đệm ngoài",out["customer_reply"])
        mass_requested = form in ("plus","recap_plus")
        self.assertEqual("KL" in ids,mass_requested)
        if mass_requested:
            self.assertIn("146 g khi "+CONDITION,out["customer_reply"])
        self.assertNotIn("KH",ids)
        if pending:
            self.assertFalse({"DA","QT"} & set(ids))
            ticket, = out["next_actions"]
            self.assertEqual(ticket["role"],"catalog_owner")
            for detail in (SKU,"bản thành đôi",IN,LEVEL):
                self.assertIn(detail,ticket["action"])
            if mode=="conflict":
                self.assertIn("chưa thống nhất",out["customer_reply"])
                for detail in ("2,7 L [DA · Sổ DA · rDA · ô DA]","3150 mL [QT · Sổ QT · rQT · ô QT]"):
                    self.assertIn(detail,ticket["action"])
                self.assertNotIn("3150",out["customer_reply"])
                self.assertNotIn("2,7",out["customer_reply"])
                self.assertIn("giá trị",ticket["resume_condition"])
            else:
                self.assertIn("đơn vị",ticket["action"])
                self.assertNotIn("phân xử",ticket["action"])
        else:
            self.assertEqual(out["missing"],[])
            if mode=="equal":
                self.assertTrue({"DA","QT"} & set(ids))
            else:
                self.assertIn("QT" if mode=="removed" else "DA",ids)
                self.assertNotIn("DA" if mode=="removed" else "QT",ids)

    def test_controlled_cli_payloads(self):
        for mode,form in matrix():
            with self.subTest(mode=mode,form=form):
                self.verify(shared["engine"].advise(request(mode,form)),mode,form)

    def test_source_order_and_pure_recap(self):
        for mode in CASES:
            req=request(mode,"recap")
            answer=shared["engine"].advise(req)
            self.assertEqual(answer,shared["engine"].advise(request(mode,"base")))
            self.assertEqual(answer,shared["engine"].advise(dict(req,records=list(reversed(req["records"])))))

    def test_missing_scope_or_ambiguous_variant_is_not_implicitly_selected(self):
        req=request("other_state","base")
        for edit in (lambda q:q.replace("bản thành đôi","bản lạ"),
                     lambda q:q.replace("bản thành đôi","bản thành đôi hay bản một lớp")):
            self.assertEqual(shared["engine"].advise(dict(req,question=edit(req["question"])))["claims"],[])
        q=req["question"].replace("khi "+IN+", ","")
        out=shared["engine"].advise(dict(req,question=q))
        self.assertFalse({"DA","QT"} & {s for c in out["claims"] for s in c["source_ids"]})
        self.assertEqual(out["decision"],"PARTIAL")
        self.assertEqual(out["next_actions"][0]["role"],"customer")

    def test_scope_is_not_a_prefix_and_no_other_location_is_substituted(self):
        req=request("other_state","base")
        for mount in (IN+" phụ",IN.replace("giữa","ngoài"), "không "+IN):
            out=shared["engine"].advise(dict(req,question=req["question"].replace(IN,mount)))
            self.assertFalse({"DA","QT"} & {s for c in out["claims"] for s in c["source_ids"]})

    def test_wrong_mass_condition_or_measuring_mark_keeps_independent_claims(self):
        req=request("other_state","plus")
        for original,new,sid in ((CONDITION,"đầy, khô và có nút chặn","KL"),("đến vạch pha","đến miệng bình","DA")):
            out=shared["engine"].advise(dict(req,question=req["question"].replace(original,new)))
            ids={s for c in out["claims"] for s in c["source_ids"]}
            self.assertNotIn(sid,ids)
            self.assertIn("MB",ids)
            self.assertEqual(len(out["next_actions"]),1)
            self.assertEqual(out["next_actions"][0]["role"],"catalog_owner")

    def test_scope_and_excerpt_must_agree_for_a_measure(self):
        req=request("stale","base")
        r=req["records"][0]
        r["excerpt"]=r["excerpt"].replace(IN,OUT)
        r["record_sha256"]=shared["digest"]({k:v for k,v in r.items() if k!="record_sha256"})
        out=shared["engine"].advise(req)
        self.assertEqual(out["decision"],"PARTIAL")
        self.assertEqual([c["source_ids"] for c in out["claims"]],[["MB"]])

    def test_authority_and_digest_are_checked_first(self):
        req=request("equal","plus")
        req["policy"]["authority"]="expired"
        self.assertEqual(shared["engine"].advise(req)["claims"],[])
        req["records"][0]["revision"]="changed"
        with self.assertRaisesRegex(ValueError,"record_digest"):
            shared["engine"].advise(req)

    def test_conditional_color_is_not_shared_without_a_covering_scope(self):
        req=request("other_state","base")
        req["records"][2]=row("MB","màu đệm tay cầm","tím nhạt","",OUT,"Đệm tay cầm màu tím nhạt.")
        out=shared["engine"].advise(req)
        self.assertEqual([c["source_ids"] for c in out["claims"]],[["DA"]])
        self.assertEqual(out["next_actions"][0]["role"],"catalog_owner")
        self.assertIn(IN,out["next_actions"][0]["action"])

    def test_another_component_never_supplies_the_requested_mass(self):
        req=request("other_state","plus")
        req["records"][3]=row("KL","khối lượng thân lõi lọc","146","g","van rời đi kèm",
                               f"Thân lõi lọc đi kèm nặng 146 g khi {CONDITION}.")
        out=shared["engine"].advise(req)
        self.assertEqual(out["decision"],"PARTIAL")
        self.assertNotIn("146",out["customer_reply"])
        self.assertIn(MASS,out["next_actions"][0]["action"].replace(" của "+SKU+" (bình ủ trà, bản thành đôi)",""))

    def test_color_requires_the_value_to_describe_the_requested_component(self):
        req=request("other_state","base")
        for excerpt in ("Thân bình màu tím nhạt.", "Đệm tay cầm không có màu tím nhạt."):
            req["records"][2]=row("MB","màu đệm tay cầm","tím nhạt","",BOTH,excerpt)
            out=shared["engine"].advise(req)
            self.assertEqual([c["source_ids"] for c in out["claims"]],[["DA"]])
            action,=out["next_actions"]
            self.assertEqual(action["role"],"catalog_owner")
            self.assertIn("MB",action["action"])

    def test_measuring_point_must_be_an_actual_field_or_supported_by_the_quote(self):
        req=request("stale","base")
        req["question"]=req["question"].replace(LEVEL,"dung tích bình phụ")
        out=shared["engine"].advise(req)
        self.assertEqual(out["decision"],"PARTIAL")
        self.assertNotIn("2,7",out["customer_reply"])
        self.assertIn("bình phụ",out["next_actions"][0]["action"])

    def test_two_explicit_local_setups_select_their_own_measurement(self):
        req=request("other_state","base")
        req["question"]=(f"Bình ủ trà bản thành đôi ({SKU}), khi {IN}, {LEVEL} là bao nhiêu? "
                         f"Khi {OUT}, {LEVEL} là bao nhiêu?")
        out=shared["engine"].advise(req)
        self.assertEqual(out["decision"],"ANSWER")
        self.assertEqual([c["source_ids"] for c in out["claims"]],[["DA"],["QT"]])

    def test_later_setup_does_not_resolve_an_earlier_unspecified_configuration(self):
        req=request("other_state","base")
        req["question"]=(f"Bình ủ trà bản thành đôi ({SKU}), {LEVEL} là bao nhiêu? "
                         f"Khi {OUT}, đệm tay cầm màu gì?")
        out=shared["engine"].advise(req)
        self.assertEqual(out["decision"],"PARTIAL")
        self.assertEqual([c["source_ids"] for c in out["claims"]],[["MB"]])
        self.assertEqual(out["next_actions"][0]["role"],"customer")

    def test_qualified_reply_does_not_turn_a_limit_into_an_exact_measure(self):
        req=request("stale","plus")
        r=req["records"][0]
        r["excerpt"]=r["excerpt"].replace("là 2,7","tối đa là 2,7")
        r["record_sha256"]=shared["digest"]({k:v for k,v in r.items() if k!="record_sha256"})
        out=shared["engine"].advise(req)
        self.assertEqual(out["decision"],"PARTIAL")
        self.assertNotIn("2,7",out["customer_reply"])
        self.assertEqual(out["next_actions"][0]["role"],"catalog_owner")

    def test_weighing_condition_cannot_bind_a_different_measurement(self):
        req=request("other_state","plus")
        r=req["records"][3]
        r["excerpt"]=r["excerpt"].replace("rỗng, khô","ẩm, đầy")
        r["record_sha256"]=shared["digest"]({k:v for k,v in r.items() if k!="record_sha256"})
        out=shared["engine"].advise(req)
        self.assertEqual(out["decision"],"PARTIAL")
        self.assertNotIn("146",out["customer_reply"])
        self.assertEqual(len(out["next_actions"]),1)


if __name__=="__main__":
    unittest.main()
