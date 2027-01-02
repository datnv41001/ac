"""R71-01: how long raw answers and envelopes stay when the dispatcher is stopped, blocked or behind.

Real PostgreSQL logins and row locks. Leases are ended by moving their two clock columns; the run on the
real clock, the copies and the bytes below SQL are in tests/mailbox_retention_lab.py."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest
from sqlalchemy.exc import ProgrammingError

from app.mailbox_retention import remainder

needs_pg = pytest.mark.skipif(os.getenv("AMC_TEST_PG") != "1", reason="requires disposable PostgreSQL")
RAW = "SYNTHETIC-RAW-ANSWER " * 20


def envelope(**extra):
    return {"max_tokens": 50, "messages": [{"role": "user", "content": "synthetic"}]} | extra


def test_only_two_checked_counts_survive_the_clearing():
    assert remainder(envelope(), [{"text": RAW}, 40, 12]) == ({"max_tokens": 50}, [None, 40, 12])
    for counts in ([True, 12], [0, 12], [40, 51], [40, "12"], [10**6, 12], [None, None]):
        assert remainder(envelope(), [{"text": RAW}, *counts]) == ({"max_tokens": 50}, None)
    for shape in (None, {"text": RAW}, [RAW], RAW):
        assert remainder(envelope(), shape) == ({"max_tokens": 50}, None)
    local = {"local_adapter": "guide", "messages": [RAW]}
    assert remainder(local, [{"text": RAW}, 0, 0]) == ({"local_adapter": "guide"}, [None, 0, 0])
    assert remainder(local, [RAW, "raw text", 0]) == ({"local_adapter": "guide"}, None)


@pytest.fixture()
def lab(request):
    from app.main import app
    from pool_lab import Lab, lab_client

    with lab_client(app) as api:
        lab = Lab(api, os.environ["AMC_MIGRATION_DSN"], getattr(request, "param", "linear"))
        try:
            assert all(w.take() is None for w in lab.workers)
            yield lab
        finally:
            lab.close()


def reported(lab, jobs=2):
    from app.pool_worker import report

    for worker in lab.workers:
        worker.take()  # says that it is still there
    for _ in range(jobs):
        assert lab.dispatch()
    taken = [(worker, job) for worker in lab.workers if (job := worker.take())]
    assert len(taken) == jobs
    for worker, job in taken:
        assert report(worker.conn, job, [{"plan": RAW, "assignments": {}, "source_ids": ["S1"]}, 50, 16])
    return taken


def end_lease(lab, attempt, seconds=3600):
    lab.owner.execute("update amc_ops.attempts set deadline=clock_timestamp()-make_interval(secs=>%s) where id=%s", (seconds, attempt))
    lab.owner.execute("update workforce_runs set ready_at=clock_timestamp()-make_interval(secs=>%s) where lease=%s", (seconds, attempt))


def stored(lab, attempt):
    return lab.owner.execute("select status,body,result from amc_ops.attempts where id=%s", (attempt,)).fetchone()


def has_text(lab, attempt):
    _, body, result = stored(lab, attempt)
    return "messages" in body or "SYNTHETIC-RAW" in json.dumps(result)


def books(lab, attempt):
    return lab.owner.execute(
        """select r.state,r.lease,r.attempts,r.reserved_microusd,r.journal::text,a.status,a.reserved,
           (select jsonb_agg(to_jsonb(l) order by l.seq) from amc_ops.ledger l where l.id=a.id)
           from amc_ops.attempts a join workforce_runs r on r.id=a.run where a.id=%s""", (attempt,)).fetchone()


@needs_pg
def test_a_stopped_dispatcher_no_longer_keeps_the_text_and_still_closes_the_attempt_later(lab):
    from app.mailbox_retention import remaining, sweep

    (_, expired), (_, living) = reported(lab)
    end_lease(lab, expired["id"])
    before = books(lab, expired["id"])
    assert has_text(lab, expired["id"]) and remaining(lab.bind)["longest_past_lease_seconds"] >= 3600
    assert sweep(lab.bind) == {"cleared": 1, "busy": 0}
    assert not has_text(lab, expired["id"]) and has_text(lab, living["id"])  # a live lease is never touched
    assert stored(lab, expired["id"])[2] == [None, 50, 16]
    assert books(lab, expired["id"]) == before
    assert sweep(lab.bind) == {"cleared": 0, "busy": 0}
    # The dispatcher is back: same end as without the clearing, and the work is offered again.
    while lab.consume():
        pass
    assert stored(lab, expired["id"]) == ("closed", {}, None)
    after = books(lab, expired["id"])
    assert after[0] == "queued" and after[1] is None and [e["event"] for e in after[-1]] == ["hold"]
    assert remaining(lab.bind) == {"with_text": 0, "longest_past_lease_seconds": 0}


@needs_pg
def test_every_stage_of_an_expired_attempt_is_cleared_and_keeps_its_own_accounting(lab):
    from app.mailbox_retention import sweep
    from app.pool_worker import report

    assert lab.dispatch(reserve=700) and lab.dispatch(reserve=700)
    worker = lab.workers[0]
    job = worker.take()
    sent = job["id"]
    offered, = lab.owner.execute("select id::text from amc_ops.attempts where status='offered' and run=any(%s)", (lab.runs,)).fetchone()
    for attempt in (offered, sent):
        end_lease(lab, attempt)
    assert sweep(lab.bind) == {"cleared": 2, "busy": 0}
    assert not report(worker.conn, job, [{"plan": RAW}, 50, 16])  # a late answer cannot refill the row
    assert all(w.take() is None for w in lab.workers)  # an emptied offer is not handed out
    assert not has_text(lab, offered) and not has_text(lab, sent)
    while lab.consume():
        pass
    events = {a: [r[0] for r in lab.owner.execute("select event from amc_ops.ledger where id=%s order by seq", (a,))] for a in (offered, sent)}
    assert events == {offered: ["hold", "unsent"], sent: ["hold"]}


@needs_pg
def test_inside_the_grace_the_text_is_left_to_the_dispatcher(lab):
    from app.mailbox_retention import GRACE, sweep

    ((_, job),) = reported(lab, 1)
    end_lease(lab, job["id"], GRACE - 20)
    assert sweep(lab.bind) == {"cleared": 0, "busy": 0} and has_text(lab, job["id"])
    end_lease(lab, job["id"], GRACE + 1)
    assert sweep(lab.bind) == {"cleared": 1, "busy": 0}


@needs_pg
def test_a_right_that_was_taken_and_given_back_within_the_lease_keeps_the_work(lab):
    from app.mailbox_retention import sweep

    ((_, job),) = reported(lab, 1)
    operator, tenant = lab.owner.execute("select operator,tenant from amc_ops.attempts where id=%s", (job["id"],)).fetchone()
    lab.owner.execute("update memberships set role='admin' where (tenant_id,user_id)=(%s,%s)", (tenant, operator))
    assert lab.owner.execute("select amc_ops.live(%s)", (job["id"],)).fetchone() == (False,)
    assert sweep(lab.bind) == {"cleared": 0, "busy": 0} and has_text(lab, job["id"])
    lab.owner.execute("update memberships set role='editor' where (tenant_id,user_id)=(%s,%s)", (tenant, operator))
    assert lab.owner.execute("select amc_ops.live(%s)", (job["id"],)).fetchone() == (True,)


@needs_pg
def test_one_session_holding_a_run_delays_that_run_only(lab):
    from app.mailbox_retention import sweep

    (_, stuck), (_, free) = reported(lab)
    for attempt in (stuck["id"], free["id"]):
        end_lease(lab, attempt)
    lab.owner.execute("update amc_ops.attempts set started=started-interval '1 minute' where id=%s", (stuck["id"],))  # first in the queue
    with psycopg.connect(lab.dsn) as hung, ThreadPoolExecutor(1) as pool:
        hung.execute("select id from workforce_runs where id=%s for update", (stuck["run"],))
        try:
            assert pool.submit(lab.consume).result(timeout=15)
            assert stored(lab, free["id"])[0] == "closed" and stored(lab, stuck["id"])[0] == "reported"
            assert not pool.submit(lab.consume).result(timeout=15)
            assert sweep(lab.bind) == {"cleared": 1, "busy": 0} and not has_text(lab, stuck["id"])
        finally:
            hung.rollback()
    assert lab.consume() and stored(lab, stuck["id"])[0] == "closed"


@needs_pg
def test_a_live_report_of_a_held_run_waits_and_is_used_when_the_run_is_free(lab):
    (_, stuck), (_, free) = reported(lab)
    lab.owner.execute("update amc_ops.attempts set started=started-interval '1 minute' where id=%s", (stuck["id"],))
    with psycopg.connect(lab.dsn) as hung, ThreadPoolExecutor(1) as pool:
        hung.execute("select id from workforce_runs where id=%s for update", (stuck["run"],))
        try:
            assert pool.submit(lab.consume).result(timeout=15)
            assert stored(lab, free["id"])[0] == "closed"
            assert stored(lab, stuck["id"])[0] == "reported" and has_text(lab, stuck["id"])
        finally:
            hung.rollback()
    assert lab.consume() and stored(lab, stuck["id"]) == ("closed", {}, None)
    # The held report was read, not dropped as expired: its usage is in the books.
    assert [e["event"] for e in books(lab, stuck["id"])[-1]] == ["hold", "usage"]


@needs_pg
@pytest.mark.parametrize("lab", ["linear", "diamond-v1"], indirect=True)
def test_a_queued_run_that_somebody_holds_does_not_stop_the_offers_behind_it(lab):
    first, = lab.owner.execute("select run from amc_ops.candidates() where run=any(%s) limit 1", (lab.runs,)).fetchone()
    with psycopg.connect(lab.dsn) as hung, ThreadPoolExecutor(1) as pool:
        hung.execute("select id from workforce_runs where id=%s for update", (first,))
        try:
            assert pool.submit(lab.dispatch).result(timeout=20)
        finally:
            hung.rollback()
    offered = lab.owner.execute("select run from amc_ops.attempts where status='offered' and run=any(%s)", (lab.runs,)).fetchall()
    assert offered and (first,) not in offered


@needs_pg
def test_the_clearing_does_not_wait_for_the_scheduler_lock(lab):
    from app.mailbox_retention import sweep

    ((_, job),) = reported(lab, 1)
    end_lease(lab, job["id"])
    with psycopg.connect(lab.dsn) as hung, ThreadPoolExecutor(1) as pool:
        hung.execute("select pg_advisory_xact_lock(4197832742)")
        try:
            waiting = pool.submit(lab.consume)
            assert sweep(lab.bind) == {"cleared": 1, "busy": 0} and not waiting.done()
        finally:
            hung.rollback()
        assert waiting.result(timeout=15)
    assert stored(lab, job["id"]) == ("closed", {}, None)


@needs_pg
def test_a_row_somebody_holds_is_reported_as_busy_and_cleared_in_the_next_pass(lab):
    from app.mailbox_retention import sweep

    ((_, job),) = reported(lab, 1)
    end_lease(lab, job["id"])
    with psycopg.connect(lab.dsn) as hung:
        hung.execute("select id from amc_ops.attempts where id=%s for update", (job["id"],))
        assert sweep(lab.bind) == {"cleared": 0, "busy": 1} and has_text(lab, job["id"])
        hung.rollback()
    assert sweep(lab.bind) == {"cleared": 1, "busy": 0}


@needs_pg
def test_dispatcher_and_clearing_at_the_same_moment_close_each_attempt_once(lab):
    from app.mailbox_retention import sweep

    jobs = reported(lab)
    for _, job in jobs:
        end_lease(lab, job["id"])
    with ThreadPoolExecutor(4) as pool:
        work = [pool.submit(f, *a) for f, a in ((lab.consume, ()), (sweep, (lab.bind,)), (lab.consume, ()), (sweep, (lab.bind,)))]
        for w in work:
            w.result(timeout=30)
    while lab.consume():
        pass
    for _, job in jobs:
        assert stored(lab, job["id"]) == ("closed", {}, None)
        assert [e["event"] for e in books(lab, job["id"])[-1]] == ["hold"]


@needs_pg
def test_neither_a_worker_nor_the_api_may_clear_the_mailbox(lab):
    from app.database import engine
    from app.mailbox_retention import sweep

    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        lab.workers[0].conn.execute("update amc_ops.attempts set body='{}'")
    with pytest.raises(ProgrammingError):
        sweep(engine)


@needs_pg
def test_the_command_prints_counts_and_never_text_or_address(lab):
    ((_, job),) = reported(lab, 1)
    end_lease(lab, job["id"])
    name, dsn = lab.logins[0]
    info = psycopg.conninfo.conninfo_to_dict(dsn)
    url = f"postgresql+psycopg://{info['user']}:{info['password']}@{info['host']}:{info['port']}/{info['dbname']}"
    done = subprocess.run([sys.executable, "-m", "app.mailbox_retention", "--once"], env=os.environ | {"AMC_DISPATCH_URL": url},
                          capture_output=True, text=True, timeout=60)
    shown = (done.stdout + done.stderr).replace(info["password"], "<password>")
    assert done.returncode == 0, shown[-400:]
    assert json.loads(done.stdout) == {"cleared": 1, "busy": 0, "with_text": 0, "longest_past_lease_seconds": 0}
    assert shown == done.stdout + done.stderr and "SYNTHETIC-RAW" not in shown and name not in shown


@needs_pg
@pytest.mark.parametrize("step", ["director", "content"])
def test_the_measured_cost_of_a_withdrawn_guide_survives_the_clearing(step):
    from agency_fixtures import postgres_api
    from app.mailbox_retention import sweep
    from app.pool_worker import report, run_job
    from knowledge_fixtures import accepted
    from product_guide_fixtures import activate_guide, guide_case
    from test_product_guide_fence import content_offer, withdraw_authority
    from test_product_guide_mailbox import CONTROLLED, assert_no_guide

    with postgres_api() as api, guide_case(api) as ctx:
        activate_guide(api, ctx)
        run = accepted(api.post(ctx["start_guide"], headers=ctx["recipient"]["headers"], json=ctx["guide_request"]))["run_id"]
        lab = ctx["lab"]
        if step == "content":
            worker, answer = content_offer(lab, run), [CONTROLLED[0], 900, 12]  # more than the emptied envelope alone would allow
            job = worker.take()
        else:
            worker = lab.workers[0]
            worker.take()
            assert lab.dispatch()
            job = worker.take()
            answer = run_job(lab.config, job["body"])
        assert job["run"] == run and report(worker.conn, job, answer)
        withdraw_authority(api, ctx, "source")
        end_lease(lab, job["id"])
        assert sweep(lab.bind) == {"cleared": 1, "busy": 0}
        status, body, result = stored(lab, job["id"])
        assert status == "reported" and set(body) <= {"cleared_at", "local_adapter", "max_tokens"} and result == [None, *answer[1:]]
        assert lab.consume()
        assert lab.owner.execute("select status,body,result,outcome,input_tokens,output_tokens from amc_ops.attempts where id=%s", (job["id"],)).fetchone() == (
            "closed", {}, None, "guide_authority_changed", *answer[1:])
        assert [r[0] for r in lab.owner.execute("select event from amc_ops.ledger where id=%s order by seq", (job["id"],))] == ["hold", "usage"]
        if step == "content":
            assert_no_guide(lab, run, ctx["scope"]["campaign_id"])
