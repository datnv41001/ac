"""Offline D3.2.1 shadow adapter. No runtime registration or external effects."""

from copy import deepcopy
from itertools import product
import re
from typing import Literal
from pydantic import ValidationError

from scripts import mi04_d32 as base
from scripts.mi04_d321_clauses import analyze, fragment

VERSION = "mi04-d321/1"
resolve_fragment = fragment

# Suggested documents identify a request for evidence, never an authority grant.
DOCUMENTS = {
    "missing_input": ("phiếu yêu cầu", "giá trị trường bỏ trống", "bổ sung giá trị và revision của phiếu"),
    "awaiting_approval": ("phiếu phê duyệt", "trạng thái ký, vai trò người ký và thời điểm", "xác nhận quyết định của người có thẩm quyền"),
    "fit_test": ("biên bản thử mẫu", "cấu hình, điều kiện thử và kết quả", "xác minh kết quả trên đúng cấu hình"),
    "operation_step": ("phiếu quan sát thao tác", "bước trước và ngay sau điểm dừng", "tái đối chiếu thao tác trên đúng hồ sơ"),
    "alternate_use": ("brief sử dụng", "mục đích, thời hạn và giới hạn kỹ thuật", "xác nhận mục đích trong giới hạn kỹ thuật"),
    "compare_quotes": ("bảng đối chiếu hai báo giá", "đơn vị, phạm vi, thuế và loại trừ", "đưa hai báo giá về cùng phạm vi"),
    "variable_demand": ("lịch nhu cầu", "kỳ, khối lượng và điều kiện đổi lịch", "đối chiếu với người sở hữu lịch"),
}


class Edge(base.Strict):
    span_id: base.Digest
    sentence_id: base.Digest
    clause_id: base.Digest
    handle: str
    source_revision: str
    source_digest: base.Digest
    episode: str | None
    start: int
    end: int
    quote: str
    subject: str | None
    evidence_scope: str
    action: str
    object: str
    predicate: base.Predicate | None
    relation: base.Relation
    state: str
    polarity: str
    time: str | None


class EvidenceTask(base.Strict):
    evidence_status: Literal["missing", "verify", "disputed"]
    document: str
    missing_field: str
    sources: list[dict]
    verifier: str
    resume_when: str


class Recovery(base.Recovery):
    tasks: list[EvidenceTask]


class Result(base.Strict):
    version: Literal["mi04-d321/1"]
    origin: Literal["offline_shadow"]
    proposal_origin: Literal["source_only", "supplied"]
    proposal: dict
    proposal_digest: base.Digest
    structural_verdict: Literal["VALID", "INVALID"]
    semantic_verdict: str
    status: Literal["REJECTED", "ACCEPTED_HOLD", "REVIEW_REQUIRED", "ACCEPTED_STRATEGY"]
    analysis: list[Edge]
    method_reviews: dict[str, dict]
    binding: base.Binding
    strategy: base.Strategy | None
    recovery: Recovery | None
    execution_authorized: Literal[False]


def distinct(a, b):
    return all(a[k] and b[k] and a[k] != b[k] for k in ("episode", "handle", "source_digest"))


def review_method(method, graph, cited=None):
    needs = base.PREMISES[method]
    supports = [e for e in graph if e["relation"] == "supports" and e["predicate"] in needs]
    if cited is not None:
        supports = [e for e in supports if (e["clause_id"], e["predicate"], e["relation"]) in cited]
    pairs = [(a, b) for a, b in product(supports, repeat=2) if (a["predicate"], b["predicate"]) == needs and distinct(a, b)]
    contradictions = [e for e in graph if e["predicate"] in needs and e["relation"] == "contradicts"]
    unknown = [e for e in graph if e["relation"] == "insufficient" and e["evidence_scope"] in {"individual", "unresolved", "qualified_observation", "indirect"}]

    # A recorded completion in a different named episode can coexist with an unmet
    # need. Do not assume this distinction when identities or boundaries are unknown.
    # Only a completion explicitly attached to the *other* supporting document
    # can be scoped away. A new episode ID alone cannot resolve a contradiction.
    def conflicts(counter, pair):
        witness, other = pair if pair[0]["predicate"] == counter["predicate"] else pair[::-1]
        separate_record = counter["episode"] == other["episode"] != witness["episode"] and counter["handle"] == other["handle"]
        return not (separate_record and counter["predicate"] == "missing_input" and counter["evidence_scope"] == "individual")

    viable = [pair for pair in pairs if not any(conflicts(c, pair) for c in contradictions)]
    if unknown:
        reason = "unresolved_source"
    elif contradictions and not viable:
        reason = "counterevidence_requires_review"
    elif not pairs:
        reason = "distinct_support_required"
    else:
        reason = "supported"
    witness = viable[0] if viable and reason == "supported" else ()
    return dict(
        reason=reason,
        premises=list(needs),
        witness=[e["clause_id"] for e in witness],
        missing=[p for p in needs if not any(e["predicate"] == p for e in supports)],
        counterevidence=[e["clause_id"] for e in contradictions],
        unresolved=[e["clause_id"] for e in unknown],
    )


def citation(e):
    return dict(span_id=e["clause_id"], predicate=e["predicate"], relation=e["relation"])


def source_choice(methods, graph):
    choices = [m for m, review in methods.items() if review["reason"] == "supported"]
    if len(choices) == 1:
        method = choices[0]
        ids = methods[method]["witness"]
        return dict(
            method=method,
            citations=[citation(e) for e in graph if e["clause_id"] in ids and e["predicate"] in base.PREMISES[method] and e["relation"] == "supports"],
        ), choices
    return dict(method="REVIEW_REQUIRED", citations=[]), choices


def validate_refs(q, graph):
    used = set()
    for ref in q.citations:
        bound = [e for e in graph if ref.span_id in (e["span_id"], e["sentence_id"], e["clause_id"])]
        if not bound:
            return "unbound_span", used
        matches = [e for e in bound if e["predicate"] == ref.predicate and e["relation"] == ref.relation and e["evidence_scope"] == "individual"]
        if len(matches) != 1:
            return "unsupported_relation", used
        if q.method in base.PREMISES and ref.predicate not in base.PREMISES[q.method]:
            return "unrelated_premise", used
        used.add((matches[0]["clause_id"], ref.predicate, ref.relation))
    return None, used


def recovery(s, graph, reason, method, reviews):
    focus = [e for e in graph if e["evidence_scope"] not in {"supplier", "binding_constraint"}]
    predicates = list(base.PREMISES.get(method, ()))
    if not predicates:
        predicates = list(dict.fromkeys(e["predicate"] for e in focus if e["predicate"]))
        # One observed premise can lead to several competing actions. Request the
        # distinguishing evidence as alternatives, without attributing it to the buyer.
        for pair in base.PREMISES.values():
            if any(p in {e["predicate"] for e in focus} for p in pair):
                predicates.extend(p for p in pair if p not in predicates)
    tasks = []

    def task(rows, doc, field, transition, evidence_status="verify"):
        sources = [dict(handle=e["handle"], revision=e["source_revision"], clause_id=e["clause_id"], episode=e["episode"], quote=e["quote"]) for e in rows]
        verifier = f"{s['handoff']['next_owner']} xác minh vai trò sở hữu chứng từ trước khi xin xác nhận."
        for e in rows if evidence_status != "missing" else []:
            owner = re.search(r"(?:chờ|đợi)\s+(.{2,35}?)\s+(?:ký|duyệt|phê duyệt|xác nhận|chấp thuận|cấp quyền)\b", e["quote"], re.I)
            if owner:
                verifier = f"Đối chiếu vai trò «{owner[1]}» tại {e['handle']} với người sở hữu chứng từ."
                break
        return dict(
            evidence_status=evidence_status,
            document=doc,
            missing_field=field,
            sources=sources,
            verifier=verifier,
            resume_when=transition,
        )

    if reason in {"unbound_span", "unsupported_relation", "unrelated_premise", "invalid_contract"}:
        field = {
            "unbound_span": "địa chỉ span, revision và phạm vi tại từng trích dẫn",
            "unsupported_relation": "mệnh đề, chiều supports/contradicts và nguyên văn của mỗi trích dẫn",
            "unrelated_premise": "tiền đề của phương pháp đang đề xuất tại mỗi địa chỉ",
            "invalid_contract": "method, predicate, relation và cấu trúc citations trong proposal gốc",
        }[reason]
        tasks.append(
            task(
                focus,
                "phiếu đối chiếu proposal với registry của manifest",
                field,
                "QA đối chiếu bản gốc rồi lập proposal có revision riêng nếu đủ căn cứ. Giữ nguyên bản bị từ chối.",
                "disputed",
            )
        )
    if reason == "distinct_support_required" and any(r["missing"] == [] for r in reviews.values()):
        tasks.append(
            task(
                focus,
                "nhật ký tiếp nhận theo lần quan sát",
                "episode, nguồn gốc độc lập và revision của mỗi tiền đề",
                "Phân biệt hai lần quan sát bằng hai hồ sơ gốc. Bản sao cùng sự kiện chỉ tính một lần.",
                "missing",
            )
        )
    for p in predicates:
        rows = [e for e in focus if e["predicate"] == p]
        doc, field, transition = DOCUMENTS[p]
        detail = "; ".join(dict.fromkeys(e["object"] for e in rows if e["object"]))
        tasks.append(
            task(
                rows or focus[:1],
                doc,
                field + (" — " + detail if detail else ""),
                f"Chỉ xét lại {p} sau khi {transition} tại đúng episode và revision.",
                "missing" if not rows else "disputed" if any(e["relation"] == "contradicts" for e in rows) else "verify",
            )
        )
    unresolved = set(eid for r in reviews.values() for eid in r["unresolved"])
    for e in focus:
        if e["clause_id"] in unresolved or (not tasks and not predicates):
            tasks.append(
                task(
                    [e],
                    "ghi nhận gốc tại " + e["handle"],
                    "chủ thể, trạng thái và thời điểm của «" + e["quote"] + "»",
                    "Đối chiếu ghi nhận trực tiếp với người lập hồ sơ và tách các episode trước khi chọn phương pháp.",
                )
            )
    if not tasks:
        tasks.append(task([], "brief và phiếu quan sát", s["objective"], "Có ghi nhận người mua còn quyền, đúng revision và một đầu mối xác nhận."))
    return dict(
        type="EDITORIAL_RECOVERY",
        origin="deterministic_recovery",
        rejection_or_hold_reason=reason,
        confirmed_facts=[
            {"handle": e["handle"], "source_revision": e["source_revision"], "approved_lines": e["lines"]}
            for e in s["sources"]
            if set(e["lines"]) <= set(s["terms"])
        ],
        unresolved_premises=[p for p in predicates if not any(e["predicate"] == p and e["relation"] == "supports" for e in focus)],
        source_questions=list(dict.fromkeys(e["handle"] for e in focus)),
        clarification=[t["missing_field"] for t in tasks],
        buyer=s["buyer"],
        objective=s["objective"],
        binding=base.binding(s),
        next_owner=s["handoff"]["next_owner"],
        qa=["Giữ điều kiện thương mại, qualifier và CTA gốc.", "Kiểm quyền và revision trước khi bàn giao."],
        execution_authorized=False,
        tasks=tasks,
    )


def receive(reader, ticket, supplied=None):
    s = base.current(reader)
    if base.fingerprint(s) != ticket.digest:
        raise base.AccessDenied("snapshot unavailable")
    graph = [edge for parent in base.registry(s) for edge in analyze(parent)]
    reviews = {method: review_method(method, graph) for method in base.PREMISES}
    auto, choices = source_choice(reviews, graph)
    proposal = deepcopy(auto if supplied is None else supplied)
    status, structural, reason = "REJECTED", "VALID", None
    strategy = None
    method = None
    try:
        q = base.Proposal.model_validate(proposal)
    except ValidationError:
        structural, reason = "INVALID", "invalid_contract"
    else:
        method = q.method
        reason, used = validate_refs(q, graph)
        if not reason and method in base.PREMISES:
            check = review_method(method, graph, used)
            reason = check["reason"]
            if reason == "supported" and choices != [method]:
                reason = "competing_methods"
            if reason == "supported":
                status = "ACCEPTED_STRATEGY"
                options = []
                for predicate in base.PREMISES[method]:
                    doc, field, transition = DOCUMENTS[predicate]
                    hits = [e for e in graph if e["predicate"] == predicate and e["clause_id"] in check["witness"]]
                    options.append(
                        dict(
                            premise=predicate,
                            evidence=[e["clause_id"] for e in hits],
                            question=base.QUESTIONS[predicate],
                            editor_action=f"Lập {doc} từ {hits[0]['handle']} ({hits[0]['source_revision']}) cho trường {field}.",
                            switch_if=f"Chỉ chuyển nhánh sau khi {transition}; khi trái chứng cứ, giao QA đối chiếu.",
                        )
                    )
                strategy = dict(
                    method=method,
                    buyer=s["buyer"],
                    objective=s["objective"],
                    positioning=base.POSITION[method],
                    scope_limit="individual_episodes_only",
                    options=options,
                    binding=base.binding(s),
                )
        elif not reason:
            status = "ACCEPTED_HOLD" if method == "HOLD" else "REVIEW_REQUIRED"
            reason = (
                "explicit_abstention"
                if supplied is not None
                else (
                    "competing_methods"
                    if len(choices) > 1
                    else "unresolved_source"
                    if any(r["unresolved"] for r in reviews.values())
                    else "counterevidence_requires_review"
                    if any(r["counterevidence"] for r in reviews.values())
                    else "distinct_support_required"
                )
            )
    return Result.model_validate(
        dict(
            version=VERSION,
            origin="offline_shadow",
            proposal=proposal,
            proposal_origin="supplied" if supplied is not None else "source_only",
            proposal_digest=base.fingerprint(proposal),
            structural_verdict=structural,
            semantic_verdict=reason,
            status=status,
            analysis=graph,
            method_reviews=reviews,
            binding=base.binding(s),
            strategy=strategy,
            recovery=None if strategy else recovery(s, graph, reason, method, reviews),
            execution_authorized=False,
        )
    ).model_dump()
