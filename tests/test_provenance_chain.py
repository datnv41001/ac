"""The provenance chain checker: a consistent chain verifies, a tampered link mismatches, a gap is reported, never hidden."""

import json

import pytest

from app.revision_qa import content_digest
from scripts.fetch_workforce_model import DIGEST
from scripts.provenance_chain import PLAN_FIELDS, SIGNED_GROUPS, evaluate, from_evidence

KNOWN_GAPS = {"delivered_text_traced_to_model", "run_state_reflects_result", "customer_can_open_plan"}


def chain():
    plan = {"id": "plan", "revision": 1, "digest": "d" * 64, "objective": "Mục tiêu", "target_outcome": "Kết quả", "duration_days": 14,
            "manifests": {"strategy": {"id": "manifest", "digest": "m" * 64}}}
    run = {"id": "run", "deliverable_id": "doc", "state": "awaiting_qa", "checkpoints": [{}, {}, {}],
           "knowledge": {"campaign_commission": {"plan_id": "plan", "revision": 1, "plan_digest": "d" * 64,
                                                 "manifest_id": "manifest", "manifest_digest": "m" * 64},
                         "registry": {"manifest_digest": "r" * 64}, "c3_manifest": {"id": "manifest", "digest": "m" * 64}}}
    approved = content_digest("Tấm gỗ", "Chiến lược Marketing")
    review = {"id": "review", "deliverable_id": "doc", "digest": approved, "plan": {field: plan[field] for field in PLAN_FIELDS}}
    document = {"id": "doc", "status": "shared", "qa_revision": 3, "qa_approved_revision": 3, "qa_approved_digest": approved,
                "title": "Tấm gỗ", "preview": "Chiến lược Marketing", "run_id": "run", "qa_evidence": {"content_digest": approved}}
    decision = {"run_id": "run", "document_id": "doc", "qa_revision": 3, "content_digest": approved,
                "studio_approvals": {group: {"receipt": group} for group in SIGNED_GROUPS}}
    share = {"review_id": "review", "run_id": "run", "document_id": "doc", "qa_revision": 3, "content_digest": approved}
    queue = {"run_id": "run", "manifest_digest": "m" * 64, "release_digest": "r" * 64, "campaign_plan_digest": "d" * 64}
    evidence = {"review": dict(review), "run": {"id": "run", "checkpoint_count": 3}, "attempts": [{}, {}, {}],
                "model": {"model_sha256": DIGEST}, "fields_replaced_by_editor": 6}
    return {"evidence": evidence, "database": {"review": review, "document": document, "run": run, "queue": queue, "qa": decision,
                                                "share": share, "plan": plan, "plan_approval": {"id": "plan", "digest": "d" * 64, "revision": 1, "status": "approved"}}}


def by_id(facts):
    return {link["id"]: link for link in evaluate(facts)}


def test_consistent_chain_verifies_every_link_and_names_the_known_gaps():
    links = by_id(chain())
    assert not [name for name, link in links.items() if link["status"] == "mismatch"]
    assert {name for name, link in links.items() if link["status"] == "missing"} == KNOWN_GAPS
    assert len([name for name, link in links.items() if link["status"] == "verified"]) == len(links) - len(KNOWN_GAPS)
    # The customer's record is the entry point: it names the document and the approved plan revision.
    assert links["review_names_document"]["left"][0] == "doc" and links["review_names_approved_plan"]["left"][0]["revision"] == 1
    assert links["delivered_text_traced_to_model"]["left"] == {"model_fields_replaced_by_editor": 6}


def test_changed_digest_fails_every_link_that_carries_it():
    facts = chain()
    facts["database"]["review"]["digest"] = "0" * 64
    links = by_id(facts)
    assert [name for name, link in links.items() if link["status"] == "mismatch"] == [
        "review_digest_is_qa_digest", "qa_decision_names_revision", "share_receipt_names_review"]
    assert links["review_digest_is_qa_digest"]["right"][0] != "0" * 64  # the digest is recomputed from the stored text


@pytest.mark.parametrize("row,gap", [("queue", "queue_receipt"), ("qa", "qa_decision"), ("share", "share_receipt"), ("review", "row_customer_record"),
                                     ("document", "row_document"), ("run", "row_run"), ("plan", "row_plan"), ("plan_approval", "row_plan_approval")])
def test_absent_record_is_reported_as_missing(row, gap):
    facts = chain()
    facts["database"][row] = None
    links = by_id(facts)
    assert links[gap]["status"] == "missing"
    assert not [name for name, link in links.items() if link["status"] == "mismatch"]


def test_unsigned_group_and_stale_commission_mismatch():
    facts = chain()
    del facts["database"]["qa"]["studio_approvals"]["measurement"]
    facts["database"]["run"]["knowledge"]["campaign_commission"]["plan_digest"] = "e" * 64
    links = by_id(facts)
    assert {name for name, link in links.items() if link["status"] == "mismatch"} == {
        "independent_signoffs_in_qa_decision", "queue_receipt_names_run_and_plan", "run_commission_names_plan_revision"}


def test_evidence_reader_counts_the_fields_the_editor_replaced(tmp_path):
    (tmp_path / "shared.json").write_text(json.dumps({"response": {"id": "review", "deliverable_id": "doc", "digest": "a" * 64, "version": 1, "plan": None}}), encoding="utf-8")
    (tmp_path / "after-run.json").write_text(json.dumps({"run": {"id": "run", "checkpoint_count": 3}, "plan": {"id": "plan"}, "attempts": [{}],
                                                          "model": {"model_sha256": DIGEST},
                                                          "studio": {"groups": {"research": {"question": "model text", "method": "kept"}}}}), encoding="utf-8")
    (tmp_path / "edited.json").write_text(json.dumps({"edited": {"groups": {"research": {"question": "editor text", "method": "kept"}}}}), encoding="utf-8")
    evidence = from_evidence(tmp_path)
    assert evidence["fields_replaced_by_editor"] == 1 and evidence["review"]["id"] == "review" and evidence["run"]["id"] == "run"
