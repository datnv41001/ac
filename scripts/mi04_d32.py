"""D3.2 shadow research. A custodian-owned reader supplies both fresh snapshots."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
import re
import unicodedata
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app import c3_actions, c3_assets, measurement_integrity
from scripts.wf03_strategy_decisions import POSITION

VERSION = "mi04-d32/1"
Text = Annotated[str, Field(min_length=1, pattern=r"\S")]
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Nonempty = Annotated[list[Text], Field(min_length=1)]
Predicate = Literal["missing_input", "awaiting_approval", "operation_step", "fit_test", "alternate_use", "compare_quotes", "variable_demand"]
Method = Literal[
    "input_vs_authority",
    "operation_vs_permission",
    "observed_use_vs_technical_fit",
    "use_case_vs_fit_test",
    "comparable_cost_vs_flexibility",
    "HOLD",
    "REVIEW_REQUIRED",
]
Relation = Literal["supports", "contradicts", "insufficient"]
PREMISES = {
    "input_vs_authority": ("missing_input", "awaiting_approval"),
    "operation_vs_permission": ("operation_step", "awaiting_approval"),
    "observed_use_vs_technical_fit": ("operation_step", "fit_test"),
    "use_case_vs_fit_test": ("alternate_use", "fit_test"),
    "comparable_cost_vs_flexibility": ("compare_quotes", "variable_demand"),
}
QUESTIONS = {
    "missing_input": "Trên phiếu gần nhất, trường bắt buộc nào còn trống và ai có dữ liệu để điền?",
    "awaiting_approval": "Ai có quyền duyệt bản này, và đã có xác nhận gắn với đúng revision chưa?",
    "operation_step": "Người dùng dừng tại bước nào? Xin ghi nhận bước trước và sau trên cùng lần thao tác.",
    "fit_test": "Xin tiêu chí thử, cấu hình, mẫu và trạng thái kiểm tra; ai có quyền xác nhận kết quả?",
    "alternate_use": "Mục đích sử dụng nào đã được người mua xác nhận và điều kiện kỹ thuật nào vẫn áp dụng?",
    "compare_quotes": "Hai báo giá đã cùng đơn vị bán, phạm vi, thuế, số lượng và điều kiện loại trừ chưa?",
    "variable_demand": "Xin lịch nhu cầu theo kỳ và người xác nhận trước khi so chi phí theo lượt.",
}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Scope(Strict):
    actor: Text
    tenant: Text
    client: Text
    brand: Text


class Source(Strict):
    handle: Text
    episode: Text | None
    text: Text
    qualifier: list[Text]
    lines: Nonempty
    claim_revision: Text
    source_revision: Text
    source_digest: Digest


class Snapshot(Strict):
    version: Literal["mi04-d32/1"]
    scope: Scope
    manifest: Text
    manifest_digest: Digest
    brief_digest: Digest
    buyer: Text
    objective: Text
    cta: Nonempty
    terms: Nonempty
    measurement: dict
    handoff: dict
    sources: Annotated[list[Source], Field(min_length=1)]

    @model_validator(mode="after")
    def check_authority(self):
        measure = self.measurement
        if measure.get("execution_authorized") is not False or self.handoff.get("execution_authorized") is not False:
            raise ValueError("internal only")
        if set(measure) != {"status", "contract", "execution_authorized"} or set(self.handoff) != {"status", "next_owner", "execution_authorized"}:
            raise ValueError("unrecognized authority fields")
        if self.handoff.get("status") != "internal_analysis_only" or not self.handoff.get("next_owner"):
            raise ValueError("owner")
        if measure.get("status") == "no_approved_primary":
            if "contract" not in measure or measure["contract"] is not None:
                raise ValueError("no primary")
        elif measure.get("status") == "approved_definition_only":
            required = {"id", "digest", "revision", "owner_role", "numerator", "denominator", "window", "aggregation"}
            if not isinstance(measure.get("contract"), dict) or not required <= measure["contract"].keys():
                raise ValueError("incomplete measurement")
            kpi = measure["contract"]
            definition = measurement_integrity.MeasurementDefinition.model_validate(
                {k: kpi.get(k) for k in measurement_integrity.MeasurementDefinition.model_fields}
            )
            bound = measurement_integrity.terms(definition.model_dump())
            if (
                kpi != bound | {k: kpi[k] for k in ("id", "digest", "revision")}
                or not re.fullmatch("[0-9a-f]{64}", str(kpi["digest"]))
                or type(kpi["revision"]) is not int
                or kpi["revision"] < 1
            ):
                raise ValueError("invalid bound KPI")
        else:
            raise ValueError("unknown authority")
        if len({s.handle for s in self.sources}) != len(self.sources):
            raise ValueError("ambiguous handle")
        # This research contract admits priced briefs with a complete signed offer.
        # Copy all lines of every included source; a projection cannot omit its tax or limits.
        priced = [s for s in self.sources if any(line.startswith("Giá tham khảo:") for line in s.lines)]
        selected = set(self.terms)
        if not priced or any(not set(s.lines) <= selected or not any(x.startswith("Đơn tối thiểu:") for x in s.lines) for s in priced):
            raise ValueError("incomplete offer")
        labels = c3_assets.lexicon("vi-VN")
        units = "|".join(map(re.escape, [*labels["units"].values(), "lượt"]))
        tax = "|".join(map(re.escape, labels["tax"].values()))
        qty = r"[1-9][0-9]*(?:[.,][0-9]+)*"
        for source in priced:
            prices = [x for x in source.lines if x.startswith("Giá tham khảo:")]
            minimum = [x for x in source.lines if x.startswith("Đơn tối thiểu:")]
            price = re.fullmatch(rf"Giá tham khảo: {qty} VND / {qty} ({units}), (?:{tax})\.", prices[0])
            if len(prices) != 1 or len(minimum) != 1 or not price or not re.fullmatch(rf"Đơn tối thiểu: {qty} {re.escape(price[1])}\.", minimum[0]):
                raise ValueError("unsupported commercial definition")
        available = {line for s in self.sources for line in s.lines}
        if not selected <= available or any(set(s.lines) & selected and not set(s.lines) <= selected for s in self.sources):
            raise ValueError("unbound terms")
        if any(not set(s.qualifier) <= set(s.lines) for s in self.sources):
            raise ValueError("unbound qualifier")
        return self


class Reference(Strict):
    span_id: Digest
    predicate: Predicate
    relation: Relation


class Proposal(Strict):
    method: Method
    citations: Annotated[list[Reference], Field(max_length=16)]


class Binding(Strict):
    scope: Scope
    manifest: Text
    manifest_digest: Digest
    brief_digest: Digest
    terms: Nonempty
    measurement: dict
    handoff: dict
    cta: Nonempty
    cta_display: Nonempty
    source_records: list[Source]


class Option(Strict):
    premise: Predicate
    evidence: list[Digest]
    editor_action: Text
    question: Text
    switch_if: Text


class Strategy(Strict):
    method: Method
    buyer: Text
    objective: Text
    positioning: Text
    scope_limit: Literal["individual_episodes_only"]
    options: list[Option]
    binding: Binding


class Recovery(Strict):
    type: Literal["EDITORIAL_RECOVERY"]
    origin: Literal["deterministic_recovery"]
    rejection_or_hold_reason: Text
    confirmed_facts: list[dict]
    unresolved_premises: list[Predicate]
    source_questions: list[str]
    clarification: Nonempty
    buyer: Text
    objective: Text
    binding: Binding
    next_owner: Text
    qa: Nonempty
    execution_authorized: Literal[False]


class Workpaper(Strict):
    version: Literal["mi04-d32/1"]
    origin: Literal["offline_shadow"]
    proposal_digest: Digest
    analysis: list[dict]
    structural_verdict: Literal["VALID", "INVALID"]
    semantic_verdict: Text
    status: Literal["REJECTED", "ACCEPTED_HOLD", "REVIEW_REQUIRED", "ACCEPTED_STRATEGY"]
    strategy: Strategy | None
    recovery: Recovery | None
    execution_authorized: Literal[False]


class AccessDenied(ValueError):
    """Do not disclose the invalidated snapshot on error."""


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class Ticket:
    # Internal object retained by the issuing service. Never reconstructed from proposal fields.
    digest: str


def current(reader):
    try:
        return Snapshot.model_validate(reader()).model_dump()
    except (ValidationError, PermissionError, KeyError):
        raise AccessDenied("snapshot unavailable") from None


def pinned_reader(load, scope, expected_digest):
    """Synthetic study read port. Scope and checksum originate outside the submitted proposal."""

    def read():
        snapshot = load()
        if not snapshot or snapshot.get("scope") != scope or fingerprint(snapshot) != expected_digest:
            raise AccessDenied("snapshot unavailable")
        return snapshot

    return read


def registry(snapshot):
    spans = []
    for s in snapshot["sources"]:
        for field, values in [("text", [s["text"]]), ("qualifier", s["qualifier"])]:
            for index, value in enumerate(values):
                # Whole field, Python Unicode code-point offsets. Preserve original normalization.
                span = {k: s[k] for k in ("handle", "source_revision", "claim_revision", "source_digest", "episode")}
                span.update(field=field, index=index, start=0, end=len(value), quote=value)
                span["qualifiers"] = list(s["qualifier"])
                span["id"] = fingerprint([VERSION, snapshot["scope"], snapshot["manifest_digest"], span])
                spans.append(span)
    return spans


def resolve(spans, handle, revision, quote):
    """Only exact whole text, optionally without its terminal period. Other spans need review."""
    matches = [
        s["id"]
        for s in spans
        if s["field"] == "text" and s["handle"] == handle and s["source_revision"] == revision and quote in (s["quote"], s["quote"].removesuffix("."))
    ]
    return matches[0] if len(matches) == 1 else None


def issue(reader):
    snapshot = current(reader)
    return Ticket(fingerprint(snapshot)), registry(snapshot)


# Deliberately closed sentence grammar. Match predicates only inside a complete buyer attribution.
# No arbitrary substring, product names, case IDs, prevalence or inferred permission.
SIGNALS = (
    ("missing_input", "supports", "missing_data", r"(?:chưa điền đủ thông tin|còn thiếu dữ liệu bắt buộc)"),
    ("missing_input", "contradicts", "complete_data", r"(?:đã điền đủ thông tin|đã bổ sung đủ dữ liệu)"),
    ("awaiting_approval", "supports", "awaiting_authority", r"(?:đang chờ phê duyệt|chưa nhận được xác nhận của người duyệt)"),
    ("awaiting_approval", "contradicts", "approved", r"(?:đã nhận được phê duyệt|đã được cấp quyền)"),
    ("fit_test", "supports", "requested_test", r"(?:yêu cầu thử mẫu|muốn kiểm tra trên mẫu thực tế)"),
    ("fit_test", "contradicts", "completed_test", r"(?:đã hoàn tất thử mẫu|đã kiểm tra xong cấu hình)"),
    ("operation_step", "supports", "observed_difficulty", r"(?:gặp khó ở bước nhập liệu|dừng ở bước xác nhận biểu mẫu)"),
    ("alternate_use", "supports", "stated_use", r"(?:chỉ cần dùng tạm thời|xác nhận mục đích dùng tạm)"),
    ("compare_quotes", "supports", "requested_comparison", r"(?:muốn đối chiếu hai báo giá|yêu cầu so sánh báo giá cùng phạm vi)"),
    ("variable_demand", "supports", "reported_variation", r"(?:ghi nhận nhu cầu thay đổi theo quý|báo nhu cầu biến động theo mùa)"),
)


def analyze(span):
    result = dict(
        span_id=span["id"],
        handle=span["handle"],
        source_digest=span["source_digest"],
        episode=span["episode"],
        quote=span["quote"],
        predicate=None,
        relation="insufficient",
        kind="unknown",
        evidence_state="pending_review",
    )
    text = unicodedata.normalize("NFC", span["quote"]).casefold().removesuffix(".")
    if span["field"] == "qualifier":
        return dict(result, kind="binding_constraint", evidence_state="qualified_text")
    if text.startswith(("nhà cung cấp ", "giá tham khảo:", "đơn tối thiểu:")):
        return dict(result, kind="supplier_statement", evidence_state="supplier_attribution")
    if text.startswith(("nếu ", "giả sử ", "có thể ")):
        return dict(result, kind="hypothesis", evidence_state="hypothetical")
    buyer = re.fullmatch(r"(?:người mua|khách hàng|người lập phiếu) (.+)", text)
    if buyer:
        result.update(kind="buyer_episode")
        # Unknown qualifications may limit or negate the entire observation.
        if span["qualifiers"]:
            return result
        for predicate, relation, state, pattern in SIGNALS:
            if re.fullmatch(pattern, buyer[1]):
                return dict(result, predicate=predicate, relation=relation, evidence_state=state)
    return result


def binding(s):
    display = []
    for text in s["cta"]:
        # The frozen display concatenated a localized label and its longer instruction.
        # Keep the signed CTA intact, divide only at the exact archived label boundary.
        label, sep, tail = text.partition(" Gửi ")
        labels = {v["vi"] for v in c3_actions.ACTIONS.values()} | {c3_actions.action_label("appointment", "vi-VN", "khảo sát")}
        if sep and label in labels:
            display.extend([label, "Gửi " + tail])
        else:
            display.append(text)
    return {
        **{k: deepcopy(s[k]) for k in ("scope", "manifest", "manifest_digest", "brief_digest", "terms", "measurement", "handoff", "cta")},
        "cta_display": list(dict.fromkeys(display)),
        "source_records": deepcopy(s["sources"]),
    }


def adjudicate(q, analysis):
    by_id = {x["span_id"]: x for x in analysis}
    cited = []
    for ref in q.citations:
        row = by_id.get(ref.span_id)
        if row is None:
            return "unbound_span"
        if row["kind"] != "buyer_episode" or (row["predicate"], row["relation"]) != (ref.predicate, ref.relation):
            return "unsupported_relation"
        cited.append(row)
    if q.method in ("HOLD", "REVIEW_REQUIRED"):
        return None
    needed = PREMISES[q.method]
    if any(x["relation"] == "contradicts" and x["predicate"] in needed for x in analysis):
        return "counterevidence_requires_review"
    if any(x["evidence_state"] == "pending_review" for x in analysis):
        return "unresolved_source"
    support = [x for x in cited if x["relation"] == "supports"]
    # Every reference must describe this decision. Different spans alone do not establish distinct episodes.
    if any(x["predicate"] not in needed for x in cited):
        return "unrelated_premise"
    pairs = [(a, b) for a in support for b in support if (a["predicate"], b["predicate"]) == needed]
    if not any(
        a["episode"] and b["episode"] and a["episode"] != b["episode"] and a["handle"] != b["handle"] and a["source_digest"] != b["source_digest"]
        for a, b in pairs
    ):
        return "distinct_support_required"
    return None


def recovery(s, analysis, reason, method):
    disputed = list(PREMISES.get(method, ()))
    if not disputed:
        disputed = list(dict.fromkeys(x["predicate"] for x in analysis if x["predicate"]))
    questions = [QUESTIONS[p] for p in disputed]
    if not questions:
        questions = ["Trên phiếu gần nhất người mua đã làm gì, đang hỏi điều gì, và ai có thể xác nhận nguyên văn?"]
    pending = [x["handle"] for x in analysis if x["evidence_state"] == "pending_review"]
    if pending:
        questions.append(
            f"Đối chiếu {', '.join(pending)} với mục tiêu «{s['objective']}». Ghi riêng điều đã quan sát, câu hỏi của người mua và kết quả còn phải xác minh."
        )
    return dict(
        type="EDITORIAL_RECOVERY",
        origin="deterministic_recovery",
        rejection_or_hold_reason=reason,
        confirmed_facts=[
            dict(handle=src["handle"], source_revision=src["source_revision"], source_digest=src["source_digest"], approved_lines=src["lines"])
            for src in s["sources"]
            if set(src["lines"]) <= set(s["terms"])
        ],
        unresolved_premises=disputed,
        source_questions=pending,
        clarification=questions,
        buyer=s["buyer"],
        objective=s["objective"],
        binding=binding(s),
        next_owner=s["handoff"]["next_owner"],
        qa=["Đối chiếu đúng nguồn và revision cho từng tiền đề.", "Ghi người xác nhận và phần còn thiếu; giữ mọi giới hạn giá, số lượng và quyền."],
        execution_authorized=False,
    )


def source_proposal(spans):
    return choose_from_analysis([analyze(span) for span in spans])


def choose_from_analysis(analysis):
    candidates = []
    for method, premises in PREMISES.items():
        citations = [
            dict(span_id=x["span_id"], predicate=x["predicate"], relation=x["relation"])
            for x in analysis
            if x["relation"] == "supports" and x["predicate"] in premises
        ]
        proposal = Proposal(method=method, citations=citations)
        if adjudicate(proposal, analysis) is None:
            candidates.append(proposal.model_dump())
    if len(candidates) == 1:
        return candidates[0]
    uncertain = len(candidates) > 1 or any(x["evidence_state"] == "pending_review" for x in analysis)
    return dict(method="REVIEW_REQUIRED" if uncertain else "HOLD", citations=[])


def receive(reader, ticket, proposal):
    s = current(reader)
    if fingerprint(s) != ticket.digest:
        raise AccessDenied("snapshot unavailable")
    analysis = [analyze(span) for span in registry(s)]
    result = dict(
        version=VERSION,
        origin="offline_shadow",
        proposal_digest=fingerprint(proposal),
        analysis=analysis,
        structural_verdict="VALID",
        semantic_verdict="NOT_EVALUATED",
        status="REJECTED",
        strategy=None,
        recovery=None,
        execution_authorized=False,
    )
    try:
        q = Proposal.model_validate(proposal)
    except ValidationError:
        result.update(structural_verdict="INVALID", recovery=recovery(s, analysis, "invalid_contract", None))
        return result
    reason = adjudicate(q, analysis)
    if reason is None and q.method in PREMISES and choose_from_analysis(analysis)["method"] != q.method:
        reason = "competing_methods"
    if reason or q.method in ("HOLD", "REVIEW_REQUIRED"):
        status = "REJECTED" if reason else ("ACCEPTED_HOLD" if q.method == "HOLD" else "REVIEW_REQUIRED")
        result.update(status=status, semantic_verdict=reason or "explicit_abstention", recovery=recovery(s, analysis, reason or q.method, q.method))
        return result
    tasks = {
        "missing_input": "Soạn phiếu bổ sung có tên trường, nguồn dữ liệu và người điền.",
        "awaiting_approval": "Soạn bước xin xác nhận có revision, vai trò người duyệt và trạng thái phản hồi.",
        "fit_test": "Soạn phiếu thử để trống kết quả, ghi cấu hình, tiêu chí và người xác nhận.",
        "alternate_use": "Lập hai cột mục đích sử dụng và điều kiện kỹ thuật cần giữ cho từng mục đích.",
        "operation_step": "Soạn hướng dẫn tại bước dừng; xin QA kiểm tra bằng một phiếu đã quan sát.",
        "compare_quotes": "Lập bảng cùng đơn vị bán, kỳ, thuế, số lượng và loại trừ trước khi so chi phí.",
        "variable_demand": "Lập lịch nhu cầu theo kỳ và xin người mua xác nhận trước khi tính chi phí.",
    }
    options = [
        dict(
            premise=p,
            evidence=[ref.span_id for ref in q.citations if ref.predicate == p and ref.relation == "supports"],
            question=QUESTIONS[p],
            editor_action=tasks[p],
            switch_if="Chọn nhánh có bằng chứng ở phiếu tiếp theo; dừng nếu hai nguồn mâu thuẫn.",
        )
        for p in PREMISES[q.method]
    ]
    result.update(
        status="ACCEPTED_STRATEGY",
        semantic_verdict="distinct_premises_supported",
        strategy=dict(
            method=q.method,
            buyer=s["buyer"],
            objective=s["objective"],
            positioning=POSITION[q.method],
            scope_limit="individual_episodes_only",
            options=options,
            binding=binding(s),
        ),
    )
    return result
