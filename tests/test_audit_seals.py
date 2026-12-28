"""AD-14: after a change, removal or insertion of a past audit event by somebody with database access, a check names the first broken
place, and an untouched log verifies. The tampering is done in the database, past the append-only rule; the reading through the API."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from agency_fixtures import account, create
from identity_fixtures import invite_member
from app import audit_seals
from scripts import audit_seals as script_file
from app.database import get_db, prepare_database
from app.main import app
from app.system_guards import GUARDS

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = "id,tenant_id,user_id,event,subject_id,details,occurred_at"


@pytest.fixture
def settled(monkeypatch):
    """Events count as settled at once; the waiting time has its own test."""
    monkeypatch.setattr(audit_seals, "SETTLE", timedelta(0))


@contextmanager
def owner_engine():
    """The database as its owner reaches it: no row policy, no append-only rule."""
    if get_db in app.dependency_overrides:
        with closing(app.dependency_overrides[get_db]()) as sessions:
            yield next(sessions).get_bind()
        return
    import psycopg
    bind = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(os.environ["AMC_MIGRATION_DSN"]))
    try:
        yield bind
    finally:
        bind.dispose()


def tamper(*statements, bind=None, **values):
    def run(engine):
        with engine.begin() as conn:
            if engine.dialect.name == "sqlite":
                for name in conn.scalars(text("SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE 'audit_event_%'")).all():
                    conn.exec_driver_sql(f"DROP TRIGGER {name}")
            for statement in statements:
                assert conn.execute(text(statement), values).rowcount == 1, statement
            if engine.dialect.name == "sqlite":
                for guard in GUARDS:
                    conn.exec_driver_sql(guard)

    if bind is not None:
        return run(bind)
    with owner_engine() as engine:
        run(engine)


def zoned(moment):
    return moment + ("" if get_db in app.dependency_overrides else "+00")


def workspace(api, label="Agency"):
    owner = account(api, label)
    return owner, "/api/tenants/" + owner["tenant"]


def act(api, owner, base, *names):
    """Real actions of a person; each leaves one event. Returns event ids in the order of the requests."""
    clients = [create(api, base + "/clients", owner, {"name": name})["id"] for name in names]
    return [api.get(base + "/audit", headers=owner["headers"], params={"subject_id": c}).json()[0]["id"] for c in clients]


def seal(api, owner, base):
    answer = api.post(base + "/event-seals", headers=owner["headers"])
    assert answer.status_code == 200, answer.text
    return answer.json()


def check(api, owner, base, **params):
    answer = api.get(base + "/event-seals/check", headers=owner["headers"], params=params)
    assert answer.status_code == 200, answer.text
    return answer.json()


CHANGES = {
    "details": ("changed", "UPDATE audit_events SET details='{\"name\": \"Somebody else\"}' WHERE id=:id"),
    "actor": ("changed", "UPDATE audit_events SET user_id='nobody' WHERE id=:id"),
    "kind of event": ("changed", "UPDATE audit_events SET event='nothing.happened' WHERE id=:id"),
    "time, moved out of its period": ("changed", "UPDATE audit_events SET occurred_at='2999-01-01 00:00:00' WHERE id=:id"),
    "id": ("removed", "UPDATE audit_events SET id=:new WHERE id=:id"),
    "given to another tenant": ("removed", "UPDATE audit_events SET tenant_id=:other WHERE id=:id AND tenant_id<>:other"),
    "deleted": ("removed", "DELETE FROM audit_events WHERE id=:id"),
    "copied": ("inserted", f"INSERT INTO audit_events ({COLUMNS}) SELECT :new,{COLUMNS[3:]} FROM audit_events WHERE id=:id"),
}


@pytest.mark.parametrize("name", CHANGES)
def test_the_check_names_the_first_event_somebody_changed_removed_or_inserted(api, settled, name):
    kind, statement = CHANGES[name]
    owner, base = workspace(api)
    other, other_base = workspace(api, "Other")
    _, second, third = act(api, owner, base, "Bakery on the corner", "Dental clinic", "Bicycle workshop")
    # The log sorts by (occurred_at, id), not API call order. Force a tie in one case.
    # Keep distinct instants for a copy, whose new id must not move it past the other damaged event.
    tied = name == "kind of event"
    for ident, instant in ((second, "00:00:00"), (third, "00:00:00" if tied else "00:00:01")):
        tamper("UPDATE audit_events SET occurred_at=:at WHERE id=:id", id=ident, at=zoned("2020-01-01 " + instant))
    if tied:
        second, third = sorted((second, third))
    act(api, other, other_base, "Language school")
    first_seal = seal(api, owner, base)["seals"][0]
    act(api, owner, base, "Flower shop")
    assert seal(api, owner, base)["seals"][0]["number"] == 2
    seal(api, other, other_base)

    whole = check(api, owner, base)
    assert whole["state"] == "intact" and whole["broken"] == [] and whole["next"] is None
    assert whole["last_seal"]["number"] == 2 and first_seal["count"] >= 3 and whole["limits"]

    # Two places are damaged; the older one is the first. On the way the log keeps growing and is sealed again.
    values = {"id": second, "other": other["tenant"], "new": uuid4().hex}
    tamper(statement, **{k: v for k, v in values.items() if f":{k}" in statement})
    tamper("UPDATE audit_events SET subject_id='x' WHERE id=:id", id=third)
    seal(api, owner, base)
    found = check(api, owner, base)
    assert found["state"] == "broken"
    place, *rest = found["broken"]
    assert (place["kind"], place["seal"]) == (kind, 1) and place["reason"]
    # A copy has the time of its original and sorts by id, so it stands directly before or after it.
    assert place["event_id"] == (values["new"] if name == "copied" else second)
    assert ("changed", third) in [(p["kind"], p["event_id"]) for p in rest]
    if name != "given to another tenant":
        assert check(api, other, other_base)["state"] == "intact"  # the other tenant is not touched, nor shown


def test_a_changed_or_removed_seal_is_named(api, settled):
    owner, base = workspace(api)
    for name in ("Bakery on the corner", "Dental clinic", "Bicycle workshop"):
        act(api, owner, base, name)
        seal(api, owner, base)
    listed = [e for e in api.get(base + "/audit", headers=owner["headers"]).json() if e["event"] == "audit.sealed"]
    assert [e["details"]["number"] for e in listed] == [3, 2, 1] and all("events" not in e["details"] for e in listed)
    tamper("UPDATE audit_events SET user_id='nobody' WHERE id=:id", id=listed[1]["id"])
    found = check(api, owner, base)
    assert (found["state"], found["broken"][0]["kind"], found["broken"][0]["seal"]) == ("broken", "seal_changed", 2)
    tamper("DELETE FROM audit_events WHERE id=:id", id=listed[1]["id"])
    found = check(api, owner, base)
    assert (found["state"], found["broken"][0]["kind"], found["broken"][0]["seal"]) == ("broken", "seal_missing", 2)
    # The rest can still be examined: seal 3 covers the row of seal 2, so it reports the same removal.
    later = check(api, owner, base, after=found["next"])
    assert [(p["kind"], p["event_id"]) for p in later["broken"]] == [("removed", listed[1]["id"])]
    # Sealing goes on behind the damage, so what happens next is protected as well.
    act(api, owner, base, "Flower shop")
    assert seal(api, owner, base)["seals"][0]["number"] == 4


def test_the_last_seal_is_not_extended_when_it_was_changed(api, settled):
    owner, base = workspace(api)
    act(api, owner, base, "Bakery on the corner")
    seal(api, owner, base)
    [last] = [e for e in api.get(base + "/audit", headers=owner["headers"]).json() if e["event"] == "audit.sealed"]
    for damage in ('{"number": 1}', "[]", "null", '{"number": 1, "until": ["2999-01-01", ""]}'):
        tamper("UPDATE audit_events SET details=:damage WHERE id=:id", id=last["id"], damage=damage)
        assert api.post(base + "/event-seals", headers=owner["headers"]).status_code == 409
        assert check(api, owner, base)["broken"][0]["kind"] == "seal_changed"
        assert api.get(base + "/audit", headers=owner["headers"]).status_code == 200
    # Under another id its place looks free; a new seal there would accept whatever was changed meanwhile.
    tamper("UPDATE audit_events SET id=:new WHERE id=:id", id=last["id"], new=uuid4().hex)
    assert api.post(base + "/event-seals", headers=owner["headers"]).status_code == 409
    assert check(api, owner, base)["broken"][0]["kind"] == "seal_missing"


def test_an_event_waits_until_it_is_settled_and_a_late_one_is_reported(api, monkeypatch):
    owner, base = workspace(api)
    assert check(api, owner, base)["state"] == "nothing_sealed"
    act(api, owner, base, "Bakery on the corner")
    assert seal(api, owner, base) == {"seals": [], "more": False, "last_seal": None}  # too fresh: others may still be on their way
    clock = datetime.now(timezone.utc)
    monkeypatch.setattr(audit_seals, "utcnow", lambda: clock + audit_seals.SETTLE)
    assert seal(api, owner, base)["last_seal"]["number"] == 1
    before = check(api, owner, base)
    assert before["state"] == "intact"

    # An event written after the seal is only not sealed yet, also with a time equal to the end of the sealed period.
    line, tardy = uuid4().hex, uuid4().hex
    row = "INSERT INTO audit_events VALUES (:id,:tenant,'u','client.created','s','{}',:at)"
    tamper(row, id=line, tenant=owner["tenant"], at=zoned(clock.replace(tzinfo=None).isoformat(" ")))
    after = check(api, owner, base)
    assert after["state"] == "intact" and after["unsealed_events"] == before["unsealed_events"] + 1
    tamper(row, id=tardy, tenant=owner["tenant"], at=zoned((clock - timedelta(seconds=1)).replace(tzinfo=None).isoformat(" ")))
    late = check(api, owner, base)
    assert [(p["kind"], p["event_id"]) for p in late["broken"]] == [("inserted", tardy)]


def test_sealing_again_adds_nothing(api, settled):
    owner, base = workspace(api)
    act(api, owner, base, "Bakery on the corner")
    first = seal(api, owner, base)
    assert seal(api, owner, base) == {"seals": [], "more": False, "last_seal": first["last_seal"]}


def long_log(api, monkeypatch):
    """Fourteen events of one second in small seals and small steps. Returns the owner, the address, the ids and every seal by number."""
    monkeypatch.setattr(audit_seals, "BATCH", 3)
    monkeypatch.setattr(audit_seals, "STEP", 2)
    owner, base = workspace(api)
    ids = [f"row-{n:02}-{uuid4().hex[:12]}" for n in range(14)]
    # The end of a seal falls between equal times. SQLite triggers write times without a fraction.
    for ident in ids:
        tamper("INSERT INTO audit_events VALUES (:id,:tenant,'u','import.row','s','{}',:at)", id=ident, tenant=owner["tenant"], at=zoned("2026-01-05 08:00:00"))
    answer = seal(api, owner, base)
    assert [s["count"] for s in answer["seals"]] == [3, 3] and answer["more"] is True
    for _ in range(10):
        if not (answer := seal(api, owner, base))["more"]:
            break
    assert answer["more"] is False
    listed = api.get(base + "/audit", headers=owner["headers"]).json()
    seals = {e["details"]["number"]: e for e in listed if e["event"] == "audit.sealed"}
    assert max(seals) == answer["last_seal"]["number"] >= 5
    return owner, base, ids, seals


def walk(api, owner, base, **kept):
    """What a person does: check, and go on while the answer says so."""
    steps = [check(api, owner, base, **kept)]
    while steps[-1]["next"] is not None and len(steps) < 20:
        steps.append(check(api, owner, base, after=steps[-1]["next"], **kept))
    return steps


def places(steps):
    return [(p["seal"], p["kind"], p["event_id"]) for s in steps for p in s["broken"]]


def test_a_large_log_with_equal_times_is_sealed_and_checked_in_bounded_steps(api, settled, monkeypatch):
    owner, base, ids, seals = long_log(api, monkeypatch)
    steps = walk(api, owner, base)
    assert len(steps) > 2 and [s["state"] for s in steps] == ["unfinished"] * (len(steps) - 1) + ["rest_intact"]
    assert steps[-1]["last_seal"]["digest"] == seals[max(seals)]["details"]["digest"]
    tamper("DELETE FROM audit_events WHERE id=:id", id=ids[7])
    tamper("UPDATE audit_events SET event='x' WHERE id=:id", id=ids[10])
    assert places(walk(api, owner, base)) == [(3, "removed", ids[7]), (4, "changed", ids[10])]
    assert api.get(base + "/event-seals/check", headers=owner["headers"], params={"after": 500}).status_code == 404


def test_a_seal_missing_right_behind_a_step_is_not_passed_over(api, settled, monkeypatch):
    owner, base, _, seals = long_log(api, monkeypatch)
    outside = {"kept_number": 3, "kept_digest": seals[3]["details"]["digest"]}
    assert places(walk(api, owner, base, **outside)) == []
    tamper("DELETE FROM audit_events WHERE id=:id", id=seals[3]["id"])
    steps = walk(api, owner, base)
    assert steps[0]["state"] == "unfinished" and places(steps)[0] == (3, "seal_missing", seals[3]["id"])
    # Without the later seals nothing inside the database shows the gap; the kept seal does.
    for number in range(4, max(seals) + 1):
        tamper("DELETE FROM audit_events WHERE id=:id", id=seals[number]["id"])
    assert [s["state"] for s in walk(api, owner, base)] == ["intact"]
    steps = walk(api, owner, base, **outside)
    assert steps[0]["state"] == "unfinished" and places(steps) == [(3, "seal_missing", seals[3]["id"])]


def test_one_seal_made_anew_does_not_fit_the_next_one(api, settled, monkeypatch):
    owner, base, ids, seals = long_log(api, monkeypatch)
    tamper("UPDATE audit_events SET event='x' WHERE id=:id", id=ids[4])
    with owner_engine() as bind, Session(bind) as db:
        old = audit_seals.stored(db, owner["tenant"], [2])[2]
        assert ids[4] in dict(old.events)
        rows = audit_seals.fetch(db, owner["tenant"], old.start, old.until)
        body = old.model_dump(mode="json", exclude={"digest"}) | {"events": [[r[1], audit_seals.fingerprint(owner["tenant"], r)] for r in rows]}
    body["digest"] = audit_seals.digest(audit_seals.canonical(body))
    tamper("UPDATE audit_events SET details=:body WHERE id=:id", id=seals[2]["id"], body=json.dumps(body))
    assert places(walk(api, owner, base))[0] == (3, "seal_link", seals[3]["id"])


def test_a_planted_event_with_an_impossible_time_is_named(api, settled):
    owner, base = workspace(api)
    act(api, owner, base, "Bakery on the corner")
    seal(api, owner, base)
    local = get_db in app.dependency_overrides
    planted = {uuid4().hex: at for at in ((5, b"2026") if local else ("0044-03-15 00:00:00+00 BC", "infinity", "-infinity"))}
    for ident, at in planted.items():
        tamper("INSERT INTO audit_events VALUES (:id,:tenant,'u','client.created','s','{}',:at)", id=ident, tenant=owner["tenant"], at=at)
    found = check(api, owner, base)
    assert {(p["kind"], p["event_id"]) for p in found["broken"]} == {("inserted", ident) for ident in planted}


def test_only_approvers_of_the_tenant_seal_and_check(api, agency, settled):
    owner, base, ((reader, _), _) = agency
    seal(api, owner, base)
    people = {}
    for role in ("admin", "editor"):
        people[role] = account(api, "Seal" + role)
        invite_member(api, base, owner["headers"], people[role]["headers"], email=people[role]["email"], role=role)
    assert seal(api, people["admin"], base)["seals"] and check(api, people["admin"], base)["state"] == "intact"
    stranger, stranger_base = workspace(api, "Stranger")
    tamper("DELETE FROM memberships WHERE tenant_id=:tenant AND user_id=:id", tenant=owner["tenant"], id=people["admin"]["id"])
    for person in (reader, people["editor"], stranger, people["admin"]):  # the admin is no member any more
        assert api.post(base + "/event-seals", headers=person["headers"]).status_code == 404
        assert api.get(base + "/event-seals/check", headers=person["headers"]).status_code == 404
    assert api.post(base + "/event-seals").status_code == 401
    assert check(api, stranger, stranger_base)["state"] == "nothing_sealed"
    for wrong in ({"after": -1}, {"after": 2**63}, {"kept_number": 0, "kept_digest": "0" * 64}, {"kept_number": 1}, {"kept_digest": "0" * 64}):
        assert api.get(base + "/event-seals/check", headers=owner["headers"], params=wrong).status_code == 422


def rewrite_the_log(bind, tenant, actor, statement, **values):
    """What a person who also knows the format does: change an event, throw every seal away and seal the log anew."""
    with bind.connect() as conn:
        seals = conn.scalars(text("SELECT id FROM audit_events WHERE event='audit.sealed' AND tenant_id=:t"), {"t": tenant}).all()
    for ident in seals:
        tamper("DELETE FROM audit_events WHERE id=:id", bind=bind, id=ident)
    tamper(statement, bind=bind, **values)
    with Session(bind) as db:
        while audit_seals.seal(db, tenant, actor)["more"]:
            pass
        db.commit()


def test_a_kept_seal_shows_a_log_that_was_sealed_anew_or_cut_short(api, settled, tmp_path):
    owner, base = workspace(api)
    _, second = act(api, owner, base, "Bakery on the corner", "Dental clinic")
    kept = seal(api, owner, base)["last_seal"]
    outside = {"kept_number": kept["number"], "kept_digest": kept["digest"]}
    act(api, owner, base, "Flower shop")
    seal(api, owner, base)
    assert check(api, owner, base, **outside)["state"] == "intact"
    with owner_engine() as bind:
        copy = tmp_path / "seals.jsonl"
        with Session(bind) as db:
            script_file.open_log(db)
            assert script_file.export(db, owner["tenant"], copy) == 2
            assert script_file.verify(db, owner["tenant"], copy)["state"] == "intact"
        rewrite_the_log(bind, owner["tenant"], owner["id"], "UPDATE audit_events SET subject_id='x' WHERE id=:id", id=second)
        alone = check(api, owner, base)
        assert alone["state"] == "intact" and "kept" in " ".join(alone["limits"])  # the honest limit, said in the answer
        found = check(api, owner, base, **outside)
        assert (found["state"], found["broken"][0]["kind"], found["broken"][0]["seal"]) == ("broken", "seal_rewritten", 1)
        with Session(bind) as db:  # the whole copy names the event itself
            script_file.open_log(db)
            assert script_file.verify(db, owner["tenant"])["state"] == "intact"
            place = script_file.verify(db, owner["tenant"], copy)["broken"][0]
            assert (place["kind"], place["seal"], place["event_id"]) == ("changed", 1, second)
    # Cutting the newest seal off leaves no trace inside the database; the kept seal misses it.
    last = seal(api, owner, base)["last_seal"]
    [ident] = [e["id"] for e in api.get(base + "/audit", headers=owner["headers"]).json() if e["details"].get("digest") == last["digest"]]
    tamper("DELETE FROM audit_events WHERE id=:id", id=ident)
    found = check(api, owner, base, kept_number=last["number"], kept_digest=last["digest"])
    assert (found["broken"][0]["kind"], found["broken"][0]["seal"]) == ("seal_missing", last["number"])


@pytest.fixture
def log_file(tmp_path):
    """A SQLite file with a log of one tenant, for the script and for two writers at once."""
    path = tmp_path / "log.db"
    bind = create_engine(f"sqlite:///{path.as_posix()}")
    prepare_database(bind)
    with bind.begin() as conn:
        conn.execute(text("INSERT INTO tenants(id,name,mode,created_at) VALUES('t','Bakery','agency','2026-01-01')"))
        for n in range(9):
            conn.execute(text("INSERT INTO audit_events VALUES(:id,'t','u','client.created','s','{}',:at)"), {"id": f"e{n}", "at": f"2026-01-0{n + 1} 08:00:00.000000"})
    yield bind, path
    bind.dispose()


def script(path, *args):
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{path.as_posix()}"}
    env.pop("AMC_MIGRATION_DSN", None)
    done = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts/audit_seals.py"), *args], env=env, cwd=path.parent, capture_output=True, encoding="utf-8", timeout=120)
    return done.returncode, done.stdout + done.stderr


def test_the_script_names_the_event_in_a_log_that_was_sealed_anew(log_file, monkeypatch, tmp_path):
    bind, path = log_file
    monkeypatch.setattr(audit_seals, "BATCH", 3)
    out = tmp_path / "seals.jsonl"
    assert script(path, "verify", "--tenant", "t")[0] == 2  # nothing sealed is no success
    with Session(bind) as db:
        audit_seals.seal(db, "t", "u")
        db.commit()
    code, said = script(path, "export", "--tenant", "t", "--out", str(out))
    assert code == 0, said
    assert len(out.read_text(encoding="utf-8").splitlines()) == 3
    assert script(path, "export", "--tenant", "t", "--out", str(out))[0] == 2  # an earlier export is never overwritten
    assert script(path, "verify", "--tenant", "t")[0] == 0
    assert script(path, "verify", "--tenant", "t", "--against", str(out))[0] == 0

    rewrite_the_log(bind, "t", "u", "UPDATE audit_events SET details=details WHERE id=:id", id="e4")
    code, said = script(path, "verify", "--tenant", "t", "--against", str(out))  # new seals over the same events are no intact log either
    place = json.loads(said.splitlines()[0])
    assert code == 1 and (place["kind"], place["seal"]) == ("seal_rewritten", 1)
    rewrite_the_log(bind, "t", "u", "UPDATE audit_events SET details='{\"a\": 1}' WHERE id=:id", id="e4")
    code, said = script(path, "verify", "--tenant", "t")
    assert code == 0 and "kept" in said
    code, said = script(path, "verify", "--tenant", "t", "--against", str(out))
    place = json.loads(said.splitlines()[0])
    assert code == 1 and (place["kind"], place["seal"], place["event_id"]) == ("changed", 2, "e4")
    assert script(path, "export", "--tenant", "t", "--out", str(tmp_path / "new.jsonl"), "--against", str(out))[0] == 1

    lines = out.read_text(encoding="utf-8").splitlines()
    for bad in (lines[1:], [lines[0], lines[2]], [lines[0].replace('"e0"', '"e8"')], ["not json"], []):
        out.write_text("\n".join(bad), encoding="utf-8")
        assert script(path, "verify", "--tenant", "t", "--against", str(out))[0] == 2, bad
    assert script(path, "verify", "--tenant", "nobody")[0] == 2
    assert script(tmp_path / "missing.db", "verify", "--tenant", "t")[0] == 2 and not (tmp_path / "missing.db").exists()


def test_a_damaged_seal_in_an_early_step_is_not_forgotten_by_the_last_one(log_file, monkeypatch, tmp_path):
    bind, _ = log_file
    monkeypatch.setattr(audit_seals, "BATCH", 3)
    copy = tmp_path / "seals.jsonl"
    with Session(bind) as db:
        assert len(audit_seals.seal(db, "t", "u")["seals"]) == 3
        db.commit()
        script_file.export(db, "t", copy)
    monkeypatch.setattr(audit_seals, "STEP", 1)
    tamper("UPDATE audit_events SET user_id='nobody' WHERE id=:id", bind=bind, id=audit_seals.seal_id("t", 1))
    with Session(bind) as db:
        for against in (None, copy):
            answer = script_file.verify(db, "t", against)
            assert (answer["state"], answer["broken"][0]["kind"], answer["broken"][0]["seal"]) == ("broken", "seal_changed", 1)


def test_two_people_who_seal_at_once_make_one_chain(api, settled, log_file, monkeypatch):
    owner, base = workspace(api)
    act(api, owner, base, "Bakery on the corner", "Dental clinic")
    if get_db not in app.dependency_overrides:
        with ThreadPoolExecutor(4) as pool:
            codes = list(pool.map(lambda _: api.post(base + "/event-seals", headers=owner["headers"]).status_code, range(4)))
        assert set(codes) <= {200, 409} and 200 in codes
        assert check(api, owner, base)["state"] == "intact"
        return
    bind, _ = log_file
    both, fetch = Barrier(2), audit_seals.fetch

    def together(*args, **options):
        rows = fetch(*args, **options)
        if not options:
            both.wait(20)  # both have read the same open end of the chain
        return rows

    monkeypatch.setattr(audit_seals, "fetch", together)

    def person(name):
        with Session(bind) as db:
            try:
                made = audit_seals.seal(db, "t", name)
                db.commit()
                return made["last_seal"]["number"]
            except audit_seals.HTTPException as refused:
                return refused.status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(person, ("a", "b"))) == [1, 409]
    monkeypatch.setattr(audit_seals, "fetch", fetch)
    with Session(bind) as db:
        assert audit_seals.check(db, "t")["state"] == "intact"
