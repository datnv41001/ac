"""Offline integration checks. Responses and usage here are synthetic."""

import json
import os
from pathlib import Path
from unittest.mock import patch

import pytest

from check_offline import server
import evidence
import matched
import matched_admission
from matched_pins import REQUESTS, WEIGHTS, verify_arm
import observer
import study


SOURCE = Path(os.environ["AMC_MATCHED_CANDIDATE"])


@pytest.mark.parametrize("arm", ["A", "B"])
def test_matched_driver_first_returns(arm, tmp_path, monkeypatch):
    profile = matched.Profile(arm)
    records = profile.corpus(SOURCE)
    counts = {r["case"]: r["chatml_tokens"] for r in json.loads((SOURCE / "docs/evaluation/mi04-d31/token-budget.json").read_bytes())["cases"]}
    slots = iter(records)
    lengths = iter(counts.values())
    wire = study.first_return
    supplied = {}

    def exchange(cfg, body, path):
        r = next(slots)
        key = path.stem
        assert key == r["case"] and study.sha(study.encode(body)) == REQUESTS[key]
        proposal = r["reference"] if key != "SC02" else {"method": "input_vs_authority", "citations": []}
        supplied[key] = proposal
        payload = json.dumps({
            "model": "amc-local", "usage": {"prompt_tokens": counts[key], "completion_tokens": 8},
            "choices": [{"message": {"role": "assistant", "content": json.dumps(proposal)}, "finish_reason": "stop"}],
        }).encode()
        with server(payload) as (local, calls):
            result = wire(local, body, path)
            assert len(calls) == 1
            return result

    def response(url, data):
        return study.httpx.Response(200, json=data, request=study.httpx.Request("GET", url))

    post = study.httpx.Client.post

    def token_endpoint(client, url, **kwargs):
        if "/v1/chat/completions" in url:
            return post(client, url, **kwargs)
        body = kwargs["json"]
        if url.endswith("/tokenize"):
            return response(url, {"tokens": list(range(next(lengths)))})
        assert url.endswith("/apply-template")
        return response(url, {"prompt": "".join("<|im_start|>{role}\n{content}<|im_end|>\n".format(**m) for m in body["messages"]) + "<|im_start|>assistant\n"})

    for k in ("GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "RUNNER_OS", "RUNNER_ARCH"):
        monkeypatch.setenv(k, "offline")
    monkeypatch.setattr(study, "admit", lambda _: {"sequence": 3})
    monkeypatch.setattr(study, "first_return", exchange)
    monkeypatch.setattr(study.httpx.Client, "post", token_endpoint)
    monkeypatch.setattr(study.httpx.Client, "get", lambda _, url: response(url, {"total_slots": 1, "default_generation_settings": {"n_ctx": 8192}, "data": [{"id": "amc-local"}]}))
    out = tmp_path / "out"
    evidence.initialize(out)
    with patch.object(study, "signal"):
        study.execute(SOURCE, out, study.time.monotonic() + 600, profile)
    matrix = json.loads((out / "matrix.json").read_bytes())
    for k, slot in matrix.items():
        assert json.loads(json.loads((out / (k + ".raw")).read_bytes())["choices"][0]["message"]["content"]) == supplied[k]
        if k == "SC02":
            assert slot["validator"] == {"status": "REJECTED", "reason": "unsupported_method"} and slot["strategy"] is None
        else:
            assert slot["validator"]["status"] == "ACCEPTED"
            relations = slot["strategy"]["evidence_relations"]
            assert [{f: e[f] for f in ("handle", "quote", "predicate", "relation")} for e in relations] == supplied[k]["citations"]
            assert slot["strategy"]["handoff"]["execution_authorized"] is False
    audit = evidence.reconcile(out, REQUESTS)
    assert audit["settled"] == 8 and not audit["unresolved"] and audit["execution_verdict"] == "INCOMPLETE"
    assert evidence.reconcile(out)["unresolved"] == list(REQUESTS)
    admission = dict(arm=arm, ram_bytes=13 * 2**30, disk_bytes=dict.fromkeys(("lab", "docker", "workspace"), 12 * 2**30))
    (out / "matched-admission.json").write_text(json.dumps(admission))
    (out / "model.sha256").write_text("\n".join(WEIGHTS[arm]))
    assert verify_arm(out, arm, matrix)
    (out / "model.sha256").write_text("\n".join(WEIGHTS[arm][:-1]))
    assert not verify_arm(out, arm, matrix)


@pytest.mark.parametrize("reply", [{"prompt": "different template"}, {"tokens": []}, {"tokens": [True]}, {"tokens": [3] * 8192}])
def test_tokenizer_rejects_missing_or_overflow(reply):
    from unittest.mock import Mock

    profile = matched.Profile("B")
    r = profile.corpus(SOURCE)[0]
    expected = "".join("<|im_start|>{role}\n{content}<|im_end|>\n".format(**m) for m in r["request"]["messages"]) + "<|im_start|>assistant\n"
    client = Mock()
    client.post.return_value.raise_for_status.return_value.json.side_effect = [reply] if "prompt" in reply else [{"prompt": expected}, reply]
    with pytest.raises(ValueError):
        profile.tokenizer(client, [r], 8192)


def test_pre_download_floors():
    gib = matched_admission.GIB
    free = dict.fromkeys(("lab", "workspace", "docker"), 12 * gib)
    matched_admission.admit(13 * gib, free)
    with pytest.raises(ValueError):
        matched_admission.admit(13 * gib - 1, free)
    for volume in free:
        with pytest.raises(ValueError):
            matched_admission.admit(13 * gib, free | {volume: 12 * gib - 1})


@pytest.mark.parametrize("foreign", [True, False])
def test_two_shard_cleanup_identity(tmp_path, monkeypatch, foreign):
    for k, v in dict(AMC_MATCHED_ARM="B", GITHUB_RUN_ID="99", GITHUB_RUN_ATTEMPT="1", LIVE="failure").items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(observer, "docker", lambda *args: "")
    (tmp_path / "out").mkdir()
    for name in ("model", "model-2"):
        p = tmp_path / (name + ".gguf")
        p.write_bytes(b"synthetic partial download")
        st = p.stat()
        (tmp_path / (name + ".identity")).write_text("foreign" if foreign and name == "model-2" else f"{st.st_dev}:{st.st_ino}")
    if foreign:
        with pytest.raises(ValueError, match="foreign_weights"):
            observer.cleanup(tmp_path)
        assert (tmp_path / "model-2.gguf").exists()
    else:
        observer.cleanup(tmp_path)
        assert not list(tmp_path.glob("*.gguf"))
