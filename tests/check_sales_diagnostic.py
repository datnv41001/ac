"""Observe the original R64 Sales referral unchanged, then try two denials on a separate synthetic inquiry."""

import argparse
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest

ROOT = Path(__file__).resolve().parents[1]
CASE = "tests/test_production_studios.py::test_restricted_production[False]"


def now():
    return datetime.now(timezone.utc)


def clocks(db):
    before = now()
    pg = db.execute("SELECT clock_timestamp()").fetchone()[0]
    after = now()
    return {
        "process_before": before.isoformat(),
        "postgres": pg.isoformat(),
        "process_after": after.isoformat(),
        "postgres_minus_process_ms_interval": [(pg - after).total_seconds() * 1000, (pg - before).total_seconds() * 1000],
    }


def event_proof(db, result):
    tid, client, brand, xid, written = db.execute(
        "SELECT tenant_id,client_id,brand_id,xmin::text,effective_at FROM knowledge_commands WHERE id=%s", (result["id"],)
    ).fetchone()
    return {k: result[k] for k in ("id", "recorded_at", "sequence", "entity_id", "plan_id", "campaign_id", "actor")} | {
        "tenant_id": tid,
        "client_id": client,
        "brand_id": brand,
        "inserting_postgres_xid": xid,
        "effective_at": written.isoformat(),
    }


def projection(row):
    return {k: row[k] for k in ("state", "revision", "last_event_at", "missing", "contact_purpose", "unit", "minimum_order_quantities", "quantity")}


def predicates(row, cmd):
    from app.campaign_operations_crm import FROM

    occurred = datetime.fromisoformat(cmd["occurred_at"])
    last = datetime.fromisoformat(row["last_event_at"])
    return {
        "current_state": row["state"],
        "expected_states": sorted(FROM[cmd["step"]]),
        "state_invalid": row["state"] not in FROM[cmd["step"]],
        "current_revision": row["revision"],
        "expected_revision": cmd["expected_revision"],
        "backdated": occurred < last,
        "occurred_minus_last_ms": (occurred - last).total_seconds() * 1000,
    }


def controls(api, operator, outsider, desk, create, natural, db):
    fresh = create()
    row = fresh["value"]
    assert row["id"] != natural["rfq_id"] and row["state"] == "received"
    path = desk + "/marketing_operator"

    def visible():
        r = api.get(path + "/inbox", headers=operator["headers"])
        r.raise_for_status()
        return next(x["value"] for x in r.json()["items"] if x["value"]["id"] == row["id"])

    def journal_count():
        return db.execute(
            "SELECT count(*) FROM knowledge_commands WHERE result->>'entity_id'=%s AND result->>'campaign_id'=%s", (row["id"], fresh["campaign_id"])
        ).fetchone()[0]

    before = visible()
    assert before == row
    access = api.get(desk + "/access", headers=operator["headers"])
    access.raise_for_status()
    assert "marketing_operator" in access.json()["roles"]
    count = journal_count()
    last = datetime.fromisoformat(row["last_event_at"])
    cases = []
    for step, at in (("refer", last - timedelta(microseconds=1)), ("assign", last)):
        cmd = natural | {"step": step, "rfq_id": row["id"], "request_id": uuid4().hex, "occurred_at": at.isoformat()}
        before_call = clocks(db)
        response = api.post(path + "/decisions", headers=operator["headers"], json=cmd)
        after_call = clocks(db)
        body = response.json()
        assert response.status_code == 409 and journal_count() == count
        after = visible()
        assert after == before
        check = predicates(after, cmd)
        assert (check["state_invalid"], check["backdated"]) == ((False, True) if step == "refer" else (True, False))
        cases.append(
            {
                "sent": cmd,
                "operator_inbox_after": projection(after),
                "observed_checks": check,
                "http": response.status_code,
                "denial": body,
                "clocks_before_call": before_call,
                "clocks_after_call": after_call,
                "journal_count_before_after": [count, journal_count()],
            }
        )
    outside = api.get(path + "/inbox", headers=outsider["headers"])
    assert outside.status_code in (403, 404)
    return {
        "intake": event_proof(db, fresh),
        "consent": row["intake"]["consent"],
        "operator_campaign_roles": access.json()["roles"],
        "scoped_inbox_http": 200,
        "other_client_inbox_http": outside.status_code,
        "other_client_inbox_response": outside.json(),
        "cases": cases,
        "same_error_body": cases[0]["denial"] == cases[1]["denial"],
    }


class SalesDiagnostic:
    def __init__(self, report, with_controls):
        self.report, self.with_controls = report, with_controls

    @pytest.fixture(autouse=True)
    def observe(self, monkeypatch):
        import consultation_fixtures

        original = consultation_fixtures.settle_inquiry

        def observed_journey(*args, pg):
            # The case upgrades a database of its own, so its address is known only when the journey starts.
            with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as db:
                assert db.info.host in {"localhost", "127.0.0.1", "::1"} and db.info.dbname.startswith("amc_test")
                db.execute("SET default_transaction_read_only=on")
                self.report["postgres_version_num"] = db.info.server_version
                return journey(db, *args, pg=pg)

        def journey(db, api, owner, buyer, other, operator, desk, sandbox, first, additional_inquiry, *, pg):
            assert pg
            intake, observed = {}, {}
            post = api.post

            def create(**answers):
                if intake:
                    return additional_inquiry(**answers)
                self.report["before_intake"] = clocks(db)
                receipt = additional_inquiry(**answers)
                intake["result"] = receipt
                return receipt

            def call(url, *args, **kwargs):
                cmd = kwargs.get("json") or {}
                if not intake or observed or cmd.get("step") != "refer" or cmd.get("rfq_id") != intake["result"]["entity_id"]:
                    return post(url, *args, **kwargs)
                # The fixture has already chosen its key, timestamp and source ID. Send its very next request verbatim.
                process_sent = now()
                response = post(url, *args, **kwargs)
                received = now()
                observed.update(command=cmd, received=response)
                row = intake["result"]["value"]
                body = response.json()
                self.report["natural"] = {
                    "command": dict(cmd),
                    "role": "marketing_operator",
                    "actor": operator["id"],
                    "response_http": response.status_code,
                    "process_sent": process_sent.isoformat(),
                    "process_received": received.isoformat(),
                    "after_response": clocks(db),
                    "scope_and_intake": event_proof(db, intake["result"]),
                    "intake_state": projection(row),
                    "consent": row["intake"]["consent"],
                    "predicates": predicates(row, cmd),
                    "receipt": event_proof(db, body) if response.is_success else None,
                    "accepted_state": projection(body["value"]) if response.is_success else None,
                    "denial": None if response.is_success else body,
                }
                return response

            try:
                with monkeypatch.context() as patch:
                    patch.setattr(api, "post", call)
                    return original(api, owner, buyer, other, operator, desk, sandbox, first, create, pg=pg)
            finally:
                if self.with_controls and "command" in observed:
                    # The historical natural command and its fixture execution are over before either control can run.
                    self.report["controlled"] = controls(api, operator, other, desk, additional_inquiry, observed["command"], db)

        monkeypatch.setattr(consultation_fixtures, "settle_inquiry", observed_journey)
        yield


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--controls", action="store_true")
    args = cli.parse_args()
    assert os.environ["AMC_TEST_PG"] == "1"
    sys.path.insert(0, str(ROOT))
    git = ["git", "-c", "safe.directory=" + ROOT.as_posix(), "-C", str(ROOT), "rev-parse"]
    state = {
        "platform": platform.system(),
        "case": CASE,
        "base": subprocess.check_output([*git, "HEAD"], text=True).strip(),
        "tree": subprocess.check_output([*git, "HEAD^{tree}"], text=True).strip(),
    }
    # Use a new output on every attempt, including failing attempts.
    with args.out.open("x", encoding="utf-8") as dest:
        try:
            status = pytest.main(["-q", "-p", "no:cacheprovider", "--tb=short", "--show-capture=no", CASE], plugins=[SalesDiagnostic(state, args.controls)])
            state["pytest_exit"] = int(status)
        finally:
            json.dump(state, dest, ensure_ascii=False, indent=2)
            dest.write("\n")
    sys.exit(status)
