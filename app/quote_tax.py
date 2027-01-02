"""Lab-only VND arithmetic for independently approved, caller-supplied policies.

The caller must establish authorization and load trusted policy revisions. This
module cannot grant a role, publish a rate, or infer tax for an older quote.
"""
from collections import defaultdict
from datetime import date
import re


_BPS = 10_000
_MAX_VND = 9_000_000_000_000  # Same ceiling as the campaign's order amount.
_EVIDENCE = {"version", "proposer", "approver", "approved", "basis_ref", "valid_from", "valid_until"}


def _day(value):
    if type(value) is date:
        return value
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("Expected an explicit business date")
    return date.fromisoformat(value)


def _text(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip() and value.isprintable()


def _policy(raw, on, required):
    if not isinstance(raw, dict) or raw.keys() != _EVIDENCE | required:
        raise ValueError("Missing or unexpected policy fields")
    if not all(_text(raw[k]) for k in ("version", "proposer", "approver", "basis_ref")):
        raise ValueError("Missing policy evidence")
    if raw["approved"] is not True or raw["proposer"].casefold() == raw["approver"].casefold():
        raise ValueError("An independent approval is required")
    start, end = _day(raw["valid_from"]), _day(raw["valid_until"])
    if not start <= on <= end:
        raise ValueError("Policy is not in force on the quotation date")
    return dict(raw, valid_from=start.isoformat(), valid_until=end.isoformat())


def _rounding(raw, on):
    rule = _policy(raw, on, {"method", "scope"})
    if rule["method"] != "half_up" or rule["scope"] not in ("line", "invoice"):
        raise ValueError("Unsupported rounding rule")
    return rule


def _money(value):
    if type(value) is not int or not 0 < value <= _MAX_VND:
        raise ValueError("Expected a positive whole VND amount within the order limit")
    return value


def _thousandths(value):
    if type(value) is int:
        value = str(value)
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,3})?", value):
        raise ValueError("Expected a decimal quantity with at most three fractional digits")
    whole, _, fraction = value.partition(".")
    scaled = int(whole) * 1000 + int(fraction.ljust(3, "0"))
    if scaled == 0:
        raise ValueError("Expected a positive quantity")
    return scaled


def _half_up(numerator, denominator):
    whole, remainder = divmod(numerator, denominator)
    return whole + (2 * remainder >= denominator)


def line_amount_vnd(unit_price_vnd, quantity, *, rounding, as_of, basis_quantity="1"):
    """Round an exact price extension once, before any allocation of tax."""
    _rounding(rounding, _day(as_of))
    return _money(_half_up(_money(unit_price_vnd) * _thousandths(quantity), _thousandths(basis_quantity)))


def _line(raw, on):
    if not isinstance(raw, dict) or raw.keys() != {"product_id", "amount_vnd", "tax", "rate"}:
        raise ValueError("Each line needs an item, amount, tax mode and approved rate")
    rate = _policy(raw["rate"], on, {"product_id", "rate_bps"})
    if not _text(raw["product_id"]) or rate["product_id"] != raw["product_id"]:
        raise ValueError("Rate does not cover the selected product")
    if type(rate["rate_bps"]) is not int or not 0 <= rate["rate_bps"] <= _BPS:
        raise ValueError("Expected integer basis points from 0 to 10000")
    if raw["tax"] not in ("included", "excluded"):
        raise ValueError("An explicit tax mode is required")
    return dict(raw, rate=rate, amount_vnd=_money(raw["amount_vnd"]))


def _allocate(rows, rate, mode, scope):
    # Each bucket shares a denominator. A half-dong tie rounds up for tax.
    denominator = _BPS + rate if mode == "included" else _BPS
    remainders = []
    for row in rows:
        tax, remainder = divmod(row["amount_vnd"] * rate, denominator)
        row["tax_vnd"] = tax
        if scope == "line":
            row["tax_vnd"] += int(2 * remainder >= denominator)
        else:
            remainders.append(remainder)
    if scope == "invoice":
        extra = _half_up(sum(remainders), denominator)
        # Stable sort keeps original line order for equal remainders.
        order = sorted(range(len(rows)), key=remainders.__getitem__, reverse=True)
        for index in order[:extra]:
            rows[index]["tax_vnd"] += 1
    for row in rows:
        row["net_vnd"] = row["amount_vnd"] - (row["tax_vnd"] if mode == "included" else 0)
        row["gross_vnd"] = row["net_vnd"] + row["tax_vnd"]


def tax_breakdown(lines, *, rounding, as_of):
    """Keep each item's approved rate and reconcile each rate/mode independently."""
    on = _day(as_of)
    rule = _rounding(rounding, on)
    if not isinstance(lines, list) or not 1 <= len(lines) <= 50:
        raise ValueError("Expected 1 to 50 quotation lines")
    rows = [_line(line, on) for line in lines]
    buckets = defaultdict(list)
    for row in rows:
        buckets[row["rate"]["rate_bps"], row["tax"]].append(row)
    for (rate, mode), group in buckets.items():
        _allocate(group, rate, mode, rule["scope"])
    net = sum(row["net_vnd"] for row in rows)
    tax = sum(row["tax_vnd"] for row in rows)
    return dict(as_of=on.isoformat(), rounding=rule, lines=rows, net_vnd=net, tax_vnd=tax, gross_vnd=_money(net + tax))
