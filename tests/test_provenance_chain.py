"""The provenance chain checker: a consistent chain verifies, a tampered link mismatches, a gap is reported, never hidden."""

import json

import pytest

from app.revision_qa import content_digest
from scripts.fetch_workforce_model import DIGEST
from scripts.provenance_chain import BUILD, IMAGE, PLAN_FIELDS, SIGNED_GROUPS, evaluate, from_evidence

KNOWN_GAPS = {"delivered_text_traced_to_model", "run_state_reflects_result", "customer_can_open_plan", "provenance_names_the_three_links",
              "model_server_is_the_pinned_one"}


def chain():
    plan = {"id": "plan", "revision": 1, "digest": "d" * 64, "objective": "Mục tiêu", "target_outcome": "Kết quả", "duration_days": 14,
            "manifests": {"strategy": {"id": "manifest", "digest": "m" * 64}}}
    run = {"id": "run", "deliverable_id": "doc", "state": "awaiting_qa", "checkpoints": [{}, {}, {}],
           "knowledge": {"campaign_commission": {"plan_id": "plan", "revision": 1, "plan_digest": "d" * 64,
                                                 "manifest_id": "manifest", "manifest_digest": "m" * 64},
                         "registry": {"manifest_digest": "r" * 64}, "c3_manifest": {"id": "manifest", "digest": "m" * 64}}}
    approved = content_digest("Tấm gỗ", "Chiến lược Marketing")
    review = {"id": "review", "version": 2, "deliverable_id": "doc", "digest": approved, "plan": {field: plan[field] for field in PLAN_FIELDS}}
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


def complete():
    """The same chain with what the journey writes after the customer answered."""
    facts = chain()
    ev, db = facts["evidence"], facts["database"]
    ev["model"]["server"] = {"build": BUILD, "image": IMAGE, "mounted_weights": DIGEST, "known_answer": {"recorded": "3f302d875e09", "returned": "3f302d875e09"}}
    db["queue"]["receipt_id"], db["plan_approval"]["receipt_id"] = "queue-receipt", "approval-receipt"
    db["entry"] = "approved"
    db["entry_row"] = {"kind": "approved", "actor_id": "buyer", "review_id": "review", "digest": db["review"]["digest"], "note": "private-customer"}
    plan = {field: db["plan"][field] for field in PLAN_FIELDS}
    sent = {"review_id": "review", "version": 2, "revision": 3, "digest": db["review"]["digest"]}
    ev["handoff"] = {"state": "customer_approved", "document": {"id": "doc"}, "run": {"id": "run"}, "sent": sent,
                     "decision": {"kind": "approved", "by": {"id": "buyer"}, "review_id": "review", "digest": db["review"]["digest"],
                                  "note": "private-customer", "current": True},
                     "provenance": {"plan": {**plan, "approval": {"receipt": "approval-receipt"}},
                                    "dispatch": {"receipt_id": "queue-receipt", **{key: db["queue"][key] for key in ("manifest_digest", "release_digest", "campaign_plan_digest")}},
                                    "recipient_version": {"kind": "customer", **sent}}}
    ev["customer_access"] = {"opened_plan": plan, "customer_review_http": 200, "customer_plan_http": 404, "agency_plan_http": 200}
    return facts


def test_a_complete_chain_leaves_only_the_text_of_the_model_and_the_decision_of_ad_40():
    links = by_id(complete())
    assert {name: link["status"] for name, link in links.items() if link["status"] != "verified"} == {
        "delivered_text_traced_to_model": "missing", "customer_can_open_plan": "by_design"}


@pytest.mark.parametrize("part,key,value,status", [
    ("plan", "digest", "0" * 64, "mismatch"), ("plan", "revision", 2, "mismatch"), ("plan", "approval", {"receipt": "other"}, "mismatch"),
    ("plan", "approval", None, "missing"), ("dispatch", "receipt_id", "other", "mismatch"), ("dispatch", "campaign_plan_digest", None, "missing"),
    ("recipient_version", "digest", "0" * 64, "mismatch"), ("recipient_version", "version", 1, "mismatch"), ("recipient_version", "revision", 2, "mismatch")])
def test_each_of_the_three_links_is_compared_with_its_stored_row(part, key, value, status):
    facts = complete()
    facts["evidence"]["handoff"]["provenance"][part][key] = value
    assert by_id(facts)["provenance_names_the_three_links"]["status"] == status
    facts["evidence"]["handoff"]["provenance"][part] = None
    assert by_id(facts)["provenance_names_the_three_links"]["status"] == "missing"


@pytest.mark.parametrize("key,value", [("kind", "rejected"), ("by", {"id": "someone"}), ("review_id", "v1"), ("note", "other words"), ("current", False)])
def test_an_answer_that_is_not_the_customers_entry_mismatches(key, value):
    facts = complete()
    facts["evidence"]["handoff"]["decision"][key] = value
    link = by_id(facts)["customer_answer_reaches_the_agency"]
    assert link["status"] == "mismatch" and "private-customer" not in json.dumps(link)
    facts["evidence"]["handoff"]["decision"] = None  # the customer answered and the agency is not told
    assert by_id(facts)["customer_answer_reaches_the_agency"]["status"] == "mismatch"


@pytest.mark.parametrize("access,status", [
    ({"customer_plan_http": 200}, "mismatch"), ({"customer_plan_http": None}, "missing"), ({"opened_plan": None}, "missing"),
    ({"opened_plan": {"id": "plan"}}, "mismatch"),
    ({"customer_review_http": 404}, "mismatch"),  # a session that reads nothing proves nothing about the plan
    ({"agency_plan_http": 404}, "mismatch"),  # a wrong address is refused to everybody
])
def test_the_refusal_of_the_plan_counts_as_decided_only_when_it_was_measured(access, status):
    facts = complete()
    facts["evidence"]["customer_access"].update(access)
    assert by_id(facts)["customer_can_open_plan"]["status"] == status


def test_only_own_text_of_the_model_in_the_customers_copy_traces_it():
    facts = complete()
    words, asked, composed = "So sánh hai loại tấm gỗ", 'Tấm gỗ "sồi trắng"\ncho phòng thu', "Đặt quy cách trước biểu mẫu"
    facts["evidence"]["attempts"] = [{"messages": [{"content": json.dumps({"reference": {"product": asked}}, ensure_ascii=False)}], "raw_output": {"a": words, "b": asked, "c": composed, "source_ids": ["S1"]}}, {}, {}]
    facts["evidence"]["suggestions"] = {"client_strategy": {"decision": composed}}

    def link(preview):
        facts["database"]["document"]["preview"] = preview
        return by_id(facts)["delivered_text_traced_to_model"]

    assert link("Chiến lược. " + asked + " " + composed)["status"] == "missing"  # the brief and the Studio said this without a model
    assert link("Chiến lược.")["left"] == {"model_fields_replaced_by_editor": 6, "model_texts": 1, "model_texts_in_the_customers_copy": 0}
    assert link("Chiến lược: so sánh hai  loại tấm gỗ.")["status"] == "verified"


@pytest.mark.parametrize("change,status", [
    ({"build": None}, "missing"), ({"build": "b1-other"}, "mismatch"), ({"image": "sha256:" + "0" * 64}, "mismatch"), ({"mounted_weights": "0" * 64}, "mismatch"),
    ({"known_answer": None}, "missing"), ({"known_answer": {"recorded": "3f302d875e09", "returned": "000000000000"}}, "mismatch")])
def test_weights_on_the_disk_do_not_make_another_server_the_pinned_model(change, status):
    facts = complete()
    facts["evidence"]["model"]["server"].update(change)
    links = by_id(facts)
    assert links["run_called_pinned_model"]["status"] == "verified"  # the file is there and the calls were made
    assert links["model_server_is_the_pinned_one"]["status"] == status


def test_a_fixture_has_no_weights_and_a_refused_attempt_is_kept():
    facts = complete()
    facts["evidence"]["model"] = {"provider": "fixture", "model_sha256": None}
    links = by_id(facts)
    assert links["run_called_pinned_model"]["status"] == links["model_server_is_the_pinned_one"]["status"] == "missing"
    facts["evidence"]["model"] = {"model_sha256": "0" * 64}
    assert by_id(facts)["run_called_pinned_model"]["status"] == "mismatch"
    facts["evidence"]["model"] = {"model_sha256": DIGEST}
    facts["evidence"]["attempts"].append({"error": "provider_or_format"})
    assert by_id(facts)["run_called_pinned_model"]["status"] == "verified"
    facts["evidence"]["attempts"].append({})
    assert by_id(facts)["run_called_pinned_model"]["status"] == "mismatch"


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


@pytest.mark.parametrize("run,sent,expected", [
    ({"id": "run"}, {"version": 2, "revision": 3}, "verified"),
    ({}, {"version": 2, "revision": 3}, "missing"),
    ({"id": None}, {"version": 2, "revision": 3}, "missing"),
    ({"id": "run"}, {"revision": 3}, "missing"),
    ({"id": "run"}, {"version": None, "revision": 3}, "missing"),
    ({"id": "run"}, {"version": 2}, "missing"),
    ({"id": "run"}, {"version": 2, "revision": None}, "missing"),
    ({"id": "other"}, {"version": 2, "revision": 3}, "mismatch"),
    ({"id": 7}, {"version": 2, "revision": 3}, "mismatch"),
    ({"id": "run"}, {"version": 1, "revision": 3}, "mismatch"),
    ({"id": "run"}, {"version": 2, "revision": 2}, "mismatch"),
    ({"id": "run"}, {"version": "2", "revision": 3}, "mismatch"),
    ({"id": "run"}, {"version": 2, "revision": "3"}, "mismatch"),
    ({"id": "run"}, {"version": 2.0, "revision": 3}, "mismatch"),
    ({"id": "run"}, {"version": 2, "revision": 3.0}, "mismatch"),
    # A gap cannot hide a contradiction, whichever field is checked first.
    ({}, {"version": 1, "revision": 3}, "mismatch"),
    ({"id": "other"}, {"version": 2, "revision": None}, "mismatch"),
])
def test_handoff_evidence_identifies_run_sent_version_and_approved_revision(tmp_path, run, sent, expected):
    facts = chain()
    ev, db = facts["evidence"], facts["database"]
    answer = {"state": "with_customer", "document": {"id": "doc"}, "run": run,
              "sent": {"review_id": "review", "digest": db["review"]["digest"], **sent}}
    save_inputs(tmp_path, ev, db, {"response": answer})
    facts["evidence"] = from_evidence(tmp_path)
    assert by_id(facts)["run_state_reflects_result"]["status"] == expected


@pytest.mark.parametrize("sent_value", [True, 1.0, False, 0, -1, [], {"note": "private-customer"}])
def test_handoff_rejects_invalid_numbers_even_if_equal_in_python(sent_value):
    facts = chain()
    facts["database"]["review"]["version"] = 1
    facts["evidence"]["handoff"] = {"sent": {"version": sent_value}}
    link = by_id(facts)["run_state_reflects_result"]
    assert link["status"] == link["checks"]["sent.version"] == "mismatch"
    assert "private-customer" not in json.dumps(link)


@pytest.mark.parametrize("wrapper,status", [
    ({}, "missing"), (None, "missing"), ({"response": {}}, "missing"), ({"response": None}, "missing"),
    ({"response": {"document": []}}, "mismatch"), ({"response": {"run": "private-value"}}, "mismatch"),
    ({"response": []}, "mismatch"), ({"response": {"sent": False}}, "mismatch"),
])
def test_incomplete_handoff_envelopes_never_verify(tmp_path, wrapper, status):
    facts = chain()
    ev, db = facts["evidence"], facts["database"]
    save_inputs(tmp_path, ev, db, wrapper)
    facts["evidence"] = from_evidence(tmp_path)
    link = by_id(facts)["run_state_reflects_result"]
    assert link["status"] == status and "private-value" not in json.dumps(link)


def save_inputs(folder, ev, db, wrapper):
    after = {"run": ev["run"], "plan": db["plan"], "attempts": ev["attempts"], "model": ev["model"]}
    (folder / "shared.json").write_text(json.dumps({"response": ev["review"]}), encoding="utf-8")
    (folder / "after-run.json").write_text(json.dumps(after), encoding="utf-8")
    (folder / "handoff.json").write_text(json.dumps(wrapper), encoding="utf-8")


@pytest.mark.parametrize("revision,status,exit_code", [(3, "verified", 0), (2, "mismatch", 1), (None, "missing", 0)])
def test_summary_only_retains_field_status_but_no_customer_content(tmp_path, monkeypatch, revision, status, exit_code):
    import sys
    from scripts import provenance_chain

    facts = chain()
    ev, db = facts["evidence"], facts["database"]
    answer = {"state": "with_customer", "run": {"id": "run"}, "document": {"id": "doc", "title": "private-title"},
              "sent": {"review_id": "review", "digest": db["review"]["digest"], "version": 2, "revision": revision},
              "decision": {"note": "private-note", "by": {"email": "private-email"}}}
    save_inputs(tmp_path, ev, db, {"response": answer})
    out = tmp_path / "receipt.json"
    monkeypatch.setenv("AMC_MIGRATION_DSN", "unused")
    monkeypatch.setattr(provenance_chain, "from_database", lambda dsn, evidence: db)
    monkeypatch.setattr(sys, "argv", ["provenance_chain.py", "--evidence", str(tmp_path), "--out", str(out), "--summary-only"])
    assert provenance_chain.main() == exit_code
    raw = out.read_text(encoding="utf8")
    receipt = json.loads(raw)
    link = next(row for row in receipt["links"] if row["id"] == "run_state_reflects_result")
    assert link["status"] == link["checks"]["sent.revision"] == status
    assert receipt["counts"]["mismatch"] == exit_code
    assert all(marker not in raw for marker in ("private-", "Mục tiêu", "Kết quả", "evidence_folder", db["review"]["digest"]))
    assert all(set(row) <= {"id", "status", "checks"} for row in receipt["links"])
