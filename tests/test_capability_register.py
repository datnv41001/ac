"""AD-30 · Sổ năng lực theo từng lượt gọi adapter là khối mà script sinh từ hợp đồng, bản ghi và biên nhận. Chỉ đọc tệp, không gọi mô hình."""
import re

import pytest

from scripts import capability_register as cr
from scripts import workflow_matrix as wm


def test_the_committed_block_is_the_rendered_block():
    from scripts.journey_map import committed_block
    assert committed_block(cr.text_of(cr.DOCUMENT), cr.DOCUMENT, cr.BEGIN, cr.END) == "\n".join(cr.render()) + "\n"


def test_every_call_answers_the_fifteen_items_and_roles_keep_their_label():
    calls = cr.calls()
    invocation = [item for kind, item in cr.part_h() if kind == "invocation"]
    assert len(invocation) == 15 and len(cr.part_h()) == 31
    for call in calls:
        assert list(call["items"]) == invocation
        assert [item for item, found in call["items"].items() if None in found.values()] == []
    roles = cr.roles()
    assert len(roles) == 37 and {role for role, row in roles.items() if row["adapters"]} == {call["role"] for call in calls}
    assert all(row["level"] == "L0" for row in roles.values() if not row["adapters"])
    assert "`specification_only` 37" in cr.render()[0]


def test_the_calls_are_the_adapters_the_application_binds():
    from app import registry_adapters
    for call in cr.calls():
        assert registry_adapters.ROLES[call["skill"]] == call["role"]


def test_a_contract_that_leaves_an_item_out_is_shown():
    assert cr.value({}, {}, "fallback") is None and cr.value({}, {"tools": []}, "tools") == []
    assert (cr.said(None), cr.said([]), cr.said(["a", "b"])) == ("chưa ghi", "không có", "a, b")


def test_a_run_kept_in_two_files_counts_once_and_a_failed_try_is_not_a_good_one(monkeypatch):
    run = {"run_id": "r1", "workflow": "WF-X/y@1", "journal": [{"skill": "content", "outcome": o, "input_tokens": 5, "output_tokens": 2} for o in ("invalid_plan", "ok")]}
    monkeypatch.setattr(cr, "records", lambda: [("a", {"rows": [run]}), ("b", run)])
    assert cr.recorded() == {("WF-X/y@1", "content"): {"calls": 2, "good": 1, "given": 10, "made": 4}}


@pytest.mark.parametrize("change,said", [
    (lambda m: m.setattr(cr, "CALLS", {k: v for k, v in cr.CALLS.items() if k != (cr.W13, "seo")}), "seo: one entry per call"),
    (lambda m: m.setitem(cr.CALLS, (cr.W13, "seo"), ("a", "b", ("quotes::that_is_not_there",))), "not a collected test"),
    (lambda m: m.setitem(cr.CALLS, (cr.W13, "seo"), ("a", "", cr.H13)), "say the output, the receiver"),
    (lambda m: m.setitem(cr.COMPARED, cr.W13, ("x", {cr.STUDY: ("99/99",)}, "y")), "does not say 99/99"),
    (lambda m: m.setattr(cr, "FIELDS", {k: v for k, v in cr.FIELDS.items() if k != "lịch sử"}), "lịch sử")])
def test_a_link_to_something_that_does_not_exist_is_refused(monkeypatch, change, said):
    change(monkeypatch)
    with pytest.raises(ValueError, match=said):
        cr.check_links()


def test_the_workflow_table_does_not_call_a_tested_workflow_a_specification():
    rows = dict(re.findall(r"^\| (WF-\d\d) [^|]*\| ([^|]+) \|", cr.text_of(cr.DOCUMENT), re.M))
    tested = {flow for flow, link in wm.READ_LINKS.items() if wm.level_of(link) == "có"}
    assert len(rows) == 24 and [flow for flow in tested if rows[flow].startswith("Đặc tả")] == []
