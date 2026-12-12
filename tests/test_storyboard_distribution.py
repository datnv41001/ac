"""Run a scoped WF-08 edition into an actual Studio intake and restricted CRM on PostgreSQL."""

from base64 import b64decode
from copy import copy
from hashlib import sha256
import json
import os
from pathlib import Path
from uuid import uuid4

import pytest

from app import c3_assets, c3_skill_library, c3_studio, campaign_channels
from app.knowledge_store import canonical, digest
from app.revision_qa import content_digest
from agency_fixtures import account
from c3_fixtures import capture, withdraw
from identity_fixtures import invite_member
from knowledge_fixtures import accepted
from migrations.apply import publish_registry
from test_c3_authority import doc_and_decision
from test_channel_editions import commission
from test_claim_desk import reader
from test_registry import PG, policy, pool as registry_pool
from test_role_qa_rollout import post_output
from test_video_storyboard import CASES, ROOT, start, work
from test_workforce import DATA

pool = registry_pool


def approved_destination(lab, base, owner, buyer, prep, board_snapshot, qa, *, before_group_approvals=None, before_package_approve=None):
    api = lab.api
    scope = prep["params"]["target"]
    brief = base + "/workforce/briefs"
    page = accepted(api.post(brief, headers=owner["headers"], json={
        "title": "Trang tiếp nhận yêu cầu báo giá", "campaign_id": scope["campaign_id"], "recipient_id": buyer["id"]}))
    intent = board_snapshot["projection"]["task_intent"].copy()
    for key in ("duration_seconds", "rights", "aspect_ratio"):
        intent.pop(key)
    intent.update(deliverable_type="landing_page", requirements=["Trình bày sản phẩm và biểu mẫu báo giá."])
    accepted(api.put(brief + "/" + page["id"] + "/submission", headers=buyer["headers"], json=DATA | {"task_intent": intent}))
    workflow = c3_assets.LANDING
    registry = json.loads((ROOT / "catalog/landing-seo-v6.json").read_text(encoding="utf8"))
    publish_registry(lab.owner, registry)
    accepted(policy(lab, "activate", skills=registry["required"], workflow=workflow))
    selection = prep["params"] | {"key": uuid4().hex, "workflow": workflow, "target": scope | {"brief_id": page["id"]}}
    snap = capture(api, owner, prep | {"params": selection})
    plan = commission(api, base, owner, scope["campaign_id"], snap)
    url = base + "/campaigns/" + scope["campaign_id"] + "/engine/plans/" + plan["id"]
    run = accepted(api.post(url + "/runs/landing", headers=owner["headers"]))
    for stage in ("director", *c3_assets.ROLES[workflow]):
        if stage == "director":
            output = {"primary_assignment": "Explain the source-bound buyer action and product.",
                      "secondary_assignment": "Prepare the controlled intake edition and measurement plan."}
        else:
            output = {k: v for ref in c3_skill_library.PACKS[stage] for k, v in c3_skill_library.method(ref)["examples"]["good"].items()}
            output["source_ids"] = ["F1"]
        post_output(lab, run["id"], "c3_skills_" + stage, output)
    doc, _ = doc_and_decision(lab, base, owner, run["id"])
    studio = doc + "/studio"
    proposal = accepted(api.get(studio, headers=owner["headers"]))
    groups = c3_studio.compose(workflow, snap["projection"]) | proposal["channel_edition"]["groups"]
    saved = accepted(api.patch(studio, headers=owner["headers"], json={
        "groups": groups, "expected_revision": proposal["revision"], "delivery_version": campaign_channels.VERSION,
        "expected_plan_digest": plan["digest"]}))
    approved = accepted(api.post(doc + "/submit", headers=owner["headers"]))
    unresolved = [(r["field"], r["text"], r["outcome"]) for r in saved["findings"] if r["outcome"] not in ("verified", "editorial")]
    assert not unresolved, unresolved
    if before_group_approvals is not None:
        before_group_approvals(studio, saved, groups)
    for group in groups:
        accepted(api.post(studio + "/approvals", headers=qa["headers"], json={
            "group": group, "expected_revision": saved["revision"], "expected_asset_digest": saved["asset_digests"][group],
            "note": "Đối chiếu dữ kiện công khai và mục tiêu của bản giao."}))
    accepted(api.post(doc + "/review", headers=qa["headers"], json={
        "decision": "approved", "expected_qa_revision": saved["revision"], "expected_content_digest": approved["qa_evidence"]["content_digest"],
        "note": "Đã đối chiếu phiên bản theo yêu cầu báo giá."}))
    root = studio + "/production"
    landing = accepted(api.post(root, headers=owner["headers"], json={
        "kind": "landing", "expected_revision": saved["revision"], "expected_plan_digest": plan["digest"], "expected_version": 0,
        "expected_groups": {k: saved["asset_digests"][k] for k in ("copy", "seo")}}))
    url = root + "/" + landing["id"]
    if before_package_approve is not None:
        before_package_approve(url, landing)
    accepted(api.post(url + "/approve", headers=qa["headers"], json={
        "expected_digest": landing["digest"], "note": "Đã rà soát bản trang đích và biểu mẫu thử nghiệm."}))
    return url, landing, plan


@PG
@pytest.mark.parametrize("release", [1, 2], ids=["legacy", "content-handoff"])
def test_connected_distribution(pool, release):
    run_connected_distribution(pool, release, evidence_dir=os.environ.get("AMC_CONNECTED_EVIDENCE"))


def run_connected_distribution(pool, release, *, inspect_intake=None, evidence_dir=None, handles=None, hooks=None):
    lab, api = pool, pool.api
    case = next(c for c in CASES if c["id"] == "index-tray")
    case = case | {"objective": "Nhận yêu cầu báo giá " + case["product"]}
    args = {}
    if release == 2:
        from test_storyboard_brief import case_input
        case, overrides = case_input(case)
        args = {"release": "WF-08/video-storyboard@2", "intent_overrides": overrides}
    base, owner, buyer, prep, snap, queued = start(lab, case, **args)
    rid = queued["id"]
    trace_url = base + "/workforce/runs/" + rid
    states = [queued]
    for stage in ("director", *(["content"] if release == 2 else []), "storyboard"):
        work(lab, rid, stage, states)
    trace = accepted(api.get(trace_url, headers=owner["headers"]))
    raw = json.loads(trace["checkpoints"][-1]["output"]["text"])
    board_doc, original = doc_and_decision(lab, base, owner, rid)
    def document_bytes():
        documents = accepted(api.get(base + "/deliverables", headers=owner["headers"]))
        doc = next(d for d in documents if d["id"] == trace["deliverable_id"])
        return {"title": doc["title"], "preview": doc["content"]["client_preview"]}

    first_document = document_bytes()
    assert content_digest(**first_document) == original["expected_content_digest"]
    qa = reader(api, owner, "admin")
    terms = {k: v for k, v in original.items() if k.startswith("expected_")}
    edition = accepted(api.post(trace_url + "/storyboard-edition", headers=owner["headers"], json=terms | {"hook_variant": "audience"}))
    current = dict(expected_qa_revision=edition["revision"], expected_content_digest=edition["content_digest"])
    accepted(api.post(board_doc + "/submit", headers=owner["headers"]))
    accepted(api.post(board_doc + "/review", headers=qa["headers"], json=original | current))
    signed_document = document_bytes()
    assert content_digest(**signed_document) == current["expected_content_digest"]
    landing_path, landing, plan = approved_destination(lab, base, owner, buyer, prep, snap, qa, **(hooks or {}))
    root = landing_path + "/storyboard-distributions"
    evidence = {"request_scope": "authenticated synthetic", "release": release, "states": states, "worker_journal": trace["journal"],
                "raw_checkpoint": trace["checkpoints"][-1], "edition_receipt": edition["receipt"],
                "task_intent": snap["projection"]["task_intent"], "rejected": {},
                "qa_documents": {"raw": first_document, "approved": signed_document}}
    if release == 2:
        content = next(c for c in trace["checkpoints"] if c["skill"] == "content")
        handoff = json.loads(content["output"]["sections"]["content_handoff"])
        assert digest(canonical(handoff)) == content["output"]["text"] == raw["content_handoff_digest"]
        assert raw["content_handoff_digest"] == edition["storyboard"]["content_handoff_digest"]
        assert handoff["manifest"] == raw["source_refs"]["manifest"]
        evidence["content_checkpoint"] = content

    def put(url, data, actor=owner):
        return api.post(url, headers=actor["headers"], json=data)

    def reject(name, response, code):
        assert response.status_code == code, response.text
        evidence["rejected"][name] = code

    body = dict(request_id=uuid4().hex, storyboard_document_id=trace["deliverable_id"], expected_run_id=rid,
                expected_revision=edition["revision"], expected_content_digest=edition["content_digest"],
                expected_landing_digest=landing["digest"], style="parts")
    reject("other_customer", put(root, body, lab.cases[1][2]), 404)
    reject("foreign_tenant", put(root, body, lab.y), 404)
    if release == 2:
        # One agency owner can read both customers. Even identical synthetic
        # briefs and product names must never join across the two client IDs.
        other = copy(lab)
        other.cases = [lab.cases[1], lab.cases[0], *lab.cases[2:]]
        other_world = start(other, case, **args)
        foreign = other_world[5]
        for stage in ("director", "content", "storyboard"):
            work(other, foreign["id"], stage, [])
        foreign_doc, foreign_qa = doc_and_decision(other, base, owner, foreign["id"])
        reject("agency_owner_cross_client_source", put(root, body | {
            "expected_run_id": foreign["id"], "storyboard_document_id": foreign_doc.rsplit("/", 1)[-1],
            "expected_revision": foreign_qa["expected_qa_revision"], "expected_content_digest": foreign_qa["expected_content_digest"]}), 404)
    reject("stale_revision", put(root, body | {"expected_revision": original["expected_qa_revision"]}), 412)
    binding = accepted(put(root, body))
    assert accepted(put(root, body)) == binding
    reject("reused_request_changed_style", put(root, body | {"style": "route"}), 409)
    dist = root + "/" + binding["id"]
    visit_req = {"request_id": uuid4().hex}
    reject("unsigned_preview", put(dist + "/visits", visit_req), 409)
    files = {}
    for name, checksum in binding["preview"]["renderer"]["files"].items():
        artifact = accepted(api.get(dist + "/files/" + name, headers=qa["headers"]))
        files[name] = b64decode(artifact["base64"])
        assert sha256(files[name]).hexdigest() == checksum
    decision = {"expected_digest": binding["distribution_digest"], "note": "Đã đối chiếu khung hình, phụ đề và bản trang đích."}
    reject("self_approval", put(dist + "/approve", decision), 409)
    assert accepted(put(dist + "/approve", decision, qa)) == accepted(put(dist + "/approve", decision, qa))
    current_view = accepted(api.get(dist, headers=owner["headers"]))
    assert current_view["storyboard"]["run_id"] == rid and current_view["landing"]["plan_id"] == plan["id"]
    files["landing.html"] = b64decode(accepted(api.get(landing_path + "/files/landing.html", headers=owner["headers"]))["base64"])
    assert sha256(files["landing.html"]).hexdigest() == current_view["landing"]["file_digest"]
    visit = accepted(put(dist + "/visits", visit_req))
    assert visit == accepted(put(dist + "/visits", visit_req))
    contract = landing["master"]["intake_contract"]
    answers = {f["id"]: f["minimum"] if f["type"] == "integer" else f["options"][0]["value"] for f in contract["fields"]}
    form = {"request_id": uuid4().hex, "visit_id": visit["entity_id"], "contract_digest": contract["digest"], "consent": True, "answers": answers}
    reject("unbound_submission_for_connected_visit", put(landing_path + "/submissions", form), 409)
    submission = accepted(put(dist + "/submissions", form))
    assert submission == accepted(put(dist + "/submissions", form))
    reject("replay_as_unbound_submission", put(landing_path + "/submissions", form), 409)
    source = submission["value"]["landing_source"]
    assert source == visit["value"]["landing_source"] and source["storyboard_distribution"]["id"] == binding["id"]
    campaign = base + "/campaigns/" + plan["campaign_id"]
    desk = campaign + "/business-desk"
    operator = reader(api, owner, "editor")
    accepted(put(desk + "/grants", {"key": uuid4().hex, "subject": operator["id"], "role": "marketing_operator",
                                    "enabled": True, "expected_revision": 0}))
    inbox = accepted(api.get(desk + "/marketing_operator/inbox", headers=operator["headers"]))
    crm = next(i for i in inbox["items"] if i["value"]["id"] == submission["entity_id"])
    assert crm["value"]["intake"]["answers"] == answers and crm["value"]["landing_source"] == source
    revisions = accepted(api.get(campaign + "/engine/planner", headers=owner["headers"]))["revisions"]
    signed_plan = next(p for p in revisions if p["id"] == plan["id"] and p["status"] == "approved")
    sandbox = accepted(api.get(campaign + "/sandbox", headers=owner["headers"], params={"measurement_plan_id": signed_plan["id"]}))
    observations = sandbox["optimization"]["evidence"]
    metric = sandbox["intake_measurement"]
    primary = signed_plan["measurement_plan"].get("primary")
    assert signed_plan["digest"] == plan["digest"] == observations["plan_digest"]
    assert observations["plan_id"] == plan["id"] and observations["source"] == "sandbox_rfq_receipts"
    assert primary is None and signed_plan.get("measurement_contract") is None and "primary_measurement" not in observations
    assert metric["window"] == "approved_plan_lifetime" and metric["landing_visits"] == metric["valid_submissions"] == 1
    assert metric["manual_requests"] == metric["orders"] == 0
    if inspect_intake is not None:
        inspect_intake(pool, owner, operator, plan, signed_plan, visit, submission, metric, contract)
    if handles is not None:
        # The caller drives the last steps itself (the tests of the storyboard-edition route and of the Landing form): the world is
        # handed over here, while the connected distribution still cites the current storyboard revision.
        handles |= {"base": base, "owner": owner, "qa": qa, "rid": rid, "trace_url": trace_url, "current": current, "dist": dist, "form": form, "visit": visit,
                    "campaign": campaign, "measurement_plan_id": signed_plan["id"],
                    "landing_path": landing_path, "landing": landing, "binding": binding, "landing_did": current_view["landing"]["document_id"]}
        if release == 2:
            handles |= {"other": other, "other_world": other_world, "foreign_run": foreign["id"], "foreign_terms": foreign_qa, "foreign_document": foreign_doc.rsplit("/", 1)[-1]}
        return
    if release == 2:
        changed = accepted(put(trace_url + "/storyboard-edition", current | {
            "mode": "controlled_hook", "hook_variant": "style_alternate",
            "distribution": {"landing_did": current_view["landing"]["document_id"], "landing_pid": landing["id"],
                             "distribution_id": binding["id"]}}))
        evidence["offline_comparison"] = changed["receipt"]["comparison"]
        reject("stale_distribution_after_edit", put(dist + "/visits", visit_req), 409)
    else:
        withdraw(api, owner, prep)
        reject("withdrawn_source", put(dist + "/visits", visit_req), 409)
    evidence.update(distribution=current_view, visit=visit, submission=submission, crm=crm, measurement=metric,
                    measurement_authority={"approved_plan_id": signed_plan["id"], "plan_digest": signed_plan["digest"],
                                           "plan_approval": signed_plan["approval"], "landing_manifest": signed_plan["manifests"]["landing"],
                                           "measurement_plan": signed_plan["measurement_plan"], "sandbox_evidence": observations},
                    creative_effectiveness=None, primary_kpi=primary, paid_media_spend=0)
    if evidence_dir:
        dest = Path(evidence_dir) / f"wf08-v{release}"
        dest.mkdir(parents=True, exist_ok=False)
        for name, data in files.items():
            (dest / name).write_bytes(data)
        if release == 2:
            (dest / "content-handoff.json").write_text(json.dumps(handoff, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n")
        for name, item in (("receipt", evidence), ("worker-board", raw), ("approved-edition", edition["storyboard"])):
            (dest / (name + ".json")).write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n")


@PG
def test_storyboard_edition_names_only_its_own_distribution(pool):
    """Matrix row 3: the three `distribution.*` fields of the storyboard-edition route name a landing document, a landing package and
    a distribution. A block of another scope, or one that names nothing, is refused and nothing is recorded; the run's own block is
    accepted. The `visit_id` of the Landing form of the distribution is refused when it names no visit."""
    lab, api = pool, pool.api
    world = {}
    run_connected_distribution(lab, 2, handles=world)
    owner, terms = world["owner"], world["current"]
    own = {"mode": "controlled_hook", "hook_variant": "style_alternate",
           "distribution": {"landing_did": world["landing_did"], "landing_pid": world["landing"]["id"], "distribution_id": world["binding"]["id"]}}
    foreign_terms = {k: v for k, v in world["foreign_terms"].items() if k.startswith("expected_")}

    def edit(run, block, actor=owner, expected=terms):
        return api.post(world["base"] + "/workforce/runs/" + run + "/storyboard-edition", headers=actor["headers"], json=expected | block)

    # Another storyboard of the other customer of the same tenant names this landing and this distribution.
    refused = [("other_storyboard", edit(world["foreign_run"], own, expected=foreign_terms))]
    # The run's own storyboard names a landing document of another scope, or a landing package or a distribution that exists nowhere
    # (identifiers shaped like real ones, so that the refusal comes from the lookup and not from the request validation).
    for field, value in (("landing_did", world["foreign_document"]), ("landing_pid", str(uuid4())), ("distribution_id", str(uuid4()))):
        refused.append((field, edit(world["rid"], own | {"distribution": own["distribution"] | {field: value}})))
    # A user of another tenant and a user of the other customer name the run's own block.
    refused += [("foreign_tenant", edit(world["rid"], own, actor=lab.y)), ("other_customer", edit(world["rid"], own, actor=lab.cases[1][2]))]
    assert [response.status_code for _, response in refused] == [404] * len(refused), {name: response.text for name, response in refused}
    form = world["form"] | {"request_id": uuid4().hex, "visit_id": sha256(b"no such visit").hexdigest()}
    unknown_visit = api.post(world["dist"] + "/submissions", headers=owner["headers"], json=form)
    assert unknown_visit.status_code == 409, unknown_visit.text
    # Positive control: the terms current before every refusal still hold, so no refused request changed the storyboard.
    changed = accepted(edit(world["rid"], own))
    assert changed["receipt"]["baseline_revision"] == terms["expected_qa_revision"]
    assert changed["receipt"]["edits"]["distribution"] == own["distribution"]


@PG
def test_landing_form_names_only_a_visit_of_this_visitor(pool):
    """Matrix row 3: the `visit_id` of the Landing form of a distribution. A real visit of another customer's landing in the same
    tenant, the visit of another user on this distribution, and a visit that exists nowhere are refused and nothing is recorded; the
    same form with the visitor's own visit is accepted."""
    lab, api = pool, pool.api
    world = {}
    run_connected_distribution(lab, 2, handles=world)
    owner, qa = world["owner"], world["qa"]
    # The other customer of the same tenant (same agency owner) gets an approved landing of its own, with a visit on it. The world of
    # that customer is the one the flow built for its own cross-customer check; `start` cannot run twice for one customer.
    other, (other_base, _, other_buyer, other_prep, other_snapshot, _) = world["other"], world["other_world"]
    other_landing, _, _ = approved_destination(other, other_base, owner, other_buyer, other_prep, other_snapshot, qa)
    foreign_visit = accepted(api.post(other_landing + "/visits", headers=owner["headers"], json={"request_id": uuid4().hex}))
    # Another user of the tenant opens this distribution.
    other_user_visit = accepted(api.post(world["dist"] + "/visits", headers=qa["headers"], json={"request_id": uuid4().hex}))

    def form(visit_id):
        return world["form"] | {"request_id": uuid4().hex, "visit_id": visit_id}

    cases = [("other_customers_landing", foreign_visit["entity_id"]), ("another_users_visit", other_user_visit["entity_id"]),
             ("no_such_visit", sha256(b"no such visit").hexdigest())]
    answers = {name: api.post(world["dist"] + "/submissions", headers=owner["headers"], json=form(visit_id)).status_code for name, visit_id in cases}
    assert list(answers.values()) == [409] * len(cases), answers
    # Nothing was recorded: the measurement still counts the one valid submission of the flow, and the form of the flow, with the
    # visitor's own visit, is still accepted when it is sent again (a new request from the same visit would be a duplicate lead).
    sandbox = accepted(api.get(world["campaign"] + "/sandbox", headers=owner["headers"], params={"measurement_plan_id": world["measurement_plan_id"]}))
    assert sandbox["intake_measurement"]["valid_submissions"] == 1
    accepted(api.post(world["dist"] + "/submissions", headers=owner["headers"], json=world["form"]))


@PG
def test_client_reviewer_cannot_approve_studio_work(pool):
    """Matrix row 2: the Studio group approvals, the production package approval and the storyboard distribution approval. A client
    reviewer with decide rights, of this customer and of the other customer of the tenant, sends the staff's valid decisions to the
    objects of both customers: every one is refused, while the staff decisions that follow are accepted."""
    lab, api = pool, pool.api
    base, owner, *_ = lab.cases[0]
    reviewers = []
    for label, case in zip(("OwnCustomer", "OtherCustomer"), lab.cases[:2], strict=True):
        viewer = account(api, "ClientReviewer" + label)
        invite_member(api, base, owner["headers"], viewer["headers"], email=viewer["email"], role="client_viewer", client_id=case[3])
        rights = {"can_comment": True, "can_decide": True}
        assert api.put(base + f"/members/{viewer['id']}/review-rights", headers=owner["headers"], json=rights).status_code == 200
        reviewers.append(viewer)
    refused = {"groups": [], "package": [], "distribution": []}

    def before_groups(studio, saved, groups):
        for viewer in reviewers:
            for group in groups:
                body = {"group": group, "expected_revision": saved["revision"], "expected_asset_digest": saved["asset_digests"][group],
                        "note": "Đối chiếu dữ kiện công khai và mục tiêu của bản giao."}
                refused["groups"].append(api.post(studio + "/approvals", headers=viewer["headers"], json=body).status_code)

    def before_package(url, landing):
        for viewer in reviewers:
            body = {"expected_digest": landing["digest"], "note": "Đã rà soát bản trang đích và biểu mẫu thử nghiệm."}
            refused["package"].append(api.post(url + "/approve", headers=viewer["headers"], json=body).status_code)

    hooks = {"before_group_approvals": before_groups, "before_package_approve": before_package}
    world = {}
    run_connected_distribution(lab, 2, handles=world, hooks=hooks)
    other, (other_base, _, other_buyer, other_prep, other_snapshot, _) = world["other"], world["other_world"]
    approved_destination(other, other_base, owner, other_buyer, other_prep, other_snapshot, world["qa"], **hooks)
    decision = {"expected_digest": world["binding"]["distribution_digest"], "note": "Đã đối chiếu khung hình, phụ đề và bản trang đích."}
    refused["distribution"] += [api.post(world["dist"] + "/approve", headers=viewer["headers"], json=decision).status_code for viewer in reviewers]
    assert all(refused.values()) and set(sum(refused.values(), [])) == {404}, refused
    accepted(api.post(world["dist"] + "/approve", headers=world["qa"]["headers"], json=decision))
