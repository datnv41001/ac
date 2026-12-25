"""Check the audit log of one tenant, or copy its seals to a file that is kept outside the database. Reads only.

  python scripts/audit_seals.py verify --tenant <id> [--against <file>]
  python scripts/audit_seals.py export --tenant <id> --out <new file> [--against <older file>]

The database is AMC_MIGRATION_DSN (a PostgreSQL login that row policies do not limit), otherwise DATABASE_URL.
Keep the file where the people who can write to the database cannot. With it, `verify` also finds a log whose seals were all made anew
and names the event. Exit status: 0 intact, 1 broken (first broken place first), 2 nothing to check or not usable."""

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from sqlalchemy.exc import SQLAlchemyError  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app import audit_seals  # noqa: E402


def connect():
    if dsn := os.environ.get("AMC_MIGRATION_DSN"):
        import psycopg
        return create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(dsn), hide_parameters=True)
    url = make_url(os.environ.get("DATABASE_URL") or sys.exit("Set AMC_MIGRATION_DSN or DATABASE_URL"))
    if url.drivername.startswith("sqlite") and not Path(url.database or "").is_file():
        raise ValueError("There is no such database file")
    return create_engine(url, hide_parameters=True)


def open_log(db):
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
        if not db.scalar(text("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user")):
            raise ValueError("Row policies would hide events from this login; use the owner's login")


def kept_seals(path, tenant):
    """The seals of an export, one at a time. The file is one unbroken chain from seal 1, or it is refused."""
    last = None
    with open(path, encoding="utf-8") as lines:
        for line in lines:
            seal = audit_seals.Seal.model_validate_json(line)
            if (not seal.sound() or seal.tenant != tenant or seal.number != (last.number + 1 if last else 1)
                    or (seal.previous, seal.start) != ((last.digest, last.until) if last else (None, audit_seals.FIRST))):
                raise ValueError("The export is not one unbroken chain of this tenant")
            last = seal
            yield seal
    if last is None:
        raise ValueError("The export holds no seal")


def verify(db, tenant, against=None):
    """The answer of the last step, or of the first broken one. Works in steps, so the length of the log does not matter.

    Where the file knows a seal, a remade or missing seal does not end the search: the damaged event behind it is what people need."""
    kept = kept_seals(against, tenant) if against else iter(())
    after, copies, remade = 0, {}, []
    while True:
        copies = {n: s for n, s in copies.items() if n >= after}
        while len(copies) < audit_seals.STEP + 2 and (seal := next(kept, None)):
            copies[seal.number] = seal
        answer = audit_seals.check(db, tenant, after, copies=copies)
        first = answer["broken"][0] if answer["broken"] else None
        event = bool(first) and not first["kind"].startswith("seal_")
        if first and not event:
            remade = remade or answer["broken"]
        if event or first and first["seal"] not in copies or answer["next"] is None:
            for _ in kept:  # the rest of the file must be sound as well
                pass
            if event or remade:
                return answer | {"state": "broken", "broken": answer["broken"] if event else remade}
            return answer | {"state": "intact"} if answer["state"] == "rest_intact" else answer  # every step before was intact
        after = answer["next"]


def export(db, tenant, out):
    number, total = 1, 0
    with open(out, "x", encoding="utf-8", newline="\n") as target:
        while found := audit_seals.stored(db, tenant, range(number, number + audit_seals.STEP)):
            for n in sorted(found):
                target.write(audit_seals.canonical(found[n].model_dump(mode="json")) + "\n")
                total += 1
            number += audit_seals.STEP
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("verify", "export"))
    parser.add_argument("--tenant", required=True)
    parser.add_argument("--against", help="an earlier export")
    parser.add_argument("--out", help="new file for the export")
    args = parser.parse_args()
    if (args.command == "export") != bool(args.out):
        parser.error("export needs --out, verify does not take it")
    try:
        with Session(connect()) as db:
            open_log(db)
            answer = verify(db, args.tenant, args.against)
            for place in answer["broken"]:
                print(json.dumps(place, ensure_ascii=False))
            print(json.dumps({k: answer[k] for k in ("state", "last_seal", "unsealed_events", "limits")}, ensure_ascii=False))
            if answer["state"] == "broken":
                return 1
            if answer["state"] == "nothing_sealed":
                return 2
            if args.out:
                print(json.dumps({"exported_seals": export(db, args.tenant, args.out)}))
            return 0
    except (OSError, ValueError, SQLAlchemyError) as refused:
        print(f"{type(refused).__name__}: {refused}".splitlines()[0], file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
