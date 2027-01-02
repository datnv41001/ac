"""Summarise repeated first returns of the Strategy workflow on one brief content.

Pure. ``summarise`` reads the facts the stability journey saved for each run (``run-<n>.json``) and returns counts,
rates and ranges. It judges nothing: a reader compares the numbers with the acceptance text of the item.

Usage, from the repository root:
  python scripts/strategy_stability.py --evidence <folder> --out <summary.json>
"""

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

if __package__:
    from .field_order import order_counts
else:
    from field_order import order_counts

OPEN_OUTCOME = "unresolved"  # a statement no specialist has resolved and no editor replaced


def request_digests(body):
    """Two digests of one model request: the messages alone, and the whole body with schema and settings."""
    whole = json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    messages = json.dumps(body.get("messages"), sort_keys=True, ensure_ascii=False).encode("utf-8")
    return {"input_digest": hashlib.sha256(messages).hexdigest(), "request_digest": hashlib.sha256(whole).hexdigest()}


def _spread(values):
    values = sorted(values)
    if not values:
        return {"n": 0, "min": None, "mean": None, "max": None}
    return {"n": len(values), "min": values[0], "mean": round(sum(values) / len(values), 3), "max": values[-1]}


def _rate(part, whole):
    return round(part / whole, 3) if whole else None


def _tokens(attempts, key):
    return sum(attempt.get(key) or 0 for attempt in attempts)


def _needs_edit(run):
    """The product's own review asks for work before signoff: a quality issue or a statement nobody resolved."""
    return bool((run.get("studio") or {}).get("quality_issues")) or any(finding.get("outcome") == OPEN_OUTCOME for finding in run.get("findings") or [])


def summarise(runs):
    """Pure summary of repeated first returns: what came back, at what cost, and how far the runs agree."""
    done = [run for run in runs if run.get("run") and run["run"].get("state") == "awaiting_qa" and run["run"].get("deliverable_id")]
    attempts = [attempt for run in runs for attempt in run.get("attempts") or []]
    skills = sorted({attempt["skill"] for attempt in attempts})
    issues = [issue for run in done for issue in (run.get("studio") or {}).get("quality_issues") or []]
    findings = [(run["number"], finding) for run in done for finding in run.get("findings") or []]
    last = []  # per completed run, the last output of each skill as JSON text
    for run in done:
        outputs = {}
        for attempt in run.get("attempts") or []:
            if isinstance(attempt.get("raw_output"), dict) and attempt["raw_output"]:
                outputs[attempt["skill"]] = attempt["raw_output"]
        last.append({(skill, field): json.dumps(value, sort_keys=True, ensure_ascii=False) for skill, raw in outputs.items() for field, value in raw.items()})
    keys = sorted({key for fields in last for key in fields})
    # A provider may put free text in an unexpected key. Mask all labels for that skill so
    # re-serialization of raw_output cannot misalign indexes. Compare the original keys as before.
    masked = set()
    orders = {skill: set() for skill in skills}
    for attempt in attempts:
        measured = attempt.get("field_order")
        if not isinstance(measured, dict):
            continue
        request, output = measured.get("request"), measured.get("output")
        if isinstance(request, list) and all(type(i) is int for i in request):
            orders[attempt["skill"]].add(tuple(request))
        if isinstance(output, list) and -1 in output:
            masked.add(attempt["skill"])
    distinct = {}
    for index, (skill, field) in enumerate(keys):
        label = f"field_{index}" if skill in masked else field
        distinct[f"{skill}.{label}"] = len({fields.get((skill, field)) for fields in last})

    def versions(key):
        return {skill: len({attempt.get(key) for attempt in attempts if attempt["skill"] == skill}) for skill in skills}

    inputs = versions("input_digest")
    return {
        "runs": len(runs),
        "states": dict(sorted(Counter((run.get("run") or {}).get("state") or "not_returned" for run in runs).items())),
        "completed": len(done),
        "completion_rate": _rate(len(done), len(runs)),
        "attempts": len(attempts),
        "field_order": order_counts(attempts),
        "request_order_versions": {skill: len(values) for skill, values in orders.items()},
        "failed_attempts": sum(1 for attempt in attempts if not attempt.get("reported")),
        "tokens": {
            "in": _tokens(attempts, "input_tokens"),
            "out": _tokens(attempts, "output_tokens"),
            "per_run": [{"number": run["number"], "in": _tokens(run.get("attempts") or [], "input_tokens"), "out": _tokens(run.get("attempts") or [], "output_tokens")}
                        for run in runs],
        },
        "latency_s": {
            "per_call": _spread(attempt["seconds"] for attempt in attempts if attempt.get("seconds") is not None),
            "per_skill": {skill: _spread(a["seconds"] for a in attempts if a["skill"] == skill and a.get("seconds") is not None) for skill in skills},
            "per_run": _spread(run["runtime_s"] for run in runs if run.get("runtime_s") is not None),
        },
        "review": {
            "needs_edit": sum(1 for run in done if _needs_edit(run)),
            "needs_edit_rate": _rate(sum(1 for run in done if _needs_edit(run)), len(done)),
            "quality_issues": len(issues),
            "quality_issue_reasons": dict(sorted(Counter(issue.get("reason") for issue in issues).items())),
            "findings_by_outcome": dict(sorted(Counter(finding.get("outcome") for _, finding in findings).items())),
            "runs_with_open_findings": sorted({number for number, finding in findings if finding.get("outcome") == OPEN_OUTCOME}),
            # Staff fields whose first-return text already equals the Studio's own suggestion pass review as they are.
            "fields_equal_to_studio_suggestion": {str(run["number"]): len(run.get("editorial_fields") or []) for run in done},
            "staff_fields": sorted({run["staff_fields"] for run in done if run.get("staff_fields") is not None}),
        },
        "agreement": {
            "input_versions": inputs,
            "request_versions": versions("request_digest"),
            "same_input_in_every_run": len(done) > 1 and bool(inputs) and all(count == 1 for count in inputs.values()),
            "fields": len(keys),
            "distinct_values": distinct,
            "same_in_every_run": sorted(name for name, count in distinct.items() if count == 1),
            "identical_returns": len(done) > 1 and bool(keys) and all(count == 1 for count in distinct.values()),
        },
        "model_values_in_preview": sum(len(run.get("model_values_in_preview") or []) for run in runs),
    }


def gate(briefs):
    """The input gate of AD-46 over ``{brief: (summary, projections)}``.

    The sentence: every brief gives one input version in all three roles, and F1 is the description and F2 the price.
    ``passed`` says that sentence and no more. Whether the model also returned the same text is printed beside it.
    """
    out = {}
    for key, (summary, projections) in briefs.items():
        inputs = summary["agreement"]["input_versions"]
        out[key] = {
            "runs": summary["runs"],
            "completed": summary["completed"],
            "input_versions": inputs,
            "one_input_version": summary["agreement"]["same_input_in_every_run"] and len(inputs) == 3,
            "facts_numbered_as_listed": bool(projections) and all(
                [(fact["id"], fact["category"]) for fact in projection] == [("F1", "description"), ("F2", "price")] for projection in projections),
            "identical_returns": summary["agreement"]["identical_returns"],
        }
    return {"briefs": out, "passed": bool(out) and all(part["one_input_version"] and part["facts_numbered_as_listed"] for part in out.values()),
            "identical_returns": bool(out) and all(part["identical_returns"] for part in out.values())}


def _merge_counters(counters):
    return dict(sorted(sum((Counter(counter) for counter in counters), Counter()).items()))


def _merge_spreads(spreads):
    """One spread of several spreads that no longer hold their values; the mean is weighted by count."""
    spreads = list(spreads)
    count = sum(part["n"] for part in spreads)
    if not count:
        return {"n": 0, "min": None, "mean": None, "max": None}
    return {"n": count, "min": min(part["min"] for part in spreads), "mean": round(sum(part["mean"] * part["n"] for part in spreads) / count, 3),
            "max": max(part["max"] for part in spreads)}


def aggregate(summaries):
    """Pure totals over several briefs, each already summarised by ``summarise``. It makes no composite score."""
    per_run = [entry for summary in summaries for entry in summary["tokens"]["per_run"]]
    needs_edit = sum(summary["review"]["needs_edit"] for summary in summaries)
    agreement = [summary["agreement"] for summary in summaries]
    return {
        "briefs": len(summaries),
        "field_order": {
            status: sum(summary.get("field_order", {"unavailable": summary["attempts"]}).get(status, 0)
                        for summary in summaries)
            for status in ("match", "mismatch", "unavailable")
        },
        "runs": sum(summary["runs"] for summary in summaries),
        "completed": sum(summary["completed"] for summary in summaries),
        "completion_rate": _rate(sum(summary["completed"] for summary in summaries), sum(summary["runs"] for summary in summaries)),
        "attempts": sum(summary["attempts"] for summary in summaries),
        "failed_attempts": sum(summary["failed_attempts"] for summary in summaries),
        "briefs_with_one_input_version": sum(1 for part in agreement if part["same_input_in_every_run"]),
        "briefs_with_identical_returns": sum(1 for part in agreement if part["identical_returns"]),
        "needs_edit": needs_edit,
        "needs_edit_rate": _rate(needs_edit, sum(summary["completed"] for summary in summaries)),
        "quality_issue_reasons": _merge_counters(summary["review"]["quality_issue_reasons"] for summary in summaries),
        "findings_by_outcome": _merge_counters(summary["review"]["findings_by_outcome"] for summary in summaries),
        "fields_equal_to_studio_suggestion": sum(sum(summary["review"]["fields_equal_to_studio_suggestion"].values()) for summary in summaries),
        "model_values_in_preview": sum(summary["model_values_in_preview"] for summary in summaries),
        "tokens": {
            "in": sum(summary["tokens"]["in"] for summary in summaries),
            "out": sum(summary["tokens"]["out"] for summary in summaries),
            "per_run": {key: _spread(entry[key] for entry in per_run) for key in ("in", "out")},
        },
        "latency_s": {
            "per_call": _merge_spreads(summary["latency_s"]["per_call"] for summary in summaries),
            "per_run": _merge_spreads(summary["latency_s"]["per_run"] for summary in summaries),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="summary file, outside the repository")
    parser.add_argument("--briefs", action="store_true", help="aggregate every summary-*.json of the folder instead of its runs")
    args = parser.parse_args()
    if args.briefs:
        summaries = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(args.evidence.glob("summary-*.json"))]
        if not summaries:
            sys.exit("no summary-*.json in " + str(args.evidence))
        result = aggregate(summaries)
        args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({key: result[key] for key in ("briefs", "runs", "completed", "completion_rate", "attempts", "failed_attempts", "needs_edit")}), "|", args.out)
        return
    files = sorted(args.evidence.glob("run-*.json"), key=lambda path: int(re.search(r"(\d+)", path.stem).group(1)))
    if not files:
        sys.exit("no run-<n>.json in " + str(args.evidence))
    summary = summarise([json.loads(path.read_text(encoding="utf-8")) for path in files])
    args.out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({key: summary[key] for key in ("runs", "completed", "completion_rate", "attempts", "failed_attempts")}), "|", args.out)


if __name__ == "__main__":
    main()
