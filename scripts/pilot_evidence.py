"""Offline WF-06 evidence completeness check. No approval or data transmission."""
import json
import sys
from unicodedata import category, normalize

TEXT = ("source_revision", "artifact_revision", "creator", "reviewer", "recipient")
COSTS = ("human_cost_vnd", "compute_cost_vnd", "provider_cost_vnd")
MINUTES = ("manual_minutes", "work_minutes")


def assess(record):
    """Report missing or invalid field names and only fully observed sums."""
    missing = set()
    if record.get("workflow") != "WF-06":
        missing.add("workflow")
    for key in TEXT:
        value = record.get(key)
        if not isinstance(value, str) or not value.strip() or any(category(c).startswith("C") for c in value):
            missing.add(key)
    if not missing.intersection(("creator", "reviewer")):
        creator, reviewer = (normalize("NFKC", record[k]).strip().casefold() for k in ("creator", "reviewer"))
        if creator == reviewer:
            missing.add("reviewer")
    for key in ("reviewed_revision", "used_revision"):
        if "artifact_revision" in missing or record.get(key) != record["artifact_revision"]:
            missing.add(key)
    if record.get("use_confirmed") is not True:
        missing.add("use_confirmed")
    for key in MINUTES + COSTS:
        n = record.get(key)
        if type(n) is not int or n < (1 if key == "manual_minutes" else 0):
            missing.add(key)
    saved = None if missing.intersection(MINUTES) else record["manual_minutes"] - record["work_minutes"]
    total = None if missing.intersection(COSTS) else sum(record[k] for k in COSTS)
    return dict(complete=not missing, missing=sorted(missing), saved_minutes=saved, total_cost_vnd=total)


def _invalid_constant(_value):
    raise ValueError


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def main():
    try:
        record = json.load(sys.stdin, object_pairs_hook=_unique, parse_constant=_invalid_constant)
        if not isinstance(record, dict):
            raise ValueError
    except (ValueError, RecursionError):
        print("Cần một phiếu JSON hợp lệ, không trùng trường.", file=sys.stderr)
        return 2
    result = assess(record)
    print(json.dumps(result, indent=2))
    return 0 if result["complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
