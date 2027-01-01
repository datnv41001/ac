"""Reconcile a separate simulated register against already validated WF-06 receipts."""
from .pilot_basis import reconcile_basis
from .pilot_budget import _same_version


class LedgerMismatch(ValueError):
    """Report a trusted source location, never the contents of a disputed line."""

    def __init__(self, issue, charge, line):
        super().__init__("ledger06." + issue)
        self.location = {"revision": charge["version"]["revision"], "line": line}


def _summary(terms, result):
    return {
        "B3": f'{terms["id"]}/{terms["order_revision"]}',
        "B5": terms["limit_minutes"], "B6": terms["limit_vnd"],
        "B7": result["work_minutes"], "F15_F24": result["human_cost_vnd"],
        "E29": result["compute_cost_vnd"] + result["provider_cost_vnd"],
        "B8": result["total_cost_vnd"],
    }


def reconcile(record, result, measures, workbook=None, *, require_basis=False):
    """Reject the whole statement on discrepancy, without echoing private identifiers or values."""
    ledger = record.get("ledger06")
    terms = record["order"]["terms"]
    if (not isinstance(ledger, dict) or set(ledger) - {"rows"} != {"terms", "lines", "summary"}
            or not _same_version(ledger["terms"], terms) or not isinstance(ledger["lines"], list)):
        raise ValueError("ledger06.order")
    expected = {charge["id"]: charge for edition in record["editions"] for charge in edition.get("costs", [])}
    if not expected:
        raise ValueError("ledger06.empty")
    fields = {"cost_id", "evidence_id", "parent", "version", *measures}
    for number, line in enumerate(ledger["lines"], 1):
        if not isinstance(line, dict) or set(line) != fields or not isinstance(line["cost_id"], str):
            raise ValueError("ledger06.line")
        charge = expected.pop(line["cost_id"], None)
        if charge is None:
            raise ValueError("ledger06.duplicate_or_unknown")
        if (not _same_version(line["version"], charge["version"])
                or line["parent"] != charge["parent"] or line["evidence_id"] != charge["evidence_id"]):
            raise LedgerMismatch("binding", charge, number)
        for key in measures:
            if type(line[key]) is not int or line[key] != charge[key]:
                raise LedgerMismatch(key, charge, number)
    if expected:
        raise LedgerMismatch("missing", next(iter(expected.values())), None)
    if not _same_version(ledger["summary"], _summary(terms, result)):
        raise ValueError("ledger06.summary")
    cells = None
    if workbook is not None:
        from .pilot_sheet import read_inputs

        summary, cells = read_inputs(workbook)
        if not _same_version(summary, ledger["summary"]):
            raise ValueError("ledger06.workbook")
    groups = {"held_vnd": 0, "returned_vnd": 0, "used_vnd": 0}
    for row in result["editions"]:
        groups[row["state"] + "_vnd"] += row["total_cost_vnd"]
    status = dict(lines=len(ledger["lines"]), workbook_checked=workbook is not None, **groups)
    if require_basis or workbook is not None or "rows" in ledger:
        status["basis"] = reconcile_basis(ledger, cells)
    return status


def attach_demo_ledger(record, measures):
    """Only for --example-multi. Never manufacture the operator's comparison data."""
    lines = [
        dict(cost_id=c["id"], parent=c["parent"], evidence_id=c["evidence_id"], version=c["version"].copy(),
             **{name: c[name] for name in measures})
        for edition in record["editions"] for c in edition.get("costs", [])
    ]
    full = len(lines) == 3
    record["ledger06"] = dict(
        terms=record["order"]["terms"].copy(), lines=lines,
        summary=dict(B3="demo-order/1", B5=30, B6=30000, B7=26 if full else 14, F15_F24=24000 if full else 13000,
                     E29=2500 if full else 1500, B8=26500 if full else 14500),
    )
    return record
