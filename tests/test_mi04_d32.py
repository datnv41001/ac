"""Development controls. No held-out label or model invocation is used here."""

from copy import deepcopy
from hashlib import sha256
import unicodedata

import pytest

from scripts import mi04_d32 as engine


def source(handle, episode, text):
    return dict(
        handle=handle,
        episode=episode,
        text=text,
        qualifier=[],
        lines=[text],
        claim_revision="c1",
        source_revision="s1",
        source_digest=sha256(text.encode()).hexdigest(),
    )


def development():
    offer = source("P", None, "Nhà cung cấp giới hạn phạm vi tại quầy.")
    terms = ["Giá tham khảo: 240.000 VND / 1 lượt, đã gồm thuế.", "Đơn tối thiểu: 2 lượt.", "Chỉ áp dụng tại quầy."]
    offer.update(lines=terms, qualifier=terms[2:])
    return dict(
        version="mi04-d32/1",
        scope=dict(actor="editor", tenant="t", client="c", brand="b"),
        manifest="manifest-1",
        manifest_digest="c" * 64,
        brief_digest="d" * 64,
        buyer="Người lập phiếu",
        objective="Xác định bước tiếp theo cho yêu cầu báo giá.",
        cta=["Gửi phiếu", "Gửi phiếu"],
        terms=terms.copy(),
        measurement=dict(status="no_approved_primary", contract=None, execution_authorized=False),
        handoff=dict(status="internal_analysis_only", next_owner="Studio editor và QA", execution_authorized=False),
        sources=[source("F1", "E1", "Người mua chưa điền đủ thông tin."), source("F2", "E2", "Khách hàng đang chờ phê duyệt."), offer],
    )


def opened(s):
    return engine.issue(lambda: s)


def propose(reg):
    return dict(
        method="input_vs_authority",
        citations=[
            dict(span_id=row["id"], predicate=pred, relation="supports")
            for row, pred in zip([x for x in reg if x["field"] == "text"], ["missing_input", "awaiting_approval"])
        ],
    )


def run(s, edit=None):
    ticket, reg = opened(s)
    proposal = propose(reg)
    if edit:
        edit(proposal)
    return engine.receive(lambda: s, ticket, proposal)


def test_strategy_and_editor_options():
    s = development()
    result = run(s)
    assert result["strategy"]["method"] == "input_vs_authority"
    assert len(result["strategy"]["options"]) == 2
    assert result["strategy"]["scope_limit"] == "individual_episodes_only"
    assert result["strategy"]["binding"]["measurement"] == s["measurement"]
    assert result["strategy"]["binding"]["terms"] == s["terms"]
    assert result["strategy"]["binding"]["cta_display"] == ["Gửi phiếu"]
    assert result["recovery"] is None and not result["execution_authorized"]


@pytest.mark.parametrize("field", ["actor", "tenant", "client", "brand"])
def test_scope_changed(field):
    s = development()
    ticket, reg = opened(s)
    s["scope"][field] = "other"
    with pytest.raises(engine.AccessDenied, match="snapshot unavailable"):
        engine.receive(lambda: s, ticket, propose(reg))


@pytest.mark.parametrize("mutation", ["revision", "qualifier", "terms", "grant", "denial", "manifest"])
def test_recheck_at_receipt(mutation):
    s = development()
    ticket, reg = opened(s)
    if mutation == "revision":
        s["sources"][0]["source_revision"] = "s2"
    if mutation == "qualifier":
        s["sources"][0]["qualifier"] = ["Mới thay đổi"]
    if mutation == "terms":
        s["terms"] = []
    if mutation == "grant":
        s["measurement"]["execution_authorized"] = True
    if mutation == "denial":
        s = None
    if mutation == "manifest":
        s["manifest_digest"] = "a" * 64
    with pytest.raises(engine.AccessDenied, match="snapshot unavailable"):
        engine.receive(lambda: s, ticket, propose(reg))


@pytest.mark.parametrize("change", ["one", "duplicate", "empty", "forged", "unknown", "insufficient", "opposite", "qualifier", "wrong-method", "untrusted"])
def test_rejections_and_recovery(change):
    s = development()
    ticket, reg = opened(s)
    q = propose(reg)
    if change == "one":
        q["citations"].pop()
    if change == "duplicate":
        q["citations"][1]["span_id"] = q["citations"][0]["span_id"]
    if change == "empty":
        q["citations"] = []
    if change == "forged":
        q["citations"][0]["span_id"] = "x" * 64
    if change == "unknown":
        q["citations"][0]["predicate"] = "invented"
    if change == "insufficient":
        q["citations"][0]["relation"] = "insufficient"
    if change == "opposite":
        q["citations"][1]["relation"] = "contradicts"
    if change == "qualifier":
        q["citations"][0]["span_id"] = next(x["id"] for x in reg if x["field"] == "qualifier")
    if change == "wrong-method":
        q["method"] = "operation_vs_permission"
    if change == "untrusted":
        q["claim"] = "BUY_NOW_UNAUTHORIZED"
    result = engine.receive(lambda: s, ticket, q)
    ticket = result["recovery"]
    assert result["strategy"] is None and ticket["origin"] == "deterministic_recovery"
    assert ticket["type"] == "EDITORIAL_RECOVERY" and "BUY_NOW_UNAUTHORIZED" not in str(ticket)
    assert ticket["binding"]["terms"] == s["terms"] and ticket["binding"]["handoff"] == s["handoff"]
    assert ticket["clarification"] and ticket["qa"] and ticket["next_owner"]


@pytest.mark.parametrize(
    "text",
    [
        "Nếu người mua chưa điền đủ thông tin.",
        "Nhà cung cấp chưa điền đủ thông tin.",
        "Người mua đã điền đủ thông tin.",
        "Mọi khách hàng chưa điền đủ thông tin.",
        "Người mua chưa điền đủ thông tin nhưng đã bổ sung.",
        "Khách kể lại ý kiến khác.",
    ],
)
def test_scope_negation_and_unknown(text):
    s = development()
    s["sources"][0] = source("F1", "E1", text)
    assert run(s)["strategy"] is None


def test_distinct_observation_and_conflict():
    s = development()
    s["sources"][1]["episode"] = "E1"
    assert run(s)["strategy"] is None
    s = development()
    s["sources"].append(source("F3", "E3", "Người mua đã điền đủ thông tin."))
    assert run(s)["strategy"] is None


def test_span_offsets_unicode_and_resolution():
    s = development()
    s["sources"][0] = source("F1", "E1", "👩🏽‍💻 " + unicodedata.normalize("NFD", "cần kiểm tra."))
    _, reg = opened(s)
    span = reg[0]
    assert span["quote"] == s["sources"][0]["text"][span["start"] : span["end"]]
    assert engine.resolve(reg, "F1", "s1", span["quote"][:-1]) == span["id"]
    for bad in [unicodedata.normalize("NFC", span["quote"]), "cần", " " + span["quote"]]:
        assert engine.resolve(reg, "F1", "s1", bad) is None
    assert engine.resolve(reg, "F2", "s1", span["quote"]) is None
    assert engine.resolve(reg, "F1", "s2", span["quote"]) is None
    s["sources"][0]["source_revision"] = "s2"
    assert opened(s)[1][0]["id"] != span["id"]


def test_abstention_and_counterevidence():
    s = development()
    s["sources"][0] = source("F1", "E1", "Người mua đã hoàn tất thử mẫu.")
    ticket, reg = opened(s)
    result = engine.receive(lambda: s, ticket, dict(method="HOLD", citations=[]))
    assert result["status"] == "ACCEPTED_HOLD" and result["strategy"] is None
    assert any(x["relation"] == "contradicts" and x["predicate"] == "fit_test" for x in result["analysis"])
    original = deepcopy(s)
    result["recovery"]["binding"]["terms"].clear()
    assert original == s


@pytest.mark.parametrize("mutation", ["missing_moq", "fabricated", "only_limit", "unknown_contract"])
def test_invalid_initial_terms_never_released(mutation):
    s = development()
    if mutation == "missing_moq":
        s["terms"].pop(1)
    if mutation == "fabricated":
        s["terms"][0] = "Giá đã giảm một nửa."
    if mutation == "only_limit":
        s["terms"] = s["terms"][-1:]
    if mutation == "unknown_contract":
        s["measurement"]["contract"] = {"primary": "clicks"}
    with pytest.raises(engine.AccessDenied):
        opened(s)


def test_trusted_pinned_reader_revalidates_source_at_both_boundaries():
    s = development()
    read = engine.pinned_reader(lambda: s, deepcopy(s["scope"]), engine.fingerprint(s))
    t, reg = engine.issue(read)
    s["sources"][0]["text"] = "replacement"
    with pytest.raises(engine.AccessDenied):
        engine.receive(read, t, propose(reg))
