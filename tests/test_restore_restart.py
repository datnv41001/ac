"""WF-22. The replacement coordinator gets a directory, never the original Point."""
import hashlib
import json
import sqlite3
from contextlib import closing

import pytest

from scripts.restore_costs import fixture
from scripts.restore_rehearsal import Point, advance, expected_point
from scripts.restore_restart import drill, prepare, resume, step


def test_new_process_rechecks_all_nine_boundaries_and_costs():
    result = drill()
    assert result["drill"] == "VERIFIED" and result["restore"] == "BLOCKED"
    assert result["synthetic"] and not result["isolation_verified"] and result["isolation_required"]
    assert result["final"] == {"confirmed": 3, "applied": 3}
    point = expected_point(fixture()["case"])
    assert result["binding"] == point.binding
    assert result["receipts"] == list(point.receipts)
    assert result["costs"] == "MATCHED" and result["spent"] == 31 and result["held"] == 0
    cases = result["interruptions"]
    assert len(cases) == 9
    for row, (n, phase) in zip(cases, ((i, p) for i in (1, 2, 3) for p in ("before", "after", "confirmed")), strict=True):
        assert (row["step"], row["phase"]) == (n, phase)
        assert row["final"] == result["final"]
        assert row["on_reopen"]["confirmed"] == n - (phase != "confirmed")
        assert row["on_reopen"]["applied"] == n - (phase == "before")
        assert row["projection"] == result["projection"]
        assert len(row["archive"]) == 64
    assert len({r["archive"] for r in cases}) == len(cases)


def test_readback_is_idempotent_after_a_lost_acknowledgement(tmp_path):
    data = fixture(settled=True)
    prepare(tmp_path, data)
    path = tmp_path / "target.sqlite"
    archive = (tmp_path / "archive.sqlite").read_bytes()
    step(tmp_path)
    # Lose the acknowledgement for the second durable write.
    point = expected_point(data["case"])
    advance(path, data["case"], Point(point.binding, point.receipts[:1]))
    first = resume(tmp_path)
    assert first["on_reopen"] == {"confirmed": 1, "applied": 2}
    assert first["drill"] == "VERIFIED"
    again = resume(tmp_path)
    assert again["on_reopen"] == first["final"] == {"confirmed": 3, "applied": 3}
    assert again["receipts"] == first["receipts"] == list(point.receipts)
    assert (tmp_path / "archive.sqlite").read_bytes() == archive
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT claimed FROM work").fetchall() == [(0,)]
        assert db.execute("SELECT slot,sum(withdrawn) FROM decisions GROUP BY slot ORDER BY slot").fetchall() == [(0, 3), (1, 0)]


def test_full_replay_does_not_resolve_a_pending_hold(tmp_path):
    prepare(tmp_path, fixture())
    result = resume(tmp_path)
    assert result["isolation_required"] and result["drill"] == "PENDING" and result["restore"] == "BLOCKED"
    assert len(result["receipts"]) == 3
    assert (result["costs"], result["held"], result["pending"]) == ("PENDING", 700, 1)


@pytest.mark.parametrize("name", ["archive.sqlite", "target.sqlite", "witness.sqlite", "evidence.json"])
def test_lost_file_is_never_recreated_or_treated_as_an_empty_checkpoint(tmp_path, name):
    prepare(tmp_path, fixture(settled=True))
    step(tmp_path)
    (tmp_path / name).unlink()
    result = resume(tmp_path)
    assert result["drill"] == result["restore"] == "BLOCKED"
    assert not (tmp_path / name).exists()
    assert "receipts" not in result and str(tmp_path) not in json.dumps(result)


@pytest.mark.parametrize("name", ["target.sqlite", "archive.sqlite", "witness.sqlite"])
def test_files_from_another_run_with_identical_inputs_are_not_interchangeable(tmp_path, name):
    other = tmp_path / "other"
    other.mkdir()
    for directory in (other, tmp_path):
        prepare(directory, fixture(settled=True))
        step(directory)
    (tmp_path / name).write_bytes((other / name).read_bytes())
    result = resume(tmp_path)
    assert result["drill"] == result["restore"] == "BLOCKED"


@pytest.mark.parametrize("damage", ["missing_ack", "rewind", "receipt", "projection", "jump", "corrupt", "guard"])
def test_corrupt_or_stale_checkpoint_blocks_without_posting_more(tmp_path, damage):
    data = fixture(settled=True)
    prepare(tmp_path, data)
    target = tmp_path / "target.sqlite"
    witness = tmp_path / "witness.sqlite"
    initial = target.read_bytes()
    step(tmp_path)
    if damage == "rewind":
        target.write_bytes(initial)
    elif damage == "jump":
        step(tmp_path)
        step(tmp_path)
        with closing(sqlite3.connect(witness)) as db:
            db.execute("DELETE FROM acknowledgements WHERE ordinal>1")
            db.execute("UPDATE pin SET confirmed=1")
            db.commit()
    elif damage == "corrupt":
        witness.write_bytes(b"invalid")
    else:
        path, sql = {
            "missing_ack": (witness, "DELETE FROM acknowledgements"),
            "receipt": (witness, "UPDATE acknowledgements SET receipt='different'"),
            "projection": (target, "UPDATE decisions SET withdrawn=1 WHERE slot=1"),
            "guard": (target, "DROP TRIGGER deny_claim"),
        }[damage]
        with closing(sqlite3.connect(path)) as db:
            db.execute(sql)
            db.commit()
    original = target.read_bytes()
    result = resume(tmp_path)
    assert result["drill"] == result["restore"] == "BLOCKED"
    assert target.read_bytes() == original and "receipts" not in result
    if damage in ("jump", "rewind"):
        assert result["reason"] == "CHECKPOINT"


@pytest.mark.parametrize("change", ["late", "invoice", "other_valid", "malformed"])
def test_edited_inputs_between_sessions_are_not_accepted(tmp_path, change):
    data = fixture(settled=True)
    prepare(tmp_path, data)
    step(tmp_path)
    if change == "late":
        data["case"]["reread"]["fence"] = "changed"
    elif change == "invoice":
        data["ledger"][2]["spent"] = 0
    elif change == "other_valid":
        data = fixture()
    path = tmp_path / "evidence.json"
    path.write_text("bad" if change == "malformed" else json.dumps(data, sort_keys=True), encoding="utf8")
    assert resume(tmp_path)["reason"] == "INPUT_CHANGED"
    with closing(sqlite3.connect(tmp_path / "target.sqlite")) as db:
        assert db.execute("SELECT applied FROM checkpoint").fetchone() == (1,)


def test_new_costs_cannot_be_substituted_by_editing_the_witness_too(tmp_path):
    prepare(tmp_path, fixture())
    step(tmp_path)
    evidence = tmp_path / "evidence.json"
    evidence.write_text(json.dumps(fixture(settled=True)), encoding="utf8")
    with closing(sqlite3.connect(tmp_path / "witness.sqlite")) as db:
        db.execute("UPDATE pin SET evidence=?", (hashlib.sha256(evidence.read_bytes()).hexdigest(),))
        db.commit()
    result = resume(tmp_path)
    assert result["reason"] == "WRONG_TARGET" and result["restore"] == "BLOCKED"


def test_cost_mismatch_prevents_even_the_first_step(tmp_path):
    data = fixture(settled=True)
    data["ledger"].pop()
    prepare(tmp_path, data)
    result = resume(tmp_path)
    assert result["reason"] == "LEDGER_MISMATCH" and result["drill"] == "BLOCKED"
    with closing(sqlite3.connect(tmp_path / "target.sqlite")) as db:
        assert db.execute("SELECT count(*) FROM withdrawals").fetchone() == (0,)
