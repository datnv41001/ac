"""MKT-18 · Reporting & Intelligence — «Mỗi nhận định có số liệu và giới hạn. Hoàn tiền xuất hiện đúng kỳ.»

Historical orders of two industries are confirmed, refunded, corrected and cancelled through the sandbox API with times in
several months, some of them on either side of midnight in Viet Nam. The report is read after each step: money counts in the month
it happened, the month of the sale keeps its figures and names the later change. Both databases walk the whole flow.
"""
import re
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from agency_fixtures import account
from app import c3_assets
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted
from sales_order_fixtures import legacy_order
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader

ZERO = {"sales_vnd": 0, "corrections_vnd": 0, "refunds_vnd": 0, "cancellations_vnd": 0, "net_vnd": 0}
UNMEASURED = dict.fromkeys(ZERO)


def approved(api, owner, customer, scope, case, *, fact_list=None):
    """One approved plan that takes quote requests, in the first campaign of the customer."""
    campaign = next(c for c in accepted(api.get("/api/tenants/" + owner["tenant"] + "/campaigns", headers=owner["headers"]))
                    if c["id"] in scope["campaigns"])
    [snap], _ = prepare_inputs(api, owner, customer, next(iter(scope["clients"])), campaign["brand_id"], campaign["id"], case,
                               workflows=(c3_assets.LANDING,), fact_list=fact_list)
    root = "/api/tenants/" + owner["tenant"] + "/campaigns/" + campaign["id"]
    plan = accepted(api.post(root + "/engine/plans", headers=owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 0, "manifest_ids": [snap["id"]], "duration_days": 14, "budget_vnd": 50000,
        **({"secondary_rfq": True} if case["buyer_action"] != "rfq" else {})}))
    accepted(api.post(root + "/engine/plans/" + plan["id"] + "/approve", headers=owner["headers"],
                      json={"key": uuid4().hex, "expected_digest": plan["digest"]}))
    return root, plan


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_a_refund_counts_in_the_month_it_happened_and_the_month_of_the_sale_names_it(api, agency, case):
    owner, base, ((customer, scope), (other_customer, _)) = agency
    root, plan = approved(api, owner, customer, scope, case)

    def send(kind, code=200, key=None, **fields):
        answer = api.post(root + "/sandbox/commands", headers=owner["headers"], json={
            "kind": kind, "request_id": key or uuid4().hex, "plan_id": plan["id"], **fields})
        assert answer.status_code == code, (kind, answer.status_code, answer.text[:400])
        return answer.json()

    def sales(rfq, revision, step, at, **fields):
        return send("sales", rfq_id=rfq, expected_revision=revision, step=step, occurred_at=at, **fields)

    def order(rfq, opened, confirmed, amount):
        send("rfq", rfq_id=rfq, product_id=plan["product_id"], unit=plan["selling_unit"], quantity="500", location="Factory",
             required_date="2026-03-01", contact_purpose="quote_request", occurred_at=opened)
        sales(rfq, 1, "assign", opened, assignee_id=owner["id"])
        sales(rfq, 2, "accept", opened, reason="Stock is available")
        legacy_order(owner, plan, rfq, opened)
        return sales(rfq, 5, "confirm", confirmed, amount_vnd=amount, reason="Matched against the historic order.")

    def report(first="2025-10", last="2026-02"):
        return accepted(api.get(root + "/period-report", headers=owner["headers"], params={"from_month": first, "to_month": last}))

    def months(**kw):
        return {p["month"]: p for p in report(**kw)["periods"]}

    # 23:59:59 on 31 October in Viet Nam is still October; the second order belongs to November
    sold = order("first-order", "2025-10-05T02:00:00Z", "2025-10-31T16:59:59Z", 500_000)
    order("second-order", "2025-11-03T02:00:00Z", "2025-11-10T02:00:00Z", 300_000)
    before = months()
    assert list(before) == ["2025-10", "2025-11", "2025-12", "2026-01", "2026-02"]
    assert before["2025-10"]["figures"] == {**ZERO, "sales_vnd": 500_000, "net_vnd": 500_000}
    assert before["2025-11"]["figures"] == {**ZERO, "sales_vnd": 300_000, "net_vnd": 300_000}
    assert before["2025-12"]["figures"] == UNMEASURED  # no receipt is not a measured zero
    assert all(p["later_changes"] is None for p in before.values())

    # 30 November 17:30 UTC is 1 December in Viet Nam: the refund is December money
    refund = {"rfq_id": "first-order", "expected_revision": 6, "step": "refund", "occurred_at": "2025-11-30T17:30:00Z",
              "amount_vnd": 120_000, "reason": "Part of the order was returned"}
    send("sales", code=409, **{**refund, "amount_vnd": 500_001})
    returned = send("sales", key="one-refund", **refund)
    assert send("sales", key="one-refund", **refund) == returned
    send("sales", code=409, **refund)  # the revision the caller read is stale
    after = months()
    assert after["2025-12"]["figures"] == {**ZERO, "refunds_vnd": 120_000, "net_vnd": -120_000}
    [entry] = after["2025-12"]["entries"]
    assert (entry["kind"], entry["amount_vnd"], entry["rfq_id"], entry["sale_month"], entry["receipt_id"]) == (
        "refund", -120_000, "first-order", "2025-10", returned["id"])
    # the month of the sale keeps its figures and entries and says that a later refund exists; the month between does not move
    assert (after["2025-10"]["figures"], after["2025-10"]["entries"]) == (before["2025-10"]["figures"], before["2025-10"]["entries"])
    assert after["2025-10"]["entries"][0]["receipt_id"] == sold["id"]
    assert after["2025-10"]["later_changes"] == {"refunds_vnd": 120_000, "corrections_vnd": 0, "cancellations_vnd": 0,
                                                 "months": ["2025-12"], "receipts": [returned["id"]]}
    assert after["2025-11"] == before["2025-11"]
    assert report("2025-12", "2025-12")["net_vnd"] == -120_000  # the total covers the months asked for, not the campaign
    # the later refund is named even when the reader asks for the month of the sale alone
    assert months(last="2025-10")["2025-10"] == after["2025-10"]

    # a refund inside the month of its sale is no later change; a correction and a cancellation count in their own month too
    sales("second-order", 6, "refund", "2025-11-20T02:00:00Z", amount_vnd=50_000, reason="Damaged goods")
    sales("first-order", 7, "correct", "2026-01-08T02:00:00Z", amount_vnd=450_000, reason="Wrong amount was recorded")
    assert months()["2025-11"]["later_changes"] is None
    sales("second-order", 7, "cancel", "2026-02-02T02:00:00Z", reason="The buyer withdrew")
    final = report()
    rows = {p["month"]: p for p in final["periods"]}
    assert rows["2025-10"]["figures"] == before["2025-10"]["figures"]
    assert rows["2025-10"]["later_changes"]["corrections_vnd"] == -50_000
    assert rows["2025-10"]["later_changes"]["months"] == ["2025-12", "2026-01"]
    assert rows["2025-11"]["figures"] == {**ZERO, "sales_vnd": 300_000, "refunds_vnd": 50_000, "net_vnd": 250_000}
    assert rows["2025-11"]["later_changes"]["cancellations_vnd"] == 250_000
    assert rows["2026-01"]["figures"] == {**ZERO, "corrections_vnd": -50_000, "net_vnd": -50_000}
    assert rows["2026-02"]["figures"] == {**ZERO, "cancellations_vnd": 250_000, "net_vnd": -250_000}
    # all months together are the lifetime amount the sandbox already reports
    sandbox = accepted(api.get(root + "/sandbox", headers=owner["headers"]))
    assert sum(p["figures"]["net_vnd"] for p in rows.values()) == final["net_vnd"] == sandbox["report"]["confirmed_revenue_vnd"] == 330_000

    # every finding carries its figure, the receipts behind it and its limit
    known = {r["id"] for r in sandbox["receipts"]}
    amounts = {e["receipt_id"]: e["amount_vnd"] for p in rows.values() for e in p["entries"]}
    assert set(amounts) <= known
    for period in rows.values():
        stated = {f["metric"]: f for f in period["findings"]}
        assert {"net_vnd", *(k for k, v in period["figures"].items() if v)} == {k for k in stated if not k.startswith("later_")}
        for finding in stated.values():
            assert type(finding["value_vnd"]) is int and f"{abs(finding['value_vnd']):,}" in finding["statement"] and finding["limit"]
            assert abs(sum(amounts[r] for r in finding["receipts"])) == abs(finding["value_vnd"]) > 0
    # a refund says how much of it gives back money of earlier months
    assert ["; 120,000 VND of them belong" in f["statement"] for f in rows["2025-12"]["findings"] if f["metric"] == "refunds_vnd"] == [True]
    assert ["; 0 VND of them belong" in f["statement"] for f in rows["2025-11"]["findings"] if f["metric"] == "refunds_vnd"] == [True]
    named = next(f for f in rows["2025-10"]["findings"] if f["metric"] == "later_refunds_vnd")
    assert named["value_vnd"] == 120_000 and "2025-12" in named["statement"]
    # these receipts were written long after their months ended, and the report says so
    assert [p["recorded_late"] for p in rows.values()] == [1, 2, 1, 1, 1]
    # each finding counts the late ones among its own receipts, not among those of the whole month
    assert {f["metric"]: re.findall(r"\d+", f["limit"]) for f in rows["2025-11"]["findings"] if not f["metric"].startswith("later_")} == {
        "net_vnd": ["2"], "sales_vnd": ["1"], "refunds_vnd": ["1"]}

    # the money is read by tenant approvers only, and another campaign of the customer has none of it
    query = "/period-report?from_month=2025-10&to_month=2025-12"
    for actor in (customer, other_customer, reader(api, owner, "editor"), account(api, "AgencyB")):
        assert api.get(root + query, headers=actor["headers"]).status_code == 404
    assert api.get(root + query).status_code == 401
    admin = reader(api, owner, "admin")
    assert accepted(api.get(root + query, headers=admin["headers"]))["net_vnd"] == 630_000
    change_fixture_membership(api, owner["tenant"], admin["id"], "viewer")  # the same session after the role was taken away
    assert api.get(root + query, headers=admin["headers"]).status_code == 404
    outsider = account(api, "AgencyC")
    assert api.get(root.replace(owner["tenant"], outsider["tenant"]) + query, headers=outsider["headers"]).status_code == 404
    [sibling] = scope["campaigns"] - {root.rsplit("/", 1)[1]}
    empty = accepted(api.get(base + "/campaigns/" + sibling + query, headers=owner["headers"]))
    assert empty["net_vnd"] is None and all(p["figures"] == UNMEASURED and not p["entries"] for p in empty["periods"])

    # a refund of today is money of the running month, and a receipt written in its own month is not late
    today = datetime.now(timezone.utc) - timedelta(minutes=1)
    sales("first-order", 8, "refund", today.isoformat(), amount_vnd=30_000, reason="Second return")
    month = (today + timedelta(hours=7)).strftime("%Y-%m")
    running = months(first=month, last=month)[month]
    assert (running["status"], running["recorded_late"], running["figures"]["refunds_vnd"]) == ("running", 0, 30_000)
    assert all("not over" in f["limit"] and "after the month had ended" not in f["limit"] for f in running["findings"])


def test_the_report_states_its_boundary_and_refuses_a_range_it_cannot_measure(api, agency):
    owner, base, ((_, scope), _) = agency
    path = base + "/campaigns/" + min(scope["campaigns"]) + "/period-report"

    def read(first, last, code=200):
        answer = api.get(path, headers=owner["headers"], params={"from_month": first, "to_month": last})
        assert answer.status_code == code, (first, last, answer.status_code, answer.text[:300])
        return answer.json()

    local = datetime.now(timezone.utc) + timedelta(hours=7)
    current = local.strftime("%Y-%m")
    report = read("2025-12", "2026-01")
    assert (report["synthetic"], report["currency"]) == (True, "VND") and report["limits"]
    assert (report["time_zone"]["name"], report["time_zone"]["utc_offset"]) == ("Asia/Ho_Chi_Minh", "+07:00")
    # the end of one month is the start of the next, across the year as well
    assert [(p["starts_at"], p["ends_before"], p["status"]) for p in report["periods"]] == [
        ("2025-12-01T00:00:00+07:00", "2026-01-01T00:00:00+07:00", "ended"),
        ("2026-01-01T00:00:00+07:00", "2026-02-01T00:00:00+07:00", "ended")]
    [finding] = report["periods"][0]["findings"]
    assert (finding["value_vnd"], finding["receipts"]) == (None, []) and finding["statement"] and finding["limit"]
    running = read(current, current)["periods"][0]
    assert running["status"] == "running" and "not over" in running["findings"][0]["limit"]
    following = (local.replace(day=1) + timedelta(days=32)).strftime("%Y-%m")
    read(current, following, 422)  # a month that has not started
    read("2026-02", "2026-01", 422)
    assert len(read("2024-01", "2025-12")["periods"]) == 24
    read("2024-01", "2026-01", 422)  # more than 24 months
    for wrong in ("2025-13", "2025-1", "1999-12", "2025-10-01", ""):
        read(wrong, "2026-01", 422)
    unknown = base + "/campaigns/" + uuid4().hex + "/period-report?from_month=2025-12&to_month=2025-12"
    assert api.get(unknown, headers=owner["headers"]).status_code == 404
