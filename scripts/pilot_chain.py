"""Reconcile synthetic WF-06 case records locally, without writing a business decision."""
import argparse
import hashlib
import json
import sys

from app.text_hygiene import comparable
from .pilot_basis import BasisMismatch, attach_demo_basis
from .pilot_budget import _at, _digest, _identifier, _identity, _positive, _same_version, assess_budget, attach_demo_order
from .pilot_evidence import COSTS, _invalid_constant, _unique
from .pilot_ledger import LedgerMismatch, attach_demo_ledger, reconcile
from .pilot_qa import assess_form, attach_demo_forms, demo_sources
from .pilot_repair import assess_repairs, attach_demo_repair

SCOPE = ("tenant_id", "campaign_id", "case_id", "source_revision", "rfq_id", "rfq_revision", "rfq_receipt", "recipient")
GUIDE = ("run_id", "document_id", "revision", "content_digest", "order_digest", "qa_receipt")
MEASURES = ("work_minutes", "wait_minutes", *COSTS)


def guide_reference(view):
    """Project an approved Studio view. Never copy instructions or reviewer text."""
    if type(view) is not dict or view.get("status") != "approved":
        raise ValueError("guide")
    ids = ("run_id", "document_id", "qa_receipt", "order_review_receipt")
    revision = view.get("revision")
    if (not all(_identifier(view.get(key)) for key in ids)
            or view["qa_receipt"] != view["order_review_receipt"]
            or type(revision) is not int or revision < 1 or not _digest(view.get("content_digest"))):
        raise ValueError("guide")

    order, review, guide = view.get("work_order"), view.get("guide_review"), view.get("guide")
    if (type(order) is not dict or type(review) is not dict or type(guide) is not dict
            or type(guide.get("choices")) is not dict
            or set(review) != {"sequence", "order_digest", "obligations"}
            or not _digest(order.get("digest")) or review["order_digest"] != order["digest"]):
        raise ValueError("guide")
    layout = guide["choices"].get("layout")
    if (layout not in ("numbered", "checklist") or review["sequence"] not in ("ordered", "independent")
            or (review["sequence"] == "ordered" and layout != "numbered")):
        raise ValueError("guide")

    from app.product_guide_runtime import EDITION, preview
    from app.revision_qa import content_digest

    try:
        rendered = preview(guide)
        if (guide["version"] != EDITION or not isinstance(guide["steps"], list) or not guide["steps"]
                or not isinstance(guide["limitations"], list)
                or guide["source_map"]["steps"] != ["P1"] * len(guide["steps"])
                or content_digest(rendered["title"], rendered["body"]) != view["content_digest"]):
            raise ValueError
    except (TypeError, ValueError, KeyError):
        raise ValueError("guide") from None
    rows = order.get("obligations")
    if type(rows) is not list or not 1 <= len(rows) <= 100 or type(review["obligations"]) is not dict:
        raise ValueError("guide")
    expected = {}
    for row in rows:
        if (type(row) is not dict or set(row) != {"id", "field", "text"}
                or not _identifier(row["id"]) or not _identifier(row["field"])
                or type(row["text"]) is not str or not row["text"].strip() or row["id"] in expected):
            raise ValueError("guide")
        expected[row["id"]] = "met"
    if review["obligations"] != expected:
        raise ValueError("guide")
    try:
        canonical = json.dumps(rows, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        signature = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    except (TypeError, ValueError):
        raise ValueError("guide") from None
    if order["digest"] != signature:
        raise ValueError("guide")
    return dict(run_id=view["run_id"], document_id=view["document_id"], revision=revision,
                content_digest=view["content_digest"], order_digest=signature, qa_receipt=view["qa_receipt"])


def sales_reference(receipt):
    """Project the Sales desk acceptance event, excluding feedback and customer details."""
    if (type(receipt) is not dict or receipt.get("entity") != "leads" or receipt.get("kind") != "sales"
            or receipt.get("desk_role") != "sales_recipient" or receipt.get("step") != "accept"
            or type(receipt.get("value")) is not dict):
        raise ValueError("sales")
    value = receipt["value"]
    actor, rfq_id, revision = receipt.get("actor"), receipt.get("entity_id"), value.get("revision")
    if (not _identifier(actor) or actor != value.get("assignee_id")
            or not _identifier(rfq_id) or rfq_id != value.get("id")
            or type(revision) is not int or revision < 1 or value.get("state") != "accepted"
            or not _identifier(receipt.get("plan_id")) or receipt["plan_id"] != value.get("plan_id")
            or not _at(value.get("last_event_at"))
            or value.get("sales_accepted") is not True or value.get("missing") != []):
        raise ValueError("sales")
    history = value.get("feedback")
    if type(history) is not list or not history or any(type(note) is not dict for note in history):
        raise ValueError("sales")
    decision = history[-1]
    text = decision.get("text")
    if (decision.get("step") != "accept" or decision.get("actor") != actor
            or any(note.get("step") == "accept" for note in history[:-1])
            or type(text) is not str or not comparable(text).strip()):
        raise ValueError("sales")
    if not _identifier(receipt.get("campaign_id")) or not _identifier(receipt.get("id")):
        raise ValueError("sales")
    return dict(rfq_id=rfq_id, recipient=actor, rfq_revision=revision, campaign_id=receipt["campaign_id"],
                rfq_receipt=receipt["id"])


def _invalid(errors):
    return dict(complete=False, errors=sorted(errors), editions=[], manual_minutes=None,
                work_minutes=None, wait_minutes=None, saved_minutes=None, total_cost_vnd=None)


def _check_sources(sources, scope, editions, plan):
    """Cross-check supplied lab snapshots independently of the version labels on the form."""
    if not isinstance(sources, dict) or set(sources) != {"sales", "guides"}:
        return {"sources"}
    errors = set()
    try:
        sales = sales_reference(sources["sales"])
        at = _at(sources["sales"]["value"]["last_event_at"])
        boundary = (editions[0].get("estimate") or editions[0]["handoff"]) if editions else plan
        if (not _same_version(sales, {key: scope[key] for key in sales})
                or at > _at(boundary["at"])):
            errors.add("sources.sales")
    except ValueError:
        errors.add("sources.sales")
    guides = sources["guides"]
    if not isinstance(guides, list) or len(guides) != len(editions):
        errors.add("sources.guides")
    else:
        for view, edition in zip(guides, editions, strict=True):
            try:
                if not _same_version(guide_reference(view), edition["guide"]):
                    errors.add("sources.guides")
            except ValueError:
                errors.add("sources.guides")
    return errors


def assess_chain(record, *, require_sources=False, require_order=False, check_plan=False, require_qa=False, check_handoff=False,
                 require_ledger=False, workbook=None, require_basis=False):
    """Return an explicit negative verdict even when input validation stops early."""
    if require_ledger or require_basis or workbook is not None or (isinstance(record, dict) and "ledger06" in record):
        require_ledger = require_qa = True
    result = _assess_chain(record, require_sources, require_order, check_plan, require_qa, check_handoff)
    if require_ledger and not result["errors"]:
        try:
            result["ledger06"] = reconcile(record, result, MEASURES, workbook, require_basis=require_basis)
        except ValueError as exc:
            result = _invalid({str(exc)})
            if isinstance(exc, BasisMismatch):
                result["basis_cell"] = exc.address
            if isinstance(exc, LedgerMismatch):
                result["ledger_location"] = exc.location
    if result["errors"] and (require_qa or check_handoff):
        result.update(qa_passed=False, handoff_ready=False if check_handoff else None)
    return result


def _assess_chain(record, require_sources, require_order, check_plan, require_qa, check_handoff):
    if not isinstance(record, dict) or record.get("synthetic") is not True or record.get("workflow") != "WF-06":
        return _invalid({"workflow"})
    scope, editions = record.get("scope"), record.get("editions")
    if (not isinstance(scope, dict) or set(scope) != set(SCOPE) or not _positive(scope["rfq_revision"])
            or not all(_identifier(scope[k]) for k in SCOPE if k != "rfq_revision")):
        return _invalid({"scope"})
    if (check_plan and check_handoff) or check_plan != ("plan" in record):
        return _invalid({"plan"})
    if not isinstance(editions, list) or (not check_plan and not editions):
        return _invalid({"editions"})

    # Partial presence must not silently downgrade a QA chain to the legacy receipt format.
    strict = require_qa or check_handoff or any(
        isinstance(e, dict) and {"qa_form", "repair_order", "recheck"}.intersection(e) for e in editions
    )
    if strict and not editions:
        return _invalid({"qa_form"})
    errors = set()
    manual = record.get("manual_minutes")
    if not _positive(manual):
        errors.add("manual_minutes")
    seen = {scope["rfq_receipt"]}
    recipient = scope["recipient"]
    results = []
    previous_revision, origin, last_time, prior_return = 0, None, None, None
    creators, reviewers = set(), set()
    for index, edition in enumerate(editions, 1):
        prefix = f"editions.{index}."
        guide = edition.get("guide") if isinstance(edition, dict) else None
        if (not isinstance(guide, dict) or set(guide) != set(GUIDE)
                or not _positive(guide["revision"]) or guide["revision"] <= previous_revision
                or not all(_identifier(guide[k]) for k in ("document_id", "run_id", "qa_receipt"))
                or not all(_digest(guide[k]) for k in ("content_digest", "order_digest"))):
            return _invalid(errors | {prefix + "guide"})
        origin_key = (guide["document_id"], guide["run_id"], guide["order_digest"])
        if origin is not None and origin != origin_key:
            errors.add(prefix + "origin")
        origin, previous_revision = origin_key, guide["revision"]
        version = scope | guide

        def receipt(stage, value, parent):
            nonlocal last_time
            if not isinstance(value, dict):
                errors.add(prefix + stage)
                return {}
            rid, at = value.get("id"), _at(value.get("at"))
            if not _identifier(rid) or rid in seen:
                errors.add(prefix + stage + ".id")
            else:
                seen.add(rid)
            if at is None or (last_time is not None and at < last_time):
                errors.add(prefix + stage + ".at")
            else:
                last_time = at
            if not _same_version(value.get("version"), version):
                errors.add(prefix + stage + ".version")
            if value.get("parent") != parent:
                errors.add(prefix + stage + ".parent")
            return value

        qa = receipt("qa", edition.get("qa"), prior_return)
        creator, reviewer = qa.get("creator"), qa.get("reviewer")
        if (qa.get("id") != guide["qa_receipt"] or qa.get("decision") != "approved"
                or not _identifier(creator) or not _identifier(reviewer)):
            errors.add(prefix + "qa")
        else:
            creators.add(_identity(creator))
            reviewers.add(_identity(reviewer))
            if creators & reviewers or _identity(recipient) in creators | reviewers:
                errors.add(prefix + "independence")
        handoff_parent = qa.get("id")
        if strict:
            form = receipt("qa_form", edition.get("qa_form"), handoff_parent)
            handoff_parent = form.get("id")
        if "recheck" in edition:
            if index == 1 or "repair_order" not in editions[index - 2]:
                errors.add(prefix + "unexpected_recheck")
            recheck = receipt("recheck", edition["recheck"], handoff_parent)
            handoff_parent = recheck.get("id")
        if check_handoff and index == len(editions):
            if set(edition) - {"recheck"} != {"guide", "estimate", "qa", "qa_form"}:
                errors.add(prefix + "before_sales")
            continue
        held = "repair_order" in edition
        if held:
            if (set(edition) - {"recheck"} != {"guide", "estimate", "qa", "qa_form", "costs", "repair_order"}
                    or (index == len(editions) and not check_plan)):
                errors.add(prefix + "hold")
            parent = handoff_parent
            state = "held"
        else:
            handoff = receipt("handoff", edition.get("handoff"), handoff_parent)
            if handoff.get("recipient") != recipient:
                errors.add(prefix + "handoff.recipient")
            sales = receipt("sales", edition.get("sales"), handoff.get("id"))
            if sales.get("actor") != recipient or not _identifier(sales.get("reason")):
                errors.add(prefix + "sales")
            returned = sales.get("decision") == "returned"
            if returned:
                if "use" in edition or (not check_plan and index == len(editions)):
                    errors.add(prefix + "returned")
                prior_return = parent = sales.get("id")
            else:
                if check_plan or check_handoff or sales.get("decision") != "accepted" or index != len(editions):
                    errors.add(prefix + "sales.decision")
                use = receipt("use", edition.get("use"), sales.get("id"))
                if (use.get("actor") != recipient or use.get("confirmed") is not True
                        or use.get("action") not in ("counter_guide", "quote_support", "product_explanation") or not _identifier(use.get("evidence_id"))
                        or use.get("evidence_id") in seen):
                    errors.add(prefix + "use")
                else:
                    seen.add(use["evidence_id"])
                parent = use.get("id")
            state = "returned" if returned else "used"

        charges = edition.get("costs")
        if not isinstance(charges, list) or not charges:
            errors.add(prefix + "costs")
            continue
        totals = dict.fromkeys(MEASURES, 0)
        for number, charge in enumerate(charges, 1):
            line = receipt(f"costs.{number}", charge, parent)
            if not _identifier(line.get("recorder")):
                errors.add(prefix + "costs.recorder")
            for key in MEASURES:
                amount = line.get(key)
                if type(amount) is not int or amount < 0:
                    errors.add(prefix + "costs." + key)
                else:
                    totals[key] += amount
        if held:
            approval = receipt("repair_order", edition["repair_order"], handoff_parent)
            prior_return = approval.get("id")
        results.append(dict(revision=guide["revision"], state=state,
                            **totals, total_cost_vnd=sum(totals[k] for k in COSTS)))
    budget = None
    if not errors and (strict or require_order or check_plan or "order" in record or any("estimate" in e for e in editions)):
        try:
            budget = assess_budget(record, results, seen, creators | reviewers | {_identity(recipient)})
        except ValueError as exc:
            return _invalid({str(exc)})
        if check_plan and _identity(record["plan"]["actor"]) in reviewers:
            return _invalid({"plan.actor"})
    if not errors and (strict or require_sources or "sources" in record):
        errors.update(_check_sources(record.get("sources"), scope, editions, record.get("plan")))
    if errors:
        return _invalid(errors)
    reviews = []
    if strict:
        views = record["sources"]["guides"]
        deadline = _at(record["order"]["terms"]["expires_at"])
        participants = creators | reviewers | {_identity(recipient)}
        for i, (edition, view) in enumerate(zip(editions, views, strict=True)):
            try:
                reviews.append(assess_form(edition, view, views[i - 1] if i else None, deadline, participants, seen))
            except ValueError as exc:
                return _invalid({f"editions.{i + 1}.qa_form.{exc}"})
    totals = {k: sum(row[k] for row in results) for k in (*MEASURES, "total_cost_vnd")}
    complete = not (check_plan or check_handoff)
    result = dict(complete=complete, sources_checked="sources" in record, errors=[], editions=results,
                  manual_minutes=manual, saved_minutes=manual - totals["work_minutes"] if complete else None, **totals)
    if strict:
        try:
            traces = assess_repairs(record, reviews, seen, deadline)
        except ValueError as exc:
            return _invalid({str(exc)})
        if traces:
            result["repairs"] = traces
        pending = [r for r in reviews if r["issues"] and "resolved_by" not in r]
        passed = not pending
        if check_plan and traces and traces[-1]["status"] == "planned":
            # Permission to estimate rework is separate from permission to hand off.
            start = len(editions) - 1
            while start > 0 and "repair_order" in editions[start - 1]:
                start -= 1
            result["repair_plan_ready"] = pending == reviews[start:] and not budget["issues"]
        if not passed:
            result["saved_minutes"] = None
        result.update(qa_reviews=reviews, qa_passed=passed,
                      handoff_ready=(passed and not budget["issues"]) if check_handoff else None)
    if budget is not None:
        result["budget"] = budget
        result["guides_checked"] = len(editions) if result["sources_checked"] else 0
    return result


def demo_record(reference=None, *, rework=False, sales=None):
    """Generate an explicitly synthetic lab example. No IDs for real people are needed."""
    scope = dict(tenant_id="demo-tenant", campaign_id="demo-campaign", case_id="demo-case",
                 source_revision="P1-v2", rfq_id="demo-rfq", rfq_revision=3, rfq_receipt="demo-acceptance", recipient="demo-sales")
    if sales:
        scope.update(sales)
    editions = []
    for n in range(1, 3 if rework else 2):
        returned = rework and n == 1
        guide = dict(reference) if reference is not None else dict(
            run_id="demo-run", document_id="demo-guide", revision=n,
            content_digest=str(n) * 64, order_digest="c" * 64, qa_receipt=f"qa-{n}")

        def event(rid, parent, minute, **fields):
            return dict(id=rid, parent=parent, at=f"2026-12-01T{8+n:02d}:{minute:02d}:00+07:00",
                        version=scope | guide, **fields)

        qa = event(guide["qa_receipt"], editions[-1]["sales"]["id"] if editions else None, 0,
                   creator="demo-editor", reviewer="demo-qa", decision="approved")
        handoff = event(f"handoff-{n}", qa["id"], 2, recipient=scope["recipient"])
        sales = event(f"sales-{n}", handoff["id"], 4, actor=scope["recipient"],
                      decision="returned" if returned else "accepted", reason="layout" if returned else "ready")
        row = dict(guide=guide, qa=qa, handoff=handoff, sales=sales)
        if not returned:
            row["use"] = event(f"use-{n}", sales["id"], 13, actor=scope["recipient"],
                               confirmed=True, action="counter_guide", evidence_id=f"observed-{n}")
        row["costs"] = [event(f"cost-{n}", row.get("use", sales)["id"], 20, recorder="demo-revops",
                              work_minutes=8 if returned else 19, wait_minutes=3 if returned else 2,
                              human_cost_vnd=8000 if returned else 19000,
                              compute_cost_vnd=500 if returned else 1000, provider_cost_vnd=0)]
        editions.append(row)
    return dict(workflow="WF-06", synthetic=True, scope=scope, manual_minutes=35, editions=editions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--example-multi", action="store_true", help="Simulate two successive holds and a third revision.")
    parser.add_argument("--example", action="store_true", help="Print a synthetic return and resubmission case.")
    parser.add_argument("--example-repair", action="store_true", help="Print a simulated QA hold and its approved repair.")
    parser.add_argument("--require-sources", action="store_true", help="Require independent Studio and RFQ snapshots.")
    parser.add_argument("--require-order", action="store_true", help="Require an approved simulated work order.")
    parser.add_argument("--require-ledger", action="store_true", help="Match every actual WF-06 receipt to the separate register.")
    parser.add_argument("--require-basis", action="store_true", help="Require all 16 evidence rows and per-receipt allocations.")
    parser.add_argument("--workbook-06", metavar="FILE.xlsx", help="Check both amounts and evidence rows against a filled template 06.")
    parser.add_argument("--require-qa", action="store_true", help="Audit the ten-item form on every version with its source snapshots.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-handoff", action="store_true", help="Check a QA candidate before Sales events exist.")
    mode.add_argument("--check-plan", action="store_true", help="Check the next estimate before starting a version.")
    parser.add_argument("--html", action="store_true", help="Print an offline report without source identifiers.")
    args = parser.parse_args()
    if args.require_basis:
        args.require_ledger = True
    if args.example or args.example_repair or args.example_multi:
        if args.workbook_06 is not None or (args.require_ledger and not args.example_multi):
            parser.error("Use --example-multi --require-ledger to generate a ledger. Check a workbook separately.")
        example = demo_record(rework=True)
        if args.example_multi:
            from .pilot_multi import multi_demo

            demo_sources(example, guide_reference)
            attach_demo_order(example)
            attach_demo_forms(example, before_sales=False)
            multi_demo(attach_demo_repair(example))
            if args.check_plan:
                example["plan"] = example["editions"].pop()["estimate"]
                example["sources"]["guides"].pop()
            elif args.check_handoff:
                for key in ("handoff", "sales", "use", "costs"):
                    del example["editions"][-1][key]
        elif args.example_repair or args.require_qa or args.check_handoff:
            demo_sources(example, guide_reference)
            attach_demo_order(example, pending=args.check_plan)
            attach_demo_forms(example, before_sales=args.check_handoff)
            if args.example_repair:
                attach_demo_repair(example)
        elif args.require_sources:
            parser.error("Use --check-handoff or --require-qa for an example with simulated sources.")
        elif args.require_order or args.check_plan:
            attach_demo_order(example, pending=args.check_plan)
        if args.require_ledger:
            attach_demo_ledger(example, MEASURES)
            if args.require_basis:
                attach_demo_basis(example)
        print(json.dumps(example, indent=2))
        return 0
    try:
        record = json.load(sys.stdin, object_pairs_hook=_unique, parse_constant=_invalid_constant)
        if not isinstance(record, dict):
            raise ValueError
    except (ValueError, RecursionError):
        print("Cần một phiếu JSON hợp lệ, không trùng trường.", file=sys.stderr)
        return 2
    result = assess_chain(record, require_sources=args.require_sources,
                          require_order=args.require_order, check_plan=args.check_plan,
                          require_qa=args.require_qa, check_handoff=args.check_handoff,
                          require_ledger=args.require_ledger, workbook=args.workbook_06, require_basis=args.require_basis)
    if args.html:
        from .pilot_report import render_report
        print(render_report(result))
    else:
        print(json.dumps(result, indent=2))
    qa_blocked = result.get("qa_passed") is False and not result.get("repair_plan_ready")
    return 1 if result["errors"] or result.get("budget", {}).get("issues") or qa_blocked else 0


if __name__ == "__main__":
    sys.exit(main())
