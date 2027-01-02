"""D4, step 1 · One place where each member of staff reads the work that waits for them: late work handed over, complaints, quote requests
near their deadline, decisions of an approver, and documents a customer sent back. Every row comes from the records of its own screen and
leaves with the work or with the right; a source that cannot be read is named and hides nothing else."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import text

from agency_fixtures import account, create
from app import my_work
from app.knowledge_store import Store
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_campaign_appointments import service_campaign
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader
from test_owner_overview import Walk, ago
from test_weekly_handover import Week, today

SALES = "sales_recipient"
LINKS = {"handover": "campaigns", "quote": "campaigns", "returned": "deliverables", "document": "reviews"}


def work(api, base, who, code=200):
    answer = api.get(base + "/my-work", headers=who["headers"])
    assert answer.status_code == code, (answer.status_code, answer.text[:400])
    return answer.json()


def kinds(page):
    assert page["count"] == len(page["items"]) and page["unread"] == []
    return [row["kind"] for row in page["items"]]


def brand_of(api, base, owner, campaign):
    brand = next(c["brand_id"] for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == campaign)
    client = next(b["client_id"] for b in accepted(api.get(base + "/brands", headers=owner["headers"])) if b["id"] == brand)
    return client, brand


class Complaints:
    """The comments of one page of a brand."""

    def __init__(self, api, base, owner, campaign, page="Trang Mộc"):
        self.api, self.owner, self.page = api, owner, page
        client, brand = brand_of(api, base, owner, campaign)
        self.path = f"{base}/clients/{client}/brands/{brand}/community"
        self.permission = self.post(owner, "/permissions", channel="facebook", page=page, basis="brand_owned_page", note="Trang của thương hiệu",
                                    valid_until=(datetime.now(timezone.utc) + timedelta(days=30)).isoformat())

    def post(self, who, route, **body):
        return accepted(self.api.post(self.path + route, headers=who["headers"], json={"key": uuid4().hex} | body))

    def arrive(self, words="Giao trễ 5 ngày, mặt gỗ bị trầy"):
        [comment] = self.post(self.owner, "/comments", synthetic=True, permission_id=self.permission["id"], channel="facebook",
                              comments=[{"ref": uuid4().hex, "page": self.page, "posted_at": ago(hours=3), "text": words}])["comments"]
        return comment["id"]

    def name(self, comment, who, revision=0):
        self.post(self.owner, f"/complaints/{comment}/owner", owner_id=who["id"], expected_revision=revision, note="Phụ trách giao hàng")
        return comment

    def accept(self, comment, who, revision=1):
        self.post(who, f"/complaints/{comment}/accept", expected_revision=revision,
                  due_at=(datetime.now(timezone.utc) + timedelta(days=2)).isoformat())


class Document:
    """A document its author submits, an approver shares and the customer sends back."""

    def __init__(self, api, base, owner, author, customer, campaign, title):
        self.api, self.owner, self.customer, self.base = api, owner, customer, base
        self.id = create(api, base + "/deliverables", author, {"campaign_id": campaign, "title": title, "content": {"client_preview": "Bản một"}})["id"]
        self.path = base + "/deliverables/" + self.id
        self.submit(author)

    def submit(self, who):
        accepted(self.api.post(self.path + "/submit", headers=who["headers"]))

    def share(self):
        report = accepted(self.api.post(self.path + "/assessment", headers=self.owner["headers"]))["qa_evidence"]
        accepted(self.api.post(self.path + "/review", headers=self.owner["headers"], json={
            "decision": "approved", "expected_content_digest": report["content_digest"], "expected_qa_revision": report["qa_revision"]}))
        return create(self.api, self.path + "/share", self.owner, {"expires_at": (datetime.now(timezone.utc) + timedelta(hours=4)).isoformat()})

    def returned(self, kind="changes_requested"):
        accepted(self.api.put(self.base + f"/members/{self.customer['id']}/review-rights", headers=self.owner["headers"],
                              json={"can_comment": True, "can_decide": True}))
        review = self.share()
        accepted(self.api.post(self.base + f"/reviews/{review['id']}/events", headers=self.customer["headers"], json={
            "kind": kind, "note": "Ảnh bìa sai màu", "digest": review["digest"], "request_key": uuid4().hex}))
        return self


class Requests:
    """Quote requests of one campaign, each given to one seller with the time of the answer."""

    def __init__(self, api, agency):
        self.api, (self.owner, self.root, self.plan, _, _) = api, service_campaign(api, agency, secondary=True)
        self.desk = self.root + "/business-desk"
        self.granted = {}
        self.grant(self.owner, "business_owner")

    def grant(self, who, role=SALES, enabled=True):
        revision = self.granted.get((who["id"], role), 0)
        accepted(self.api.post(self.desk + "/grants", headers=self.owner["headers"], json={
            "subject": who["id"], "role": role, "enabled": enabled, "expected_revision": revision, "key": uuid4().hex}))
        self.granted[who["id"], role] = revision + 1

    def give(self, ident, who, due=None):
        at = ago(hours=1)
        accepted(self.api.post(self.root + "/sandbox/commands", headers=self.owner["headers"], json={
            "kind": "rfq", "plan_id": self.plan["id"], "request_id": uuid4().hex, "rfq_id": ident, "product_id": self.plan["product_id"],
            "unit": "machine", "quantity": "2", "location": "Xưởng thử nghiệm", "required_date": at[:10], "contact_purpose": "quote_request",
            "occurred_at": at}))
        self.decide(self.owner, "business_owner", ident, "assign", 1, assignee_id=who["id"],
                    **({"response_due_at": (datetime.now(timezone.utc) + due).isoformat()} if due else {}))

    def decide(self, who, role, ident, step, revision, **fields):
        accepted(self.api.post(f"{self.desk}/{role}/decisions", headers=who["headers"], json={
            "kind": "sales", "plan_id": self.plan["id"], "request_id": uuid4().hex, "rfq_id": ident, "expected_revision": revision, "step": step,
            "occurred_at": datetime.now(timezone.utc).isoformat()} | fields))


def test_two_members_read_two_lists_of_their_own_and_each_row_leaves_when_it_is_done(api, agency, monkeypatch):
    week = Week(api, agency)
    owner, base, lan, minh = week.owner, week.base, week.editor, reader(api, agency[0], "editor")
    campaign = next(c for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == week.plan["campaign_id"])
    for person in (lan, minh, owner):
        assert kinds(work(api, base, person)) == []
    week.sandbox("delay_work_order", package_id="landing", slip_days=2, reason="Nội dung duyệt trễ")
    handover = accepted(week.hand(accepted(week.work()), [week.line("landing", lan, 3), week.line("seo", lan, 2), week.line("calendar", minh, 6)]))
    page = Complaints(api, base, owner, campaign["id"])
    complaint = page.name(page.arrive(), minh)
    banner = Document(api, base, owner, lan, week.customer, campaign["id"], "Ảnh bìa tháng 1").returned()
    Document(api, base, owner, minh, week.customer, campaign["id"], "Bài giới thiệu").returned("rejected")

    mine, theirs = work(api, base, lan), work(api, base, minh)
    assert kinds(mine) == ["handover", "returned"] and kinds(theirs) == ["handover", "complaint", "returned"]
    late, back = mine["items"]
    assert late == {"kind": "handover", "why": "receiver", "campaign": campaign["name"], "deadline": (today() + timedelta(days=2)).isoformat(),
                    "overdue": False, "id": handover["id"], "week": week.monday, "packages": ["landing", "seo"],
                    "source": {"screen": "campaigns", "brand": campaign["brand_id"], "campaign": campaign["id"], "area": "handover", "week": week.monday}}
    assert (back["why"], back["subject"], back["id"], back["deadline"]) == ("last_editor", "Ảnh bìa tháng 1", banner.id, None)
    assert [row.get("packages") for row in theirs["items"]] == [["calendar"], None, None]
    told = theirs["items"][1]
    assert (told["why"], told["page"], told["count"], told["campaign"], told["source"]) == ("named", "Trang Mộc", 1, None, None)
    assert [row["subject"] for row in theirs["items"][2:]] == ["Bài giới thiệu"]
    for row in mine["items"] + theirs["items"]:
        assert row["source"] is None or row["source"]["screen"] == LINKS[row["kind"]]
    # what a complaint says and what a customer wrote stays on its own screen
    assert "trầy" not in str(theirs) and "sai màu" not in str(mine)

    # the screen opens this week and the one before: a handover nobody can reach any more is not counted as waiting
    monday = datetime.fromisoformat(week.monday).replace(hour=12, tzinfo=timezone.utc)
    for days, waits in ((13, True), (14, False)):
        with monkeypatch.context() as patch:
            patch.setattr(my_work, "clock", lambda db, at=monday + timedelta(days=days): at)
            assert ("handover" in kinds(work(api, base, lan))) is waits
    accepted(week.accept(handover, lan))
    accepted(api.patch(banner.path + "/draft", headers=lan["headers"], json={"title": "Ảnh bìa tháng 1", "client_preview": "Bản hai"}))
    page.accept(complaint, minh)
    assert kinds(work(api, base, lan)) == [] and kinds(work(api, base, minh)) == ["handover", "returned"]


def test_a_complaint_waits_for_an_approver_until_a_person_who_may_work_is_named(api, agency):
    owner, base, ((_, scope), _) = agency
    lan, minh = reader(api, owner, "editor"), reader(api, owner, "editor")
    page = Complaints(api, base, owner, sorted(scope["campaigns"])[0])
    page.arrive("Ghế đẹp lắm, rất hài lòng")
    assert kinds(work(api, base, owner)) == []
    first, second = page.arrive(), page.arrive()
    assert [(row["why"], row["count"]) for row in work(api, base, owner)["items"]] == [("unowned", 2)] and kinds(work(api, base, lan)) == []
    page.name(first, lan)
    page.name(second, minh)
    assert kinds(work(api, base, owner)) == [] and [row["why"] for row in work(api, base, lan)["items"]] == ["named"]
    page.accept(second, minh)
    # the person leaves the work: nobody else has it, so an approver names another one, also after it was accepted
    for person in (lan, minh):
        change_fixture_membership(api, owner["tenant"], person["id"], "viewer")
        assert kinds(work(api, base, person)) == []
    assert [(row["why"], row["count"]) for row in work(api, base, owner)["items"]] == [("owner_left", 2)]


def test_a_proposer_is_not_asked_to_approve_their_own_proposal(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[0], monkeypatch)
    plan = walk.plan()
    editor = reader(api, walk.owner, "editor")
    page = {"owner": kinds(work(api, walk.base, walk.owner)), "approver": kinds(work(api, walk.base, walk.approver))}
    assert page == {"owner": [], "approver": []}
    walk.lock(10000)
    walk.schedule("display", 0)
    walk.send("propose_optimization", walk.owner, proposal_id="check-sources")
    accepted(api.post(walk.root + "/engine/plans", headers=walk.owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 1, "manifest_ids": [ref["id"] for ref in plan["manifests"].values()], "budget_vnd": 5000, "duration_days": 14}))
    Document(api, walk.base, walk.owner, walk.owner, walk.customer, walk.cid, "Bài của chủ")
    assert kinds(work(api, walk.base, walk.owner)) == [] and kinds(work(api, walk.base, editor)) == []
    seen = work(api, walk.base, walk.approver)
    assert sorted(kinds(seen)) == ["action", "document", "optimization", "plan", "spend_lock"]
    assert {row["why"] for row in seen["items"]} == {"approver"}
    first = seen["items"][0]  # its hour has passed
    assert (first["kind"], first["overdue"], first["source"]["area"]) == ("action", True, "execution")
    walk.send("authorize", walk.approver, action_id="display")
    assert "action" not in kinds(work(api, walk.base, walk.approver))


def test_the_contact_of_a_customer_and_another_workspace_get_no_list(api, agency):
    owner, base, ((customer, scope), (stranger, _)) = agency
    page = Complaints(api, base, owner, sorted(scope["campaigns"])[0])
    page.arrive()
    other = account(api, "OtherWork")
    for person in (customer, stranger, other):
        assert "items" not in work(api, base, person, 404)
    assert api.get(base + "/my-work").status_code == 401
    theirs = work(api, "/api/tenants/" + other["tenant"], other)
    assert (theirs["count"], theirs["items"], theirs["unread"]) == (0, [], [])
    assert kinds(work(api, base, owner)) == ["complaint"] and kinds(work(api, base, reader(api, owner, "viewer"))) == []


def test_a_lost_right_on_one_customer_takes_its_rows_and_its_count_at_once(api, agency):
    book = Requests(api, agency)
    owner, base, (_, (_, other)) = agency
    lan = reader(api, owner, "editor")
    book.grant(lan)
    book.give("rfq-101", lan, timedelta(hours=3))
    elsewhere = Complaints(api, base, owner, sorted(other["campaigns"])[0], "Trang Nha khoa")
    elsewhere.name(elsewhere.arrive(), lan)
    assert kinds(work(api, base, lan)) == ["quote", "complaint"]
    book.grant(lan, enabled=False)
    left = work(api, base, lan)
    assert kinds(left) == ["complaint"] and "rfq-101" not in str(left)
    assert left["items"][0]["page"] == "Trang Nha khoa"
    book.grant(lan)
    assert kinds(work(api, base, lan)) == ["quote", "complaint"]
    # a change of the membership ends every earlier grant, and who only reads takes no complaint
    change_fixture_membership(api, owner["tenant"], lan["id"], "viewer")
    assert kinds(work(api, base, lan)) == []
    change_fixture_membership(api, owner["tenant"], lan["id"], "editor")
    assert kinds(work(api, base, lan)) == ["complaint"]


def test_a_quote_request_shows_near_its_deadline_to_its_seller_only_and_overdue_work_comes_first(api, agency, monkeypatch):
    book = Requests(api, agency)
    owner, base = book.owner, agency[1]
    lan, minh = reader(api, owner, "viewer"), reader(api, owner, "editor")
    for person in (lan, minh):
        book.grant(person)
    for ident, person, due in (("soon", lan, timedelta(hours=5)), ("later", lan, timedelta(hours=40)), ("far", lan, timedelta(hours=60)),
                               ("none", lan, None), ("theirs", minh, timedelta(hours=2))):
        book.give(ident, person, due)
    page = Complaints(api, base, owner, book.plan["campaign_id"])
    page.name(page.arrive(), minh)
    assert [(row["id"], row["overdue"]) for row in work(api, base, lan)["items"]] == [("soon", False), ("later", False)]
    assert [(row["kind"], row["overdue"]) for row in work(api, base, minh)["items"]] == [("quote", False), ("complaint", False)]
    assert all(row["campaign"] and row["source"]["campaign"] == book.plan["campaign_id"] for row in work(api, base, lan)["items"])
    tick = my_work.clock
    monkeypatch.setattr(my_work, "clock", lambda db: tick(db) + timedelta(hours=20))
    assert [(row["id"], row["overdue"]) for row in work(api, base, lan)["items"]] == [("soon", True), ("later", False), ("far", False)]
    book.decide(lan, SALES, "soon", "accept", 2, reason="Đủ thông tin")
    assert [row["id"] for row in work(api, base, lan)["items"]] == ["later", "far"]


@pytest.mark.parametrize("broken", list(my_work.SOURCES))
def test_a_source_that_cannot_be_read_is_named_and_the_others_still_answer(api, agency, monkeypatch, broken):
    """The failure is one of the database, which ends a PostgreSQL transaction unless the source is read apart."""
    week = Week(api, agency)
    owner, base, minh = week.owner, week.base, reader(api, agency[0], "admin")
    week.sandbox("delay_work_order", package_id="calendar", slip_days=1, reason="Chờ lịch quay")
    accepted(week.hand(accepted(week.work()), [week.line("calendar", minh)]))
    page = Complaints(api, base, owner, week.plan["campaign_id"])
    page.name(page.arrive(), minh)
    Document(api, base, owner, minh, week.customer, week.plan["campaign_id"], "Bài của Minh").returned()
    Document(api, base, owner, owner, week.customer, week.plan["campaign_id"], "Bài của chủ")
    kept = {"handover": "handover", "complaint": "complaint", "returned": "returned", "approval": "document"}
    assert sorted(kinds(work(api, base, minh))) == sorted(kept.values())
    monkeypatch.setitem(my_work.SOURCES, broken, lambda desk: desk.db.execute(text("SELECT * FROM no_such_table")))
    seen = work(api, base, minh)
    assert seen["unread"] == [broken] and "no_such_table" not in str(seen)
    assert sorted(row["kind"] for row in seen["items"]) == sorted(kind for source, kind in kept.items() if source != broken)
    assert seen["count"] == len(seen["items"])


def test_a_returned_document_without_its_author_waits_for_an_approver_and_a_new_version_ends_it(api, agency):
    owner, base, ((customer, scope), _) = agency
    lan = reader(api, owner, "editor")
    document = Document(api, base, owner, lan, customer, sorted(scope["campaigns"])[0], "Tờ rơi").returned()
    assert kinds(work(api, base, owner)) == []
    change_fixture_membership(api, owner["tenant"], lan["id"], "viewer")
    assert [row["why"] for row in work(api, base, owner)["items"]] == ["editor_left"] and kinds(work(api, base, lan)) == []
    change_fixture_membership(api, owner["tenant"], lan["id"], "editor")
    assert kinds(work(api, base, owner)) == [] and kinds(work(api, base, lan)) == ["returned"]
    for words in ("Bản hai", "Bản một", "Bản hai"):  # once somebody works on it, it waits no more, also with the earlier words
        accepted(api.patch(document.path + "/draft", headers=lan["headers"], json={"title": "Tờ rơi", "client_preview": words}))
        assert kinds(work(api, base, lan)) == []
    document.submit(lan)
    document.share()
    assert kinds(work(api, base, lan)) == []


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_work_named_again_in_a_newer_week_is_one_row_and_a_passed_day_is_overdue(api, agency, monkeypatch):
    week, clock, tick = Week(api, agency), Store.now, my_work.clock
    helper = reader(api, week.owner, "editor")
    week.sandbox("delay_work_order", package_id="calendar", slip_days=1, reason="Chờ lịch quay")
    accepted(week.hand(accepted(week.work()), [week.line("calendar", days=1)]))
    monkeypatch.setattr(my_work, "clock", lambda db: tick(db) + timedelta(days=7))
    [row] = work(api, week.base, week.editor)["items"]
    assert row["overdue"]
    monkeypatch.setattr(Store, "now", lambda s: clock(s) + timedelta(days=7))
    week.sandbox("delay_work_order", package_id="calendar", slip_days=2, reason="Lại chờ lịch quay")
    later = today() + timedelta(days=7)
    now = accepted(week.work(week=(later - timedelta(days=later.weekday())).isoformat()))
    accepted(week.hand(now, [week.line(item["package_id"], helper, 40) for item in now["items"]]))
    assert kinds(work(api, week.base, week.editor)) == []
    [row] = work(api, week.base, helper)["items"]
    assert "calendar" in row["packages"] and not row["overdue"]


def test_a_long_list_is_cut_and_still_counted(api, agency, monkeypatch):
    owner, base, ((_, scope), _) = agency
    monkeypatch.setattr(my_work, "LISTED", 1)
    for page in ("Trang một", "Trang hai"):
        Complaints(api, base, owner, sorted(scope["campaigns"])[0], page).arrive()
    seen = work(api, base, owner)
    assert (seen["count"], len(seen["items"])) == (2, 1)
