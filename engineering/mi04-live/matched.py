"""Read-only synthetic archive binding for the two matched arms."""

import json
from types import SimpleNamespace
from unittest.mock import patch

from matched_pins import REQUESTS
from receipts import encode, sha
import study
from scripts import wf03_semantic_d31 as candidate


class Profile:
    def __init__(self, arm):
        if arm not in ("A", "B"):
            raise ValueError("invalid_arm")
        self.arm = arm
        self.actor = SimpleNamespace(actor="synthetic-archive-reader")

    def corpus(self, checkout):
        folder = checkout / "docs/evaluation/mi04-d31"
        manifest = (folder / "REVIEW-MANIFEST.json").read_bytes()
        if sha(manifest) != "973ccf2cc752c36fd6b68bf11b461fcfeca633ada43db4bd10b7b3f34b9a1285":
            raise ValueError("candidate_manifest")
        for path, expected in json.loads(manifest)["files"].items():
            if sha((checkout / path).read_bytes()) != expected:
                raise ValueError("candidate_member")
        records = study.corpus(checkout, historical_handoff=checkout / ".mi04-d3-handoff")
        for r in records:
            key = r["case"]
            frozen = json.loads((folder / "requests" / (key + ".json")).read_bytes())
            body = frozen["request"]
            if frozen["case"] != key or sha(encode(body)) != REQUESTS[key] or body["messages"][1] != r["request"]["messages"][1]:
                raise ValueError("matched_request")
            sheet, release = archived_read(r)
            m = r["output"]["manifest"]
            # Only the read port is substituted. Both candidate ticket and acceptance
            # run the pinned implementation. No production actor or DB exists here.
            with patch.object(candidate.d3, "live", return_value=(sheet, release)):
                ticket, built = candidate.prepare(self.actor, m["id"], m["digest"], r["output"]["brief_digest"])
            if built != body:
                raise ValueError("candidate_request_drift")
            r.update(request=body, ticket=ticket)
        if sum(study.gateway.reserve_tokens(r["request"]) for r in records) != 34893:
            raise ValueError("matched_budget")
        return records

    def accept(self, r, raw):
        sheet, release = archived_read(r)
        with patch.object(candidate.d3, "live", return_value=(sheet, release)):
            accepted = candidate.accept_reference(self.actor, r["output"]["brief_digest"], r["ticket"], raw)
        # Usage originates exclusively from the real transport and the study ledger.
        return accepted["result"]

    def tokenizer(self, client, records, context):
        counts = {}
        for r in records:
            body = r["request"]
            messages = body["messages"]
            prompt = client.post("http://127.0.0.1:8080/apply-template", json={"messages": messages}).raise_for_status().json()["prompt"]
            expected = "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages) + "<|im_start|>assistant\n"
            if prompt != expected:
                raise ValueError("chat_template_mismatch")
            data = {"content": prompt, "parse_special": True, "add_special": False}
            tokens = client.post("http://127.0.0.1:8080/tokenize", json=data).raise_for_status().json()["tokens"]
            if not isinstance(tokens, list) or not tokens or any(type(t) is not int or t < 0 for t in tokens):
                raise ValueError("invalid_tokenizer_result")
            if len(tokens) > study.gateway.reserve_tokens(body) or len(tokens) + body["max_tokens"] > context:
                raise ValueError("matched_context")
            counts[r["case"]] = dict(tokens=len(tokens), token_ids_sha256=sha(encode(tokens)), prompt_sha256=sha(prompt.encode()))
        return dict(arm=self.arm, tokenizer=counts)


def archived_read(r):
    sheet, context = study.projection(r)
    cta = r["output"]["result"]["strategy"]["cta"]
    return sheet, dict(objective=context["objective"], buyer_action=context["buyer_action"], cta=cta, requirements=[])
