"""Development controls, independent of the disclosed D3.2 cases."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unicodedata

import pytest
from scripts import mi04_d32 as old
from scripts import mi04_d321 as lab

DEV = Path(__file__).parents[1] / "docs/evaluation/mi04-d32/dev-strategy.json"


def snapshot():
    return json.loads(DEV.read_bytes())["input"]["snapshot"]


def put(s, i, text):
    row = s["sources"][i]
    row.update(text=text, lines=[text], source_digest=sha256(text.encode()).hexdigest())


def evaluate(s, proposal=None):
    load = old.pinned_reader(lambda: s, s["scope"], old.fingerprint(s))
    ticket, _ = old.issue(load)
    return lab.receive(load, ticket, proposal)


def test_positive_and_trace():
    s = snapshot()
    put(s, 0, "Trong lần kiểm kê, người mua bỏ trống số lượng thùng.")
    out = evaluate(s)
    assert out["status"] == "ACCEPTED_STRATEGY"
    assert out["strategy"]["method"] == "input_vs_authority"
    assert out["proposal"]["method"] == out["strategy"]["method"]
    assert out["proposal_digest"] == old.fingerprint(out["proposal"])
    assert out["strategy"]["binding"] == old.binding(s)
    assert out["execution_authorized"] is False


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Nhà cung cấp nói người mua chưa điền đủ thông tin.", False),
        ("Nếu người mua bỏ trống ngày nhận thì cần hỏi lại.", False),
        ("Người mua không bỏ trống ngày nhận.", False),
        ("Người mua xác nhận đã điền đủ thông tin.", False),
        ("Đa số khách hàng bỏ trống ngày nhận.", False),
        ("Hồ sơ khác còn thiếu ngày nhận.", True),
    ],
)
def test_role_polarity_and_scope(text, expected):
    s = snapshot()
    put(s, 0, text)
    out = evaluate(s)
    assert (out["status"] == "ACCEPTED_STRATEGY") is expected


def test_mixed_clause_parses_against_original_offsets():
    s = snapshot()
    t = "Khách hàng đã điền đủ thông tin, nhưng đang chờ quản lý duyệt."
    put(s, 0, t)
    edges = [e for e in evaluate(s)["analysis"] if e["handle"] == "F1"]
    assert {(e["predicate"], e["relation"]) for e in edges} >= {("missing_input", "contradicts"), ("awaiting_approval", "supports")}
    for e in edges:
        assert t[e["start"] : e["end"]] == e["quote"]


def test_unknown_relevance_and_competition():
    s = snapshot()
    other = deepcopy(s["sources"][0])
    other.update(handle="E-extra", episode="episode-extra")
    s["sources"].append(other)
    put(s, -1, "Nhà cung cấp công bố lịch nghỉ.")
    assert evaluate(s)["status"] == "ACCEPTED_STRATEGY"
    put(s, -1, "Người mua thảo luận nhưng trạng thái chưa rõ.")
    assert evaluate(s)["strategy"] is None
    put(s, -1, "Người mua dừng ở bước tải tệp.")
    assert evaluate(s)["semantic_verdict"] == "competing_methods"


@pytest.mark.parametrize("key", ["episode", "source_digest"])
def test_repeated_evidence_is_not_independent(key):
    s = snapshot()
    s["sources"][1][key] = s["sources"][0][key]
    assert evaluate(s)["strategy"] is None


def test_counterevidence_not_hidden_by_submission():
    s = snapshot()
    q = evaluate(s)["proposal"]
    s["sources"].append(dict(s["sources"][0], handle="C", episode="EC"))
    put(s, -1, "Khách hàng đã nhận được phê duyệt.")
    out = evaluate(s, q)
    assert out["status"] == "REJECTED" and out["strategy"] is None
    assert out["proposal"] == q and out["structural_verdict"] == "VALID"
    job = out["recovery"]["tasks"][0]
    assert all(job[k] for k in ("document", "missing_field", "verifier", "resume_when", "sources"))
    assert out["recovery"]["binding"] == old.binding(s)


def test_span_original_unicode_punctuation_and_negation():
    s = snapshot()
    t = "📁. " + unicodedata.normalize("NFD", "Người mua chưa đồng ý.")
    put(s, 0, t)
    parent = old.registry(s)[0]
    resolved = lab.resolve_fragment(parent, "Người mua chưa đồng ý")
    assert t[resolved["start"] : resolved["end"]] == resolved["quote"]
    assert resolved["parent_id"] == parent["id"]
    assert lab.resolve_fragment(parent, "đồng ý") is None
    put(s, 0, t + " " + t)
    assert lab.resolve_fragment(old.registry(s)[0], "Người mua chưa đồng ý") is None


@pytest.mark.parametrize("field", ["tenant", "client", "brand", "actor", "revision", "revoked"])
def test_deny_before_trace(field):
    s = snapshot()
    ticket, _ = old.issue(lambda: s)
    changed = deepcopy(s)
    if field == "revision":
        changed["sources"][0]["source_revision"] = "new"
    elif field != "revoked":
        changed["scope"][field] += "-other"
    with pytest.raises(old.AccessDenied):
        lab.receive(lambda: None if field == "revoked" else changed, ticket, {"raw": "invalid"})


def test_malformed_preserved_without_repair():
    q = {"method": ["unexpected"]}
    out = evaluate(snapshot(), q)
    assert out["proposal"] == q and out["structural_verdict"] == "INVALID"
    assert out["status"] == "REJECTED" and out["strategy"] is None


def test_request_as_object_is_not_a_new_buyer_intention():
    s = snapshot()
    put(s, 0, "Người mua đang chờ trưởng ca ký phiếu yêu cầu thử mẫu.")
    row = [e for e in evaluate(s)["analysis"] if e["handle"] == "F1"]
    assert {e["predicate"] for e in row} == {"awaiting_approval"}
    assert row[0]["state"] == "awaiting_decision"


def test_bound_fragment_used_at_receipt():
    s = snapshot()
    put(s, 0, "Nhà cung cấp công bố lịch nghỉ. Người mua còn thiếu ngày nhận.")
    out = evaluate(s)
    q = deepcopy(out["proposal"])
    ref = lab.resolve_fragment(old.registry(s)[0], "Người mua còn thiếu ngày nhận")
    next(x for x in q["citations"] if x["predicate"] == "missing_input")["span_id"] = ref["sentence_id"]
    assert evaluate(s, q)["status"] == "ACCEPTED_STRATEGY"
    put(s, 0, "Người mua còn thiếu ngày nhận. Tuy nhiên chỉ khi có đổi lịch.")
    assert lab.resolve_fragment(old.registry(s)[0], "Người mua còn thiếu ngày nhận") is None


def test_old_fragment_denied_in_other_revision_even_if_wording_matches():
    s = snapshot()
    q = evaluate(s)["proposal"]
    s["sources"][0]["source_revision"] = "s2"
    out = evaluate(s, q)
    assert out["semantic_verdict"] == "unbound_span" and out["strategy"] is None


def test_trace_never_substitutes_source_for_a_bad_proposal():
    import socket
    from unittest.mock import patch
    from scripts.mi04_d321_study import evaluate as serialize

    case = json.loads(DEV.read_bytes())["input"]
    case["proposal"] = {"method": "input_vs_authority", "citations": []}
    with patch.object(socket, "socket", side_effect=AssertionError("unexpected network")):
        record = serialize(json.dumps(case).encode())
        assert record["output"]["proposal"] == case["proposal"] and record["status"] == "REJECTED"
        case["allow_receipt"] = False
        denied = serialize(json.dumps(case).encode())
        assert denied["output"] is None and denied["status"] == "DENIED"


def test_recovery_names_confirmation_and_evidence_gap():
    s = snapshot()
    put(s, 0, "Người mua đang chờ trưởng ca ký phiếu nhập kho.")
    put(s, 1, "Nhà cung cấp công bố quy cách.")
    out = evaluate(s)
    tasks = out["recovery"]["tasks"]
    assert any("trưởng ca" in t["verifier"] for t in tasks)
    assert any(t["evidence_status"] == "missing" for t in tasks)


def test_scoped_uncertainty_does_not_mask_a_buyer_dispute():
    s = snapshot()
    put(s, 0, "Người mua đang thảo luận với nhà cung cấp về ngày nhận.")
    assert evaluate(s)["strategy"] is None


def test_counterevidence_survives_a_hypothetical_followup():
    s = snapshot()
    s["sources"].append(dict(s["sources"][1], handle="decision", episode="late"))
    put(s, -1, "Khách hàng đã nhận được phê duyệt, nhưng nếu đổi loại hàng thì cần hỏi lại.")
    out = evaluate(s)
    assert out["strategy"] is None
    assert any(e["relation"] == "contradicts" and e["handle"] == "decision" for e in out["analysis"])


def test_supplier_then_individual_dispute_is_never_ignored():
    s = snapshot()
    s["sources"].append(dict(s["sources"][1], handle="note", episode="other"))
    put(s, -1, "Nhà cung cấp mô tả quy trình, nhưng khách hàng đã nhận được phê duyệt.")
    assert evaluate(s)["strategy"] is None


def test_source_only_review_checks_qualifier_and_missing_episode():
    s = snapshot()
    s["sources"][0]["qualifier"] = ["Chỉ áp dụng nếu kho ký nhận."]
    s["sources"][0]["lines"].extend(s["sources"][0]["qualifier"])
    assert evaluate(s)["strategy"] is None
    s = snapshot()
    s["sources"][1]["episode"] = None
    assert evaluate(s)["strategy"] is None


def test_personal_shortage_is_not_an_incomplete_form():
    s = snapshot()
    put(s, 0, "Người mua còn thiếu kinh nghiệm làm việc.")
    assert evaluate(s)["strategy"] is None


def test_parent_address_cannot_lend_a_second_uncited_predicate():
    s = snapshot()
    put(s, 0, "Người mua bỏ trống trường tên. Người mua đang chờ quản lý ký.")
    # Two predicates in one source still count as one episode.
    put(s, 1, "Nhà cung cấp công bố lịch nghỉ.")
    out = evaluate(s)
    assert out["strategy"] is None


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_current_workspace_at_receipt(api, agency):
    from contextlib import contextmanager
    from app.database import get_db
    from app.knowledge_models import KnowledgeSnapshot
    from app.main import app
    from scripts.mi04_d32_manifest import reader
    from c3_fixtures import withdraw
    from knowledge_fixtures import accepted
    from test_rs02_contract_alignment import CASES, inputs

    owner = agency[0]
    manifests, setup = inputs(api, agency, CASES[0])
    head = manifests[0]
    sessions = contextmanager(app.dependency_overrides[get_db])
    with sessions() as db:
        source = db.get(KnowledgeSnapshot, head["id"])
        scope = dict(actor=owner["id"], tenant=owner["tenant"], client=source.client_id, brand=source.brand_id)
        brief = source.brief_id
    read = reader(sessions, scope, head["id"], head["digest"], brief)
    ticket, _ = old.issue(read)
    out = lab.receive(read, ticket, {"method": "HOLD", "citations": []})
    assert out["binding"]["manifest_digest"] == head["digest"]
    accepted(withdraw(api, owner, setup))
    with pytest.raises(old.AccessDenied):
        lab.receive(read, ticket)
