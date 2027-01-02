"""AD-12 · Ma trận 24 workflow: khối trong `docs/AMC-WORKFLOW-MATRIX.md` là khối mà script sinh từ bảng workflow của điều lệ và từ các
liên kết «đã đọc». Phép thử đồng bộ chỉ đọc tệp: không cơ sở dữ liệu, không mạng."""
import json
import re

import pytest

from scripts import workflow_matrix as wm


def rows_of(document):
    return [[c.strip() for c in line[1:-1].split("|")] for line in document.split("\n") if re.match(r"^\| WF-\d\d ", line)]


def test_the_committed_block_is_the_rendered_block():
    assert wm.committed_block(wm.text_of(wm.DOCUMENT)) == "\n".join(wm.render()) + "\n"
    assert wm.main(["--check"]) == 0


def test_every_workflow_stands_once_with_its_output_its_next_check_and_the_level_that_follows_from_its_links():
    flows, rows = wm.workflows(), rows_of(wm.committed_block(wm.text_of(wm.DOCUMENT)))
    assert [f["id"] for f in flows] == [f"WF-{n:02d}" for n in range(1, 25)] == [r[0].split()[0] for r in rows] == list(wm.READ_LINKS)
    source = wm.text_of(wm.CHARTER)
    for flow, row in zip(flows, rows):
        assert " ".join(part for part in (flow["output"], flow["check"]) if part) + " |" in source  # verbatim, nothing dropped
        assert (row[0], row[1], row[3]) == (f"{flow['id']} {flow['name']}", flow["output"], flow["check"] or "—")
        assert row[5] == wm.level_of(wm.READ_LINKS[flow["id"]])
        assert row[6] == (wm.SCREENS[flow["id"]][0] or "chưa có, chỉ API")


def test_a_row_names_a_screen_only_when_a_loaded_script_calls_its_route():
    assert [code for code, (script, _) in wm.check_screens().items() if script is None] == ["WF-10", "WF-11", "WF-14", "WF-16", "WF-23"]
    assert "19 trong 24 dòng có màn hình" in wm.committed_block(wm.text_of(wm.DOCUMENT))
    for code, wrong, said in (("WF-23", ("weekly-report.js", "/weekly-handovers"), "does not call"), ("WF-01", ("not-there.js", "/leads"), "not loaded"),
                              ("WF-18", (None, "/weekly-report"), "has a screen now"), ("WF-14", (None, "/not-a-route"), "no route holds")):
        with pytest.raises(ValueError, match=f"{code}: .*{said}"):
            wm.check_screens(wm.SCREENS | {code: wrong})
    with pytest.raises(ValueError, match="WF-24: one screen entry"):
        wm.check_screens({code: entry for code, entry in wm.SCREENS.items() if code != "WF-24"})


def test_the_24_workflows_are_the_ones_of_the_catalog_and_the_catalog_keeps_its_label():
    catalog = json.loads(wm.text_of("catalog/workflows.json"))
    names = {w["id"]: w["status"] for w in catalog}
    assert list(names) == [f"{f['id']} {f['name']}" for f in wm.workflows()] and set(names.values()) == {"specification_only"}


def test_a_level_cannot_be_overstated():
    link = {"output": ["tests/test_api.py::a"], "check": ["tests/test_api.py::b"], "missing": "", "beyond": "x"}
    assert wm.level_of(link) == "có"
    assert wm.level_of(link | {"missing": "một bước"}) == "một phần"
    assert wm.level_of(link | {"check": []}) == wm.level_of(link | {"output": []}) == "một phần"
    assert wm.level_of(link | {"output": [], "check": []}) == "chưa có"
    good = wm.READ_LINKS["WF-14"]
    for wrong, said in (({"check": ["tests/test_contact_sequences.py::test_that_is_not_there"]}, "not a collected test"),
                        ({"check": ["tests/test_not_there.py::test_x"]}, "not a collected test"),
                        ({"check": [], "missing": ""}, "says what is missing"), ({"beyond": ""}, "beyond")):
        with pytest.raises(ValueError, match=said):
            wm.check_links(wm.READ_LINKS | {"WF-14": good | wrong})
    with pytest.raises(ValueError, match="WF-24"):
        wm.check_links({k: v for k, v in wm.READ_LINKS.items() if k != "WF-24"})


def test_the_three_closed_gaps_are_walked_to_their_check():
    for flow, file in (("WF-10", "test_reply_drafts"), ("WF-14", "test_contact_sequences"), ("WF-23", "test_weekly_handover")):
        link = wm.READ_LINKS[flow]
        assert wm.level_of(link) == "có" and any(file in node for node in link["output"]) and any(file in node for node in link["check"])
