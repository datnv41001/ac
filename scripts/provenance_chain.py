"""Walk one shared document from the customer's record back to the approved plan and check every link by id and digest.

Read-only. Inputs are the evidence folder of one journey run and a PostgreSQL database (``AMC_MIGRATION_DSN``).
Every link ends as ``verified``, ``missing``, ``mismatch`` or ``by_design``: something a person decided the chain does not have
(the decision is in the note), and the run measured that it is so. It is counted apart and is never a verified link. Full receipts may include private plan data and local paths.
Use --summary-only to keep only check names, statuses and counts.
Exit status 1 when any link mismatches; a missing link is reported, not hidden.

Usage, from the repository root with the lab environment loaded:
  python scripts/provenance_chain.py --evidence <folder> --out <receipt.json>
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.handoff_outcome import AFTER_SHARE  # noqa: E402
from app.revision_qa import content_digest  # noqa: E402
from scripts.fetch_workforce_model import DIGEST  # noqa: E402

PLAN_FIELDS = ("id", "revision", "digest", "objective", "target_outcome", "duration_days")
SIGNED_GROUPS = {"research", "strategy", "measurement", "client_strategy", "client_measurement"}


STATUSES = ("verified", "missing", "mismatch", "by_design")
IMAGE = re.search(r"llama\.cpp:server@(sha256:[0-9a-f]{64})", (ROOT / "compose.yaml").read_text(encoding="utf-8"))[1]
BUILD = "b12648-44d50873b"  # what /props of that image answers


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


def compared(name, pairs, note):
    """One link from named pairs (answer, stored value). A contradiction wins over a gap; only names and results are kept."""
    checks = {key: "missing" if value is None or target is None else _same(value, target) for key, (value, target) in pairs.items()}
    status = next(result for result in ("mismatch", "missing", "verified") if result in checks.values())
    return {"id": name, "status": status, "checks": checks, "left": None, "right": None, "note": note}


def server_link(server):
    """The weights digest is read from a file on disk. This ties the run to the server that answered: its build, the image and the weights
    mount of its container, and one stored request whose recorded return only the pinned weights in the pinned state give back."""
    known = server.get("known_answer") or {}
    return compared("model_server_is_the_pinned_one", {
        "build": (server.get("build"), BUILD), "image": (server.get("image"), IMAGE), "mounted_weights": (server.get("mounted_weights"), DIGEST),
        "known_answer": (known.get("returned"), known.get("recorded"))}, "the server asked by the run, not the file beside it")


def provenance_link(answer, db):
    """The block the handoff screen reads, against the approval, the queue receipt and the customer's record it speaks about."""
    block = answer.get("provenance") if isinstance(answer, dict) else None
    part = {key: (block.get(key) if isinstance(block, dict) else None) or {} for key in ("plan", "dispatch", "recipient_version")}
    plan, approval, queue, review = (db[key] or {} for key in ("plan", "plan_approval", "queue", "review"))
    pairs = {"plan." + key: (part["plan"].get(key), plan.get(key)) for key in ("id", "revision", "digest")}
    pairs["plan.approval"] = ((part["plan"].get("approval") or {}).get("receipt"), approval.get("receipt_id"))
    pairs["dispatch.receipt_id"] = (part["dispatch"].get("receipt_id"), queue.get("receipt_id"))
    pairs.update({"dispatch." + key: (part["dispatch"].get(key), queue.get(key)) for key in ("manifest_digest", "release_digest", "campaign_plan_digest")})
    pairs.update({"recipient_version." + key: (part["recipient_version"].get(key), target) for key, target in (
        ("review_id", review.get("id")), ("digest", review.get("digest")), ("version", review.get("version")),
        ("revision", (db["document"] or {}).get("qa_approved_revision")))})
    return compared("provenance_names_the_three_links", pairs, "approved plan, dispatch receipt and the customer's copy in GET .../runs/{rid}/handoff")


def answer_link(answer, db):
    """The decision the agency reads, against the customer's own entry on the version in this chain."""
    told, kept = (answer.get("decision") if isinstance(answer, dict) else None) or {}, db.get("entry_row") or {}
    return compared("customer_answer_reaches_the_agency", {
        "told": (bool(told), bool(kept)),
        "kind": (told.get("kind"), kept.get("kind")), "by": ((told.get("by") or {}).get("id"), kept.get("actor_id")),
        "review_id": (told.get("review_id"), kept.get("review_id")), "digest": (told.get("digest"), kept.get("digest")),
        "note": (told.get("note"), kept.get("note")), "current": (told.get("current"), True)}, "the customer's entry compared with GET .../runs/{rid}/handoff")


def asked_texts(value):
    """Every text of a request as a reader sees it. The brief travels as JSON inside a message, where quotes and line breaks are escaped."""
    if isinstance(value, str):
        try:
            inner = json.loads(value)
        except ValueError:
            inner = None
        return asked_texts(inner) if isinstance(inner, (dict, list)) else [value]
    return [text for item in (value.values() if isinstance(value, dict) else value if isinstance(value, list) else ()) for text in asked_texts(item)]


def delivered_model_text(attempts, suggestions, preview):
    """(texts the model wrote itself, how many of them the customer reads). A text copied from the request, or equal to a suggestion the
    Studio composes without a model, is not the model's own."""
    def flat(value):
        return " ".join(str(value).split()).casefold()

    composed = {flat(value) for fields in (suggestions or {}).values() for value in fields.values()}
    own = set()
    for attempt in attempts:
        asked, output = flat("\n".join(asked_texts(attempt.get("messages")))), attempt.get("raw_output")
        for value in output.values() if isinstance(output, dict) else ():
            if isinstance(value, str) and len(flat(value)) >= 12 and flat(value) not in asked and flat(value) not in composed:
                own.add(flat(value))
    return len(own), sum(text in flat(preview) for text in own)


def plan_access_link(access, review, plan):
    """AD-40: the customer reads six public fields of the plan, and its address answers as if it did not exist. The refusal counts only if the
    same session opened the shared document and the same address answered the agency: otherwise the address or the session was wrong."""
    public, fields = {field: plan.get(field) for field in PLAN_FIELDS}, access.get("opened_plan")
    http = {key: access.get(key) for key in ("customer_review_http", "customer_plan_http", "agency_plan_http")}
    if fields is None or None in http.values():
        status = "missing"
    else:
        status = "by_design" if fields == public == review.get("plan") and list(http.values()) == [200, 404, 200] else "mismatch"
    return {"id": "customer_can_open_plan", "status": status, "left": sorted(review.get("plan") or {}), "right": http,
            "note": "the record names the plan revision; AD-40: plans are approved by the agency and are not readable by the customer"}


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
    attempts, model = ev.get("attempts", []), ev.get("model") or {}
    # An attempt the worker refused is kept and has no checkpoint; the run is made of the accepted ones.
    used = [attempt for attempt in attempts if not attempt.get("error")]
    if model.get("model_sha256") is None:
        missing("run_called_pinned_model", "no weights in the evidence: a fixture answered, not the pinned model")
    else:
        _link(links, "run_called_pinned_model", [len(run["checkpoints"]), ev["run"].get("checkpoint_count"), len(used), model["model_sha256"]],
              [len(used)] * 3 + [DIGEST], "checkpoints on the run, in the evidence, accepted attempts kept, weights digest")
    links.append(server_link(model.get("server") or {}))
    # 11. Measured, and still missing when the customer's copy holds no text of the model.
    traced, delivered = {"model_fields_replaced_by_editor": ev.get("fields_replaced_by_editor")}, 0
    if any(attempt.get("raw_output") for attempt in attempts):
        traced["model_texts"], delivered = delivered_model_text(attempts, ev.get("suggestions"), document["preview"])
        traced["model_texts_in_the_customers_copy"] = delivered
    links.append({"id": "delivered_text_traced_to_model", "status": "verified" if delivered else "missing", "left": traced, "right": None,
                  "note": "counts texts the model wrote itself inside the customer's copy; none means that the AI did not write what the customer reads"})
    links.append(handoff_link(ev.get("handoff"), run, document, review, db.get("entry")))
    links.append(provenance_link(ev.get("handoff"), db))
    told = ev["handoff"].get("decision") if isinstance(ev.get("handoff"), dict) else None
    if db.get("entry_row") or (told and told.get("current")):  # an answer to an earlier version is history, not the answer to this one
        links.append(answer_link(ev.get("handoff"), db))
    links.append(plan_access_link(ev.get("customer_access") or {}, review, plan))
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
    access = folder / "customer-access.json"
    return {"handoff": answer, "suggestions": after.get("suggestions"),
            "customer_access": json.loads(access.read_text(encoding="utf-8")) if access.exists() else None,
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
        cur = conn.execute("SELECT kind, actor_id, review_id, digest, note FROM public.review_entries WHERE review_id=%s AND kind <> 'comment'", (review_id,))
        names = [d.name for d in cur.description]
        row = cur.fetchone()
        entry = dict(zip(names, row)) if row else None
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
        rows = conn.execute("SELECT key, result, id FROM public.knowledge_commands WHERE operation='c3_queue' AND key=%s", ("queue:" + run_id,)).fetchall()
        queue = {**rows[0][1], "key": rows[0][0], "receipt_id": rows[0][2]} if rows else None
        qa = share = None
        if document is not None:
            for (result,) in conn.execute("SELECT result FROM public.knowledge_commands WHERE operation='c3_qa' AND result->>'document_id'=%s ORDER BY effective_at",
                                          (document["id"],)).fetchall():
                if result.get("qa_revision") == document["qa_approved_revision"] and result.get("content_digest") == document["qa_approved_digest"]:
                    qa = result
            rows = conn.execute("SELECT result FROM public.knowledge_commands WHERE operation='c3_share' AND result->>'review_id'=%s", (review_id,)).fetchall()
            share = rows[-1][0] if rows else None
        plan = conn.execute("SELECT result FROM public.knowledge_commands WHERE operation='campaign_plan' AND result->>'id'=%s", (plan_id,)).fetchone()
        approval = conn.execute("SELECT result, id FROM public.knowledge_commands WHERE operation='campaign_plan_approve' AND result->>'id'=%s", (plan_id,)).fetchone()
    return {"review": review, "entry": entry["kind"] if entry else None, "entry_row": entry, "document": document, "run": run, "queue": queue, "qa": qa, "share": share,
            "plan": plan[0] if plan else None, "plan_approval": {**approval[0], "receipt_id": approval[1]} if approval else None, "commission": commission[1] if commission else None}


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
    counts = {status: sum(link["status"] == status for link in links) for status in STATUSES}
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
