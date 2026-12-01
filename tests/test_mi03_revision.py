from contextlib import contextmanager
from copy import deepcopy
import json
from types import SimpleNamespace

import pytest
from sqlalchemy import text

from app.business_workspace import Workspace
from app.database import get_db
from app.knowledge_models import KnowledgeSnapshot
from app.main import app
from app.models import User
from app.workforce_models import WorkforceBrief
from mi03_study import DATA, run_case
from scripts import wf03_shadow, wf03_strategy_revision as revision


def archived(key):
    return json.loads((DATA / "first-returns" / (key + ".json")).read_bytes())


@pytest.mark.parametrize("key", ["HO01", "HO02", "HO03", "HO04", "HO07", "HO08", "HO11", "HO12"])
def test_paired_revision_on_same_receipt(key):
    record = archived(key)
    before = record["arms"]["D2"]
    after = revision._revise(before, record["context"], record["card"])
    assert before == archived(key)["arms"]["D2"]
    for field in ("schema", "manifest", "brief_digest", "claims", "measurement", "handoff"):
        assert before[field] == after[field]
    for field in ("measurement_method", "measurable_action"):
        assert before["studio"]["measurement"][field] == after["studio"]["measurement"][field]
    m = after["measurement"]
    hypothesis = after["studio"]["measurement"]["test_hypothesis"]
    assert not m["execution_authorized"] and not after["handoff"]["execution_authorized"]
    assert before["studio"]["measurement"]["test_hypothesis"] != hypothesis
    contract = m["contract"]
    if contract:
        assert contract["business_outcome"] in hypothesis and str(contract["window_days"]) in hypothesis
    else:
        assert "no_approved_primary" in hypothesis and "trên lượt vào trang" not in hypothesis
    analysis = after["analysis"]
    if analysis["status"] == "HOLD":
        assert not analysis["switch"] and "mã yêu cầu" in analysis["otherwise"] and "HOLD" in hypothesis
        return
    term, = [b for b in analysis["basis"] if b["role"] == "supplier_term"]
    for route in analysis["switch"]:
        action = route["editor_action"]
        assert record["context"]["role_note"] in action and record["context"]["cta"] in action
        assert all(q in action for q in term["qualifiers"])
        assert action in after["studio"]["strategy"]["execution"]
    if analysis["method"] == "use_case_vs_fit_test":
        assert "không cần phép thử" not in json.dumps(after, ensure_ascii=False)
        assert "nguồn kỹ thuật mới được duyệt" in analysis["switch"][1]["editor_action"]
        assert "để kết quả trống" in analysis["switch"][0]["editor_action"]
    if analysis["method"] == "comparable_cost_vs_flexibility":
        assert "khác nhau" not in analysis["switch"][1]["observed"] and "theo mùa" in analysis["switch"][1]["observed"]
        assert all("chưa tương đương" in r["editor_action"] and "HOLD" in r["editor_action"] for r in analysis["switch"])
        assert "hủy" in analysis["switch"][1]["editor_action"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_coding_arms_reuse_one_live_scope_and_contract(api, agency):
    # An already known brief exercises the future evaluation protocol, without a fresh holdout.
    item = next(i for i in json.loads((DATA / "known-briefs.json").read_bytes())
                if i["fixture"]["coding_template"] and i["fixture"]["coding_template"]["condition"]["code"] == "scope_limit")
    record = run_case(api, agency, item)
    owner = agency[0]
    with contextmanager(app.dependency_overrides[get_db])() as db:
        snap = db.get(KnowledgeSnapshot, record["context"]["manifest"]["id"])
        path = dict(tenant_id=owner["tenant"], client_id=snap.client_id, brand_id=snap.brand_id)
        ws = Workspace(SimpleNamespace(path_params=path), db.get(User, owner["id"]), db, write=False)
        brief = db.get(WorkforceBrief, snap.brief_id)
        def read(card):
            arms = revision.compare_manifest(ws, snap.id, snap.digest, brief, card,
                                             wf03_shadow.fingerprint(card) if card else None,
                                             record["context"], record["context_digest"])
            return arms["D2.1"]
        wrong_quote = deepcopy(record["card"])
        wrong_quote["observation"]["focus"] = "một sự kiện chưa được ghi nhận"
        db.execute(text("PRAGMA query_only=ON"))
        try:
            a, b, c = (read(card) for card in (record["card"], None, wrong_quote))
        finally:
            db.execute(text("PRAGMA query_only=OFF"))
    assert a == revision._revise(record["arms"]["D2"], record["context"], record["card"])
    assert a["analysis"]["method"] == "comparable_cost_vs_flexibility"
    assert b["analysis"]["reason"] == "missing_observation_coding"
    assert c["analysis"]["reason"] == "unbound_episode_or_qualifier"
    for held in (b, c):
        assert held["analysis"]["status"] == "HOLD" and not held["analysis"]["switch"]
        assert held["manifest"] == a["manifest"] and held["claims"] == a["claims"] and held["measurement"] == a["measurement"]
