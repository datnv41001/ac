"""Bind a synthetic pilot rehearsal to the exact guide approved in the PostgreSQL fixture."""

import pytest

from agency_fixtures import postgres_api
from knowledge_fixtures import accepted
from product_guide_fixtures import guide_case, order_assessment
from scripts.pilot_chain import assess_chain, demo_record, guide_reference
from test_product_guide_order_qa import produce
from test_product_guide_studio import version
from test_registry import PG


@PG
def test_synthetic_pilot_requires_an_independently_approved_guide_edition():
    with postgres_api() as api, guide_case(api) as ctx:
        editor, signer = (ctx[name]["headers"] for name in ("recipient", "reviewer"))
        task, doc = produce(api, ctx)
        studio = doc + "/studio/product-guide"
        draft = accepted(api.get(studio, headers=signer))
        with pytest.raises(ValueError):
            guide_reference(draft)

        accepted(api.post(doc + "/submit", headers=editor, json=version(draft)))
        assessment = order_assessment(draft, "ordered")
        decision = version(draft) | {
            "decision": "approved",
            "note": "Checked the ordered steps and dry-card restriction against the signed order.",
            "guide_review": assessment,
        }
        accepted(api.post(doc + "/review", headers=signer, json=decision))
        approved = accepted(api.get(studio, headers=editor))
        assert approved["qa_receipt"] and approved["guide_review"] == assessment
        ref = guide_reference(approved)
        assert ref == {
            "run_id": task["run_id"],
            "document_id": doc.rsplit("/", 1)[-1],
            "revision": draft["revision"],
            "content_digest": draft["content_digest"],
            "order_digest": draft["work_order"]["digest"],
            "qa_receipt": approved["order_review_receipt"],
        }
        with pytest.raises(ValueError):
            guide_reference(approved | {"guide": approved["guide"] | {"title": "Changed after QA"}})
        with pytest.raises(ValueError):
            guide_reference(approved | {"order_review_receipt": "other"})
        record = demo_record(reference=ref)
        record["editions"][0]["qa"].update(creator=ctx["recipient"]["id"], reviewer=ctx["reviewer"]["id"])
        assert assess_chain(record)["complete"] is True
