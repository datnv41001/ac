"""Read-only WF-03 research comparison for synthetic internal qualification."""

from copy import deepcopy

from app import c3_assets, c3_projection, c3_studio
from app.knowledge_store import canonical, digest
from scripts import wf03_decision_candidate as sprint01


SCHEMA = "amc.wf03-shadow/2"
# A coding card records the buying episode and commercial boundary independently.
# A product name, isolated keyword or the fact that a demonstration is scheduled
# is insufficient. Several observations can use the same acquisition method.
METHODS = {
    ("appointment", "operation_change", "technical_check"): "observed_use_vs_technical_fit",
    ("sample_request", "operation_change", "technical_check"): "observed_use_vs_technical_fit",
    ("appointment", "test_condition", "technical_check"): "observed_use_vs_technical_fit",
    ("request_assessment", "test_condition", "technical_check"): "observed_use_vs_technical_fit",
    ("rfq", "missing_input", "decision_owner"): "input_vs_authority",
    ("rfq", "unconfirmed_request", "decision_owner"): "input_vs_authority",
    ("appointment", "unconfirmed_request", "decision_owner"): "input_vs_authority",
}
ARCHIVE_ACTIONS = {
    "Request a project quantity quote": "rfq", "Submit a delivery-window RFQ": "rfq",
    "Request a label demonstration": "appointment", "Request a side-by-side counter trial": "appointment",
}


def fingerprint(data):
    return digest(canonical(data))


def study_card(sheet, observation, focus, signal, condition, qualifier, boundary):
    """For the fixture steward: freeze descriptive coding before generating either arm."""
    return {"input_digest": sheet["input"]["digest"], "brief_digest": sheet["brief_digest"],
            "observation": {"handle": observation, "focus": focus, "code": signal},
            "condition": {"handle": condition, "qualifier": qualifier, "code": boundary}}


def _hold(reason):
    return {"status": "HOLD", "reason": reason, "method": None, "basis": [], "hypotheses": [],
            "question": None, "switch": [], "otherwise": "HOLD"}


def research(sheet, card, locked_card_digest):
    """Interpret a precommitted synthetic fixture annotation; it conveys no source/metric rights."""
    if card is None:
        return _hold("missing_observation_coding")
    if (not isinstance(card, dict) or set(card) != {"input_digest", "brief_digest", "observation", "condition"}
            or any(not isinstance(card[k], dict) or set(card[k]) != {"handle", field, "code"}
                   or not all(isinstance(v, str) and v.strip() for v in card[k].values())
                   for k, field in (("observation", "focus"), ("condition", "qualifier")))):
        return _hold("invalid_coding")
    if fingerprint(card) != locked_card_digest or (card["input_digest"], card["brief_digest"]) != (
        sheet["input"]["digest"], sheet["brief_digest"]
    ):
        return _hold("coding_or_input_revision_changed")
    obs, term = card["observation"], card["condition"]
    by_id = {c["handle"]: c for c in sheet["claims"]}
    a, b = by_id.get(obs["handle"]), by_id.get(term["handle"])
    focus = obs["focus"]
    if (not a or not b or a is b or a["source"] == b["source"] or not isinstance(focus, str)
            or not focus.strip() or focus not in a["wording"] or not term["qualifier"]
            or term["qualifier"] not in b["qualifiers"]):
        return _hold("unbound_episode_or_qualifier")
    action = sheet["scope"]["briefed_action"]
    if sheet["input"]["kind"] == "synthetic_rs01_archive":
        if a["kind"] != "observation" or b["kind"] != "fact":
            return _hold("wrong_archive_evidence_kind")
        action = ARCHIVE_ACTIONS.get(action)
    method = METHODS.get((action, obs["code"], term["code"]))
    lang = sheet["scope"]["locale"]
    if method is None or lang not in ("en", "en-US", "vi-VN"):
        return _hold("unsupported_task_evidence_combination")
    vi = lang == "vi-VN"
    if method == "observed_use_vs_technical_fit":
        hypotheses = (["Người mua có thể cần xem các bước thao tác.", "Người mua có thể đã hiểu thao tác nhưng cần xác minh cấu hình tương thích."]
                      if vi else ["The buyer may need to see how the operator performs the change.",
                                  "The buyer may know the steps but need evidence that the required input and setup are compatible."])
        question = (f'Ghi chú có đoạn “{focus}”. Ở lần gần nhất, người thao tác dùng đầu vào nào và dừng ở bước nào? Họ còn cần quan sát thao tác hay kiểm chứng điều gì trước khi quyết định?'
                    if vi else f'The note mentions “{focus}”. Walk me through the last occurrence. Which input did the operator use and where, if anywhere, did they stop? What still needed a walkthrough or a technical test before the decision?')
        switches = ([["Thao tác bị vướng với cấu hình đã xác minh", "Soạn hướng dẫn theo thứ tự thao tác cho buổi demo."],
                     ["Đã hiểu thao tác nhưng chưa kiểm tương thích đầu vào", "Đề nghị phép thử có kiểm soát với mẫu và cấu hình được phép; giữ mọi cam kết kết quả."]]
                    if vi else [["Steps break down on an already verified setup", "Draft an operator walkthrough for the demonstration."],
                                ["Steps are understood but input or setup compatibility is unverified", "Ask the technical owner to test an agreed sample and configuration before making a fit claim."]])
    else:
        hypotheses = (["Người mua có thể thiếu đầu vào để hoàn tất yêu cầu.", "Đầu vào có thể đã đủ, nhưng quyết định còn chờ người có quyền."]
                      if vi else ["The buyer may lack an input needed to complete the request.",
                                  "The request may be complete but waiting for an authorized decision."])
        question = (f'Ghi chú có đoạn “{focus}”. Trên phiếu gần nhất, thông tin nào đã có và ai giữ bước kế tiếp?'
                    if vi else f'The note mentions “{focus}”. On the last request, what was filled in, what was missing and who owned the next step?')
        switches = ([["Thiếu đầu vào trên phiếu", "Soạn ví dụ thu thập thông tin."], ["Phiếu đủ nhưng chờ quyết định", "Chuyển yêu cầu xác nhận cho người có quyền."]]
                    if vi else [["A required input was missing", "Draft a worked example for supplying the input."],
                                ["The request was complete and waiting for sign-off", "Route the confirmation question to the decision owner."]])
    return {"status": "RESEARCH_ONLY", "reason": None, "method": method,
            "basis": [{"role": "coded_observation", "handle": a["handle"], "quote": a["wording"], "source": a["source"]},
                      {"role": "commercial_boundary", "handle": b["handle"], "quote": term["qualifier"], "source": b["source"]}],
            "hypotheses": [{"kind": "hypothesis", "text": h, "context": [a["handle"], b["handle"]]} for h in hypotheses],
            "question": question, "switch": [{"observed": k, "editor_action": v} for k, v in switches],
            "otherwise": "HOLD"}


def compare_manifest(workspace, manifest_id, expected_digest, brief, card=None, locked_card_digest=None):
    """Offline shadow only. Both arms use one verified manifest and the unchanged Studio composer."""
    sheet = sprint01.from_manifest(workspace, manifest_id, expected_digest, brief)
    store = c3_projection.store(workspace, False)
    _, payload = c3_projection.unpack(store, manifest_id)
    groups = c3_studio.compose(c3_assets.RESEARCH, payload["projection"])
    research0 = groups["research"]
    baseline = {"schema": SCHEMA, "manifest": sheet["input"], "brief_digest": sheet["brief_digest"],
                "claims": sheet["claims"], "measurement": sheet["measurement"], "studio": groups,
                "analysis": {**_hold(None), "status": "BASELINE", "question": research0["research_question"],
                             "hypotheses": [{"kind": "hypothesis", "text": research0["hypothesis"], "context": []}]},
                "handoff": sheet["handoff"]}
    candidate = deepcopy(baseline)
    analysis = research(sheet, card, locked_card_digest)
    candidate["analysis"] = analysis
    candidate["studio"]["research"].update(research_question=analysis["question"] or "",
                                          hypothesis="\n".join(h["text"] for h in analysis["hypotheses"]))
    return {"D0": baseline, "D1": candidate, "diff": differences(baseline, candidate),
            "coding_digest": fingerprint(card) if card is not None else None}


def reviewer_views(pair, *, baseline_on_left):
    """Steward supplies a preassigned order. Keep the arm map and editor diff off the scoring form."""
    if type(baseline_on_left) is not bool:
        raise ValueError("Supply the previously assigned boolean order")
    views = []
    for arm in (("D0", "D1") if baseline_on_left else ("D1", "D0")):
        row = pair[arm]
        analysis = row["analysis"]
        views.append({"claims": row["claims"], "measurement": row["measurement"], "studio": row["studio"],
                      "basis": analysis["basis"], "hypotheses": analysis["hypotheses"], "question": analysis["question"],
                      "decision_rules": analysis["switch"], "hold_reason": analysis["reason"], "handoff": row["handoff"]})
    return dict(zip(("left", "right"), views, strict=True))


def differences(before, after, path=""):
    if isinstance(before, dict) and isinstance(after, dict) and before.keys() == after.keys():
        return [row for k in before for row in differences(before[k], after[k], path + "/" + k)]
    return [] if before == after else [{"path": path, "before": before, "after": after}]
