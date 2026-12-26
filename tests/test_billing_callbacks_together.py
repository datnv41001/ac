"""WF-24 «Replay callback không thu hai lần» when two people press at the same moment: the books hold one payment and one refund."""
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from test_billing_callbacks import shop  # noqa: F401
from test_billing_payments import staff


def together(shop, work, actors):  # noqa: F811
    with ThreadPoolExecutor(len(actors)) as pool:  # the SQLite arm holds one connection, so it takes them in turn
        return list((map if isinstance(shop.api, TestClient) else pool.map)(work, actors))


def test_two_people_who_book_the_same_callback_together_record_the_money_once(shop, api, agency):  # noqa: F811
    owner, base, _ = agency
    actors = [owner, staff(api, base, owner, "Second", "admin")] * 3
    paid = shop.got("payment", "evt-pay")
    second = shop.got("payment", "evt-pay-again")  # a second delivery with an id of its own names the same money
    answers = together(shop, lambda actor: shop.settle(paid, second, actor=actor), actors)
    assert [a.status_code for a in answers] == [200] * len(actors), [a.text for a in answers]
    assert all({r["event_id"]: r["state"] for r in a.json()["results"]}[paid] == "recorded" for a in answers)
    booked = [p for p in shop.payments() if p["status"] == "succeeded"]
    assert [(p["amount_minor"], p["reference"]) for p in booked] == [(shop.invoice["total_minor"], "PAY-1")]
    shop.approved_refund(50000, "one-refund")
    back = shop.got("refund", "evt-back", amount=50000)
    answers = together(shop, lambda actor: shop.settle(back, actor=actor), actors)
    assert {a.json()["results"][0]["state"] for a in answers} == {"recorded"}, [a.text for a in answers]
    (held,) = [r for p in shop.payments() for r in p["refunds"]]
    assert (held["status"], held["version"]) == ("recorded", 3)
    assert shop.read()["reconciliation"]["refunds_minor"] == 50000
