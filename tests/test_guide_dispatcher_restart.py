"""A fresh dispatcher consumes a revoked report after the previous process exits before commit."""

import json
import multiprocessing
import os
from pathlib import Path

import psycopg
import pytest
from sqlalchemy import create_engine, event, text

from agency_fixtures import postgres_api
from app.pool_dispatch import consume
from app.pool_worker import report
from knowledge_fixtures import accepted
from product_guide_fixtures import activate_guide, guide_case
from test_product_guide_fence import content_offer, withdraw_authority
from test_product_guide_mailbox import CONTROLLED, assert_no_guide, mailbox


def consume_in_child(dsn, config, worker, attempt, interrupt, output):
    engine = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(dsn))

    @event.listens_for(engine, "commit", once=True)
    def observe_before_commit(conn):
        state = conn.execute(text(
            "select pg_backend_pid(),status,result is null,body='{}'::jsonb "
            "from amc_ops.attempts where id=:attempt"
        ), {"attempt": attempt}).one()
        output.send({"process": os.getpid(), "backend": state[0], "status": state[1],
                     "result_cleared": state[2], "envelope_cleared": state[3]})
        if interrupt:
            # Bypass connection teardown and let PostgreSQL roll back the uncommitted close.
            os._exit(71)

    assert consume(engine, config, worker_names=[worker])
    engine.dispose()


def dispatch_process(dsn, config, worker, attempt, *, interrupt):
    context = multiprocessing.get_context("spawn")
    reader, writer = context.Pipe(duplex=False)
    process = context.Process(target=consume_in_child, args=(dsn, config, worker, attempt, interrupt, writer))
    process.start()
    writer.close()
    try:
        process.join(30)
        assert process.exitcode == (71 if interrupt else 0)
        assert reader.poll()
        observation = reader.recv()
        assert observation["status"] == "closed" and observation["result_cleared"] and observation["envelope_cleared"]
        return observation
    finally:
        if process.is_alive():
            process.kill()
            process.join(10)
        reader.close()
        process.close()


@pytest.mark.skipif(os.getenv("AMC_TEST_PG") != "1", reason="Requires a disposable PostgreSQL database")
def test_revoked_report_survives_interrupted_consume():
    with postgres_api() as api, guide_case(api) as ctx:
        activate_guide(api, ctx)
        start = accepted(api.post(ctx["start_guide"], headers=ctx["recipient"]["headers"], json=ctx["guide_request"]))
        lab, run = ctx["lab"], start["run_id"]
        worker = content_offer(lab, run)
        job = worker.take()
        assert job and job["run"] == run and report(worker.conn, job, CONTROLLED)
        attempt = job["id"]
        withdraw_authority(api, ctx, "source")
        assert mailbox(lab, attempt) == ("reported", CONTROLLED)
        # Only the dispatcher login created by this test lab goes to the consumer.
        args = (lab.logins[0][1], lab.config, lab.worker_name, attempt)
        crashed = dispatch_process(*args, interrupt=True)
        assert mailbox(lab, attempt) == ("reported", CONTROLLED)
        ledger_query = "select event, held, spent from amc_ops.ledger where id=%s order by seq"
        assert lab.owner.execute(ledger_query, (attempt,)).fetchall() == [("hold", 0, 0)]
        resumed = dispatch_process(*args, interrupt=False)
        assert crashed["process"] != resumed["process"] and crashed["backend"] != resumed["backend"]
        assert mailbox(lab, attempt) == ("closed", None)
        closed = lab.owner.execute(
            "select body,input_tokens,output_tokens,outcome from amc_ops.attempts where id=%s", (attempt,)
        ).fetchone()
        assert closed == ({}, 110, 12, "guide_authority_changed")
        assert assert_no_guide(lab, run, ctx["scope"]["campaign_id"]) == ("failed", "guide_authority_changed", None)
        assert not consume(lab.bind, lab.config, worker_names=[lab.worker_name])
        ledger = lab.owner.execute(ledger_query, (attempt,)).fetchall()
        assert ledger == [("hold", 0, 0), ("usage", 0, 0)]
        if path := os.getenv("AMC_GUIDE_RESTART_EVIDENCE"):
            evidence = {"run": run, "attempt": attempt, "postgres_version_num": lab.owner.info.server_version,
                        "interrupted_before_commit": crashed, "crash_exit_code": 71,
                        "after_crash": {"status": "reported", "raw_present": True, "ledger_events": ["hold"]},
                        "resumed_before_commit": resumed, "resumed_exit_code": 0,
                        "after_restart": {"status": "closed", "result": None, "body": {}, "outcome": closed[3],
                                          "input_tokens": closed[1], "output_tokens": closed[2], "lease": None,
                                          "content_checkpoints": 0, "guides": 0, "ledger": ledger, "repeat_consume": False}}
            Path(path).write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
