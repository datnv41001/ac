"""Conservative Vietnamese evidence predicates for the D3 research experiment.

Relations describe one recorded episode, never prevalence in a market. Statements
outside this small grammar remain insufficient, even if an adapter proposes them.
"""

import re

from scripts.wf03_strategy_decisions import POSITION

# A method needs two distinct observations of its buying constraints. Supplier
# terms constrain every action but cannot establish why a buyer made a choice.
METHODS = {
    "input_vs_authority": ("missing_input", "awaiting_approval"),
    "operation_vs_permission": ("operation_step", "awaiting_approval"),
    "observed_use_vs_technical_fit": ("operation_step", "fit_test"),
    "use_case_vs_fit_test": ("fit_test", "alternate_use"),
    "comparable_cost_vs_flexibility": ("compare_quotes", "variable_demand"),
}
LABEL = {
    "missing_input": "thiếu dữ liệu để hoàn tất yêu cầu",
    "awaiting_approval": "đã chuẩn bị đầu vào nhưng còn chờ người có quyền xác nhận",
    "operation_step": "cần hướng dẫn tại bước thao tác",
    "fit_test": "cần kiểm tra trên đầu vào hoặc cấu hình thực dùng",
    "alternate_use": "có mục đích sử dụng khác cần làm rõ",
    "compare_quotes": "muốn so các báo giá trên cùng phạm vi",
    "variable_demand": "cần linh hoạt vì nhu cầu thay đổi theo kỳ",
}
ACTION = {
    "missing_input": "Soạn phiếu thu thập dữ liệu; đánh dấu trường chưa có và người có thể cung cấp.",
    "awaiting_approval": "Chuyển phiếu đã điền cho người xác nhận, ghi revision và để trạng thái chờ duyệt.",
    "operation_step": "Soạn walkthrough cho bước dừng trên phiên bản được phép; hỏi người thao tác thử lại bước nào.",
    "fit_test": "Soạn phiếu thử, ghi mẫu, cấu hình, người kiểm và để trống kết quả.",
    "alternate_use": "Tách yêu cầu theo mục đích; giữ mọi điều kiện thử đến khi có nguồn kỹ thuật mới được duyệt.",
    "compare_quotes": "Chuẩn hóa phạm vi, số lượng, kỳ, đơn vị và loại trừ; xin hai báo giá trước khi so tổng chi phí.",
    "variable_demand": "Xin hai báo giá trên cùng phạm vi theo từng kịch bản tần suất, ghi điều kiện đổi và hủy.",
}
# Closed linguistic baseline, independent of product, fixture, method annotations and Gold.
EPISODE = re.compile(r"^(?:một (?:phiếu|đề nghị|ghi chú|yêu cầu|người)|(?:\w+ trong \w+|\d+/\d+) (?:phiếu|đề nghị|ghi chú|rfq|yêu cầu))\b", re.I)
SUPPLIER = re.compile(r"^(?:(?:phiếu (?:hỏi giá|khảo sát)|(?:buổi )?demo) (?:nhận|ghi)|đơn giá tham khảo|[A-Z]{3} [0-9]+ / )", re.I)
SUPPORT = {
    "missing_input": r"\b(?:bỏ trống|chưa có (?:đầu mối|thông tin|số liệu|mã)|thiếu (?:dữ liệu|thông tin|trường))\b",
    "awaiting_approval": r"\b(?:chờ (?:quản lý xác nhận|duyệt|ký|xác nhận)|chưa duyệt quyền)\b",
    "operation_step": r"\b(?:gặp vướng khi|vướng khi|dừng ở bước|hỏi (?:về )?(?:quy trình|trình tự)|sau khi xem lại (?:thứ tự|trình tự))\b",
    "fit_test": r"\b(?:muốn (?:kiểm|thử|biết khả năng)|yêu cầu (?:kiểm tra|thử mẫu)|cần kiểm (?:tra|chứng))\b",
    "alternate_use": r"\b(?:chỉ quan tâm|chỉ cần .{1,45}tạm thời|chỉ dùng .{1,35}trong lúc)\b",
    "compare_quotes": r"\b(?:so giá|so sánh (?:hai )?báo giá|đối chiếu hai báo giá)\b",
    "variable_demand": r"\b(?:tần suất|số lượt|nhu cầu).{1,35}(?:thay đổi|biến động) theo (?:kỳ|mùa|quý)\b",
}
AGAINST = {
    "awaiting_approval": r"(?:trên (?:cùng )?bản (?:quy tắc )?đã duyệt|đã duyệt quyền)",
    "missing_input": r"(?:đã ghi đủ|đã điền đủ|đủ dữ liệu)",
    "fit_test": r"(?:đã có kết nối được kiểm|cấu hình đã được kiểm)",
    "compare_quotes": r"(?:không muốn so giá|từ chối so sánh báo giá)",
}
UNCERTAIN = re.compile(r"\b(?:không|chẳng|chưa biết|chưa rõ|liệu|giả sử|có thể|chưa ghi|chưa xác minh)\b", re.I)


def relations(claims):
    """Exact sentence and revision are retained even when no predicate is licensed."""
    edges = []
    for claim in claims:
        if not EPISODE.search(claim["wording"]):
            continue
        if re.search(r"\b(?:giả sử|nếu|giả thiết|không chắc|liệu có|có thể)\b", claim["wording"], re.I):
            continue
        for clause in re.split(r"[.;!?]|,\s+|\s+nhưng\s+", claim["wording"]):
            clause = clause.strip()
            if not clause:
                continue
            for predicate in LABEL:
                negative = AGAINST.get(predicate)
                if negative and re.search(negative, clause, re.I) and not UNCERTAIN.search(re.split(negative, clause, maxsplit=1, flags=re.I)[0]):
                    edges.append(edge(claim, clause, predicate, "contradicts"))
                match = re.search(SUPPORT[predicate], clause, re.I)
                if match and not UNCERTAIN.search(clause[: match.start()]):
                    edges.append(edge(claim, clause, predicate, "supports"))
    return edges


def edge(claim, clause, predicate, relation):
    return dict(handle=claim["handle"], revision=claim["source"]["source_revision"], quote=clause, predicate=predicate, relation=relation)


def decide(edges):
    possible = []
    for method, (left, right) in METHODS.items():
        handles = [{e["handle"] for e in edges if e["predicate"] == pred and e["relation"] == "supports"} for pred in (left, right)]
        if all(handles) and len(set.union(*handles)) >= 2:
            possible.append(method)
    conflicts = {(e["handle"], e["predicate"]) for e in edges if e["relation"] == "supports"} & {
        (e["handle"], e["predicate"]) for e in edges if e["relation"] == "contradicts"
    }
    if conflicts:
        return None, "conflicting_evidence"
    if len(possible) != 1:
        return None, "ambiguous_methods" if possible else "insufficient_evidence"
    return possible[0], "two_grounded_constraints"


def editorial(sheet, edges, method, reason, cta):
    scope = sheet["scope"]
    observations, facts, unclassified = [], [], []
    for claim in sheet["claims"]:
        if EPISODE.search(claim["wording"]):
            bucket, kind = observations, "observation"
        elif SUPPLIER.search(claim["wording"]):
            bucket, kind = facts, "fact"
        else:
            bucket, kind = unclassified, "unclassified"
        bucket.append({**claim, "projection_kind": claim["kind"], "kind": kind})
    unknown = "Cần đối chiếu phiếu gần nhất, bước người mua dừng, đầu vào đã có và người xác nhận. Chưa biết nguyên nhân ở các phiếu khác."
    exclusions = [line for c in facts + unclassified for line in c["complete_lines"]]
    selected = METHODS.get(method, ())
    hypotheses = [
        dict(kind="hypothesis", text=f"Người mua có thể {LABEL[p]}.", predicate=p, evidence=[e for e in edges if e["predicate"] == p]) for p in selected
    ]
    options = []
    for p in selected:
        sources = [e for e in edges if e["predicate"] == p and e["relation"] == "supports"]
        options.append(
            dict(
                when=f"Phiếu đã đối chiếu cho thấy người mua {LABEL[p]}.", evidence=sources, editor_action=ACTION[p], buyer_action=cta, binding_terms=exclusions
            )
        )
    return dict(
        buyer_problem={"buyer": scope["audience"], "objective": scope["objective"], "observed_obstacles": [e for e in edges if e["relation"] == "supports"]},
        facts=facts,
        observations=observations,
        unclassified_sources=unclassified,
        hypotheses=hypotheses,
        evidence_relations=edges,
        counter_evidence=[e for e in edges if e["relation"] == "contradicts"],
        unknown=unknown,
        evidence_needed=[unknown, "Xác minh phạm vi với chủ nguồn trước khi chốt thông điệp."],
        rule=reason,
        method=method,
        decision="CONDITIONAL_EDITOR_DRAFT" if method else "HOLD",
        strategy={
            "positioning": POSITION[method] if method else "Chờ chứng cứ phân biệt trước khi chọn định vị.",
            "options": options,
            "cta": cta,
            "terms": exclusions,
            "next_owner": sheet["handoff"]["next_owner"],
        },
        measurement=sheet["measurement"],
        handoff=sheet["handoff"],
    )
