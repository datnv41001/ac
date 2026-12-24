# r122m_add_tests.py — run 122 (main session): append the tests of the behaviours corrected after the review of the code
# of part three to tests/test_billing_payments.py on the code clone (once, behind a marker held by the caller). The tests
# are written FIRST; the fixes of the Python mirror follow, so that the late run and the waiting plan are seen red first.
# Usage: r122m_add_tests.py <clone>
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "tests" / "test_billing_payments.py"
text = path.read_text(encoding="utf-8")
assert "def test_a_late_run_that_succeeds_pays_once_and_stops_the_rest" not in text, "the tests are already there"

TESTS = '''

def test_a_late_run_that_succeeds_pays_once_and_stops_the_rest(api, clock):
    """The run comes after every attempt is due and the answer is a success: the first attempt pays the invoice with one
    payment, the two others are stopped by that payment and are not run again, so the run counts one attempt, the invoice
    is paid and the subscription is active."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    invoice = issued_invoice(api, base, owner)
    create(api, path + f"/invoices/{invoice['id']}/payments", owner,
           {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail")})
    clock.forward(14)
    ran = api.post(path + "/dunning/run", headers=owner["headers"], json={"simulated_outcome": "succeeded"})
    assert (ran.status_code, ran.json()["ran"], ran.json()["subscription_status"]) == (200, 1, "active"), ran.text
    dunning = api.get(path + "/dunning", headers=owner["headers"]).json()
    assert [(attempt["attempt_no"], attempt["state"], attempt["outcome"]) for attempt in dunning["attempts"]] == [
        (1, "done", "paid"), (2, "stopped", None), (3, "stopped", None)]
    retries = [payment for payment in api.get(path + "/payments", headers=owner["headers"]).json()["payments"] if payment["note"] == "dunning"]
    assert [(retry["amount_minor"], retry["status"], retry["reference"][-2:]) for retry in retries] == [(199000, "succeeded", ":1")]
    assert api.get(path + f"/invoices/{invoice['id']}", headers=owner["headers"]).json()["status"] == "paid"
    assert api.get(url, headers=owner["headers"]).json()["status"] == "active"


def test_a_new_failure_on_an_invoice_that_owed_before_opens_a_new_schedule(api, clock):
    """After the schedule ran out and the subscription is unpaid, a new failed payment on the same invoice is recorded and
    opens a second schedule, numbered after the first; a success at its first due time pays the invoice and the
    subscription is active again. An invoice that a recorded refund opened again gets its new schedule numbered the same
    way, and its failure makes the subscription past due."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    invoice = issued_invoice(api, base, owner)
    create(api, path + f"/invoices/{invoice['id']}/payments", owner,
           {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail")})
    run = path + "/dunning/run"
    for step in (3, 4, 7):
        clock.forward(step)
        api.post(run, headers=owner["headers"], json={"simulated_outcome": "failed"})
    assert api.get(url, headers=owner["headers"]).json()["status"] == "unpaid"
    again = START + 14 * DAY
    second = create(api, path + f"/invoices/{invoice['id']}/payments", owner,
                    {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail again")})
    assert (second["payment"]["status"], second["payment"]["failure"], second["subscription_status"]) == ("failed", "declined", "unpaid")
    dunning = api.get(path + "/dunning", headers=owner["headers"]).json()
    assert [(attempt["attempt_no"], attempt["state"]) for attempt in dunning["attempts"][:3]] == [(1, "done"), (2, "done"), (3, "done")]
    assert [(attempt["attempt_no"], attempt["state"], attempt["scheduled_for"]) for attempt in dunning["attempts"][3:]] == [
        (4, "scheduled", (again + 3 * DAY).isoformat()), (5, "scheduled", (again + 7 * DAY).isoformat()),
        (6, "scheduled", (again + 14 * DAY).isoformat())]
    clock.forward(3)
    ran = api.post(run, headers=owner["headers"], json={"simulated_outcome": "succeeded"})
    assert (ran.json()["ran"], ran.json()["subscription_status"]) == (1, "active"), ran.text
    retry = next(payment for payment in api.get(path + "/payments", headers=owner["headers"]).json()["payments"] if payment["note"] == "dunning")
    refund = create(api, path + f"/payments/{retry['id']}/refunds", owner,
                    {"amount_minor": 199000, "reason": "Trả lại tất cả", "request_key": key("refund")})
    assert api.post(path + f"/refunds/{refund['id']}/decide", headers=owner["headers"],
                    json={"decision": "approve", "expected_version": 1}).status_code == 200
    reopened = api.post(path + f"/refunds/{refund['id']}/record", headers=owner["headers"],
                        json={"reference": "refunded-all", "expected_version": 2})
    assert (reopened.status_code, reopened.json()["invoice_status"]) == (200, "open"), reopened.text
    third = create(api, path + f"/invoices/{invoice['id']}/payments", owner,
                   {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail a third time")})
    assert third["subscription_status"] == "past_due"
    once_more = START + 17 * DAY
    dunning = api.get(path + "/dunning", headers=owner["headers"]).json()
    assert [(attempt["attempt_no"], attempt["state"]) for attempt in dunning["attempts"][3:6]] == [(4, "done"), (5, "stopped"), (6, "stopped")]
    assert [(attempt["attempt_no"], attempt["scheduled_for"]) for attempt in dunning["attempts"][6:]] == [
        (7, (once_more + 3 * DAY).isoformat()), (8, (once_more + 7 * DAY).isoformat()), (9, (once_more + 14 * DAY).isoformat())]


def test_a_subscription_past_due_runs_through_the_end_of_its_period(api, clock):
    """While past due nothing stops: the period that ends is closed, the next one opens and the plan that waited takes
    over as for an active subscription, its draft invoice opens, and work is granted in it."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    invoice = issued_invoice(api, base, owner)
    read = api.get(url, headers=owner["headers"]).json()
    changed = api.post(url + "/change", headers=owner["headers"], json={"plan_code": "sandbox-team", "version": read["version"]})
    assert (changed.status_code, changed.json()["pending_plan"]) == (200, "sandbox-team"), changed.text
    create(api, path + f"/invoices/{invoice['id']}/payments", owner,
           {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail")})
    clock.forward(31)
    read = api.get(url, headers=owner["headers"]).json()
    assert (read["status"], read["plan"], read["pending_plan"]) == ("past_due", "sandbox-team", None)
    assert [(period["period"], period["plan"], period["state"]) for period in read["periods"]] == [
        (1, "sandbox-starter", "closed"), (2, "sandbox-team", "open")]
    assert [one["status"] for one in drafts(api, base, owner)] == ["open", "draft"]
    granted = create(api, path + "/grants", owner, {"request_key": key("work"), "work": "A campaign run in the second period"})
    assert (granted["status"], granted["grant"]["period"]) == ("past_due", 2)


RAW_GRANT = """INSERT INTO work_grants (id, tenant_id, subscription_id, period, request_key, request_digest, work, actor_id, created_at)
             VALUES (:id, :tenant, :subscription, 1, :key, :digest, 'Written outside the API', :actor, CURRENT_TIMESTAMP)"""


def test_the_database_refuses_work_for_an_unpaid_subscription_as_well(lab, clock):
    """The route refuses a grant to an unpaid subscription first; the database keeps the rule too. The positive side comes
    first: the same raw INSERT by the same owner is accepted while the subscription is past due, and it is refused once the
    schedule has spent and made the subscription unpaid."""
    owner = account(lab, "Agency")
    base, tenant = "/api/tenants/" + owner["tenant"], owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    invoice = issued_invoice(lab, base, owner)
    create(lab, path + f"/invoices/{invoice['id']}/payments", owner,
           {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail")})
    bind = bind_of()
    assert bind.dialect.name == "postgresql"
    names = {"id": str(uuid4()), "tenant": tenant, "subscription": lab.get(url, headers=owner["headers"]).json()["id"],
             "key": uuid4().hex, "digest": uuid4().hex + uuid4().hex, "actor": owner["id"]}
    assert raw_sqlstate(bind, owner, tenant, RAW_GRANT, names) is None
    for step in (3, 4, 7):
        clock.forward(step)
        lab.post(path + "/dunning/run", headers=owner["headers"], json={"simulated_outcome": "failed"})
    assert lab.get(url, headers=owner["headers"]).json()["status"] == "unpaid"
    assert raw_sqlstate(bind, owner, tenant, RAW_GRANT, names) == "42501"
'''
path.write_text(text.rstrip("\n") + "\n" + TESTS, encoding="utf-8", newline="\n")
print("tests appended to", path.name, "| lines", path.read_text(encoding="utf-8").count("\n"))
