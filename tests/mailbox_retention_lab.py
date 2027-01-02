"""R71-01 on the real clock: how long the mailbox, and what lies below it, keeps a raw answer.

Not part of the default suite (about ten minutes). Synthetic data in a disposable PostgreSQL container:
  AMC_TEST_PG=1 AMC_MAILBOX_EVIDENCE=<folder> python -m pytest -q tests/mailbox_retention_lab.py
The lease is the shortest one the product accepts: model timeout 5 s + 20 s."""

import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from secrets import token_hex
from statistics import median

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from app.mailbox_retention import EVERY, GRACE, remaining, sweep
from app.pool_dispatch import consume
from app.pool_worker import report
from test_mailbox_retention import end_lease, has_text, stored

pytestmark = pytest.mark.skipif(os.getenv("AMC_TEST_PG") != "1", reason="requires disposable PostgreSQL")
TIMEOUT, LEASE = 5, 25
CONTAINER = os.getenv("AMC_LAB_CONTAINER", "amc-auto-pg")


def record(name, facts):
    folder = Path(os.environ["AMC_MAILBOX_EVIDENCE"])
    folder.mkdir(parents=True, exist_ok=True)
    (folder / (name + ".json")).write_text(json.dumps(facts, indent=2, default=str) + "\n", encoding="utf-8")


@pytest.fixture()
def lab():
    from app.main import app
    from pool_lab import Lab, lab_client

    with lab_client(app) as api:
        lab = Lab(api, os.environ["AMC_MIGRATION_DSN"])
        lab.config = replace(lab.config, timeout=TIMEOUT)
        try:
            yield lab
        finally:
            # Not close(): the sign-in of the two owners has expired by the end of the long cases.
            lab.owner.execute("update amc_ops.agencies set enabled=false where tenant=any(%s)", ([lab.x["tenant"], lab.y["tenant"]],))
            lab.release_connections()


def process(lab, module="app.mailbox_retention"):
    info = conninfo_to_dict(lab.logins[0][1])
    url = f"postgresql+psycopg://{info['user']}:{info['password']}@{info['host']}:{info['port']}/{info['dbname']}"
    return subprocess.Popen([sys.executable, "-m", module], env=os.environ | {"AMC_DISPATCH_URL": url, "AMC_MODEL_TIMEOUT": str(TIMEOUT),
                            "AMC_LOCAL_MODEL_URL": "http://localhost/v1"}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def due_now(lab):
    for worker in lab.workers:
        worker.take()
    lab.owner.execute("update workforce_runs set ready_at=clock_timestamp() where state='queued' and id=any(%s)", (lab.runs,))


def mail(lab, text, jobs=2):
    """One worker reports, the other one takes its envelope and never answers."""
    due_now(lab)
    for _ in range(jobs):
        assert lab.dispatch()
    taken = [(w, job) for w in lab.workers if (job := w.take())]
    assert len(taken) == jobs
    assert report(taken[0][0].conn, taken[0][1], [{"plan": "SYNTHETIC-RAW " + text}, 50, 16])
    return [job["id"] for _, job in taken]


def since(lab, attempt):
    return lab.owner.execute("""select extract(epoch from clock_timestamp()-started)::float,
        extract(epoch from clock_timestamp()-deadline)::float from amc_ops.attempts where id=%s""", (attempt,)).fetchone()


def until_cleared(lab, attempts, limit):
    seen, began = {}, time.monotonic()
    while len(seen) < len(attempts) and time.monotonic() - began < limit:
        for attempt in attempts:
            if attempt not in seen and not has_text(lab, attempt):
                age, past = since(lab, attempt)
                seen[attempt] = {"after_offer_s": round(age, 2), "after_lease_end_s": round(past, 2)}
        time.sleep(0.2)
    return list(seen.values())


def settle(lab):
    while consume(lab.bind, lab.config):
        pass


def test_stopped_dispatcher(lab):
    attempts = mail(lab, token_hex(40))
    time.sleep(LEASE + GRACE + EVERY + 30)
    without = [{"has_text": has_text(lab, a), "after_lease_end_s": round(since(lab, a)[1], 1)} for a in attempts]
    assert all(row["has_text"] for row in without)
    clearing = process(lab)
    try:
        late_start = until_cleared(lab, attempts, 30)
        rounds = []
        for pause in (0, 11, 19):
            settle(lab)
            time.sleep(pause)
            rounds.append(until_cleared(lab, mail(lab, token_hex(40)), LEASE + GRACE + EVERY + 20))
    finally:
        clearing.kill()
        clearing.wait(10)
    record("stopped", {"lease_s": LEASE, "grace_s": GRACE, "every_s": EVERY, "nobody_clears": without,
                       "process_started_late": late_start, "rounds": rounds})
    assert len(late_start) == 2 and all(len(group) == 2 for group in rounds)
    assert max(row["after_lease_end_s"] for group in rounds for row in group) <= GRACE + EVERY + 2


def test_knowledge_lock_held_past_the_lease():
    from agency_fixtures import postgres_api
    from knowledge_fixtures import accepted
    from product_guide_fixtures import activate_guide, guide_case
    from test_product_guide_fence import content_offer
    from test_product_guide_mailbox import CONTROLLED

    with postgres_api() as api, guide_case(api) as ctx:
        activate_guide(api, ctx)
        run = accepted(api.post(ctx["start_guide"], headers=ctx["recipient"]["headers"], json=ctx["guide_request"]))["run_id"]
        lab = ctx["lab"]
        lab.config = replace(lab.config, timeout=TIMEOUT)
        worker = content_offer(lab, run)
        job = worker.take()
        assert report(worker.conn, job, CONTROLLED)
        polls = deferred = 0
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as hung:
            # One of the rows the fence asks for without waiting, as an open human change would hold it.
            hung.execute("select id from campaigns where id=%s for update", (ctx["scope"]["campaign_id"],))
            began = time.monotonic()
            while stored(lab, job["id"])[0] != "closed" and time.monotonic() - began < LEASE + 30:
                polls += 1
                deferred += not lab.consume()
                time.sleep(0.5)
            age, past = since(lab, job["id"])
            held = stored(lab, job["id"])
            hung.rollback()
        record("knowledge-lock", {"lease_s": LEASE, "polls": polls, "deferred": deferred, "closed_while_lock_was_held": held[0] == "closed",
                                  "after_offer_s": round(age, 2), "after_lease_end_s": round(past, 2)})
        assert held == ("closed", {}, None) and deferred > 5 and 0 <= past < 5


def test_rows_held_by_another_session(lab):
    attempts = mail(lab, token_hex(40))
    runs = [r[0] for r in lab.owner.execute("select run from amc_ops.attempts where id=any(%s::uuid[])", (attempts,))]
    with psycopg.connect(lab.dsn) as hung:
        hung.execute("select id from workforce_runs where id=any(%s) for update", (runs,))
        dispatcher, clearing = process(lab, "app.pool_dispatch"), process(lab)
        try:
            run_held = until_cleared(lab, attempts, LEASE + GRACE + EVERY + 40)
            states = [stored(lab, a)[0] for a in attempts]
            dispatcher_alive = dispatcher.poll() is None
        finally:
            for p in (dispatcher, clearing):
                p.kill()
                p.wait(10)
            hung.rollback()
    settle(lab)
    attempts = mail(lab, token_hex(40))
    for attempt in attempts:
        end_lease(lab, attempt)
    with psycopg.connect(lab.dsn) as hung:
        hung.execute("select id from amc_ops.attempts where id=any(%s::uuid[]) for update", (attempts,))
        began = time.monotonic()
        skipped = sweep(lab.bind)
        waited = round(time.monotonic() - began, 2)
        hung.rollback()
    after = sweep(lab.bind)
    record("row-locks", {"runs_held": run_held, "dispatcher_alive_at_the_end": dispatcher_alive, "status_while_held": states,
                         "mail_rows_held": skipped, "pass_with_two_held_rows_s": waited, "next_pass": after})
    assert dispatcher_alive and len(run_held) == 2
    assert skipped == {"cleared": 0, "busy": 2} and after == {"cleared": 2, "busy": 0}


def test_every_worker_reports_at_once():
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine

    from agency_fixtures import account
    from app.main import app
    from pool_lab import Lab, Worker, lab_client
    from test_workforce import call_model

    size = 12

    class Crowd(Lab):
        def configure(self, admin, ceiling, enabled=True):
            self.api.put(f"/api/tenants/{admin['tenant']}/operations/budget", headers=admin["headers"],
                         json={"capacity": size, "ceiling": ceiling, "enabled": enabled}).raise_for_status()

        def setup(self, api):
            _, scheduler = self.login("amc_dispatch")
            self.bind = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(scheduler))
            for _ in range(size):
                _, dsn = self.login("amc_pool_worker")
                self.workers.append(Worker(psycopg.connect(dsn, autocommit=True)))
            self.x = self.y = account(api, "Crowd")
            self.configure(self.x, 10**6)
            for i in range(size):
                subnet = token_hex(4)  # every campaign team signs up from its own address; the quotas stay on
                self.api = TestClient(app, client=(f"2001:db8:{subnet[:4]}:{subnet[4:]}::1", 50000))
                self.seed(f"N{i}", self.x)
            self.api = api

    with lab_client(app) as api:
        lab = Crowd(api, os.environ["AMC_MIGRATION_DSN"])
        lab.config = replace(lab.config, timeout=60)
        try:
            def fill():
                due_now(lab)
                offers = 0
                while lab.dispatch():
                    offers += 1
                jobs = [(w, job) for w in lab.workers if (job := w.take())]
                assert len(jobs) == offers == size
                for w, job in jobs:
                    assert report(w.conn, job, [{"plan": "SYNTHETIC-RAW " + token_hex(2000)}, 50, 16])
                return [job["id"] for _, job in jobs]

            ids = fill()
            began = time.monotonic()
            settle(lab)
            drained = round(time.monotonic() - began, 3)
            assert not any(has_text(lab, a) for a in ids)
            ids = fill()
            for a in ids:
                end_lease(lab, a)
            began = time.monotonic()
            passed = sweep(lab.bind)
            one_pass = round(time.monotonic() - began, 3)
            settle(lab)

            # Workers answer as fast as they are fed; one dispatcher loop, as in the product.
            stop, waits = threading.Event(), []
            due_now(lab)

            def dispatcher():
                while not stop.is_set():
                    if not lab.consume() and not lab.dispatch():
                        time.sleep(0.05)

            def answer(worker):
                with psycopg.connect(lab.dsn, autocommit=True) as eye:
                    while not stop.is_set():
                        job = worker.take()
                        if not job:
                            time.sleep(0.05)
                            continue
                        assert report(worker.conn, job, call_model(None, job["body"]))
                        sent = time.monotonic()
                        while eye.execute("select status from amc_ops.attempts where id=%s", (job["id"],)).fetchone()[0] != "closed":
                            if stop.is_set():
                                return
                            time.sleep(0.02)
                        waits.append(time.monotonic() - sent)

            with ThreadPoolExecutor(size + 1) as pool:
                work = [pool.submit(dispatcher), *(pool.submit(answer, w) for w in lab.workers)]
                end = time.monotonic() + 90
                while time.monotonic() < end and not all(s in ("awaiting_qa", "failed") for s in lab.states()):
                    time.sleep(0.5)
                stop.set()
                for w in work:
                    w.result(timeout=30)
            record("overload", {"workers": size, "all_reported_then_dispatcher_returns_s": drained, "one_clearing_pass": passed,
                                "one_clearing_pass_s": one_pass, "answers_under_load": len(waits), "answer_to_closed_median_s": round(median(waits), 3),
                                "answer_to_closed_max_s": round(max(waits), 3), "end_states": sorted(set(lab.states()))})
            assert passed == {"cleared": size, "busy": 0} and len(waits) >= size
        finally:
            lab.close()


def test_what_lies_below_the_table_and_in_a_copy(lab):
    mark = token_hex(32)
    text = mark + token_hex(3000)  # random, so PostgreSQL stores it uncompressed and the mark can be searched as bytes
    attempts = mail(lab, text)
    raw, owner = attempts[0], lab.owner
    user, name = owner.info.user, owner.info.dbname
    tool = ["docker", "exec", CONTAINER]
    toast = owner.execute("select reltoastrelid::regclass::text from pg_class where oid='amc_ops.attempts'::regclass").fetchone()[0]

    def in_file(relation):
        return bool(owner.execute("select position(%s::bytea in pg_read_binary_file(pg_relation_filepath(%s::regclass)))",
                                  (mark.encode(), relation)).fetchone()[0])

    def wal():
        names = [r[0] for r in owner.execute("select name from pg_ls_waldir() where name ~ '^[0-9A-F]{24}$' order by modification desc limit 12")]
        return sum(owner.execute("select coalesce(position(%s::bytea in pg_read_binary_file('pg_wal/'||%s,0,16777216,true)),0)>0",
                                 (mark.encode(), n)).fetchone()[0] for n in names)

    def stage(label):
        owner.execute("checkpoint")
        dump = subprocess.run([*tool, "pg_dump", "-U", user, "-t", "amc_ops.attempts", "--data-only", name], capture_output=True, check=True)
        return {"at": label, "select": has_text(lab, raw), "table_file": in_file("amc_ops.attempts"), "toast_file": in_file(toast),
                "wal_segments_with_it": wal(), "new_logical_copy": mark.encode() in dump.stdout}

    stages = [stage("answer waits in the mailbox")]
    restored = f"{name}_restored"
    archive = f"/tmp/{restored}.dump"
    try:
        subprocess.run([*tool, "pg_dump", "-U", user, "-Fc", "-f", archive, name], check=True, capture_output=True)
        for attempt in attempts:
            end_lease(lab, attempt)
        assert sweep(lab.bind)["cleared"] == 2
        stages.append(stage("cleared"))
        owner.execute("vacuum amc_ops.attempts")
        stages.append(stage("then VACUUM"))
        owner.execute("select pg_switch_wal()")
        owner.execute("checkpoint")
        stages.append(stage("then a new WAL segment and two checkpoints"))
        owner.execute("vacuum full amc_ops.attempts")
        stages.append(stage("then VACUUM FULL, which rewrites the table"))
        subprocess.run([*tool, "createdb", "-U", user, restored], check=True, capture_output=True)
        subprocess.run([*tool, "pg_restore", "-U", user, "--single-transaction", "--exit-on-error", "-d", restored, archive], check=True, capture_output=True)
        with psycopg.connect(make_conninfo(lab.dsn, dbname=restored), autocommit=True) as copy:
            found = copy.execute("select status,position(%s in result::text)>0 from amc_ops.attempts where id=%s", (mark, raw)).fetchone()
            waiting = copy.execute("select count(*) from workforce_runs where state in ('queued','running') and execution_mode='pool'").fetchone()[0]
    finally:
        subprocess.run([*tool, "dropdb", "-U", user, "--if-exists", "--force", restored], capture_output=True)
        subprocess.run([*tool, "rm", "-f", archive], capture_output=True)
    settings = dict(owner.execute("""select name,setting||coalesce(' '||unit,'') from pg_settings where name in
        ('archive_mode','wal_level','max_wal_size','min_wal_size','wal_keep_size','wal_recycle','checkpoint_timeout','autovacuum_vacuum_threshold',
         'autovacuum_vacuum_scale_factor','log_min_error_statement','log_parameter_max_length_on_error','log_statement','server_version')""").fetchall())
    shown = owner.execute("select count(*) from pg_stat_activity where pid<>pg_backend_pid() and position(%s in query)>0", (mark,)).fetchone()[0]
    record("below-sql", {"stages": stages, "restored_copy": {"status": found[0], "raw_answer_present": found[1], "open_pool_runs": waiting},
                         "sessions_showing_it": shown, "settings": settings, "remaining": remaining(lab.bind)})
    assert stages[0]["select"] and stages[0]["new_logical_copy"] and found[1]
    assert not any(s["select"] or s["new_logical_copy"] for s in stages[1:])
