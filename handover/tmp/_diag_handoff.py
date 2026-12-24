"""Temporary diagnostic of run 36: the real handoff scope test under in-memory mutations (no file under app/ is changed).

A file mutation changes the runtime fingerprint, so adapter-dependent fixtures fail in setup. Here the mutated behaviour is
patched into the module instead, and the real test is called unchanged.
"""

import inspect
import traceback

import pytest

import app.c3_strategy_handoff as handoff
import app.product_guide_admission as admission
from test_handoff_recipient_scope import api_for_research as research_fixture, pg  # noqa: F401
from test_handoff_recipient_scope import test_recipient_and_receipt_of_another_scope_cannot_be_used_here as real

api_for_research = research_fixture
LAYERS = (
    ('if (view.get("decision") or {}).get("receipt_id") != receipt_id:', "if False:"),
    ("receipt = store.get(KnowledgeCommand, receipt_id)", "receipt = db.get(KnowledgeCommand, UUID(receipt_id))"),
    ("if user.id != recipient_id and (admission or user.id != receipt.actor):", "if False:"),
)
RED_LINE = {"recipient": 26, "receipt-three": 39, "receipt-one": 39}


def mutated_parent(layers):
    source = inspect.getsource(admission._parent)
    for index in layers:
        before, after = LAYERS[index]
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    namespace = dict(admission.__dict__)
    exec(compile(source, "<mutated _parent>", "exec"), namespace)
    return namespace["_parent"]


@pytest.mark.parametrize("kind", ["recipient", "receipt-one", "receipt-three"])
def test_real_test_under_mutation(kind, api_for_research, monkeypatch):
    if kind == "recipient":
        monkeypatch.setattr(handoff, "active_approver", lambda *args, **kwargs: True)
    elif kind == "receipt-one":
        monkeypatch.setattr(admission, "_parent", mutated_parent([0]))
    else:
        monkeypatch.setattr(admission, "_parent", mutated_parent([0, 1, 2]))
    try:
        real(api_for_research)
    except AssertionError as err:
        line = traceback.extract_tb(err.__traceback__)[-1].lineno
        print(f"MUTATION {kind}: RED at line {line}: {str(err)[:120]}")
        assert line == RED_LINE[kind], (kind, line)
    else:
        print(f"MUTATION {kind}: NOT RED")
        assert RED_LINE[kind] is None, kind
