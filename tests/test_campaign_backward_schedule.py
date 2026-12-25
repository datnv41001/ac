"""MKT-06 · Integrated Campaign — «Lập lịch ngược từ thời điểm dùng. Thiếu nguồn hoặc owner thì dừng.» (AD-11, part one).

A plan proposal may name the time of use. The plan is then scheduled backward from it: the last package lands the day before
that time and every other package keeps its lead time before the last one. Too little time, a package without an owner or an
input whose source was withdrawn each stop the proposal before anything is stored.
"""
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from agency_fixtures import account
from fastapi import HTTPException

from app import c3_assets
from c3_fixtures import withdraw
from campaign_planner_fixtures import CASES, prepare_inputs
from app.knowledge_store import aware, parse_time
from knowledge_fixtures import accepted

SHORT = "Không đủ thời gian trước thời điểm dùng"
OWNER = "Thiếu người phụ trách"
# forward due days of a 28-day plan: day 10 for a one-weight package, day 19 for two, day 28 for the calendar
FORWARD_28 = {"landing": 19, "seo": 19, "social": 19, "ad": 19, "creative_brief": 19, "calendar": 28}


def _inputs(api, owner, customer, scope):
    cid = next(iter(scope["campaigns"]))
    campaigns = accepted(api.get("/api/tenants/" + owner["tenant"] + "/campaigns", headers=owner["headers"]))
    brand = next(c["brand_id"] for c in campaigns if c["id"] == cid)
    snaps, setup = prepare_inputs(api, owner, customer, next(iter(scope["clients"])), brand, cid, CASES[0], workflows=(c3_assets.LANDING,))
    return "/api/tenants/" + owner["tenant"] + "/campaigns/" + cid + "/engine", snaps[0], setup


def test_a_plan_is_scheduled_backward_from_its_time_of_use_and_stops_when_time_is_short(api, agency):
    owner, _, ((customer, scope), (other, _)) = agency
    path, snap, _ = _inputs(api, owner, customer, scope)
    today = datetime.now(timezone.utc).date()
    draft = {"expected_revision": 0, "manifest_ids": [snap["id"]], "budget_vnd": 30000, "duration_days": 28}

    def propose(changes):
        return api.post(path + "/plans", headers=owner["headers"], json={"key": uuid4().hex, **draft, **changes})

    def revisions():
        return accepted(api.get(path + "/planner", headers=owner["headers"]))["revisions"]

    # too close: the proposal stops and nothing is stored
    soon = (today + timedelta(days=20)).isoformat()
    refused = propose({"usage_date": soon})
    assert refused.status_code == 409 and SHORT in refused.text and "28 ngày" in refused.text
    assert revisions() == []
    # a date that does not exist is refused before any plan is composed
    impossible = propose({"usage_date": "2026-02-30"})
    assert impossible.status_code == 422 and revisions() == []
    # the time of use belongs to the campaign's tenant: another tenant cannot propose for it
    assert api.post(path + "/plans", headers=account(api, "AgencyB")["headers"],
                    json={"key": uuid4().hex, **draft, "usage_date": (today + timedelta(days=40)).isoformat()}).status_code == 404
    # forty days ahead: the calendar package lands the day before the time of use, the others keep their lead before it
    usage = today + timedelta(days=40)
    plan = accepted(propose({"usage_date": usage.isoformat()}))
    assert plan["usage_date"] == usage.isoformat() and plan["schedule"] == "backward_from_usage"
    lead = (usage - date.fromisoformat(plan["scheduled_from"])).days
    assert lead in (39, 40, 41)  # the app reads its own clock; the two clocks may sit on both sides of midnight
    due = {p["id"]: p["due_day"] for p in plan["work_packages"]}
    assert due == {k: lead - (28 - FORWARD_28[k]) for k in FORWARD_28}
    assert max(due.values()) == due["calendar"] == lead and len({due[k] for k in FORWARD_28 if k != "calendar"}) == 1
    accepted(api.post(path + "/plans/" + plan["id"] + "/approve", headers=owner["headers"], json={"key": uuid4().hex, "expected_digest": plan["digest"]}))
    active = accepted(api.get(path + "/planner", headers=owner["headers"]))["active"]
    # the stored time is a UTC wall-clock time; on the SQLite arm it comes back without an offset
    approved_on = aware(parse_time(active["approval"]["at"])).date()
    pack = accepted(api.get(path + "/plans/" + plan["id"] + "/content-pack", headers=owner["headers"]))
    dates = {row["kind"]: date.fromisoformat(row["date"]) for row in pack["calendar"]}
    assert dates["calendar"] == approved_on + timedelta(days=due["calendar"] - 1)
    assert {dates[k] for k in dates if k != "calendar"} == {approved_on + timedelta(days=due["landing"] - 1)}
    if approved_on == date.fromisoformat(plan["scheduled_from"]):
        assert dates["calendar"] == usage - timedelta(days=1) and all(d < usage for d in dates.values())
    # without a time of use the plan keeps its forward schedule
    forward = accepted(propose({"expected_revision": 1}))
    assert "usage_date" not in forward and "schedule" not in forward
    assert {p["id"]: p["due_day"] for p in forward["work_packages"]} == FORWARD_28


def test_a_package_without_an_owner_or_a_withdrawn_source_stops_the_plan(api, agency):
    owner, _, ((customer, scope), _) = agency
    path, snap, setup = _inputs(api, owner, customer, scope)
    draft = {"expected_revision": 0, "manifest_ids": [snap["id"]], "budget_vnd": 30000, "duration_days": 28}

    def propose(changes):
        return api.post(path + "/plans", headers=owner["headers"], json={"key": uuid4().hex, **draft, **changes})

    def revisions():
        return accepted(api.get(path + "/planner", headers=owner["headers"]))["revisions"]

    blank = propose({"owners": {"seo": "  ", "ad": ""}})
    assert blank.status_code == 409 and OWNER in blank.text and "seo" in blank.text and "ad" in blank.text
    assert revisions() == []
    unknown = propose({"owners": {"no_such_package": "Lan"}})
    assert unknown.status_code == 409 and "no_such_package" in unknown.text and revisions() == []
    # a named owner is kept on its package; the other packages keep their default owner
    key = uuid4().hex
    body = {"key": key, **draft, "owners": {"seo": "Lan SEO"}}
    named = accepted(api.post(path + "/plans", headers=owner["headers"], json=body))
    roles = {p["id"]: p["role"] for p in named["work_packages"]}
    assert roles["seo"] == "Lan SEO" and roles["ad"] == "Media" and roles["calendar"] == "Campaign Manager"
    # the owner names belong to the request: a retry returns the same plan, another owner under the same key is refused
    assert accepted(api.post(path + "/plans", headers=owner["headers"], json=body)) == named
    assert api.post(path + "/plans", headers=owner["headers"], json=body | {"owners": {"seo": "Bình SEO"}}).status_code == 409
    # an input whose source was withdrawn stops the plan: nothing new is proposed
    accepted(withdraw(api, owner, setup))
    stopped = propose({"expected_revision": 1})
    assert stopped.status_code in (404, 409) and len(revisions()) == 1


def test_an_approval_time_is_read_as_utc_with_and_without_an_offset():
    # read as local time (+07:00) the first one would land on the previous day, which made the schedule test hour-dependent
    assert aware(parse_time("2026-12-25T01:10:00")).date() == date(2026, 12, 25)
    assert aware(parse_time("2026-12-25T01:10:00+00:00")).date() == date(2026, 12, 25)


def test_the_backward_schedule_is_checked_again_at_approval():
    from app.campaign_schedule import approval_fits_time_of_use, backward_due_day

    usage = date(2026, 2, 14)
    # day 40 of the plan is the day before the time of use; a one-weight package keeps its 18-day lead before the calendar
    assert backward_due_day(28, 28, 40) == 40 and backward_due_day(19, 28, 40) == 31 and backward_due_day(10, 28, 40) == 22
    assert backward_due_day(10, 28, 28) == 10  # exactly enough time: the forward schedule
    plan = {"usage_date": usage.isoformat(), "work_packages": [{"id": "calendar", "due_day": 40}, {"id": "landing", "due_day": 31}]}
    latest = datetime(2026, 1, 5, 23, 0, tzinfo=timezone.utc)  # 40 days before the time of use
    assert approval_fits_time_of_use(plan, latest) is None
    with pytest.raises(HTTPException, match="thời điểm dùng") as stopped:
        approval_fits_time_of_use(plan, datetime(2026, 1, 6, 0, 0, tzinfo=timezone.utc))
    assert stopped.value.status_code == 409
    # no time of use: nothing to check
    assert approval_fits_time_of_use({"work_packages": [{"id": "calendar", "due_day": 28}]}, datetime(2026, 1, 6, tzinfo=timezone.utc)) is None
    # exactly enough time is enough; one day less stops the proposal
    from app.campaign_schedule import lead_before_time_of_use

    assert lead_before_time_of_use(usage, 14, datetime(2026, 1, 31, 12, 0, tzinfo=timezone.utc)) == 14
    with pytest.raises(HTTPException, match="cần ít nhất 14 ngày, còn 13 ngày"):
        lead_before_time_of_use(usage, 14, datetime(2026, 2, 1, 12, 0, tzinfo=timezone.utc))


def test_every_approval_goes_through_the_schedule_check_of_its_plan(api, agency, monkeypatch):
    import app.campaign_schedule as schedule

    owner, _, ((customer, scope), _) = agency
    path, snap, setup = _inputs(api, owner, customer, scope)
    draft = accepted(api.post(path + "/plans", headers=owner["headers"],
                             json={"key": uuid4().hex, "expected_revision": 0, "manifest_ids": [snap["id"]], "budget_vnd": 30000, "duration_days": 28}))
    # a plan without a time of use is checked too (the check itself finds nothing to compare)
    seen = []
    monkeypatch.setattr(schedule, "approval_fits_time_of_use", lambda plan, now: seen.append((plan["id"], plan["digest"])))
    accepted(api.post(path + "/plans/" + draft["id"] + "/approve", headers=owner["headers"], json={"key": uuid4().hex, "expected_digest": draft["digest"]}))
    assert seen == [(draft["id"], draft["digest"])]
