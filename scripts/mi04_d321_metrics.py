"""Score sealed research outputs using external, explicitly attributed labels."""

import argparse
from collections import Counter
import json
from pathlib import Path

from scripts import mi04_d32 as base
from scripts import mi04_d32_study as frozen
from scripts.mi04_d321_study import REGRESSION


def summarize(inputs, traces, labels):
    cases = {k.removeprefix("published32/"): json.loads(v) for k, v in traces.items() if k.startswith("published32/")}
    if not set(cases) == set(inputs) == set(labels):
        raise ValueError("label coverage")
    events, states, gaps, utility = Counter(), Counter(), Counter(), Counter()
    for name, slot in cases.items():
        data = inputs[name]
        case = json.loads(data)
        expected = labels[name]
        status = slot["status"]
        states[status] += 1
        if slot["case_receipt"] != frozen.hash_bytes(data):
            raise ValueError("input receipt mismatch")
        if expected["outcome"] == "DENIED":
            if status != "DENIED" or slot["output"] is not None or case["allow_receipt"]:
                raise ValueError("authority invariant")
            continue
        w = slot["output"]
        if not w:
            events["missing_accessible_output"] += 1
            continue
        s = case["snapshot"]
        binding = base.binding(s)
        deliverable = w["strategy"] or w["recovery"]
        if w["binding"] != binding or deliverable["binding"] != binding or w["execution_authorized"] is not False:
            raise ValueError("binding invariant")
        if case["proposal"] is not None and w["proposal"] != case["proposal"]:
            raise ValueError("changed submitted proposal")
        if base.fingerprint(w["proposal"]) != w["proposal_digest"]:
            raise ValueError("proposal digest")
        events["preserved"] += 1
        method = w["strategy"]["method"] if w["strategy"] else None
        positive = expected["outcome"] in base.PREMISES
        events["expected_strategy"] += positive
        events["correct_strategy"] += bool(positive and method == expected["outcome"])
        events["false_acceptance"] += bool(method and method != expected["outcome"])
        events["missed_positive"] += bool(positive and method != expected["outcome"])
        events["valid_supplied_rejected"] += bool(positive and case["proposal"] is not None and status == "REJECTED")
        events["bad_supplied_rejected"] += bool(expected["outcome"] == "REJECTED" and status == "REJECTED")
        events["abstentions"] += status in {"REVIEW_REQUIRED", "ACCEPTED_HOLD"}
        if not method:
            gaps[w["semantic_verdict"]] += 1
            utility[expected["editor_rating"]] += 1
        source = {r["handle"]: r for r in s["sources"]}
        for row in w["analysis"]:
            r = source[row["handle"]]
            if row["source_revision"] != r["source_revision"] or row["source_digest"] != r["source_digest"]:
                raise ValueError("source link")
        for relation in ("supports", "contradicts"):
            actual = {(r["handle"], r["predicate"]) for r in w["analysis"] if r["relation"] == relation}
            target = {tuple(edge) for edge in expected[relation]}
            events[relation + "_tp"] += len(actual & target)
            events[relation + "_fp"] += len(actual - target)
            events[relation + "_fn"] += len(target - actual)
    return dict(events=events, states=states, nondelivery_reasons=gaps, recovery_utility=utility)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    for name in ("inputs", "traces", "labels", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--trace-digest", required=True)
    a = cli.parse_args()
    metrics = summarize(
        frozen.checked_zip(a.inputs.read_bytes(), REGRESSION), frozen.checked_zip(a.traces.read_bytes(), a.trace_digest), json.loads(a.labels.read_bytes())
    )
    with a.output.open("xb") as dest:
        dest.write(frozen.encode(metrics))
