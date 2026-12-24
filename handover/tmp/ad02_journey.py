"""Print what the AD-02 journey evidence says about the edit, signoffs, QA, sharing and the customer edition.

Usage: ad02_journey.py <evidence folder>
"""

import json
import sys
from pathlib import Path

folder = Path(sys.argv[1])


def load(name):
    return json.loads((folder / name).read_text(encoding="utf-8"))


after = load("after-run.json")
edited = load("edited.json")
signoffs = load("signoffs.json")
qa = load("qa-approval.json")
gate = load("share-before-qa.json")
after_qa = load("share-after-qa.json")
edition = load("customer-edition.json")
shared = load("shared.json")
inbox = load("recipient-inbox.json")

print("after-run issues:", after["studio"]["quality_issues"])
print("edited: revision", edited["revision_before"], "->", edited["edited"]["revision"], "| replaced:", edited["replaced"])
print("edited quality issues:", edited["edited"]["quality_issues"])
outcomes = {}
for row in edited["findings"]:
    outcomes.setdefault(row["outcome"], []).append(row["field"])
print("edited findings:", {name: len(fields) for name, fields in outcomes.items()})
print("signoffs refused:", signoffs["refused"], "| signed:", sorted(signoffs["approvals"]))
print("qa approval:", qa["http"], {key: qa["response"].get(key) for key in ("status", "qa_revision", "qa_approved_revision", "title")}, "| terms:", qa["expected_qa_revision"], qa["expected_content_digest"][:16])
print("share before customer edition:", after_qa["http"], after_qa["response"].get("detail"), "| stale:", after_qa["stale_http"])
print("customer edition: revision", edition["revision"], "| issues:", edition["quality_issues"])
outcomes = {}
for row in edition["findings"]:
    outcomes.setdefault(row["outcome"], []).append(row["field"])
print("edition findings:", {name: len(fields) for name, fields in outcomes.items()})
print("customer preview title:", edition["preview"]["title"], "| body chars:", len(edition["preview"]["body"]))
print(edition["preview"]["body"])
review = shared["response"]
print("shared:", shared["http"], {key: review.get(key) for key in ("id", "version", "status", "digest", "deliverable_id", "can_comment", "can_decide", "can_cancel")})
print("digest equals approved:", review["digest"] == shared["expected_content_digest"])
print("recipient inbox:", [{key: row.get(key) for key in ("id", "version", "status", "title")} for row in inbox["inbox"]])
print("recipient opened:", {key: inbox["opened"].get(key) for key in ("status", "digest", "can_comment", "can_decide", "can_cancel")}, "| history:", inbox["opened"].get("history"))
tokens_in = sum(attempt.get("input_tokens", 0) for attempt in after["attempts"])
tokens_out = sum(attempt.get("output_tokens", 0) for attempt in after["attempts"])
print("tokens:", tokens_in, tokens_out)
