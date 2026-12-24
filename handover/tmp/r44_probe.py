from fastapi import HTTPException  # noqa: F401  (unused; keeps the import style of the suite)
from knowledge_fixtures import accepted, call
from test_workspace_identifier_scope import staged_unit_correction


def test_probe(api):
    owner, s, staged = staged_unit_correction(api)
    reviewer, path = s["commercial_reviewer"], s["path"]
    pending = accepted(api.get(s["marketing"] + "/clarifications", headers=reviewer["headers"]))["items"][0]["proposal"]
    claim = accepted(api.get(path + "/revisions/" + staged["claim"], headers=owner["headers"]))
    own = call(api, reviewer, path, f"/revisions/{staged['claim']}/events", state="approved", expected_digest=claim["digest"], expected_sequence=0, reason="Probe", qualification_revision=pending["qualifications"][0])
    print("OWN-MANDATE-EVENT:", own.status_code, own.text[:200])
