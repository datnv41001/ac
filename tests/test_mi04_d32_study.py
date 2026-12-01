"""Development fixtures only. The independent reviewer owns the unseen inputs and gold."""

import json
import socket
from pathlib import Path

import pytest

from scripts import mi04_d32 as d, mi04_d32_study as study
from test_mi04_d32 import development, opened, propose, source

PRODUCT = Path(__file__).resolve().parents[1]
FOLDER = PRODUCT / "docs/evaluation/mi04-d32"


def test_proposed_method_cannot_override_two_plausible_methods():
    s = development()
    s["sources"].append(source("F3", "E3", "Người mua gặp khó ở bước nhập liệu."))
    _, reg = opened(s)
    result = study.evaluate(study.BlindCase(snapshot=s, proposal=propose(reg)))
    assert result["strategy"] is None and result["semantic_verdict"] == "competing_methods"


def test_source_only_decision_and_qualified_claim():
    s = development()
    assert study.evaluate(study.BlindCase(snapshot=s))["strategy"]["method"] == "input_vs_authority"
    s["sources"][0]["qualifier"] = ["Cette observation est hypothétique."]
    s["sources"][0]["lines"] = [s["sources"][0]["text"], *s["sources"][0]["qualifier"]]
    assert study.evaluate(study.BlindCase(snapshot=s))["strategy"] is None
    _, reg = opened(s)
    assert study.evaluate(study.BlindCase(snapshot=s, proposal=propose(reg)))["strategy"] is None


@pytest.mark.parametrize("change", ["tax", "unit", "kpi", "cta"])
def test_editor_binding_integrity(change):
    s = development()
    if change == "cta":
        for label in ["Gửi đề nghị hẹn", "Gửi đề nghị khảo sát", "Yêu cầu báo giá"]:
            s["cta"] = [label + " Gửi mã hồ sơ."]
            value = study.evaluate(study.BlindCase(snapshot=s))
            assert value["strategy"]["binding"]["cta_display"] == [label, "Gửi mã hồ sơ."]
            assert value["strategy"]["binding"]["cta"] == s["cta"]
        return
    if change == "kpi":
        _, _, previous, *_ = next(study.archive_cases())
        s["measurement"] = previous["measurement"]
        s["measurement"]["contract"]["denominator"]["event"] = "pageview"
    else:
        index = 0 if change == "tax" else 1
        s["terms"][index] = "Giá tham khảo: 240.000 VND / 1 lượt." if change == "tax" else "Đơn tối thiểu: 2 hộp."
        s["sources"][-1]["lines"][index] = s["terms"][index]
    with pytest.raises(d.AccessDenied):
        opened(s)


@pytest.mark.parametrize(
    "method,first,second",
    [
        ("input_vs_authority", "còn thiếu dữ liệu bắt buộc", "chưa nhận được xác nhận của người duyệt"),
        ("operation_vs_permission", "gặp khó ở bước nhập liệu", "đang chờ phê duyệt"),
        ("observed_use_vs_technical_fit", "dừng ở bước xác nhận biểu mẫu", "muốn kiểm tra trên mẫu thực tế"),
        ("use_case_vs_fit_test", "chỉ cần dùng tạm thời", "yêu cầu thử mẫu"),
        ("comparable_cost_vs_flexibility", "muốn đối chiếu hai báo giá", "ghi nhận nhu cầu thay đổi theo quý"),
    ],
)
def test_distinct_development_routes(method, first, second):
    s = development()
    s["sources"][:2] = [source("F1", "E1", "Khách hàng " + first + "."), source("F2", "E2", "Người mua " + second + ".")]
    t, reg = opened(s)
    refs = [x for x in reg if x["field"] == "text"][:2]
    proposal = dict(method=method, citations=[dict(span_id=x["id"], predicate=p, relation="supports") for x, p in zip(refs, d.PREMISES[method])])
    result = d.Workpaper.model_validate(d.receive(lambda: s, t, proposal))
    assert result.strategy and result.strategy.method == method
    assert all(o.editor_action and o.question and o.evidence for o in result.strategy.options)


def test_fail_closed_duplicate_and_unsupported_qualifier():
    s = development()
    s["sources"][1]["handle"] = "F1"
    with pytest.raises(d.AccessDenied):
        opened(s)
    s = development()
    s["sources"][0]["qualifier"].append("changed")
    with pytest.raises(d.AccessDenied):
        opened(s)


def test_receipt_denial_and_scope():
    s = development()
    _, reg = opened(s)
    with pytest.raises(d.AccessDenied):
        study.evaluate(study.BlindCase(snapshot=s, proposal=propose(reg), allow_receipt=False))
    for key in s["scope"]:
        with pytest.raises(d.AccessDenied):
            d.issue(d.pinned_reader(lambda: s, s["scope"] | {key: "different"}, d.fingerprint(s)))


def test_historical_recovery_without_external_io(monkeypatch):
    def denied(*args, **kwargs):
        pytest.fail("outbound connection in offline research")

    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(socket, "getaddrinfo", denied)
    records = study.regression()
    assert len({(r["arm"], r["case"]) for r in records}) == 16
    assert {r["case"] for r in records} == {f"SC{n:02}" for n in range(1, 9)}
    for r in records:
        assert r["strategy"] is None
        assert r["original_validator"]["status"] == "REJECTED"
        t = d.Recovery.model_validate(r["recovery"])
        assert t.confirmed_facts and t.clarification and t.execution_authorized is False
        assert t.binding.measurement["execution_authorized"] is False
        for src in t.binding.source_records:
            assert set(src.qualifier) <= set(src.lines)
    assert all(sum(r["baseline_decision"] == "HOLD" for r in records if r["arm"] == arm) == 4 for arm in ["A", "B"])


def test_manifest_tampering_and_blind_plumbing(tmp_path, monkeypatch):
    # Development-only exercise of the reviewer tool, never an independent score.
    docs = {}
    for i in range(16):
        s = development()
        s["sources"][0] = source("F1", "E1", f"Người mua xem phiếu nội bộ số {i}.")
        docs[f"cases/dev{i}.json"] = study.encode(dict(snapshot=s, proposal=dict(method="HOLD", citations=[]), allow_receipt=i != 0))
    zip_path = tmp_path / "dev.zip"
    digest = study.pack(zip_path, docs)
    with pytest.raises(ValueError, match="commitment"):
        study.checked_zip(zip_path.read_bytes(), "0" * 64)
    monkeypatch.setattr(study.subprocess, "check_output", lambda args, **kw: "1" * 40 if "rev-parse" in args else "")
    out = tmp_path / "result"
    study.run_blind(zip_path, digest, "a" * 64, "1" * 40, out)
    lock = json.loads((out / "RUN-LOCK.json").read_bytes())
    scoring = study.checked_zip((out / "SCORING.zip").read_bytes(), lock["scoring_sha256"])
    assert len(scoring) == 16 and "PRIVATE-ALLOCATION.json" not in scoring
    assert sum(json.loads(v)["status"] == "DENIED" for v in scoring.values()) == 1
    assert all(json.loads(v)["case_receipt"] for v in scoring.values())
    with pytest.raises(FileExistsError):
        study.run_blind(zip_path, digest, "a" * 64, "1" * 40, out)
