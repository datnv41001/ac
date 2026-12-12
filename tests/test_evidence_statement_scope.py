"""Matrix row 3, the evidence decisions: a statement of another document named in the body cannot receive a decision here."""

import pytest
from knowledge_fixtures import accepted, revision
from strategy_runtime_fixtures import commission_lab
from test_c3_content_gate import content_lab as gate_fixture, submit_copy
from test_claim_desk import reader
from test_research_instruction import EN, api_for_research as research_fixture, pg, request_body, submit
from test_workforce import workforce as workforce_fixture

api_for_research = research_fixture
content_lab = gate_fixture
workforce = workforce_fixture


@pytest.fixture
def sqlite_gate_only(request):
    """The content gate lab pins the registry in place of a publisher and exists on SQLite only."""
    variant = getattr(request.node, "callspec", None)
    if variant is not None and variant.params.get("api") == "postgres":
        pytest.skip("The content gate lab is SQLite-only: it pins the registry in place of a publisher")


def test_statement_of_no_document_here_cannot_be_resolved(api, sqlite_gate_only, content_lab):
    owner, viewer, editor, path, data, snap = content_lab
    qa = reader(api, owner, "admin")
    mandate = revision(
        api,
        owner,
        data["path"],
        "content-mandate",
        "qualification",
        {"approver_id": qa["id"], "category": "unclassified", "basis": "Synthetic product materials reviewer", "valid_until": "2099-01-01T00:00:00Z"},
        visibility="restricted",
    )
    handle = next(f["id"] for f in snap["projection"]["facts"] if f["wording"] == "Matte surface")
    terms = submit_copy(api, path, editor, f"[{handle}] A matte finish for this sample — Indoor use only")
    report = accepted(api.get(path + "/content-evidence", headers=qa["headers"]))
    row = next(r for r in report["statements"] if r["outcome"] == "unresolved")
    values = terms | {"handle": handle, "statement_id": row["id"], "qualification_revision": mandate["id"],
                      "reason": "Compared the paraphrase with the signed matte finish declaration; the indoor limit remains."}
    endpoint = path + "/content-evidence/resolutions"
    # A well-formed id that is the statement of no document of this tenant: refused, and nothing is recorded.
    refused = api.post(endpoint, headers=qa["headers"], json=values | {"statement_id": "f" * 64})
    assert refused.status_code == 409, refused.text
    assert accepted(api.get(path + "/content-evidence", headers=qa["headers"]))["decisions"] == []
    # Control: the document's own unresolved statement is resolved by the same reviewer with the same body.
    accepted(api.post(endpoint, headers=qa["headers"], json=values))
    assert len(accepted(api.get(path + "/content-evidence", headers=qa["headers"]))["decisions"]) == 1


@pg
def test_statement_of_another_tenant_document_cannot_be_resolved_here(api_for_research):
    api = api_for_research
    with commission_lab(api) as ctx, commission_lab(api) as other:
        _, view = submit(api, ctx, EN)
        _, other_view = submit(api, other, EN)
        qa = ctx["reviewer"]["headers"]
        own = next(s for s in view["statements"] if s.get("instruction_review_available"))
        foreign = next(s for s in other_view["statements"] if s.get("instruction_review_available"))
        assert own["id"] != foreign["id"]
        body = request_body(ctx, view, own)
        # The other tenant's real statement id, named under this tenant's document: refused on both decision routes.
        for route, terms in (("/resolutions", body | {"handle": "F1"}), ("/research-instructions", body)):
            assert api.post(ctx["doc"] + "/content-evidence" + route, headers=qa, json=terms | {"statement_id": foreign["id"]}).status_code == 409
        # Nothing is recorded: neither here nor on the other tenant's document.
        assert accepted(api.get(ctx["doc"] + "/content-evidence", headers=qa))["decisions"] == []
        other_report = accepted(api.get(other["doc"] + "/content-evidence", headers=other["reviewer"]["headers"]))
        assert other_report["decisions"] == []
