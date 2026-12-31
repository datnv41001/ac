"""WF-06 lab rubric. A Studio approval, a QA form and Sales acceptance are distinct receipts."""
from .pilot_budget import _at, _digest, _identifier, _identity, _positive

CRITERIA = ("context", "sequence", "accuracy", "qualifiers", "audience", "cta", "display", "traceability")
HARD_FAILURES = ("fact", "steps", "qualifier", "cta", "source", "disclosure", "unsafe")
EDIT_FIELDS = ("title", "audience", "use_case", "steps", "limitations", "wording", "cta", "choices", "locale")


def _exact(value, names):
    return isinstance(value, dict) and set(value) == set(names)


def _score(value):
    return value is None or (type(value) is int and 0 <= value <= 2)


def _minutes(value):
    return type(value) is int and value >= 0


def _edits(log, guide, view, prior):
    if (not _exact(log, ("from_revision", "from_digest", "changes", "saves"))
            or not _positive(log["from_revision"]) or not _digest(log["from_digest"])
            or not _minutes(log["saves"]) or not isinstance(log["changes"], list)):
        raise ValueError("edits")
    before = (log["from_revision"], log["from_digest"])
    after = (guide["revision"], guide["content_digest"])
    if prior and before != (prior["revision"], prior["content_digest"]):
        raise ValueError("prior")
    changes = log["changes"]
    if not changes:
        if before != after or log["saves"] != 0:
            raise ValueError("edits")
        return 0, 0
    if not 1 <= log["saves"] <= min(len(changes), after[0] - before[0]):
        raise ValueError("saves")
    fields = set()
    for change in changes:
        if (not _exact(change, ("field", "kind", "reason", "revision"))
                or change["field"] not in EDIT_FIELDS or not _identifier(change["kind"])
                or not _identifier(change["reason"]) or not _positive(change["revision"])
                or not before[0] < change["revision"] <= after[0]):
            raise ValueError("change")
        fields.add(change["field"])
    revisions = [c["revision"] for c in changes]
    if revisions != sorted(revisions) or revisions[-1] != after[0] or len(set(revisions)) != log["saves"]:
        raise ValueError("saves")
    if prior:
        changed = {k for k in EDIT_FIELDS if prior["guide"].get(k) != view["guide"].get(k)}
        if not changed <= fields:
            raise ValueError("fields")
    return len(changes), len(fields)


def assess_form(edition, view, prior, deadline, participants, seen):
    """Validate only after the chain has checked versions, clocks, scope, budget and sources."""
    qa, guide, form = edition["qa"], edition["guide"], edition["qa_form"]
    keys = ("id", "at", "version", "parent", "reviewer", "rubric", "device", "locale", "criteria",
            "edits", "minutes", "started_at", "reader", "findings", "checks", "decision", "reason")
    if (not _exact(form, keys) or form["rubric"] != "WF-06/10/v1" or form["reviewer"] != qa["reviewer"]
            or form["locale"] not in ("vi-VN", "en-US") or form["locale"] != view["guide"]["locale"]
            or not _identifier(form["device"]) or not _identifier(form["reason"])
            or form["decision"] not in ("approved", "revise", "hold", "rejected")):
        raise ValueError("form")
    issues = []
    if not isinstance(form["findings"], list):
        raise ValueError("findings")
    for fault in form["findings"]:
        if (not _exact(fault, ("code", "field", "source", "excerpt", "expected", "observed", "verifier"))
                or fault["code"] not in HARD_FAILURES or fault["verifier"] != qa["reviewer"]
                or not all(_identifier(v) for v in fault.values())):
            raise ValueError("finding")
    if form["findings"]:
        issues.append("critical")
    if form["decision"] != "approved":
        issues.append("decision")
    checks = form["checks"]
    if not _exact(checks, ("source", "cta", "obligations")):
        raise ValueError("checks")
    for key in ("source", "cta"):
        if checks[key] is not True:
            issues.append(key)
    obligations = checks["obligations"]
    if (not _exact(obligations, view["guide_review"]["obligations"])
            or not all(_identifier(v) for v in obligations.values())):
        issues.append("obligations")

    else:
        for ref in obligations.values():
            if ref in seen:
                raise ValueError("evidence")
            seen.add(ref)

    criteria = form["criteria"]
    if not _exact(criteria, CRITERIA):
        raise ValueError("criteria")
    scores, reader_scores = [], []
    for name in CRITERIA:
        row = criteria[name]
        if (not _exact(row, ("qa", "reader", "evidence_id", "reason")) or not _score(row["qa"])
                or not _score(row["reader"]) or not _identifier(row["reason"])
                or not _identifier(row["evidence_id"]) or row["evidence_id"] in seen):
            raise ValueError(name)
        seen.add(row["evidence_id"])
        scores.append(row["qa"])
        reader_scores.append(row["reader"])
    # A missing or unresolved QA item stops this lab check. Reader execution is separate.
    if any(v in (None, 0) for v in scores):
        issues.append("criteria")

    changes, fields = _edits(form["edits"], guide, view, prior)
    times = form["minutes"]
    if (not _exact(times, ("editing", "qa", "wait")) or not all(_minutes(v) for v in times.values())
            or not times["qa"] or (changes and not times["editing"])):
        raise ValueError("minutes")
    estimate, approved, signed = (_at(edition[k]["at"]) for k in ("estimate", "qa", "qa_form"))
    start = _at(form["started_at"])
    if (not start or not estimate <= start <= approved or signed >= deadline
            or sum(times.values()) * 60 > (approved - start).total_seconds()):
        issues.append("timing")
    reader = form["reader"]
    if reader is None:
        if any(v is not None for v in reader_scores):
            raise ValueError("reader")
    else:
        if (not _exact(reader, ("actor", "observer", "start", "end", "read_minutes", "task_minutes", "wait_minutes", "completed", "reason"))
                or not all(_identifier(reader[k]) for k in ("actor", "observer", "reason"))
                or not all(_minutes(reader[k]) for k in ("read_minutes", "task_minutes", "wait_minutes"))
                or type(reader["completed"]) is not bool or not any(v is not None for v in reader_scores)):
            raise ValueError("reader")
        begun, ended = _at(reader["start"]), _at(reader["end"])
        duration = reader["read_minutes"] + reader["task_minutes"] + reader["wait_minutes"]
        if (not begun or not ended or not approved <= begun <= ended <= signed
                or not reader["read_minutes"] or (reader["completed"] and not reader["task_minutes"])
                or 60 * duration > (ended - begun).total_seconds()
                or len({_identity(reader[k]) for k in ("actor", "observer")} - participants) != 2):
            raise ValueError("observation")
    active = times["editing"] + times["qa"]
    wait = times["wait"]
    if reader:
        active += reader["read_minutes"] + reader["task_minutes"]
        wait += reader["wait_minutes"]
    if "costs" in edition:
        if (active > sum(c["work_minutes"] for c in edition["costs"])
                or wait > sum(c["wait_minutes"] for c in edition["costs"])):
            issues.append("timing")
    elif active > edition["estimate"]["work_minutes"]:
        issues.append("timing")
    return dict(revision=guide["revision"], hard_failures=sorted({f["code"] for f in form["findings"]}),
                scores=scores, reader_scores=reader_scores, changes=changes,
                fields=fields, saves=form["edits"]["saves"], decision=form["decision"], wait_minutes=wait,
                read_minutes=reader["read_minutes"] if reader else None, task_minutes=reader["task_minutes"] if reader else None,
                reader_completed=reader["completed"] if reader else None, qa_minutes=times["qa"], edit_minutes=times["editing"], issues=list(dict.fromkeys(issues)))


def attach_demo_forms(record, *, before_sales):
    previous = None
    for i, edition in enumerate(record["editions"], 1):
        guide, qa = edition["guide"], edition["qa"]
        changes = [] if not previous else [dict(field="title", kind="clarify", reason="Bổ sung tình huống", revision=guide["revision"])]
        base = previous or guide
        edits = dict(from_revision=base["revision"], from_digest=base["content_digest"], saves=len(changes), changes=changes)
        items = {key: dict(qa=2, reader=None, evidence_id=f"item-{i}-{key}", reason="Đã đối chiếu trên bản mô phỏng")
                 for key in CRITERIA}
        edition["qa_form"] = dict(
            id=f"form-{i}", at=f"2026-12-01T{8+i:02d}:01:00+07:00", parent=qa["id"], version=qa["version"].copy(),
            rubric="WF-06/10/v1", reviewer=qa["reviewer"], locale="vi-VN", device="desktop-1440", criteria=items,
            started_at=edition["estimate"]["at"], findings=[], reader=None, edits=edits, minutes=dict(editing=2, qa=2, wait=1),
            checks=dict(source=True, cta=True, obligations={"purpose.1": f"brief-{i}"}),
            decision="approved", reason="Đã kiểm bản mô phỏng")
        edition["handoff"]["parent"] = edition["qa_form"]["id"]
        previous = guide
    if before_sales:
        for key in ("handoff", "sales", "use", "costs"):
            record["editions"][-1].pop(key)
    return record


def demo_sources(record, guide_reference):
    """Bind two synthetic revisions to Studio views and a prior Sales RFQ receipt."""
    from app.knowledge_store import canonical, digest
    from app.product_guide_runtime import EDITION, preview
    from app.revision_qa import content_digest

    views = []
    titles = ("Túi thẻ mục lục", "Cách xếp thẻ mục lục khi bàn giao ca")
    for n, (edition, title) in enumerate(zip(record["editions"], titles, strict=True), 1):
        rows = [dict(id="purpose.1", field="purpose", text="Chuẩn bị thẻ mục lục cho người nhận ca.")]
        order = dict(obligations=rows, digest=digest(canonical(rows)))
        steps = ["Mở nắp túi.", "Đưa thẻ vào túi.", "Gập nắp túi."]
        guide = dict(version=EDITION, choices={"layout": "numbered"}, title=title, audience="Nhân viên quầy mẫu",
                     use_case="Bàn giao ca", steps=steps, limitations=["Chỉ dùng thẻ giấy khô."],
                     wording=" ".join(steps + ["Chỉ dùng thẻ giấy khô."]), cta="Bàn giao túi cho người nhận ca.",
                     source_map={"steps": ["P1"] * len(steps)}, locale="vi-VN")
        rendered = preview(guide)
        view = dict(status="approved", revision=n, run_id="demo-run", document_id="demo-guide",
                    content_digest=content_digest(rendered["title"], rendered["body"]), guide=guide,
                    qa_receipt=f"qa-{n}", order_review_receipt=f"qa-{n}", work_order=order,
                    guide_review=dict(order_digest=order["digest"], sequence="ordered", obligations={"purpose.1": "met"}))
        views.append(view)
        edition["guide"] = guide_reference(view)
        edition["sales"]["reason"] = "Nêu rõ tình huống trong tiêu đề" if n == 1 else "Tiêu đề đã nêu rõ tình huống"
        for key in ("qa", "handoff", "sales", "use"):
            if key in edition:
                edition[key]["version"] = record["scope"] | edition["guide"]
        for line in edition["costs"]:
            line["version"] = record["scope"] | edition["guide"]
    receipt = dict(id="demo-acceptance", campaign_id="demo-campaign", plan_id="demo-plan",
                   actor="demo-sales", entity="leads", entity_id="demo-rfq", kind="sales",
                   desk_role="sales_recipient", step="accept", value=dict(
                       id="demo-rfq", plan_id="demo-plan", revision=3, state="accepted", assignee_id="demo-sales",
                       feedback=[dict(actor="demo-sales", step="accept", text="Đã tiếp nhận yêu cầu báo giá.")],
                       sales_accepted=True, missing=[], last_event_at="2026-12-01T01:50:00Z"))
    record["sources"] = dict(guides=views, sales=receipt)
    return record
