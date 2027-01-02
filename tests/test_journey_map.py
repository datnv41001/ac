"""AD-31 · Bản đồ 10 hành trình: khối trong `docs/AMC-JOURNEY-MAP.md` là khối mà script sinh. Chỉ đọc tệp: không cơ sở dữ liệu, không mạng."""
import re

import pytest

from scripts import journey_map as jm


def test_the_committed_block_is_the_rendered_block():
    assert jm.committed_block(jm.text_of(jm.DOCUMENT)) == "\n".join(jm.render()) + "\n"


def test_every_sentence_of_part_g_has_five_cases_and_a_person_who_takes_over():
    rows = jm.journeys()
    assert [row["id"] for row in rows] == [f"J{n:02d}" for n in range(1, 11)] == list(jm.goals())
    source = jm.text_of(jm.INSTRUCTIONS)
    for row in rows:
        assert f". {row['goal']}" in source and tuple(row["cases"]) == jm.CASES and all(row["cases"].values()) and row["receiver"]
    assert set(re.findall(r"^\| (J\d\d) \S", "\n".join(jm.render()), re.M)) == {row["id"] for row in rows}


@pytest.mark.parametrize("wrong,said", [
    ({"workflows": ["WF-25"]}, "WF-25 is not in the charter"), ({"modules": ["MKT-99"]}, "MKT-99 is not in the charter"),
    ({"steps": {"bước": "/khong-co"}}, "no route /khong-co"), ({"receiver": ""}, "say the receiver"), ({"gap": ""}, "say the gap"),
    ({"cases": {**jm.JOURNEYS["J07"]["cases"], "thiếu quyền": ["tests/test_quotes.py::test_that_is_not_there"]}}, "not a collected test"),
    ({"cases": {**jm.JOURNEYS["J07"]["cases"], "thiếu quyền": []}}, "«thiếu quyền» has no test")])
def test_a_link_to_something_that_does_not_exist_is_refused(wrong, said):
    with pytest.raises(ValueError, match=said):
        jm.check_links(jm.JOURNEYS | {"J07": jm.JOURNEYS["J07"] | wrong})


def test_a_missing_journey_is_refused():
    with pytest.raises(ValueError, match="J10"):
        jm.check_links({code: entry for code, entry in jm.JOURNEYS.items() if code != "J10"})


def test_a_level_cannot_be_overstated():
    entry = {"cases": {case: [f"{case}::t"] for case in jm.CASES}, "steps": {"bước": "/there"}, "unanswered": ""}
    good = {f"{case}::t": {"pg": "passed", "pg_cases": 1} for case in jm.CASES}
    assert jm.level_of(entry, good, "/there") == "L3"
    assert jm.level_of(entry, good, "") == "L2"  # the step has no screen
    assert jm.level_of(entry | {"unanswered": "một phần"}, good, "/there") == "L1"
    assert jm.level_of(entry, {}, "/there") == "L1"
    for result, level in (({"pg": "passed", "pg_cases": 0}, "L2"), ({"sqlite": "passed"}, "L2"), ({"pg": "skipped"}, "L1"), ({"pg": "changed"}, "L1"),
                          ({"sqlite": "passed", "pg": "failed"}, "L1")):
        assert jm.level_of(entry, good | {"thất bại::t": result}, "/there") == level, result


def test_a_test_inside_a_class_is_found_in_the_receipts():
    assert jm.shown_by(["tests/test_a.py::CaseTests::test_b"], {"tests/test_a.py::test_b": {"pg": "passed", "pg_cases": 1}}) == "L3"
    assert jm.shown_by(["tests/test_a.py::test_c"], {"tests/test_a.py::test_b": {"pg": "passed"}}) == "L1"
