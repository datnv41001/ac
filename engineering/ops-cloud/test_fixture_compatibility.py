"""SQLite HTTP regression of landing preparation. Only PG queue/publisher seams are substituted."""
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy.orm import Session

import test_storyboard_distribution as distribution
from app import c3_assets, c3_boundaries, registry, video_storyboard
from app.revision_qa import evaluate
from diagnostics import StageStop, check, failure
from fixture import check_destination, renderer_case
from contract import Stop
from app.knowledge_models import KnowledgeSnapshot
from app.knowledge_store import Store
from app.models import Deliverable, User
from app.workforce_models import WorkforceRun
from c3_fixtures import prepared
from c3_task_fixtures import INTENT
from campaign_planner_fixtures import facts
from conftest import client  # noqa: F401
from knowledge_fixtures import revision
from test_claim_desk import reader
from test_video_storyboard import CASES
from test_workforce import workforce  # noqa: F401


def destination(api, workforce, case, monkeypatch):
    owner, buyer, _, base, _, scope, engine, brief = workforce
    qa = reader(api, owner, "admin")
    intent = INTENT | {key: case[key] for key in ("product", "audience", "buyer_action")}
    intent.update(purpose=case["objective"], channel="vertical-social", duration_seconds=18 if case["id"] == "rhythm-class" else 32,
                  rights=video_storyboard.RIGHTS, aspect_ratio="9:16", editorial_style="plain", exclusions=case.get("exclusions", []),
                  acceptance_criteria=["Đối chiếu điều kiện thương mại theo đúng nguồn."])
    evidence = (facts(case | {"moq": "5" if case["id"] == "index-tray" else "1"}) if "amount" in case
                else [{"wording": case["wording"], "qualifiers": [case["qualifier"]]}])
    prep = prepared(api, owner, base, scope.client, scope.brand, scope.campaign, brief["id"], c3_assets.LANDING,
                    case=case | {"facts": evidence, "channel": intent["channel"]})
    guide = revision(api, owner, prep["path"], "video-brand-voice", "guidelines",
                     {"guidance": "Liên kết mỗi cảnh với dữ kiện đã duyệt; dùng câu ngắn."})
    prep["params"]["guidelines"] = guide["id"]
    binding = {"workflow": c3_assets.LANDING, "manifest_digest": "e" * 64}
    def registry_pin(db, brief, workflow):
        if (workflow, brief.campaign_id, brief.tenant_id) == (c3_assets.LANDING, scope.campaign, scope.tenant):
            return binding
    monkeypatch.setattr(registry, "pin", registry_pin)
    post = api.post
    def sqlite_post(path, **kwargs):
        if not path.endswith("/runs/landing"):
            return post(path, **kwargs)
        # Equivalent to the pinned sqlite_channel seed. All downstream approvals use HTTP.
        with Session(engine) as db:
            snap = db.query(KnowledgeSnapshot).filter_by(campaign_id=scope.campaign).one()
            store = Store(db, db.get(User, owner["id"]), scope.tenant, scope.client, scope.brand, write=True)
            doc = Deliverable(tenant_id=scope.tenant, campaign_id=scope.campaign, title=case["product"],
                              content={"client_preview": case["product"]}, created_by=owner["id"])
            db.add(doc)
            db.flush()
            run = WorkforceRun(tenant_id=scope.tenant, client_id=scope.client, brand_id=scope.brand, campaign_id=scope.campaign,
                               brief_id=snap.brief_id, deliverable_id=doc.id, plan=[], budget_microusd=0, state="awaiting_qa",
                               knowledge={"title": case["product"], "registry": binding,
                                          "sources": {}, "c3_projection": captured["projection"],
                                          "c3_manifest": {"id": snap.id, "digest": snap.digest}})
            db.add(run)
            db.flush()
            c3_boundaries.record(store, snap, "queue", "queue:" + run.id, {"run_id": run.id, "manifest_digest": snap.digest})
            evaluate(db, doc, owner["id"])
            rid = run.id
            db.commit()
            return httpx.Response(200, json={"id": rid})
    captured = {}
    capture = distribution.capture
    def record_capture(*args):
        captured.update(capture(*args))
        return captured
    monkeypatch.setattr(distribution, "capture", record_capture)
    monkeypatch.setattr(distribution, "publish_registry", lambda *args: None)
    monkeypatch.setattr(distribution, "policy", lambda *args, **kwargs: httpx.Response(200, json={}))
    monkeypatch.setattr(distribution, "post_output", lambda *args: None)
    monkeypatch.setattr(api, "post", sqlite_post)
    _, landing, plan = distribution.approved_destination(SimpleNamespace(api=api, owner=None), base, owner, buyer, prep,
                                                         {"projection": {"task_intent": intent}}, qa)
    projection = captured["projection"] | {"task_intent": intent}
    boards = [video_storyboard.compose(projection, {"id": "synthetic"}, variant) for variant in ("direct", "audience")]
    return intent, boards, landing, plan, prep["params"]["target"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_original_rhythm_destination_is_rejected(api, workforce, monkeypatch):
    original = next(c for c in CASES if c["id"] == "rhythm-class")
    assert original["buyer_action"] == "choose_session"
    with pytest.raises(AssertionError) as caught:
        destination(api, workforce, original, monkeypatch)
    diagnostic = failure("fixture", caught.value)
    assert (diagnostic["substage"], diagnostic["destination_line"], diagnostic["http_status"]) == ("landing_package", 76, 409)
    assert (diagnostic["file"], diagnostic["line"]) == ("knowledge_fixtures.py", 21)
    assert failure("docker", StageStop(diagnostic)) == diagnostic
    for extra in ({"body": "private"}, {"http_status": "private"}, {"substage": "private"}):
        with pytest.raises(Stop):
            check(diagnostic | extra)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_rfq_requires_approved_selling_unit(api, workforce, monkeypatch):
    case = renderer_case(18).copy()
    del case["amount"]
    with pytest.raises(AssertionError, match="Approve the product selling unit") as caught:
        destination(api, workforce, case, monkeypatch)
    diagnostic = failure("fixture", caught.value)
    assert (diagnostic["substage"], diagnostic["http_status"]) == ("landing_package", 409)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("clip,name", [(18, "rhythm-class"), (32, "index-tray")])
def test_landing(api, workforce, clip, name, monkeypatch):
    case = renderer_case(clip)
    assert case["id"] == name
    intent, boards, landing, plan, scope = destination(api, workforce, case, monkeypatch)
    for board in boards:
        assert board["duration_seconds"] == board["shots"][-1]["end_s"] == clip
        assert board["buyer_action"] == case["buyer_action"]
    with pytest.raises(Stop):
        check_destination(clip, intent, scope | {"campaign_id": "foreign"}, landing, plan)
    check_destination(clip, intent, scope, landing, plan)
    for stale in ({"plan_digest": "0" * 64}, {"manifest": {"id": "another", "digest": "0" * 64}}):
        with pytest.raises(Stop):
            check_destination(clip, intent, scope, landing | stale, plan)
