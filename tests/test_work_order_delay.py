"""AGY-05 · Project/PMO — «Chia work order theo dependency. Một đầu vào trễ phải cập nhật việc phụ thuộc.» (AD-11, part two).

A work order is the approved plan of a campaign: its work packages are commissioned as work units. Which package feeds which is
the product's fixed map (app/work_order_delay.py), read from the packages' own criteria; it is not a field of the plan, so no plan
digest and no commission fingerprint changes. A late input is recorded with one sandbox command on the active plan; the work that
depends on it is then read with a later effective due day, and a plan that was scheduled backward from its time of use reports
whether it still fits.
"""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from agency_fixtures import account
from app import c3_assets
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted

USAGE = (datetime.now(timezone.utc).date() + timedelta(days=25)).isoformat()  # 19 days of work still fit before the time of use
PACKAGES = ("landing", "seo", "social", "ad", "creative_brief", "calendar")


def _approved(api, owner, customer, scope, **changes):
    """One approved landing-only plan of the first case for the first campaign of the customer."""
    cid = next(iter(scope["campaigns"]))
    campaigns = accepted(api.get("/api/tenants/" + owner["tenant"] + "/campaigns", headers=owner["headers"]))
    brand = next(c["brand_id"] for c in campaigns if c["id"] == cid)
    case = CASES[0] | {"campaign_limits": {"max_duration_days": 19, "max_media_budget_vnd": 987654}}
    snaps, _ = prepare_inputs(api, owner, customer, next(iter(scope["clients"])), brand, cid, case, workflows=(c3_assets.LANDING,))
    root = "/api/tenants/" + owner["tenant"] + "/campaigns/" + cid
    draft = accepted(api.post(root + "/engine/plans", headers=owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 0, "manifest_ids": [snaps[0]["id"]],
        "budget_vnd": 30000, "duration_days": 19, **changes}))
    accepted(api.post(root + "/engine/plans/" + draft["id"] + "/approve", headers=owner["headers"],
                      json={"key": uuid4().hex, "expected_digest": draft["digest"]}))
    return root, draft


def _days(view):
    return {row["package_id"]: (row["due_day"], row["effective_due_day"]) for row in view["work_schedule"]}


def _rows(view):
    return {row["package_id"]: row for row in view["work_schedule"]}


def test_a_late_input_moves_the_work_that_depends_on_it_in_a_plan_scheduled_from_its_time_of_use(api, agency):
    owner, _, ((customer, scope), (other_customer, other_scope)) = agency
    root, plan = _approved(api, owner, customer, scope, usage_date=USAGE)
    sandbox = root + "/sandbox"
    due = {p["id"]: p["due_day"] for p in plan["work_packages"]}
    assert plan["schedule"] == "backward_from_usage" and tuple(due) == PACKAGES
    first = accepted(api.get(sandbox, headers=owner["headers"]))
    assert _days(first) == {k: (due[k], due[k]) for k in due} and first["schedule_fits"] is True
    assert _rows(first)["seo"]["depends_on"] == ["landing"] and _rows(first)["seo"]["delayed_by"] == []

    def send(status=200, *, actor=None, route=None, key=None, **fields):
        answer = api.post((route or root) + "/sandbox/commands", headers=(actor or owner)["headers"], json={
            "kind": "delay_work_order", "request_id": key or uuid4().hex, "plan_id": plan["id"], **fields})
        assert answer.status_code == status, (answer.status_code, answer.text[:400])
        return answer.json()

    late = send(package_id="landing", slip_days=1, reason="Nội dung trang được duyệt trễ một ngày.")
    assert (late["kind"], late["entity"]) == ("delay_work_order", "work_units")
    delay = late["value"]["delay"]
    assert (delay["total_days"], [(h["days"], h["reason"]) for h in delay["history"]]) == (1, [(1, "Nội dung trang được duyệt trễ một ngày.")])
    # the search copy matches the page and the calendar lists every due day: both move, the other assets keep their day
    assert delay["shifted"] == [{"package_id": k, "from": due[k], "to": due[k] + 1} for k in ("seo", "calendar")]
    assert delay["schedule_fits"] is False  # the calendar now passes the time of use
    after = accepted(api.get(sandbox, headers=owner["headers"]))
    assert _days(after) == {**{k: (due[k], due[k] + 1) for k in ("landing", "seo", "calendar")},
                            **{k: (due[k], due[k]) for k in ("social", "ad", "creative_brief")}}
    assert after["schedule_fits"] is False
    # a second late input moves by its own days; a package behind two late inputs takes the larger slip, never their sum
    send(package_id="seo", slip_days=2, reason="Bản tiêu đề SEO trễ hai ngày.")
    rows = _rows(accepted(api.get(sandbox, headers=owner["headers"])))
    assert {k: rows[k]["effective_due_day"] - due[k] for k in rows} == {"landing": 1, "seo": 2, "calendar": 2, "social": 0, "ad": 0, "creative_brief": 0}
    assert rows["calendar"]["delayed_by"] == ["landing", "seo"] and rows["ad"]["delayed_by"] == []
    assert rows["seo"]["depends_on"] == ["landing"] and "seo" in rows["calendar"]["depends_on"]
    # a further late input on the same package adds up and carries the work behind it along
    again = send(package_id="landing", slip_days=2, reason="Duyệt bản sửa trễ thêm hai ngày.")
    assert (again["value"]["delay"]["total_days"], len(again["value"]["delay"]["history"])) == (3, 2)
    assert again["value"]["delay"]["shifted"] == [{"package_id": k, "from": due[k], "to": due[k] + 3} for k in ("seo", "calendar")]
    assert _days(accepted(api.get(sandbox, headers=owner["headers"]))) == {**{k: (due[k], due[k] + 3) for k in ("landing", "seo", "calendar")},
                                                                             **{k: (due[k], due[k]) for k in ("social", "ad", "creative_brief")}}
    # the same request is answered with its first receipt; its key cannot carry another payload
    key = uuid4().hex
    body = dict(package_id="seo", slip_days=1, reason="Bản tiêu đề SEO trễ một ngày.")
    assert send(key=key, **body) == send(key=key, **body)
    send(409, key=key, **(body | {"slip_days": 4}))
    # the campaign belongs to its tenant and its approvers; an unknown package is not found; the day count is typed
    send(404, actor=customer, **body)
    send(404, actor=other_customer, **body)
    send(404, actor=account(api, "AgencyB"), **body)
    send(404, package_id="newsletter", slip_days=1, reason="Không có gói việc nào tên vậy.")
    send(422, package_id="seo", slip_days=0, reason="Số ngày phải lớn hơn không.")
    send(422, package_id="seo", slip_days=1, reason="")
    other_root = "/api/tenants/" + owner["tenant"] + "/campaigns/" + next(iter(other_scope["campaigns"]))
    send(409, route=other_root, **body)  # the plan of another campaign is not addressed through that campaign


def test_a_forward_plan_moves_too_and_a_new_approved_revision_starts_from_the_planned_days(api, agency):
    owner, _, ((customer, scope), (other_customer, other_scope)) = agency
    root, plan = _approved(api, owner, customer, scope)
    sandbox, due = root + "/sandbox", {p["id"]: p["due_day"] for p in plan["work_packages"]}

    def send(status=200, *, plan_id=None, **fields):
        answer = api.post(sandbox + "/commands", headers=owner["headers"], json={
            "kind": "delay_work_order", "request_id": uuid4().hex, "plan_id": plan_id or plan["id"], **fields})
        assert answer.status_code == status, (answer.status_code, answer.text[:400])
        return answer.json()

    view = accepted(api.get(sandbox, headers=owner["headers"]))
    assert _days(view) == {k: (due[k], due[k]) for k in due} and view["schedule_fits"] is None  # no time of use was promised
    # the image brief precedes the calendar that schedules its QA milestone: both move
    send(package_id="creative_brief", slip_days=4, reason="Brief hình ảnh trễ bốn ngày.")
    view = accepted(api.get(sandbox, headers=owner["headers"]))
    assert _days(view) == {**{k: (due[k], due[k] + 4) for k in ("creative_brief", "calendar")},
                            **{k: (due[k], due[k]) for k in ("landing", "seo", "social", "ad")}}
    assert view["schedule_fits"] is None
    # a new approved revision of the same scope commissions the work again: its days are the planned ones again
    ref = accepted(api.get(root + "/engine/planner", headers=owner["headers"]))["active"]["manifests"]["landing"]
    second = accepted(api.post(root + "/engine/plans", headers=owner["headers"], json={
        "key": uuid4().hex, "expected_revision": plan["revision"], "manifest_ids": [ref["id"]], "budget_vnd": 30000, "duration_days": 19}))
    accepted(api.post(root + "/engine/plans/" + second["id"] + "/approve", headers=owner["headers"],
                      json={"key": uuid4().hex, "expected_digest": second["digest"]}))
    newer = accepted(api.get(sandbox, headers=owner["headers"]))
    assert _days(newer) == {k: (due[k], due[k]) for k in due}
    send(409, plan_id=plan["id"], package_id="creative_brief", slip_days=1, reason="Bản đã thay.")
    # the work of the new revision is addressed by its own plan
    fresh = send(plan_id=second["id"], package_id="creative_brief", slip_days=1, reason="Bản mới trễ một ngày.")
    assert (fresh["plan_id"], fresh["value"]["plan_id"]) == (second["id"], second["id"])
    assert _days(accepted(api.get(sandbox, headers=owner["headers"])))["calendar"] == (due["calendar"], due["calendar"] + 1)
    # a revision with another outcome commissions other units: the replaced ones stay in the journal under the plan they
    # belonged to, and a late input of the new plan never lands on them
    third = accepted(api.post(root + "/engine/plans", headers=owner["headers"], json={
        "key": uuid4().hex, "expected_revision": second["revision"], "manifest_ids": [ref["id"]], "budget_vnd": 30000, "duration_days": 19,
        "target_outcome": CASES[0]["kpi"]}))
    accepted(api.post(root + "/engine/plans/" + third["id"] + "/approve", headers=owner["headers"],
                      json={"key": uuid4().hex, "expected_digest": third["digest"]}))
    other = send(plan_id=third["id"], package_id="creative_brief", slip_days=3, reason="Kết quả khác trễ ba ngày.")
    assert other["value"]["plan_id"] == third["id"] and other["entity_id"] != fresh["entity_id"]
    assert (other["value"]["delay"]["total_days"], len(other["value"]["delay"]["history"])) == (3, 1)
    assert _days(accepted(api.get(sandbox, headers=owner["headers"])))["calendar"] == (due["calendar"], due["calendar"] + 3)


def test_the_dependency_map_is_acyclic_and_ends_at_the_calendar():
    from app import work_order_delay
    from app.campaign_planner_pack import PACKAGES

    assert set(work_order_delay.FEEDS) == set(PACKAGES)
    for package in PACKAGES:
        downstream = work_order_delay.dependents(package)
        assert package not in downstream
        assert all(later in PACKAGES and package in work_order_delay.inputs(later) for later in downstream)
    assert work_order_delay.dependents("calendar") == ()
    assert work_order_delay.dependents("landing") == ("seo", "calendar")
    assert work_order_delay.dependents("strategy") == ("social", "ad", "calendar")
    assert work_order_delay.inputs("calendar") == tuple(k for k in PACKAGES if k != "calendar")
