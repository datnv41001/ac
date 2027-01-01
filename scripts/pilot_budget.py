"""Offline checks against a simulated WF-06 work order, never a spending authorization."""
from datetime import datetime
import re
from unicodedata import category, normalize

from app.text_hygiene import comparable, hidden

ROLES = ("project", "business", "source")
ORIGIN = ("run_id", "document_id", "order_digest")
MAX_MINUTES = 90  # Workbook 06, lab scope only.


def _identifier(value):
    return (isinstance(value, str) and 0 < len(value) <= 256 and value == value.strip()
            and comparable(value).strip() and not hidden(value)['total']
            and not any(category(c).startswith("C") for c in value))


def _digest(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def _identity(value):
    return normalize("NFKC", comparable(value)).strip().casefold()


def _positive(value):
    return type(value) is int and value > 0


def _at(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)", value
    ):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _same_version(candidate, expected):
    # JSON true and 1.0 must never stand in for a revision number.
    return (isinstance(candidate, dict) and candidate == expected
            and all(type(candidate[k]) is type(value) for k, value in expected.items()))


def _money(value):
    return type(value) is int and value >= 0


def assess_budget(record, rows, seen, participants):
    """Validate decisions and timing first. Only expose amounts for well-formed evidence."""
    order = record.get("order")
    if not isinstance(order, dict) or set(order) != {"terms", "approvals", "state"} or order["state"] != "approved":
        raise ValueError("order")
    terms = order["terms"]
    scope = record["scope"]
    names = set(scope) | set(ORIGIN) | {"id", "order_revision", "workflow", "expires_at", "limit_minutes", "limit_vnd"}
    if (not isinstance(terms, dict) or set(terms) != names or terms["workflow"] != "WF-06"
            or not _same_version({k: terms[k] for k in scope}, scope)
            or not _identifier(terms["id"]) or not _positive(terms["order_revision"])
            or not _identifier(terms["run_id"]) or not _identifier(terms["document_id"])
            or not _digest(terms["order_digest"]) or not _at(terms["expires_at"])
            or not _positive(terms["limit_minutes"]) or terms["limit_minutes"] > MAX_MINUTES
            or not _money(terms["limit_vnd"])):
        raise ValueError("order.terms")

    def unique(value, field):
        if not _identifier(value) or value in seen:
            raise ValueError(field)
        seen.add(value)

    unique(terms["id"], "order.id")
    deadline = _at(terms["expires_at"])
    decisions = order["approvals"]
    if not isinstance(decisions, dict) or set(decisions) != set(ROLES):
        raise ValueError("order.approvals")
    approvers = set()
    times = []
    for role in ROLES:
        entry = decisions[role]
        field = "order.approvals." + role
        if (not isinstance(entry, dict) or set(entry) != {"id", "actor", "at", "decision", "terms", "role"}
                or entry["role"] != role or entry["decision"] != "approved"
                or not _identifier(entry["actor"]) or not _same_version(entry["terms"], terms)
                or not _at(entry["at"]) or _at(entry["at"]) >= deadline):
            raise ValueError(field)
        unique(entry["id"], field)
        actor = _identity(entry["actor"])
        if actor in participants or actor in approvers:
            raise ValueError(field)
        approvers.add(actor)
        times.append(_at(entry["at"]))

    previous_time = max(times)
    previous_revision, parent = 0, None
    minutes, vnd = terms["limit_minutes"], terms["limit_vnd"]
    issues, balances = [], []
    pending = None
    # Check each estimate against the balance *before* that edition. Never bill estimates.
    for index in range(len(record["editions"]) + int("plan" in record)):
        future = index == len(rows)
        edition = None if index == len(record["editions"]) else record["editions"][index]
        plan = record["plan"] if edition is None else edition.get("estimate")
        key = "plan" if future else f"editions.{index + 1}"
        if (not isinstance(plan, dict)
                or set(plan) != {"id", "terms", "revision", "actor", "at", "parent", "work_minutes", "total_cost_vnd"}
                or not _same_version(plan["terms"], terms) or plan["parent"] != parent
                or not _positive(plan["revision"]) or plan["revision"] <= previous_revision
                or not _identifier(plan["actor"]) or _identity(plan["actor"]) in approvers | {_identity(scope["recipient"])}
                or not _positive(plan["work_minutes"]) or not _money(plan["total_cost_vnd"])):
            raise ValueError(key + ".estimate")
        unique(plan["id"], key + ".id")
        when = _at(plan["at"])
        if when is None or not previous_time <= when < deadline:
            raise ValueError(key + ".at")
        if minutes <= 0 or vnd <= 0:
            issues.append(key + ".exhausted")
        if plan["work_minutes"] > minutes:
            issues.append(key + ".estimated_work")
        if plan["total_cost_vnd"] > vnd:
            issues.append(key + ".estimated_cost")
        if edition is not None:
            guide = edition["guide"]
            if (any(guide[k] != terms[k] for k in ORIGIN) or plan["revision"] != guide["revision"]
                    or plan["actor"] != edition["qa"]["creator"] or "parent" not in edition["qa"]
                    or when > _at(edition["qa"]["at"])):
                raise ValueError(key + ".binding")
        if future:
            # A QA candidate has a version and estimate but no Sales decision or actual charges.
            pending = {k: plan[k] for k in ("revision", "work_minutes", "total_cost_vnd")}
            break
        for line in edition["costs"]:
            unique(line.get("evidence_id"), key + ".evidence")
        previous_time = _at(edition["costs"][-1]["at"])
        if previous_time >= deadline:
            raise ValueError(key + ".expired")
        previous_revision = guide["revision"]
        parent = edition["repair_order" if "repair_order" in edition else "sales"]["id"]
        minutes -= rows[index]["work_minutes"]
        vnd -= rows[index]["total_cost_vnd"]
        if minutes < 0:
            issues.append(key + ".actual_work")
        if vnd < 0:
            issues.append(key + ".actual_cost")
        balances.append(dict(revision=previous_revision, remaining_minutes=minutes, remaining_vnd=vnd))
    status = "blocked" if issues else "exhausted" if min(minutes, vnd) == 0 else "within_limit"
    return dict(status=status, issues=issues, remaining_minutes=minutes, remaining_vnd=vnd, balances=balances,
                limit_minutes=terms["limit_minutes"], limit_vnd=terms["limit_vnd"], pending=pending)


def attach_demo_order(record, *, pending=False):
    """Attach invented decisions to an existing synthetic example. No live lookups."""
    editions = record["editions"]
    terms = dict(record["scope"], **{k: editions[0]["guide"][k] for k in ORIGIN},
                 id="demo-order", order_revision=1, workflow="WF-06", limit_minutes=30, limit_vnd=30000,
                 expires_at="2026-12-01T12:00:00+07:00")
    approvals = {role: dict(id="approval-" + role, role=role, actor="demo-" + role, decision="approved",
                            at="2026-12-01T08:00:00+07:00", terms=terms.copy()) for role in ROLES}
    record["order"] = dict(terms=terms, state="approved", approvals=approvals)
    parent = None
    for i, edition in enumerate(editions):
        row = edition["costs"][0]
        row["evidence_id"] = f"basis-{i}"
        edition["estimate"] = dict(id=f"estimate-{i}", actor=edition["qa"]["creator"], terms=terms.copy(),
                                   at=f"2026-12-01T{8+i:02d}:55:00+07:00", parent=parent,
                                   revision=edition["guide"]["revision"], work_minutes=row["work_minutes"],
                                   total_cost_vnd=sum(row[k] for k in ("human_cost_vnd", "compute_cost_vnd", "provider_cost_vnd")))
        parent = edition["sales"]["id"]
    if pending:
        record["plan"] = editions.pop()["estimate"]
        if "sources" in record:
            record["sources"]["guides"].pop()
    return record
