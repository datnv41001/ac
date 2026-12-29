"""V2-R01: a brand can delegate quarterly planning without delegating approval."""
from uuid import UUID, uuid4

from agency_fixtures import account, create
from knowledge_fixtures import accepted
from test_campaign_role_desk import change_fixture_membership
from test_icp_profile import refused
from test_sales_targets import REVENUE, Targets


class Planning(Targets):
    def __init__(self, api):
        super().__init__(api)
        self.viewer = self.join("Planner", "viewer")
        self.planner = self.strategies + "/sales-planner"

    def assign(self, actor, revision=0, by=None, **changes):
        body = {"key": uuid4().hex, "expected_revision": revision, "subject": actor["id"] if actor else None, **changes}
        return self.api.post(self.planner, headers=(by or self.owner)["headers"], json=body)

    def directory(self, actor=None):
        return self.api.get(self.planner, headers=(actor or self.owner)["headers"])

    def grant_id(self, actor):
        return accepted(self.api.get(self.strategies, headers=actor["headers"]))["sales_grant_id"]


def test_only_managers_assign_eligible_staff_and_delegation_stays_inside_one_brand(api):
    d = Planning(api)
    client = d.path.split("/clients/")[1].split("/")[0]
    customer = d.join("External", "client_viewer", client_id=client)
    outsider = account(api, "Outside")
    initial = accepted(d.directory(d.admin))
    assert (initial["revision"], initial["subject"], initial["effective"], initial["history"]) == (0, None, False, [])
    assert {m["id"]: m["role"] for m in initial["members"]} == {d.author["id"]: "editor", d.viewer["id"]: "viewer"}
    assert all(set(m) == {"id", "role"} for m in initial["members"])
    for actor in (d.author, d.viewer, customer, outsider):
        refused(d.directory(actor), 404)
        refused(d.assign(d.viewer, by=actor), 404)
        refused(d.board(actor), 404)
    for actor in (d.owner, d.admin, customer, outsider):
        assert d.assign(actor).status_code in (404, 409)
    assert d.grant_id(d.author) is None

    key = uuid4().hex
    grant = accepted(d.assign(d.author, by=d.admin, key=key))
    assert set(grant) == {"id", "revision"} and grant["revision"] == 1
    assert str(UUID(grant["id"])) == grant["id"]
    assert accepted(d.assign(d.author, by=d.admin, key=key)) == grant
    refused(d.assign(d.viewer, by=d.admin, key=key), 409)
    refused(d.assign(d.viewer), 409)
    assert d.grant_id(d.author) == grant["id"]
    assert d.grant_id(d.viewer) is None and d.grant_id(d.owner) is None
    refused(d.directory(d.author), 404)
    refused(d.assign(None, 1, d.author), 404)
    refused(d.submit(d.proposal(grant_id=grant["id"]), d.viewer), 404)
    refused(d.board(outsider), 404)

    # A real second strategy under the same client isolates the grant, not just an unknown URL.
    sibling = create(api, d.base + "/brands", d.owner, {"client_id": client, "name": "Second bakery"})
    d.strategies = f"{d.base}/clients/{client}/brands/{sibling['id']}/quarter-strategies"
    other = d.plan(REVENUE)
    url = d.targets_url(other)
    assert accepted(api.get(url, headers=d.owner["headers"]))["revision"] == 0
    assert d.grant_id(d.author) is None
    refused(api.get(url, headers=d.author["headers"]), 404)
    body = d.proposal(strategy_digest=other["digest"], grant_id=grant["id"])
    refused(api.post(url, headers=d.author["headers"], json=body), 404)
    assert accepted(d.board(d.author))["grant_id"] == grant["id"]


def test_handoff_keeps_signed_targets_but_disables_pending_work_and_independent_review_still_applies(api):
    d = Planning(api)
    grant = accepted(d.assign(d.viewer))["id"]
    assert d.grant_id(d.viewer) == grant
    refused(d.submit(d.proposal(), d.viewer), 409)
    refused(d.submit(d.proposal(grant_id=str(uuid4())), d.viewer), 409)
    body = d.proposal(grant_id=grant)
    first = accepted(d.submit(body, d.viewer))
    assert accepted(d.submit(body, d.viewer)) == first
    refused(d.submit({**body, "allocations": d.allocations[:1]}, d.viewer), 409)
    refused(d.approve(first, d.viewer), 404)
    refused(d.directory(d.viewer), 404)
    waiting, = accepted(d.board(d.viewer))["history"]
    assert waiting["status"] == "proposed" and not waiting["can_approve"]
    assert accepted(d.board(d.admin))["history"][0]["can_approve"]
    accepted(d.approve(first))
    pending = accepted(d.submit(d.proposal(grant_id=grant, expected_revision=1), d.viewer))

    new = accepted(d.assign(d.author, 1, by=d.admin))
    assert new["revision"] == 2 and new["id"] != grant
    assert d.grant_id(d.viewer) is None and d.grant_id(d.author) == new["id"]
    refused(d.board(d.viewer), 404)
    refused(d.submit(body, d.viewer), 404)
    refused(d.approve(pending), 409)
    stale, prior = accepted(d.board())["history"]
    assert stale["status"] == "blocked" and not stale["can_approve"]
    assert prior["status"] == "approved" and prior["digest"] == first["digest"]
    board = accepted(d.board(d.author))
    assert board["current"]["digest"] == first["digest"] and board["revision"] == 2
    assert [row["revision"] for row in board["history"]] == [1]
    assert grant not in str(board)
    assert "no-store" in d.board(d.author).headers["cache-control"]
    refused(d.submit(d.proposal(grant_id=grant, expected_revision=2), d.author), 409)
    replacement = accepted(d.submit(d.proposal(grant_id=new["id"], expected_revision=2), d.author))
    refused(d.approve(replacement, d.author), 404)
    accepted(d.approve(replacement, d.owner))
    board = accepted(d.board(d.author))
    assert board["current"]["digest"] == replacement["digest"]
    assert [row["revision"] for row in board["history"]] == [3]
    assert [row["revision"] for row in accepted(d.board())["history"]] == [3, 2, 1]
    manager = accepted(d.submit(d.proposal(expected_revision=3), d.admin))
    assert not accepted(d.board(d.author))["history"][0]["can_approve"]
    refused(d.approve(manager, d.admin), 409)
    accepted(d.approve(manager, d.owner))


def test_reappointment_never_reactivates_revoked_request_keys_or_proposals(api):
    d = Planning(api)
    key = uuid4().hex
    original = accepted(d.assign(d.author, key=key))
    proposal = d.proposal(grant_id=original["id"])
    pending = accepted(d.submit(proposal, d.author))
    revoked = accepted(d.assign(None, 1))
    assert revoked["revision"] == 2
    # Replaying the original administrative receipt cannot undo a later revocation.
    assert accepted(d.assign(d.author, key=key)) == original
    assert d.grant_id(d.author) is None and not accepted(d.directory())["effective"]
    refused(d.board(d.author), 404)
    refused(d.submit(proposal, d.author), 404)
    refused(d.approve(pending), 409)

    fresh = accepted(d.assign(d.author, 2))
    assert fresh["id"] != original["id"] and d.grant_id(d.author) == fresh["id"]
    directory = accepted(d.directory())
    assert (directory["revision"], directory["subject"], directory["effective"]) == (3, d.author["id"], True)
    assert [(r["revision"], r["subject"]) for r in directory["history"]] == [
        (3, d.author["id"]), (2, None), (1, d.author["id"])]
    assert all(r["at"] for r in directory["history"])
    refused(d.submit(proposal, d.author), 409)
    refused(d.approve(pending), 409)
    board = accepted(d.board(d.author))
    assert (board["current"], board["revision"], board["history"]) == (None, 1, [])
    refused(d.submit({**proposal, "grant_id": fresh["id"], "expected_revision": 1}, d.author), 409)
    new = accepted(d.submit(d.proposal(grant_id=fresh["id"], expected_revision=1), d.author))
    assert new["revision"] == 2
    accepted(d.approve(new))


def test_membership_change_in_both_directions_invalidates_the_planner_even_if_role_name_matches_again(api):
    d = Planning(api)
    old = accepted(d.assign(d.viewer))["id"]
    body = d.proposal(grant_id=old)
    pending = accepted(d.submit(body, d.viewer))
    for role in ("editor", "viewer"):
        change_fixture_membership(api, d.owner["tenant"], d.viewer["id"], role)
        assert not accepted(d.directory())["effective"] and d.grant_id(d.viewer) is None
        refused(d.board(d.viewer), 404)
        refused(d.submit(body, d.viewer), 404)
        refused(d.approve(pending), 409)
    fresh = accepted(d.assign(d.viewer, 1))["id"]
    assert old != fresh and d.grant_id(d.viewer) == fresh
    refused(d.approve(pending), 409)
    assert accepted(d.board(d.viewer))["history"] == []
    own = accepted(d.submit(d.proposal(grant_id=fresh, expected_revision=1), d.viewer))
    change_fixture_membership(api, d.owner["tenant"], d.viewer["id"], "admin")
    refused(d.approve(own, d.viewer), 409)
    refused(d.approve(own, d.owner), 409)
    assert accepted(d.board(d.viewer))["history"][0]["status"] == "blocked"


def test_sales_planner_observes_source_loss_and_cannot_propose_with_stale_evidence(api):
    d = Planning(api)
    grant = accepted(d.assign(d.author))["id"]
    first = accepted(d.submit(d.proposal(grant_id=grant), d.author))
    accepted(d.approve(first))
    pending = accepted(d.submit(d.proposal(grant_id=grant, expected_revision=1), d.author))
    board = accepted(d.board(d.author))
    assert board["current"]["digest"] == first["digest"]
    assert [r["status"] for r in board["history"]] == ["proposed", "approved"]
    assert "Công ty An" in str(board)
    d.withdraw()
    board = accepted(d.board(d.author))
    assert board["current"] is None and board["history"] == [] and "Công ty An" not in str(board)
    assert d.grant_id(d.author) == grant
    refused(d.submit(d.proposal(grant_id=grant, expected_revision=2), d.author), 409)
    refused(d.approve(pending), 409)
    assert [r["status"] for r in accepted(d.board())["history"]] == ["blocked", "blocked"]


def test_demotion_then_planning_restores_only_target_submission_and_client_scope_ends_it(api):
    from knowledge_fixtures import revision
    from test_quarter_strategy import BREAD

    d = Planning(api)
    actor = d.admin
    private = revision(api, d.owner, d.path, "confidential", "guidelines",
                       {"guidance": "Synthetic supplier terms"}, visibility="restricted")
    raw = d.path + "/revisions/" + private["id"]
    headers = actor["headers"]
    assert accepted(api.get(raw, headers=headers))["data"]["guidance"] == "Synthetic supplier terms"
    key = uuid4().hex
    accepted(d.assign(d.author, by=actor, key=key))
    change_fixture_membership(api, d.owner["tenant"], actor["id"], "viewer")
    refused(d.board(actor), 404)
    refused(d.assign(d.author, by=actor, key=key), 404)

    grant = accepted(d.assign(actor, 1))["id"]
    proposal = d.proposal(grant_id=grant)
    pending = accepted(d.submit(proposal, actor))
    assert accepted(d.board(actor))["history"][0]["digest"] == pending["digest"]
    refused(d.assign(d.author, by=actor, key=key), 404)
    refused(d.directory(actor), 404)
    refused(d.approve(pending, actor), 404)
    refused(api.get(raw, headers=headers), 404)
    refused(api.get(raw + "/events", headers=headers), 404)
    strategy = accepted(api.get(d.strategies, headers=headers))
    assert strategy["sales_grant_id"] == grant and not strategy["can_write"] and not strategy["can_approve"]
    body = {**BREAD, "primary_kpi": REVENUE, "key": uuid4().hex, "expected_revision": 1}
    refused(api.post(d.strategies, headers=headers, json=body), 404)

    # The same user, session and client. The staff assignment cannot follow the user into client access.
    client = d.path.split("/clients/")[1].split("/")[0]
    result = api.put(d.base + "/members/" + actor["id"] + "/client-scope",
                     headers=d.owner["headers"], json={"client_id": client})
    assert result.status_code == 200, result.text
    assert not accepted(d.directory())["effective"]
    refused(d.board(actor), 404)
    refused(d.submit(proposal, actor), 404)
    refused(d.approve(pending, d.owner), 409)
