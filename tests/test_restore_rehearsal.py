"""WF-22. A crash on either side of commit must not lose or duplicate a withdrawal."""
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
from threading import Barrier

import pytest

from scripts import restore_rehearsal
from scripts.restore_authority import check, example
from scripts.restore_rehearsal import Blocked, advance, begin, rehearse


def test_process_loss_at_every_commit_boundary_matches_uninterrupted_replay():
    result = rehearse()
    assert result["synthetic"] and result["restore"] == "BLOCKED" and not result["isolation_verified"]
    assert result["replay"] == "VERIFIED"
    assert len(result["binding"]) == 64
    states = sorted((r["scope_index"], r["kind"], r["sequence"], r["withdrawn"]) for r in result["decisions"])
    assert states == [(0, "mandate", 5, True), (0, "source", 2, True), (0, "source", 3, True), (1, "source", 1, False)]
    reference = result["reference"]
    assert reference == check(**example())["receipts"] and len(set(reference)) == 3
    assert len(result["interruptions"]) == 6
    for row, (ordinal, side) in zip(result["interruptions"], (
        (n, side) for n in range(1, 4) for side in ("before", "after")
    ), strict=True):
        assert (row["ordinal"], row["side"]) == (ordinal, side)
        assert row["on_reopen"] == ordinal - (side == "before")
        assert row["receipts"] == reference


def test_repeated_delivery_and_lost_ack_return_one_receipt_per_decision(tmp_path):
    path = tmp_path / "drill.sqlite"
    case = example()
    start = begin(path, case)
    first = advance(path, case, start)
    again = case | {"events": case["events"] * 2}
    assert advance(path, again, start) == first
    second = advance(path, again, first)
    with pytest.raises(Blocked, match="CHECKPOINT"):
        advance(path, case, start)
    final = advance(path, case, second)
    assert advance(path, case, final) == final
    assert list(final.receipts) == check(**case)["receipts"]
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT ordinal, receipt FROM withdrawals ORDER BY ordinal").fetchall() == list(enumerate(final.receipts, 1))


@pytest.mark.parametrize("damage", ["missing", "changed", "position", "rewind", "extra", "binding"])
def test_inconsistent_checkpoint_cannot_append_or_repair_itself(tmp_path, damage):
    path = tmp_path / "drill.sqlite"
    case = example()
    point = advance(path, case, begin(path, case))
    with closing(sqlite3.connect(path)) as db:
        db.execute({
            "missing": "DELETE FROM withdrawals",
            "changed": "UPDATE withdrawals SET receipt='other'",
            "position": "UPDATE withdrawals SET ordinal=7",
            "rewind": "UPDATE checkpoint SET applied=0",
            "extra": "INSERT INTO withdrawals VALUES (2,'other')",
            "binding": "UPDATE checkpoint SET binding='other'",
        }[damage])
        db.commit()
    before = path.read_bytes()
    with pytest.raises(Blocked, match="CHECKPOINT"):
        advance(path, case, point)
    assert path.read_bytes() == before


@pytest.mark.parametrize("damage", ["backup", "source", "fence", "cutover", "gap", "writer", "tail", "other_history"])
def test_resume_rechecks_the_entire_history_before_progress(tmp_path, damage):
    path = tmp_path / "drill.sqlite"
    case = example()
    point = advance(path, case, begin(path, case))
    changed = deepcopy(case)
    reason = "BINDING"
    if damage == "backup":
        changed = example(backup_digest="f"*64)
    elif damage == "source":
        changed = example(source_id="different-source")
    elif damage == "fence":
        changed["proof"]["fence"] = changed["reread"]["fence"] = "new"
    elif damage == "cutover":
        changed["reread"]["coverage"][0]["high"] += 1
        reason = "CUTOVER_CHANGED"
    elif damage == "gap":
        changed["events"].pop()
        reason = "GAP"
    elif damage == "writer":
        changed["proof"] = None
        reason = "MISSING_EVIDENCE"
    elif damage == "tail":
        changed["events"][-1]["receipt"] = "0"*64
        reason = "RECEIPT"
    else:
        changed = example(quiet=True)
    before = path.read_bytes()
    with pytest.raises(Blocked, match=reason):
        advance(path, changed, point)
    assert path.read_bytes() == before
    assert len(advance(path, case, point).receipts) == 2


def test_no_silent_restart_after_storage_loss_or_overwrite(tmp_path):
    path = tmp_path / "drill.sqlite"
    case = example()
    first = advance(path, case, begin(path, case))
    with pytest.raises(Blocked, match="STORAGE"):
        begin(path, case)
    assert len(advance(path, case, first).receipts) == 2
    missing = tmp_path / "lost.sqlite"
    with pytest.raises(Blocked, match="STORAGE"):
        advance(missing, case, first)
    assert not missing.exists()
    other = tmp_path / "other.sqlite"
    begin(other, case)
    with pytest.raises(Blocked, match="CHECKPOINT"):
        advance(other, case, first)


def test_proven_silence_produces_no_withdrawal(tmp_path):
    path = tmp_path / "quiet.sqlite"
    case = example(quiet=True)
    start = begin(path, case)
    assert not start.receipts and advance(path, case, start) == start


@pytest.mark.parametrize("slot", [0, 1])
def test_projection_must_match_the_same_prefix_even_for_an_untouched_campaign(tmp_path, slot):
    case = example()
    path = tmp_path / "replay.sqlite"
    point = advance(path, case, begin(path, case))
    with closing(sqlite3.connect(path)) as db:
        db.execute("UPDATE decisions SET withdrawn=1-withdrawn WHERE slot=?", (slot,))
        db.commit()
    before = path.read_bytes()
    with pytest.raises(Blocked, match="PROJECTION"):
        advance(path, case, point)
    assert path.read_bytes() == before


def test_cli_failure_returns_only_safe_evidence(monkeypatch, capsys):
    def fail(*args):
        raise OSError("private-folder")

    monkeypatch.setattr(restore_rehearsal, "begin", fail)
    monkeypatch.setattr("sys.argv", ["restore_rehearsal"])
    assert restore_rehearsal.main() == 1
    out = capsys.readouterr()
    assert not out.err and "private-folder" not in out.out
    assert json.loads(out.out) == dict(synthetic=True, isolation_required=True, isolation_verified=False,
                                      restore="BLOCKED", replay="BLOCKED", reason="LAB_UNAVAILABLE")


def test_two_retries_for_one_confirmed_point_share_the_same_result(tmp_path):
    case = example()
    path = tmp_path / "parallel.sqlite"
    point = begin(path, case)
    ready = Barrier(2)

    def retry():
        ready.wait(timeout=10)
        return advance(path, case, point)

    with ThreadPoolExecutor(max_workers=2) as pool:
        replies = [pool.submit(retry) for _ in range(2)]
        a, b = (f.result(timeout=15) for f in replies)
    assert a == b and a.receipts == (case["events"][0]["receipt"],)
    assert advance(path, case, point, observe_only=True) == a


def test_changed_parent_receipt_or_binding_cannot_overrule_storage(tmp_path):
    case = example()
    path = tmp_path / "point.sqlite"
    first = advance(path, case, begin(path, case))
    with pytest.raises(Blocked, match="CHECKPOINT"):
        advance(path, case, restore_rehearsal.Point(first.binding, ("0"*64,)))
    with pytest.raises(Blocked, match="BINDING"):
        advance(path, case, restore_rehearsal.Point("0"*64, first.receipts))
    assert advance(path, case, first, observe_only=True) == first
