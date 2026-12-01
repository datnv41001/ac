"""Open developmental controls only. Never load the reviewer's held-out cases here."""

from contextlib import contextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app import c3_assets, c3_studio
from app.business_workspace import Workspace
from app.database import get_db
from app.knowledge_models import KnowledgeSnapshot
from app.main import app
from app.models import User
from app.workforce_models import WorkforceBrief
from scripts import wf03_shadow as shadow
from scripts.wf03_decision_candidate import from_locked_archive
from scripts.wf03_shadow_regression import CODING, archived
import campaign_planner_fixtures as planner
from c3_fixtures import withdraw
from knowledge_fixtures import accepted
from test_rs02_contract_alignment import CASES, inputs


@pytest.mark.parametrize("case", CODING)
def test_known_regression(case):
    row = archived(case)
    plan = row["candidate"]
    assert plan["status"] == "RESEARCH_ONLY" and plan["otherwise"] == "HOLD"
    assert plan["basis"][0]["quote"] == row["claims"][1]["wording"]
    assert plan["basis"][1]["quote"] in row["claims"][0]["qualifiers"]
    assert all(h["kind"] == "hypothesis" for h in plan["hypotheses"])
    assert len({branch["editor_action"] for branch in plan["switch"]}) == 2
    if case == "counter":
        assert "switching label formats" in plan["question"]
        assert "compatib" in plan["hypotheses"][1]["text"]
        assert "technical owner" in plan["switch"][1]["editor_action"]
        assert "schedul" not in plan["question"]


@pytest.mark.parametrize("change", ["missing", "stale", "unknown_signal", "wrong_task", "unknown_boundary", "empty_quote",
                                    "wrong_handle", "out_of_source", "bad_qualifier", "self_reference", "malformed"])
def test_counter_fails_closed(change):
    sheet = from_locked_archive("counter")
    card = archived("counter")["developer_coding"]
    if change == "missing":
        card = None
    elif change == "stale":
        card["brief_digest"] = "0" * 64
    elif change == "unknown_signal":
        card["observation"]["code"] = "unconfirmed_request"
    elif change == "wrong_task":
        sheet["scope"]["briefed_action"] = "Submit a delivery-window RFQ"
    elif change == "unknown_boundary":
        card["condition"]["code"] = "decision_owner"
    elif change == "empty_quote":
        card["observation"]["focus"] = " "
    elif change == "wrong_handle":
        card["observation"]["handle"] = "other"
    elif change == "out_of_source":
        card["observation"]["focus"] = "guaranteed to work"
    elif change == "bad_qualifier":
        card["condition"]["qualifier"] = "No limits."
    elif change == "self_reference":
        card["condition"]["handle"] = "S2"
    elif change == "malformed":
        card["observation"] = []
    result = shadow.research(sheet, card, shadow.fingerprint(card))
    assert result["status"] == "HOLD" and not result["hypotheses"] and not result["switch"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_studio_pair_on_scoped_manifest(api, agency, case, monkeypatch):
    # Known developer smoke data. Mint the exact episode and terms through the normal approvals.
    case = deepcopy(case)
    appointment = case["buyer_action"] == "appointment"
    episode = ("Hai phiếu thực hành đề cập việc đổi đầu dò khi sang ca."
               if appointment else "Hai phiếu hỏi giá còn thiếu kích thước ô.")
    if appointment:
        case["qualifier"] = "Chỉ kiểm tương thích với đầu dò được mang đến."
    original = planner.facts
    monkeypatch.setattr(planner, "facts", lambda c: [*original(c), {"wording": episode, "qualifiers": ["Mẫu tổng hợp giới hạn."]}])
    snaps, setup = inputs(api, agency, case)
    snap = snaps[0]
    owner = agency[0]

    def read(card=None, lock=None, expected=snap["digest"], foreign=False):
        with contextmanager(app.dependency_overrides[get_db])() as db:
            saved = db.get(KnowledgeSnapshot, snap["id"])
            path = dict(tenant_id=owner["tenant"], client_id=saved.client_id, brand_id=saved.brand_id)
            if foreign:
                other = agency[2][1][1]
                path.update(client_id=next(iter(other["clients"])), brand_id=next(iter(other["brands"])))
            ws = Workspace(SimpleNamespace(path_params=path), db.get(User, owner["id"]), db, write=False)
            return shadow.compare_manifest(ws, saved.id, expected, db.get(WorkforceBrief, saved.brief_id), card, lock)

    uncoded = read()
    base = uncoded["D0"]
    assert base["studio"] == c3_studio.compose(c3_assets.RESEARCH, snap["projection"])
    assert uncoded["D1"]["analysis"]["status"] == "HOLD"
    obs = next(c for c in base["claims"] if c["wording"] == episode)
    term = next(c for c in base["claims"] if case["qualifier"] in c["qualifiers"])
    card = shadow.study_card({"input": base["manifest"], "brief_digest": base["brief_digest"]}, obs["handle"],
                             "đổi đầu dò" if appointment else "thiếu kích thước ô",
                             "operation_change" if appointment else "missing_input", term["handle"], case["qualifier"],
                             "technical_check" if appointment else "decision_owner")
    lock = shadow.fingerprint(card)
    pair = read(card, lock)
    d0, d1 = pair["D0"], pair["D1"]
    assert d0.keys() == d1.keys() and d0["analysis"].keys() == d1["analysis"].keys()
    assert d0["studio"] == base["studio"]
    assert d1["analysis"]["status"] == "RESEARCH_ONLY" and card["observation"]["focus"] in d1["analysis"]["question"]
    assert d1["claims"] == d0["claims"] and d1["measurement"] == d0["measurement"]
    assert d1["measurement"]["contract"] == snap["projection"].get("measurement_contract")
    assert d1["handoff"] == d0["handoff"] and not d1["handoff"]["execution_authorized"]
    assert d1["studio"]["measurement"] == d0["studio"]["measurement"]
    assert all(row["path"].startswith(("/analysis/", "/studio/research/")) for row in pair["diff"])
    assert read(card, lock) == pair
    straight = shadow.reviewer_views(pair, baseline_on_left=True)
    reverse = shadow.reviewer_views(pair, baseline_on_left=False)
    assert straight["left"] == reverse["right"] and straight["right"] == reverse["left"]
    assert straight["left"].keys() == straight["right"].keys()
    assert all("status" not in v and "diff" not in v for v in straight.values())
    assert read(card, "f"*64)["D1"]["analysis"]["status"] == "HOLD"
    if target := os.environ.get("AMC_MI02_SMOKE_DIR"):
        out = Path(target)
        out.mkdir(exist_ok=True, parents=True)
        (out / (case["id"] + ".json")).write_bytes((json.dumps(pair, ensure_ascii=False, indent=2) + "\n").encode())
    with pytest.raises(HTTPException) as e:
        read(card, lock, foreign=True)
    assert e.value.status_code == 404
    with pytest.raises(HTTPException) as e:
        read(card, lock, expected="0" * 64)
    assert e.value.status_code == 409
    accepted(withdraw(api, owner, setup))
    with pytest.raises(HTTPException) as e:
        read(card, lock)
    assert e.value.status_code == 409
