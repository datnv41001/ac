"""WF-23 · Weekly/Monthly Operations: «Bàn giao tuần. Ghi việc trễ, rework, ai nhận và hạn mới.»

A late input and rework are recorded with the sandbox commands of an approved plan. The approver reads the work of the week, names who
takes each open unit and its new day, and the person named accepts. The list is derived from the journal, so it cannot be left out.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from agency_fixtures import account
from app.knowledge_store import Store
from knowledge_fixtures import accepted
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader
from test_work_order_delay import _approved

LOCAL = timezone(timedelta(hours=7))


def today():
    return datetime.now(LOCAL).date()


class Week:
    def __init__(self, api, agency):
        self.owner, self.base, ((self.customer, scope), (self.stranger, other)) = agency
        self.api, self.scope, self.other = api, scope, other
        self.root, self.plan = _approved(api, self.owner, self.customer, scope)
        self.monday = (today() - timedelta(days=today().weekday())).isoformat()
        self.editor = reader(api, self.owner, "editor")

    def sandbox(self, kind, **fields):
        return accepted(self.api.post(self.root + "/sandbox/commands", headers=self.owner["headers"], json={
            "kind": kind, "request_id": uuid4().hex, "plan_id": self.plan["id"], **fields}))

    def work(self, who=None, week=None, root=None):
        return self.api.get(f"{root or self.root}/weekly-handovers/{week or self.monday}/work", headers=(who or self.owner)["headers"])

    def hand(self, work, lines, who=None, root=None, **more):
        return self.api.post((root or self.root) + "/weekly-handovers", headers=(who or self.owner)["headers"], json={
            "key": uuid4().hex, "week": work["week"], "expected_revision": work["revision"], "expected_digest": work["digest"], "lines": lines} | more)

    def line(self, package, who=None, days=3, **more):
        return {"package_id": package, "receiver_id": (who or self.editor)["id"], "new_due": (today() + timedelta(days=days)).isoformat(), "note": "Làm tiếp"} | more

    def accept(self, handover, who=None, **more):
        return self.api.post(f"{self.root}/weekly-handovers/{handover['id']}/accept", headers=(who or self.editor)["headers"],
                             json={"key": uuid4().hex, "digest": handover["digest"]} | more)

    def listed(self, who=None, root=None):
        return self.api.get((root or self.root) + "/weekly-handovers", headers=(who or self.editor)["headers"])


def test_late_work_and_rework_are_handed_to_a_person_with_a_new_day_who_accepts(api, agency):
    week = Week(api, agency)
    assert accepted(week.work())["items"] == []
    week.sandbox("delay_work_order", package_id="landing", slip_days=2, reason="Nội dung trang duyệt trễ")
    week.sandbox("labor", package_id="ad", phase="rework", seconds=600, allocated_cost_vnd=77123, observation="Sửa tiêu đề sau khi bị trả lại")
    week.sandbox("labor", package_id="social", phase="editing", seconds=60, observation="Biên tập thường")
    work = accepted(week.work())
    items = {i["package_id"]: i for i in work["items"]}
    # the page is late, the search copy and the calendar moved with it, the advert was reworked; ordinary editing is no handover
    assert set(items) == {"landing", "seo", "calendar", "ad"}
    planned = {p["id"]: p["due_day"] for p in week.plan["work_packages"]}
    start = datetime.now(timezone.utc).date()
    assert items["landing"]["planned_due"] == (start + timedelta(days=planned["landing"])).isoformat()
    assert items["landing"]["due"] == (start + timedelta(days=planned["landing"] + 2)).isoformat()
    assert (items["landing"]["reasons"], items["seo"]["delayed_by"]) == (["Nội dung trang duyệt trễ"], ["landing"])
    assert (items["ad"]["rework"], items["landing"]["rework"]) == ({"entries": 1, "seconds": 600}, {"entries": 0, "seconds": 0})

    helper = reader(api, week.owner, "editor")
    lines = [week.line("landing"), week.line("seo"), week.line("calendar", helper, 6), week.line("ad", helper)]
    assert "calendar" in week.hand(work, lines[:2] + lines[3:]).json()["detail"]  # a late unit cannot be left out
    assert week.hand(work, lines + [week.line("social")]).status_code == 409
    handover = accepted(week.hand(work, lines, key="this-week"))
    assert accepted(week.hand(work, lines, key="this-week")) == handover and week.hand(work, lines).status_code == 409
    seen = accepted(week.listed())
    assert {(row["package_id"], row["receiver_id"], row["new_due"], row["accepted_at"]) for row in seen[0]["lines"]} == {
        (row["package_id"], row["receiver_id"], row["new_due"], None) for row in lines}
    assert "77123" not in week.listed().text  # amounts stay with the approvers

    assert week.accept(handover, week.owner).status_code == 404 and week.accept(handover, digest="0" * 64).status_code == 409
    accepted(week.accept(handover))
    assert week.accept(handover).status_code == 409
    rows = {row["package_id"]: row["accepted_at"] for row in accepted(week.listed(reader(api, week.owner, "viewer")))[0]["lines"]}
    assert rows["landing"] and rows["seo"] and rows["calendar"] is None and rows["ad"] is None

    # one more late day: the digest that was read is stale, the next handover replaces the first, which nobody can accept any more
    week.sandbox("delay_work_order", package_id="ad", slip_days=1, reason="Chờ ảnh")
    now = accepted(week.work())
    assert now["revision"] == 1 and now["digest"] != work["digest"]
    assert week.hand(now | {"digest": work["digest"]}, lines).status_code == 409
    accepted(week.hand(now, lines))
    assert week.accept(handover, helper).status_code == 409
    assert [(h["revision"], h["state"]) for h in accepted(week.listed())] == [(2, "current"), (1, "replaced")]


def test_the_receiver_the_day_and_the_week_are_checked(api, agency):
    week = Week(api, agency)
    week.sandbox("delay_work_order", package_id="calendar", slip_days=1, reason="Chờ lịch quay")
    work = accepted(week.work())
    viewer, outsider = reader(api, week.owner, "viewer"), account(api, "Elsewhere")
    for person in (viewer, week.customer, outsider):
        assert week.hand(work, [week.line("calendar", person)]).status_code == 409
    assert week.hand(work, [week.line("calendar", days=-1)]).status_code == 409
    assert week.hand(work, [week.line("calendar"), week.line("calendar")]).status_code == 409
    assert week.hand(work, [week.line("calendar", new_due=20270101)]).status_code == 422
    assert week.hand(work, [week.line("calendar", new_due="2027-02-30")]).status_code == 422
    # a receiver who lost the right to write since then does not take the work
    helper = reader(api, week.owner, "editor")
    handover = accepted(week.hand(work, [week.line("calendar", helper)]))
    change_fixture_membership(api, week.owner["tenant"], helper["id"], "viewer")
    assert week.accept(handover, helper).status_code in (403, 404)
    monday = date.fromisoformat(week.monday)
    assert week.work(week=(monday + timedelta(days=1)).isoformat()).status_code == 422
    for far in (-14, 7):
        assert week.work(week=(monday + timedelta(days=far)).isoformat()).status_code == 409
    assert accepted(week.work(week=(monday - timedelta(days=7)).isoformat()))["items"] == []


def test_only_approvers_hand_over_and_other_customers_and_tenants_reach_nothing(api, agency):
    week = Week(api, agency)
    week.sandbox("delay_work_order", package_id="calendar", slip_days=1, reason="Chờ lịch quay")
    work = accepted(week.work())
    lines, foreign = [week.line("calendar")], account(api, "Foreign")
    for person in (week.editor, week.customer, week.stranger, foreign):
        assert week.work(person).status_code == 404 and week.hand(work, lines, person).status_code == 404
    handover = accepted(week.hand(work, lines))
    for person in (week.customer, week.stranger, foreign):
        assert week.listed(person).status_code == 404 and week.accept(handover, person).status_code == 404
    elsewhere = week.base + "/campaigns/" + next(iter(week.other["campaigns"]))
    assert accepted(week.listed(root=elsewhere)) == []
    assert week.hand(work, lines, root=elsewhere).status_code == 409
    assert api.post(f"{elsewhere}/weekly-handovers/{handover['id']}/accept", headers=week.editor["headers"],
                    json={"key": uuid4().hex, "digest": handover["digest"]}).status_code == 404


def test_two_approvers_or_two_windows_of_the_receiver_at_the_same_moment_write_once(api, agency):
    week = Week(api, agency)
    week.sandbox("delay_work_order", package_id="calendar", slip_days=1, reason="Chờ lịch quay")
    work, lead = accepted(week.work()), reader(api, week.owner, "admin")

    def together(send, calls):
        with ThreadPoolExecutor(len(calls)) as pool:  # the SQLite arm holds one connection, so it takes them in turn
            return list((map if isinstance(api, TestClient) else pool.map)(send, calls))
    answers = together(lambda who: week.hand(work, [week.line("calendar")], who), [week.owner, lead] * 2)
    assert sorted(a.status_code for a in answers) == [201, 409, 409, 409], [a.text for a in answers]
    [handover] = accepted(week.listed())
    answers = together(lambda _: week.accept(handover), range(4))
    assert sorted(a.status_code for a in answers) == [200, 409, 409, 409], [a.text for a in answers]
    assert accepted(week.listed())[0]["lines"][0]["accepted_at"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_work_nobody_reported_late_is_on_the_list_once_its_day_has_passed(api, agency, monkeypatch):
    week, clock = Week(api, agency), Store.now
    days = {p["id"]: p["due_day"] for p in week.plan["work_packages"]}
    assert accepted(week.work())["items"] == []
    monkeypatch.setattr(Store, "now", lambda s: clock(s) + timedelta(days=max(days.values()) + 2))
    later = today() + timedelta(days=max(days.values()) + 2)
    work = accepted(week.work(week=(later - timedelta(days=later.weekday())).isoformat()))
    assert {i["package_id"]: (i["open"], i["reasons"]) for i in work["items"]} == {package: (True, []) for package in days}
    due = max(days.values()) + 4
    assert week.hand(work, [week.line(p, days=1) for p in days]).status_code == 409  # a new day that has passed as well
    accepted(week.hand(work, [week.line(p, days=due) for p in days]))


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_work_named_again_in_a_newer_week_is_taken_there_and_no_longer_by_the_person_of_the_old_one(api, agency, monkeypatch):
    week, clock = Week(api, agency), Store.now
    helper = reader(api, week.owner, "editor")
    week.sandbox("delay_work_order", package_id="landing", slip_days=1, reason="Nội dung duyệt trễ")
    first = accepted(week.hand(accepted(week.work()), [week.line(p, days=9) for p in ("landing", "seo", "calendar")]))
    monkeypatch.setattr(Store, "now", lambda s: clock(s) + timedelta(days=7))
    next_week = (date.fromisoformat(week.monday) + timedelta(days=7)).isoformat()
    week.sandbox("delay_work_order", package_id="calendar", slip_days=2, reason="Chờ lịch quay")
    work = accepted(week.work(week=next_week))
    late = {i["package_id"] for i in work["items"]}
    assert late == {"calendar"}
    second = accepted(week.hand(work, [week.line(p, helper, days=9) for p in late]))

    def moved():
        return {line["package_id"]: (line["moved_to"], bool(line["accepted_at"])) for line in accepted(week.listed())[1]["lines"]}
    assert moved() == {p: (next_week if p in late else None, False) for p in ("landing", "seo", "calendar")}
    taken = accepted(week.accept(first))  # what nobody named again is still theirs, and only that
    assert set(taken["packages"]) == {"landing", "seo", "calendar"} - late
    assert moved() == {p: (next_week if p in late else None, p not in late) for p in ("landing", "seo", "calendar")}
    accepted(week.accept(second, helper))
    assert all(line["accepted_at"] and not line["moved_to"] for line in accepted(week.listed())[0]["lines"])

    # the newer week names everything: the old handover has nothing left to accept
    week.sandbox("delay_work_order", package_id="landing", slip_days=1, reason="Trễ thêm")
    work = accepted(week.work(week=next_week))
    other = reader(api, week.owner, "editor")
    assert {"landing", "seo", "calendar"} <= {i["package_id"] for i in work["items"]}
    accepted(week.hand(work, [week.line(i["package_id"], other, days=30) for i in work["items"]]))
    answer = week.accept(first)
    assert (answer.status_code, answer.json()["detail"]) == (409, "This work was handed over again in a newer week")


def test_a_unit_past_its_day_is_late_until_the_customer_side_accepted_it():
    from app.weekly_handover import items_of

    def unit(status, labor=()):
        return {"id": "u", "package_id": "landing", "status": status, "labor": list(labor)}

    schedule = [{"package_id": "landing", "due_day": 4, "effective_due_day": 4, "delayed_by": []}]
    monday = date(2026, 12, 7)
    rework = {"phase": "rework", "seconds": 30, "at": "2026-12-06T17:30:00+00:00"}  # Monday 00:30 in Viet Nam

    def read(status, day, labor=()):
        return items_of([unit(status, labor)], schedule, date(2026, 12, 3), monday, day)

    assert read("generated", date(2026, 12, 7)) == []  # due today is not late
    assert [i["due"] for i in read("generated", date(2026, 12, 8))] == ["2026-12-07"]
    assert [i["due"] for i in read("qa_passed", date(2026, 12, 8))] == ["2026-12-07"]
    assert read("fixture_accepted", date(2026, 12, 8)) == []
    [returned] = read("rejected", date(2026, 12, 5))  # the customer sent it back: rework, although its day has not come
    assert (returned["open"], returned["status"]) == (True, "rejected")
    [done] = read("fixture_accepted", date(2026, 12, 8), [rework])
    assert (done["open"], done["rework"]) == (False, {"entries": 1, "seconds": 30})
    assert read("generated", date(2026, 12, 7), [rework | {"at": "2026-12-06T16:59:00+00:00"}]) == []
