from contextlib import contextmanager
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.business_workspace import Workspace
from app.database import get_db
from app.knowledge_models import KnowledgeSnapshot
from app.main import app
from app.models import User
from app.workforce_models import WorkforceBrief
from scripts import wf03_strategy_decisions
from c3_fixtures import withdraw
from knowledge_fixtures import accepted
from test_rs02_contract_alignment import CASES, inputs


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_editor_comparison_rechecks_access_before_reading_annotations(api, agency):
    (snap,), setup = inputs(api, agency, CASES[1])
    owner, _, (_, (_, other_scope)) = agency

    def read(expected, foreign=False):
        with contextmanager(app.dependency_overrides[get_db])() as db:
            saved = db.get(KnowledgeSnapshot, snap["id"])
            path = dict(tenant_id=owner["tenant"], client_id=saved.client_id, brand_id=saved.brand_id)
            if foreign:
                path.update(client_id=next(iter(other_scope["clients"])), brand_id=next(iter(other_scope["brands"])))
            ws = Workspace(SimpleNamespace(path_params=path), db.get(User, owner["id"]), db, write=False)
            return wf03_strategy_decisions.compare_manifest(ws, saved.id, expected, db.get(WorkforceBrief, saved.brief_id),
                                                           None, None, {}, "unbound")

    with pytest.raises(ValueError, match="Editorial context"):
        read(snap["digest"])
    with pytest.raises(HTTPException) as wrong_scope:
        read(snap["digest"], foreign=True)
    assert wrong_scope.value.status_code == 404
    with pytest.raises(HTTPException) as stale:
        read("0" * 64)
    assert stale.value.status_code == 409
    accepted(withdraw(api, owner, setup))
    with pytest.raises(HTTPException) as revoked:
        read(snap["digest"])
    assert revoked.value.status_code == 409
