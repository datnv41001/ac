"""Synthetic case for repeated WF-06 holds, without real participants."""


def multi_demo(record):
    """Extend the full synthetic two-version repair example with a second QA hold."""
    from copy import deepcopy
    from datetime import datetime, timedelta

    from app.product_guide_runtime import preview
    from app.revision_qa import content_digest
    from .pilot_chain import guide_reference
    from .pilot_repair import form_digest

    def later(event):
        return (datetime.fromisoformat(event["at"]) + timedelta(hours=1)).isoformat()

    first, second = record["editions"]
    third = deepcopy(second)
    views = record["sources"]["guides"]
    view = deepcopy(views[1])
    reason = "Nhắc kiểm tra thẻ giấy khô trước khi bàn giao"
    expected = "Kiểm tra thẻ giấy khô rồi chuyển túi cho người nhận ca."

    # Keep the verified title resolution, but hold the new CTA finding before Sales.
    del second["handoff"], second["sales"], second["use"]
    form, check = second["qa_form"], second["recheck"]
    form.update(decision="hold", reason=reason, findings=[
        dict(code="cta", field="cta", source="P1", excerpt="Chỉ dùng thẻ giấy khô.",
             expected=expected, observed=view["guide"]["cta"], verifier=form["reviewer"])])
    form["criteria"]["cta"].update(qa=0, reason=reason)
    form["checks"]["cta"] = False
    check.update(decision="hold", form_digest=form_digest(form))
    second["estimate"].update(work_minutes=6, total_cost_vnd=6000)
    second["costs"][0].update(parent=check["id"], work_minutes=6, human_cost_vnd=5000)
    prior_order = first["repair_order"]
    second["repair_order"] = order = dict(
        id="repair-2", parent=check["id"], version=form["version"].copy(), at=later(prior_order),
        actor=prior_order["actor"], decision="authorize_repair", next_revision=3,
        form_digest=form_digest(form), recheck_digest=form_digest(check))

    view["guide"]["cta"] = expected
    rendered = preview(view["guide"])
    view.update(revision=3, qa_receipt="qa-3", order_review_receipt="qa-3",
                content_digest=content_digest(rendered["title"], rendered["body"]))
    third["guide"] = guide_reference(view)
    version = record["scope"] | third["guide"]
    estimate = third["estimate"]
    estimate.update(id="estimate-3", parent=order["id"], at=later(estimate), revision=3,
                    work_minutes=12, total_cost_vnd=12000)
    parent = order["id"]
    for key, prefix in (("qa", "qa"), ("qa_form", "form"), ("recheck", "recheck"),
                        ("handoff", "handoff"), ("sales", "sales"), ("use", "use")):
        event = third[key]
        event.update(id=f"{prefix}-3", parent=parent, at=later(event), version=version.copy())
        parent = event["id"]
    final = third["qa_form"]
    final["started_at"] = estimate["at"]
    final["checks"]["obligations"]["purpose.1"] = "brief-3"
    for key, item in final["criteria"].items():
        item["evidence_id"] = f"item-3-{key}"
    final["edits"].update(from_revision=2, from_digest=second["guide"]["content_digest"],
                          changes=[dict(field="cta", kind="clarify", reason=reason, revision=3)])
    third["recheck"].update(order_id=order["id"], order_digest=form_digest(order), form_digest=form_digest(final),
                            resolutions=[dict(finding=1, field="cta", evidence_id="demo-fix-3", decision="verified")])
    third["use"]["evidence_id"] = "observed-3"
    cost = third["costs"][0]
    cost.update(id="cost-3", parent=third["use"]["id"], at=later(cost), version=version.copy(),
                evidence_id="basis-3", work_minutes=12, human_cost_vnd=11000)
    views.append(view)
    record["editions"].append(third)
    return record
