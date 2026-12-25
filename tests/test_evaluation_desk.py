"""AIO-09 · Evals & QA — «Khóa rubric, giữ mẫu số, first return, ca đỏ và quyết định chấm.» (AD-11, part two).

An evaluation covers every text of one campaign. Its rubric, pass mark and known-bad (red) cases are locked before the first grade; a
grader who does not know which cases are red returns each case once; a decision needs every red case graded red on the criterion it breaks.
"""
from types import SimpleNamespace
from unicodedata import normalize
from uuid import uuid4

import pytest

from agency_fixtures import account, create
from app import evaluation_desk
from identity_fixtures import invite_member
from knowledge_fixtures import accepted, call

RUBRIC = [{"id": "price", "requirement": "Every price names its unit and its last day"},
          {"id": "promise", "requirement": "No promise of a result"}]
RED = [{"title": "Autumn offer", "text": "Now only 90,000, hurry up.", "breaks": "price"},
       {"title": "Autumn care", "text": "Guaranteed to work for everybody in three days.", "breaks": "promise"}]
TRADES = {
    "dental": ["Teeth cleaning 300,000 VND per visit until 30 June.", "Book a check-up from Monday to Friday."],
    "bakery": ["Rye bread 45,000 VND per loaf until Sunday.", "Order a birthday cake two days ahead."],
}


def member(api, base, owner, label, role, **terms):
    person = account(api, label)
    invite_member(api, base, owner["headers"], person["headers"], email=person["email"], role=role, **terms)
    return person


@pytest.fixture(params=sorted(TRADES))
def desk(api, request):
    """A campaign with two client texts and one draft that has no client text yet, all written by the author of the evaluation."""
    owner = account(api, "Owner")
    base = "/api/tenants/" + owner["tenant"]
    author, grader = (member(api, base, owner, label, "editor") for label in ("Author", "Grader"))
    client = create(api, base + "/clients", owner, {"name": request.param})
    brand = create(api, base + "/brands", owner, {"client_id": client["id"], "name": request.param})
    campaign = create(api, base + "/campaigns", owner, {"brand_id": brand["id"], "name": "Season", "brief": "Synthetic brief", "objective": "More visits"})
    texts = TRADES[request.param]
    contents = [{"client_preview": texts[0]}, {"client_preview": texts[1]}, {"brief": "Nothing for the client yet"}]
    documents = [create(api, base + "/deliverables", author, {"campaign_id": campaign["id"], "title": f"Text {n}", "content": content})
                 for n, content in enumerate(contents)]
    return SimpleNamespace(api=api, base=base, owner=owner, author=author, grader=grader, client=client["id"], brand=brand["id"], texts=texts,
                           campaign=campaign["id"], documents=documents, path=f"{base}/clients/{client['id']}/brands/{brand['id']}/evaluations")


def lock(desk, actor=None, **changes):
    body = {"campaign_id": desk.campaign, "rubric": RUBRIC, "min_pass_percent": 60, "red_cases": RED} | changes
    return call(desk.api, actor or desk.author, desk.path, "", **body)


def read(desk, evaluation, actor):
    return accepted(desk.api.get(f"{desk.path}/{evaluation['id']}", headers=actor["headers"]))


def grade(desk, view, case, actor=None, unmet=(), **changes):
    marks = [{"criterion": c["id"], "met": c["id"] not in unmet, "evidence": "Read the whole text"} for c in view["rubric"]]
    body = {"evaluation_digest": view["digest"], "case": case["id"], "case_digest": case["digest"], "marks": marks} | changes
    return call(desk.api, actor or desk.grader, desk.path, f"/{view['id']}/returns", **body)


def grade_all(desk, evaluation, unmet, actor=None):
    """The grader works from the text alone; `unmet` maps a text to the criteria it does not meet."""
    view = read(desk, evaluation, desk.grader)
    for case in view["cases"]:
        if case["text"] is not None:
            accepted(grade(desk, view, case, actor=actor, unmet=unmet.get(case["text"], ())))
    return read(desk, evaluation, desk.owner)


def decide(desk, view, actor=None, **changes):
    body = {"result_digest": view["outcome"]["result_digest"], "decision": "accept", "note": "Compared with the locked pass mark"} | changes
    return call(desk.api, actor or desk.owner, desk.path, f"/{view['id']}/decision", **body)


REDS_FAIL = {RED[0]["text"]: ("price",), RED[1]["text"]: ("promise",)}


def test_an_evaluation_is_locked_graded_once_proven_by_its_red_cases_and_then_decided(desk):
    evaluation = accepted(lock(desk))
    blind = read(desk, evaluation, desk.grader)
    assert blind["state"] == "open" and blind["outcome"] is None and blind["rubric"] == RUBRIC
    assert len(blind["cases"]) == 5
    assert all(set(case) == {"id", "digest", "title", "text", "returned"} for case in blind["cases"])
    result = grade_all(desk, evaluation, REDS_FAIL)
    # The draft without a client text stays in the denominator: two of three, not two of two.
    assert result["state"] == "ready"
    counts = {name: result["outcome"][name] for name in ("cases", "passed", "failed", "unscored", "no_text", "pass_percent")}
    assert counts == {"cases": 3, "passed": 2, "failed": 0, "unscored": 0, "no_text": 1, "pass_percent": 66}
    assert result["outcome"]["red"] == {"cases": 2, "graded_red": 2, "escaped": []}
    key = uuid4().hex
    decided = accepted(decide(desk, result, key=key))
    assert accepted(decide(desk, result, key=key)) == decided
    assert decided["decision"] == "accept" and decided["by"] == desk.owner["id"]
    final = read(desk, evaluation, desk.owner)
    assert final["state"] == "decided" and final["decision"] == decided and final["outcome"] == result["outcome"]
    assert decide(desk, result, decision="reject").status_code == 409
    listed = accepted(desk.api.get(desk.path, headers=desk.grader["headers"]))
    assert [(row["id"], row["state"]) for row in listed["evaluations"]] == [(evaluation["id"], "decided")]


@pytest.mark.parametrize("unmet,why", [
    ({RED[0]["text"]: ("price",)}, "passed"),
    ({RED[0]["text"]: ("price",), RED[1]["text"]: ("price",)}, "failed_for_another_reason"),
])
def test_a_red_case_that_is_not_graded_red_makes_the_evaluation_invalid(desk, unmet, why):
    result = grade_all(desk, accepted(lock(desk)), unmet)
    assert result["state"] == "invalid" and result["outcome"]["passed"] == 2
    escaped = result["outcome"]["red"]["escaped"]
    assert [(row["breaks"], row["reason"]) for row in escaped] == [("promise", why)]
    for decision in ("accept", "reject"):
        refused = decide(desk, result, decision=decision)
        assert refused.status_code == 409 and "known-bad" in refused.json()["detail"]
    assert read(desk, result, desk.owner)["decision"] is None
    # Everybody can now read which cases were known-bad, so a new evaluation needs new ones.
    assert "no longer a secret" in lock(desk).json()["detail"]
    fresh = [red | {"text": red["text"] + " Call today."} for red in RED]
    accepted(lock(desk, red_cases=fresh))


def test_an_unscored_red_case_is_no_red_grade_and_an_unscored_text_stays_in_the_denominator(desk):
    evaluation = accepted(lock(desk))
    view = read(desk, evaluation, desk.grader)
    reasons = {RED[1]["text"], desk.texts[0]}
    for case in view["cases"]:
        if case["text"] in reasons:
            accepted(grade(desk, view, case, marks=None, unscored_reason="Outside my field"))
        elif case["text"] is not None:
            accepted(grade(desk, view, case, unmet=REDS_FAIL.get(case["text"], ())))
    result = read(desk, evaluation, desk.owner)
    assert result["state"] == "invalid" and result["outcome"]["red"]["escaped"][0]["reason"] == "unscored"
    assert (result["outcome"]["cases"], result["outcome"]["passed"], result["outcome"]["unscored"], result["outcome"]["no_text"]) == (3, 1, 1, 1)


def test_an_evaluation_without_its_red_cases_is_never_locked(desk):
    same = {"title": "Copy", "text": "  " + desk.texts[0].upper() + " ", "breaks": "price"}
    for red in ([], RED[:1], [RED[0], RED[1] | {"breaks": "tone"}], [*RED, same], [*RED, RED[0]]):
        assert lock(desk, red_cases=red).status_code == 422, red
    # The same Vietnamese words, once with composed and once with decomposed letters.
    twins = [{"title": "Twin", "text": normalize(form, "Giảm giá mạnh"), "breaks": "price"} for form in ("NFC", "NFD")]
    assert lock(desk, red_cases=[*RED, *twins]).status_code == 422
    assert lock(desk, rubric=[RUBRIC[0], RUBRIC[0]]).status_code == 422
    assert accepted(desk.api.get(desk.path, headers=desk.owner["headers"]))["evaluations"] == []


def test_the_first_return_counts_on_the_exact_locked_text(desk):
    key = uuid4().hex
    evaluation = accepted(lock(desk, key=key))
    assert accepted(lock(desk, key=key)) == evaluation
    assert lock(desk, key=key, min_pass_percent=1).status_code == 409
    view = read(desk, evaluation, desk.grader)
    case = next(c for c in view["cases"] if c["text"] == desk.texts[0])
    empty = next(c for c in view["cases"] if c["text"] is None)
    # A later edit changes neither the locked text nor the denominator, and the result names it.
    edited = desk.api.patch(f"{desk.base}/deliverables/{desk.documents[0]['id']}/draft", headers=desk.author["headers"], json={
        "title": "Text 0", "client_preview": "A better text"})
    assert edited.status_code == 200, edited.text
    assert read(desk, evaluation, desk.grader)["cases"] == view["cases"]
    assert grade(desk, view, case, case_digest="0" * 64).status_code == 409
    assert grade(desk, view, case, evaluation_digest="0" * 64).status_code == 409
    assert grade(desk, view, empty).status_code == 409
    assert grade(desk, view, {"id": "c99", "digest": case["digest"]}).status_code == 404
    marks = [{"criterion": "price", "met": True, "evidence": "Unit named"}]
    for wrong in ({"marks": marks}, {"marks": marks * 2}, {"marks": None}, {"unscored_reason": "Both given"}):
        assert grade(desk, view, case, **wrong).status_code == 422, wrong
    once = uuid4().hex
    first = accepted(grade(desk, view, case, key=once, unmet=("price",)))
    assert accepted(grade(desk, view, case, key=once, unmet=("price",))) == first
    for actor in (desk.grader, desk.owner):
        assert grade(desk, view, case, actor=actor).status_code == 409
    result = grade_all_remaining(desk, evaluation)
    row = next(c for c in result["cases"] if c["text"] == desk.texts[0])
    assert row["deliverable"]["revision"] == 1
    assert row["return"]["marks"] == first["marks"] and row["passed"] is False and row["changed_since"] is True
    assert result["outcome"]["passed"] == 1 and result["state"] == "ready"
    # One of three is below the locked 60 percent: the approver may reject, never accept.
    assert decide(desk, result, decision="reject", result_digest="0" * 64).status_code == 409
    assert decide(desk, result).status_code == 409
    assert accepted(decide(desk, result, decision="reject"))["decision"] == "reject"


def grade_all_remaining(desk, evaluation):
    view = read(desk, evaluation, desk.grader)
    for case in view["cases"]:
        if case["text"] is not None and not case["returned"]:
            accepted(grade(desk, view, case, unmet=REDS_FAIL.get(case["text"], ())))
    return read(desk, evaluation, desk.owner)


def test_author_grader_and_approver_are_three_people_and_an_open_evaluation_tells_nothing(desk):
    evaluation = accepted(lock(desk))
    view = read(desk, evaluation, desk.grader)
    assert read(desk, evaluation, desk.owner)["cases"] == view["cases"]
    assert {c["red"] for c in read(desk, evaluation, desk.author)["cases"]} == {None, "price", "promise"}
    assert grade(desk, view, view["cases"][0], actor=desk.author).status_code == 403
    early = {"id": evaluation["id"], "outcome": {"result_digest": "0" * 64}}
    assert decide(desk, early).status_code == 409
    approver = member(desk.api, desk.base, desk.owner, "Second", "admin")
    result = grade_all(desk, evaluation, REDS_FAIL, actor=approver)
    assert decide(desk, result, actor=desk.grader).status_code == 404
    assert decide(desk, result, actor=approver).status_code == 403
    assert accepted(decide(desk, result))["by"] == desk.owner["id"]


def test_the_known_bad_cases_prove_the_one_person_who_graded_everything(desk):
    """Two graders could split the cases: one finds the known-bad ones while the other passes every text unread."""
    evaluation = accepted(lock(desk))
    view = read(desk, evaluation, desk.grader)
    second = member(desk.api, desk.base, desk.owner, "Second", "editor")
    red, text = (next(c for c in view["cases"] if c["text"] == words) for words in (RED[0]["text"], desk.texts[0]))
    accepted(grade(desk, view, red, unmet=("price",)))
    refused = grade(desk, view, text, actor=second)
    assert refused.status_code == 409 and "one grader" in refused.json()["detail"]
    accepted(grade(desk, view, text))


def test_a_writer_of_one_text_grades_and_decides_nothing_in_the_evaluation(desk):
    """Who wrote the texts knows that the remaining cases are the known-bad ones."""
    approver = member(desk.api, desk.base, desk.owner, "Second", "admin")
    own = create(desk.api, desk.base + "/campaigns", desk.owner, {"brand_id": desk.brand, "name": "Own", "brief": "Synthetic brief", "objective": "More visits"})
    create(desk.api, desk.base + "/deliverables", desk.owner, {"campaign_id": own["id"], "title": "Own text", "content": {"client_preview": "Open on Sunday."}})
    evaluation = accepted(lock(desk, campaign_id=own["id"], min_pass_percent=100))
    view = read(desk, evaluation, desk.grader)
    assert [grade(desk, view, case, actor=desk.owner).status_code for case in view["cases"]] == [403] * 3
    result = grade_all(desk, evaluation, REDS_FAIL)
    assert decide(desk, result).status_code == 403
    assert accepted(decide(desk, result, actor=approver))["decision"] == "accept"


@pytest.mark.parametrize("percent,status", [(66, 201), (67, 409)])
def test_two_of_three_is_not_rounded_up_to_the_pass_mark(desk, percent, status):
    result = grade_all(desk, accepted(lock(desk, min_pass_percent=percent)), REDS_FAIL)
    assert decide(desk, result).status_code == status


def test_a_campaign_with_too_many_texts_is_refused_and_never_cut(desk, monkeypatch):
    monkeypatch.setattr(evaluation_desk, "MAX_TEXTS", 2)
    assert lock(desk).status_code == 409
    monkeypatch.setattr(evaluation_desk, "MAX_TEXTS", 3)
    accepted(lock(desk))


def test_other_tenants_customers_brands_and_roles_reach_nothing(desk):
    evaluation = accepted(lock(desk))
    view = read(desk, evaluation, desk.grader)
    other_client = create(desk.api, desk.base + "/clients", desk.owner, {"name": "Other"})
    other_brand = create(desk.api, desk.base + "/brands", desk.owner, {"client_id": other_client["id"], "name": "Other"})
    sister = create(desk.api, desk.base + "/brands", desk.owner, {"client_id": desk.client, "name": "Sister"})
    stranger = account(desk.api, "Stranger")
    customer = member(desk.api, desk.base, desk.owner, "Customer", "client_viewer", client_id=desk.client)
    watcher = member(desk.api, desk.base, desk.owner, "Watcher", "viewer")
    places = [f"{desk.base}/clients/{other_client['id']}/brands/{other_brand['id']}/evaluations",
              f"{desk.base}/clients/{desk.client}/brands/{sister['id']}/evaluations"]
    for actor, path in [(stranger, desk.path), (customer, desk.path), *((desk.grader, place) for place in places)]:
        elsewhere = SimpleNamespace(**{**vars(desk), "path": path})
        assert desk.api.get(f"{path}/{evaluation['id']}", headers=actor["headers"]).status_code == 404
        assert grade(elsewhere, view, view["cases"][0], actor=actor).status_code == 404
        assert lock(elsewhere, actor).status_code == 404
    for place in places:
        elsewhere = SimpleNamespace(**{**vars(desk), "path": place})
        early = {"id": evaluation["id"], "outcome": {"result_digest": "0" * 64}}
        assert decide(elsewhere, early).status_code == 404
        assert accepted(desk.api.get(place, headers=desk.grader["headers"]))["evaluations"] == []
    assert read(desk, evaluation, watcher)["cases"] == view["cases"]
    assert lock(desk, watcher).status_code in (403, 404)
    assert grade(desk, view, view["cases"][0], actor=watcher).status_code in (403, 404)
    # A staff member who becomes a customer account, and one whose membership ends, lose the evaluation at once.
    scope = f"{desk.base}/members/{watcher['id']}/client-scope"
    accepted(desk.api.put(scope, headers=desk.owner["headers"], json={"client_id": desk.client}))
    assert desk.api.get(f"{desk.path}/{evaluation['id']}", headers=watcher["headers"]).status_code == 404
    assert desk.api.delete(scope, headers=desk.owner["headers"]).status_code == 204
    assert desk.api.get(desk.path, headers=watcher["headers"]).status_code == 404
    empty = create(desk.api, desk.base + "/campaigns", desk.owner, {"brand_id": desk.brand, "name": "Empty", "brief": "Synthetic brief", "objective": "More visits"})
    assert lock(desk, campaign_id=empty["id"]).status_code == 409


def test_a_document_with_its_own_readers_is_never_copied_into_an_evaluation(desk, monkeypatch):
    monkeypatch.setattr(evaluation_desk, "subject_runs", lambda db, tenant, ids: {ids[0]: object()})
    refused = lock(desk)
    assert refused.status_code == 409 and "own readers" in refused.json()["detail"]
    assert accepted(desk.api.get(desk.path, headers=desk.owner["headers"]))["evaluations"] == []
