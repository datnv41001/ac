"""WF-22: replace a lost coordinator in a synthetic local drill.

Run python -m scripts.restore_restart. No external inputs, live writers or application DB.
The supervisor launches processes and compares outputs. It never supplies a checkpoint.
"""
import argparse
import hashlib
import json
import multiprocessing
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from scripts.restore_authority import checksum
from scripts.restore_costs import audit, fixture
from scripts.restore_rehearsal import Blocked, Point, advance, begin, expected_point

BASE = dict(synthetic=True, restore="BLOCKED", isolation_required=True, isolation_verified=False)
EXITS = {"before": 71, "after": 72, "confirmed": 73}


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _db(path):
    # Opening a missing file must not silently start a new drill.
    return closing(sqlite3.connect(path.absolute().as_uri() + "?mode=rw", uri=True, timeout=2, isolation_level=None))


def prepare(root, data):
    """One fresh sandbox. Backup holds the initial projection, not the live application."""
    source, archive, target, witness, evidence = (root / name for name in (
        "source.sqlite", "archive.sqlite", "target.sqlite", "witness.sqlite", "evidence.json"))
    trial = uuid4().hex
    point = begin(source, data["case"])
    with evidence.open("x", encoding="utf8") as out:
        json.dump(data, out, sort_keys=True)
    for path in (archive, target, witness):
        path.touch(exist_ok=False)
    with _db(source) as db, _db(archive) as snapshot:
        db.execute("CREATE TABLE work (trial TEXT PRIMARY KEY, evidence TEXT NOT NULL, claimed INTEGER NOT NULL) STRICT")
        db.execute("INSERT INTO work VALUES (?,?,0)", (trial, _digest(evidence)))
        db.execute("""CREATE TRIGGER deny_claim BEFORE UPDATE ON work
                      BEGIN SELECT RAISE(ABORT,'ISOLATED'); END""")
        db.backup(snapshot)
    with _db(archive) as snapshot, _db(target) as destination:
        snapshot.backup(destination)
        destination.execute("CREATE TABLE origin (archive TEXT PRIMARY KEY) STRICT")
        destination.execute("INSERT INTO origin VALUES (?)", (_digest(archive),))
    with _db(witness) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE pin (trial TEXT PRIMARY KEY, archive TEXT NOT NULL, evidence TEXT NOT NULL,
                     binding TEXT NOT NULL, confirmed INTEGER NOT NULL) STRICT""")
        db.execute("CREATE TABLE acknowledgements (ordinal INTEGER PRIMARY KEY, receipt TEXT UNIQUE NOT NULL) STRICT")
        db.execute("INSERT INTO pin VALUES (?,?,?,?,0)", (trial, _digest(archive), _digest(evidence), point.binding))
        db.commit()


def _probe(target, trial, evidence_digest, archive_digest):
    """Exercise a synthetic claim under rollback. No dispatcher is present."""
    with _db(target) as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise Blocked("INTEGRITY")
        if db.execute("SELECT archive FROM origin").fetchall() != [(archive_digest,)]:
            raise Blocked("ARCHIVE_CHANGED")
        if db.execute("SELECT trial,evidence,claimed FROM work").fetchall() != [(trial, evidence_digest, 0)]:
            raise Blocked("WRONG_TARGET")
        try:
            db.execute("UPDATE work SET claimed=1")
        except sqlite3.IntegrityError as error:
            if str(error) != "ISOLATED":
                raise Blocked("CLAIM_GUARD") from None
        else:
            raise Blocked("CLAIM_GUARD")
        finally:
            db.rollback()
        return db.execute("SELECT slot,kind,object_key,sequence,withdrawn FROM decisions ORDER BY slot,kind,object_key").fetchall()


def step(root, *, boundary=None):
    """Serialize coordinators. Commit one decision before recording its acknowledgement."""
    target, evidence = root / "target.sqlite", root / "evidence.json"
    with _db(root / "witness.sqlite") as db:
        db.execute("BEGIN IMMEDIATE")
        pins = db.execute("SELECT trial,archive,evidence,binding,confirmed FROM pin").fetchall()
        if len(pins) != 1:
            raise Blocked("WITNESS")
        trial, archive_digest, evidence_digest, binding, n = pins[0]
        if _digest(root / "archive.sqlite") != archive_digest:
            raise Blocked("ARCHIVE_CHANGED")
        raw = evidence.read_bytes()
        if hashlib.sha256(raw).hexdigest() != evidence_digest:
            raise Blocked("INPUT_CHANGED")
        data = json.loads(raw)
        costs = audit(**data)
        if costs["costs"] not in ("MATCHED", "PENDING"):
            raise Blocked(costs["reason"])
        case = data["case"]
        expected = expected_point(case)
        if binding != expected.binding or not 0 <= n <= len(expected.receipts):
            raise Blocked("WITNESS")
        saved = db.execute("SELECT ordinal,receipt FROM acknowledgements ORDER BY ordinal").fetchall()
        if saved != list(enumerate(expected.receipts[:n], 1)):
            raise Blocked("WITNESS")
        prior = Point(binding, expected.receipts[:n])
        projection = _probe(target, trial, evidence_digest, archive_digest)
        actual = advance(target, case, prior, observe_only=True)
        state = dict(confirmed=n, applied=len(actual.receipts), archive=archive_digest)
        if actual == prior == expected:
            # Reached only after the last acknowledgement has itself been reopened.
            db.rollback()
            return BASE | state | dict(drill="VERIFIED" if costs["costs"] == "MATCHED" else "PENDING",
                                projection=checksum(projection), receipts=list(actual.receipts), **costs)
        if actual == prior:
            actual = advance(target, case, prior, boundary=boundary)
        # One unacknowledged committed decision is valid. Record it without reapplying.
        if len(actual.receipts) != n + 1:
            raise Blocked("CHECKPOINT")
        db.execute("INSERT INTO acknowledgements VALUES (?,?)", (n + 1, actual.receipts[-1]))
        db.execute("UPDATE pin SET confirmed=?", (n + 1,))
        db.commit()
        if boundary:
            boundary("confirmed")
        return state


def resume(root):
    """Read only local artifacts from the temporary lab. No inherited Point or connection."""
    try:
        first = step(root)
        result = first
        while "drill" not in result:
            result = step(root)
        initial = {k: first[k] for k in ("confirmed", "applied")}
        final = {k: result.pop(k) for k in ("confirmed", "applied")}
        return result | {"on_reopen": initial, "final": final}
    except Blocked as error:
        return BASE | dict(drill="BLOCKED", reason=str(error))
    except (OSError, sqlite3.Error, ValueError):
        return BASE | dict(drill="BLOCKED", reason="STORAGE")


def _coordinator(root, ordinal, phase):
    if multiprocessing.parent_process() is None:
        raise Blocked("CHILD_REQUIRED")

    def stop(current):
        if current == phase:
            os._exit(EXITS[phase])

    prepare(root, fixture(settled=True))
    for _ in range(ordinal - 1):
        step(root)
    step(root, boundary=stop)


def _replacement(root):
    result = resume(root)
    with (root / "report.json").open("x", encoding="utf8") as out:
        json.dump(result, out, sort_keys=True)


def _launch(target, args, code):
    process = multiprocessing.get_context("spawn").Process(target=target, args=args)
    try:
        process.start()
        process.join(30)
        if process.is_alive():
            process.terminate()
            process.join()
            raise Blocked("TIMEOUT")
        if process.exitcode != code:
            raise Blocked("PROCESS_EXIT")
    finally:
        process.close()


def drill():
    try:
        with TemporaryDirectory(prefix="wf22-restart-") as folder:
            root = Path(folder)
            prepare(root, fixture(settled=True))
            reference = resume(root)
            if (reference["drill"] != "VERIFIED" or len(reference["receipts"]) != 3
                    or reference["final"] != {"confirmed": 3, "applied": 3}):
                raise Blocked("CONTROL")
            rows = []
            for n in range(1, 4):
                for phase, code in EXITS.items():
                    trial = root / f"{n}-{phase}"
                    trial.mkdir()
                    _launch(_coordinator, (trial, n, phase), code)
                    _launch(_replacement, (trial,), 0)
                    result = json.loads((trial / "report.json").read_bytes())
                    if result["drill"] == "BLOCKED":
                        raise Blocked(result["reason"])
                    seen = result["on_reopen"]
                    if seen["confirmed"] != n - (phase != "confirmed") or seen["applied"] != n - (phase == "before"):
                        raise Blocked("BOUNDARY")
                    if any(result[k] != v for k, v in reference.items() if k not in ("archive", "on_reopen")):
                        raise Blocked("DIVERGENCE")
                    rows.append(dict(step=n, phase=phase, **{k: result[k] for k in ("on_reopen", "final", "archive", "projection")}))
            return reference | dict(interruptions=rows)
    except Blocked as error:
        return BASE | dict(drill="BLOCKED", reason=str(error))
    except (OSError, sqlite3.Error, ValueError):
        return BASE | dict(drill="BLOCKED", reason="LAB_UNAVAILABLE")


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    report = drill()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["drill"] == "VERIFIED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
