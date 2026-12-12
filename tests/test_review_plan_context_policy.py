"""Criterion 4 of M3: the SQL-level negative tests of the plan context insert policy (migration 027, PostgreSQL only).

The SQLite arm does not apply: row policies exist only on PostgreSQL."""

import json
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from agency_fixtures import create
from app.access import set_context, set_worker_scope
from app.database import engine
from app.security import sign_actor
from app.workforce_models import WorkforceBrief, WorkforceRun
from test_review_lifecycle import delivery as delivery  # noqa: F401

COLUMNS = "SELECT column_name FROM information_schema.columns WHERE table_schema = 'public' AND table_name = 'client_reviews' ORDER BY ordinal_position"
REPLACED = {"id": ":new_id", "deliverable_id": ":target", "version": ":version", "plan": "CAST(:plan AS jsonb)"}
BLOCK = {"id": "x" * 36, "revision": 1, "digest": "f" * 64, "objective": "More sign-ups", "target_outcome": "Sign-ups", "duration_days": 14}
# The same commission as the queue path stores it on a run produced from an approved plan (execution_terms in
# app/campaign_planner.py): the five fields the policy compares with the block, under their names on the run.
COMMISSION = {"plan_id": BLOCK["id"], "revision": BLOCK["revision"], "plan_digest": BLOCK["digest"],
              "target_outcome": BLOCK["target_outcome"], "duration_days": BLOCK["duration_days"]}
WRONG_BLOCKS = (
    ("extra key", BLOCK | {"note": "extra key"}),
    ("missing field", {key: value for key, value in BLOCK.items() if key != "objective"}),
    ("field that is JSON null", BLOCK | {"objective": None}),
    ("commission that no run was produced from", BLOCK),
    ("wrong type", BLOCK | {"revision": "1"}),
)
# Each block is the commissioned block with one bound field changed. The comparisons with the run's commission
# only run when a commissioned run of the target document exists, which the first test never has.
NEAR_BLOCKS = (
    ("another plan", {"id": "y" * 36}),
    ("another revision", {"revision": 2}),
    ("another digest", {"digest": "0" * 64}),
    ("another target outcome", {"target_outcome": "Phone calls"}),
    ("another horizon", {"duration_days": 21}),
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


def approved_twin(api, base, owner, editor, campaign_id):
    """An approved document of the campaign that has the title, preview and reviewer of the shared record and was not
    shared, so a copy of the shared record onto it is refused by the plan policy alone. Returns its id."""
    twin = create(api, base + "/deliverables", editor, {"campaign_id": campaign_id, "title": "Handout", "content": {"client_preview": "Public copy", "internal_prompt": "private-canary"}})
    path = base + "/deliverables/" + twin["id"]
    assert api.post(path + "/submit", headers=editor["headers"]).status_code == 200
    report = api.get(path, headers=owner["headers"]).json()["qa_evidence"]
    assert api.post(path + "/review", headers=owner["headers"], json={"decision": "approved", "note": "private-qa", "expected_content_digest": report["content_digest"], "expected_qa_revision": report["qa_revision"]}).status_code == 200
    return twin["id"]


def store_run(owner, editor, brief_id, document, commission):
    """A run of `document` that carries the commission. The insert policy asks for a queued run without a document,
    so this is the ORM insert the queue path performs, then the update that binds the finished document to the run,
    in an editor's session with the worker's scope as the update policy asks. The queue path itself needs an approved
    plan, a published registry release and a worker, and exists without the model only in the AD-02 journeys."""
    with Session(engine) as db, db.begin():
        set_context(db, actor=owner["id"], tenant=owner["tenant"])
        sign_actor(db, owner["id"])
        brief = db.get(WorkforceBrief, brief_id)
        run = WorkforceRun(tenant_id=brief.tenant_id, client_id=brief.client_id, brand_id=brief.brand_id, campaign_id=brief.campaign_id,
                           brief_id=brief.id, plan=[], knowledge={"campaign_commission": commission}, budget_microusd=0)
        db.add(run)
        db.flush()
        run_id, scope, tenant = run.id, {"client": brief.client_id, "brand": brief.brand_id, "campaign": brief.campaign_id}, brief.tenant_id
    with Session(engine) as db, db.begin():
        set_context(db, actor=editor["id"], tenant=tenant)
        set_worker_scope(db, **scope)
        bound = db.execute(text("UPDATE public.workforce_runs SET deliverable_id = :document, state = 'awaiting_qa' WHERE id = :run"),
                           {"document": document, "run": run_id}).rowcount
    assert bound == 1, bound
    return run_id


@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_insert_policy_refuses_a_plan_block_that_is_not_the_commissioned_plan(api, delivery):
    owner, base, _, editor, _, _, _, share, _ = delivery
    shared = share()
    # A shared record cannot be inserted again: the share turns its working copy to "shared", and the permissive
    # share policy asks for an approved one.
    twin = approved_twin(api, base, owner, editor, shared["campaign_id"])
    with engine.connect() as conn:
        columns = [row[0] for row in conn.execute(text(COLUMNS))]
    assert set(REPLACED) <= set(columns), columns
    statement = insert_of(columns)
    # Controls: with no block, as SQL NULL and as JSON null (the way the ORM binds None), the copy is accepted.
    controls = [attempt(owner, statement, shared["id"], twin, version, plan) for version, plan in ((1, None), (2, "null"))]
    assert [state for state, _ in controls] == [None, None], controls
    refused = [(name, *attempt(owner, statement, shared["id"], twin, version, wrong))
               for version, (name, wrong) in enumerate(WRONG_BLOCKS, start=3)]
    assert [(name, state) for name, state, _ in refused] == [(name, "42501") for name, _ in WRONG_BLOCKS], refused
    for _, kept in controls:
        shown = api.get(base + "/reviews/" + kept, headers=owner["headers"])
        assert shown.status_code == 200 and shown.json()["plan"] is None
    # A refused insert leaves nothing behind.
    for _, _, missing in refused:
        assert api.get(base + "/reviews/" + missing, headers=owner["headers"]).status_code == 404


@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_insert_policy_accepts_the_block_of_the_commission_of_a_run_of_this_document(api, delivery):
    owner, base, readers, editor, _, _, _, share, _ = delivery
    shared = share()
    twin = approved_twin(api, base, owner, editor, shared["campaign_id"])
    brief = create(api, base + "/workforce/briefs", owner, {"title": "Commissioned run", "campaign_id": shared["campaign_id"], "recipient_id": readers[0][0]["id"]})
    with engine.connect() as conn:
        columns = [row[0] for row in conn.execute(text(COLUMNS))]
    statement = insert_of(columns)
    # No run of this document was produced from the plan yet: the block names a commission that does not exist here.
    assert attempt(owner, statement, shared["id"], twin, 1, BLOCK)[0] == "42501"
    store_run(owner, editor, brief["id"], twin, COMMISSION)
    # The block that is the commission of the run of this document is accepted, and read back with its six fields.
    state, kept = attempt(owner, statement, shared["id"], twin, 2, BLOCK)
    assert state is None, state
    shown = api.get(base + "/reviews/" + kept, headers=owner["headers"])
    assert shown.status_code == 200 and shown.json()["plan"] == BLOCK
    # One bound field off, with a commissioned run of this document to compare against: refused, nothing left behind.
    near = [(name, BLOCK | change) for name, change in NEAR_BLOCKS]
    refused = [(name, *attempt(owner, statement, shared["id"], twin, version, wrong))
               for version, (name, wrong) in enumerate(near, start=3)]
    assert [(name, state) for name, state, _ in refused] == [(name, "42501") for name, _ in near], refused
    for _, _, missing in refused:
        assert api.get(base + "/reviews/" + missing, headers=owner["headers"]).status_code == 404
