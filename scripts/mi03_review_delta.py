"""Regenerate the 20 field comparisons from locked, synthetic first returns. No database or model."""
import hashlib
import json
from pathlib import Path

from scripts.wf03_strategy_revision import _revise

DATA = Path(__file__).resolve().parents[1] / "docs/evaluation/mi-sprint03"
REVIEW = DATA / "revision-21"
SCORE_SHA = "a9741136200413d14e2908c8038656ff9a36c7087071a0dd11260234f4b65902"


def get_field(data, path):
    for part in path.strip("/").split("/"):
        data = data[part]
    return data


def generate():
    raw = (REVIEW / "MI03-REVIEW-SCORES.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SCORE_SHA
    scores = json.loads(raw)
    original = json.loads((DATA / "MANIFEST.json").read_bytes())["sha256_git_blob_bytes"]
    cases = []
    for form in scores["forms"]:
        key = form["case_id"]
        name = "first-returns/" + key + ".json"
        receipt = (DATA / name).read_bytes().replace(b"\r\n", b"\n")
        receipt_sha = hashlib.sha256(receipt).hexdigest()
        assert receipt_sha == original["docs/evaluation/mi-sprint03/" + name]
        record = json.loads(receipt)
        d2 = record["arms"]["D2"]
        candidate = _revise(d2, record["context"], record["card"])
        fields = []
        for edit in form["material_edits"]:
            path = edit["path"]
            before, after = get_field(d2, path), get_field(candidate, path)
            assert before != after
            mirrors = edit.get("mirror_paths_not_double_counted", [])
            assert all(get_field(d2, p) != get_field(candidate, p) for p in mirrors)
            fields.append({"path": path, "mirror_paths": mirrors, "before": before, "after": after})
        assert len(fields) == form["d2_material_edit_count"]
        for keep in ("measurement", "handoff", "claims", "manifest", "brief_digest"):
            assert candidate[keep] == d2[keep]
        cases.append({"case": key, "manifest": d2["manifest"], "first_return_sha256": receipt_sha, "fields": fields,
                      "d21_studio": candidate["studio"], "d21_analysis": candidate["analysis"]})
    assert len(cases) == 8 and sum(len(c["fields"]) for c in cases) == 20
    return {"mode": "Known-case offline editorial projection on original D2 receipts; no fresh authority or qualification score",
            "score_sha256": SCORE_SHA, "cases": cases}


if __name__ == "__main__":
    print(json.dumps(generate(), ensure_ascii=False, indent=2))
