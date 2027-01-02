"""MKT-15 · Ecommerce/Trade — «Tách tổng món/thùng và số từng SKU. Thiếu định lượng thì chuyển Catalog.»

A request names a case and a number of cases or of pieces. The quantity per SKU comes only from the approved composition of that case;
pieces that fill no whole case are the remainder. What the composition does not state is a question for Catalog, and it stays in the
queue until an approver of the brand approves the missing figure through the ordinary revision routes.
"""
from uuid import uuid4

import pytest

from agency_fixtures import account
from knowledge_fixtures import accepted, call, revision, scope
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader


def _route(knowledge):
    return knowledge.removesuffix("/knowledge") + "/case-splits"


def _ask(api, actor, knowledge, *lines, key=None):
    return api.post(_route(knowledge), headers=actor["headers"], json={
        "key": key or uuid4().hex, "lines": [{"case": case, "unit": unit, "quantity": quantity} for case, unit, quantity in lines]})


def _questions(api, actor, knowledge):
    return accepted(api.get(_route(knowledge), headers=actor["headers"]))["questions"]


def _sku(api, owner, path, name, code):
    return revision(api, owner, path, code.lower(), "product", {"name": name, "sku": code})


def _case(api, owner, path, code, total, lines, *, prior=0, approve=True, visibility="public"):
    """A revision of a case; its lines name exact revisions of the SKUs inside, a None is a figure nobody has stated."""
    data = {"name": "Case " + code, "sku": code}
    if total:
        data["composition"] = {"total_units": total, "lines": [{part["kind"]: part["id"], "units": units} for part, units in lines]}
    row = accepted(call(api, owner, path, "/revisions", subject=code.lower(), kind="product", expected_revision=prior,
                        visibility=visibility, data=data))
    return _event(api, owner, path, row, "approved", 0) if approve else row


def _event(api, owner, path, row, state, sequence):
    accepted(call(api, owner, path, f"/revisions/{row['id']}/events", expected_digest=row["digest"], expected_sequence=sequence,
                  state=state, reason="Compared with the synthetic packing list"))
    return row


def _per_sku(line):
    return {part["sku"]: part["quantity"] for part in line["skus"]}


def test_cases_and_pieces_become_a_quantity_per_sku_and_an_unstated_figure_goes_to_catalog(api):
    owner = account(api, "CaseSplit")
    path = scope(api, owner, "Synthetic tableware")
    editor = reader(api, owner, "editor")
    bowl, plate = _sku(api, owner, path, "Bowl", "VA-2"), _sku(api, owner, path, "Plate", "VB-7")
    known = _case(api, owner, path, "SET-12", 12, [(bowl, 5), (plate, 7)])
    # The label states 12 pieces, 5 of them bowls. Seven plates would be a guess: the list may not be complete.
    partial = _case(api, owner, path, "SET-47", 12, [(bowl, 5), (plate, None)])
    bare = _case(api, owner, path, "SET-99", None, [])

    answer = _ask(api, editor, path, (known["id"], "box", 3), (known["id"], "piece", 40), (partial["id"], "box", 2), (bare["id"], "piece", 30))
    assert answer.status_code == 201, answer.text
    boxes, pieces, half, none = answer.json()["lines"]
    assert (boxes["cases"], boxes["pieces"], boxes["remainder_pieces"], _per_sku(boxes)) == (3, 36, 0, {"VA-2": 15, "VB-7": 21})
    assert (pieces["cases"], pieces["pieces"], pieces["remainder_pieces"], _per_sku(pieces)) == (3, 40, 4, {"VA-2": 15, "VB-7": 21})
    assert boxes["question"] is None and pieces["question"] is None
    assert boxes["case"]["revision"] == known["id"] and boxes["case"]["digest"] == known["digest"]

    assert (half["cases"], half["pieces"], half["unassigned_pieces"], _per_sku(half)) == (2, 24, 14, {"VA-2": 10, "VB-7": None})
    assert half["question"] == {"role": "catalog", "reason": "sku_quantity_missing", "skus": ["VB-7"]}
    assert (none["cases"], none["pieces"], none["remainder_pieces"], none["skus"]) == (None, 30, None, [])
    assert none["question"] == {"role": "catalog", "reason": "composition_missing", "skus": []}
    assert answer.json()["complete"] is False

    # Catalog reads what it owes and who waits for it
    waiting = {q["case"]["sku"]: q for q in _questions(api, owner, path)}
    assert set(waiting) == {"SET-47", "SET-99"}
    assert waiting["SET-47"]["skus"] == ["VB-7"]
    assert waiting["SET-99"]["waiting"] == [{"split": answer.json()["id"], "unit": "piece", "quantity": 30}]

    # a draft answers nothing; the approved figure closes the question and the same request can be split in full
    draft = _case(api, editor, path, "SET-47", 12, [(bowl, 5), (plate, 7)], prior=1, approve=False)
    assert {q["case"]["sku"] for q in _questions(api, owner, path)} == {"SET-47", "SET-99"}
    assert _ask(api, editor, path, (draft["id"], "box", 2)).status_code == 409
    _event(api, owner, path, draft, "approved", 0)
    assert {q["case"]["sku"] for q in _questions(api, owner, path)} == {"SET-99"}
    assert _ask(api, editor, path, (partial["id"], "box", 2)).status_code == 409, "a replaced composition is never used"
    full = accepted(_ask(api, editor, path, (draft["id"], "box", 2)))
    assert (_per_sku(full["lines"][0]), full["complete"]) == ({"VA-2": 10, "VB-7": 14}, True)


def test_a_composition_that_lost_its_approval_is_not_used(api):
    owner = account(api, "CaseLoss")
    path = scope(api, owner, "Synthetic cosmetics")
    line = _sku(api, owner, path, "Serum", "SR")
    serum = revision(api, owner, path, "sr-30", "variant", {"name": "Serum 30 ml", "sku": "SR-30", "product": line["id"]})
    market = revision(api, owner, path, "vn", "market", {"name": "Vietnam", "locales": ["vi-VN"]})
    box = _case(api, owner, path, "GIFT-6", 6, [(serum, 6)])
    # fewer pieces than one case: no whole case, everything is remainder
    [small] = accepted(_ask(api, owner, path, (box["id"], "piece", 5)))["lines"]
    assert (small["cases"], small["remainder_pieces"], _per_sku(small)) == (0, 5, {"SR-30": 0})
    outer = _case(api, owner, path, "PALLET", 10, [(box, 10)])
    draft = _case(api, owner, path, "DRAFT", 6, [(serum, 6)], approve=False)
    total_only = _case(api, owner, path, "TOTAL", 6, [])
    [label] = accepted(_ask(api, owner, path, (total_only["id"], "box", 2)))["lines"]
    assert (label["pieces"], label["unassigned_pieces"], label["skus"], label["question"]["reason"]) == (12, 12, [], "sku_quantity_missing")

    def reason(row):
        [line] = accepted(_ask(api, owner, path, (row["id"], "box", 1)))["lines"]
        assert line["pieces"] is None and line["skus"] == []
        return line["question"]["reason"]

    assert reason(outer) == "nested_case"
    assert reason(draft) == "case_not_approved"
    _event(api, owner, path, serum, "withdrawn", 1)
    assert reason(box) == "component_not_current"
    _event(api, owner, path, box, "withdrawn", 1)
    assert reason(box) == "case_not_approved"
    assert _ask(api, owner, path, (market["id"], "box", 1)).status_code == 422


def test_rights_scope_and_replay(api, agency):
    owner, base, ((contact, mine), (_, other)) = agency
    client, brand = next(iter(mine["clients"])), sorted(mine["brands"])
    paths = [f"{base}/clients/{client}/brands/{b}/knowledge" for b in brand]
    foreign = f"{base}/clients/{next(iter(other['clients']))}/brands/{next(iter(other['brands']))}/knowledge"
    can = _sku(api, owner, paths[0], "Sparkling water 330 ml", "CAN-330")
    tray = _case(api, owner, paths[0], "TRAY-24", 24, [(can, 24)])
    bare = _case(api, owner, paths[0], "TRAY-X", None, [])
    stranger, viewer, editor = account(api, "Stranger"), reader(api, owner, "viewer"), reader(api, owner, "editor")

    key = uuid4().hex
    first = accepted(_ask(api, editor, paths[0], (tray["id"], "piece", 100), (bare["id"], "box", 1), key=key))
    assert accepted(_ask(api, editor, paths[0], (tray["id"], "piece", 100), (bare["id"], "box", 1), key=key)) == first
    assert _ask(api, editor, paths[0], (tray["id"], "piece", 101), key=key).status_code == 409
    assert len(_questions(api, viewer, paths[0])) == 1 and _questions(api, owner, paths[0])[0]["waiting"][0]["split"] == first["id"]

    for actor in (stranger, contact, viewer):
        assert _ask(api, actor, paths[0], (tray["id"], "box", 1)).status_code == 404
    for actor in (stranger, contact):
        assert api.get(_route(paths[0]), headers=actor["headers"]).status_code == 404
    for elsewhere in (paths[1], foreign):  # another brand and another customer of the same organization
        assert _ask(api, owner, elsewhere, (tray["id"], "box", 1)).status_code == 404
        assert _questions(api, owner, elsewhere) == []
    # a role that was taken away ends the right at once, also for the replay of an accepted request
    change_fixture_membership(api, owner["tenant"], editor["id"], "viewer")
    assert _ask(api, editor, paths[0], (tray["id"], "piece", 100), (bare["id"], "box", 1), key=key).status_code == 404


def test_a_restricted_sku_stays_hidden_from_staff_who_may_not_read_it(api):
    owner = account(api, "CaseHidden")
    path = scope(api, owner, "Synthetic stationery")
    editor = reader(api, owner, "editor")
    secret = revision(api, owner, path, "pen-x", "product", {"name": "Unreleased pen", "sku": "PEN-X"}, visibility="restricted")
    first = _case(api, owner, path, "PACK", None, [])
    accepted(_ask(api, editor, path, (first["id"], "box", 1)))
    # an open case would show the identifier and the quantity of the hidden SKU to every reader of the brand
    opened = call(api, owner, path, "/revisions", subject="pack", kind="product", expected_revision=1, visibility="public",
                  data={"name": "Pack", "sku": "PACK", "composition": {"total_units": 10, "lines": [{"product": secret["id"], "units": 10}]}})
    assert opened.status_code == 422, opened.text
    closed = _case(api, owner, path, "PACK-R", 10, [(secret, 10)], visibility="restricted")
    assert _per_sku(accepted(_ask(api, owner, path, (closed["id"], "box", 4)))["lines"][0]) == {"PEN-X": 40}
    assert _ask(api, editor, path, (closed["id"], "box", 4)).status_code == 404
    unknown = _case(api, owner, path, "PACK-Q", 10, [(secret, None)], visibility="restricted")
    accepted(_ask(api, owner, path, (unknown["id"], "box", 1)))
    assert {q["case"]["sku"] for q in _questions(api, owner, path)} == {"PACK", "PACK-Q"}
    assert "PACK-Q" not in str(_questions(api, editor, path)) and "PEN-X" not in str(_questions(api, editor, path))

    # an open colour of the hidden pen may be named; staff cannot check its parent, so nothing is split and the queue still answers
    blue = revision(api, owner, path, "pen-b", "variant", {"name": "Blue pen", "sku": "PEN-B", "product": secret["id"]})
    second = _case(api, owner, path, "PACK", 10, [(blue, 10)], prior=1)
    refused = _ask(api, editor, path, (second["id"], "box", 1))
    assert refused.status_code == 404 and secret["id"] not in refused.text
    assert [q["case"]["sku"] for q in _questions(api, owner, path)] == ["PACK-Q"]
    [still] = _questions(api, editor, path)
    assert (still["case"]["sku"], still["reason"], still["skus"]) == ("PACK", "component_not_current", [])


def test_the_question_names_the_composition_that_is_approved_now(api):
    owner = account(api, "CaseMoved")
    path = scope(api, owner, "Synthetic garden tools")
    fork, spade = _sku(api, owner, path, "Fork", "FK"), _sku(api, owner, path, "Spade", "SP")
    first = _case(api, owner, path, "CRATE", None, [])
    accepted(_ask(api, owner, path, (first["id"], "box", 1)))
    second = _case(api, owner, path, "CRATE", 9, [(fork, 4), (spade, None)], prior=1)
    [question] = _questions(api, owner, path)  # only the earlier revision was asked about
    assert (question["case"]["revision"], question["case"]["digest"]) == (second["id"], second["digest"])
    assert (question["reason"], question["skus"]) == ("sku_quantity_missing", ["SP"])
    accepted(_ask(api, owner, path, (second["id"], "piece", 20)))
    [question] = _questions(api, owner, path)
    assert [(w["unit"], w["quantity"]) for w in question["waiting"]] == [("box", 1), ("piece", 20)]
    # the SKU itself gets a new approved revision: the case still names the old one, and Catalog has to confirm it
    third = _case(api, owner, path, "CRATE", 9, [(fork, 4), (spade, 5)], prior=2)
    assert _questions(api, owner, path) == []
    renamed = accepted(call(api, owner, path, "/revisions", subject="sp", kind="product", expected_revision=1, visibility="public",
                            data={"name": "Spade, long handle", "sku": "SP"}))
    _event(api, owner, path, renamed, "approved", 0)
    [line] = accepted(_ask(api, owner, path, (third["id"], "box", 1)))["lines"]
    assert (line["skus"], line["question"]["reason"]) == ([], "component_not_current")


def test_catalog_answers_through_the_route_of_its_own_form(api):
    owner = account(api, "CaseForm")
    path = scope(api, owner, "Synthetic candles")
    items = path.removesuffix("/knowledge") + "/catalog/items"

    def save(code, prior, **data):
        row = accepted(api.post(items, headers=owner["headers"], json={"key": uuid4().hex, "kind": "product", "code": code, "expected_revision": prior,
                                                                       "data": {"name": "Candle " + code, **data}}))
        return _event(api, owner, path, row, "approved", 0)

    candle, box = save("CN-1", 0), save("CN-BOX", 0)
    [line] = accepted(_ask(api, owner, path, (box["id"], "piece", 50)))["lines"]
    assert line["question"]["reason"] == "composition_missing"
    stated = save("CN-BOX", 1, composition={"total_units": 24, "lines": [{"product": candle["id"], "units": 24}]})
    assert _questions(api, owner, path) == []
    # what the form reads can be sent back with a new name, and the composition is still there
    read = accepted(api.get(items + "/" + stated["id"], headers=owner["headers"]))["data"]
    again = save("CN-BOX", 2, composition=read["composition"])
    [line] = accepted(_ask(api, owner, path, (again["id"], "piece", 50)))["lines"]
    assert (line["cases"], line["remainder_pieces"], _per_sku(line), line["question"]) == (2, 2, {"CN-1": 48}, None)


@pytest.mark.parametrize("total,units", [(12, (5, 6)), (12, (5, 8)), (12, (12, None)), (12, (5.5, 6.5)), (0, (None, None)), (12, (0, 12))])
def test_a_composition_that_does_not_add_up_is_refused(api, total, units):
    owner = account(api, "CaseSum")
    path = scope(api, owner, "Synthetic tools")
    parts = [_sku(api, owner, path, "Bit " + code, code) for code in ("BIT-4", "BIT-6")]

    def write(body):
        return call(api, owner, path, "/revisions", subject="kit", kind="product", expected_revision=0, visibility="public",
                    data={"name": "Kit", "sku": "KIT", "composition": body})

    lines = [{"product": part["id"], "units": n} for part, n in zip(parts, units, strict=True)]
    assert write({"total_units": total, "lines": lines}).status_code == 422
    assert write({"total_units": 12, "lines": [lines[0] | {"units": 6}] * 2}).status_code == 422, "one SKU is stated once"
    both = {"product": parts[0]["id"], "variant": parts[1]["id"], "units": 12}
    assert write({"total_units": 12, "lines": [both]}).status_code == write({"total_units": 12, "lines": [{"units": 12}]}).status_code == 422
    kept = accepted(api.get(path + "/revisions/" + parts[0]["id"], headers=owner["headers"]))
    assert "composition" not in kept["data"], "a product without a composition keeps its earlier form"
    for quantity in (0, -1, 1.5, "2", True):
        assert _ask(api, owner, path, (parts[0]["id"], "box", quantity)).status_code == 422
    assert _ask(api, owner, path, (parts[0]["id"], "kg", 1)).status_code == 422


def test_picker_shows_only_visible_approved_cases_even_behind_a_draft(api):
    owner = account(api, "CasePicker")
    path = scope(api, owner, "Synthetic packs")
    viewer = reader(api, owner, "viewer")
    part = _sku(api, owner, path, "Bowl", "BA-1")
    approved = _case(api, owner, path, "SET-3", 3, [(part, 3)])
    later = _case(api, owner, path, "SET-3", None, [], prior=1, approve=False)
    hidden = _case(api, owner, path, "HIDDEN", 9, [(part, 9)], visibility="restricted")

    def options(person):
        return {item["revision"]: item["total_units"] for item in accepted(
            api.get(_route(path) + "/options", headers=person["headers"]))["items"]}

    assert options(owner) == {approved["id"]: 3, hidden["id"]: 9}
    assert options(viewer) == {approved["id"]: 3}
    assert _ask(api, viewer, path, (approved["id"], "box", 1)).status_code == 404
    _event(api, owner, path, later, "approved", 0)
    assert options(viewer) == {}
