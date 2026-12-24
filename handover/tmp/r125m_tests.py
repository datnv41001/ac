"""Run 125 (main session), on the code clone: the tests of the `except` and refusal branches of part three that were missing
(tests/test_billing_payments.py) — two refusals of the payment route never read by a test, the collide of a duplicate key at
the flush on the SQLite arm, a failure of another kind on the five other writing routes, and two assertions added to tests
that exist (a stale version at the record, a first policy with a version other than 0).
`check` only asserts the anchors and compiles; without it the clone file is rewritten with CRLF kept.
Usage: r125m_tests.py <clone> [check]"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "tests" / "test_billing_payments.py"
raw = path.read_bytes().decode("utf-8")
crlf = "\r\n" in raw
text = raw.replace("\r\n", "\n")

A = "\n\ndef test_the_same_request_key_writes_once_and_other_content_is_a_conflict(api, clock):\n"
B = '    assert (ok.status_code, ok.json()["status"], ok.json()["version"]) == (200, "approved", 2), ok.text\n'
C = '    assert changed.status_code == 200 and changed.json() == {"retry_days": [2, 4, 9], "version": 2}, changed.text\n'
for name, anchor in (("A", A), ("B", B), ("C", C)):
    assert text.count(anchor) == 1, (name, text.count(anchor))
assert text.endswith('== (("approved", 2, "Ghi chú của người duyệt"), ("requested", 1, ""))\n'), "the file must end with the lab test of run 124"
for new_name in ("test_a_payment_above_what_the_invoice_still_owes_is_refused_and_writes_nothing",
                 "test_a_draft_invoice_is_not_paid_until_it_is_issued",
                 "test_two_arrivals_with_one_request_key_collide_in_the_write_of_a_payment_and_of_a_refund",
                 "test_a_database_failure_of_another_kind_is_not_a_refusal_on_the_other_writes"):
    assert new_name not in text, new_name

PAYMENTS = '''def test_a_payment_above_what_the_invoice_still_owes_is_refused_and_writes_nothing(api, clock):
    """A payment above what the invoice still owes is refused — above the total of an open invoice, and above what is left
    after a first payment, succeeded or failed alike — and writes nothing: no row, no audit event, no attempt, no move of
    the invoice or of the subscription."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(api, base, owner)
    body = {"simulated_outcome": "succeeded", "note": ""}
    url = path + f"/invoices/{invoice['id']}/payments"
    refused(api.post(url, headers=owner["headers"], json=body | {"amount_minor": 199001, "request_key": key("over")}),
            409, "không vượt")
    first = create(api, url, owner, body | {"amount_minor": 100000, "request_key": key("first")})
    assert (first["invoice_status"], first["due_minor"]) == ("open", 99000)
    refused(api.post(url, headers=owner["headers"], json=body | {"amount_minor": 99001, "request_key": key("over-again")}),
            409, "không vượt")
    refused(api.post(url, headers=owner["headers"],
                     json=body | {"amount_minor": 99001, "simulated_outcome": "failed", "request_key": key("over-failed")}),
            409, "không vượt")
    held = api.get(path + "/payments", headers=owner["headers"]).json()["payments"]
    assert [payment["id"] for payment in held] == [first["payment"]["id"]]
    assert audit_of(invoice["id"]) == [("billing.invoice_issued", owner["id"])]
    read = api.get(path + f"/invoices/{invoice['id']}", headers=owner["headers"]).json()
    assert (read["status"], read["version"]) == ("open", invoice["version"])
    assert api.get(path + "/dunning", headers=owner["headers"]).json()["attempts"] == []
    assert api.get(base + PATH + "/subscription", headers=owner["headers"]).json()["status"] == "active"


def test_a_draft_invoice_is_not_paid_until_it_is_issued(api, clock):
    """A draft invoice is not paid yet: the payment is refused with the refusal of the invoice that is not open and nothing
    is written; issued, the same invoice is paid by the same request."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    create(api, base + PATH + "/subscription", owner, {"plan_code": "sandbox-starter"})
    (draft,) = drafts(api, base, owner)
    assert draft["status"] == "draft"
    body = {"amount_minor": 199000, "simulated_outcome": "succeeded", "note": ""}
    url = path + f"/invoices/{draft['id']}/payments"
    refused(api.post(url, headers=owner["headers"], json=body | {"request_key": key("too-early")}), 409, "đã phát hành")
    assert api.get(path + "/payments", headers=owner["headers"]).json()["payments"] == []
    issued = api.post(path + f"/invoices/{draft['id']}/issue", headers=owner["headers"], json={"expected_version": 1})
    assert issued.status_code == 200, issued.text
    paid = create(api, url, owner, body | {"request_key": key("in-time")})
    assert (paid["invoice_status"], paid["due_minor"]) == ("paid", 0)
    assert [payment["id"] for payment in api.get(path + "/payments", headers=owner["headers"]).json()["payments"]] == [paid["payment"]["id"]]


'''

B_ADD = '''    # The record of a decision reads the version too: the version of before the decision is a conflict (run 125).
    refused(api.post(path + f"/refunds/{first['id']}/record", headers=owner["headers"],
                     json={"reference": "refunded-too-early", "expected_version": 1}), 409, "từ lúc được đọc")
'''

C_ADD = '''    # A tenant without a policy starts at version 0: any other version is a conflict (run 125).
    elsewhere = account(api, "Elsewhere")
    refused(api.post("/api/tenants/" + elsewhere["tenant"] + PATH + "/dunning/policy", headers=elsewhere["headers"],
                     json={"retry_days": [3, 7, 14], "expected_version": 1}), 409, "từ lúc được đọc")
'''

TAIL = '''

REFUND_WRITE = "SELECT amc_acl.refund_add("
DECIDE_WRITE = "SELECT amc_acl.refund_decide("
RECORD_WRITE = "SELECT amc_acl.refund_record("
RUN_WRITE = "SELECT amc_acl.dunning_run("
POLICY_WRITE = "SELECT amc_acl.dunning_policy_set("


def test_two_arrivals_with_one_request_key_collide_in_the_write_of_a_payment_and_of_a_refund(client, clock):
    """Two arrivals with one request key at once: on the SQLite arm the guard of each write turns the duplicate key at the
    flush into the replay refusal — for a payment and for a refund alike — and the loser records nothing. The route never
    lets this happen (it looks the key up first), so the test calls the two writes the way the route calls them there."""
    from types import SimpleNamespace

    from fastapi import HTTPException

    from app.billing_models import BillingInvoice, BillingPayment
    from app.billing_payments import Payment, Refund, refund_digest_of, write_payment, write_refund
    owner = account(client, "Agency")
    base, tenant = "/api/tenants/" + owner["tenant"], owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(client, base, owner)
    actor = SimpleNamespace(id=owner["id"])
    body = Payment(amount_minor=50000, simulated_outcome="succeeded", request_key=key("twice"))
    answer = payments.Answer("succeeded", "assumed-twice", "")
    digest = digest_of(invoice["id"], body.amount_minor, body.simulated_outcome, body.note)
    with Session(bind_of()) as db:
        held = db.scalar(select(BillingInvoice).where(BillingInvoice.id == invoice["id"]))
        assert write_payment(db, tenant, held, body, answer, actor, clock.now, digest) is True
        db.commit()
    with Session(bind_of()) as db:
        held = db.scalar(select(BillingInvoice).where(BillingInvoice.id == invoice["id"]))
        with pytest.raises(HTTPException) as collided:
            write_payment(db, tenant, held, body, answer, actor, clock.now, digest)
    assert collided.value.status_code == 409 and "lần nữa" in str(collided.value.detail), collided.value.detail
    with Session(bind_of()) as db:
        assert db.execute(text("SELECT count(*) FROM billing_payments WHERE tenant_id=:t"), {"t": tenant}).scalar() == 1
        assert db.scalar(select(BillingInvoice.status).where(BillingInvoice.id == invoice["id"])) == "open"
    # The same collide on a refund: the invoice is paid first, so the payment carries a refund.
    paid = create(client, path + f"/invoices/{invoice['id']}/payments", owner,
                  {"amount_minor": 149000, "simulated_outcome": "succeeded", "request_key": key("the-rest")})
    assert paid["invoice_status"] == "paid"
    ask = Refund(amount_minor=10000, reason="Trả lại một phần", request_key=key("twice-refund"))
    refund_digest = refund_digest_of(paid["payment"]["id"], ask.amount_minor, ask.reason)
    with Session(bind_of()) as db:
        held = db.scalar(select(BillingPayment).where(BillingPayment.id == paid["payment"]["id"]))
        assert write_refund(db, tenant, held, ask, actor, clock.now, refund_digest) is True
        db.commit()
    with Session(bind_of()) as db:
        held = db.scalar(select(BillingPayment).where(BillingPayment.id == paid["payment"]["id"]))
        with pytest.raises(HTTPException) as collided:
            write_refund(db, tenant, held, ask, actor, clock.now, refund_digest)
    assert collided.value.status_code == 409 and "lần nữa" in str(collided.value.detail), collided.value.detail
    with Session(bind_of()) as db:
        assert db.execute(text("SELECT count(*) FROM billing_refunds WHERE tenant_id=:t"), {"t": tenant}).scalar() == 1


def test_a_database_failure_of_another_kind_is_not_a_refusal_on_the_other_writes(lab, monkeypatch):
    """The five other writing routes of part three meet a database failure of another kind where each sends its write:
    the request fails (500), the client gets no 409, and nothing of the tenant moves — no refund asked, decided or recorded,
    no policy written, no attempt run, no audit event. Sent again without the failure, each same request is done."""

    class ConnectionLost(psycopg.OperationalError):
        """A database failure of another kind, one the API does not know and must not dress up as a refusal."""
        sqlstate = "08006"

    owner = account(lab, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(lab, base, owner)
    paid = create(lab, path + f"/invoices/{invoice['id']}/payments", owner,
                  {"amount_minor": 199000, "simulated_outcome": "succeeded", "request_key": key("paid")})
    refund_path = path + f"/payments/{paid['payment']['id']}/refunds"
    subscription_id = lab.get(base + PATH + "/subscription", headers=owner["headers"]).json()["id"]

    def seen():
        """Everything the five writes could change: the payments with their refunds, the attempts and the policy."""
        return (lab.get(path + "/payments", headers=owner["headers"]).json(), lab.get(path + "/dunning", headers=owner["headers"]).json())

    def lose():
        raise ConnectionLost("the write the API is about to send")

    def loses(call, url, body):
        """One writing request fails with the failure of another kind and changes nothing."""
        before = seen()
        before_the_write(monkeypatch, call, lose)
        failed = lab.post(url, headers={**owner["headers"], "Connection": "close"}, json=body)
        assert failed.status_code == 500, (call, failed.status_code, failed.text)
        assert seen() == before, call

    ask = {"amount_minor": 50000, "reason": "Trả lại một phần", "request_key": key("refund")}
    loses(REFUND_WRITE, refund_path, ask)
    asked = create(lab, refund_path, owner, ask)
    decide_url = path + f"/refunds/{asked['id']}/decide"
    decide = {"decision": "approve", "note": "Đúng quy trình hoàn của sandbox", "expected_version": 1}
    loses(DECIDE_WRITE, decide_url, decide)
    assert lab.post(decide_url, headers=owner["headers"], json=decide).status_code == 200
    record_url = path + f"/refunds/{asked['id']}/record"
    record = {"reference": "refunded-50000", "expected_version": 2}
    loses(RECORD_WRITE, record_url, record)
    recorded = lab.post(record_url, headers=owner["headers"], json=record)
    assert (recorded.status_code, recorded.json()["status"]) == (200, "recorded"), recorded.text
    policy = {"retry_days": [1, 2, 5], "expected_version": 0}
    loses(POLICY_WRITE, path + "/dunning/policy", policy)
    assert create(lab, path + "/dunning/policy", owner, policy) == {"retry_days": [1, 2, 5], "version": 1}
    run = {"simulated_outcome": "failed"}
    loses(RUN_WRITE, path + "/dunning/run", run)
    idle = lab.post(path + "/dunning/run", headers=owner["headers"], json=run)
    assert (idle.status_code, idle.json()["ran"], idle.json()["subscription_status"]) == (200, 0, "active"), idle.text
    # Each write happened once: the audit trail of the refund and the subscription holds no event twice and none of a run.
    assert audit_of(asked["id"]) == sorted([("billing.refund_requested", owner["id"]), ("billing.refund_decided", owner["id"]),
                                            ("billing.refund_recorded", owner["id"])])
    assert ("billing.dunning_run", owner["id"]) not in audit_of(subscription_id)
'''

new = text
new = new.replace(A, "\n\n" + PAYMENTS + "def test_the_same_request_key_writes_once_and_other_content_is_a_conflict(api, clock):\n", 1)
new = new.replace(B, B + B_ADD, 1)
new = new.replace(C, C + C_ADD, 1)
new = new.rstrip("\n") + "\n" + TAIL
compile(new, "tests/test_billing_payments.py", "exec")
print("before: lines", text.count("\n"), "test functions", text.count("\ndef test_"), "| after: lines", new.count("\n"),
      "test functions", new.count("\ndef test_"))
assert new.count("\ndef test_") == text.count("\ndef test_") + 4
if len(sys.argv) > 2 and sys.argv[2] == "check":
    print("CHECK ONLY — nothing written; compiles")
    sys.exit(0)
path.write_bytes((new.replace("\n", "\r\n") if crlf else new).encode("utf-8"))
print("WRITTEN", path)
