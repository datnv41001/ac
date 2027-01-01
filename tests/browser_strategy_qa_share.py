"""The commissioned Strategy document reaches the customer only through revisions that independent QA has signed.

Continues browser_strategy_model_return.py. After the run the specialist text sits in the staff bundle and nothing
reaches the customer (sharing is refused). The editor replaces the failing text with the Studio's own suggestions, an
independent reviewer signs every group of that revision, QA approves it, and sharing still waits for the customer
edition. With the customer edition signed and approved, sharing hands the customer one pending review whose digest is
the approved one. The record also names the approved plan revision the document was produced from, so the
customer reads its objective and horizon. The recipient opens it in the browser by keyboard at three viewports,
before and after a reload.
"""
import json
import os
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import account
from app import c3_assets, c3_customer_assets
from browser_strategy_model_return import ROOT, PlanLab, model_facts
from strategy_measurement import drive, output_values
from browser_strategy_provenance import campaign_with_waiting_document, commission_path, production, save, studio
from browser_workspace_journey import setup_approved_plan
from knowledge_fixtures import accepted

GROUPS = {"research", "strategy", "measurement"}


@pytest.mark.skipif(not os.getenv("AMC_LOCAL_MODEL_URL"), reason="needs the pinned local model at AMC_LOCAL_MODEL_URL")
@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_unreviewed_strategy_document_stays_with_staff(api):
    url, model = model_facts()
    owner, author, recipient = [account(api, name) for name in ("MocStudio", "BienTap", "NguoiGiao")]
    base = "/api/tenants/" + owner["tenant"]
    client_row, brand = studio(api, base, owner, author, recipient, "Nội thất Mộc")
    hanoi, hand_made = campaign_with_waiting_document(api, base, owner, author, brand, recipient, "Phòng thu Hà Nội")
    _, same_title = campaign_with_waiting_document(api, base, owner, author, brand, recipient, "Phòng họp Đà Nẵng")
    release = json.loads((ROOT / "catalog" / "research-strategy-v3.json").read_text(encoding="utf-8"))
    accepted(api.put(base + "/operations/budget", headers=owner["headers"], json={"capacity": 2, "ceiling": 100_000, "enabled": True}))
    accepted(api.put(base + "/workforce/registry/" + hanoi["id"], headers=owner["headers"], json={"action": "activate", "workflow": c3_assets.RESEARCH, "skills": release["required"]}))
    active, approval, pending = setup_approved_plan(api, base, owner, recipient, client_row["id"], brand["id"], hanoi)
    folder = Path(os.environ["AMC_STRATEGY_QA_EVIDENCE"]) if os.getenv("AMC_STRATEGY_QA_EVIDENCE") else None
    attempts = []
    lab = PlanLab(api, os.environ["AMC_MIGRATION_DSN"], (owner["tenant"], client_row["id"], brand["id"], hanoi["id"], author["id"]))
    try:
        lab.config = replace(lab.config, model=os.getenv("AMC_WORKFORCE_MODEL", "amc-local"), url=url)
        response = api.post(commission_path(base, hanoi, active), headers=owner["headers"])
        assert response.is_success, response.text()
        queued = response.json()
        lab.runs = [queued["id"]]
        drive(lab, queued["id"], attempts)
    finally:
        lab.close()
        save(folder, "qa-field-order.json", [attempt["field_order"] for attempt in attempts])
    run = next(item for item in production(api, owner, base, hanoi, active)["runs"] if item["id"] == queued["id"])
    assert run["state"] == "awaiting_qa" and run["deliverable_id"], (run["state"], run["last_error"])
    path = base + "/deliverables/" + run["deliverable_id"]
    document = accepted(api.get(path, headers=owner["headers"]))
    view = accepted(api.get(path + "/studio", headers=author["headers"]))
    digest = document["qa_evidence"]["content_digest"]
    body = document["content"]["client_preview"]
    model_values = sorted({value for attempt in attempts for value in output_values(attempt) if isinstance(value, str) and value})

    def customer_sees():
        return accepted(api.get(base + "/reviews", headers=recipient["headers"]))

    # Save first: the state after the run is what the next step, editing and signoff, is planned from.
    save(folder, "after-run.json", {
        "model": model, "run": {key: run[key] for key in ("id", "state", "deliverable_id", "checkpoint_count", "last_error")},
        "plan": {key: active[key] for key in ("id", "revision", "digest", "status", "objective", "target_outcome", "duration_days")},
        "pending_plan": {key: pending[key] for key in ("id", "revision", "status", "duration_days")},
        "document": {"id": document["id"], "title": document["title"], "status": document["status"], "qa_revision": document["qa_revision"],
                     "content_digest": digest, "content_keys": sorted(document["content"]), "body": body},
        "studio": {key: view[key] for key in ("mode", "status", "revision", "workflow", "delivery_version", "groups", "asset_digests", "approvals",
                                              "quality_issues", "strategy_handoff_available")},
        "findings": [{key: row.get(key) for key in ("id", "field", "outcome")} for row in view["findings"]],
        "model_values_in_preview": [value for value in model_values if value in body],
        "attempts": attempts,
    })

    # The specialist text is staff material in a bundle that nobody has signed; no customer edition exists yet.
    assert (view["mode"], view["status"], view["revision"]) == ("saved", "submitted", document["qa_revision"])
    assert set(view["groups"]) == GROUPS and view["approvals"] == {} and view["delivery_version"] is None
    # Before independent QA nothing is shared: the customer's list is empty and sharing is refused.
    assert customer_sees() == []
    terms = {"expected_qa_revision": document["qa_revision"], "expected_content_digest": digest}
    refused = api.post(path + "/share", headers=owner["headers"], json=terms | {"expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()})
    save(folder, "share-before-qa.json", {"http": refused.status_code, "response": refused.json(), **terms})
    assert refused.status_code == 409, refused.text()
    assert customer_sees() == [] and accepted(api.get(base + "/reviews", headers=owner["headers"])) == []
    # The two same-title documents still wait for QA.
    waiting = {name: accepted(api.get(base + "/deliverables/" + doc["id"], headers=owner["headers"]))["status"]
               for name, doc in (("hand_made_same_campaign", hand_made), ("same_title_other_campaign", same_title))}
    assert set(waiting.values()) == {"submitted"}

    # The editor keeps this document but replaces the model's failing text with the Studio's own suggestions
    # for the approved facts, then submits the new revision.
    groups = {group: view["suggestions"][group] for group in GROUPS}
    edited = accepted(api.patch(path + "/studio", headers=author["headers"], json={"expected_revision": view["revision"], "groups": groups}))
    submitted = accepted(api.post(path + "/submit", headers=author["headers"]))
    terms = {"expected_qa_revision": submitted["qa_revision"], "expected_content_digest": submitted["qa_evidence"]["content_digest"]}
    owner_view = accepted(api.get(path + "/studio", headers=owner["headers"]))
    save(folder, "edited.json", {
        "revision_before": view["revision"], "edited": {key: edited[key] for key in ("revision", "status", "approvals", "quality_issues", "groups")},
        "submitted": {key: submitted.get(key) for key in ("id", "status", "qa_revision")}, "terms": terms,
        "asset_digests": owner_view["asset_digests"],
        "findings": [{key: row.get(key) for key in ("field", "outcome", "reason")} for row in owner_view["findings"]],
        "replaced": sorted(f"{group}.{field}" for group in GROUPS for field in groups[group] if groups[group][field] != view["groups"][group][field]),
    })
    assert (edited["revision"], edited["status"], edited["approvals"]) == (view["revision"] + 1, "draft", {}) and not edited["quality_issues"], edited["quality_issues"]
    assert (submitted["status"], submitted["qa_revision"]) == ("submitted", edited["revision"])

    def sign(group, revision, asset_digest, actor=owner):
        return api.post(path + "/studio/approvals", headers=actor["headers"], json={
            "group": group, "expected_revision": revision, "expected_asset_digest": asset_digest,
            "note": "Đối chiếu từng trường với đề xuất của Studio cho dữ kiện đã duyệt.",
        })

    # Signoff is bound to one submitted revision and its asset digests: stale, altered or self-review is refused.
    note = {"group": "research", "expected_revision": edited["revision"], "expected_asset_digest": owner_view["asset_digests"]["research"]}
    refused = {
        "stale_revision": sign("research", view["revision"], view["asset_digests"]["research"]).status_code,
        "other_digest": sign("research", edited["revision"], "0" * 64).status_code,
        "editor_signs": api.post(path + "/studio/approvals", headers=author["headers"], json=note | {"note": "Bi tập không được tự ký bản của mình."}).status_code,
    }
    assert refused["stale_revision"] == refused["other_digest"] == 412 and refused["editor_signs"] in (403, 404), refused
    signed = {}
    for group in sorted(GROUPS):
        signed = accepted(sign(group, edited["revision"], owner_view["asset_digests"][group]))
    save(folder, "signoffs.json", {"refused": refused, "approvals": signed["approvals"]})
    assert set(signed["approvals"]) == GROUPS and {row["actor"] for row in signed["approvals"].values()} == {owner["id"]}

    # QA approval needs every signature and binds the approved revision and digest.
    approved = api.post(path + "/review", headers=owner["headers"], json=terms | {"decision": "approved", "note": "Đã đối chiếu bản sửa với dữ kiện đã duyệt."})
    save(folder, "qa-approval.json", {"http": approved.status_code, "response": approved.json(), **terms})
    assert approved.is_success, approved.text()
    assert approved.json()["status"] == "approved"
    expires = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    stale = api.post(path + "/share", headers=owner["headers"], json={"expires_at": expires, "expected_qa_revision": view["revision"], "expected_content_digest": terms["expected_content_digest"]})
    gate = api.post(path + "/share", headers=owner["headers"], json=terms | {"expires_at": expires})
    save(folder, "share-after-qa.json", {"stale_http": stale.status_code, "http": gate.status_code, "response": gate.json(), **terms})
    assert stale.status_code == 412, stale.text()
    assert gate.status_code == 409 and "customer asset edition" in gate.json()["detail"], gate.text()
    assert customer_sees() == []

    # The customer edition is what may leave the agency: the editor adds the two customer groups and submits again.
    customer_groups = {"client_strategy", "client_measurement"}
    edition = {group: view["suggestions"][group] for group in GROUPS | customer_groups}
    customer = accepted(api.patch(path + "/studio", headers=author["headers"], json={"expected_revision": edited["revision"], "groups": edition, "delivery_version": c3_customer_assets.VERSION}))
    resubmitted = accepted(api.post(path + "/submit", headers=author["headers"]))
    final = {"expected_qa_revision": resubmitted["qa_revision"], "expected_content_digest": resubmitted["qa_evidence"]["content_digest"]}
    owner_view = accepted(api.get(path + "/studio", headers=owner["headers"]))
    save(folder, "customer-edition.json", {
        "revision": customer["revision"], "status": customer["status"], "delivery_version": customer["delivery_version"], "preview": customer["preview"],
        "quality_issues": customer["quality_issues"], "findings": [{key: row.get(key) for key in ("field", "outcome", "reason")} for row in owner_view["findings"]],
        "terms": final,
    })
    assert (customer["revision"], customer["status"], set(customer["groups"])) == (edited["revision"] + 1, "draft", GROUPS | customer_groups)
    assert not customer["quality_issues"] and not customer["approvals"]
    approvals = {}
    for group in sorted(customer["groups"]):
        approvals = accepted(sign(group, final["expected_qa_revision"], owner_view["asset_digests"][group]))["approvals"]
    assert set(approvals) == GROUPS | customer_groups
    approved = api.post(path + "/review", headers=owner["headers"], json=final | {"decision": "approved", "note": "Đã đối chiếu bản cho khách với dữ kiện đã duyệt."})
    assert approved.is_success and approved.json()["status"] == "approved", approved.text()
    shared = api.post(path + "/share", headers=owner["headers"], json=final | {"expires_at": expires})
    save(folder, "shared.json", {"http": shared.status_code, "response": shared.json(), "approvals": approvals, **final})
    assert shared.status_code == 201, shared.text()
    review = shared.json()
    handoff = accepted(api.get(base + "/workforce/runs/" + run["id"] + "/handoff", headers=owner["headers"]))
    save(folder, "handoff.json", {"response": handoff})
    assert (handoff["state"], handoff["sent"]["review_id"], handoff["sent"]["revision"]) == ("with_customer", review["id"], final["expected_qa_revision"])
    assert (review["deliverable_id"], review["digest"], review["title"], review["preview"]) == (
        document["id"], final["expected_content_digest"], customer["preview"]["title"], customer["preview"]["body"])
    # The customer now holds exactly one pending review, carrying the digest QA approved; the hand-made and same-title
    # documents of this tenant are not in it.
    inbox = customer_sees()
    save(folder, "recipient-inbox.json", {"inbox": inbox, "opened": accepted(api.get(base + "/reviews/" + review["id"], headers=recipient["headers"]))})
    assert [(row["id"], row["digest"], row["version"], row["status"]) for row in inbox] == [(review["id"], final["expected_content_digest"], 1, "pending")]
    opened = accepted(api.get(base + "/reviews/" + review["id"], headers=recipient["headers"]))
    assert (opened["digest"], opened["title"], opened["preview"], opened["status"]) == (review["digest"], review["title"], review["preview"], "pending")
    assert len(customer_sees()) == 1 and accepted(api.get(base + "/reviews", headers=owner["headers"]))[0]["id"] == review["id"]
    # The shared review names the approved plan it was produced from, so the customer can see the objective and the
    # horizon of revision 1 and trace the document back to it without staff access.
    plan_block = {"id": active["id"], "revision": active["revision"], "digest": active["digest"], "objective": active["objective"],
                  "target_outcome": active["target_outcome"], "duration_days": active["duration_days"]}
    save(folder, "plan-context.json", {"review": review.get("plan"), "opened": opened.get("plan"), "expected": plan_block})
    assert opened.get("plan") == plan_block and review.get("plan") == plan_block, opened.get("plan")
    # What the customer holds traces back to the run and to the approved plan revision 1, never to the pending revision 2.
    trace = next(item for item in production(api, owner, base, hanoi, active)["runs"] if item["id"] == run["id"])
    commission = trace["commission"]
    assert (trace["deliverable_id"], commission["plan_id"], commission["revision"], commission["duration_days"]) == (document["id"], active["id"], 1, 14)
    assert (pending["revision"], pending["duration_days"], pending["status"]) == (2, 21, "proposed")
    origin = str(api.base_url).rstrip("/")

    # The customer opens the shared document in the browser, by keyboard, and again after a reload. The staff
    # sentences of the same document never appear on the customer's page; the buyer action label and the channel
    # name are shared with the customer edition, so they prove nothing.
    shared_values = {str(value) for group in customer_groups for value in edition[group].values()}
    staff_text = [" ".join(str(value).split()) for group in GROUPS for value in edition[group].values()
                  if str(value) not in shared_values and len(str(value).split()) > 1]
    stages = ("opened", "reloaded")
    reads, proofs, errors = {}, {}, []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        for width in (1440, 820, 390):
            touch = width != 1440
            page = browser.new_page(viewport={"width": width, "height": {1440: 900, 820: 1180, 390: 844}[width]}, is_mobile=width == 390, has_touch=touch,
                                    color_scheme="dark", reduced_motion="reduce")
            page.on("pageerror", lambda error: errors.append(str(error)))
            pane = page.locator("#review-panel")
            item = pane.get_by_role("button", name=review["title"] + " · v1 · Chờ khách duyệt")

            def sign_in():
                form = page.locator("#login-form")
                form.get_by_label("Email").fill(recipient["email"])
                form.get_by_label("Mật khẩu").fill(recipient["password"])
                (form.get_by_role("button").tap() if touch else form.get_by_role("button").click())

            def open_shared(stage):
                expect(page.locator("#workspace")).to_be_visible()
                page.evaluate("location.hash='/reviews'")
                expect(item).to_be_visible()
                item.focus()
                page.keyboard.press("Enter")
                expect(pane.locator("pre")).to_have_text(review["preview"])
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                reads[(width, stage)] = " ".join(pane.inner_text().split())
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme)
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    if folder:
                        (folder / "recipient").mkdir(parents=True, exist_ok=True)
                        page.screenshot(path=str(folder / "recipient" / f"{stage}-{width}-{theme}.png"))
                # The digests sit in a closed disclosure; the keyboard opens it.
                pane.get_by_text("Dấu xác nhận nội dung SHA-256", exact=True).focus()
                page.keyboard.press("Enter")
                proofs[(width, stage)] = " ".join(pane.inner_text().split())

            page.goto(origin + "/?workspace=" + owner["tenant"])
            sign_in()
            open_shared("opened")
            page.reload()
            sign_in()
            open_shared("reloaded")
            page.close()
        browser.close()
    save(folder, "recipient-page.json", {"title": review["title"], "page_errors": errors,
                                         "reads": {f"{width}-{stage}": text for (width, stage), text in reads.items()},
                                         "proofs": {f"{width}-{stage}": text for (width, stage), text in proofs.items()}})
    assert not errors, errors
    assert set(reads) == {(width, stage) for width in (1440, 820, 390) for stage in stages} and set(proofs) == set(reads)
    assert all(text not in read for read in reads.values() for text in staff_text)
    # At every viewport the customer reads which approved plan revision this document belongs to: its objective,
    # its outcome and the horizon of revision 1, never the pending revision 2 with its 21 days.
    for read in reads.values():
        assert active["objective"] in read and "Bản gốc 1 · 14 ngày" in read and active["target_outcome"] in read, read[-400:]
        assert "Bản gốc 2" not in read and "· 21 ngày" not in read, read[-400:]
    # Opened by keyboard, the disclosure shows both digests: the reviewed content and the approved plan.
    for read in proofs.values():
        assert review["digest"] in read and active["digest"] in read, read[-500:]
