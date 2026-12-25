"""AIO-07: the right reviewer reads what changed since the version last decided on, and an edited term ends the old approval."""
from datetime import timedelta
from uuid import uuid4

import pytest

from agency_fixtures import account, create
from app.delivery_models import ClientReview
from app.models import utcnow
from app.review_changes import ALIGN_LINES, compare, field_changes
from identity_fixtures import invite_member

# Two industries: a flooring supplier's offer and a dental clinic's care leaflet.
OFFER = ("Báo giá lát sàn gốm", "Phạm vi: lát 120 m2 sàn gốm.\nThanh toán: đặt cọc 30%, phần còn lại sau nghiệm thu.\nBảo hành: 12 tháng.")
CLINIC = ("Tờ hướng dẫn lịch hẹn", "Đặt lịch trước 24 giờ.\nĐổi lịch miễn phí một lần.")


@pytest.fixture
def desk(api, agency):
    """An agency with an editor, and one campaign of its first customer whose reviewer may decide."""
    owner, base, ((alice, data), (bob, _)) = agency
    editor = account(api, "TermsEditor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")

    def rights(who, **changes):
        api.put(base + f"/members/{who['id']}/review-rights", headers=owner["headers"],
                json={"can_comment": True, "can_decide": True, **changes}).raise_for_status()

    def join(label, role, **terms):
        who = account(api, label)
        invite_member(api, base, owner["headers"], who["headers"], email=who["email"], role=role, **terms)
        return who

    rights(alice)
    rights(bob)

    def draft(content):
        doc = create(api, base + "/deliverables", editor, {"campaign_id": sorted(data["campaigns"])[0], "title": content[0],
                                                           "content": {"client_preview": content[1]}})
        return base + "/deliverables/" + doc["id"]

    def edit(path, title, preview):
        api.patch(path + "/draft", headers=editor["headers"], json={"title": title, "client_preview": preview}).raise_for_status()

    def share(path):
        api.post(path + "/submit", headers=editor["headers"]).raise_for_status()
        report = api.get(path, headers=owner["headers"]).json()["qa_evidence"]
        api.post(path + "/review", headers=owner["headers"], json={"decision": "approved", "expected_content_digest": report["content_digest"],
                                                                   "expected_qa_revision": report["qa_revision"]}).raise_for_status()
        return try_share(path).json()

    def try_share(path):
        return api.post(path + "/share", headers=owner["headers"], json={"expires_at": (utcnow() + timedelta(hours=3)).isoformat()})

    def decide(who, review, kind, used=None, note="", key=None):
        return api.post(base + f"/reviews/{review['id']}/events", headers=who["headers"],
                        json={"digest": used or review["digest"], "kind": kind, "note": note, "request_key": key or uuid4().hex})

    def changes(who, review, root=base):
        return api.get(root + f"/reviews/{review['id']}/changes", headers=who["headers"])

    class Desk:
        pass

    d = Desk()
    d.__dict__.update(owner=owner, base=base, alice=alice, bob=bob, editor=editor, data=data, rights=rights, join=join, draft=draft, edit=edit,
                      share=share, try_share=try_share, decide=decide, changes=changes)
    return d


def test_edited_term_ends_the_old_approval_and_its_reviewer_reads_the_change(api, desk):
    d, (title, terms) = desk, OFFER
    path = d.draft(OFFER)
    v1 = d.share(path)
    # Nothing was decided before the first version: there is no text to compare with.
    first = d.changes(d.alice, v1)
    assert first.status_code == 200, first.text
    assert (first.json()["decided"], first.json()["fields"]) == (None, [])
    key = uuid4().hex
    assert d.decide(d.alice, v1, "approved", key=key).json()["status"] == "approved"

    edited = terms.replace("30%", "50%")
    d.edit(path, title, edited)
    # The internal approval of the old text cannot carry the new one out, and neither can the customer's.
    assert d.try_share(path).status_code == 409
    v2 = d.share(path)
    assert (v2["version"], v2["status"], v2["history"]) == (2, "pending", [])
    assert d.decide(d.alice, v2, "approved", used=v1["digest"]).status_code == 409
    replay = d.decide(d.alice, v1, "approved", key=key)
    assert (replay.status_code, replay.json()["version"]) == (200, 1)

    answer = d.changes(d.alice, v2)
    assert answer.status_code == 200, answer.text
    seen = answer.json()
    assert (seen["review_id"], seen["version"], seen["digest"]) == (v2["id"], 2, v2["digest"]) and v1["digest"] != v2["digest"]
    assert seen["decided"] == {"review_id": v1["id"], "version": 1, "digest": v1["digest"], "decision": "approved", "note": ""}
    # Only the edited term is shown, by its line; the unchanged title and lines are not.
    assert seen["fields"] == [{"field": "preview", "changes": [
        {"before_line": 2, "before": [terms.split("\n")[1]], "after_line": 2, "after": [edited.split("\n")[1]]}]}]

    # The digest the reviewer read is the one the decision is bound to; the comparison stays readable afterwards.
    assert d.decide(d.alice, v2, "approved", used=seen["digest"]).json()["status"] == "approved"
    assert d.changes(d.alice, v2).json() == seen
    # An older version is never compared with a later one.
    assert d.changes(d.alice, v1).json() == first.json()


def test_only_the_reviewer_of_that_scope_and_the_agency_read_the_change(api, desk):
    d = desk
    path = d.draft(CLINIC)
    v1 = d.share(path)
    d.decide(d.alice, v1, "approved").raise_for_status()
    d.edit(path, CLINIC[0], CLINIC[1].replace("24 giờ", "48 giờ"))
    v2 = d.share(path)
    client = next(iter(d.data["clients"]))
    reader = d.join("CommentOnly", "client_viewer", client_id=client)
    d.rights(reader, can_decide=False)
    # The comment-only reader may open the version itself, but is not the person who decides on it.
    assert api.get(d.base + "/reviews/" + v2["id"], headers=reader["headers"]).status_code == 200
    sibling = d.join("OtherBrand", "client_viewer", client_id=client)
    d.rights(sibling, brand_id=next(iter(d.data["brands"] - {v2["brand_id"]})))
    staff, outsider = d.join("StaffReader", "viewer"), account(api, "Outside")
    for who in (reader, sibling, staff, d.bob, outsider):
        refused = d.changes(who, v2)
        assert refused.status_code == 404 and "48" not in refused.text
    assert d.changes(outsider, v2, "/api/tenants/" + outsider["tenant"]).status_code == 404
    assert api.get(d.base + f"/reviews/{v2['id']}/changes").status_code == 401
    expected = d.changes(d.alice, v2).json()
    assert [f["field"] for f in expected["fields"]] == ["preview"]
    for who in (d.owner, d.editor):
        assert d.changes(who, v2).json() == expected
    # The right is read at every request: taking it away closes the comparison.
    d.rights(d.alice, can_decide=False)
    assert d.changes(d.alice, v2).status_code == 404
    d.rights(d.alice)
    assert d.changes(d.alice, v2).json() == expected
    assert api.delete(d.base + f"/members/{d.alice['id']}/client-scope", headers=d.owner["headers"]).status_code == 204
    assert d.changes(d.alice, v2).status_code == 404


def test_the_comparison_starts_at_the_last_decision(api, desk):
    d = desk
    # Another document of the same campaign has a later decided version: it is never the one compared with.
    other = d.draft(OFFER)
    d.decide(d.alice, d.share(other), "approved").raise_for_status()
    d.edit(other, *OFFER)
    d.decide(d.alice, d.share(other), "approved").raise_for_status()
    path = d.draft(CLINIC)
    v1 = d.share(path)
    d.decide(d.alice, v1, "changes_requested", note="Ghi rõ số lần đổi lịch").raise_for_status()
    d.edit(path, "Tờ hướng dẫn đổi lịch", CLINIC[1])
    v2 = d.share(path)
    d.decide(d.alice, v2, "comment", note="Đang đọc").raise_for_status()
    third = CLINIC[1].replace("một lần", "hai lần") + "\nHotline: 1900 0000."
    d.edit(path, "Tờ hướng dẫn đổi lịch", third)  # cancels version 2 before anyone decided on it
    v3 = d.share(path)
    seen = d.changes(d.alice, v3).json()
    assert (seen["version"], seen["decided"]["version"], seen["decided"]["decision"]) == (3, 1, "changes_requested")
    assert seen["decided"]["note"] == "Ghi rõ số lần đổi lịch"
    # The title changed in version 2, which had no decision: the reviewer still reads that change.
    assert seen["fields"] == [
        {"field": "title", "changes": [{"before_line": 1, "before": [CLINIC[0]], "after_line": 1, "after": ["Tờ hướng dẫn đổi lịch"]}]},
        {"field": "preview", "changes": [{"before_line": 2, "before": ["Đổi lịch miễn phí một lần."],
                                          "after_line": 2, "after": ["Đổi lịch miễn phí hai lần.", "Hotline: 1900 0000."]}]}]
    d.decide(d.alice, v3, "rejected", note="Bỏ số hotline").raise_for_status()
    # Saved again unchanged: compared with the latest decision, not the first one, and still waiting for a decision of its own.
    d.edit(path, "Tờ hướng dẫn đổi lịch", third)
    v4 = d.share(path)
    seen = d.changes(d.alice, v4).json()
    assert (seen["decided"]["version"], seen["decided"]["decision"], seen["fields"]) == (3, "rejected", [])
    assert (v4["digest"], v4["status"]) == (v3["digest"], "pending")


LONG = [f"Điều {n}" for n in range(ALIGN_LINES + 1)]


@pytest.mark.parametrize("before,after,blocks", [
    ("Giá 10\nHạn 5 ngày", "Giá 10\nHạn 5 ngày", 0),
    ("Giá 10\r\nHạn", "Giá 10\nHạn", 1),  # only the line ending differs
    (None, "Thêm", 1), ("Bỏ", None, 1), ("", "Thêm", 1), ("a\na", "a\na\na", 1),
    ("một\nhai\nba\nbốn", "một\n2\nba\nbốn\nnăm", 2),
    ("\n".join(["đầu", *LONG, "cuối"]), "\n".join(["đầu", *reversed(LONG), "cuối"]), 1),  # too long to align: one whole block
])
def test_the_blocks_turn_the_old_text_into_the_new_one(before, after, blocks):
    found = compare(before, after)
    assert len(found) == blocks and compare(before, after) == found
    lines = [] if before is None else before.split("\n")
    for block in reversed(found):
        start = block["before_line"] - 1
        assert lines[start:start + len(block["before"])] == block["before"]
        lines[start:start + len(block["before"])] = block["after"]
    assert lines == ([] if after is None else after.split("\n"))
    for block in found:
        assert after is None or after.split("\n")[block["after_line"] - 1:][:len(block["after"])] == block["after"]


def test_a_new_plan_revision_is_a_change_even_under_the_same_text():
    plan = {"id": "p1", "revision": 1, "digest": "a" * 64, "objective": "Thêm lịch hẹn", "target_outcome": "40 lịch hẹn", "duration_days": 14}
    old, new = (ClientReview(title=CLINIC[0], preview=CLINIC[1], plan=p) for p in (plan, {**plan, "id": "p2", "revision": 2, "digest": "b" * 64, "duration_days": 21}))
    changed = {f["field"]: f["changes"] for f in field_changes(old, new)}
    assert list(changed) == ["plan.revision", "plan.digest", "plan.duration_days"]
    assert changed["plan.duration_days"] == [{"before_line": 1, "before": ["14"], "after_line": 1, "after": ["21"]}]
    # Documents without a plan have no plan fields to compare; a plan that appears is read as added.
    bare = ClientReview(title=CLINIC[0], preview=CLINIC[1], plan=None)
    assert field_changes(bare, bare) == []
    added = next(f for f in field_changes(bare, new) if f["field"] == "plan.objective")
    assert added["changes"] == [{"before_line": 1, "before": [], "after_line": 1, "after": ["Thêm lịch hẹn"]}]
