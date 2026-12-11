"""Criterion 4 of M3: the SQL-level negative tests of the plan context insert policy (migration 027, PostgreSQL only).

The SQLite arm does not apply: row policies exist only on PostgreSQL."""

import json
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from agency_fixtures import create
from app.access import set_context
from app.database import engine
from app.security import sign_actor
from test_review_lifecycle import delivery as delivery  # noqa: F401

COLUMNS = "SELECT column_name FROM information_schema.columns WHERE table_schema = 'public' AND table_name = 'client_reviews' ORDER BY ordinal_position"
REPLACED = {"id": ":new_id", "deliverable_id": ":target", "version": ":version", "plan": "CAST(:plan AS jsonb)"}
BLOCK = {"id": "x" * 36, "revision": 1, "digest": "f" * 64, "objective": "More sign-ups", "target_outcome": "Sign-ups", "duration_days": 14}
WRONG_BLOCKS = (
    ("extra key", BLOCK | {"note": "extra key"}),
    ("missing field", {key: value for key, value in BLOCK.items() if key != "objective"}),
    ("field that is JSON null", BLOCK | {"objective": None}),
    ("commission that no run was produced from", BLOCK),
    ("wrong type", BLOCK | {"revision": "1"}),
)


def insert_of(columns):
    """A statement that copies a shared record into a new record of another document, with the plan block replaced."""
    selected = ", ".join(REPLACED.get(name, f'"{name}"') for name in columns)
    return text(f"INSERT INTO public.client_reviews SELECT {selected} FROM public.client_reviews WHERE id = :source")


def attempt(owner, statement, source, target, version, plan):
    """One insert through a session that looks like the owner's authenticated request, as the share request does.
    `plan` is None for SQL NULL, "null" for JSON null and a block for the rest.
    Returns the SQLSTATE of a refusal and the id the new record would have had, or None when it was accepted."""
    new_id = str(uuid4())
    bound = {"new_id": new_id, "source": source, "target": target, "version": version,
             "plan": None if plan is None else plan if isinstance(plan, str) else json.dumps(plan)}
    try:
        with Session(engine) as db, db.begin():
            set_context(db, actor=owner["id"], tenant=owner["tenant"])
            sign_actor(db, owner["id"])
            db.execute(statement, bound)
    except DBAPIError as refused:
        return refused.orig.sqlstate, new_id
    return None, new_id


@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_insert_policy_refuses_a_plan_block_that_is_not_the_commissioned_plan(api, delivery):
    owner, base, _, editor, _, _, _, share, _ = delivery
    shared = share()
    # A shared record cannot be inserted again: the share turns its working copy to "shared", and the permissive
    # share policy asks for an approved one. The twin has the same title, preview and reviewer and is approved
    # but not shared, so a copy of the shared record onto it is refused by the plan policy alone.
    twin = create(api, base + "/deliverables", editor, {"campaign_id": shared["campaign_id"], "title": "Handout", "content": {"client_preview": "Public copy", "internal_prompt": "private-canary"}})
    path = base + "/deliverables/" + twin["id"]
    assert api.post(path + "/submit", headers=editor["headers"]).status_code == 200
    report = api.get(path, headers=owner["headers"]).json()["qa_evidence"]
    assert api.post(path + "/review", headers=owner["headers"], json={"decision": "approved", "note": "private-qa", "expected_content_digest": report["content_digest"], "expected_qa_revision": report["qa_revision"]}).status_code == 200
    with engine.connect() as conn:
        columns = [row[0] for row in conn.execute(text(COLUMNS))]
    assert set(REPLACED) <= set(columns), columns
    statement = insert_of(columns)
    # Controls: with no block, as SQL NULL and as JSON null (the way the ORM binds None), the copy is accepted.
    accepted = [attempt(owner, statement, shared["id"], twin["id"], version, plan) for version, plan in ((1, None), (2, "null"))]
    assert [state for state, _ in accepted] == [None, None], accepted
    refused = [(name, *attempt(owner, statement, shared["id"], twin["id"], version, wrong))
               for version, (name, wrong) in enumerate(WRONG_BLOCKS, start=3)]
    assert [(name, state) for name, state, _ in refused] == [(name, "42501") for name, _ in WRONG_BLOCKS], refused
    for _, kept in accepted:
        shown = api.get(base + "/reviews/" + kept, headers=owner["headers"])
        assert shown.status_code == 200 and shown.json()["plan"] is None
    # A refused insert leaves nothing behind.
    for _, _, missing in refused:
        assert api.get(base + "/reviews/" + missing, headers=owner["headers"]).status_code == 404
