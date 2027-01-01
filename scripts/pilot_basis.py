"""Allocation of the 16 fixed sheet-06 evidence cells to validated WF-06 receipts."""
from .pilot_budget import _identifier, _identity

LABOR = tuple(range(15, 25))
ROWS = (*LABOR, *range(27, 32), 35)
MAX_CELL = 999_999_999_999_999


class BasisMismatch(ValueError):
    def __init__(self, address):
        super().__init__("ledger06.basis")
        self.address = address


def check_codes(codes):
    """Exact match across sources, normalized uniqueness within one register."""
    seen = set()
    for i in ROWS:
        key = f"G{i}"
        code = codes.get(key)
        if not _identifier(code) or _identity(code) in seen:
            raise BasisMismatch(key)
        seen.add(_identity(code))


def reconcile_basis(ledger, cells=None):
    """One labor row may pay several receipts. A receipt may span several rates."""
    summary = ledger["summary"]
    if not _identifier(summary["B3"]) or any(summary[k] > MAX_CELL for k in ("B6", "E29")):
        raise ValueError("ledger06.summary")
    rows = ledger.get("rows")
    if not isinstance(rows, dict) or set(rows) != {f"G{i}" for i in ROWS}:
        raise ValueError("ledger06.basis")
    codes = {key: row.get("basis_id") for key, row in rows.items() if isinstance(row, dict)}
    check_codes(codes)
    receipts = {line["evidence_id"]: line for line in ledger["lines"]}
    direct = {key for key, r in receipts.items() if r["compute_cost_vnd"] or r["provider_cost_vnd"]}
    trace = {line["version"]["revision"]: [] for line in receipts.values()}
    minutes = dict.fromkeys(receipts, 0)
    labor = dict.fromkeys(receipts, 0)
    linked = set()
    for i in ROWS:
        key = f"G{i}"
        row = rows[key]
        if cells is not None and codes[key] != cells[key]:
            raise BasisMismatch(key)
        if i in LABOR:
            rate, parts = row.get("rate_vnd"), row.get("minutes")
            if (set(row) != {"basis_id", "minutes", "rate_vnd"} or type(rate) is not int
                    or not 0 <= rate <= MAX_CELL or not isinstance(parts, dict)):
                raise BasisMismatch(key)
            for ref, value in parts.items():
                if ref not in receipts or type(value) is not int or not 0 <= value <= MAX_CELL:
                    raise BasisMismatch(key)
                # A wait-only or zero-cost receipt needs one explicit link. No zero padding.
                if value == 0 and (ref in linked or ref in direct or receipts[ref]["work_minutes"]):
                    raise BasisMismatch(key)
                minutes[ref] += value
                labor[ref] += value * rate
            total = sum(parts.values())
            if total > MAX_CELL or (cells is not None and (total != cells[f"C{i}"] or rate != cells[f"D{i}"])):
                raise BasisMismatch(key)
            refs = parts.keys()
        elif i == 29:
            refs = row.get("receipts")
            if (set(row) != {"basis_id", "receipts"} or not isinstance(refs, list)
                    or len(refs) != len(direct) or not all(isinstance(x, str) for x in refs) or set(refs) != direct):
                raise BasisMismatch(key)
        else:
            if set(row) != {"basis_id"}:
                raise BasisMismatch(key)
            continue
        linked.update(refs)
        for revision in {receipts[ref]["version"]["revision"] for ref in refs}:
            trace[revision].append(key)

    for ref, line in receipts.items():
        # Keep the numerator until each individual receipt has balanced exactly.
        if (ref not in linked or minutes[ref] != line["work_minutes"]
                or labor[ref] != 60 * line["human_cost_vnd"]):
            raise ValueError("ledger06.allocation")
    return [{"revision": revision, "cells": trace[revision]} for revision in sorted(trace)]


def attach_demo_basis(record):
    """Only for the synthetic two-hold example, never derive a user's evidence."""
    ledger = record["ledger06"]
    rows = {f"G{i}": {"basis_id": f"demo-row-{i}"} for i in ROWS}
    for i in LABOR:
        rows[f"G{i}"].update(minutes={}, rate_vnd=0)
    lines = ledger["lines"]
    for line, (i, rate) in zip(lines, [(17, 60000), (21, 50000), (22, 55000)][:len(lines)], strict=True):
        rows[f"G{i}"].update(minutes={line["evidence_id"]: line["work_minutes"]}, rate_vnd=rate)
    rows["G29"]["receipts"] = [line["evidence_id"] for line in lines]
    ledger["rows"] = rows
    return record
