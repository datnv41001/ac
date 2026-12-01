"""Offline procfs, SQL, I/O and thread interleavings; no PostgreSQL service is started."""
import io
import json
import importlib
from pathlib import Path
from threading import Event, Thread

from types import SimpleNamespace
from unittest.mock import Mock, patch

import psycopg
import pytest

from contract import GIB, Stop
from diagnostics import StageStop, check, failure, record_stop
from observer import ChildSlot, Observation, observe, proc_metrics, sample
from seal import safe_series, validate_diagnostics


def stat(state, identity):
    ticks = ["0"] * 20
    ticks[0], ticks[11], ticks[12], ticks[19] = state, "7", "3", str(identity)
    return "42 (test process)) " + " ".join(ticks)


def test_proc_lifecycle(tmp_path):
    directory = tmp_path / "42"
    directory.mkdir()
    (directory/"stat").write_text(stat("S", 100))
    (directory/"status").write_text("State:\tS (sleeping)\nVmRSS:\t12 kB\nVmHWM:\t13 kB\n")
    assert proc_metrics(42, tmp_path, 100) == [42, 12288, 13312, .1]
    (directory/"status").write_text("State:\tS\n")
    with pytest.raises(KeyError):
        proc_metrics(42, tmp_path, 100)
    (directory/"status").write_text("State: S\nVmRSS: 12 kB\n")
    with pytest.raises(KeyError, match="VmHWM"):
        proc_metrics(42, tmp_path, 100)
    (directory/"stat").write_text(stat("Z", 100))
    (directory/"status").write_text("State:\tZ (zombie)\n")
    assert proc_metrics(42, tmp_path, 100) is None


@pytest.mark.parametrize("final", [FileNotFoundError(), ProcessLookupError(), stat("R", 101)])
def test_disappears_or_reused_between_reads(final):
    with patch.object(Path, "read_text", side_effect=[stat("S", 100), "State: S", final]):
        assert proc_metrics(42, ticks_per_second=100) is None


def test_active_generation_is_required_and_retirement_is_serialized():
    slot = ChildSlot()
    child = SimpleNamespace(pid=42, poll=lambda: None)
    slot.register(child)
    entered, resume, retired = Event(), Event(), Event()
    def read(pid):
        entered.set()
        assert resume.wait(2)
        return [pid, 1, 2, .1]
    def retire():
        slot.retire(child)
        retired.set()
    worker = Thread(target=slot.sample, args=(read,))
    worker.start()
    assert entered.wait(2)
    closing = Thread(target=retire)
    closing.start()
    assert not retired.is_set()
    resume.set()
    worker.join(2)
    closing.join(2)
    assert retired.is_set() and slot.sample(read) is None
    next_child = SimpleNamespace(pid=42, poll=lambda: None)
    slot.register(next_child)
    with pytest.raises(Stop, match="api_exit"):
        slot.retire(child)
    with pytest.raises(StageStop) as missing:
        slot.sample(lambda pid: None)
    assert missing.value.receipt["observer_step"] == "api_process"
    next_child.poll = lambda: 0
    with pytest.raises(StageStop, match="api_exit"):
        slot.sample(read)


class Connection:
    info = SimpleNamespace(backend_pid=42)
    def __init__(self, peer=None, live=False, fail=None):
        self.peer, self.live, self.fail = peer, live, fail
        self.reads = 0

    def execute(self, query, *args):
        if self.fail:
            raise self.fail
        return self

    def fetchone(self):
        return 10, 15, 0

    def fetchall(self):
        self.reads += 1
        pids = [42]
        if self.peer and (self.reads == 1 or self.live):
            pids.append(self.peer)
        return [[pid, None, "active", [], 1, 0] for pid in pids]

    def close(self):
        pass


def resources():
    return {"ram": 5*GIB, "free": {"temp": 30*GIB}}


def metric(pid):
    return [pid, 1024, 2048, .2]


def test_optional_exit_requires_sql_confirmation(tmp_path):
    out, state = io.StringIO(), Observation()
    def reader(pid):
        return None if pid == 45 else metric(pid)
    sample(Connection(45), "0/0", out, state, ChildSlot(), tmp_path, resources, reader)
    row = json.loads(out.getvalue())
    assert row["retired_backends"] == [45] and 45 not in [r[0] for r in row["processes"]]
    assert state.snapshot(fresh=True) == [row["t"]]
    for conn, read, substage in [(Connection(45, live=True), reader, "confirm_exit"),
                                 (Connection(), lambda pid: None, "required_process")]:
        s = Observation()
        with pytest.raises(StageStop) as error:
            sample(conn, "0/0", io.StringIO(), s, ChildSlot(), tmp_path, resources, read)
        assert error.value.receipt["observer_step"] == substage
        assert s.snapshot() == []
    path=tmp_path/"postgres.jsonl"
    path.write_text(json.dumps(row))
    assert list(safe_series(path, path.name)) == [row]
    row["retired_backends"] = []
    path.write_text(json.dumps(row))
    with pytest.raises(Stop):list(safe_series(path, path.name))


@pytest.mark.parametrize("where,cls", [("connect", psycopg.OperationalError), ("counters", psycopg.errors.QueryCanceled),
                                        ("sessions", PermissionError), ("write", OSError), ("flush", OSError)])
def test_failures_preserve_safe_substage(tmp_path, where, cls):
    state, conn, output = Observation(), Connection(), Mock()
    error = cls("secret DSN or row text")
    if where == "counters":conn.fail = error
    if where == "sessions":conn.fetchall = Mock(side_effect=error)
    if where in ("write", "flush"):getattr(output, where).side_effect = error
    def connect():
        if where == "connect":raise error
        return conn
    original = Path.open
    def open_path(path, *args, **kwargs):
        if path.name == "postgres.jsonl":return output
        return original(path,*args,**kwargs)
    with patch.object(Path,"open",open_path), patch("observer.sample",side_effect=lambda *args: sample(*args,reader=metric)):
        observe(connect, "0/0", tmp_path, resources, Event(), state, ChildSlot())
    with pytest.raises(StageStop) as caught:state.snapshot(fresh=True)
    d = caught.value.receipt
    assert d == json.loads((tmp_path/"observer-stop.json").read_text())
    assert (d["stage"],d["observer_step"],d["exception"]) == ("observer",where,cls.__name__)
    assert d["file"] == "observer.py" and d["line"] > 0 and "secret" not in json.dumps(d)
    with pytest.raises(Stop):check(d | {"observer_step":"secret"})
    with pytest.raises(Stop):check(d | {"dsn":"secret"})


def test_counters_write_is_not_a_sql_failure(tmp_path):
    state=Observation()
    with patch("observer.atomic",side_effect=OSError("private")):
        with pytest.raises(StageStop) as caught:
            sample(Connection(), "0/0", io.StringIO(), state, ChildSlot(), tmp_path, resources, metric)
    assert caught.value.receipt["observer_step"]=="counters_write" and not state.snapshot()


def test_admission_stop_keeps_specific_code(tmp_path):
    with pytest.raises(StageStop) as caught:
        sample(Connection(),"0/0",io.StringIO(),Observation(),ChildSlot(),tmp_path,
               lambda:{"ram":GIB,"free":{"temp":30*GIB}},metric)
    assert (caught.value.receipt["code"],caught.value.receipt["observer_step"])==("ram","resources")


def test_stale_and_exact_two_seconds_fail():
    s = Observation()
    with patch("observer.time.monotonic", return_value=100):
        s.published(100)
    with patch("observer.time.monotonic", return_value=101.999):
        assert s.snapshot(fresh=True) == [100]
    with patch("observer.time.monotonic", return_value=102):
        with pytest.raises(StageStop) as caught:s.snapshot(fresh=True)
        assert caught.value.receipt["observer_step"] == "freshness"
        with pytest.raises(StageStop):s.published(102)


def test_primary_survives_close_and_cleanup_errors(tmp_path):
    conn = Connection(fail=psycopg.errors.QueryCanceled("private"))
    conn.close = Mock(side_effect=OSError("private"))
    state = Observation()
    observe(lambda:conn, "0/0", tmp_path, resources, Event(), state, ChildSlot())
    doc = {"status":"FAIL"}
    for fault in state.faults():record_stop(doc,fault)
    record_stop(doc,failure("cleanup",Stop("cleanup_identity")))
    validate_diagnostics(doc)
    assert doc["reason"] == doc["diagnostic"]["code"] == "postgres_telemetry"
    assert doc["diagnostic"]["observer_step"] == "counters"
    assert doc["secondary_diagnostics"][0]["observer_step"] == "close_connection"
    assert doc["secondary_diagnostics"][1]["code"] == "cleanup_identity"
    assert "private" not in json.dumps(doc)


def test_rpc_reader_failure_reaches_caller_without_waiting_for_timeout(monkeypatch):
    monkeypatch.setenv("CLOCK0","0")
    execute=importlib.import_module("execute")
    class BadPipe(io.StringIO):
        def __next__(self):
            raise UnicodeDecodeError("utf8",b"x",0,1,"private")
    child=Mock(stdout=BadPipe(),stdin=io.StringIO())
    child.poll.return_value=0
    with patch.object(execute.subprocess,"Popen",return_value=child):
        client=execute.API()
    with pytest.raises(StageStop) as fault:
        client.rpc(None,1)
    assert (fault.value.receipt["stage"],fault.value.receipt["exception"])==("rpc","UnicodeDecodeError")
    assert "private" not in json.dumps(fault.value.receipt)
    client.close()
    assert not client.reader.is_alive() and child.stdout.closed and child.stdin.closed


def test_missing_required_pid_rejected_by_sealer(tmp_path):
    target=tmp_path/"postgres.jsonl"
    row=dict(t=1,utc=1,wal=1,db=1,temp=0,sessions=[[42,None,"active",[],1,0]],processes=[metric(1),metric(42)],
             required_pids=[1,42,90],retired_backends=[])
    target.write_text(json.dumps(row))
    with pytest.raises(Stop,match="postgres_telemetry"):
        list(safe_series(target,target.name))
