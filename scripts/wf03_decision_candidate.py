"""Opt-in internal WF-03 composition. The active registry and Studio do not call this candidate."""

import json
from hashlib import sha256
from pathlib import Path

from app import c3_evidence_review, c3_order_units, c3_projection, c3_skill_library, c3_strategy_handoff
from app.knowledge_store import canonical, digest

VERSION = "wf03-decision-review/1"

# These are editorial interview methods, not observations or learned model output.
# Route by buying-task evidence, not case ID. An unfamiliar decision stays open.
METHODS = (
    ("quantity", ("whole cartons", "allowance"),
     "The estimator cannot translate the stated area into a whole-carton request.",
     "The estimator can work out coverage but lacks authority to choose the waste allowance.",
     "Ask the estimator to mark the next line on the tender sheet and identify who can approve it.",
     "needs a worked quantity example", "waits for approval of the allowance"),
    ("delivery", ("carrier", "site window"),
     "The buyer needs help recording the site's receiving constraints.",
     "The buyer has the constraints but needs a carrier's written confirmation before proceeding.",
     "Inspect the last eligible RFQ with permission. Which field stayed blank, and who owned the next step?",
     "cannot specify the site access or window", "has supplied access and awaits carrier confirmation"),
    ("demonstration", ("sample roll", "appointment"),
     "The supervisor needs to see the supplied text printed during the shift task.",
     "The supervisor understands the sample but needs to arrange who attends the appointment.",
     "Walk through the latest demo enquiry. Ask to see the requested sample or the scheduling step that held it up.",
     "first seeks a sample output to inspect", "has a sample and seeks an appointment arrangement"),
    ("comparison", ("sample labels", "host connection"),
     "The buyer wants a repeatable comparison with the shop's own label conditions.",
     "The buyer has identified the labels but needs to verify the host setup before a trial.",
     "Ask what the buyer would bring to the counter and what they must check before trying the reader.",
     "needs a repeatable label comparison", "has the labels and first checks the host setup"),
)
GENERAL = ("unclassified", (), "The buyer may need help applying the product in the recorded situation.",
           "The buyer may understand the use but need the purchasing conditions clarified.",
           "With permission, inspect the last eligible request. Ask which information was sought first and what happened next.",
           "first needs an example of product use", "can describe the use and first needs purchasing terms")


def _research(claims, brief):
    language = brief["locale"]
    # The four topic-specific methods have only English wording. Give a scoped
    # Vietnamese decision question when the projection is Vietnamese.
    if language not in ("en", "en-US", "vi-VN"):
        return {"status": "hold_method_locale", "hypotheses": []}
    facts = [c for c in claims if c["kind"] == "fact"]
    observations = [c for c in claims if c["kind"] == "observation"]
    product_text = " ".join(" ".join(c["complete_lines"]) for c in facts).casefold()
    matches = [m for m in METHODS if all(token in product_text for token in m[1])]
    method, _, use, terms, question, use_signal, terms_signal = matches[0] if len(matches) == 1 else GENERAL
    if language == "vi-VN":
        method = "vi_general_buying_decision"
        use = "Người mua có thể cần xem cách dùng sản phẩm trong công việc trước khi gửi yêu cầu."
        terms = "Người mua có thể đã hiểu cách dùng nhưng cần làm rõ điều kiện đặt mua."
        question = ("Ở lần gần nhất chuẩn bị gửi yêu cầu, người mua tìm thông tin nào trước? "
                    "Đề nghị xem bước tiếp theo trên phiếu nếu được cho phép.")
        use_signal = "cần xem cách dùng trước"
        terms_signal = "đã hiểu cách dùng và cần xác nhận điều kiện đặt mua trước"
    # Handles describe the context that motivated the question, never proof of a cause.
    context = [c["handle"] for c in facts + observations]
    modes = c3_strategy_handoff.OPTIONS
    return {
        "status": "hold_pending_discriminating_observation", "method": method,
        "method_origin": "Codex-authored editorial interview method selected deterministically",
        "hypotheses": [{"kind": "hypothesis", "option": option, "text": text, "context_handles": context,
                        "editorial_alternative": modes[option][0]}
                       for option, text in (("explain_use", use), ("explain_terms", terms))],
        "discriminating_question": question,
        "evidence_to_collect": {"audience": brief["audience"], "channel": brief["channel"],
                                "unit": "two distinct eligible buying episodes with permission",
                                "record": ["first information sought", "observable next step or hand-off", "contrary episode"]},
        "switch_rule": {"if_both_episodes": {use_signal: "propose explain_use for internal review",
                                              terms_signal: "propose explain_terms for internal review"},
                        "mixed_missing_or_out_of_scope": "hold and return to the commissioning owner"},
    }


def _compose(projection, binding, source_kinds, measurement):
    view = c3_skill_library.role_view("research", projection)
    # Legacy 'en' was not a supported Studio locale. Normalize only the display
    # copy, leaving the evidence and commission digests bound to original bytes.
    display = {**projection, "locale": "en-US" if projection["locale"] == "en" else projection["locale"]}
    brief = c3_strategy_handoff.brief_release(projection)
    claims = []
    for fact in view["facts"]:
        handle = fact["id"]
        kind, source = source_kinds[handle]
        claims.append({"kind": kind, "handle": handle, "source": source,
                       "wording": fact["wording"], "qualifiers": list(fact["qualifiers"]),
                       "complete_lines": c3_order_units.fact_lines(fact, display)})
    if not claims or len({c["handle"] for c in claims}) != len(claims) or set(source_kinds) != {c["handle"] for c in claims}:
        raise ValueError("Every claim requires one distinct bound source handle")
    scope = {k: projection[k] for k in ("product", "audience", "region", "channel", "locale", "objective")}
    return {"version": VERSION, "origin": "deterministic_candidate", "input": binding, "brief_digest": brief["digest"],
            "scope": {**scope, "briefed_action": projection["task_intent"].get("buyer_action")}, "claims": claims, "research": _research(claims, scope), "measurement": measurement,
            "handoff": {"status": "internal_analysis_only", "execution_authorized": False,
                        "next_owner": "Studio editor and independent QA"}}


def from_manifest(workspace, manifest_id, expected_digest, brief):
    """Server-side opt-in reader. Call with an existing authorized workspace and brief.

    Use the normal current manifest and source chain. No worker text or client-proposed
    claim, goal or KPI is accepted. The artifact never releases Content or commissions work.
    """
    store = c3_projection.store(workspace, False)
    snap, projection = c3_projection.recheck(store, workspace, manifest_id, expected_digest,
                                            c3_projection.TASK_RESEARCH, brief, "queue", lock_target=False)
    _, payload = c3_projection.unpack(store, manifest_id)
    sources = c3_evidence_review.chain(store, payload)
    bound = {}
    for fact in projection["facts"]:
        ref = sources[fact["id"]]
        # A projected product declaration alone cannot establish a buyer observation.
        bound[fact["id"]] = ("fact", {"claim_revision": ref["claim_revision"], "source_revision": ref["source_revision"],
                                      "source_digest": ref["source_digest"], "locator_sha256": digest(ref["locator"])})
    contract = projection.get("measurement_contract")
    measure = {"status": "no_approved_primary", "contract": None, "execution_authorized": False}
    if contract is not None:
        # recheck rebuilt the contract from the approved KPI and current brief.
        if (projection["task_intent"].get("buyer_action") != "appointment" or
                payload["options"]["kpi"] != contract["id"] or
                payload["pins"]["dependencies"].get(contract["id"]) != contract["digest"]):
            raise ValueError("Measurement scope or revision differs from the rechecked manifest")
        measure.update(status="approved_definition_only", contract=contract)
    return _compose(projection, {"kind": "rechecked_manifest", "id": snap.id, "digest": snap.digest}, bound, measure)


RS01_PACKETS = Path(__file__).resolve().parents[1] / "docs/evaluation/rs01/packets.json"
RS01_SHA256 = "84720f37065fc9500ae6bfdd90b21d47bab4ab129b0404529c4f7345001a3b51"


def from_locked_archive(case_id):
    """Read the original independently pinned git-blob bytes; accept only a case ID."""
    raw = RS01_PACKETS.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != RS01_SHA256:
        raise ValueError("Archive differs from the locked RS-01 packets")
    cases = {row["id"]: row for row in json.loads(raw)}
    if case_id not in cases:
        raise ValueError("Unknown RS-01 case")
    case = cases[case_id]
    packet_digest = digest(canonical(case))
    projection = case["projection"]
    prefix = f"docs/evaluation/rs01/packets.json#{case['id']}"
    roles = {"S1": "fact", "S2": "observation"}  # reviewed roles in the four RS-01 fixtures only
    bound = {f["id"]: (roles[f["id"]], {"packet_sha256": packet_digest, "handle": f["id"],
                                        "locator": f"{prefix}/{f['id']}"}) for f in projection["facts"]}
    return _compose(projection, {"kind": "synthetic_rs01_archive", "case": case["id"], "digest": packet_digest},
                    bound, {"status": "archive_reference_only", "contract": None, "execution_authorized": False,
                            "legacy_fixture_definition": projection["measurement_contract"]})


def verify_archive_copy(case_id, reviewed):
    """Recompute before accepting a copy. Never accept caller-provided reference text."""
    if canonical(reviewed) != canonical(from_locked_archive(case_id)):
        raise ValueError("Review copy differs from the source-bound composition")
