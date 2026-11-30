"""One signed Marketing inquiry through consultation, assignment and internal Sales acceptance."""

import json
import os
import socket
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Barrier
from time import monotonic
from uuid import uuid4

from app import c3_assets
from app.knowledge_store import canonical, digest
from agency_fixtures import account, create, postgres_api
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted
from identity_fixtures import invite_member
from test_claim_desk import reader
from test_registry import PG, pool as registry_pool
from test_storyboard_distribution import run_connected_distribution

pool = registry_pool


def instant():
    return datetime.now(timezone.utc).isoformat()


def export(name, data):
    if folder := os.getenv("AMC_SALES_JOURNEY"):
        path = Path(folder) / (name + ".json")
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")


def grant(api, desk, owner, actor, role):
    return accepted(
        api.post(
            desk + "/grants",
            headers=owner["headers"],
            json={
                "key": uuid4().hex,
                "subject": actor["id"],
                "role": role,
                "expected_revision": 0,
                "enabled": True,
            },
        )
    )


def transition(plan, inquiry, step, revision, **fields):
    common = {"request_id": uuid4().hex, "plan_id": plan, "rfq_id": inquiry, "expected_revision": revision, "occurred_at": instant()}
    return common | ({"kind": step} if step == "consultation" else {"kind": "sales", "step": step}) | fields


class Journey:
    def __init__(self, lab, owner, operator, plan, first):
        self.api, self.lab, self.owner, self.operator = lab.api, lab, owner, operator
        self.plan, self.ident = plan["id"], first["entity_id"]
        self.scope = {k: first["value"]["landing_source"][k] for k in ("tenant_id", "client_id", "brand_id", "campaign_id")}
        self.base = "/api/tenants/" + owner["tenant"]
        self.root = self.base + "/campaigns/" + self.scope["campaign_id"]
        self.desk = self.root + "/business-desk"
        self.sellers = [reader(self.api, owner, "viewer") for _ in range(2)]
        self.grants = [grant(self.api, self.desk, owner, actor, "sales_recipient") for actor in self.sellers]
        self.events, self.checks = [first], []

    def sales(self, step, revision, **fields):
        return transition(self.plan, self.ident, step, revision, **fields)

    def post(self, actor, role, payload, desk=None):
        return self.api.post((desk or self.desk) + "/" + role + "/decisions", headers=actor["headers"], json=payload)

    def inbox(self, seller):
        return accepted(self.api.get(self.desk + "/sales_recipient/inbox", headers=seller["headers"]))["items"]

    def state(self):
        return accepted(self.api.get(self.root + "/sandbox", headers=self.owner["headers"], params={"measurement_plan_id": self.plan}))

    def count(self):
        return self.lab.owner.execute("SELECT count(*) FROM knowledge_commands WHERE operation IN ('campaign_sandbox_v1','campaign_sandbox_v2')").fetchone()[0]

    def deny(self, case, send, expected):
        before = self.count()
        reply = send()
        detail = reply.json().get("detail")
        if isinstance(detail, list):  # Keep the rejected fields and rule; do not copy arbitrary inputs from an error.
            detail = [{"field": list(e["loc"]), "rule": e["type"]} for e in detail]
        row = {"case": case, "http": reply.status_code, "detail": detail, "journal_delta": self.count() - before}
        self.checks.append(row)
        assert reply.status_code == expected and row["journal_delta"] == 0, row

    def append(self, actor, role, payload):
        event = accepted(self.post(actor, role, payload))
        assert event["actor"] == actor["id"] and event["desk_role"] == role
        assert event["entity_id"] == self.ident and event["plan_id"] == self.plan
        self.events.append(event)
        return event


def lost_consultation_response(j, seller, body):
    """Abandon a real loopback connection; discover commit from a separate authenticated read."""
    role = "sales_recipient"
    before = j.count()
    with postgres_api() as http:
        url = http.base_url
        request = http.build_request("POST", j.desk + "/" + role + "/decisions", headers=seller["headers"], json=body)
        with socket.create_connection((url.host, url.port), timeout=5) as conn:
            headers = b"\r\n".join(k + b": " + v for k, v in request.headers.raw)
            conn.sendall(b"POST " + request.url.raw_path + b" HTTP/1.1\r\n" + headers + b"\r\n\r\n" + request.content)
            # Choose the after-commit failure window. The writer never receives or parses the response.
            deadline = monotonic() + 10
            while True:
                state = j.inbox(seller)[0]["value"]
                if state["revision"] == body["expected_revision"] + 1:
                    break
                assert monotonic() < deadline, "No independently observed commit while the TCP response remained unread"
        assert state["feedback"][-1]["text"] == body["note"] and j.count() == before + 1
        journal = [event for event in j.state()["receipts"] if event["entity_id"] == j.ident]
        appended = max(journal, key=lambda e: e["sequence"])
        replay = accepted(http.post(j.desk + "/" + role + "/decisions", headers=seller["headers"], json=body))
    assert replay["id"] == appended["id"] and replay["value"] == state and j.count() == before + 1
    j.events.append(replay)
    j.checks.append(
        {
            "case": "lost_response_tcp_replay",
            "request_id": body["request_id"],
            "receipt": replay["id"],
            "response_bytes_read_before_close": 0,
            "observed_revision_before_replay": state["revision"],
            "additional_rows": 0,
        }
    )
    return replay


def competing_accepts(j, seller, rev):
    """Hold the same scope lock at a third session until both signed requests demonstrably wait in PG."""
    args = [j.sales("accept", rev, reason=reason) for reason in ("Reviewed corrected quantity, site and request.", "Second tab, same assigned request.")]
    before = j.count()
    release = Barrier(3)

    def caller(body):
        release.wait(timeout=15)
        return j.post(seller, "sales_recipient", body)

    with ThreadPoolExecutor(max_workers=2) as threads:
        db = j.lab.owner
        with db.transaction():
            key = "k22:" + ":".join(j.scope[k] for k in ("tenant_id", "client_id", "brand_id"))
            db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,22))", (key,))
            pending = [threads.submit(caller, body) for body in args]
            release.wait(timeout=15)
            deadline = monotonic() + 10
            while True:
                waiting = db.execute(
                    "SELECT w.pid,w.virtualtransaction FROM pg_locks h JOIN pg_locks w "
                    "USING(locktype,database,classid,objid,objsubid) WHERE h.pid=pg_backend_pid() AND "
                    "h.locktype='advisory' AND h.granted AND NOT w.granted ORDER BY w.pid"
                ).fetchall()
                if len(waiting) == 2:
                    break
                assert monotonic() < deadline, f"Expected two real blocked PostgreSQL requests, observed {waiting}"
        replies = [future.result(timeout=15) for future in pending]
    assert sorted(r.status_code for r in replies) == [200, 409] and j.count() == before + 1
    winner = next(i for i, reply in enumerate(replies) if reply.is_success)
    receipt = accepted(replies[winner])
    assert receipt["value"]["revision"] == rev + 1 and receipt["step"] == "accept"
    j.events.append(receipt)
    # Repeat the winning key after the conflicting transaction has settled.
    replay = accepted(j.post(seller, "sales_recipient", args[winner]))
    assert replay == receipt and j.count() == before + 1
    j.checks.extend(
        [
            {
                "case": "concurrent_accepts",
                "staged_waiters": [dict(pid=p, virtual_transaction=v) for p, v in waiting],
                "requests": [
                    {
                        "request_id": cmd["request_id"],
                        "expected_revision": rev,
                        "http": response.status_code,
                        "receipt_or_denial": response.json().get("id") or response.json()["detail"],
                    }
                    for cmd, response in zip(args, replies, strict=True)
                ],
                "journal_delta": 1,
            },
            {
                "case": "winning_accept_replay",
                "request_id": args[winner]["request_id"],
                "receipt": receipt["id"],
                "same_response": replay == receipt,
                "additional_rows": 0,
            },
        ]
    )
    return receipt


def scope_and_terms(j, plan, first):
    api, owner = j.api, j.owner
    case = CASES[0] | {"moq": "7"}
    client, brand = j.scope["client_id"], j.scope["brand_id"]
    brand_b = create(api, j.base + "/brands", owner, {"client_id": client, "name": "Other synthetic RFQ brand"})["id"]
    foreign_client = create(api, j.base + "/clients", owner, {"name": "Unsigned terms fixture"})["id"]
    foreign_brand = create(api, j.base + "/brands", owner, {"client_id": foreign_client, "name": "Unsigned RFQ brand"})["id"]
    buyer = account(api, "UnsignedTermsBuyer")
    invite_member(api, j.base, owner["headers"], buyer["headers"], email=buyer["email"], role="client_viewer", client_id=foreign_client)

    def campaign(bid):
        return create(
            api,
            j.base + "/campaigns",
            owner,
            {"brand_id": bid, "name": "Separate synthetic RFQ", "objective": "Qualify desk scope", "brief": "Test-only comparison scope"},
        )["id"]

    same_brand = campaign(brand)
    different_brand = campaign(brand_b)
    foreign_campaign = campaign(foreign_brand)
    cmd = j.sales("refer", 1, assignee_id=j.sellers[0]["id"])
    control_scopes = []
    for label, cid in (("wrong_client", foreign_campaign), ("wrong_brand", different_brand), ("wrong_campaign", same_brand)):
        desk = j.base + "/campaigns/" + cid + "/business-desk"
        grant(api, desk, owner, j.operator, "marketing_operator")
        assert accepted(api.get(desk + "/marketing_operator/inbox", headers=j.operator["headers"]))["items"] == []
        j.deny(label, lambda: j.post(j.operator, "marketing_operator", cmd, desk), 404)
        control_scopes.append({"case": label, "campaign_id": cid, "client_id": foreign_client if label == "wrong_client" else client})
    j.deny("foreign_tenant_session", lambda: j.post(j.lab.y, "marketing_operator", cmd), 404)
    # Authorize the source material for a second plan but deliberately leave the commercial plan itself unsigned.
    [manifest], _ = prepare_inputs(api, owner, buyer, foreign_client, foreign_brand, foreign_campaign, case, workflows=(c3_assets.LANDING,))
    draft_root = j.base + "/campaigns/" + foreign_campaign
    draft = accepted(
        api.post(
            draft_root + "/engine/plans",
            headers=owner["headers"],
            json={
                "key": uuid4().hex,
                "expected_revision": 0,
                "target_outcome": case["kpi"],
                "budget_vnd": 1000,
                "duration_days": 2,
                "manifest_ids": [manifest["id"]],
            },
        )
    )
    assert draft["intake_contract"]["qualification"]["minimum_order_quantities"] == ["7"]
    planner = accepted(api.get(draft_root + "/engine/planner", headers=owner["headers"]))
    assert next(p for p in planner["revisions"] if p["id"] == draft["id"])["approval"] is None
    raw = {
        "kind": "rfq",
        "request_id": uuid4().hex,
        "rfq_id": "unsigned-plan-control",
        "plan_id": draft["id"],
        "product_id": draft["product_id"],
        "unit": draft["selling_unit"],
        "quantity": "7",
        "contact_purpose": "quote_request",
        "occurred_at": instant(),
    }
    j.deny("unsigned_commercial_plan", lambda: api.post(draft_root + "/sandbox/commands", headers=owner["headers"], json=raw), 409)
    raw.update(plan_id=plan["id"], product_id=plan["product_id"])
    endpoint = j.root + "/sandbox/commands"
    for name, change, code in [
        ("wrong_selling_unit", {"unit": "kg"}, 409),
        ("fractional_box", {"quantity": "2.5"}, 409),
        ("negative_quantity", {"quantity": "-1"}, 422),
        ("zero_quantity", {"quantity": "0"}, 422),
        ("duplicate_inquiry_new_key", {"rfq_id": first["entity_id"]}, 409),
    ]:
        j.deny(name, lambda: api.post(endpoint, headers=owner["headers"], json=raw | change | {"request_id": uuid4().hex}), code)
    return {
        "separate_scopes": control_scopes,
        "unsigned_terms": {"plan": draft["id"], "digest": draft["digest"], "approved": False, "moq": ["7"], "campaign": foreign_campaign},
    }


def check_journey(lab, owner, operator, proposed, plan, visit, first, initial_metric, contract):
    j = Journey(lab, owner, operator, plan, first)
    seller, replacement = j.sellers
    route, sales = "marketing_operator", "sales_recipient"
    val = first["value"]
    source = val["landing_source"]
    assert source == visit["value"]["landing_source"] and visit["entity_id"] == val["session_id"]
    assert source["intake_contract_digest"] == contract["digest"] and contract["qualification"]["minimum_order_quantities"] == ["5"]
    assert plan["digest"] == digest(canonical({k: v for k, v in proposed.items() if k != "digest"})) == source["plan_digest"]
    assert plan["approval"]["receipt"] and plan["intake_contract"] == contract
    assert val["state"] == "received" and val["quantity"] == "1" and val["missing"] == ["commercial_moq"]
    assert val["contact_purpose"] == contract["consent"]["purpose"] == "quote_request" and val["unit"] == contract["unit"] == "box"
    assert val["intake"]["consent"] == {"granted": True, "purpose": "quote_request"}
    assert initial_metric["qualified_rfqs"] == initial_metric["sales_accepted"] == initial_metric["orders"] == 0
    controls = scope_and_terms(j, plan, first)
    j.deny("assign_below_moq", lambda: j.post(operator, route, j.sales("assign", 1, assignee_id=seller["id"])), 409)
    referral = j.sales("refer", 1, assignee_id=seller["id"])
    referred = j.append(operator, route, referral)
    assert referred["value"]["state"] == "consulting"
    journal_size = j.count()
    assert accepted(j.post(operator, route, referral)) == referred and j.count() == journal_size
    j.checks.append({"case": "identical_duplicate", "request_id": referral["request_id"], "receipt": referred["id"], "additional_rows": 0})
    j.deny("duplicate_changed_payload", lambda: j.post(operator, route, referral | {"reason": "Changed instructions"}), 409)
    for step in ("accept", "quote", "order"):
        j.deny("wrong_state_consulting_" + step, lambda: j.post(seller, sales, j.sales(step, 2, reason="Synthetic control.")), 409)
    observed = j.sales("consultation", 2, quantity="2", note="Two boxes requested. No exception has been approved.")
    j.deny("wrong_assignee", lambda: j.post(replacement, sales, observed), 404)
    j.deny("unapproved_moq_exception", lambda: j.post(seller, sales, observed | {"override_moq": True}), 422)
    still = lost_consultation_response(j, seller, observed)
    assert still["value"]["missing"] == ["commercial_moq"] and still["value"]["state"] == "consulting"
    j.append(operator, route, j.sales("reassign", 3, assignee_id=replacement["id"], reason="Transfer this consultation to the second assigned staff member."))
    assert j.inbox(seller) == [] and j.inbox(replacement)[0]["value"]["id"] == j.ident
    j.deny("former_assignee_replay", lambda: j.post(seller, sales, observed), 404)
    ready = j.append(
        replacement,
        sales,
        j.sales("consultation", 4, quantity="5", location="Synthetic receiving bay B", note="Buyer now requests five boxes at receiving bay B."),
    )
    assert ready["value"]["state"] == "awaiting_assignment" and ready["value"]["quantity"] == "5" and ready["value"]["missing"] == []
    assert not any(ready["value"][k] for k in ("sales_accepted", "quoted", "ordered", "confirmed"))
    qualified = j.state()["intake_measurement"]
    assert qualified["qualified_rfqs"] == 1 and qualified["sales_accepted"] == qualified["orders"] == qualified["quotes_issued"] == 0
    j.deny("stale_route_revision", lambda: j.post(operator, route, j.sales("assign", 4, assignee_id=replacement["id"])), 409)
    assign = j.sales("assign", 5, assignee_id=replacement["id"])
    j.deny("earlier_valid_state", lambda: j.post(operator, route, assign | {"occurred_at": val["occurred_at"]}), 409)
    j.deny("future_event", lambda: j.post(operator, route, assign | {"occurred_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()}), 409)
    assigned = j.append(operator, route, assign)
    assert assigned["value"]["state"] == "assigned" and not assigned["value"]["sales_accepted"]
    acceptance = competing_accepts(j, replacement, 6)
    assert acceptance["value"]["sales_accepted"] and acceptance["value"]["state"] == "accepted"
    final = j.state()
    metric = final["intake_measurement"]
    assert metric["landing_visits"] == metric["valid_submissions"] == metric["inquiries"] == metric["qualified_rfqs"] == metric["sales_accepted"] == 1
    assert metric["manual_requests"] == metric["quotes_issued"] == metric["orders"] == metric["confirmed_revenue_vnd"] == 0
    assert not any(acceptance["value"][key] for key in ("quoted", "ordered", "confirmed", "gross_vnd"))
    assert plan["measurement_plan"].get("primary") is None and "primary_measurement" not in final["optimization"]["evidence"]
    stored = [e for e in final["receipts"] if e["entity_id"] == j.ident]
    assert [e["id"] for e in sorted(stored, key=lambda e: e["sequence"])] == [e["id"] for e in j.events]
    for rev, event in enumerate(j.events, 1):
        v = event["value"]
        assert event["campaign_id"] == j.scope["campaign_id"] and event["plan_id"] == j.plan and event["entity_id"] == j.ident
        assert v["revision"] == rev and v["session_id"] == visit["entity_id"] and v["landing_source"] == source
        assert v["unit"] == "box" and v["product_id"] == plan["product_id"] and v["minimum_order_quantities"] == ["5"]
        assert v["intake"] == val["intake"] and v["contact_purpose"] == "quote_request"
    export(
        "journey",
        {
            "scope": j.scope,
            "inquiry": j.ident,
            "visit": visit,
            "events": j.events,
            "grants": j.grants,
            "plan": {
                "id": j.plan,
                "revision": plan["revision"],
                "digest": plan["digest"],
                "approval": plan["approval"],
                "product_id": plan["product_id"],
                "selling_unit": plan["selling_unit"],
                "landing_manifest": plan["manifests"]["landing"],
            },
            "intake_contract": contract,
            "measurement": {"received": initial_metric, "ready": qualified, "accepted": metric, "primary": None},
        },
    )
    # A separate control inquiry preserves the terminal state of the reviewed journey.
    unsubscribe(j, seller)
    export("negative-matrix", {"scope": j.scope, "inquiry": j.ident, "checks": j.checks, "controls": controls})


def unsubscribe(j, seller):
    sandbox = j.root + "/sandbox/commands"
    ident = "withdrawal-" + uuid4().hex
    plan = j.plan
    received = accepted(
        j.api.post(
            sandbox,
            headers=j.owner["headers"],
            json={
                "kind": "rfq",
                "request_id": uuid4().hex,
                "plan_id": plan,
                "rfq_id": ident,
                "product_id": j.events[0]["value"]["product_id"],
                "unit": "box",
                "quantity": "1",
                "location": "Synthetic withdrawal control",
                "required_date": datetime.now(timezone.utc).date().isoformat(),
                "contact_purpose": "quote_request",
                "occurred_at": instant(),
            },
        )
    )

    def cmd(step, rev, **extra):
        return transition(plan, ident, step, rev, **extra)

    def route(body):
        return j.post(j.operator, "marketing_operator", body)

    ref = accepted(route(cmd("refer", 1, assignee_id=seller["id"])))
    ready = accepted(j.post(seller, "sales_recipient", cmd("consultation", 2, quantity="5", note="Five boxes confirmed before withdrawal.")))
    withdrawal = cmd("cancel", 3, reason="Buyer withdrew the inquiry and consent to follow up.")

    def denied():
        return j.post(seller, "sales_recipient", withdrawal)

    j.deny("non_coordinator_withdrawal", denied, 404)
    cancelled = accepted(route(withdrawal))
    assert cancelled["value"]["state"] == "cancelled" and cancelled["value"]["feedback"][-1]["text"] == withdrawal["reason"]
    j.deny("assign_after_consent_withdrawn", lambda: route(cmd("assign", 4, assignee_id=seller["id"])), 409)
    j.deny("consult_after_consent_withdrawn", lambda: j.post(seller, "sales_recipient", cmd("consultation", 4, note="Late update.")), 409)
    j.checks.append(
        {
            "case": "withdrawal_receipts",
            "separate_inquiry": ident,
            "receipt_ids": [event["id"] for event in [received, ref, ready, cancelled]],
            "terminal_state": cancelled["value"]["state"],
            "original_consent_purpose": cancelled["value"]["contact_purpose"],
            "withdrawal_feedback": cancelled["value"]["feedback"][-1],
            "sales_accepted": cancelled["value"]["sales_accepted"],
        }
    )


@PG
def test_scoped_rfq_from_marketing_to_sales_acceptance(pool):
    run_connected_distribution(pool, 2, inspect_intake=check_journey)
