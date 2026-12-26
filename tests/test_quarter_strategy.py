"""WF-04: a quarter strategy with one primary KPI, and campaign plans that are not approved without a complete one."""
from datetime import date, timedelta
from uuid import uuid4

import pytest

from app import campaign_planner, quarter_strategy
from app.models import utcnow
from agency_fixtures import create
from c3_fixtures import capture
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted, revision
from test_claim_desk import reader
from test_skill_packages import remove

BOX, PUMP = CASES


def quarter_end(day):
    first = date(day.year, 3 * ((day.month - 1) // 3) + 1, 1)
    return (first + timedelta(days=95)).replace(day=1) - timedelta(days=1)


# The quarter after the running one, so that no test depends on the day it runs.
END = quarter_end(quarter_end(utcnow().date()) + timedelta(days=1))
QUARTER = f"{END.year}-Q{(END.month + 2) // 3}"
BREAD = {
    "quarter": QUARTER,
    "goal": "Để các quán cà phê quanh chợ lấy bánh mì đều hằng ngày.",
    "chosen": {"name": "Giao mẫu tận quán vào sáng sớm", "reason": "Chủ quán chỉ có mặt trước giờ mở cửa."},
    "rejected": [{"name": "Phát tờ rơi ở chợ", "why_not": "Không tới được người đặt hàng của quán."}],
    "budget": {"low": {"amount_vnd": 6_000_000, "buys": "Giao mẫu 20 quán"}, "base": {"amount_vnd": 9_000_000, "buys": "Giao mẫu 40 quán"},
               "high": {"amount_vnd": 15_000_000, "buys": "Giao mẫu 40 quán và thêm một người giao"}},
    "primary_kpi": {"name": "Số quán đặt bánh mỗi tuần", "unit": "quán", "formula": "Đếm số quán có ít nhất một đơn trong 7 ngày",
                    "baseline": "8", "baseline_source": "Sổ giao hàng tuần trước", "target": "25", "due": END.isoformat()},
}
LAB = {
    "quarter": QUARTER,
    "goal": "Thêm trường đặt lịch hiệu chuẩn thiết bị thí nghiệm trước kỳ thi.",
    "chosen": {"name": "Hội thảo nhỏ tại trường", "reason": "Giáo viên muốn thử quy trình trước khi đặt lịch."},
    "rejected": [{"name": "Quảng cáo tìm kiếm", "why_not": "Rất ít người tìm dịch vụ này."}, {"name": "Giảm giá đồng loạt", "why_not": "Không gỡ được lo ngại về quy trình."}],
    "budget": {"low": {"amount_vnd": 0, "buys": "Hai buổi do nhân viên sẵn có dẫn"}, "base": {"amount_vnd": 20_000_000, "buys": "Sáu buổi"},
               "high": {"amount_vnd": 32_500_000, "buys": "Mười buổi và bộ dụng cụ mẫu"}},
    "primary_kpi": {"name": "Tỷ lệ trường đặt lịch sau hội thảo", "unit": "%", "formula": "Số trường đặt lịch chia cho số trường dự",
                    "baseline": "0", "baseline_source": "Chưa từng làm hội thảo", "target": "37.5", "due": (END - timedelta(days=14)).isoformat()},
}


class Desk:
    """One brand of the agency fixture and the people who work on its strategy and its campaign plans."""

    def __init__(self, api, agency):
        self.api, (self.owner, self.base, ((self.customer, scoped), (self.other, _))) = api, agency
        self.campaign, self.client = next(iter(scoped["campaigns"])), next(iter(scoped["clients"]))
        self.brands = {c["id"]: c["brand_id"] for c in accepted(api.get(self.base + "/campaigns", headers=self.owner["headers"]))}
        self.brand = self.brands[self.campaign]
        self.path = f"{self.base}/clients/{self.client}/brands/{self.brand}/quarter-strategies"
        self.engine = self.base + "/campaigns/" + self.campaign + "/engine"

    def post(self, actor, path, **body):
        return self.api.post(path, headers=actor["headers"], json={"key": uuid4().hex, **body})

    def propose(self, actor, content, expected=0, **changes):
        return self.post(actor, self.path, **{**content, "expected_revision": expected, **changes})

    def approve(self, actor, row, **changes):
        return self.post(actor, f"{self.path}/{row['id']}/approval", **{"expected_revision": row["revision"], "expected_digest": row["digest"], **changes})

    def rows(self, actor=None):
        return accepted(self.api.get(self.path, headers=(actor or self.owner)["headers"]))["strategies"]

    def plan(self, snaps, expected=0, **more):
        body = {"expected_revision": expected, "manifest_ids": [s["id"] for s in snaps], "duration_days": 21, "budget_vnd": 700000, **more}
        return self.post(self.owner, self.engine + "/plans", **body)

    def sign(self, plan):
        return self.post(self.owner, f"{self.engine}/plans/{plan['id']}/approve", expected_digest=plan["digest"])

    def planner(self):
        return accepted(self.api.get(self.engine + "/planner", headers=self.owner["headers"]))

    def inputs(self, case):
        return prepare_inputs(self.api, self.owner, self.customer, self.client, self.brand, self.campaign, case)


@pytest.fixture
def desk(api, agency):
    return Desk(api, agency)


@pytest.mark.parametrize("case,gone,named", [(BOX, ("kpi_baseline",), ("baseline",)), (PUMP, ("kpi_target",), ("target",)),
                                             (PUMP, ("kpi_baseline", "kpi_target"), ("baseline", "target"))])
def test_a_plan_without_a_complete_primary_kpi_is_not_approved(desk, case, gone, named):
    snaps, setup = desk.inputs(case | dict.fromkeys(gone))
    plan = accepted(desk.plan(snaps))
    refused = desk.sign(plan)
    assert refused.status_code == 409
    assert case["kpi"] in refused.json()["detail"]
    assert [part for part in ("baseline", "target") if f"no {part}" in refused.json()["detail"]] == list(named)
    seen = desk.planner()
    assert seen["active"] is None and seen["proposed"]["id"] == plan["id"]  # the draft stays, nothing was commissioned
    assert desk.api.get(desk.base + "/campaigns/" + desk.campaign + "/sandbox", headers=desk.owner["headers"]).json()["work_units"] == []

    # The way out: the missing numbers go into the catalog record, and the same briefs carry the new KPI.
    known = accepted(desk.api.get(setup["path"] + "/revisions/" + setup["params"]["kpi"], headers=desk.owner["headers"]))["data"]
    whole = revision(desk.api, desk.owner, setup["path"], "north-star-measured", "kpi", known | {"baseline": "3", "target": "9.5"})
    renewed = [capture(desk.api, desk.owner, setup | {"params": setup["params"] | {"key": uuid4().hex, "kpi": whole["id"], "workflow": c["workflow"],
               "target": {"campaign_id": desk.campaign, "brief_id": c["brief_id"]}}}) for c in seen["choices"]]
    second = accepted(desk.plan(renewed, 1))
    accepted(desk.sign(second))
    kpi = desk.planner()["active"]["primary_kpi"]
    assert (kpi["id"], kpi["digest"], kpi["name"], kpi["baseline"], kpi["target"]) == (whole["id"], whole["digest"], case["kpi"], "3", "9.5")
    assert kpi["formula"] == known["method"] and kpi["due_day"] == 21


def test_a_plan_approved_before_the_rule_stays_readable_and_a_waiting_one_is_held_to_it(desk, monkeypatch):
    snaps, _ = desk.inputs(BOX | {"kpi_target": None})
    with monkeypatch.context() as before:  # the server as it was: no KPI in the plan, no check at its approval
        before.setattr(campaign_planner, "bind_plan", lambda store, plan, manifest, pin: plan)
        before.setattr(campaign_planner, "check_plan", lambda store, plan, manifest: None)
        old = accepted(desk.plan(snaps))
        accepted(desk.sign(old))
        waiting = accepted(desk.plan(snaps, 1, duration_days=28))
    assert "primary_kpi" not in old and "primary_kpi" not in waiting
    assert "no target" in desk.sign(waiting).json()["detail"]
    active = desk.planner()["active"]
    assert (active["id"], active["digest"], active["status"]) == (old["id"], old["digest"], "approved")
    for part in ("production", "tasks", "content-pack"):
        assert desk.api.get(f"{desk.engine}/plans/{old['id']}/{part}", headers=desk.owner["headers"]).status_code == 200


@pytest.mark.parametrize("content", [BREAD, LAB], ids=["bakery", "laboratory"])
def test_a_quarter_strategy_is_approved_by_somebody_else_on_its_exact_revision(desk, content):
    writer, approver = reader(desk.api, desk.owner, "admin"), reader(desk.api, desk.owner, "admin")
    draft = accepted(desk.propose(writer, content))
    assert (draft["revision"], draft["rejected"], draft["budget"]) == (1, content["rejected"], content["budget"])
    own = desk.approve(writer, draft)
    assert own.status_code == 409 and "Another approver" in own.json()["detail"]
    second = accepted(desk.propose(writer, content, 1, goal="Mục tiêu viết lại."))
    assert desk.approve(approver, draft).status_code == 409  # a newer revision waits
    assert desk.approve(approver, second, expected_digest=draft["digest"]).status_code == 409
    assert desk.approve(approver, second, expected_revision=1).status_code == 409
    signed = {"key": uuid4().hex, "expected_revision": 2, "expected_digest": second["digest"]}
    url = f"{desk.path}/{second['id']}/approval"
    assert desk.api.post(url, headers=writer["headers"], json=signed).status_code == 409  # the same words from the author change nothing
    first_answer = accepted(desk.api.post(url, headers=approver["headers"], json=signed))
    assert accepted(desk.api.post(url, headers=approver["headers"], json=signed)) == first_answer
    rows = desk.rows()
    assert [(r["revision"], r["status"]) for r in rows] == [(2, "approved"), (1, "superseded")]
    assert (rows[0]["author"], rows[0]["approval"]["actor"], rows[0]["digest"]) == (writer["id"], approver["id"], second["digest"])
    # The approved revision holds while the next one is only a proposal.
    sent = {"key": uuid4().hex, **content, "expected_revision": 2}
    third = accepted(desk.api.post(desk.path, headers=approver["headers"], json=sent))
    assert accepted(desk.api.post(desk.path, headers=approver["headers"], json=sent)) == third
    assert desk.api.post(desk.path, headers=approver["headers"], json=sent | {"goal": "Nội dung khác."}).status_code == 409
    assert [r["status"] for r in desk.rows()] == ["proposed", "approved", "superseded"]


@pytest.mark.parametrize("part,word", [("name", "no name"), ("unit", "no unit"), ("formula", "no formula"), ("baseline", "no baseline"),
                                       ("baseline_source", "no source of the baseline"), ("target", "no target"), ("due", "no date")])
def test_a_strategy_with_a_gap_in_its_primary_kpi_is_saved_and_not_approved(desk, part, word):
    writer = reader(desk.api, desk.owner, "editor")
    draft = accepted(desk.propose(writer, BREAD, primary_kpi={k: v for k, v in BREAD["primary_kpi"].items() if k != part}))
    assert desk.rows()[0]["missing_kpi_parts"] == [part]
    refused = desk.approve(desk.owner, draft)
    assert refused.status_code == 409 and refused.json()["detail"].endswith("is incomplete: " + word)
    assert desk.rows()[0]["status"] == "proposed"


def test_the_date_of_the_primary_kpi_is_still_to_come_when_it_is_approved(desk, monkeypatch):
    row, due = accepted(desk.propose(reader(desk.api, desk.owner, "editor"), LAB)), date.fromisoformat(LAB["primary_kpi"]["due"])
    monkeypatch.setattr(quarter_strategy, "plan_day", lambda now: due + timedelta(days=1))
    assert "coming day" in desk.approve(desk.owner, row).json()["detail"]
    monkeypatch.setattr(quarter_strategy, "plan_day", lambda now: due)
    accepted(desk.approve(desk.owner, row))


def test_what_a_strategy_must_say_is_checked_before_it_is_saved(desk):
    first = date(END.year, END.month - 2, 1)
    for due in (first - timedelta(days=1), END + timedelta(days=1)):  # outside the quarter
        row = accepted(desk.propose(reader(desk.api, desk.owner, "editor"), BREAD, len(desk.rows()), primary_kpi=BREAD["primary_kpi"] | {"due": due.isoformat()}))
        assert "inside the quarter" in desk.approve(desk.owner, row).json()["detail"]
    kept, budget = len(desk.rows()), BREAD["budget"]
    for wrong in ({"rejected": []}, {"rejected": [{"name": "Phát tờ rơi"}]}, {"rejected": [{"name": " giao mẫu tận quán  vào sáng sớm", "why_not": "Trùng"}]},
                  {"budget": {k: budget[k] for k in ("low", "base")}}, {"budget": budget | {"high": budget["low"]}},
                  {"budget": budget | {"low": budget["low"] | {"amount_vnd": 1.5}}}, {"quarter": "2027-Q5"},
                  {"quarter": QUARTER[:2] + "".join(chr(0x660 + int(c)) for c in QUARTER[2:4]) + QUARTER[4:]},  # the same quarter in other digits would be a second strategy for it
                  {"rejected": [{"name": "Phát tờ rơi", "why_not": "\u200b"}]}, {"rejected": [{"name": BREAD["chosen"]["name"] + "\u200b", "why_not": "Trùng"}]},
                  {"primary_kpi": BREAD["primary_kpi"] | {"baseline_source": "\u2060"}},
                  {"primary_kpi": [BREAD["primary_kpi"], LAB["primary_kpi"]]}, {"second_primary_kpi": LAB["primary_kpi"]},
                  {"primary_kpi": BREAD["primary_kpi"] | {"due": f"{END.year}-02-30"}}):
        assert desk.propose(desk.owner, BREAD, kept, **wrong).status_code == 422, wrong
    assert desk.propose(desk.owner, BREAD, kept - 1).status_code == 409
    assert len(desk.rows()) == kept


def test_only_the_team_of_the_brand_reads_and_decides(desk):
    editor, viewer = reader(desk.api, desk.owner, "editor"), reader(desk.api, desk.owner, "viewer")
    row = accepted(desk.propose(editor, LAB))
    assert desk.approve(editor, row).status_code == 404
    assert desk.propose(viewer, LAB, 1).status_code == desk.approve(viewer, row).status_code == 404
    assert [r["id"] for r in desk.rows(viewer)] == [row["id"]]
    for outsider in (desk.other, desk.customer):
        assert desk.api.get(desk.path, headers=outsider["headers"]).status_code == 404
        assert desk.approve(outsider, row).status_code == 404
    stranger = create(desk.api, desk.base + "/clients", desk.owner, {"name": "Tiệm hoa Sớm Mai"})["id"]
    flowers = create(desk.api, desk.base + "/brands", desk.owner, {"client_id": stranger, "name": "Hoa Sớm Mai"})["id"]
    home = f"{desk.other['tenant']}/clients/{desk.client}/brands/{desk.brand}"
    for place in (f"{desk.owner['tenant']}/clients/{stranger}/brands/{flowers}", f"{desk.owner['tenant']}/clients/{stranger}/brands/{desk.brand}"):
        answer = desk.post(desk.owner, f"/api/tenants/{place}/quarter-strategies/{row['id']}/approval", expected_revision=1, expected_digest=row["digest"])
        assert answer.status_code == 404
    assert desk.post(desk.other, f"/api/tenants/{home}/quarter-strategies/{row['id']}/approval", expected_revision=1, expected_digest=row["digest"]).status_code == 404
    elsewhere = f"/api/tenants/{desk.owner['tenant']}/clients/{stranger}/brands/{flowers}/quarter-strategies"
    assert accepted(desk.api.get(elsewhere, headers=desk.owner["headers"]))["strategies"] == []
    accepted(desk.approve(desk.owner, row))
    # A plan of this brand cannot name the approved strategy of another brand.
    theirs = accepted(desk.post(editor, elsewhere, **LAB, expected_revision=0))
    accepted(desk.post(desk.owner, f"{elsewhere}/{theirs['id']}/approval", expected_revision=1, expected_digest=theirs["digest"]))
    snaps, _ = desk.inputs(PUMP)
    assert desk.plan(snaps, quarter_strategy={"id": theirs["id"], "digest": theirs["digest"]}).status_code == 404


def test_a_plan_does_not_serve_a_quarter_that_is_over(desk, monkeypatch):
    snaps, _ = desk.inputs(BOX)
    row = accepted(desk.propose(reader(desk.api, desk.owner, "editor"), BREAD))
    accepted(desk.approve(desk.owner, row))
    served = {"quarter_strategy": {"id": row["id"], "digest": row["digest"]}}
    monkeypatch.setattr(quarter_strategy, "plan_day", lambda now: END)
    plan = accepted(desk.plan(snaps, **served))
    monkeypatch.setattr(quarter_strategy, "plan_day", lambda now: END + timedelta(days=1))
    for refused in (desk.sign(plan), desk.plan(snaps, 1, **served)):
        assert refused.status_code == 409 and "quarter of this strategy is over" in refused.json()["detail"]


def test_a_customer_profile_with_a_restricted_source_serves_the_editor_too(desk):
    _, setup = desk.inputs(BOX)
    editor = reader(desk.api, desk.owner, "editor")
    kpi = accepted(desk.api.get(f"{setup['path']}/revisions/{setup['params']['kpi']}", headers=desk.owner["headers"]))["data"]
    sheet = accepted(desk.api.get(f"{setup['path']}/revisions/{kpi['source']}", headers=desk.owner["headers"]))["data"]
    study = revision(desk.api, desk.owner, setup["path"], "customer-study", "source", sheet | {"document": "Phỏng vấn chủ quán"}, "restricted")
    known = revision(desk.api, desk.owner, setup["path"], "interviewed-owners", "segment",
                     {"name": "Chủ quán đã phỏng vấn", "description": "Đặt bánh theo tuần", "basis": "fact", "source": study["id"]}, "internal")
    row = accepted(desk.propose(editor, BREAD, audience=known["id"]))
    assert [r["audience_holds"] for r in desk.rows(editor)] == [r["audience_holds"] for r in desk.rows()] == [True]
    # The approver sees the source, so its withdrawal stops the approval.
    accepted(desk.post(desk.owner, f"{setup['path']}/revisions/{study['id']}/events", state="withdrawn", expected_sequence=1,
                       expected_digest=study["digest"], reason="Người được phỏng vấn rút lại"))
    assert desk.rows()[0]["audience_holds"] is False and desk.approve(desk.owner, row).status_code == 409


def test_a_campaign_plan_serves_the_approved_strategy_and_falls_with_it(desk):
    snaps, setup = desk.inputs(PUMP)
    writer = reader(desk.api, desk.owner, "editor")
    audience = setup["selections"]["audience"]
    first = accepted(desk.propose(writer, LAB, audience=audience))
    assert (first["audience"]["id"], first["audience"]["name"]) == (audience, PUMP["audience"])
    assert desk.propose(writer, LAB, 1, audience=setup["selections"]["product"]).status_code == 422

    def pin(row):
        return {"quarter_strategy": {"id": row["id"], "digest": row["digest"]}}

    assert desk.plan(snaps, **pin(first)).status_code == 409  # still a proposal
    accepted(desk.approve(desk.owner, first))
    assert desk.plan(snaps, **pin(first | {"digest": "0" * 64})).status_code == 409
    assert desk.plan(snaps, **pin(first | {"id": str(uuid4())})).status_code == 404
    plan = accepted(desk.plan(snaps, **pin(first)))
    assert plan["quarter_strategy"] == {k: first[k] for k in ("id", "revision", "digest", "quarter")}

    second = accepted(desk.propose(writer, LAB, 1, goal="Tập trung vào trường nghề."))
    accepted(desk.approve(desk.owner, second))
    refused = desk.sign(plan)
    assert refused.status_code == 409 and "is not the approved one" in refused.json()["detail"]
    renewed = accepted(desk.plan(snaps, 1, **pin(second)))
    accepted(desk.sign(renewed))
    active = desk.planner()["active"]
    assert (active["quarter_strategy"]["digest"], active["quarter_strategy"]["revision"]) == (second["digest"], 2)


def test_a_customer_profile_that_fell_stops_the_approval_and_the_use(desk):
    snaps, setup = desk.inputs(BOX)
    writer = reader(desk.api, desk.owner, "editor")
    known = revision(desk.api, desk.owner, setup["path"], "cafe-owners", "segment",
                     {"name": "Chủ quán cà phê quanh chợ", "description": "Đặt bánh trước 6 giờ sáng", "basis": "hypothesis"})
    used = accepted(desk.propose(writer, BREAD, audience=known["id"]))
    accepted(desk.approve(desk.owner, used))
    served = {"quarter_strategy": {"id": used["id"], "digest": used["digest"]}}
    plan = accepted(desk.plan(snaps, **served))
    row = accepted(desk.propose(writer, BREAD, 1, audience=known["id"]))
    assert [r["audience_holds"] for r in desk.rows()] == [True, True]
    accepted(desk.post(desk.owner, f"{setup['path']}/revisions/{known['id']}/events", state="withdrawn", expected_sequence=1,
                       expected_digest=known["digest"], reason="Khách hàng mục tiêu đã đổi"))
    assert [(r["status"], r["audience_holds"]) for r in desk.rows()] == [("proposed", False), ("approved", False)]
    for refused in (desk.approve(desk.owner, row), desk.sign(plan), desk.plan(snaps, 1, **served)):
        assert refused.status_code == 409 and "customer profile" in refused.json()["detail"]


def test_every_approved_customer_profile_is_offered(desk):
    path = f"{desk.base}/clients/{desk.client}/brands/{desk.brand}/knowledge"
    group = {"name": "Chủ tiệm tạp hóa", "description": "Lấy hàng mỗi sáng", "basis": "hypothesis"}
    kept = revision(desk.api, desk.owner, path, "grocers", "segment", group)
    gone = revision(desk.api, desk.owner, path, "old-grocers", "segment", group)
    accepted(desk.post(desk.owner, f"{path}/revisions/{gone['id']}/events", state="withdrawn", expected_sequence=1, expected_digest=gone["digest"], reason="Không còn bán"))
    for number in range(51):  # newer drafts do not push an approved profile out of the choice
        revision(desk.api, desk.owner, path, f"idea-{number}", "segment", group | {"name": f"Ý tưởng {number}"}, approve=False)
    assert accepted(desk.api.get(desk.path, headers=desk.owner["headers"]))["audiences"] == [{"id": kept["id"], "name": group["name"]}]


def test_a_removed_approver_neither_reads_nor_decides(desk):
    row, former = accepted(desk.propose(reader(desk.api, desk.owner, "editor"), BREAD)), reader(desk.api, desk.owner, "admin")
    assert desk.rows(former)[0]["id"] == row["id"]
    remove(desk.api, desk.owner["tenant"], former)
    assert desk.api.get(desk.path, headers=former["headers"]).status_code == 404
    assert desk.approve(former, row).status_code == desk.propose(former, BREAD, 1).status_code == 404
    assert [(r["revision"], r["status"]) for r in desk.rows()] == [(1, "proposed")]


def test_the_days_of_a_quarter():
    assert quarter_strategy.bounds("2028-Q1") == (date(2028, 1, 1), date(2028, 3, 31))
    assert quarter_strategy.bounds("2027-Q4") == (date(2027, 10, 1), date(2027, 12, 31))
