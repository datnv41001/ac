"""Local SQLite Studio rehearsal. The existing fixture seeds the completed worker run."""
import json
import os
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone

import pytest

from app import campaign_channels, c3_studio
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from scripts.moc_rfq_review import build
from test_c3_content_gate import approve
from test_channel_editions import sqlite_channel, workforce  # noqa: F401
from test_claim_desk import reader


def prepare_moc_landing(api, workforce, monkeypatch):
    case = next(c for c in CASES if c["sku"] == "MOC-12")
    doc, snap, plan, editor, _, _ = sqlite_channel(api, workforce, monkeypatch, case)
    owner, _, _, base, *_ = workforce
    qa = reader(api, owner, "admin")
    url = doc + "/studio"
    prod = url + "/production"

    def post(actor, path, data):
        return api.post(path, headers=actor["headers"], json=data)

    view = accepted(api.get(url, headers=owner["headers"]))
    edit = json.loads(build()["brief-content-seo.json"])
    groups = c3_studio.compose(snap["workflow"], snap["projection"]) | view["channel_edition"]["groups"]
    groups.update(copy=edit["copy"], seo=edit["seo"])
    saved = accepted(api.patch(url, headers=owner["headers"], json={"expected_revision": view["revision"],
        "groups": groups, "expected_plan_digest": plan["digest"], "delivery_version": campaign_channels.VERSION}))
    submitted = accepted(api.post(doc + "/submit", headers=editor["headers"]))
    report = accepted(api.get(doc + "/content-evidence", headers=qa["headers"]))
    assert report["ready"], [(row["field"], row["text"], row["outcome"]) for row in report["statements"] if row["outcome"] in ("unresolved","needs_correction")]
    for group in groups:
        accepted(post(qa, url + "/approvals", {"group": group, "expected_revision": saved["revision"],
            "expected_asset_digest": saved["asset_digests"][group], "note": "Đã đối chiếu bản tư vấn với phạm vi của brief."}))
    accepted(approve(api, doc, qa, {"expected_qa_revision": saved["revision"],
        "expected_content_digest": submitted["qa_evidence"]["content_digest"]}))
    request = {"kind": "landing", "expected_revision": saved["revision"], "expected_plan_digest": plan["digest"],
               "expected_groups": {k: saved["asset_digests"][k] for k in ("copy","seo")}}
    return doc, plan, qa, request


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_moc_from_editorial_fields_to_inquiry(api, workforce, monkeypatch):  # noqa: F811
    doc, plan, qa, request = prepare_moc_landing(api, workforce, monkeypatch)
    owner, _, _, base, *_ = workforce
    prod = doc + "/studio/production"

    def post(actor, path, data):
        return api.post(path, headers=actor["headers"], json=data)

    old = accepted(post(owner, prod, {**request,"expected_version": 0}))
    args = {**request,"expected_version": 1,"landing_layout": "specification"}
    current = accepted(post(owner, prod, args))
    assert current["id"] == accepted(post(owner, prod, args))["id"]
    assert current["digest"] != old["digest"] and current["version"] == 2
    latest = accepted(api.get(prod, headers=owner["headers"]))[0]
    assert latest["landing_layout"] == "specification" and latest["approval"] is None
    pack = prod + "/" + current["id"]
    accepted(post(qa, pack + "/approve", {"expected_digest": current["digest"], "note": "Kiểm trang báo giá Mộc và biểu mẫu tổng hợp."}))
    visit = accepted(post(owner, pack + "/visits", {"request_id": uuid4().hex}))
    contract = current["master"]["intake_contract"]
    assert [f["id"] for f in contract["fields"]] == ["box_count","destination","need_date"]
    value = accepted(post(owner, pack + "/submissions", {"request_id": uuid4().hex, "visit_id":visit["entity_id"],
        "contract_digest":contract["digest"], "consent":True, "answers":{"box_count":8,"destination":"north","need_date":"2"}}))
    assert value["value"]["intake"]["mapped"] == {"quantity":8,"location":"north","required_date":"2"}
    assert value["value"]["landing_digest"] == current["digest"]
    assert value["value"]["state"] == "qualified" and value["value"]["missing"] == []
    desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
    operator, seller = reader(api, owner, "viewer"), reader(api, owner, "viewer")
    for actor, role in ((operator, "marketing_operator"), (seller, "sales_recipient")):
        accepted(post(owner, desk + "/grants", {"key": uuid4().hex, "subject": actor["id"],
            "role": role, "enabled": True, "expected_revision": 0}))
    assignment = accepted(post(operator, desk + "/marketing_operator/decisions", {"kind":"sales","step":"assign",
        "plan_id":plan["id"], "expected_revision":1, "rfq_id":value["entity_id"], "request_id":uuid4().hex,
        "occurred_at":datetime.now(timezone.utc).isoformat(), "assignee_id":seller["id"]}))
    inbox = accepted(api.get(desk + "/sales_recipient/inbox", headers=seller["headers"]))
    row, = [x["value"] for x in inbox["items"] if x["value"]["id"] == value["entity_id"]]
    assert row["intake"] == value["value"]["intake"] and row["assignee_id"] == seller["id"]
    if path := os.getenv("AMC_MOC_RECEIPT"):
        Path(path).write_text(json.dumps({"scope":"synthetic SQLite; seeded worker completion; fixture QA",
            "sku":plan["sku"],"package":current["id"],"revision":current["version"],"html_sha256":current["files"]["landing.html"]["sha256"],
            "plan_digest":plan["digest"],"contract_digest":contract["digest"],"inquiry":value["entity_id"],
            "kind":value["kind"],"source":value["origin"],"intake":value["value"]["intake"],
            "sales_fixture_state":row["state"], "assignment_receipt":assignment["id"],
            "assigned_to_real_sales":False},ensure_ascii=False,indent=2),encoding="utf-8")
