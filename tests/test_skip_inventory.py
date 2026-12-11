"""The skip inventory must keep every record, count each family once and touch only the marked block."""

from scripts import skip_inventory


def record(nodeid, reason, when="setup", file="tests/test_a.py"):
    return {"nodeid": nodeid, "file": file, "line": 1, "when": when, "outcome": "skipped", "xfail": False, "reason": "Skipped: " + reason}


def test_every_record_lands_in_exactly_one_family():
    records = [
        record("a", "Set AMC_TEST_PG=1 to run PostgreSQL acceptance tests"),
        record("b", "PostgreSQL registry"),
        record("c", "requires PostgreSQL"),
        record("d", "Real pool lease and scope locks required", when="call"),
        record("e", "needs a browser"),
    ]
    summary = skip_inventory.summarise(records)
    assert (summary["total"], summary["distinct"], summary["call"], summary["xfail"]) == (5, 5, 1, 0)
    assert [family["code"] for family in summary["families"]] == ["A", "B", "C", "D", "?"]
    assert [family["count"] for family in summary["families"]] == [1, 1, 1, 1, 1]


def test_areas_are_ordered_and_keep_their_total(tmp_path):
    records = [record("a", "requires PostgreSQL", file="tests/test_identity_quota.py"), record("b", "requires PostgreSQL", file="tests/test_c3_clarification.py")]
    summary = skip_inventory.summarise(records)
    assert [count for _, count in summary["areas"]] == [1, 0, 0, 1]
    assert summary["files"] == [("tests/test_c3_clarification.py", 1, "C 1"), ("tests/test_identity_quota.py", 1, "C 1")]


def test_render_replaces_only_the_marked_block(tmp_path):
    document = tmp_path / "inventory.md"
    document.write_text(f"head\n{skip_inventory.BEGIN}\nold\n{skip_inventory.END}\ntail\n", encoding="utf-8")
    text = skip_inventory.render(document, [record("tests/test_a.py::x", "requires PostgreSQL")], "evidence.json")
    assert text.startswith("head\n") and text.endswith("tail\n")
    assert "old" not in text and '"requires PostgreSQL" (1)' in text and "`tests/test_a.py` | 1 | C 1" in text
