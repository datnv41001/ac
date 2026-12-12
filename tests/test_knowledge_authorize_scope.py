"""Matrix row 3, the knowledge authorize route: a snapshot of another scope named in the body cannot be authorized here."""

from agency_fixtures import account
from knowledge_fixtures import accepted, bundle, call, scope


def lab(api, name):
    """One tenant with a knowledge scope that holds a current preview its owner can queue."""
    owner = account(api, name)
    path = scope(api, owner, name + " scope")
    _, _, _, _, preview = bundle(api, owner, path)
    return owner, path, preview


def queue(api, owner, path, snapshot):
    return call(api, owner, path, "/authorize", operation="queue", snapshot_id=snapshot["id"], digest=snapshot["digest"])


def test_snapshot_of_another_scope_cannot_be_authorized_here(api):
    first, second = lab(api, "KnowledgeOne"), lab(api, "KnowledgeTwo")
    # Another tenant's preview, named under this tenant's scope: refused in both directions.
    for (owner, path, _), (_, _, foreign) in ((first, second), (second, first)):
        refused = queue(api, owner, path, foreign)
        # A wrong digest gets the very same answer: the scope check runs before any content check.
        wrong = call(api, owner, path, "/authorize", operation="queue", snapshot_id=foreign["id"], digest="0" * 64)
        assert (refused.status_code, wrong.status_code) == (404, 404) and wrong.json() == refused.json()
        assert api.get(path + "/snapshots/" + foreign["id"], headers=owner["headers"]).status_code == 404
    # This tenant's own preview, named under another client and brand of the same tenant: refused as well.
    owner, path, own = first
    assert queue(api, owner, scope(api, owner, "KnowledgeOne other brand"), own).status_code == 404
    # Control: each owner queues its own preview under its own scope and can read the receipt there.
    for owner, path, own in (first, second):
        receipt = accepted(queue(api, owner, path, own))
        assert api.get(path + "/receipts/" + receipt["id"], headers=owner["headers"]).status_code == 200
