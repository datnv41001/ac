"""Run 70: why does the pointer of an item refuse to move after a revision was inserted by hand on SQLite, when both run in one
transaction of the test's session? Read-only experiment on temporary databases of its own (the metadata of the application is
created there). The same two writes are tried in three settings: two transactions; one raw transaction; one Session."""
import os
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, sys.argv[1])
os.environ.setdefault("AMC_JWT_SECRET", "x" * 32)
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.database import Base  # noqa: E402
import app.main  # noqa: E402,F401  (imports every model)

INSERT = text("INSERT INTO influence_item_revisions (id, tenant_id, item_id, revision, content, digest, author_id, created_at) "
              "VALUES (:x, :t, :i, 2, 'c', :d, :u, CURRENT_TIMESTAMP)")
MOVE = text("UPDATE influence_items SET current_revision = current_revision + 1 WHERE id = :i")


def fresh():
    folder = tempfile.mkdtemp(prefix="amc-r70-probe-")
    engine = create_engine("sqlite:///" + str(Path(folder) / "probe.db"))
    Base.metadata.create_all(engine)
    tenant, client, user, brief, item = (str(uuid4()) for _ in range(5))
    with engine.begin() as db:
        db.execute(text("INSERT INTO influence_briefs (id, tenant_id, client_id, brand_id, title, status, author_id, request_key, request_digest, created_at) "
                        "VALUES (:b, :t, :c, NULL, 'B', 'draft', :u, :k, :d, CURRENT_TIMESTAMP)"),
                   {"b": brief, "t": tenant, "c": client, "u": user, "k": "k", "d": "0" * 64})
        db.execute(text("INSERT INTO influence_items (id, tenant_id, brief_id, kind, author_id, current_revision, created_at) "
                        "VALUES (:i, :t, :b, 'claim', :u, 1, CURRENT_TIMESTAMP)"), {"i": item, "t": tenant, "b": brief, "u": user})
    names = {"x": str(uuid4()), "t": tenant, "i": item, "d": "1" * 64, "u": user}
    return folder, engine, names


def attempt(label, run):
    folder, engine, names = fresh()
    try:
        with engine.connect() as connection:
            try:
                run(connection, names)
                print(label, "-> accepted; current_revision =", connection.scalar(text("SELECT current_revision FROM influence_items")))
            except Exception as error:  # noqa: BLE001
                print(label, "-> REFUSED:", str(error).splitlines()[0][:150])
    finally:
        engine.dispose()
        for name in os.listdir(folder):
            os.unlink(os.path.join(folder, name))
        os.rmdir(folder)


def two(connection, names):
    connection.execute(INSERT, names)
    connection.commit()
    connection.execute(MOVE, names)
    connection.commit()


def one(connection, names):
    connection.execute(INSERT, names)
    connection.execute(MOVE, names)
    connection.commit()


def session(connection, names):
    with Session(bind=connection) as db:
        db.execute(INSERT, names)
        db.execute(MOVE, names)
        db.commit()


attempt("two transactions", two)
attempt("one raw transaction", one)
attempt("one Session", session)


def after_refusal(connection, names):
    """As the test does: a refused statement, a rollback, then the revision and the pointer in the same Session."""
    with Session(bind=connection) as db:
        try:
            db.execute(text("UPDATE influence_items SET kind = 'image' WHERE id = :i"), names)
        except Exception:  # noqa: BLE001
            db.rollback()
        db.execute(INSERT, names)
        print("   revision 2 visible to the Session:", db.execute(text("SELECT count(*) FROM influence_item_revisions WHERE item_id = :i AND revision = 2"), names).scalar())
        db.execute(MOVE, names)
        db.commit()


attempt("Session after a refused statement and a rollback", after_refusal)
