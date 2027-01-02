"""E3 · Independent review, atomic decisions and compensating revisions of campaign documents."""

from uuid import uuid4

from fastapi import HTTPException
import pytest

from agency_fixtures import create
from app import delivery
from knowledge_fixtures import accepted
from test_claim_desk import reader


class Changes:
    def __init__(self, api, agency):
        self.api = api
        self.owner, self.base, ((self.customer, first), (_, second)) = agency
        self.campaign, self.neighbour = sorted(first["campaigns"])
        self.foreign = next(iter(second["campaigns"]))
        self.reviewer = reader(api, self.owner, "admin")
        self.path = f"{self.base}/campaigns/{self.campaign}/change-sets"
        self.docs = self.base + "/deliverables"

    def document(self, name, campaign=None):
        return create(self.api, self.docs, self.owner, {
            "campaign_id": campaign or self.campaign, "title": name,
            "content": {"client_preview": "Bản gốc " + name, "brief": "Giữ nguyên"},
        })

    def read(self, doc):
        return accepted(self.api.get(self.docs + "/" + doc["id"], headers=self.owner["headers"]))

    def edit(self, doc, text):
        return accepted(self.api.patch(self.docs + "/" + doc["id"] + "/draft", headers=self.owner["headers"],
                                       json={"title": doc["title"], "client_preview": text}))

    def page(self, who=None):
        return accepted(self.api.get(self.path, headers=(who or self.owner)["headers"]))

    @staticmethod
    def item(doc):
        return {"kind": "document", "target_id": doc["id"], "revision": doc["qa_revision"], "before": doc["content"]["client_preview"],
                "after": "Bản sửa " + doc["title"], "reason": "Làm rõ nội dung"}

    def post(self, suffix="", *, who=None, key=None, **body):
        if "items" in body:  # the revision names the text before; the server reads it itself
            body["items"] = [{k: v for k, v in item.items() if k != "before"} for item in body["items"]]
        return self.api.post(self.path + suffix, headers=(who or self.owner)["headers"], json={"key": key or uuid4().hex, **body})

    def propose(self, docs, **opts):
        reply = self.post(items=[self.item(doc) for doc in docs], **opts)
        assert reply.status_code == 201, reply.text
        return reply.json()["id"]

    def decide(self, ident, indices, who=None, **opts):
        return self.post(f"/{ident}/decisions", who=who or self.reviewer, accepted=indices, **opts)

    def undo(self, ident, **opts):
        return self.post(f"/{ident}/undo", who=self.reviewer, **opts)


@pytest.fixture
def changes(api, agency):
    return Changes(api, agency)


def check_revision(current, original, advance, preview):
    assert current["content"] == {**original["content"], "client_preview": preview}
    assert current["title"] == original["title"]
    assert current["qa_revision"] == current["qa_evidence"]["qa_revision"] == original["qa_revision"] + advance
    assert current["status"] == "draft" and current["reviewed_by"] is None
    assert current["qa_approved_revision"] is None and current["qa_approved_digest"] is None


def test_only_accepted_items_are_saved_and_undo_appends_one_revision_without_approval(changes):
    c = changes
    docs = [c.document(name) for name in ("Bìa", "Mô tả", "Kết bài")]
    targets = {t["target_id"]: t for t in c.page()["targets"] if t["kind"] == "document"}
    for doc in docs:
        row = targets[doc["id"]]
        assert (row["title"], row["before"], row["revision"]) == (doc["title"], doc["content"]["client_preview"], doc["qa_revision"])
    key = uuid4().hex
    ident = c.propose(docs, key=key)
    assert c.propose(docs, key=key) == ident
    [pending] = c.page()["sets"]
    assert pending["id"] == ident and pending["state"] == "pending" and not pending["can_decide"] and not pending["can_undo"]
    assert c.page(c.reviewer)["sets"][0]["can_decide"]
    assert [i["target_id"] for i in pending["items"]] == [d["id"] for d in docs]
    for row, doc in zip(pending["items"], docs):
        assert c.item(doc).items() <= row.items() and not row["stale"] and row["accepted"] is None
    assert c.decide(ident, [0, 2], c.owner).status_code == 409
    assert [c.read(d) for d in docs] == docs
    decision = uuid4().hex
    result = c.decide(ident, [0, 2], key=decision)
    assert result.status_code == 200, result.text
    assert c.decide(ident, [0, 2], key=decision).json() == result.json()
    assert c.decide(ident, [1], key=decision).status_code == 409
    assert c.decide(ident, [0, 2]).status_code == 409
    [decided] = c.page(c.reviewer)["sets"]
    assert decided["state"] == "decided" and not decided["can_decide"] and decided["can_undo"]
    assert [row["accepted"] for row in decided["items"]] == [True, False, True]
    for doc in (docs[0], docs[2]):
        check_revision(c.read(doc), doc, 1, c.item(doc)["after"])
        assert c.read(doc)["last_editor_id"] == c.owner["id"]
    assert c.read(docs[1]) == docs[1]
    undo = uuid4().hex
    result = c.undo(ident, key=undo)
    assert result.status_code == 200, result.text
    again = c.undo(ident, key=undo)
    assert again.status_code == 200 and again.json() == result.json()
    assert c.undo(ident).status_code == 409
    [undone] = c.page(c.reviewer)["sets"]
    assert undone["state"] == "undone" and not undone["can_undo"]
    for doc in (docs[0], docs[2]):
        check_revision(c.read(doc), doc, 2, c.item(doc)["before"])
    assert c.read(docs[1]) == docs[1]


def test_a_failure_on_the_second_save_rolls_back_the_first_and_the_decision(changes, monkeypatch):
    c = changes
    docs = [c.document("Tiêu đề"), c.document("Nội dung")]
    ident = c.propose(docs)
    save, calls = delivery.save_working_revision, []

    def fail_second(*args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise HTTPException(409, "Synthetic second save failure")
        return save(*args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(delivery, "save_working_revision", fail_second)
        assert c.decide(ident, [0, 1]).status_code == 409
    assert len(calls) == 2
    assert [c.read(d) for d in docs] == docs
    [waiting] = c.page(c.reviewer)["sets"]
    assert waiting["state"] == "pending" and waiting["can_decide"]
    assert c.decide(ident, [0, 1]).status_code == 200


def test_a_new_revision_stops_a_decision_even_if_the_text_has_returned_to_its_original_value(changes):
    c = changes
    docs = [c.document("Trang đầu"), c.document("Trang sau")]
    ident = c.propose(docs)
    c.edit(docs[1], "Một lần sửa khác")
    c.edit(docs[1], c.item(docs[1])["before"])
    [pending] = c.page(c.reviewer)["sets"]
    assert [i["stale"] for i in pending["items"]] == [False, True]
    assert c.decide(ident, [0, 1]).status_code == 409
    assert c.read(docs[0]) == docs[0]
    check_revision(c.read(docs[1]), docs[1], 2, c.item(docs[1])["before"])


def test_undo_never_overwrites_a_later_edit_or_partially_restores_the_others(changes):
    c = changes
    docs = [c.document("Mở đầu"), c.document("Kết thúc")]
    ident = c.propose(docs)
    assert c.decide(ident, [0, 1]).status_code == 200
    c.edit(docs[1], "Thay đổi ngoài bộ")
    assert c.undo(ident).status_code == 409
    [decided] = c.page(c.reviewer)["sets"]
    assert decided["state"] == "decided" and [i["stale"] for i in decided["items"]] == [False, True]
    check_revision(c.read(docs[0]), docs[0], 1, c.item(docs[0])["after"])
    check_revision(c.read(docs[1]), docs[1], 2, "Thay đổi ngoài bộ")


def test_one_campaign_only_and_no_customer_or_editor_access(changes):
    c = changes
    own = c.document("Đúng chiến dịch")
    for campaign in (c.neighbour, c.foreign):
        away = c.document("Tên riêng ngoài phạm vi", campaign)
        reply = c.post(items=[c.item(own), c.item(away)])
        assert reply.status_code == 404 and away["title"] not in reply.text
        page = c.page()
        assert page["sets"] == [] and not any(t["target_id"] == away["id"] for t in page["targets"])
    ident = c.propose([own])
    for who in (c.customer, reader(c.api, c.owner, "editor")):
        assert c.api.get(c.path, headers=who["headers"]).status_code == 404
        assert c.post(who=who, items=[c.item(own)]).status_code == 404
        assert c.decide(ident, [0], who).status_code == 404
    assert c.read(own) == own


def test_invalid_or_unsupported_items_do_not_create_a_set_and_rejecting_all_changes_nothing(changes):
    c = changes
    doc = c.document("Lời mời")
    item = c.item(doc)
    for invalid in ([], [item, item], [item | {"target_id": str(uuid4())} for _ in range(21)],
                    [item | {"reason": ""}], [item | {"reason": "x" * 401}], [item | {"after": ""}],
                    [item | {"after": "x" * 30001}], [item | {"kind": "payment"}]):
        assert c.post(items=invalid).status_code in (409, 422)
    assert c.post(items=[item | {"revision": item["revision"] + 1}]).status_code == 409
    assert c.post(items=[item | {"after": item["before"]}]).status_code == 422
    assert c.page()["sets"] == []
    ident = c.propose([doc])
    for invalid in ([-1], [1], [0, 0], [True]):
        assert c.decide(ident, invalid).status_code in (409, 422)
    assert c.decide(ident, []).status_code == 200
    [closed] = c.page(c.reviewer)["sets"]
    assert closed["state"] == "decided" and closed["items"][0]["accepted"] is False and not closed["can_undo"]
    assert c.undo(ident).status_code == 409
    assert c.read(doc) == doc


def test_a_draft_outcome_and_a_document_move_together_without_approving_or_changing_the_budget(api, agency):
    from campaign_planner_fixtures import CASES, prepare_inputs

    c = Changes(api, agency)
    _, _, ((customer, first), _) = agency
    campaigns = accepted(api.get(c.base + "/campaigns", headers=c.owner["headers"]))
    brand = next(row["brand_id"] for row in campaigns if row["id"] == c.campaign)
    snaps, _ = prepare_inputs(api, c.owner, customer, next(iter(first["clients"])), brand, c.campaign, CASES[0])
    engine = f"{c.base}/campaigns/{c.campaign}/engine"
    first = accepted(api.post(engine + "/plans", headers=c.owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 0, "manifest_ids": [s["id"] for s in snaps],
        "duration_days": 21, "budget_vnd": 700000}))

    def latest():
        stage = accepted(api.get(engine + "/planner", headers=c.owner["headers"]))
        assert stage["active"] is None
        plan = stage["proposed"]
        assert plan["budget_vnd"] == first["budget_vnd"] and plan["manifests"] == first["manifests"]
        return plan

    doc = c.document("Ghi chú")
    item = dict(kind="plan", target_id=first["id"], revision=1, before=first["target_outcome"],
                after="Thêm yêu cầu báo giá", reason="Cùng thông điệp")
    ident = accepted(c.post(items=[item, c.item(doc)]))["id"]
    accepted(c.decide(ident, [0, 1]))
    second = latest()
    assert second["revision"] == 2 and second["target_outcome"] == item["after"]
    check_revision(c.read(doc), doc, 1, c.item(doc)["after"])
    rejected = api.post(engine + "/plans/" + second["id"] + "/approve", headers=c.owner["headers"],
                        json={"key": uuid4().hex, "expected_digest": second["digest"]})
    assert rejected.status_code == 409 and "KPI" in rejected.json()["detail"]
    accepted(c.undo(ident))
    third = latest()
    assert third["revision"] == 3 and third["target_outcome"] == item["before"]
    assert len({plan["digest"] for plan in (first, second, third)}) == 3
    check_revision(c.read(doc), doc, 2, c.item(doc)["before"])
    accepted(api.post(engine + "/plans/" + third["id"] + "/approve", headers=c.owner["headers"],
                      json={"key": uuid4().hex, "expected_digest": third["digest"]}))
    assert not any(row["kind"] == "plan" for row in c.page()["targets"])


def test_only_a_fresh_independent_qa_can_approve_the_revised_document(changes):
    c = changes
    author = reader(c.api, c.owner, "editor")
    doc = create(c.api, c.docs, author, {"campaign_id": c.campaign, "title": "Đề cương",
                                         "content": {"client_preview": "  Nội dung gốc  "}})
    url = c.docs + "/" + doc["id"]

    def review(who, inspected):
        return c.api.post(url + "/review", headers=who["headers"], json={
            "decision": "approved", "expected_qa_revision": inspected["qa_revision"],
            "expected_content_digest": inspected["qa_evidence"]["content_digest"]})

    accepted(c.api.post(url + "/submit", headers=author["headers"]))
    approved = accepted(review(c.reviewer, doc))
    assert approved["qa_approved_revision"] == 1
    ident = c.propose([approved])
    accepted(c.decide(ident, [0]))
    edited = c.read(doc)
    check_revision(edited, doc, 1, c.item(doc)["after"])
    accepted(c.api.post(url + "/submit", headers=author["headers"]))
    assert review(c.reviewer, approved).status_code == 412
    assert review(c.owner, edited).status_code == 403
    assert accepted(review(c.reviewer, edited))["qa_approved_revision"] == 2
    assert c.undo(ident).status_code == 409
    assert c.read(doc)["status"] == "approved"


def test_twenty_distinct_drafts_can_be_reviewed_together(changes):
    c = changes
    docs = [c.document(f"Bài viết {i}") for i in range(20)]
    ident = c.propose(docs)
    accepted(c.decide(ident, list(range(20))))
    [row] = c.page()["sets"]
    assert row["can_undo"] and len(row["items"]) == 20
    assert all(i["accepted"] and not i["stale"] for i in row["items"])
    accepted(c.undo(ident))
    restored = {i["target_id"]: (i["revision"], i["before"]) for i in c.page()["targets"]}
    assert all(restored[doc["id"]] == (3, doc["content"]["client_preview"]) for doc in docs)
