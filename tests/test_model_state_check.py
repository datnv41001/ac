"""The check of the model server must fail for a server that remembers, and for one that does not say. No model runs."""

import json

import pytest

from scripts import model_state_check


def server(reuses=lambda seen, prompt: 0, answer=lambda seen, prompt: prompt):
    """A stand-in: `reuses` and `answer` get the prompts seen before and the one asked now."""
    seen, sent = [], []

    def post(payload):
        prompt = json.dumps(payload["messages"])
        cached, text = reuses(seen, prompt), answer(seen, prompt)
        seen.append(prompt)
        sent.append(payload)
        return {"choices": [{"message": {"content": text}, "finish_reason": "stop"}], "timings": {"prompt_n": 300 - cached},
                "usage": {"prompt_tokens": 300, "completion_tokens": 20, "prompt_tokens_details": {"cached_tokens": cached}}}

    return post, sent


def test_a_server_without_memory_passes_and_the_requests_do_not_ask_for_it():
    post, sent = server()
    rows, reasons = model_state_check.check(post)
    assert reasons == [] and [row["call"] for row in rows] == ["first", "again", "another request", "after another request"]
    assert sent[0] == sent[1] == sent[3] != sent[2] and all("cache_prompt" not in payload and payload["seed"] == 42 for payload in sent)


@pytest.mark.parametrize("behaviour, expected", [
    ({"reuses": lambda seen, prompt: 299 if prompt in seen else 0}, ["work of an earlier call"]),  # equal answers by luck
    ({"reuses": lambda seen, prompt: 120 if seen else 0}, ["work of an earlier call"]),  # only the shared opening
    ({"answer": lambda seen, prompt: prompt + str(prompt in seen)}, ["different answers"]),  # says nothing was reused
    ({"reuses": lambda seen, prompt: 299 if prompt in seen else 0, "answer": lambda seen, prompt: prompt + str(prompt in seen)}, ["different answers", "work of an earlier call"]),
])
def test_a_server_that_remembers_fails(behaviour, expected):
    _, reasons = model_state_check.check(server(**behaviour)[0])
    assert len(reasons) == len(expected) and all(part in reason for part, reason in zip(expected, reasons))


def test_a_server_that_gives_no_account_fails_and_so_does_the_command(monkeypatch, capsys):
    def silent(url, payload):
        return {"choices": [{"message": {"content": "same"}, "finish_reason": "stop"}]}

    monkeypatch.setenv("AMC_LOCAL_MODEL_URL", "http://127.0.0.1:1/v1")
    monkeypatch.setattr(model_state_check, "send", silent)
    assert model_state_check.main() == 1
    shown = json.loads(capsys.readouterr().out)
    assert shown["passed"] is False and "did not report" in shown["reasons"][0]
