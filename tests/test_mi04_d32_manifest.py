"""Integration through existing Knowledge permissions on a disposable in-memory SQLite DB."""

from contextlib import contextmanager

import pytest

from app.database import get_db
from app.knowledge_models import KnowledgeSnapshot
from app.main import app
from c3_fixtures import withdraw
from knowledge_fixtures import accepted
from test_rs02_contract_alignment import CASES, inputs
from scripts import mi04_d32 as engine


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_recovery_only_while_manifest_is_current(api, agency):
    from scripts.mi04_d32_manifest import reader

    owner = agency[0]
    manifests, setup = inputs(api, agency, CASES[0])
    head = manifests[0]
    sessions = contextmanager(app.dependency_overrides[get_db])
    with sessions() as db:
        saved = db.get(KnowledgeSnapshot, head["id"])
        scope = dict(actor=owner["id"], tenant=owner["tenant"], client=saved.client_id, brand=saved.brand_id)
        brief = saved.brief_id

    def read_for(target, digest=head["digest"]):
        return reader(sessions, target, head["id"], digest, brief)

    read = read_for(scope)
    ticket, _ = engine.issue(read)
    bad = {"fake": "unapproved result"}
    before = engine.receive(read, ticket, bad)
    assert before["strategy"] is None and before["recovery"]["binding"]["manifest_digest"] == head["digest"]
    assert before["recovery"]["binding"]["measurement"]["contract"] == head["projection"].get("measurement_contract")
    for field in ("tenant", "client", "brand", "actor"):
        with pytest.raises(engine.AccessDenied):
            engine.issue(read_for(scope | {field: "outside"}))
    with pytest.raises(engine.AccessDenied):
        engine.issue(read_for(scope, "0" * 64))
    accepted(withdraw(api, owner, setup))
    with pytest.raises(engine.AccessDenied, match="snapshot unavailable"):
        engine.receive(read, ticket, bad)
