"""Matrix row 3, the qualification of a reviewer: a qualification revision of another tenant, named in the body, cannot authorize a decision here."""

from agency_fixtures import account
from knowledge_fixtures import accepted, revision, scope
from strategy_runtime_fixtures import commission_lab, prepare_review
from test_c3_content_gate import content_lab as gate_fixture, submit_copy
from test_claim_desk import reader
from test_evidence_statement_scope import sqlite_gate_only as gate_only_fixture
from test_research_instruction import EN, api_for_research as research_fixture, pg, request_body, submit
from test_strategy_runtime_handoff import terms as handoff_terms
from test_workforce import workforce as workforce_fixture

api_for_research = research_fixture
content_lab = gate_fixture
workforce = workforce_fixture
sqlite_gate_only = gate_only_fixture

NOT_FOUND = {"detail": "Knowledge resource not found"}
BASIS = {"category": "unclassified", "basis": "Synthetic product materials reviewer", "valid_until": "2099-01-01T00:00:00Z"}


def test_resolution_cannot_stand_on_a_qualification_of_another_tenant(api, sqlite_gate_only, content_lab):
    owner, viewer, editor, path, data, snap = content_lab
    qa = reader(api, owner, "admin")
    mandate = revision(api, owner, data["path"], "content-mandate", "qualification", {"approver_id": qa["id"], **BASIS}, visibility="restricted")
    outsider = account(api, "MandateOutsider")
    foreign_qa = reader(api, outsider, "admin")
    foreign = revision(api, outsider, scope(api, outsider, "Mandate outside"), "content-mandate", "qualification", {"approver_id": foreign_qa["id"], **BASIS}, visibility="restricted")
    handle = next(f["id"] for f in snap["projection"]["facts"] if f["wording"] == "Matte surface")
    submitted = submit_copy(api, path, editor, f"[{handle}] A matte finish for this sample — Indoor use only")
    report = accepted(api.get(path + "/content-evidence", headers=qa["headers"]))
    row = next(r for r in report["statements"] if r["outcome"] == "unresolved")
    values = submitted | {"handle": handle, "statement_id": row["id"], "qualification_revision": mandate["id"],
                          "reason": "Compared the paraphrase with the signed matte finish declaration; the indoor limit remains."}
    endpoint = path + "/content-evidence/resolutions"
    # The qualification of another tenant's reviewer, offered as this reviewer's authority: refused, and nothing is recorded.
    for _ in range(2):
        refused = api.post(endpoint, headers=qa["headers"], json=values | {"qualification_revision": foreign["id"]})
        assert (refused.status_code, refused.json()) == (404, NOT_FOUND)
    assert accepted(api.get(path + "/content-evidence", headers=qa["headers"]))["decisions"] == []
    # Control: the same body with this reviewer's own qualification is accepted.
    accepted(api.post(endpoint, headers=qa["headers"], json=values))
    assert len(accepted(api.get(path + "/content-evidence", headers=qa["headers"]))["decisions"]) == 1


@pg
def test_instruction_decision_and_content_handoff_cannot_name_a_qualification_of_another_tenant(api_for_research):
    api = api_for_research
    with commission_lab(api) as first, commission_lab(api) as second:
        views = [submit(api, lab, EN)[1] for lab in (first, second)]
        mandates = [lab["mandate"]["id"] for lab in (first, second)]
        assert mandates[0] != mandates[1]
        bodies = [request_body(lab, view, next(s for s in view["statements"] if s.get("instruction_review_available"))) for lab, view in zip((first, second), views)]
        # Each reviewer offers the other tenant's real qualification on the instruction route: refused in both directions.
        for lab, body, foreign in ((first, bodies[0], mandates[1]), (second, bodies[1], mandates[0])):
            qa = lab["reviewer"]
            endpoint = lab["doc"] + "/content-evidence/research-instructions"
            for _ in range(2):
                refused = api.post(endpoint, headers=qa["headers"], json=body | {"qualification_revision": foreign})
                assert (refused.status_code, refused.json()) == (404, NOT_FOUND)
            assert accepted(api.get(lab["doc"] + "/content-evidence", headers=qa["headers"]))["decisions"] == []
        # Control: the first reviewer's own qualification is accepted on the instruction route.
        accepted(api.post(first["doc"] + "/content-evidence/research-instructions", headers=first["reviewer"]["headers"], json=bodies[0]))
        recorded = accepted(api.get(first["doc"] + "/content-evidence", headers=first["reviewer"]["headers"]))["decisions"]
        assert recorded and all(d["reviewer"] == first["reviewer"]["id"] for d in recorded)
        # The Studio content handoff of the second tenant's document, decided with the first tenant's qualification: refused.
        prepare_review(api, second)
        qa = second["reviewer"]
        endpoint = second["studio"] + "/content-handoff"
        body = handoff_terms(accepted(api.get(endpoint, headers=qa["headers"])), second)
        for _ in range(2):
            refused = api.post(endpoint, headers=qa["headers"], json=body | {"qualification_revision": mandates[0]})
            assert (refused.status_code, refused.json()) == (404, NOT_FOUND)
        after = accepted(api.get(endpoint, headers=qa["headers"]))
        assert after.get("decision") is None and after["status"] == "needs_decision"
        # Control: the same body with this reviewer's own qualification is accepted.
        decided = accepted(api.post(endpoint, headers=qa["headers"], json=body))
        assert decided["decision"]["recipient_id"] == second["recipient"]["id"]
