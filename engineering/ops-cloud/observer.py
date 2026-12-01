"""Collect only complete samples. A closed database backend can retire between SQL and procfs."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
from threading import Lock
import time


from contract import admission, atomic, require
from diagnostics import StageStop, check, failure

SESSIONS = "select * from observer.sessions()"
COUNTERS = ("select pg_wal_lsn_diff(pg_current_wal_lsn(),%s)::bigint,pg_database_size(current_database()),"
            "temp_bytes from pg_stat_database where datname=current_database()")


@contextmanager
def step(name):
    try:
        yield
    except StageStop:
        raise
    except Exception as exc:
        diagnostic = failure("observer", exc)
        if diagnostic["code"] == "internal_error":
            diagnostic["code"] = "postgres_telemetry"
        diagnostic.update(observer_step=name)
        raise StageStop(check(diagnostic)) from None


class Observation:
    def __init__(self):
        self.lock = Lock()
        self.times = []
        self.failures = []

    def failed(self, diagnostic):
        with self.lock:
            self.failures.append(diagnostic)

    def faults(self):
        with self.lock:
            return self.failures.copy()

    def snapshot(self, *, fresh=False):
        with self.lock:
            if self.failures:
                raise StageStop(self.failures[0])
            if fresh:
                with step("freshness"):
                    require(self.times and 0 <= time.monotonic() - self.times[-1] < 2, "postgres_telemetry")
            return self.times.copy()

    def published(self, stamp):
        with self.lock, step("freshness"):
            require(not self.times or 0 < stamp - self.times[-1] < 2, "postgres_telemetry")
            require(0 <= time.monotonic() - stamp < 2, "postgres_telemetry")
            self.times.append(stamp)


def proc_metrics(pid, proc=Path("/proc"), ticks_per_second=None):
    entry = proc / str(pid)
    def stat():
        return (entry / "stat").read_text().rsplit(")", 1)[1].split()
    try:
        before = stat()
        status = dict(line.split(":", 1) for line in (entry / "status").read_text().splitlines())
        after = stat()
    except (FileNotFoundError, ProcessLookupError):
        return None
    # A zombie can retain stat/status without VmRSS. Start ticks distinguish reused PIDs.
    if before[19] != after[19] or any(state in {"Z", "X", "x"} for state in
                                       (before[0], status["State"].split()[0], after[0])):
        return None
    rss, high = (int(status[key].split()[0]) * 1024 for key in ("VmRSS", "VmHWM"))
    ticks = int(after[11]) + int(after[12])
    require(0 < rss <= high and ticks >= 0, "postgres_telemetry")
    return [pid, rss, high, ticks / (os.sysconf("SC_CLK_TCK") if ticks_per_second is None else ticks_per_second)]


class ChildSlot:
    """Serialize sampling with registration and deliberate retirement of each Popen instance."""
    def __init__(self):
        self.lock = Lock()
        self.current = None

    def register(self, process):
        with self.lock:
            require(self.current is None, "api_exit")
            self.current = process

    def retire(self, process):
        with self.lock:
            require(self.current is process, "api_exit")
            self.current = None
            require(process.poll() is None, "api_exit")

    def sample(self, reader):
        with self.lock, step("api_process"):
            p = self.current
            if p is None:
                return None
            require(p.poll() is None, "api_exit")
            row = reader(p.pid)
            require(row is not None, "postgres_telemetry")
            return row


def sample(conn, lsn, output, state, slot, root, resources, reader=proc_metrics):
    stamp, utc = time.monotonic(), time.time()
    with step("counters"):
        wal, size, temp = conn.execute(COUNTERS, (lsn,)).fetchone()
    with step("counters_write"):
        atomic(root / "db-counters.json", [wal, temp])
    with step("sessions"):
        sessions = conn.execute(SESSIONS).fetchall()
        backends = {s[0] for s in sessions}
        require(conn.info.backend_pid in backends, "postgres_telemetry")
    with step("resources"):
        host = resources()
        admission(host["ram"], min(host["free"].values()), size + temp + wal, 0)
    metrics = {}
    with step("required_process"):
        for pid in {1, os.getpid(), conn.info.backend_pid}:
            metrics[pid] = reader(pid)
            require(metrics[pid] is not None, "postgres_telemetry")
    child = slot.sample(reader)
    if child is not None:
        metrics[child[0]] = child
    required = sorted(metrics)
    retired = []
    with step("backend_process"):
        for pid in sorted(backends - metrics.keys()):
            row = reader(pid)
            if row is None:
                retired.append(pid)
            else:
                metrics[pid] = row
    if retired:
        with step("confirm_exit"):
            live = {s[0] for s in conn.execute(SESSIONS).fetchall()}
            require(live.isdisjoint(retired), "postgres_telemetry")
    row = dict(t=stamp, utc=utc, wal=wal, db=size, temp=temp, sessions=sessions, processes=list(metrics.values()),
               required_pids=required, retired_backends=retired)
    with step("write"):
        output.write(json.dumps(row, allow_nan=False) + "\n")
    with step("flush"):
        output.flush()
    state.published(stamp)
    return stamp


def observe(connect, lsn, root, resources, stop, state, slot):
    conn = output = None
    def report(fault):
        state.failed(fault.receipt)
        # The host supervisor can see a stale file before execute.py gets its next gate.
        if len(state.faults()) == 1:
            try:
                with step("persist"):
                    atomic(root / "observer-stop.json", fault.receipt)
            except StageStop as secondary:
                state.failed(secondary.receipt)
    try:
        with step("connect"):
            conn = connect()
        with step("open"):
            output = (root / "postgres.jsonl").open("x", encoding="utf8")
        while not stop.is_set():
            stamp = sample(conn, lsn, output, state, slot, root, resources)
            with step("schedule"):
                stop.wait(max(0, 1 - (time.monotonic() - stamp)))
    except StageStop as fault:
        report(fault)
    finally:
        for resource, name in ((output, "close_file"), (conn, "close_connection")):
            if resource is not None:
                try:
                    with step(name):
                        resource.close()
                except StageStop as fault:
                    report(fault)
