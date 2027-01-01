"""Offline WF-06 remediation evidence. No mutation of the original QA decision."""
import hashlib
import json

from .pilot_budget import _at, _identifier, _identity, _positive
from .pilot_qa import EDIT_FIELDS, _exact


def form_digest(form):
    """Bind one-based finding numbers to a particular ordered form, including its version."""
    try:
        encoded = json.dumps(form, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    except (ValueError, TypeError) as exc:
        raise ValueError("form_digest") from exc


def _field_text(guide, key):
    """Compare visible content, not whitespace or unused layout metadata."""
    value = guide.get(key)
    if key == "choices":
        value = value.get("layout")
    if key in ("steps", "limitations"):
        value = " ".join(value)
    if key == "wording" and value == " ".join(guide["steps"] + guide["limitations"]):
        return ""
    if not isinstance(value, str):
        raise ValueError("field")
    return " ".join(_identity(value).split())


def _verified_fields(before, after, finding, edits):
    field = finding["field"]
    if field not in edits or before["content_digest"] == after["content_digest"]:
        return False
    old = _field_text(before["guide"], field)
    new = _field_text(after["guide"], field)
    observed = " ".join(_identity(finding["observed"]).split())
    expected = " ".join(_identity(finding["expected"]).split())
    return (old != new and observed in old and expected in new and expected not in old
            and observed not in new.replace(expected, ""))


def _resolutions(check, order, revised, deadline, seen, count):
    if check is None:
        return {}
    form = revised["qa_form"]
    keys = ("id", "parent", "version", "at", "actor", "decision", "order_id", "order_digest", "form_digest", "resolutions")
    if (not _exact(check, keys) or check["actor"] != form["reviewer"]
            or check["decision"] not in ("approved", "hold") or check["order_id"] != order["id"]
            or check["order_digest"] != form_digest(order)
            or check["form_digest"] != form_digest(form) or _at(check["at"]) >= deadline
            or not isinstance(check["resolutions"], list)):
        raise ValueError("recheck")
    answers = {}
    for row in check["resolutions"]:
        keys = ("finding", "field", "evidence_id", "decision")
        if isinstance(row, dict) and "carry_to" in row:
            if "repair_order" not in revised or row.get("decision") != "pending" or not _positive(row["carry_to"]):
                raise ValueError("carry_to")
            keys += ("carry_to",)
        if (not _exact(row, keys)
                or not _positive(row["finding"]) or row["finding"] > count or row["finding"] in answers
                or row["decision"] not in ("verified", "pending")
                or not _identifier(row["evidence_id"]) or row["evidence_id"] in seen):
            raise ValueError("resolution")
        seen.add(row["evidence_id"])
        answers[row["finding"]] = row
    return answers


def _carry(finding, answer, revised, before, after, claimed):
    """Require an explicit, unambiguous link to the same still-visible defect."""
    target = answer.get("carry_to") if answer else None
    rows = revised["qa_form"]["findings"]
    if not target or target > len(rows) or target in claimed or answer["field"] != finding["field"]:
        raise ValueError("carry_to")
    successor = rows[target - 1]
    observed = " ".join(_identity(finding["observed"]).split())
    expected = " ".join(_identity(finding["expected"]).split())
    texts = [_field_text(view["guide"], finding["field"]) for view in (before, after)]
    if (any(finding[k] != successor[k] for k in ("code", "field", "source", "excerpt", "expected", "observed"))
            or any(observed not in text or expected in text for text in texts)):
        raise ValueError("carry_to")
    claimed.add(target)
    return target


def _still_fixed(view, finding):
    text = _field_text(view["guide"], finding["field"])
    observed = " ".join(_identity(finding["observed"]).split())
    expected = " ".join(_identity(finding["expected"]).split())
    return expected in text and observed not in text.replace(expected, "")


def assess_repairs(record, reviews, seen, deadline):
    """Only a held, unsent revision can be superseded. Preserve its issues and its costs."""
    traces = []
    editions = record["editions"]
    views = record["sources"]["guides"]
    owner = record["order"]["approvals"]["business"]["actor"]
    # Close the whole unsent block together. A later passing form cannot waive earlier holds.
    block, protected = [], []
    for i, held in enumerate(editions):
        # Keep fixes under the same work order even after Sales returns a reviewed edition.
        if any(not _still_fixed(views[i], f) for f in protected):
            raise ValueError("regression")
        if "repair_order" not in held:
            continue
        form, order = held["qa_form"], held["repair_order"]
        revised = editions[i + 1] if i + 1 < len(editions) else None
        target = revised["estimate"] if revised else record["plan"]
        keys = ("id", "parent", "version", "at", "actor", "decision", "next_revision", "form_digest")
        if block:
            keys += ("recheck_digest",)
            if order.get("recheck_digest") != form_digest(held["recheck"]):
                raise ValueError("recheck_digest")
        if (form["decision"] not in ("hold", "revise") or not form["findings"]
                or not _exact(order, keys) or order["actor"] != owner or order["decision"] != "authorize_repair"
                or order["form_digest"] != form_digest(form) or not _positive(order["next_revision"])
                or order["next_revision"] != target["revision"] or _at(order["at"]) > _at(target["at"])):
            raise ValueError("repair_order")
        # Incidents involving permissions, disclosure or safety require a separate decision.
        if (set(reviews[i]["issues"]) & {"timing", "source", "obligations"}
                or any(f["code"] in ("source", "disclosure", "unsafe") or f["field"] not in EDIT_FIELDS
                       for f in form["findings"])):
            raise ValueError("escalate")

        check = revised.get("recheck") if revised else None
        answers = _resolutions(check, order, revised, deadline, seen, len(form["findings"]))
        edits = {c["field"] for c in revised["qa_form"]["edits"]["changes"]} if revised else set()
        continued = revised is not None and "repair_order" in revised
        if continued and (not check or check["decision"] != "hold"):
            raise ValueError("continued_hold")
        block.append(i)
        claimed = set()
        findings = []
        for number, finding in enumerate(form["findings"], 1):
            answer = answers.get(number)
            verified = bool(answer and answer["decision"] == "verified" and answer["field"] == finding["field"]
                            and _verified_fields(views[i], views[i + 1], finding, edits))
            findings.append(dict(number=number, code=finding["code"], field=finding["field"], verified=verified))
            if continued:
                if verified:
                    protected.append(finding)
                else:
                    findings[-1]["carry_to"] = _carry(finding, answer, revised, views[i], views[i + 1], claimed)
        # Never waive an unrelated failed score just because a different field was fixed.
        affected = {f["field"] for f in findings}
        fields_by_score = ({"title", "use_case"}, {"steps", "choices"}, {"wording", "steps", "title"},
                           {"limitations", "steps", "wording", "title"}, {"audience"}, {"cta"}, {"choices"}, set())
        unresolved = ("cta" in reviews[i]["issues"] and "cta" not in affected) or any(
            score is None or (score == 0 and not affected.intersection(fields))
            for score, fields in zip(reviews[i]["scores"], fields_by_score, strict=True)
        )
        if unresolved and continued:
            raise ValueError("unrelated")
        if unresolved:
            status = "unrelated"
        elif continued:
            status = "continued"
        elif not revised:
            status = "planned"
        elif reviews[i + 1]["issues"]:
            status = "failed"
        elif not all(row["verified"] for row in findings):
            status = "open"
        elif check["decision"] != "approved":
            status = "waiting"
        else:
            status = "verified"
            protected.extend(form["findings"])
            for index in block:
                reviews[index]["resolved_by"] = target["revision"]
        if not continued:
            block.clear()
        traces.append(dict(from_revision=held["guide"]["revision"], to_revision=target["revision"],
                           status=status, findings=findings))
    return traces


def attach_demo_repair(record):
    """Start from the synthetic two-version example and replace the first Sales return with an internal hold."""
    held = record["editions"][0]
    form = held["qa_form"]
    form.update(decision="hold", reason="Thiếu điều kiện trong tiêu đề", findings=[
        dict(code="qualifier", field="title", source="P1", excerpt="Tiêu đề", expected="khi bàn giao ca",
             observed="Túi thẻ mục lục", verifier=form["reviewer"])])
    del held["handoff"], held["sales"]
    for line in held["costs"]:
        line["parent"] = form["id"]
    held["repair_order"] = order = dict(
        id="repair-1", parent=form["id"], version=form["version"].copy(), at="2026-12-01T09:22:00+07:00",
        actor=record["order"]["approvals"]["business"]["actor"], decision="authorize_repair",
        next_revision=2, form_digest=form_digest(form))
    if "plan" in record:
        record["plan"]["parent"] = order["id"]
        return record
    revised = record["editions"][1]
    revised["estimate"]["parent"] = revised["qa"]["parent"] = order["id"]
    updated = revised["qa_form"]
    revised["recheck"] = dict(
        id="recheck-2", parent=updated["id"], version=updated["version"].copy(), at="2026-12-01T10:01:30+07:00",
        actor=updated["reviewer"], decision="approved", order_id=order["id"], order_digest=form_digest(order),
        form_digest=form_digest(updated),
        resolutions=[dict(finding=1, field="title", evidence_id="demo-fix", decision="verified")])
    if "handoff" in revised:
        revised["handoff"]["parent"] = revised["recheck"]["id"]
    return record
