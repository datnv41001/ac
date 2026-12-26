"""WF-24: the signed callback of the simulated payment provider reaches the subscription once. Two agencies of different trades
subscribe, a provider delivers through the one receiver, and an administrator books what fits; everything else waits in a list."""
import pytest
from agency_fixtures import account, create
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import billing_payments
from test_billing_payments import bind_of, issued_invoice, staff
from test_webhooks import deliver

PROVIDER = "sandbox-pay"


class Shop:
    """One agency with an endpoint of the payment provider and one issued invoice."""

    def __init__(self, api, owner, base):
        self.api, self.owner, self.base = api, owner, base + "/billing"
        self.endpoint = create(api, base + "/webhooks/endpoints", owner, {"provider": PROVIDER})
        self.invoice = issued_invoice(api, base, owner)

    def send(self, kind, event, **changes):
        body = {"id": event, "type": kind, "amount": self.invoice["total_minor"], "currency": "VND", "customer_ref": self.owner["tenant"],
                "invoice_ref": self.invoice["id"], "payment_ref": "PAY-1"} | ({"refund_ref": "RF-1"} if kind == "refund" else {}) | changes
        return deliver(self.api, body, endpoint=self.endpoint["id"], secret=self.endpoint["secret"], provider=PROVIDER)

    def got(self, kind, event, **changes):
        answer = self.send(kind, event, **changes)
        assert answer.status_code == 201, answer.text
        return answer.json()["id"]

    def read(self, actor=None):
        answer = self.api.get(self.base + "/callbacks", headers=(actor or self.owner)["headers"])
        assert answer.status_code == 200, answer.text
        return answer.json()

    def waiting(self):
        return {item["provider_event_id"]: item["reason"] or item["state"] for item in self.read()["items"]}

    def settle(self, *events, actor=None):
        return self.api.post(self.base + "/callbacks/settle", headers=(actor or self.owner)["headers"], json={"event_ids": list(events)})

    def close(self, event, reason, note="Đã gọi cổng thanh toán, sẽ trả lại khách", actor=None):
        return self.api.post(self.base + f"/callbacks/{event}/close", headers=(actor or self.owner)["headers"], json={"expected_reason": reason, "note": note})

    def payments(self):
        return self.api.get(self.base + "/payments", headers=self.owner["headers"]).json()["payments"]

    def invoice_now(self):
        return self.api.get(self.base + "/invoices/" + self.invoice["id"], headers=self.owner["headers"]).json()

    def subscription(self):
        return self.api.get(self.base + "/subscription", headers=self.owner["headers"]).json()

    def approved_refund(self, amount, key, of="PAY-1"):
        payment = next(item for item in self.payments() if item["reference"] == of)
        asked = create(self.api, self.base + f"/payments/{payment['id']}/refunds", self.owner, {"amount_minor": amount, "reason": "Khách trả bớt gói", "request_key": key})
        decided = self.api.post(self.base + f"/refunds/{asked['id']}/decide", headers=self.owner["headers"], json={"decision": "approve", "expected_version": 1})
        assert decided.status_code == 200, decided.text
        return asked["id"]


@pytest.fixture
def shop(api, agency):
    owner, base, _ = agency
    return Shop(api, owner, base)


def test_a_signed_callback_books_the_payment_and_the_refund_once_and_the_books_reconcile(shop, monkeypatch):
    """The whole signal: a failed charge put the subscription in debt; the callback pays it, replays add nothing, the approved
    refund is recorded from its own callback, and the reconciliation names what is open until nothing is."""
    failed = shop.api.post(shop.base + f"/invoices/{shop.invoice['id']}/payments", headers=shop.owner["headers"],
                           json={"amount_minor": 199000, "simulated_outcome": "failed", "request_key": "first-try"})
    assert failed.status_code == 201 and shop.subscription()["status"] == "past_due"
    paid = shop.got("payment", "evt-pay")
    assert shop.send("payment", "evt-pay").status_code == 200  # the same delivery again
    before = shop.read()
    assert [(i["event_id"], i["state"], i["invoice_number"]) for i in before["items"]] == [(paid, "ready", 1)]
    assert (before["reconciliation"]["balanced"], before["reconciliation"]["difference_minor"]) == (False, 199000)
    # The provider has taken the money already: booking must never ask a gateway to charge.
    monkeypatch.setattr(billing_payments, "GATEWAY", None)
    first = shop.settle(paid)
    assert first.status_code == 200 and first.json() == {"results": [{"event_id": paid, "state": "recorded", "reason": ""}]}, first.text
    assert shop.settle(paid).json() == first.json() and shop.send("payment", "evt-pay").status_code == 200
    booked = [p for p in shop.payments() if p["status"] == "succeeded"]
    assert [(p["invoice_id"], p["amount_minor"], p["reference"]) for p in booked] == [(shop.invoice["id"], 199000, "PAY-1")]
    assert shop.invoice_now()["status"] == "paid" and shop.subscription()["status"] == "active"
    now = shop.read()
    assert now["items"] == [] and now["reconciliation"]["balanced"] and now["reconciliation"]["difference_minor"] == 0
    assert (now["reconciliation"]["invoiced_minor"], now["reconciliation"]["payments_minor"], now["reconciliation"]["owed_minor"]) == (199000, 199000, 0)
    refund = shop.approved_refund(50000, "refund-one")
    back = shop.got("refund", "evt-back", amount=50000)
    assert shop.settle(back).json()["results"][0]["state"] == "recorded" and shop.settle(back).json()["results"][0]["state"] == "recorded"
    (held,) = [r for p in shop.payments() for r in p["refunds"]]
    assert (held["id"], held["status"], held["record_reference"], held["version"]) == (refund, "recorded", "RF-1", 3)
    assert shop.invoice_now()["status"] == "open"
    end = shop.read()["reconciliation"]
    assert end["balanced"] and (end["refunds_minor"], end["owed_minor"], end["difference_minor"]) == (50000, 50000, 0)
    assert [i["event_id"] for i in shop.read()["done"]] == [back, paid]


def test_every_callback_that_does_not_fit_is_booked_nowhere_and_waits_with_its_reason(shop):
    wrong = {"evt-amount": dict(amount=198999, payment_ref="P-a"), "evt-currency": dict(currency="USD", payment_ref="P-b"),
             "evt-customer": dict(customer_ref="somebody-else", payment_ref="P-c"), "evt-invoice": dict(invoice_ref="INV-none", payment_ref="P-d")}
    ids = [shop.got("payment", event, **changes) for event, changes in wrong.items()]
    ids.append(shop.got("refund", "evt-early", amount=1000))
    reasons = {"evt-amount": "amount", "evt-currency": "currency", "evt-customer": "customer", "evt-invoice": "invoice_unknown", "evt-early": "refund_early"}
    assert shop.waiting() == reasons
    answer = shop.settle(*ids)
    assert {r["state"] for r in answer.json()["results"]} == {"problem"} and shop.payments() == []
    assert shop.invoice_now()["status"] == "open" and shop.waiting() == reasons
    # The payment arrives after its refund; the second callback of the same payment, a second charge and one with other content stay out.
    good, twin = shop.got("payment", "evt-good"), shop.got("payment", "evt-twin")
    extra, other = shop.got("payment", "evt-extra", payment_ref="PAY-2"), shop.got("payment", "evt-other", amount=5)
    assert {k: v for k, v in shop.waiting().items() if k not in wrong} == {
        "evt-early": "refund_early", "evt-good": "ready", "evt-twin": "duplicate", "evt-extra": "invoice_paid", "evt-other": "conflict"}
    assert [r["state"] for r in shop.settle(good, twin, extra, other).json()["results"]] == ["recorded", "problem", "problem", "problem"]
    assert [p["reference"] for p in shop.payments()] == ["PAY-1"]
    # A refund nobody approved, then one larger than the payment; the approved one of the same amount is booked, its twin is not.
    assert shop.waiting()["evt-early"] == "refund_not_approved"
    shop.got("refund", "evt-huge", amount=199001, refund_ref="RF-9")
    assert shop.waiting()["evt-huge"] == "refund_too_large"
    shop.approved_refund(1000, "refund-early")
    again = shop.got("refund", "evt-early-again", amount=1000)
    assert [r["state"] for r in shop.settle(ids[-1], again).json()["results"]] == ["recorded", "problem"]
    assert [r["status"] for p in shop.payments() for r in p["refunds"]] == ["recorded"] and shop.waiting()["evt-early-again"] == "duplicate"


def test_a_person_works_the_list_off_and_the_explained_difference_stays_named(shop):
    bad = shop.got("payment", "evt-short", amount=100, payment_ref="P-short")
    assert shop.close(bad, "currency").status_code == 409  # the reason read is not the reason now
    closed = shop.close(bad, "amount")
    assert closed.status_code == 200 and closed.json()["state"] == "closed", closed.text
    assert shop.close(bad, "amount").json() == closed.json() and shop.close(bad, "amount", note="khác").status_code == 409
    seen = shop.read()
    assert seen["items"] == [] and seen["done"][0]["note"].startswith("Đã gọi") and seen["done"][0]["closed_by"] == shop.owner["id"]
    book = seen["reconciliation"]
    assert book["balanced"] and (book["difference_minor"], book["explained_minor"]) == (0, 100)
    assert [(line["reason"], line["amount_minor"], line["explained"]) for line in book["lines"]] == [("amount", 100, True)]
    # A closed payment is not booked by a second callback that says the same; a corrected one is.
    twin = shop.got("payment", "evt-short-2", amount=100, payment_ref="P-short")
    assert shop.waiting() == {"evt-short-2": "duplicate"} and shop.settle(twin, bad).json()["results"][1]["state"] == "closed"
    right = shop.got("payment", "evt-right", payment_ref="P-short")
    assert shop.settle(right).json()["results"][0]["state"] == "recorded"
    assert shop.close(right, "ready").status_code == 409 and len(shop.payments()) == 1


def test_closing_the_second_callback_never_takes_the_payment_itself_off_the_books(shop):
    """A person works the list first and books later: the callback that says it again is closed, the payment still waits."""
    good, twin = shop.got("payment", "evt-good"), shop.got("payment", "evt-twin")
    assert shop.close(twin, "duplicate", note="Cổng gửi hai lần").status_code == 200
    assert shop.waiting() == {"evt-good": "ready"} and shop.read()["reconciliation"]["difference_minor"] == 199000
    assert [r["state"] for r in shop.settle(good, twin).json()["results"]] == ["recorded", "closed"]
    assert [p["reference"] for p in shop.payments()] == ["PAY-1"] and shop.read()["reconciliation"]["balanced"]


def test_one_refund_of_the_provider_is_recorded_once_whatever_payment_a_callback_names(shop):
    shop.settle(shop.got("payment", "evt-pay"))
    shop.approved_refund(50000, "first")
    assert shop.settle(shop.got("refund", "evt-back", amount=50000)).json()["results"][0]["state"] == "recorded"
    # The refund opened the invoice again and a second payment covers it; now the same refund id comes back on that payment.
    assert shop.settle(shop.got("payment", "evt-pay-2", amount=50000, payment_ref="PAY-2")).json()["results"][0]["state"] == "recorded"
    waiting = shop.approved_refund(50000, "second", of="PAY-2")
    again = shop.got("refund", "evt-back-2", amount=50000, payment_ref="PAY-2")
    assert shop.waiting() == {"evt-back-2": "conflict"}
    assert shop.settle(again).json()["results"][0]["state"] == "problem"
    refunds = {r["id"]: r["status"] for p in shop.payments() for r in p["refunds"]}
    assert refunds.pop(waiting) == "approved" and list(refunds.values()) == ["recorded"]
    assert shop.invoice_now()["status"] == "paid"


def test_a_refund_that_names_another_customer_currency_or_invoice_is_recorded_nowhere(shop):
    shop.settle(shop.got("payment", "evt-pay"))
    shop.approved_refund(700, "approved")
    wrong = {"customer": {"customer_ref": "somebody-else"}, "currency": {"currency": "USD"}, "invoice_unknown": {"invoice_ref": "INV-none"},
             "refund_early": {"payment_ref": "PAY-none"}, "refund_not_approved": {"amount": 699}}
    ids = [shop.got("refund", reason, **({"amount": 700, "refund_ref": "RF-" + reason} | changes)) for reason, changes in wrong.items()]
    assert shop.waiting() == {reason: reason for reason in wrong}
    assert {r["state"] for r in shop.settle(*ids).json()["results"]} == {"problem"}
    assert [r["status"] for p in shop.payments() for r in p["refunds"]] == ["approved"]


def test_a_refund_recorded_by_hand_without_a_callback_is_named_until_the_provider_confirms_it(shop):
    shop.settle(shop.got("payment", "evt-pay"))
    refund = shop.approved_refund(700, "by-hand")
    recorded = shop.api.post(shop.base + f"/refunds/{refund}/record", headers=shop.owner["headers"], json={"reference": "RF-hand", "expected_version": 2})
    assert recorded.status_code == 200, recorded.text
    book = shop.read()["reconciliation"]
    assert not book["balanced"] and [(line["reason"], line["amount_minor"]) for line in book["lines"]] == [("refund_unconfirmed", 700)]
    shop.got("refund", "evt-hand", amount=700, refund_ref="RF-hand")
    assert shop.read()["reconciliation"]["balanced"] and shop.waiting() == {}


def test_a_callback_carries_every_field_in_its_own_shape_and_the_plain_invoice_event_is_no_payment(shop):
    for changes in ({"payment_ref": "PAY 1"}, {"payment_ref": "x" * 81}, {"customer_ref": None}, {"amount": 1.5}, {"amount": "199000"}, {"amount": 0}, {"refund_ref": "RF"}):
        assert shop.send("payment", "evt-bad", **changes).status_code == 422, changes
    plain = {"id": "evt-plain", "type": "invoice", "amount": 199000, "currency": "VND", "invoice_ref": shop.invoice["id"]}
    assert deliver(shop.api, plain, endpoint=shop.endpoint["id"], secret=shop.endpoint["secret"], provider=PROVIDER).status_code == 201
    seen = shop.read()
    assert seen["items"] == [] and seen["reconciliation"]["balanced"]
    assert shop.send("payment", "evt-pay").status_code == 201
    assert shop.send("payment", "evt-pay", amount=5).status_code == 409


def test_only_administrators_of_the_tenant_read_settle_and_close(shop, api, agency):
    owner, base, ((alice, _), _) = agency
    paid = shop.got("payment", "evt-pay")
    admin = staff(api, base, owner, "Admin", "admin")
    clinic = account(api, "Clinic")
    theirs = Shop(api, clinic, "/api/tenants/" + clinic["tenant"])
    # The provider of the clinic names an invoice of the agency: unknown there, and nothing moves here.
    theirs.got("payment", "evt-cross", invoice_ref=shop.invoice["id"])
    assert theirs.waiting() == {"evt-cross": "invoice_unknown"}
    for actor in (alice, clinic, staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Viewer", "viewer")):
        assert api.get(shop.base + "/callbacks", headers=actor["headers"]).status_code == 404
        assert shop.settle(paid, actor=actor).status_code == 404 and shop.close(paid, "ready", actor=actor).status_code == 404
    assert theirs.settle(paid).status_code == 404 and theirs.close(paid, "ready").status_code == 404
    assert shop.payments() == [] and shop.settle(paid, actor=admin).json()["results"][0]["state"] == "recorded"
    assert shop.payments()[0]["created_by"] == admin["id"]
    assert shop.settle().status_code == 422
    forged = api.post(shop.base + f"/invoices/{shop.invoice['id']}/payments", headers=owner["headers"],
                      json={"amount_minor": 1, "simulated_outcome": "succeeded", "request_key": "callback:mine"})
    assert forged.status_code == 422, forged.text


def test_a_subscription_that_does_not_follow_its_invoices_is_named(shop):
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        pytest.skip("the runtime role cannot move the subscription by hand")
    with Session(bind) as db:
        db.execute(text("UPDATE subscriptions SET status='past_due', version=version+1 WHERE tenant_id=:t"), {"t": shop.owner["tenant"]})
        db.commit()
    book = shop.read()["reconciliation"]
    assert not book["balanced"] and [line["reason"] for line in book["lines"]] == ["subscription_status"]


def test_an_invoice_whose_state_does_not_follow_its_money_is_named(shop):
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        pytest.skip("the runtime role cannot move an invoice by hand")
    with Session(bind) as db:
        db.execute(text("DROP TRIGGER billing_invoice_step"))
        db.execute(text("UPDATE billing_invoices SET status='paid', paid_at=created_at, version=version+1 WHERE id=:i"), {"i": shop.invoice["id"]})
        db.commit()
    book = shop.read()["reconciliation"]
    assert not book["balanced"] and [(line["reason"], line["amount_minor"], line["invoice_number"]) for line in book["lines"]] == [("invoice_status", -199000, 1)]
