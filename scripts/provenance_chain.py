"""Walk one shared document from the customer's record back to the approved plan and check every link by id and digest.

Read-only. Inputs are the evidence folder of one journey run and a PostgreSQL database (``AMC_MIGRATION_DSN``).
Every link ends as ``verified``, ``missing`` or ``mismatch``. Full receipts may include private plan data and local paths.
Use --summary-only to keep only check names, statuses and counts.
Exit status 1 when any link mismatches; a missing link is reported, not hidden.

Usage, from the repository root with the lab environment loaded:
  python scripts/provenance_chain.py --evidence <folder> --out <receipt.json>
"""

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.handoff_outcome import AFTER_SHARE  # noqa: E402
from app.revision_qa import content_digest  # noqa: E402
from scripts.fetch_workforce_model import DIGEST  # noqa: E402

PLAN_FIELDS = ("id", "revision", "digest", "objective", "target_outcome", "duration_days")
SIGNED_GROUPS = {"research", "strategy", "measurement", "client_strategy", "client_measurement"}


def _same(left, right):
    return "verified" if left == right else "mismatch"


def _link(links, name, left, right, note=""):
    status = _same(left, right)
    links.append({"id": name, "status": status, "left": left, "right": right, "note": note})
    return status


def handoff_link(answer, run, document, review, entry):
    """Compare the public result with its stored references, never copying customer input into the link."""
    expected = {
        "state": AFTER_SHARE.get(entry if entry is not None else "pending"),
        "document.id": document.get("id"),
        "run.id": run.get("id"),
        "sent.review_id": review.get("id"),
        "sent.digest": review.get("digest"),
        "sent.version": review.get("version"),
        "sent.revision": document.get("qa_approved_revision"),
    }

    def check(path, target):
        value = answer
        for key in path.split("."):
            if value is None:
                break
            if not isinstance(value, dict):
                return "mismatch"
            value = value.get(key)
        for item in (value, target):
            if item is None:
                continue
            if path in ("sent.version", "sent.revision"):
                if type(item) is not int or item < 1:
                    return "mismatch"
            elif not isinstance(item, str) or not item.strip():
                return "mismatch"
        if value is None or target is None:
            return "missing"
        return _same(value, target)

    checks = {key: check(key, target) for key, target in expected.items()}
    if expected["state"] is None:
        checks["state"] = "mismatch"
    if not answer and run.get("state") != "awaiting_qa":
        checks["run.state"] = "mismatch"
    # A missing field must not hide a contradiction in another field.
    status = next(result for result in ("mismatch", "missing", "verified") if result in checks.values())
    return {"id": "run_state_reflects_result", "status": status, "checks": checks, "left": None, "right": None,
            "note": "GET .../workforce/runs/{rid}/handoff compared with stored release and QA revision"}


def evaluate(facts):
    """Pure check of one gathered chain. ``facts`` holds ``evidence`` and ``database`` parts; any may lack a row."""
    ev, db = facts["evidence"], facts["database"]
    review, run, plan, approval = db["review"], db["run"], db["plan"], db["plan_approval"]
    document, queue, qa, share = db["document"], db["queue"], db["qa"], db["share"]
    links = []

    def missing(name, note):
        links.append({"id": name, "status": "missing", "left": None, "right": None, "note": note})

    for name, row, note in (("customer_record", review, "no shared record in client_reviews"), ("document", document, "no deliverable"),
                            ("run", run, "no workforce run"), ("plan", plan, "no plan proposal"), ("plan_approval", approval, "no plan approval")):
        if row is None:
            missing("row_" + name, note)
    if any(link["status"] == "missing" for link in links):
        return links

    commission = run["knowledge"].get("campaign_commission") or {}
    registry = run["knowledge"].get("registry") or {}
    manifest = run["knowledge"].get("c3_manifest") or {}
    # 1. The customer's record names the document the run produced.
    _link(links, "review_names_document", [review["deliverable_id"], document["id"], run["deliverable_id"]], [document["id"]] * 3)
    # 2. What the customer reads is the digest QA approved, recomputed from the stored title and preview.
    recomputed = content_digest(document["title"], document["preview"])
    _link(links, "review_digest_is_qa_digest", [review["digest"], document["qa_approved_digest"], (document["qa_evidence"] or {}).get("content_digest")],
          [recomputed] * 3)
    # 3. The QA decision names this document revision, this run and that digest.
    if qa is None:
        missing("qa_decision", "no c3_qa decision for the approved revision")
    else:
        _link(links, "qa_decision_names_revision", [qa["document_id"], qa["run_id"], qa["qa_revision"], qa["content_digest"]],
              [document["id"], run["id"], document["qa_approved_revision"], review["digest"]])
        signed = set((qa.get("studio_approvals") or {}))
        links.append({"id": "independent_signoffs_in_qa_decision", "status": _same(signed, SIGNED_GROUPS), "left": sorted(signed),
                      "right": sorted(SIGNED_GROUPS), "note": "groups signed before the final QA decision"})
    # 4. The document names the run; the run names the document.
    _link(links, "document_names_run", [document["run_id"], ev["run"].get("id")], [run["id"]] * 2)
    _link(links, "run_names_document", [run["deliverable_id"]], [document["id"]])
    # 5. The queue receipt binds the run to its manifest, the registry release and the approved plan digest.
    if queue is None:
        missing("queue_receipt", "no c3_queue command for the run")
    else:
        _link(links, "queue_receipt_names_run_and_plan", [queue["run_id"], queue["manifest_digest"], queue["release_digest"], queue["campaign_plan_digest"]],
              [run["id"], manifest.get("digest"), registry.get("manifest_digest"), commission.get("plan_digest")])
    # 6. The commission on the run points at the stored plan revision and at one manifest of that plan.
    _link(links, "run_commission_names_plan_revision", [commission.get("plan_id"), commission.get("revision"), commission.get("plan_digest")],
          [plan["id"], plan["revision"], plan["digest"]])
    refs = [ref for ref in (plan.get("manifests") or {}).values() if ref.get("id") == manifest.get("id") and ref.get("digest") == manifest.get("digest")]
    _link(links, "run_commission_names_plan_manifest", [commission.get("manifest_id"), commission.get("manifest_digest"), len(refs)],
          [manifest.get("id"), manifest.get("digest"), 1])
    # 7. The plan revision was approved by its digest.
    _link(links, "plan_revision_approved", [approval["id"], approval["digest"], approval["revision"], approval["status"]],
          [plan["id"], plan["digest"], plan["revision"], "approved"])
    # 8. The customer's record carries exactly the public six fields of that plan revision.
    _link(links, "review_names_approved_plan", [review.get("plan"), ev["review"].get("plan")],
          [{field: plan.get(field) for field in PLAN_FIELDS}] * 2)
    # 9. The share receipt names the customer's record, the approved revision and the digest.
    if share is None:
        missing("share_receipt", "no c3_share command for the customer's record")
    else:
        _link(links, "share_receipt_names_review", [share["review_id"], share["run_id"], share["document_id"], share["qa_revision"], share["content_digest"]],
              [review["id"], run["id"], document["id"], document["qa_approved_revision"], review["digest"]])
    # 10. The run really called the pinned model; the evidence keeps every attempt.
    attempts = ev.get("attempts", [])
    _link(links, "run_called_pinned_model", [len(run["checkpoints"]), ev["run"].get("checkpoint_count"), len(attempts), (ev.get("model") or {}).get("model_sha256")],
          [len(attempts)] * 3 + [DIGEST], "checkpoints on the run, in the evidence, attempts kept, weights digest")
    # 11. Known gaps: reported, never counted as verified.
    replaced = ev.get("fields_replaced_by_editor")
    links.append({"id": "delivered_text_traced_to_model", "status": "missing", "left": {"model_fields_replaced_by_editor": replaced},
                  "right": None, "note": "no delivered sentence can be traced to the model when the editor replaced the model's fields"})
    links.append(handoff_link(ev.get("handoff"), run, document, review, db.get("entry")))
    links.append({"id": "customer_can_open_plan", "status": "missing", "left": sorted(review.get("plan") or {}), "right": None,
                  "note": "the record names the plan revision; plans are approved by the agency and are not readable by the customer"})
    return links


def from_evidence(folder):
    shared = json.loads((folder / "shared.json").read_text(encoding="utf-8"))["response"]
    after = json.loads((folder / "after-run.json").read_text(encoding="utf-8"))
    edited_path = folder / "edited.json"
    replaced = None
    if edited_path.exists():
        edited = json.loads(edited_path.read_text(encoding="utf-8"))["edited"]["groups"]
        produced = after["studio"]["groups"]
        replaced = sum(1 for group, fields in produced.items() for field, value in fields.items() if edited.get(group, {}).get(field) != value)
    handoff = folder / "handoff.json"
    wrapper = json.loads(handoff.read_text(encoding="utf-8")) if handoff.exists() else None
    answer = wrapper.get("response") if isinstance(wrapper, dict) else wrapper
    return {"handoff": answer,
            "review": {key: shared.get(key) for key in ("id", "deliverable_id", "digest", "version", "plan")}, "run": dict(after["run"]),
            "plan": dict(after["plan"]), "attempts": after["attempts"], "model": after["model"], "fields_replaced_by_editor": replaced}


def from_database(dsn, evidence):
    import psycopg

    review_id, run_id, plan_id = evidence["review"]["id"], evidence["run"]["id"], evidence["plan"]["id"]
    with psycopg.connect(dsn) as conn:
        conn.read_only = True
        conn.execute("SET default_transaction_read_only = on")
        cur = conn.execute("SELECT id, deliverable_id, version, digest, plan FROM public.client_reviews WHERE id=%s", (review_id,))
        names = [d.name for d in cur.description]
        row = cur.fetchone()
        review = dict(zip(names, row)) if row else None
        entry = conn.execute("SELECT kind FROM public.review_entries WHERE review_id=%s AND kind <> 'comment'", (review_id,)).fetchone()
        cur = conn.execute(
            "SELECT d.id, d.status, d.qa_revision, d.qa_approved_revision, d.qa_approved_digest, d.title, d.content->>'client_preview' AS preview,"
            " d.content->>'workforce_run_id' AS run_id, d.qa_evidence FROM public.deliverables d WHERE d.id=%s", (evidence["review"]["deliverable_id"],))
        names = [d.name for d in cur.description]
        row = cur.fetchone()
        document = dict(zip(names, row)) if row else None
        cur = conn.execute("SELECT id, state, deliverable_id, checkpoints, knowledge FROM public.workforce_runs WHERE id=%s", (run_id,))
        names = [d.name for d in cur.description]
        row = cur.fetchone()
        run = dict(zip(names, row)) if row else None
        if run is not None and run["knowledge"].get("campaign_commission"):
            manifest_id = run["knowledge"]["campaign_commission"]["manifest_id"]
            commission = conn.execute("SELECT key, result FROM public.knowledge_commands WHERE operation='c3_commission' AND key=%s",
                                      ("commission:" + plan_id + ":" + manifest_id,)).fetchone()
        else:
            commission = None
        rows = conn.execute("SELECT key, result FROM public.knowledge_commands WHERE operation='c3_queue' AND key=%s", ("queue:" + run_id,)).fetchall()
        queue = {**rows[0][1], "key": rows[0][0]} if rows else None
        qa = share = None
        if document is not None:
            for (result,) in conn.execute("SELECT result FROM public.knowledge_commands WHERE operation='c3_qa' AND result->>'document_id'=%s ORDER BY effective_at",
                                          (document["id"],)).fetchall():
                if result.get("qa_revision") == document["qa_approved_revision"] and result.get("content_digest") == document["qa_approved_digest"]:
                    qa = result
            rows = conn.execute("SELECT result FROM public.knowledge_commands WHERE operation='c3_share' AND result->>'review_id'=%s", (review_id,)).fetchall()
            share = rows[-1][0] if rows else None
        plan = conn.execute("SELECT result FROM public.knowledge_commands WHERE operation='campaign_plan' AND result->>'id'=%s", (plan_id,)).fetchone()
        approval = conn.execute("SELECT result FROM public.knowledge_commands WHERE operation='campaign_plan_approve' AND result->>'id'=%s", (plan_id,)).fetchone()
    return {"review": review, "entry": entry[0] if entry else None, "document": document, "run": run, "queue": queue, "qa": qa, "share": share,
            "plan": plan[0] if plan else None, "plan_approval": approval[0] if approval else None, "commission": commission[1] if commission else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="receipt file, outside the repository")
    parser.add_argument("--summary-only", action="store_true", help="omit local paths, identifiers, digests, notes and compared values")
    args = parser.parse_args()
    dsn = os.environ.get("AMC_MIGRATION_DSN")
    if not dsn:
        raise SystemExit("AMC_MIGRATION_DSN is required (read-only queries)")
    evidence = from_evidence(args.evidence)
    links = evaluate({"evidence": evidence, "database": from_database(dsn, evidence)})
    counts = {status: sum(link["status"] == status for link in links) for status in ("verified", "missing", "mismatch")}
    receipt = {"level": "L3 (integration verified in the lab; not business acceptance)", "evidence_folder": str(args.evidence), "counts": counts, "links": links}
    if args.summary_only:
        receipt = {"counts": counts, "links": [
            {key: link[key] for key in ("id", "status", "checks") if key in link} for link in links]}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    for link in links:
        print(f"{link['status']:9} {link['id']}")
    print("counts:", counts)
    return 1 if counts["mismatch"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
