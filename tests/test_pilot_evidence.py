"""Synthetic WF-06 observations exercise readiness only."""

import json

import pytest

from scripts.pilot_sheet import recalculate

from scripts.pilot_evidence import assess


def observation():
    return dict(
        workflow="WF-06", source_revision="private-source", artifact_revision="private-v2",
        creator="private-author", reviewer="private-checker", recipient="private-reader",
        reviewed_revision="private-v2", used_revision="private-v2", use_confirmed=True,
        manual_minutes=30, work_minutes=12, human_cost_vnd=8000, compute_cost_vnd=400, provider_cost_vnd=25,
    )


def test_complete_observation_reports_totals_without_echoing_inputs():
    record = observation()
    result = assess(dict(record, notes="private-note"))
    assert result == assess(record)
    assert result["complete"] is True and result["missing"] == []
    assert result["saved_minutes"] == 18 and result["total_cost_vnd"] == 8425
    assert "private-" not in json.dumps(result).lower()
    result = assess(dict(record, work_minutes=0, human_cost_vnd=0, compute_cost_vnd=0, provider_cost_vnd=0))
    assert result["complete"] is True and result["saved_minutes"] == 30 and result["total_cost_vnd"] == 0


def test_missing_evidence_self_review_and_unconfirmed_or_stale_use():
    record = observation()
    assert "reviewer" in assess(dict(record, reviewer="private-author\u200b"))["missing"]
    assert "source_revision" in assess(dict(record, source_revision="\u200b"))["missing"]
    empty = assess({})
    assert empty["complete"] is False and empty["missing"] == sorted(record)
    assert empty["saved_minutes"] is None and empty["total_cost_vnd"] is None
    invalid = dict(workflow="WF-07", source_revision=" ", reviewer=" PRIVATE-Author ", recipient=42,
                   reviewed_revision="private-v1", used_revision="private-v3", use_confirmed=1)
    result = assess(dict(record, **invalid, work_minutes=35))
    assert result["complete"] is False and result["missing"] == sorted(invalid)
    assert result["saved_minutes"] == -5 and result["total_cost_vnd"] == 8425
    assert "private-" not in json.dumps(result).lower()


def test_invalid_numbers_suppress_only_the_affected_total():
    record = observation()
    for field in ("manual_minutes", "work_minutes", "human_cost_vnd", "compute_cost_vnd", "provider_cost_vnd"):
        for value in (-1, True, False, 1.5, "9", None, *([0] if field == "manual_minutes" else [])):
            result = assess(dict(record, **{field: value}))
            assert result["complete"] is False and result["missing"] == [field], (field, value)
            if field.endswith("_minutes"):
                assert result["saved_minutes"] is None and result["total_cost_vnd"] == 8425
            else:
                assert result["saved_minutes"] == 18 and result["total_cost_vnd"] is None

def test_cli_rejects_duplicate_fields_and_does_not_echo(monkeypatch, capsys):
    from io import StringIO
    from scripts.pilot_evidence import main

    for record, expected in [('{"workflow":"private-note","workflow":"WF-06"}', 2), ("[]", 2), ('{"a":NaN}', 2), ('{"b":Infinity}', 2),
                             ("{}", 1), (json.dumps(observation()), 0)]:
        monkeypatch.setattr("sys.stdin", StringIO(record))
        assert main() == expected
        output = capsys.readouterr()
        assert "private-" not in output.out + output.err


def _cells():
    cells = dict(B3="demo-order/1", B4=90, B5=30, B6=30000,
                 A35="demo-license", B35=0, C35=0, D35="demo-basis", G35="demo-proof")
    for row in range(15, 25):
        cells[f"C{row}"] = cells[f"D{row}"] = 0
        cells[f"G{row}"] = f"demo-labor-{row}"
    for row in range(27, 32):
        cells[f"E{row}"] = 0
        cells[f"G{row}"] = f"demo-direct-{row}"
    cells.update(C15=8, D15=60000, C16=6, D16=50000, C17=12, D17=55000, E29=2500)
    return cells


def test_recalculate_includes_both_qa_holds_and_excludes_private_evidence():
    assert recalculate(_cells()) == dict(B3="demo-order/1", B5=30, B6=30000, B7=26,
                                         F15_F24=24000, E29=2500, B8=26500)


def test_recalculate_pairs_each_duration_with_its_own_rate():
    cells = _cells()
    cells["D16"], cells["D17"] = cells["D17"], cells["D16"]
    result = recalculate(cells)
    assert (result["B7"], result["F15_F24"], result["B8"]) == (26, 23500, 26000)
    cells = _cells()
    cells["D15"], cells["D16"] = cells["D16"], cells["D15"]
    with pytest.raises(ValueError):
        recalculate(cells)


def test_recalculate_accumulates_exact_fractions_before_testing_whole_vnd():
    cells = dict(_cells(), C23=1, D23=30, C24=1, D24=30)
    result = recalculate(cells)
    assert (result["B7"], result["F15_F24"], result["B8"]) == (28, 24001, 26501)
    cells["D24"] = 31
    with pytest.raises(ValueError):
        recalculate(cells)


@pytest.mark.parametrize("address", [key for key in _cells() if key.startswith("G")])
def test_recalculate_requires_evidence_even_for_zero_rows(address):
    cells = _cells()
    del cells[address]
    with pytest.raises(ValueError):
        recalculate(cells)


@pytest.mark.parametrize("address,value", [
    ("B3", ""), ("A35", " "), ("D35", ""), ("G15", " "), ("G31", False), ("G35", 1),
    ("B4", 89), ("B5", 0), ("B5", 91), ("B6", -1), ("B5", True), ("B6", False),
    ("C15", True), ("D24", False), ("E29", True), ("B35", False), ("C35", False),
    ("C24", -1), ("D24", -1), ("E29", -1), ("C16", 6.0), ("D15", "60000"), ("E29", ""),
    ("E27", 1), ("E28", 1), ("E30", 1), ("E31", 1), ("B35", 1), ("C35", 1),
    ("B7", 26), ("B8", 26500), ("F15", 8000), ("Z99", 0),
])
def test_recalculate_rejects_invalid_inputs_unsupported_costs_and_cached_totals(address, value):
    cells = _cells()
    cells[address] = value
    with pytest.raises(ValueError):
        recalculate(cells)


@pytest.mark.parametrize("fault", ["none", "wrong_formula", "missing_anchor", "repeated_cell", "input_formula", "empty_basis", "missing_cost"])
def test_sheet06_reads_fixed_template_with_simulated_inputs_in_memory(monkeypatch, fault):
    from xml.etree import ElementTree as xml
    from scripts import pilot_sheet as sheet

    # Exercise the original archive and its relationships. Simulate input XML only on the second read.
    read = sheet._xml
    ns = sheet.NS
    seen = 0

    def load(book, name):
        nonlocal seen
        root = read(book, name)
        if name != "xl/worksheets/sheet1.xml":
            return root
        seen += 1
        if seen == 1:
            return root
        inputs = _cells()
        for row in root.findall(f"{ns}sheetData/{ns}row"):
            for cell in list(row.findall(ns + "c")):
                key = cell.get("r")
                if key == "B1" or (fault == "missing_anchor" and key == "A1"):
                    row.remove(cell)
                if key == "B8":
                    if fault == "wrong_formula":
                        cell.find(ns + "f").text = "0"
                    xml.SubElement(cell, ns + "v").text = "99999"  # Cached values cannot substitute for calculation.
                if key not in inputs or key == "B4" or (fault == "missing_cost" and key == "E29"):
                    continue
                cell.clear()
                cell.set("r", key)
                if key == "C15" and fault == "input_formula":
                    xml.SubElement(cell, ns + "f").text = "8"
                if key == "C15" and fault == "repeated_cell":
                    xml.SubElement(row, ns + "c", r=key)
                value = inputs[key]
                if isinstance(value, str):
                    cell.set("t", "inlineStr")
                    rich = xml.SubElement(cell, ns + "is")
                    if key == "G15" and fault == "empty_basis":
                        rich = xml.SubElement(rich, ns + "rPh")
                    xml.SubElement(rich, ns + "t").text = value
                else:
                    xml.SubElement(cell, ns + "v").text = str(value)
        return root

    monkeypatch.setattr(sheet, "_xml", load)
    if fault == "none":
        assert sheet.read_summary(sheet.TEMPLATE) == recalculate(_cells())
    else:
        with pytest.raises(ValueError, match="ledger06.workbook"):
            sheet.read_summary(sheet.TEMPLATE)


def test_sheet06_refuses_empty_template_and_invalid_archives_without_echo(tmp_path):
    from scripts.pilot_sheet import TEMPLATE, read_summary

    invalid = tmp_path / "private-sheet.xlsx"
    invalid.write_bytes(b"invalid")
    for path in (TEMPLATE, invalid, tmp_path / "private-missing.xlsx", tmp_path):
        with pytest.raises(ValueError, match="^ledger06[.]workbook$"):
            read_summary(path)


@pytest.mark.parametrize("code", ["demo-labor-15", "DEMO-LABOR-15"])
def test_sheet06_duplicate_bases_cannot_credit_multiple_rows(code):
    cells = _cells()
    cells["G16"] = code
    with pytest.raises(ValueError):
        recalculate(cells)
