"""DEV controls for a disputed grant origin independently of its clause location."""
from pathlib import Path
import runpy
import unittest

base = runpy.run_path(str(Path(__file__).with_name("test_permit_locator.py")))
advise, edit = base["advise"], base["edit"]
PROFILES = ("both_open", "located", "provenance_clear", "cleared", "explicit_dependence",
            "substitute", "substitute_expired", "substitute_other_mark", "expired",
            "wrong_lot", "after_stop", "policy_missing")


def fixture(profile, compound):
    req = base["fixture"]("linked", compound)
    names = {"Ca rót dầu bóng":"Bình chia dịch hồ", "KV-96":"FH-52", "TB-143":"NG-762",
             "GD":"SR", "NZ":"MX", "KP":"AB", "H4":"P6", "tháng 2":"tháng 5", "18/2":"18/5",
             "657":"492", "vạch định mức":"vạch cấp"}
    def renamed(text):
        for a,b in names.items():
            text = text.replace(a,b)
        return text
    rows = [edit(r, **{k:renamed(v) for k,v in r.items() if isinstance(v,str) and k!="record_sha256"})
            for r in req["records"]]
    permit = next(r for r in rows if r["source_id"]=="MX")
    rows.remove(permit)
    if profile in ("provenance_clear","cleared"):
        permit = edit(permit, document="Quyết định MX")
    if profile in ("located","cleared"):
        permit = edit(permit, locator="trang 5, dòng mở quyền")
    if profile=="explicit_dependence":
        permit = edit(permit, excerpt=permit["excerpt"].split(". Quyết định")[0]+". Quyết định này dựa duy nhất trên AB.")
    if profile=="expired":
        permit = edit(permit, excerpt=permit["excerpt"].replace("25 tháng","17 tháng"))
    if profile=="wrong_lot":
        permit = edit(permit, excerpt=permit["excerpt"].replace("NG-762","NG-760"))
    if profile=="after_stop":
        stop = next(r for r in rows if r["source_id"]=="VD")
        rows[rows.index(stop)] = edit(stop, excerpt=stop["excerpt"].replace("20 tháng","14 tháng"))
    if profile.startswith("substitute"):
        q = permit["excerpt"]
        if profile=="substitute_expired":
            q = q.replace("25 tháng","15 tháng")
        if profile=="substitute_other_mark":
            q = q.replace("vạch cấp","vạch xả")
        rows.append(edit(permit, document="Phiếu LU", source_id="LU", excerpt=q,locator="trang 9, mục LU"))
    if profile=="policy_missing":
        req=dict(req,policy=base["fixture"]("no_policy",compound)["policy"])
    return dict(req,case_id=f"DEV-PASTEFILL-{profile}-{int(compound)}", records=rows+[permit],question=renamed(req["question"]))


class PermitProvenanceTests(unittest.TestCase):
    def test_disclosure_and_scope(self):
        for p in PROFILES:
            for compound in (False, True):
                with self.subTest(p=p, compound=compound):
                    req=fixture(p,compound)
                    ret=advise(req)
                    self.assertEqual(ret,advise(dict(req,records=req["records"][::-1])))
                    reply=ret["customer_reply"]
                    release=p in ("cleared","substitute")
                    self.assertEqual(ret["decision"],"ANSWER" if release else "PARTIAL" if compound and p!="policy_missing" else "HOLD")
                    self.assertEqual("492 mL" in reply,release)
                    self.assertEqual("41 g" in reply,compound and p!="policy_missing")
                    self.assertEqual("xanh lam" in reply,compound and p!="policy_missing")
                    if release:
                        claim,=[c for c in ret["claims"] if c["calculation"]]
                        self.assertEqual(claim["source_ids"],["SR","LU" if p=="substitute" else "MX"])
                        continue
                    self.assertNotRegex(reply,r"\d[.,\d]*\s*(?:mL|L)\b")
                    contested=p in ("both_open","located","substitute_expired","substitute_other_mark")
                    self.assertEqual("hồ sơ thẩm tra" in reply,contested)
                    if contested:
                        job,=ret["next_actions"]
                        self.assertEqual(job["role"],"catalog_owner")
                        for field in (reply,job["action"],job["resume_condition"]):
                            for token in ("MX bản P6","AB","độc lập","18 tháng 5"):
                                self.assertIn(token,field)
                        for field in (job["action"],job["resume_condition"]):
                            for token in ("SR","NG-762","vạch cấp","quyền thay thế","vị trí"):
                                self.assertIn(token,field)
                            if p=="located":
                                self.assertIn("trang 5, dòng mở quyền",field)
                                self.assertNotIn("tìm vị trí",field)
                            else:
                                self.assertIn("tìm vị trí",field)


if __name__ == "__main__":
    unittest.main()
