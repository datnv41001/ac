"""Vietnamese evidence frames for offline D3.2.1. Coordinates always index original text."""

import re
import unicodedata

from scripts import mi04_d32 as base


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def sentences(text):
    # A question, semicolon or comma can qualify a later claim. Keep them in the parent.
    for match in re.finditer(r"[^.!?。！？]+[.!?。！？]*", text):
        raw = match.group()
        start = match.start() + len(raw) - len(raw.lstrip())
        end = match.end() - len(raw) + len(raw.rstrip())
        if start < end:
            yield start, end


def fragment(parent, quote):
    """Resolve only a complete sentence at a unique raw address. Preserve full context."""
    if not quote.strip() or parent["field"] != "text":
        return None
    desired = normalized(quote)
    if desired != normalized(parent["quote"]) and re.search(
        r"\b(trừ khi|ngoại trừ|chỉ khi|với điều kiện|đính chính|tuy nhiên|thực ra)\b", normalized(parent["quote"])
    ):
        return None
    matches = []
    for start, end in sentences(parent["quote"]):
        raw = parent["quote"][start:end]
        if desired in {normalized(raw), normalized(raw).removesuffix(".")}:
            matches.append(
                dict(
                    parent_id=parent["id"],
                    sentence_id=base.fingerprint([parent["id"], start, end]),
                    start=start,
                    end=end,
                    quote=raw,
                    qualifiers=list(parent["qualifiers"]),
                    context=parent["quote"],
                )
            )
    return matches[0] if len(matches) == 1 else None


# Semantic lexemes are shared across products. Each frame combines an event with its
# arguments. None of these lists contains case IDs, gold labels or product names.
ROLE = re.compile(
    r"\b(nhà cung cấp|bên cung cấp|người bán|nhân viên bán hàng|người mua|khách hàng|khách mua|khách khác|"
    r"người dùng|nhân viên|người vận hành|người thao tác|người gửi|người phụ trách|"
    r"người đặt lịch|kỹ thuật viên|quản lý|người lập phiếu|tổ khác|nhóm khác|cơ sở khác|"
    r"cơ sở|cửa hàng khác|kho khác|phiếu|hồ sơ|yêu cầu cụ thể|yêu cầu khác)\b"
)
SUPPLIER = re.compile(r"\b(nhà cung cấp|bên cung cấp|người bán|nhân viên bán hàng)\b")
CONDITIONAL = re.compile(r"\b(nếu|giả sử|giả định|có thể|chưa rõ liệu|dự đoán|có lẽ)\b")
POPULATION = re.compile(r"\b(đa số|phần lớn|tổng hợp|toàn công ty|thông thường)\b")
INDIRECT = re.compile(r"\b(nghe nói|nghe kể|hình như|bản chép lại|ghi chú nói khách|nói rằng khách)\b")
SPLIT = re.compile(r";|\bnhưng\b|\btuy nhiên\b", re.I)


def has(pattern, text):
    return re.search(r"\b(?:" + pattern + r")\b", text) is not None


def meanings(body):
    """Return predicate, direction and the event cue. Unknown combinations abstain."""
    results = []

    def add(predicate, relation, pattern):
        m = re.search(r"\b(?:" + pattern + r")\b", body)
        if m:
            results.append((predicate, relation, m.group(), body[m.end() :].strip(" ,.:;")))

    # Negation is resolved at the governing event; no substring fallback for unknown negation.
    approval = has(r"duyệt|phê duyệt|chấp thuận|ký|xác nhận|cấp quyền|quyền", body)
    if has(r"phủ nhận|từ chối thử|không phải|hủy yêu cầu|ngừng yêu cầu|chưa chắc|liệu", body):
        return []
    test = has(r"thử|kiểm tra|kiểm chứng", body)
    if has(r"không chờ|không còn chờ", body) and approval:
        add("awaiting_approval", "contradicts", "không (?:còn )?chờ")
    elif has(r"chưa nhận được|chưa được|đang chờ|còn chờ|đang đợi|còn đợi|chờ", body) and approval:
        add("awaiting_approval", "supports", "chưa nhận được|chưa được|đang chờ|còn chờ|đang đợi|còn đợi|chờ")
    elif approval and has(r"đã được|đã nhận được|đã ký|đã duyệt", body):
        add("awaiting_approval", "contradicts", "đã được|đã nhận được|đã ký|đã duyệt")
    if has(r"không bỏ trống|đã điền đủ|đã bổ sung đủ|đã ghi đủ|đã được điền đủ", body):
        add("missing_input", "contradicts", "không bỏ trống|đã điền đủ|đã bổ sung đủ|đã ghi đủ|đã được điền đủ")
    elif (
        not approval
        and has(r"bỏ trống|còn thiếu|thiếu|chưa điền đủ|chưa có", body)
        and has(r"phiếu|trường|mã|số|ngày|chiều|kích thước|vị trí|sơ đồ|dữ liệu|thông tin|địa chỉ|tên|địa điểm", body)
        and not has(r"nhu cầu|kinh phí|ngân sách|khách hàng|thời gian|nhân lực|hàng hóa|kinh nghiệm", body)
    ):
        add("missing_input", "supports", "bỏ trống|còn thiếu|thiếu|chưa điền đủ|chưa có")
    if test and has(r"đã hoàn tất|đã thử xong|đã kiểm tra xong", body):
        add("fit_test", "contradicts", "đã hoàn tất|đã thử xong|đã kiểm tra xong")
    elif test and has(r"yêu cầu|đề nghị|muốn", body) and not any(x[0] == "awaiting_approval" for x in results):
        add("fit_test", "supports", "yêu cầu|đề nghị|muốn")
    if has(r"gặp vướng|gặp khó|dừng ở bước|loay hoay|không tìm được|hỏi về trình tự", body):
        add("operation_step", "supports", "gặp vướng|gặp khó|dừng ở bước|loay hoay|không tìm được|hỏi về trình tự")
    if has(r"tạm thời|dùng tạm|thay tạm|dùng thay|thay thế", body) and has(r"chỉ cần|mục đích|dùng tạm", body):
        add("alternate_use", "supports", "chỉ cần|mục đích|dùng tạm")
    if has(r"báo giá|chào giá", body) and has(r"cùng|tương đương", body) and has(r"so sánh|đối chiếu|đặt cạnh nhau", body):
        add("compare_quotes", "supports", "so sánh|đối chiếu|đặt cạnh nhau")
    if has(r"nhu cầu|tần suất|số buổi|số lượng", body) and has(r"biến động|thay đổi|lên xuống", body) and has(r"quý|mùa|tháng|kỳ|tuần", body):
        add("variable_demand", "supports", "biến động|thay đổi|lên xuống")
    # An unconsumed negation can reverse an otherwise matching frame.
    if any(word in body for word in ("không ", "chưa ", "chẳng ")):
        residue = body
        for _, _, cue, _ in results:
            residue = residue.replace(cue, "")
        if re.search(r"\b(không|chưa|chẳng)\b", residue):
            return []
    return results


def analyze(parent):
    text = parent["quote"]
    rows = []
    for start, end in sentences(text):
        sentence = text[start:end]
        whole = normalized(sentence)
        mode = None
        if parent["field"] == "qualifier":
            mode = "binding_constraint"
        elif CONDITIONAL.match(whole) or sentence.endswith(("?", "？")):
            mode = "hypothetical"
        elif SUPPLIER.match(whole):
            mode = "indirect" if has(r"người mua|khách hàng|người dùng", whole) else "supplier"
        elif POPULATION.search(whole):
            mode = "aggregate"
        elif INDIRECT.search(whole):
            mode = "indirect"
        elif parent["qualifiers"]:
            mode = "qualified_observation"
        inherited = None
        bounds = [(m.start(), m.end()) for m in SPLIT.finditer(sentence)] + [(len(sentence), len(sentence))]
        left = 0
        for cut, following in bounds:
            part = sentence[left:cut]
            a = start + left + len(part) - len(part.lstrip(" ,"))
            b = start + left + len(part.rstrip(" ,"))
            left = following
            if a >= b:
                continue
            raw = text[a:b]
            norm = normalized(raw).rstrip(".")
            # Remove only a leading scene-setting phrase with an explicit delimiter.
            body = re.sub(r"^(?:trong|tại|ở) [^,]+,\s*", "", norm)
            match = ROLE.search(body)
            first_event = re.search(r"\b(?:đang|còn|đã|chưa|bỏ trống|gặp|dừng|yêu cầu thử|không)\b", body)
            if match and first_event and match.start() > first_event.start():
                match = None
            if match:
                inherited = match.group()
            subject = inherited
            event_body = body[match.end() :] if match else body
            scope = mode or ("individual" if subject and parent["episode"] else "unresolved")
            # A conditional introduced after an observed event must not erase that
            # earlier edge. An unresolved mixed clause remains a decision blocker.
            conditional = CONDITIONAL.search(body)
            if mode is None and conditional:
                scope = "hypothetical" if conditional.start() == 0 else "qualified_observation"
            events = meanings(event_body) if scope == "individual" else []
            for pred, relation, cue, obj in events or [(None, "insufficient", "", "")]:
                rows.append(
                    dict(
                        span_id=parent["id"],
                        sentence_id=base.fingerprint([parent["id"], start, end]),
                        clause_id=base.fingerprint([parent["id"], a, b]),
                        handle=parent["handle"],
                        source_revision=parent["source_revision"],
                        source_digest=parent["source_digest"],
                        episode=parent["episode"],
                        start=a,
                        end=b,
                        quote=raw,
                        subject=subject,
                        evidence_scope=scope,
                        action=cue,
                        object=obj,
                        predicate=pred,
                        relation=relation,
                        state=event_state(pred, relation),
                        polarity="negative" if re.search(r"\b(không|chưa|chẳng)\b", norm) else "affirmative",
                        time=next((w for w in ("đã", "đang", "chưa", "còn") if has(w, body)), None),
                    )
                )
    return rows


def event_state(predicate, relation):
    states = {
        "missing_input": ("missing_value", "value_present"),
        "awaiting_approval": ("awaiting_decision", "decision_recorded"),
        "fit_test": ("requested_test", "test_completed"),
        "operation_step": ("observed_difficulty", "resolved_difficulty"),
        "alternate_use": ("stated_use", "withdrawn_use"),
        "compare_quotes": ("requested_comparison", "comparison_withdrawn"),
        "variable_demand": ("variable_volume", "stable_volume"),
    }
    return states[predicate][relation == "contradicts"] if predicate else "unresolved"
