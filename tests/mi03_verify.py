"""Verify persisted first returns against the known briefs without executing an arm."""
import json
from pathlib import Path
import sys

from mi03_study import DATA
from app import measurement_integrity
from scripts import wf03_shadow as frozen


def check(item, record):
    row = item["fixture"]
    case, arms, context = row["case"], record["arms"], record["context"]
    assert record["case"] == row["id"] and record["revision"] == item["revision"]
    assert record["input_digest"] == frozen.fingerprint(item)
    assert record["context_digest"] == frozen.fingerprint(context)
    d0, d1 = arms["D0"], arms["D1"]
    sources = {s["source_id"]: s for s in row["source_records"]}
    assert context["role_note"] == row["decision_owner_context"]
    assert context["cta"] == case["cta"]
    for arm in arms.values():
        for key in ("manifest", "brief_digest", "claims", "measurement", "handoff", "schema"):
            assert arm[key] == d0[key]
        assert arm.keys() == d0.keys() and arm["analysis"].keys() == d0["analysis"].keys()
        assert arm["manifest"] == context["manifest"] and arm["brief_digest"] == context["brief_digest"]
        assert {k: list(v) for k, v in arm["studio"].items()} == {k: list(v) for k, v in d0["studio"].items()}
        assert not arm["handoff"]["execution_authorized"] and not arm["measurement"]["execution_authorized"]
    claims = {c["handle"]: c for c in d0["claims"]}
    assert len({c["source"]["source_revision"] for c in claims.values()}) == len(claims) == 4
    for source_id, role in (("S1", "term"), ("S2", "episode"), ("S3", "counter")):
        claim = claims[context["references"][role]]
        assert all(claim[k] == sources[source_id][k] for k in ("wording", "qualifiers"))
    assert d0["measurement"]["status"] == row["measurement_state"]
    contract = d0["measurement"]["contract"]
    if definition := case.get("measurement"):
        assert all(contract[k] == v for k, v in measurement_integrity.terms(definition).items())
        assert contract["digest"] and contract["revision"] and contract["id"]
    else:
        assert contract is None
    if item["revision"] == 2:
        assert set(arms) == {"D0", "D1"}
        return "supplement"
    d2 = arms["D2"]
    analysis, studio = d2["analysis"], d2["studio"]
    assert all(context["references"][k] in {b["handle"] for b in analysis["basis"]} for k in ("episode", "term", "counter"))
    for b in analysis["basis"]:
        claim = claims[b["handle"]]
        assert b["source"] == claim["source"] and b["quote"] == claim["wording"] and b["qualifiers"] == claim["qualifiers"]
    if d1["analysis"]["status"] == "RESEARCH_ONLY":
        assert d1["analysis"]["hypotheses"] == analysis["hypotheses"] and d1["analysis"]["question"] == analysis["question"]
    assert studio["research"]["evidence"] == d0["studio"]["research"]["evidence"]
    assert studio["measurement"]["measurable_action"] == case["cta"]
    visible = json.dumps(studio, ensure_ascii=False)
    if contract:
        assert studio["measurement"]["measurement_method"] == measurement_integrity.statement(contract, case["locale"])
    else:
        assert "no_approved_primary" in visible and "trên lượt vào trang" not in visible
    assert case["cta"] in studio["strategy"]["execution"] and context["role_note"] in studio["strategy"]["execution"]
    assert case["qualifier"] in studio["strategy"]["positioning"]
    if row["coding_template"] is None:
        assert analysis["status"] == "HOLD" and not analysis["switch"] and "phiếu gốc" in studio["strategy"]["execution"]
        return "hold"
    assert len(analysis["switch"]) == len(analysis["hypotheses"]) == 2
    assert all(step["editor_action"] in studio["strategy"]["execution"] for step in analysis["switch"])
    return "conditional"


def main():
    directory = Path(sys.argv[1])
    cases = json.loads((DATA / "known-briefs.json").read_bytes())
    receipts = json.loads((directory / "receipts.json").read_bytes())
    assert len(receipts) == len(cases) == 12 and set(receipts.values()) == {"FIRST_RETURN"}
    for item in cases:
        key = item["fixture"]["id"]
        print(key, check(item, json.loads((directory / (key + ".json")).read_bytes())))


if __name__ == "__main__":
    main()

