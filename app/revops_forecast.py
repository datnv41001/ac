"""Immutable, independently approved monthly forecasts for the campaign finance desk."""
import hashlib
from heapq import nsmallest
import json
from typing import Annotated, Literal, get_args

from fastapi import HTTPException

from pydantic import Field
from sqlalchemy import func, select

from . import period_report as periods
from .campaign_operations_contracts import Id, Money
from .knowledge_contracts import Input
from .knowledge_models import KnowledgeCommand
from .knowledge_store import conflict, missing, parse_time, stamp
from .models import new_id

OP = "revops_forecast"
Basis = Literal["pipeline", "contracts", "trend"]


class Target(Input):
    key: Id
    month: Annotated[str, Field(pattern=r"^20[0-9]{2}-(0[1-9]|1[0-2])$")]
    expected_revision: Annotated[int, Field(strict=True, ge=0, le=2_147_483_647)]


class Propose(Target):
    step: Literal["propose"]
    amount_vnd: Money
    basis: Basis


class Review(Target):
    step: Literal["approve", "reject"]
    proposal_id: Id


def next_period(now):
    cutoff = periods._start(periods._number(periods.month_of(now)) + 1)
    return periods.month_of(cutoff), cutoff


def valid_approval(row):
    if (not row or row.get("status") != "approved" or not row.get("proposal_id")
            or not row.get("proposer") or not row.get("reviewer") or row["proposer"] == row["reviewer"]
            or row.get("basis") not in get_args(Basis) or type(row.get("amount_vnd")) is not int
            or not 0 <= row["amount_vnd"] <= 9_000_000_000_000):
        return False
    try:
        approved = parse_time(row["approved_at"])
        proposed = parse_time(row["proposed_at"])
        if not proposed.tzinfo or next_period(proposed)[0] != row["month"] or proposed > approved:
            return False
        return bool(approved.tzinfo and next_period(approved)[0] == row["month"])
    except (KeyError, AttributeError, ValueError, TypeError, OverflowError):
        return False


def opening(statement, actual):
    # Never fill an absent approval with the reconstructed prior-month comparison.
    if not valid_approval(statement):
        return dict(status="missing", amount_vnd=None, basis=None, approved_at=None, variance_vnd=None)
    amount = statement["amount_vnd"]
    return dict(status="approved", amount_vnd=amount, basis=statement["basis"], approved_at=statement["approved_at"],
                variance_vnd=actual - amount if actual is not None else None)


def _statements(store, campaign_id):
    if not store.approver:
        missing()
    result = KnowledgeCommand.result
    return store.query(KnowledgeCommand).where(
        KnowledgeCommand.operation == OP, KnowledgeCommand.visibility == "restricted",
        result["campaign_id"].as_string() == campaign_id)


def current(store, campaign_id, month):
    result = KnowledgeCommand.result
    query = _statements(store, campaign_id).where(result["month"].as_string() == month)
    row = store.db.scalar(query.order_by(result["revision"].as_integer().desc()).limit(1))
    return row.result if row else {}


HISTORY_SIZE = 6


def history_months(end):
    last = periods._number(end)
    first = max(periods._number("2000-01"), last - HISTORY_SIZE + 1)
    return [periods.month_of(periods._start(n)) for n in range(last, first - 1, -1)]


def history_row(month, row, actual):
    """Project only public finance fields. A rejected or expired proposal never becomes a baseline."""
    item = dict(month=month, net_vnd=actual, revision=0, proposed_at=None, **opening(None, actual))
    if row is None:
        return item
    status = row.get("status")
    try:
        at = parse_time(row["proposed_at"])
        valid = (row["month"] == month and at.tzinfo and next_period(at)[0] == month
                 and type(row["revision"]) is int and row["revision"] > 0
                 and type(row["amount_vnd"]) is int and 0 <= row["amount_vnd"] <= 9_000_000_000_000
                 and row["basis"] in get_args(Basis) and row["proposer"] and row["proposal_id"])
    except (KeyError, AttributeError, ValueError, TypeError, OverflowError):
        valid = False
    if not valid or status not in ("approved", "rejected", "pending"):
        conflict("Không thể xác minh bản dự báo của kỳ đã chọn.")
    item.update(revision=row["revision"], proposed_at=row["proposed_at"])
    if status == "approved":
        approved = opening(row, actual)
        if approved["status"] != "approved":
            conflict("Không thể xác minh phê duyệt đầu kỳ.")
        item.update(approved)
    else:
        if status == "rejected" and (not row.get("reviewer") or row["reviewer"] == row["proposer"]):
            conflict("Không thể xác minh quyết định từ chối.")
        # Only elapsed cutoffs enter this view. Do not mutate an overdue pending receipt.
        item.update(status="expired" if status == "pending" else status,
                    amount_vnd=row["amount_vnd"], basis=row["basis"])
    return item


def _check_movement(entry, month, receipts):
    try:
        receipt = entry["receipt_id"]
        value = entry["amount_vnd"]
        occurred, recorded = parse_time(entry["occurred_at"]), parse_time(entry["recorded_at"])
        kind = entry["kind"]
        if (not isinstance(receipt, str) or not receipt or receipt in receipts
                or not isinstance(entry["rfq_id"], str) or not entry["rfq_id"]
                or type(value) is not int or not value
                or kind not in periods.FIELDS or (kind == "sale" and value < 0)
                or (kind in periods.TAKEN and value > 0) or not occurred.tzinfo or not recorded.tzinfo
                or recorded < occurred or periods.month_of(occurred) != month
                or not entry["sale_month"] or entry["sale_month"] > month
                or (kind == "sale" and entry["sale_month"] != month)):
            conflict("Không thể đối chiếu bút toán của tháng.")
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError):
        conflict("Không thể đối chiếu bút toán của tháng.")
    receipts.add(receipt)
    return occurred, recorded


def _accumulate_order(totals, cancelled, row, late):
    # Keep the first in-month receipt as the anchor, even if it was a positive correction.
    key = row["rfq_id"]
    if key in cancelled:
        conflict("Đơn đã hủy vẫn còn bút toán tiếp theo.")
    if row["kind"] == "cancellation":
        cancelled.add(key)
    if key not in totals:
        if (row["sale_month"] == row["month"]) != (row["kind"] == "sale"):
            conflict("Không xác định được tháng bán của đơn.")
        totals[key] = dict(rfq_id=key, receipt_id=row["receipt_id"], sale_month=row["sale_month"],
                           net_vnd=0, entry_count=0, late_count=0)
    elif row["kind"] == "sale" or row["sale_month"] != totals[key]["sale_month"]:
        conflict("Tháng bán của đơn không nhất quán.")
    order = totals[key]
    order["entry_count"] += 1
    order["late_count"] += int(late)
    order["net_vnd"] += row["amount_vnd"]
    if row["sale_month"] == row["month"] and (order["net_vnd"] < 0 or (key in cancelled and order["net_vnd"])):
        conflict("Biến động không khớp giá trị đơn trong tháng bán.")


def _reductions(totals):
    """Top three for the desk. Counts and signed totals include orders beyond the display limit."""
    negative = [row for row in totals.values() if row["net_vnd"] < 0]
    leaders = nsmallest(3, negative, key=lambda row: (row["net_vnd"], row["rfq_id"]))
    lowest = leaders[0]["net_vnd"] if leaders else None
    return dict(order_count=len(negative), net_vnd=sum(row["net_vnd"] for row in negative),
                largest_count=sum(row["net_vnd"] == lowest for row in negative),
                orders=leaders)


def _rounded_ratio(numerator, denominator):
    """Round once to whole VND, with ties away from zero."""
    return (1 if numerator >= 0 else -1) * ((abs(numerator) + denominator // 2) // denominator)


def _effect_value(amount):
    # A hypothetical volume effect can exceed JSON's interoperable integer range even for small sales totals.
    return str(amount) if amount is not None and abs(amount) >= 2**53 else amount


def _average_change(s0, n0, s1, n1):
    return _rounded_ratio(s1 * n0 - s0 * n1, n0 * n1) if n0 and n1 else None


def _order_metrics(before, after):
    """One original sale per order. Later movements belong to the adjustments bridge."""
    n0, n1 = before["entry_count"], after["entry_count"]
    s0, s1 = before["net_vnd"], after["net_vnd"]
    average_delta = volume = mix = None
    if n0 and n1:
        average_delta = _average_change(s0, n0, s1, n1)
        volume = _rounded_ratio((n1 - n0) * s0, n0)
        mix = s1 - s0 - volume  # Assign the rounding remainder here so the two effects reconcile.
    return dict(previous_count=n0, count=n1, count_delta=n1 - n0,
                previous_average_vnd=_rounded_ratio(s0, n0) if n0 else None,
                average_vnd=_rounded_ratio(s1, n1) if n1 else None,
                average_delta_vnd=average_delta, volume_effect_vnd=_effect_value(volume), average_effect_vnd=_effect_value(mix))


def trace_page(campaign_id, month, statement, book, *, offset, limit, snapshot,
               reductions=False, adjustments=False, compare=False, previous=None):
    """Compare adjacent calendar months from one campaign ledger. Never replace a missing baseline with zero."""
    # Receipt identity and cancellation are final across the pair, not reset at a page boundary.
    receipts, cancelled = set(), set()
    sale_months = {} if compare else None
    prior = None
    if compare and previous is not None and month > "2000-01":
        before = history_months(month)[1]
        if history_row(before, previous, None)["status"] == "approved" and any(row["month"] == before for row in book):
            prior = _month_page(campaign_id, before, previous, book, offset=0, limit=1, snapshot=None,
                                adjustments=True, receipts=receipts, cancelled=cancelled, sale_months=sale_months)

    # Keep legacy cursors unchanged. Comparisons bind both journals, even when late changes offset.
    tag = None
    if compare:
        tag = prior["snapshot"] if prior else "missing"
    page = _month_page(campaign_id, month, statement, book, offset=offset, limit=limit, snapshot=snapshot,
                       reductions=reductions, adjustments=adjustments or compare, comparison_tag=tag,
                       receipts=receipts, cancelled=cancelled, sale_months=sale_months)
    if compare and offset == 0:
        page["comparison"] = None
        if prior:
            changes = {kind: part["net_vnd"] - prior["adjustments"][kind]["net_vnd"]
                       for kind, part in page["adjustments"].items() if kind != "sale"}
            fields = ("month", "revision", "amount_vnd", "net_vnd", "entry_count", "adjustments")
            before_sale, after_sale = prior["adjustments"]["sale"], page["adjustments"]["sale"]
            sales = after_sale["net_vnd"] - before_sale["net_vnd"]
            adjustments_delta = sum(changes.values())
            net = page["net_vnd"] - prior["net_vnd"]
            if sales + adjustments_delta != net:
                conflict("Tổng biến động bán hàng và điều chỉnh không khớp doanh thu ròng.")
            page["comparison"] = dict({key: prior[key] for key in fields}, changes=changes,
                                      order_metrics=_order_metrics(before_sale, after_sale),
                                      sales_delta_vnd=sales, delta_vnd=adjustments_delta, net_delta_vnd=net)
    if not adjustments:
        page.pop("adjustments", None)
    return page


_ADJUSTMENT_KINDS = ("refund", "cancellation", "correction_up", "correction_down")


def _movement_group(entry):
    if entry["kind"] == "correction":
        return "correction_up" if entry["amount_vnd"] > 0 else "correction_down"
    return entry["kind"]


def _month_page(campaign_id, month, statement, book, *, offset, limit, snapshot,
                receipts, cancelled, sale_months, reductions=False, adjustments=False, comparison_tag=None):
    """One signed ledger in posting order. A later page must describe the same movements."""
    rows = [entry for entry in book if entry["month"] == month]
    decision = history_row(month, statement, None)
    if not rows or decision["status"] != "approved":
        conflict("Cần dự báo được duyệt và bút toán phát sinh trong tháng.")

    amount = decision["amount_vnd"]
    summary = dict(campaign_id=campaign_id, month=month, revision=decision["revision"], amount_vnd=amount)
    # Bind the window to the whole ordered month, including changes that offset one another.
    version = hashlib.sha256(json.dumps(summary, sort_keys=True).encode())
    if comparison_tag is not None:
        version.update(b"compare:" + comparison_tag.encode())
    end = periods._start(periods._number(month) + 1)
    balance, late_count = -amount, 0
    page = []
    if reductions or adjustments:
        totals = {}
    if adjustments:
        # Keep increases and decreases separate even when the net correction is zero.
        groups = {key: dict(entry_count=0, net_vnd=0) for key in ("sale", *_ADJUSTMENT_KINDS)}
    for index, entry in enumerate(rows):
        _, recorded = _check_movement(entry, month, receipts)
        line = {key: entry[key] for key in ("receipt_id", "rfq_id", "kind", "amount_vnd", "sale_month",
                                            "occurred_at", "recorded_at")}
        version.update(json.dumps(line, sort_keys=True).encode())
        balance += entry["amount_vnd"]
        late = recorded >= end
        late_count += int(late)
        if reductions or adjustments:
            _accumulate_order(totals, cancelled, entry, late)
            if sale_months is not None and sale_months.setdefault(entry["rfq_id"], entry["sale_month"]) != entry["sale_month"]:
                conflict("Tháng bán của đơn khác nhau giữa hai kỳ.")
        if adjustments:
            kind = _movement_group(entry)
            groups[kind]["entry_count"] += 1
            groups[kind]["net_vnd"] += entry["amount_vnd"]
        if offset <= index < offset + limit:
            page.append(dict(line, late=late, running_variance_vnd=balance))

    tag = version.hexdigest()
    if snapshot is not None and snapshot != tag:
        raise HTTPException(409, "Bút toán đã thay đổi. Mở lại báo cáo để đối chiếu.",
                            headers={"Cache-Control": "private, no-store"})
    if offset >= len(rows):
        raise HTTPException(422, "Vị trí vượt quá số bút toán trong tháng.")
    if reductions:
        summary["reductions"] = _reductions(totals)
    if adjustments:
        summary["adjustments"] = groups
    following = offset + len(page)
    return dict(summary, net_vnd=balance + amount, variance_vnd=balance, entry_count=len(rows), late_count=late_count,
                offset=offset, next_offset=following if following < len(rows) else None, snapshot=tag, entries=page)


def order_trace(campaign_id, month, statement, book, *, current_month, receipt_id, snapshot, compare=False, previous=None):
    """Resolve the order from the selected receipt on the same read as its parent trace."""
    trace_page(campaign_id, month, statement, book, offset=0, limit=1, snapshot=snapshot,
               compare=compare, previous=previous)
    source = next((row for row in book if row["month"] == month and row["receipt_id"] == receipt_id), None)
    if source is None:
        missing()

    # The snapshot covers the selected month and any requested comparison. Later months reflect the latest journal.
    order, sale_month = source["rfq_id"], source["sale_month"]
    cutoff = periods._start(periods._number(current_month) + 1)
    seen, groups = set(), {}
    balance = 0
    previous = None
    cancelled = False
    for row in book:
        if row["rfq_id"] != order:
            continue
        period = row["month"]
        occurred, recorded = _check_movement(row, period, seen)
        balance += row["amount_vnd"]
        cancelled_now = row["kind"] == "cancellation"
        if (row["sale_month"] != sale_month or recorded >= cutoff
                or (row["kind"] == "sale") != (previous is None)
                or (previous is not None and occurred < previous)
                or cancelled or balance < 0 or (cancelled_now and balance != 0)):
            conflict("Không thể đối chiếu lịch sử đơn.")
        previous, cancelled = occurred, cancelled_now
        rows, late = groups.setdefault(period, ([], 0))
        rows.append(row)
        groups[period] = rows, late + int(periods.month_of(recorded) > period)

    # Derive the same positive refund/cancellation magnitudes as the campaign report.
    months, running = [], 0
    for period, (rows, late) in groups.items():
        figures = periods._figures(rows)
        running += figures["net_vnd"]
        months.append(dict(month=period, **figures, running_net_vnd=running, entry_count=len(rows), late_count=late))
    return dict(campaign_id=campaign_id, month=month, snapshot=snapshot, receipt_id=receipt_id, rfq_id=order,
                sale_month=sale_month, current_month=current_month, net_vnd=balance, entry_count=len(seen),
                late_count=sum(item["late_count"] for item in months), months=months)


def analyze_variance(rows, current_month):
    """Compare finished calendar months only. No receipts and zero receipts differ."""
    closed = [row for row in rows if row["month"] < current_month]
    comparable = [row for row in closed if row["status"] == "approved" and row["net_vnd"] is not None]
    errors = [row["variance_vnd"] for row in comparable]
    # Break ties by month, including across years. Exact forecasts have no outlier.
    peak, month = max(((abs(row["variance_vnd"]), row["month"]) for row in comparable), default=(0, None))
    return dict(closed_count=len(closed), compared_count=len(errors),
                above_count=sum(error > 0 for error in errors), below_count=sum(error < 0 for error in errors),
                on_target_count=errors.count(0), net_variance_vnd=sum(errors) if errors else None,
                absolute_error_vnd=sum(map(abs, errors)) if errors else None, largest_month=month if peak else None)


def _order_points(months, book):
    """Validate the entire range together, including orders straddling the two windows."""
    periods_by_month = {month: {} for month in months}
    receipts, cancelled, origins = set(), set(), {}
    movements = {m: dict.fromkeys(("sale", *_ADJUSTMENT_KINDS), 0) for m in months}
    for entry in book:
        month = entry["month"]
        if month not in periods_by_month:
            continue
        _check_movement(entry, month, receipts)
        _accumulate_order(periods_by_month[month], cancelled, entry, False)
        order = entry["rfq_id"]
        origin = entry["sale_month"]
        if origins.setdefault(order, origin) != origin:
            conflict("Tháng bán của đơn khác nhau giữa các kỳ.")
        # Attribute adjustments to their occurrence month, even for sales before the window.
        movements[month][_movement_group(entry)] += entry["amount_vnd"]
        if entry["kind"] != "sale" and origin in periods_by_month and order not in periods_by_month[origin]:
            conflict("Thiếu bút toán bán của đơn trong kỳ.")

    points, net = [], {}
    for month, orders in periods_by_month.items():
        if not orders:
            points.append(dict(month=month, count=None, sales_vnd=None, average_vnd=None))
            continue
        net[month] = sum(order["net_vnd"] for order in orders.values())
        n = sum(order["sale_month"] == month for order in orders.values())
        if sum(movements[month].values()) != net[month]:
            conflict("Tổng bán hàng và điều chỉnh không khớp sổ tháng.")
        total = movements[month]["sale"]
        points.append(dict(month=month, count=n, sales_vnd=total,
                           average_vnd=_rounded_ratio(total, n) if n else None))
    return points, net, movements


def _order_window(points, current_month):
    measured = [p for p in points if p["month"] < current_month and p["count"] is not None]
    count = sum(p["count"] for p in measured)
    gross = sum(p["sales_vnd"] for p in measured)
    return dict(months=points, covered_months=len(measured), count=count if measured else None,
                average_vnd=_rounded_ratio(gross, count) if count else None)


def _window_adjustments(previous, recent, movements, expected_delta):
    result = {}
    change = 0
    for kind in _ADJUSTMENT_KINDS:
        before = sum(movements[p["month"]][kind] for p in previous["months"])
        after = sum(movements[p["month"]][kind] for p in recent["months"])
        change += after - before
        monthly = {p["month"]: _effect_value(movements[p["month"]][kind])
                   for p in previous["months"] + recent["months"]}
        result[kind] = dict(previous_vnd=_effect_value(before), recent_vnd=_effect_value(after),
                            delta_vnd=_effect_value(after - before), by_month_vnd=monthly)
    if change != expected_delta:
        conflict("Chênh lệch các nhóm điều chỉnh không khớp doanh thu hai kỳ.")
    return result


def _peak_adjustment(previous, recent, net):
    """Align calendar positions, newest first. Rank signed adjustments independently of original sales."""
    peak = None
    largest = 0
    for before, after in zip(previous["months"], recent["months"], strict=True):
        left = net[before["month"]] - before["sales_vnd"]
        right = net[after["month"]] - after["sales_vnd"]
        delta = right - left
        if abs(delta) > largest:
            largest = abs(delta)
            peak = dict(previous_month=before["month"], recent_month=after["month"], tie_count=1,
                        previous_vnd=_effect_value(left), recent_vnd=_effect_value(right), delta_vnd=_effect_value(delta))
        elif peak and abs(delta) == largest:
            peak["tie_count"] += 1
    return peak


def _compare_windows(previous, recent, net, movements):
    """Attribute the original sales change first. Reconcile post-sale adjustments to signed net revenue."""
    comparison = dict(previous=previous, recent=recent, count_delta=None, average_delta_vnd=None, impact=None)
    if previous["covered_months"] != HISTORY_SIZE or recent["covered_months"] != HISTORY_SIZE:
        return comparison

    def sales(window):
        return dict(entry_count=window["count"], net_vnd=sum(p["sales_vnd"] for p in window["months"]))

    before, after = sales(previous), sales(recent)
    metrics = _order_metrics(before, after)
    gross_change = after["net_vnd"] - before["net_vnd"]
    net_change = (sum(net[p["month"]] for p in recent["months"])
                  - sum(net[p["month"]] for p in previous["months"]))
    # Exclude the provisional month even when it is present in the trend.
    net_by_month = {p["month"]: _effect_value(net[p["month"]]) for p in previous["months"] + recent["months"]}
    comparison.update(count_delta=metrics["count_delta"], average_delta_vnd=metrics["average_delta_vnd"], impact=dict(
        volume_effect_vnd=metrics["volume_effect_vnd"], average_effect_vnd=metrics["average_effect_vnd"],
        sales_delta_vnd=_effect_value(gross_change), adjustments_delta_vnd=_effect_value(net_change - gross_change),
        net_delta_vnd=_effect_value(net_change), net_by_month_vnd=net_by_month,
        peak_adjustment=_peak_adjustment(previous, recent, net),
        adjustments=_window_adjustments(previous, recent, movements, net_change - gross_change)))
    return comparison


def _peak_snapshot(peak, book):
    # Bind the two journals, even when reassignment or late entries preserve every monthly total.
    months = {peak["previous_month"], peak["recent_month"]}
    digest = hashlib.sha256()
    for row in book:
        if row["month"] in months:
            fields = [row[key] for key in ("month", "rfq_id", "receipt_id", "kind", "amount_vnd")]
            digest.update(json.dumps(fields).encode())
    return digest.hexdigest()


def _rank_adjustments(peak, book):
    """One contribution per order, regardless of the number of movements or the sale month."""
    months = (peak["previous_month"], peak["recent_month"])
    grouped = {}
    # Keep equal-net orders in both journals. They can still move between categories.
    remainder = [dict.fromkeys(_ADJUSTMENT_KINDS, 0) for _ in months]
    for entry in book:
        if entry["kind"] == "sale" or entry["month"] not in months:
            continue
        side = months.index(entry["month"])
        order = entry["rfq_id"]
        if order not in grouped:
            grouped[order] = [dict.fromkeys(_ADJUSTMENT_KINDS, 0) for _ in months]
        kind = _movement_group(entry)
        grouped[order][side][kind] += entry["amount_vnd"]
        remainder[side][kind] += entry["amount_vnd"]
    if [_effect_value(sum(groups.values())) for groups in remainder] != [peak["previous_vnd"], peak["recent_vnd"]]:
        conflict("Tổng điều chỉnh theo đơn không khớp hai tháng.")

    changes = {key: sum(after.values()) - sum(before.values()) for key, (before, after) in grouped.items()}
    increases = sum(v for v in changes.values() if v > 0)
    decreases = sum(v for v in changes.values() if v < 0)
    if _effect_value(increases + decreases) != peak["delta_vnd"]:
        conflict("Tổng chênh lệch theo đơn không khớp hai tháng.")
    leaders = nsmallest(3, (key for key, delta in changes.items() if delta),
                        key=lambda key: (-abs(changes[key]), key))
    orders = []

    def journals(values):
        return {month: {k: _effect_value(v) for k, v in groups.items()}
                for month, groups in zip(months, values, strict=True)}

    for key in leaders:
        before, after = grouped[key]
        for rest, groups in zip(remainder, grouped[key], strict=True):
            for kind, value in groups.items():
                rest[kind] -= value
        orders.append(dict(rfq_id=key, previous_vnd=_effect_value(sum(before.values())),
                           recent_vnd=_effect_value(sum(after.values())), delta_vnd=_effect_value(changes[key]),
                           by_month_vnd=journals(grouped[key]),
                           changes={k: _effect_value(after[k] - before[k]) for k in _ADJUSTMENT_KINDS}))
    return dict(orders=orders, other_by_month_vnd=journals(remainder), order_count=sum(bool(v) for v in changes.values()),
                increase_vnd=_effect_value(increases), decrease_vnd=_effect_value(decreases),
                other_delta_vnd=_effect_value(increases + decreases - sum(changes[k] for k in leaders)))


def peak_orders(store, campaign_id, end, book, current_month, snapshot):
    months = [dict(month=m) for m in history_months(end)]
    pair = order_trend(months, book, current_month, compare_periods=True)["comparison"]
    peak = pair and pair["impact"] and pair["impact"]["peak_adjustment"]
    if not peak or (snapshot is not None and snapshot != pair["peak_snapshot"]):
        conflict("Cặp tháng đã thay đổi hoặc chưa đủ dữ liệu. Mở lại báo cáo.")
    # A difference exposes both sides, so a single approved month is insufficient.
    for month in (peak["previous_month"], peak["recent_month"]):
        if history_row(month, current(store, campaign_id, month) or None, None)["status"] != "approved":
            conflict("Cần dự báo được duyệt cho cả hai tháng để xem đơn.")
    return dict(campaign_id=campaign_id, month=end, peak=peak, snapshot=pair["peak_snapshot"],
                **_rank_adjustments(peak, book))


def order_trend(rows, book, current_month, *, compare_periods=False):
    """Keep the selected trend intact. Compare two fixed six-month windows ending at the last closed month."""
    months = [row["month"] for row in rows]
    size = HISTORY_SIZE
    offset = int(months[0] == current_month)
    needed = 2 * size + offset
    end = periods._number(months[0])
    available = compare_periods and end - needed + 1 >= periods._number("2000-01")
    if available:
        months.extend(periods.month_of(periods._start(end - i)) for i in range(len(months), needed))
    points, net, movements = _order_points(months, book)
    trend = _order_window(points[:size], current_month)
    if not compare_periods:
        return trend
    trend["comparison"] = None
    if available:
        recent = _order_window(points[offset:offset + size], current_month)
        previous = _order_window(points[offset + size:], current_month)
        trend["comparison"] = _compare_windows(previous, recent, net, movements)
        impact = trend["comparison"]["impact"]
        if impact and impact["peak_adjustment"]:
            trend["comparison"]["peak_snapshot"] = _peak_snapshot(impact["peak_adjustment"], book)
    return trend


def history(store, campaign_id, end, book):
    months = history_months(end)
    result = KnowledgeCommand.result
    key = result["month"].as_string()
    position = func.row_number().over(partition_by=key, order_by=result["revision"].as_integer().desc())
    ranked = (_statements(store, campaign_id).where(key.in_(months))
              .with_only_columns(result, position.label("position")).subquery())
    latest = {row["month"]: row for row in store.db.scalars(select(ranked.c.result).where(ranked.c.position == 1))}
    totals = {}
    for entry in book:
        month = entry["month"]
        if month in months:
            totals[month] = totals.get(month, 0) + entry["amount_vnd"]
    return dict(campaign_id=campaign_id, month=end, months=[history_row(m, latest.get(m), totals.get(m)) for m in months])


def preview(store, campaign_id):
    month, cutoff = next_period(store.now())
    row = current(store, campaign_id, month)
    status = row.get("status", "empty")
    return dict(month=month, cutoff_at=cutoff.isoformat(), revision=row.get("revision", 0), status=status,
                proposal_id=row.get("proposal_id"), amount_vnd=row.get("amount_vnd"), basis=row.get("basis"),
                proposed_at=row.get("proposed_at"), approved_at=row.get("approved_at"),
                can_propose=status in ("empty", "rejected"),
                can_review=status == "pending" and store.actor != row["proposer"])


def record(store, campaign_id, body):
    if not store.approver:
        missing()

    def apply(at):
        # Command admission uses server time under the brand lock. A retry only reads
        # the original actor's receipt, even when the month has since rolled over.
        if body.month != next_period(at)[0]:
            conflict("Chỉ được ghi dự báo cho tháng kế tiếp. Tải lại để kiểm tra kỳ.")
        prior = current(store, campaign_id, body.month)
        if prior.get("revision", 0) != body.expected_revision:
            conflict("Phiên bản đã thay đổi. Kiểm tra lại dự báo trước khi tiếp tục.")
        receipt = new_id()
        if isinstance(body, Propose):
            if prior and prior["status"] != "rejected":
                conflict("Kỳ đã có dự báo chờ duyệt hoặc đã chốt.")
            row = dict(campaign_id=campaign_id, month=body.month, status="pending", amount_vnd=body.amount_vnd,
                       basis=body.basis, proposed_at=stamp(at), proposal_id=receipt, proposer=store.actor,
                       reviewer=None, approved_at=None)
        else:
            if prior.get("status") != "pending" or prior["proposal_id"] != body.proposal_id:
                conflict("Cần đúng bản dự báo đang chờ duyệt.")
            if prior["proposer"] == store.actor:
                conflict("Cần người có quyền tài chính khác xét dự báo.")
            if at < parse_time(prior["proposed_at"]):
                conflict("Thời điểm xét sớm hơn đề xuất. Kiểm tra lại đồng hồ máy chủ.")
            approve = body.step == "approve"
            row = dict(prior, status="approved" if approve else "rejected", reviewer=store.actor,
                       approved_at=stamp(at) if approve else None)
        row.update(id=receipt, step=body.step, recorded_at=stamp(at), revision=body.expected_revision + 1)
        return row, "restricted", None

    row = store.command(OP, body, apply, target=campaign_id)
    return {k: row[k] for k in ("id", "month", "revision", "step", "proposal_id", "status")}
