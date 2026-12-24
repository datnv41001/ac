"""Run 95: add the routes of AD-60 part three to app/influence_execution.py, with their imports and the module docstring.
Every replacement is asserted to match exactly once. Usage: r95_patch_routes.py <repo> <W>"""
from pathlib import Path
import sys

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
path = repo / "app" / "influence_execution.py"
s = path.read_text(encoding="utf-8")


def swap(old, new):
    global s
    assert s.count(old) == 1, (old[:60], s.count(old))
    s = s.replace(old, new)


swap("a draft stands verbatim in the wording the client approved, and the mark «đã kiểm», taken only after a check found the\n"
     "revision that is current within scope. The product sends nothing and pays nothing.\"\"\"\n",
     "a draft stands verbatim in the wording the client approved, and the mark «đã kiểm», taken only after a check found the\n"
     "revision that is current within scope. Part three: the agreement file of a prospect, where each line names the consent\n"
     "form and its digest and a fee with its currency and unit, is approved by the contact of the client by revision and digest,\n"
     "and takes its contract drafted, sent_outside, signed, the last step only after that approval. The product sends nothing,\n"
     "signs nothing and pays nothing.\"\"\"\n")
swap("from .influence_execution_models import InfluenceDraft as Draft\n",
     "from .influence_execution_models import InfluenceAgreement as Agreement\n"
     "from .influence_execution_models import InfluenceAgreementApproval as AgreementApproval\n"
     "from .influence_execution_models import InfluenceAgreementRevision as AgreementRevision\n"
     "from .influence_execution_models import InfluenceDraft as Draft\n")
swap("        raise HTTPException(409, \"The draft changed between the read and this write; read it again\") from None\n"
     "    audit(db, membership, user, \"influence.draft_marked\", brief, draft_id=row.id, revision=body.revision)\n"
     "    result = draft_views(db, [row])[0]\n    db.commit()\n    return result\n",
     "        raise HTTPException(409, \"The draft changed between the read and this write; read it again\") from None\n"
     "    audit(db, membership, user, \"influence.draft_marked\", brief, draft_id=row.id, revision=body.revision)\n"
     "    result = draft_views(db, [row])[0]\n    db.commit()\n    return result\n" + (W / "tmp" / "r95_routes_part3.txt").read_text(encoding="utf-8"))
path.write_text(s, encoding="utf-8", newline="")
print("patched: app/influence_execution.py", len(s.split("\n")), "lines")
