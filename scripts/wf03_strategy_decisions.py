"""Opt-in Vietnamese synthetic editor comparison. No dispatch, release or model call."""

from copy import deepcopy

from app import c3_projection, c3_strategy_handoff, measurement_integrity
from scripts import wf03_shadow as frozen


# Each pair describes a competing buying constraint, its observable test and the
# specific editorial treatment. Evidence selects a route; frequency is not proof.
ROUTES = {
    "input_vs_authority": (
        ("Phiếu gần nhất thiếu đầu vào bắt buộc.", "Soạn mẫu phiếu có ví dụ cho từng trường cần gửi."),
        ("Đầu vào đã đủ nhưng còn chờ xác nhận.", "Soạn bước chuyển bản đã điền cho người xác nhận trước khi gửi."),
    ),
    "observed_use_vs_technical_fit": (
        ("Người thao tác dừng ở một bước trên cấu hình đã kiểm.", "Viết kịch bản demo từng bước, tập trung đúng điểm dừng."),
        ("Người mua làm được thao tác nhưng cấu hình chưa được kiểm.", "Soạn phiếu thử ghi đầu vào, cấu hình và tiêu chí quan sát."),
    ),
    "use_case_vs_fit_test": (
        ("Quyết định mua phụ thuộc kết quả thử trên mẫu của người mua.", "Thêm mục xin mẫu và tiêu chí kiểm vào RFQ. Để kết quả thử trống."),
        ("Người mua xác nhận mục đích sử dụng khác và không cần phép thử đó.", "Lập RFQ theo mục đích và điều kiện sử dụng đã xác nhận."),
    ),
    "comparable_cost_vs_flexibility": (
        ("Phạm vi và tần suất ổn định trong kỳ so sánh.", "Soạn bảng xin hai báo giá cùng phạm vi, đơn vị và kỳ. Chờ báo giá trước khi tính tổng."),
        ("Tần suất thay đổi theo kỳ hoặc phạm vi giữa hai báo giá khác nhau.", "Xin báo giá theo lần và lịch nhu cầu theo kỳ, đánh dấu hạng mục loại trừ."),
    ),
    "operation_vs_permission": (
        ("Người thao tác được phép nhưng chưa hoàn thành thao tác.", "Soạn một lượt hướng dẫn trên cấu hình và phạm vi đã duyệt."),
        ("Người thao tác biết cách làm nhưng còn chờ phê duyệt.", "Soạn phiếu xin xác nhận thay đổi kèm phiên bản và người quyết định."),
    ),
}
EXTENSIONS = {
    ("rfq", "test_condition", "technical_check"): "use_case_vs_fit_test",
    ("rfq", "price_comparison", "scope_limit"): "comparable_cost_vs_flexibility",
    ("appointment", "operation_change", "decision_owner"): "operation_vs_permission",
}
POSITION = {
    "input_vs_authority": "Giúp người lập phiếu biết phần nào có thể chuẩn bị ngay và phần nào phải xin xác nhận.",
    "observed_use_vs_technical_fit": "Cho người mua chọn xem thao tác hoặc kiểm cấu hình bằng đầu vào của chính họ.",
    "use_case_vs_fit_test": "Tách báo giá theo mục đích sử dụng. Khi quyết định phụ thuộc độ phù hợp, đề nghị kiểm trên mẫu trước.",
    "comparable_cost_vs_flexibility": "Đặt hai phương án báo giá cạnh nhau với cùng phạm vi và kỳ sử dụng; ghi rõ phần phát sinh khi tần suất đổi.",
    "operation_vs_permission": "Tách hướng dẫn thao tác khỏi bước xin phép thay đổi để người mua tìm đúng bước tiếp theo.",
}
MISSING = "Chưa xác định trở ngại nào chi phối quyết định của người mua."
NO_PRIMARY = "no_approved_primary — Chưa có KPI chính được duyệt. Chưa cấp quyền đo hoặc báo cáo kết quả."


def compare_manifest(workspace, manifest_id, expected_digest, brief, card, card_digest, context, context_digest):
    """The study operator pins annotations independently. Only live projection supplies authority."""
    pair = frozen.compare_manifest(workspace, manifest_id, expected_digest, brief, card, card_digest)
    store = c3_projection.store(workspace, False)
    _, projection = c3_projection.recheck(store, workspace, manifest_id, expected_digest,
                                         c3_projection.TASK_RESEARCH, brief, "queue", lock_target=False)
    release = c3_strategy_handoff.brief_release(projection)
    if release["digest"] != pair["D1"]["brief_digest"] or projection["locale"] != "vi-VN":
        raise ValueError("Vietnamese study requires the same released brief")
    if (not context or frozen.fingerprint(context) != context_digest
            or context["manifest"] != pair["D1"]["manifest"] or context["brief_digest"] != release["digest"]):
        raise ValueError("Editorial context differs from its locked manifest or brief")
    candidate = deepcopy(pair["D1"])
    _compose(candidate, release["fields"], card, context, projection["locale"])
    return {"D0": pair["D0"], "D1": pair["D1"], "D2": candidate}


def _compose(row, brief, card, context, locale):
    analysis = row["analysis"]
    claims = {c["handle"]: c for c in row["claims"]}
    fields = row["studio"]
    roles = context["role_note"]
    references = context["references"]
    if (len(set(references.values())) != 4 or set(references.values()) != set(claims)
            or set(references) != {"term", "price", "episode", "counter"}):
        raise ValueError("Study roles must cover distinct bound sources")
    term, episode, counter = (claims[references[k]] for k in ("term", "episode", "counter"))
    method = analysis["method"]
    # Only extend a combination the frozen validator already found well bound.
    if analysis["reason"] == "unsupported_task_evidence_combination" and card:
        method = EXTENSIONS.get((brief["buyer_action"], card["observation"]["code"], card["condition"]["code"]))
    if method and (not card or card["observation"]["handle"] != episode["handle"]
                   or card["condition"]["handle"] != term["handle"]):
        raise ValueError("Observation and boundary annotations disagree")
    if context["cta"] not in brief["requirements"] or not brief["cta"] or not roles.strip():
        raise ValueError("Missing briefed CTA or study responsibility note")
    cta = context["cta"]
    limits = " ".join(term["qualifiers"])
    evidence = [dict(role=k, handle=c["handle"], quote=c["wording"], qualifiers=c["qualifiers"], source=c["source"])
                for k, c in (("supplier_term", term), ("observed_episode", episode), ("counter_observation", counter))]
    research = fields["research"]
    strategy = fields["strategy"]
    buyer = brief["audience"]
    purpose = brief["objective"]
    research["buyer_problem"] = f"{buyer} cần {purpose[0].lower() + purpose[1:]}."
    analysis["basis"] = evidence
    label = f"Đầu ra dành cho {buyer}. {term['wording']} {limits}"
    recovery = (f"Đề nghị đối chiếu phiếu gốc có mã, mục đích, bước đã hoàn tất và người giữ bước tiếp theo. "
                f"Đầu mối đối chiếu theo brief tổng hợp: {roles} "
                "Tiếp tục khi nối được ghi chú với một yêu cầu cụ thể, xác nhận điều kiện áp dụng và chọn được nhánh có bằng chứng.")
    if method in ROUTES:
        routes = ROUTES[method]
        label = f"{buyer} · {POSITION[method]} {term['wording']} {limits}"
        analysis.update(status="CONDITIONAL_EDITOR_DRAFT", method=method, reason=None)
        analysis["switch"] = [dict(observed=test, editor_action=action) for test, action in routes]
        if not analysis["hypotheses"]:
            analysis["hypotheses"] = [dict(kind="hypothesis", text="Có thể: " + test,
                                           context=[record["handle"], term["handle"]])
                                      for (test, _), record in zip(routes, (episode, counter), strict=True)]
        if not analysis["question"]:
            analysis["question"] = (f"Trong yêu cầu có ghi «{card['observation']['focus']}», điều kiện nào thực sự "
                                    f"quyết định lựa chọn? Đối chiếu hai khả năng: {routes[0][0]} / {routes[1][0]}")
        selected = f"Soạn hai nhánh cho bước «{cta}». Chỉ dùng nhánh phù hợp sau khi đối chiếu phiếu của người mua."
        guidance = "\n".join(f"Nếu {test[0].lower() + test[1:]} {action}" for test, action in routes)
    else:
        analysis.update(status="HOLD", method=None, hypotheses=[], switch=[])
        analysis["question"] = f"{MISSING} Cần bản ghi nào để xác minh mục đích và bước người mua dừng lại?"
        selected = f"HOLD quyết định định vị cho «{purpose}». {MISSING}"
        guidance = f"Các ghi chú hiện có chưa đủ để chọn thông điệp. {recovery}"
    research.update(research_question=analysis["question"], hypothesis="\n".join(h["text"] for h in analysis["hypotheses"]))
    strategy.update(positioning=label, rationale=f"{selected}\nGhi nhận: {episode['wording']} {' '.join(episode['qualifiers'])}"
                    f"\nTrường hợp đối chiếu: {counter['wording']} {' '.join(counter['qualifiers'])}",
                    execution=f"{guidance}\nCTA trong brief: {cta}\nVai trò nghiệp vụ: {roles}\n"
                              f"Editor soạn bản nội bộ. Content chờ QA và quyết định bàn giao có thẩm quyền. {limits}")
    analysis["otherwise"] = f"HOLD. {MISSING} {recovery}"
    measure = row["measurement"]
    fields["measurement"].update(
        measurable_action=cta,
        measurement_method=measurement_integrity.statement(measure["contract"], locale) if measure["contract"] else NO_PRIMARY,
        test_hypothesis="Chưa có kết quả đo. Đối chiếu định nghĩa và quyền trước khi thiết kế thử nghiệm.",
    )

