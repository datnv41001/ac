"""Bind a commissioned Strategy run to the approved plan revision, before any worker or model runs.

The approved plan, its brief and its manifest are recorded first. The run is then queued through the
normal "Xếp việc" button on PostgreSQL. No worker is started here, so the file stops where a Strategy
document would first appear: it does not show that such a document was produced.
"""
import json
import os
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import account, create
from app import c3_assets
from browser_c3_content_gate import client  # noqa: F401 -- SQLite arm of the refusal check
from browser_workspace_journey import setup_approved_plan
from campaign_planner_fixtures import CASES
from identity_fixtures import invite_member
from knowledge_fixtures import accepted

ROOT = Path(__file__).resolve().parents[1]
TITLE = "Hướng dẫn chọn tấm"
PLAN = ("id", "campaign_id", "revision", "digest", "status", "objective", "target_outcome", "duration_days", "budget_vnd", "buyer_action", "product_id", "manifests", "approval")


def save(folder, name, value):
    if folder:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def studio(api, base, owner, author, recipient, label):
    """One agency, one client, one brand, an editor and the customer who receives the brief."""
    client_row = create(api, base + "/clients", owner, {"name": label})
    brand = create(api, base + "/brands", owner, {"name": "Mộc", "client_id": client_row["id"]})
    for actor, terms in [(author, {"role": "editor"}), (recipient, {"role": "client_viewer", "client_id": client_row["id"]})]:
        invite_member(api, base, owner["headers"], actor["headers"], email=actor["email"], **terms)
    return client_row, brand


def campaign_with_waiting_document(api, base, owner, author, brand, recipient, name):
    """A hand-made document with the control title waits for QA in this campaign."""
    campaign = create(api, base + "/campaigns", owner, {"brand_id": brand["id"], "name": name, "objective": "Tiếp nhận yêu cầu tư vấn", "brief": "Tư vấn vật liệu cho công trình."})
    doc = create(api, base + "/deliverables", author, {"title": TITLE, "campaign_id": campaign["id"], "content": {"client_preview": "Trao đổi với nhóm tư vấn."}})
    assert api.post(base + "/deliverables/" + doc["id"] + "/submit", headers=author["headers"]).is_success
    return campaign, doc


def commission_path(base, campaign, plan):
    return base + "/campaigns/" + campaign["id"] + "/engine/plans/" + plan["id"] + "/runs/strategy"


def production(api, owner, base, campaign, plan):
    return accepted(api.get(base + "/campaigns/" + campaign["id"] + "/engine/plans/" + plan["id"] + "/production", headers=owner["headers"]))


@pytest.mark.parametrize("api", ["postgres"], indirect=True)
@pytest.mark.parametrize("width", [1440, 390])
def test_commissioned_strategy_run_is_bound_to_the_approved_plan(api, width):
    owner, author, recipient = [account(api, name) for name in ("MocStudio", "BienTap", "NguoiGiao")]
    base = "/api/tenants/" + owner["tenant"]
    client_row, brand = studio(api, base, owner, author, recipient, "Nội thất Mộc")
    hanoi, same_campaign = campaign_with_waiting_document(api, base, owner, author, brand, recipient, "Phòng thu Hà Nội")
    danang, other_campaign = campaign_with_waiting_document(api, base, owner, author, brand, recipient, "Phòng họp Đà Nẵng")
    engine = base + "/campaigns/" + hanoi["id"] + "/engine"
    release = json.loads((ROOT / "catalog" / "research-strategy-v3.json").read_text(encoding="utf-8"))
    pool = accepted(api.put(base + "/operations/budget", headers=owner["headers"], json={"capacity": 2, "ceiling": 100_000, "enabled": True}))
    accepted(api.put(base + "/workforce/registry/" + hanoi["id"], headers=owner["headers"], json={"action": "activate", "workflow": c3_assets.RESEARCH, "skills": release["required"]}))
    published = next(row for row in accepted(api.get(base + "/workforce/registry/" + hanoi["id"], headers=owner["headers"])) if row["workflow"] == c3_assets.RESEARCH)
    active, approval, pending = setup_approved_plan(api, base, owner, recipient, client_row["id"], brand["id"], hanoi)
    ref = active["manifests"]["strategy"]
    case = CASES[0]
    assert (active["revision"], active["duration_days"], active["objective"], active["target_outcome"]) == (1, 14, case["objective"], case["kpi"])
    assert (pending["revision"], pending["duration_days"]) == (2, 21)
    assert ref["workflow"] == c3_assets.RESEARCH
    folder = Path(os.environ["AMC_STRATEGY_PROVENANCE_EVIDENCE"]) / str(width) if os.getenv("AMC_STRATEGY_PROVENANCE_EVIDENCE") else None
    save(folder, "approved-before-commission.json", {
        "case": case["id"],
        "scope": {"tenant_id": owner["tenant"], "client_id": client_row["id"], "brand_id": brand["id"], "campaign_id": hanoi["id"], "campaign_name": hanoi["name"]},
        "approved_plan": {key: active[key] for key in PLAN},
        "brief_id": ref["brief_id"],
        "manifest": ref,
        "approval": {key: approval[key] for key in ("id", "campaign_id", "revision", "digest", "status")},
        "pending_plan": {key: pending[key] for key in ("id", "revision", "digest", "status", "duration_days", "target_outcome")},
        "registry": {"manifest_digest": published["manifest_digest"], "grants": published["grants"]},
        "pool": {key: pool.get(key) for key in ("enabled", "capacity", "ceiling", "period") if key in pool},
        "hand_made_same_campaign": same_campaign["id"],
        "same_title_other_campaign": other_campaign["id"],
    })
    origin = str(api.base_url).rstrip("/")
    reads, errors = {}, []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        page = browser.new_page(viewport={"width": width, "height": 900 if width > 400 else 844},
                                is_mobile=width == 390, has_touch=width == 390, color_scheme="dark", reduced_motion="reduce")
        page.on("pageerror", lambda error: errors.append(str(error)))
        panel = page.locator("#campaign-engine")
        card = panel.locator("section.engine-card").filter(has=page.get_by_role("heading", name="Sản xuất và hàng chờ QA", exact=True))
        queue = card.get_by_role("button", name="Xếp việc Chiến lược", exact=True)

        def activate(locator):
            locator.tap() if width == 390 else locator.click()

        def snapshot(name, target=None):
            if folder:
                folder.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(folder / (name + ".png")))
                if target is not None:
                    # The viewport can cut the card; keep the whole card as its own image.
                    target.scroll_into_view_if_needed()
                    target.screenshot(path=str(folder / (name + "-card.png")))

        page.goto(origin + "/?workspace=" + owner["tenant"] + "#/overview")

        def sign_in():
            form = page.locator("#login-form")
            form.get_by_label("Email").fill(owner["email"])
            form.get_by_label("Mật khẩu").fill(owner["password"])
            activate(form.get_by_role("button"))

        def open_plan(phase):
            expect(page.locator("#engine-select")).to_have_value(hanoi["id"])
            expect(page.locator("#engine-area-plan")).to_be_focused()
            expect(page.locator("#engine-status")).to_have_text("Đã cập nhật dữ liệu sandbox.")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            row = page.locator("#engine-area-plan > .engine-row")
            days = page.locator("#engine-area-plan .engine-facts dt").filter(has_text="Thời hạn").locator("xpath=following-sibling::dd[1]")
            expect(page.locator("#engine-area-overview .metric").filter(has_text="Kế hoạch được duyệt").locator("strong")).to_have_text(f"v{active['revision']}")
            expect(row.locator("strong")).to_have_text(active["objective"])
            expect(row.locator("small")).to_have_text(active["target_outcome"])
            expect(days).to_have_text(f"{active['duration_days']} ngày")
            reads[phase] = {"revision": f"v{active['revision']}", "objective": row.locator("strong").inner_text(),
                            "target_outcome": row.locator("small").inner_text(), "duration": days.inner_text(),
                            "campaign_id": page.locator("#engine-select").input_value()}

        sign_in()
        expect(page.locator("#workspace")).to_be_visible()
        if width == 390:
            activate(page.locator("#menu-toggle"))
        activate(page.locator('.sidebar [data-route="campaigns"]'))
        expect(page.locator("body")).to_have_attribute("data-screen", "campaigns")
        if width == 390:
            expect(page.locator("#menu-toggle")).to_have_attribute("aria-expanded", "false")
        activate(page.get_by_role("link", name=hanoi["name"], exact=True))
        expect(page.locator("#command-campaign")).to_have_value(hanoi["id"])
        activate(page.locator("#command-plan-link"))
        open_plan("opened")
        expect(card).to_have_count(1)
        expect(queue).to_be_visible()
        expect(card.get_by_role("link", name="Mở hàng chờ duyệt")).to_have_count(0)
        queue.scroll_into_view_if_needed()
        snapshot("production-before-queue", card)
        with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith(f"/plans/{active['id']}/runs/strategy")) as response:
            activate(queue)
        assert response.value.ok, response.value.text()
        queued = response.value.json()
        queue_http = response.value.status  # Read before the browser session closes its event loop.
        expect(queue).to_have_count(0)
        row = card.locator(".engine-row").filter(has_text=queued["id"][:8])
        expect(row).to_have_count(1)
        expect(row.locator("strong")).to_have_text("Chiến lược")
        expect(row.locator("small")).to_have_text(f"Brief {ref['brief_id'][:8]} · Lượt {queued['id'][:8]} · 0 checkpoint")
        expect(row.locator(".state-chip")).to_have_text("Đã xếp hàng")
        expect(panel.locator(".engine-kpis .metric").filter(has_text="Lượt Workforce").locator("strong")).to_have_text("1")
        # A queued run has produced nothing: no asset in this card opens the QA queue.
        expect(card.get_by_role("link", name="Mở hàng chờ duyệt")).to_have_count(0)
        snapshot("production-queued", card)
        page.reload()
        sign_in()
        open_plan("reloaded")
        expect(card.locator(".engine-row").filter(has_text=queued["id"][:8]).locator(".state-chip")).to_have_text("Đã xếp hàng")
        expect(queue).to_have_count(0)
        expect(card.get_by_role("link", name="Mở hàng chờ duyệt")).to_have_count(0)
        snapshot("production-queued-reloaded", card)
        browser.close()

    state = production(api, owner, base, hanoi, active)
    run = next(item for item in state["runs"] if item["kind"] == "strategy")
    commission = run["commission"]
    assert (run["id"], run["state"], run["deliverable_id"], run["checkpoint_count"]) == (queued["id"], "queued", None, 0)
    assert run["queue_receipt"]
    assert (commission["plan_id"], commission["revision"], commission["plan_digest"]) == (active["id"], active["revision"], active["digest"])
    assert (commission["manifest_id"], commission["manifest_digest"], commission["target_outcome"], commission["duration_days"]) == (ref["id"], ref["digest"], case["kpi"], 14)
    assert run["manifest"] == ref
    assert (run["registry"]["workflow"], run["registry"]["manifest_digest"]) == (c3_assets.RESEARCH, published["manifest_digest"])
    # A repeated request returns the same run, so a lost acknowledgement cannot commission twice.
    again = accepted(api.post(commission_path(base, hanoi, active), headers=owner["headers"]))
    assert (again["id"], again["state"]) == (run["id"], "queued")
    # No document is attributable to this plan yet, and hand-made documents never become so.
    assert [item["deliverable_id"] for item in state["assets"] if item.get("deliverable_id")] == []
    assert {item["kind"] for item in state["assets"]} <= {"ad", "creative_brief", "social", "calendar"}
    # The pending revision and the same-title documents do not move.
    planner = accepted(api.get(engine + "/planner", headers=owner["headers"]))
    refused = api.post(commission_path(base, hanoi, pending), headers=owner["headers"])
    assert refused.status_code == 409, refused.text()
    assert (planner["active"]["id"], planner["active"]["digest"]) == (active["id"], active["digest"])
    assert (planner["proposed"]["id"], planner["proposed"]["revision"], planner["proposed"]["duration_days"]) == (pending["id"], 2, 21)
    waiting = {name: accepted(api.get(base + "/deliverables/" + doc["id"], headers=owner["headers"]))["status"]
               for name, doc in (("hand_made_same_campaign", same_campaign), ("same_title_other_campaign", other_campaign))}
    assert set(waiting.values()) == {"submitted"}
    assert not errors, errors
    save(folder, "receipt.json", {
        "width": width, "input": "touch" if width == 390 else "mouse",
        "case": case["id"], "scope": {"tenant_id": owner["tenant"], "campaign_id": hanoi["id"], "campaign_name": hanoi["name"]},
        "approved_plan": {key: active[key] for key in ("id", "campaign_id", "revision", "digest", "status")},
        "objective": active["objective"], "target_outcome": active["target_outcome"], "duration_days": active["duration_days"],
        "brief_id": ref["brief_id"], "manifest": ref,
        "queue_http": queue_http, "queue_response": queued,
        "run": {key: run[key] for key in ("id", "state", "deliverable_id", "checkpoint_count", "budget_microusd", "reserved_microusd", "last_error", "journal")},
        "queue_receipt": run["queue_receipt"], "commission": commission,
        "registry": {"workflow": run["registry"]["workflow"], "manifest_digest": run["registry"]["manifest_digest"], "skills": run["registry"].get("skills")},
        "assets_without_document": sorted(item["kind"] for item in state["assets"]),
        "repeat_request": again, "pending_revision_refused_http": refused.status_code, "waiting_documents": waiting,
        "plan_reads": reads, "page_errors": errors,
        "stop": {"stage": "run queued", "worker_started": False, "model_calls": 0,
                 "missing_link": "deliverable_id stays empty until a pool worker executes director@4, research@4 and strategy@4 against the local model"},
    })


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_sqlite_refuses_to_commission_a_registry_run(api):  # noqa: F811
    owner, author, recipient = [account(api, name) for name in ("MocStudio", "BienTap", "NguoiGiao")]
    base = "/api/tenants/" + owner["tenant"]
    client_row, brand = studio(api, base, owner, author, recipient, "Nội thất Mộc")
    hanoi, _ = campaign_with_waiting_document(api, base, owner, author, brand, recipient, "Phòng thu Hà Nội")
    active, _, _ = setup_approved_plan(api, base, owner, recipient, client_row["id"], brand["id"], hanoi)
    refused = api.post(commission_path(base, hanoi, active), headers=owner["headers"])
    assert (refused.status_code, refused.json()["detail"]) == (409, "Dynamic planning requires the PostgreSQL worker pool")
    assert production(api, owner, base, hanoi, active)["runs"] == []
