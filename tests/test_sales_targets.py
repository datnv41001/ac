"""V2-W01: quarterly revenue allocated only to sourced accounts, under independent review."""
from uuid import uuid4

from agency_fixtures import account
from knowledge_fixtures import accepted, revision, scope
from test_icp_profile import Desk, because, part, refused
from test_market_observations import change
from test_quarter_strategy import BREAD, QUARTER

REVENUE = {**BREAD["primary_kpi"], "name": "Doanh thu", "unit": "VND",
           "formula": "Cộng doanh thu các đơn đã xác nhận, trừ hoàn và hủy",
           "baseline": "60000000", "target": "90000000"}


class Targets(Desk):
    """Shared API and browser setup. All approvals and withdrawals go through the application."""

    def __init__(self, api):
        super().__init__(api, "Bakery", "Bánh mì")
        self.admin = self.join("BakeryAdmin", "admin")
        self.source_an = self.source("list-an", "Doanh nghiệp: Công ty An")
        self.first = self.seen(self.source_an)
        self.second = self.seen(self.source("list-binh", "Doanh nghiệp: Công ty Bình"))
        self.who = part("who", because("Quán cà phê có nhu cầu đặt bánh mì", self.first, self.second))
        self.profile = accepted(self.write(self.who))
        accepted(super().approve(self.profile))
        self.basis = accepted(self.strategy(self.profile))
        self.strategies = self.path.removesuffix("/knowledge") + "/quarter-strategies"
        self.strategy_row = self.plan(REVENUE)
        self.url = self.targets_url(self.strategy_row)
        self.allocations = [
            {"team": "Đội Một", "region": "Hà Nội", "observation_id": self.first, "amount_vnd": 30_000_000},
            {"team": "Đội Hai", "region": "Huế", "observation_id": self.second, "amount_vnd": 45_000_000},
        ]

    def plan(self, kpi, revision=0):
        body = {**BREAD, "key": uuid4().hex, "expected_revision": revision, "primary_kpi": kpi}
        row = accepted(self.api.post(self.strategies, headers=self.author["headers"], json=body))
        accept = {"key": uuid4().hex, "expected_revision": row["revision"], "expected_digest": row["digest"]}
        accepted(self.api.post(f"{self.strategies}/{row['id']}/approval", headers=self.owner["headers"], json=accept))
        return row

    def targets_url(self, strategy):
        return f"{self.strategies}/{strategy['id']}/sales-targets"

    def proposal(self, **changes):
        return {"key": uuid4().hex, "expected_revision": 0, "strategy_digest": self.strategy_row["digest"],
                "profile_id": self.profile["id"], "profile_digest": self.profile["digest"],
                "basis_digest": self.basis["basis_digest"], "allocations": self.allocations, **changes}

    def submit(self, body, actor=None):
        return self.api.post(self.url, headers=(actor or self.owner)["headers"], json=body)

    def approve(self, row, actor=None, **changes):
        body = {"key": uuid4().hex, "expected_revision": row["revision"], "expected_digest": row["digest"], **changes}
        return self.api.post(self.url + "/approval", headers=(actor or self.admin)["headers"], json=body)

    def board(self, actor=None):
        return self.api.get(self.url, headers=(actor or self.owner)["headers"])

    def withdraw(self):
        change(self.api, self.owner, self.path, self.source_an, "withdrawn")


def test_quarter_targets_keep_approved_history_until_independent_switch(api):
    d = Targets(api)
    board = accepted(d.board())
    # The marketing budget is 9 million. Sales must allocate against the KPI of 90 million.
    assert (board["quarter"], board["target_vnd"], board["blocked"]) == (QUARTER, 90_000_000, None)
    assert (board["revision"], board["current"], board["history"]) == (0, None, [])
    profile, = board["profiles"]
    assert (profile["id"], profile["digest"], profile["basis_digest"]) == (
        d.profile["id"], d.profile["digest"], d.basis["basis_digest"])
    assert {r["observation_id"]: (r["account"], r["locator"]) for r in profile["accounts"]} == {
        d.first: ("Công ty An", "row 1"), d.second: ("Công ty Bình", "row 1")}

    body = d.proposal()
    first = accepted(d.submit(body))
    assert set(first) == {"revision", "digest"} and first["revision"] == 1
    assert accepted(d.submit(body)) == first
    refused(d.submit({**body, "allocations": d.allocations[:1]}), 409)
    refused(d.submit(d.proposal()), 409)
    draft = accepted(d.board())
    assert draft["current"] is None and not draft["history"][0]["can_approve"]
    proposed, = accepted(d.board(d.admin))["history"]
    assert proposed["status"] == "proposed" and proposed["can_approve"]
    refused(d.approve(first, d.owner), 409)
    refused(d.approve(first, expected_digest="0" * 64), 409)
    assert accepted(d.approve(first)) == first
    current = accepted(d.board())["current"]
    assert (current["assigned_vnd"], current["unallocated_vnd"]) == (75_000_000, 15_000_000)

    # Full replacement. Keep the old territory visible until the second reviewer signs.
    moved = {**d.allocations[0], "region": "Đà Nẵng", "amount_vnd": 90_000_000}
    second = accepted(d.submit(d.proposal(expected_revision=1, allocations=[moved]), d.admin))
    assert second["revision"] == 2 and second["digest"] != first["digest"]
    assert accepted(d.board())["current"]["digest"] == first["digest"]
    refused(d.approve(first), 409)
    assert accepted(d.approve(second, d.owner)) == second
    board = accepted(d.board())
    active, old = board["history"]
    assert (active["status"], old["status"]) == ("approved", "superseded")
    assert board["current"]["digest"] == second["digest"]
    assert (active["assigned_vnd"], active["unallocated_vnd"]) == (90_000_000, 0)
    assert [(r["account"], r["region"]) for r in active["allocations"]] == [("Công ty An", "Đà Nẵng")]
    assert {r["account"]: r["region"] for r in old["allocations"]} == {"Công ty An": "Hà Nội", "Công ty Bình": "Huế"}
    assert all(sum(r["amount_vnd"] for r in item["allocations"]) + item["unallocated_vnd"] == board["target_vnd"]
               for item in board["history"])


def test_targets_require_scoped_sources_staff_and_balanced_amounts(api):
    d = Targets(api)
    outsider = account(api, "OtherOwner")
    for actor in (d.author, d.join("Observer", "viewer"), outsider):
        refused(d.board(actor), 404)
        refused(d.submit(d.proposal(), actor), 404)
    sibling = scope(api, d.owner, "Cửa hàng khác").removesuffix("/knowledge")
    other_url = sibling + d.url.removeprefix(d.path.removesuffix("/knowledge"))
    refused(api.get(other_url, headers=d.owner["headers"]), 404)
    assert api.post(other_url, headers=d.owner["headers"], json=d.proposal()).status_code in (404, 409)

    first, second = d.allocations
    unrelated = d.seen(d.source("outside", "Doanh nghiệp: Công ty khác"))
    refused(d.submit(d.proposal(allocations=[{**first, "observation_id": unrelated}])), 409)
    for field in ("strategy_digest", "profile_digest", "basis_digest"):
        refused(d.submit(d.proposal(**{field: "0" * 64})), 409)
    refused(d.submit(d.proposal(allocations=[first, {**second, "observation_id": d.first}])), 409)
    refused(d.submit(d.proposal(allocations=[first, {**second, "amount_vnd": 60_000_001}])), 409)
    for patch in ({"amount_vnd": 0}, {"amount_vnd": True}, {"amount_vnd": 1.5},
                  {"account": "Công ty tự nhập"}, {"region": "x" * 65}, {"team": "x" * 65}):
        refused(d.submit(d.proposal(allocations=[{**first, **patch}])), 422)
    for rows in ([], [first] * 31):
        refused(d.submit(d.proposal(allocations=rows)), 422)
    assert accepted(d.board())["revision"] == 0
    row = accepted(d.submit(d.proposal()))
    refused(d.approve(row, d.author), 404)
    refused(d.approve(row, outsider), 404)
    assert accepted(d.board())["current"] is None


def test_withdrawal_blocks_current_history_and_replay_claims(api):
    d = Targets(api)
    body = d.proposal()
    first = accepted(d.submit(body))
    key = uuid4().hex
    assert accepted(d.approve(first, key=key)) == first
    pending = accepted(d.submit(d.proposal(expected_revision=1)))
    d.withdraw()
    for actor in (d.admin, d.owner):
        board = accepted(d.board(actor))
        assert board["current"] is None and "Công ty An" not in str(board)
        assert [row["revision"] for row in board["history"]] == [2, 1]
        for row in board["history"]:
            assert row["status"] == "blocked" and not row["can_approve"]
            assert all(r["account"] is None for r in row["allocations"])
    refused(d.approve(pending), 409)
    refused(d.submit(d.proposal(expected_revision=2)), 409)
    assert accepted(d.submit(body)) == accepted(d.approve(first, key=key)) == first
    assert set(first) == {"revision", "digest"}
    assert accepted(d.board())["revision"] == 2


def test_non_revenue_kpi_and_pending_icp_cannot_seed_targets(api):
    d = Targets(api)
    pending = accepted(d.write(d.who, revision=1))
    assert [p["id"] for p in accepted(d.board())["profiles"]] == [d.profile["id"]]
    refused(d.submit(d.proposal(profile_id=pending["id"], profile_digest=pending["digest"])), 409)
    draft = accepted(d.submit(d.proposal()))
    count = d.plan(BREAD["primary_kpi"], revision=1)
    refused(d.approve(draft), 409)
    old = accepted(d.board())
    assert old["blocked"] and old["target_vnd"] is None and old["current"] is None
    d.url = d.targets_url(count)
    board = accepted(d.board())
    assert board["blocked"] and board["target_vnd"] is None and board["history"] == []
    refused(d.submit(d.proposal(strategy_digest=count["digest"])), 409)


def test_only_live_distinct_companies_can_be_assigned_and_source_loss_never_revives_an_older_plan(api):
    d = Targets(api)
    # A separate ICP remains usable when the newer plan's source goes away.
    product = revision(api, d.owner, d.path, "other-item", "product", {"name": "Bánh ngọt"})
    panel = d.source("other-list", "Doanh nghiệp: Công ty Sen", "Doanh nghiệp: CÔNG TY  SEN",
                     "Doanh nghiệp: Công ty Cũ", "Doanh nghiệp: Công ty Mới", product=product)
    sen, alias = d.seen(panel), d.seen(panel, 2)
    stale, undated = d.seen(panel, 3, days=90), d.seen(panel, 4, days=None)
    profile = accepted(d.write(
        part("who", because("Quán có đơn định kỳ", sen, alias)),
        part("who", because("Quán từng đặt hàng", stale)),
        part("who", because("Quán chưa có ngày khảo sát", undated)),
        product=product["id"], product_digest=product["digest"], name="Quán bán bánh ngọt"))
    accepted(Desk.approve(d, profile))
    basis = accepted(d.strategy(profile))
    pin = dict(profile_id=profile["id"], profile_digest=profile["digest"], basis_digest=basis["basis_digest"])
    option = next(p for p in accepted(d.board())["profiles"] if p["id"] == profile["id"])
    assert {a["observation_id"] for a in option["accounts"]} == {sen, alias}
    first, second = d.allocations
    sen_line = {**first, "observation_id": sen}
    for invalid in (stale, undated, alias):
        refused(d.submit(d.proposal(**pin, allocations=[sen_line, {**second, "observation_id": invalid}])), 409)

    old = accepted(d.submit(d.proposal(**pin, allocations=[sen_line])))
    accepted(d.approve(old))
    latest = accepted(d.submit(d.proposal(expected_revision=1)))
    accepted(d.approve(latest))
    assert accepted(d.board())["current"]["digest"] == latest["digest"]
    d.withdraw()
    board = accepted(d.board())
    assert board["current"] is None and "Công ty An" not in str(board)
    lost, earlier = board["history"]
    assert lost["status"] == "blocked" and all(a["account"] is None for a in lost["allocations"])
    assert earlier["status"] == "superseded" and earlier["digest"] == old["digest"]
    assert earlier["allocations"][0]["account"] == "Công ty Sen"
    assert not lost["can_approve"] and not earlier["can_approve"]


def test_picker_limit_cannot_erase_evidence_and_age_alone_can_stop_it(api, monkeypatch):
    from datetime import timedelta

    from app import icp_profile
    from app.knowledge_store import Store

    d = Targets(api)
    first = accepted(d.submit(d.proposal()))
    accepted(d.approve(first))
    pending = accepted(d.submit(d.proposal(expected_revision=1)))
    # Simulate a product beyond the discovery page without constructing 100 unrelated brands.
    monkeypatch.setattr(icp_profile, "PRODUCTS", 0)
    board = accepted(d.board(d.admin))
    assert board["more_profiles"] and board["current"]["digest"] == first["digest"]
    assert board["history"][0]["can_approve"]
    assert board["current"]["by_team"] == {"Đội Một": 30_000_000, "Đội Hai": 45_000_000}
    assert board["current"]["by_region"] == {"Hà Nội": 30_000_000, "Huế": 45_000_000}

    # A still-approved observation with a 30 day window stops supporting claims even without a new command.
    now = Store.now
    monkeypatch.setattr(Store, "now", lambda self: now(self) + timedelta(days=31))
    aged = accepted(d.board(d.admin))
    assert aged["blocked"] is None and aged["current"] is None and "Công ty An" not in str(aged)
    assert all(row["status"] == "blocked" for row in aged["history"])
    refused(d.approve(pending), 409)
