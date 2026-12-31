"""Monthly campaign outcomes and money, read from one scoped sandbox journal."""
from collections import Counter, defaultdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from . import campaign_operations as operations, period_report as periods, revops_costs as costs, revops_forecast as forecasts
from .campaign_planner import campaign_store
from .campaign_role_desk import Desk, Role, ROUTING, scope_rows
from .claim_desk import no_cache
from .database import get_db
from .input_rules import Offset
from .knowledge_models import KnowledgeCommand
from .knowledge_store import aware, missing, parse_time
from .models import User
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}",
                   tags=["Campaign RevOps"], dependencies=[Depends(no_cache)])


CHECKS = {
    "price": "So sánh mức giá, bậc số lượng và điều kiện đã giới thiệu với báo giá.",
    "timing": "Đối chiếu thời điểm tiếp cận với ngày khách cần hàng.",
    "fit": "Rà lại nhóm khách mục tiêu và nhu cầu mà nội dung đã nêu.",
    "supply": "Kiểm tra căn cứ tồn kho và khả năng giao trước khi cập nhật nội dung.",
    "other": "Nhờ Sales tổng hợp điểm cần xem lại, bỏ thông tin cá nhân.",
    "unclassified": "Thống nhất cách chọn nhóm khi đóng cơ hội. Không suy lý do từ ghi chú.",
}


def feedback_counts(closes, month):
    # Never parse or return sales prose. Historical and unsupported values share one neutral bucket.
    counts = Counter()
    for row in closes:
        if periods.month_of(parse_time(row["at"])) != month:
            continue
        code = row.get("factor")
        if not isinstance(code, str) or code not in CHECKS:
            code = "unclassified"
        counts[code, row["status"]] += 1
    return [dict(code=code, won=counts[code, "won"], lost=counts[code, "lost"], next_check=check)
            for code, check in CHECKS.items() if counts[code, "won"] or counts[code, "lost"]]


def first_closes(versions):
    """Take the first terminal revision per opportunity BEFORE filtering by month."""
    seen = set()
    for deal_id, status, at, *factor in versions:
        if deal_id and status in {"won", "lost"} and deal_id not in seen:
            seen.add(deal_id)
            yield {"status": status, "at": at, "factor": factor[0] if factor else None}


def desk_closes(desk):
    if desk.role not in ROUTING:
        missing()
    if desk.store.postgres:
        result = desk.procedure("outcomes")
        if result is None:
            missing()
        return result
    if not desk.eligible(desk.actor, desk.role):
        missing()
    event = KnowledgeCommand.result
    value = event["value"]
    deal = value["opportunity"]
    query = scope_rows(desk.store, desk.cid).where(
        KnowledgeCommand.operation.in_(("campaign_sandbox_v1", operations.OP)),
        event["entity"].as_string() == "leads",
    ).with_only_columns(deal["id"].as_string(), deal["status"].as_string(), value["last_event_at"].as_string(),
                          deal["outcome_factor"].as_string())
    return first_closes(desk.db.execute(query.order_by(event["sequence"].as_integer())))


def outcomes(campaign_id, month, now, closes):
    current = periods.month_of(now)
    if month is None:
        month = current
    if month > current:
        raise HTTPException(422, "Chọn tháng hiện tại hoặc một tháng trước đó.")
    feedback = feedback_counts(closes, month)
    won = sum(group["won"] for group in feedback)
    lost = sum(group["lost"] for group in feedback)
    closed = won + lost
    if not closed:
        suggestions = ["Chưa có cơ hội đóng. Sales kiểm tra các phiếu đang chờ và thời hạn phản hồi."]
    elif lost:
        suggestions = ["Marketing và Sales cùng xem lý do mất cơ hội, đối chiếu đối tượng mục tiêu và điều kiện chào bán."]
    else:
        suggestions = ["Sales đối chiếu các cơ hội thắng với đơn đã xác nhận trước khi điều chỉnh mục tiêu."]
    return dict(synthetic=True, campaign_id=campaign_id, month=month, as_of=now.isoformat(),
                status="running" if month == current else "ended", won=won, lost=lost, closed=closed, feedback=feedback,
                win_rate=won / closed if closed else None, recommendations=suggestions)


def benchmark(book, number, actual):
    """Reconstruct last month's net as known at opening. Late postings affect revised actuals only."""
    def previous(n, *, at_open):
        start = periods._start(n)
        key = periods._start(n - 1).strftime("%Y-%m")
        amounts = [row["amount_vnd"] for row in book if row["month"] == key
                   and (not at_open or parse_time(row["recorded_at"]) < start)]
        return sum(amounts) if amounts else None

    forecast = previous(number, at_open=True)
    return dict(method="prior_month_net_at_open", previous_month=periods._start(number - 1).strftime("%Y-%m"),
                previous_actual_vnd=previous(number, at_open=False), previous_forecast_vnd=previous(number - 1, at_open=True),
                forecast_vnd=forecast, variance_vnd=actual - forecast if actual is not None and forecast is not None else None)


def recorded_time(raw):
    if isinstance(raw, str):
        try:
            moment = parse_time(raw)
            if moment.tzinfo:
                return aware(moment)
        except (ValueError, OverflowError):
            pass
    return None


def attribution(lead, state):
    """Return one verified action or the first missing link. Never infer a source from a visitor."""
    session = state["sessions"].get(lead.get("session_id"))
    if not session:
        return None, "missing_session"
    plan = lead.get("plan_id")
    if not plan or session.get("plan_id") != plan:
        return None, "plan_mismatch"
    key = session.get("action_id")
    action = state["actions"].get(key)
    if not key or not action:
        return None, "missing_action"
    if action.get("plan_id") != plan:
        return None, "plan_mismatch"
    if action.get("state") != "executed":
        return None, "not_executed"
    executed = recorded_time(action.get("executed_at"))
    visited = recorded_time(session.get("occurred_at"))
    requested = recorded_time(lead.get("occurred_at"))
    if not executed or not visited or not requested or not executed <= visited <= requested:
        return None, "invalid_timeline"
    return key, None


def source_action(lead, state):
    return attribution(lead, state)[0]


def partition(state, entries):
    groups = defaultdict(list)
    for entry in entries:
        lead = state["leads"].get(entry["rfq_id"], {})
        groups[attribution(lead, state)].append(entry)
    return groups


def source_totals(state, month, groups):
    """One executed cost per action, independent of the number of orders it led to."""
    costs = {key: action["cost_vnd"] for key, action in state["actions"].items()
             if action["state"] == "executed" and (at := recorded_time(action.get("executed_at")))
             and periods.month_of(at) == month}
    credit = {}
    unknown = unknown_count = 0
    for (key, gap), entries in groups.items():
        total = sum(e["amount_vnd"] for e in entries)
        if gap:
            unknown_count += len(entries)
            unknown += total
        else:
            credit[key] = total
    return dict(cost_vnd=sum(costs.values()) if costs else None,
                attributed_vnd=sum(credit.values()) if groups else None, unattributed_vnd=unknown if groups else None,
                unattributed_entries=unknown_count,
                sources=[dict(action_id=key, cost_vnd=costs.get(key), net_vnd=credit.get(key))
                         for key in sorted(costs.keys() | credit.keys())])


def by_source(state, month, entries):
    return source_totals(state, month, partition(state, entries))


def breakdown(groups):
    # Reuse the receipt ledger's sign convention for corrections, refunds and cancellations.
    return [dict(action_id=key, gap=gap, entry_count=len(rows), figures=periods._figures(rows))
            for (key, gap), rows in sorted(groups.items(), key=lambda item: (item[0][0] is None, item[0][0] or item[0][1]))]


def reconcile(campaign_id, month, now, rows):
    versions = (event["value"] for event in sorted((r.result for r in rows if r.result["entity"] == "leads"),
                                                  key=lambda event: event["sequence"]) if event["value"].get("opportunity"))
    closes = first_closes((v["opportunity"]["id"], v["opportunity"]["status"], v["last_event_at"],
                           v["opportunity"].get("outcome_factor")) for v in versions)
    result = outcomes(campaign_id, month, now, closes)
    month = result["month"]
    number = periods._number(month)
    book = periods.ledger(rows)
    period = periods._period(number, book, periods._number(periods.month_of(now)))
    figures = period["figures"]
    forecast = benchmark(book, number, figures["net_vnd"])
    state = operations.state_of(rows)
    groups = partition(state, period["entries"])
    amounts = source_totals(state, month, groups)
    amounts["reconciliation"] = breakdown(groups)
    notes = result["recommendations"]
    if amounts["unattributed_entries"]:
        notes.append("Marketing kiểm tra liên kết giữa phiên truy cập và hoạt động đã chạy trước khi phân bổ ngân sách.")
    if figures["refunds_vnd"] or figures["cancellations_vnd"]:
        notes.append("Đối chiếu hoàn tiền và hủy đơn với kỳ bán gốc trước khi đánh giá hiệu quả.")
    if forecast["forecast_vnd"] != forecast["previous_actual_vnd"]:
        notes.append("Kỳ trước có điều chỉnh nhập muộn. Đối chiếu với mốc tham chiếu từ tháng trước.")
    if result["status"] == "ended" and (forecast["variance_vnd"] or 0) < 0:
        notes.append("Doanh thu ròng dưới mốc tham chiếu từ tháng trước. Rà soát đơn chờ xác nhận và nguồn khách trước khi đổi kế hoạch.")
    return dict(result, currency="VND", recorded_late=period["recorded_late"], figures=figures, forecast=forecast, **amounts)


@router.get("/revops")
def financial_report(tenant_id: str, campaign_id: str, user: Annotated[User, Depends(current_user)],
                     db: Annotated[Session, Depends(get_db)], month: periods.Month = None):
    store = campaign_store(db, user, tenant_id, campaign_id, write=False)
    if not store.approver:
        missing()
    rows = operations.entries(store, campaign_id)
    report = reconcile(campaign_id, month, aware(store.now()), rows)
    key = report["month"]
    report["opening_forecast"] = forecasts.opening(forecasts.current(store, campaign_id, key), report["figures"]["net_vnd"])
    report["service_cost"] = costs.summary(costs.items(store, campaign_id, rows, key, parse_time(report["as_of"])), key)
    return report


@router.get("/business-desk/{role}/revops")
def team_report(tenant_id: str, campaign_id: str, role: Role, user: Annotated[User, Depends(current_user)],
                db: Annotated[Session, Depends(get_db)], month: periods.Month = None):
    desk = Desk(db, user, tenant_id, campaign_id, role, write=False)
    closes = desk_closes(desk)
    return outcomes(campaign_id, month, aware(desk.store.now()), closes)


@router.get("/revops/service-costs")
def service_costs(tenant_id: str, campaign_id: str, user: Annotated[User, Depends(current_user)],
                  db: Annotated[Session, Depends(get_db)], month: periods.Month = None):
    store = campaign_store(db, user, tenant_id, campaign_id, write=False)
    costs.require_finance(store)
    now = aware(store.now())
    current = periods.month_of(now)
    month = month or current
    if month > current:
        raise HTTPException(422, "Chọn tháng hiện tại hoặc một tháng trước đó.")
    return dict(month=month, items=costs.items(store, campaign_id, operations.entries(store, campaign_id), month, now))


@router.post("/revops/service-costs")
def submit_service_cost(tenant_id: str, campaign_id: str, body: costs.Propose | costs.Review,
                        user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    store = campaign_store(db, user, tenant_id, campaign_id, write=True)
    costs.require_finance(store)
    return costs.record(store, campaign_id, operations.entries(store, campaign_id), body)


def _trace_source(db, user, tenant_id, campaign_id, month, *, compare, invalid_page=False):
    store = campaign_store(db, user, tenant_id, campaign_id, write=False)
    if not store.approver:
        missing()
    current_month = periods.month_of(store.now())
    if month >= current_month:
        raise HTTPException(422, "Chọn tháng đã kết thúc.")
    if invalid_page:
        raise HTTPException(422, "Trang tiếp theo cần mã đối chiếu của trang trước.")
    statement = forecasts.current(store, campaign_id, month)
    book = periods.ledger(operations.entries(store, campaign_id))
    previous = None
    if compare and month > "2000-01":
        previous = forecasts.current(store, campaign_id, forecasts.history_months(month)[1])
    return statement or None, book, current_month, previous or None


@router.get("/revops/forecast/trace")
def forecast_trace(tenant_id: str, campaign_id: str, month: periods.Month,
                   user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)],
                   offset: Offset = 0, limit: Annotated[int, Query(ge=1, le=25)] = 10,
                   snapshot: Annotated[str | None, Query(pattern=r"^[0-9a-f]{64}$")] = None,
                   reductions: bool = False, adjustments: bool = False, compare: bool = False):
    statement, book, _, previous = _trace_source(db, user, tenant_id, campaign_id, month, compare=compare,
                                                 invalid_page=bool(offset and not snapshot))
    return forecasts.trace_page(campaign_id, month, statement, book,
                                offset=offset, limit=limit, snapshot=snapshot, reductions=reductions,
                                adjustments=adjustments, compare=compare, previous=previous)


@router.get("/revops/forecast/trace/order")
def forecast_order(tenant_id: str, campaign_id: str, month: periods.Month,
                   receipt_id: Annotated[str, Query(pattern=r"^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$")],
                   snapshot: Annotated[str, Query(pattern=r"^[0-9a-f]{64}$")],
                   user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)],
                   compare: bool = False):
    statement, book, current_month, previous = _trace_source(db, user, tenant_id, campaign_id, month, compare=compare)
    return forecasts.order_trace(campaign_id, month, statement, book, current_month=current_month,
                                 receipt_id=receipt_id, snapshot=snapshot, compare=compare, previous=previous)


@router.get("/revops/forecast/peak-orders")
def forecast_peak_orders(tenant_id: str, campaign_id: str, month: periods.Month,
                         user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)],
                         snapshot: Annotated[str | None, Query(pattern=r"^[0-9a-f]{64}$")] = None):
    store = campaign_store(db, user, tenant_id, campaign_id, write=False)
    if not store.approver:
        missing()
    current = periods.month_of(store.now())
    if month > current:
        raise HTTPException(422, "Chọn tháng hiện tại hoặc một tháng trước đó.")
    book = periods.ledger(operations.entries(store, campaign_id))
    return forecasts.peak_orders(store, campaign_id, month, book, current, snapshot)


@router.get("/revops/forecast/history")
def forecast_history(tenant_id: str, campaign_id: str, month: periods.Month,
                     user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)],
                     analysis: bool = False, trend: bool = False, compare_periods: bool = False):
    store = campaign_store(db, user, tenant_id, campaign_id, write=False)
    if not store.approver:
        missing()
    current = periods.month_of(store.now())
    if month > current:
        raise HTTPException(422, "Chọn tháng hiện tại hoặc một tháng trước đó.")
    book = periods.ledger(operations.entries(store, campaign_id))
    result = forecasts.history(store, campaign_id, month, book)
    if trend or compare_periods:
        result["order_trend"] = forecasts.order_trend(result["months"], book, current, compare_periods=compare_periods)
    if analysis:
        result["analysis"] = forecasts.analyze_variance(result["months"], current)
    return result


@router.get("/revops/forecast")
def forecast_preview(tenant_id: str, campaign_id: str, user: Annotated[User, Depends(current_user)],
                     db: Annotated[Session, Depends(get_db)]):
    return forecasts.preview(campaign_store(db, user, tenant_id, campaign_id, write=False), campaign_id)


@router.post("/revops/forecast")
def forecast_decision(tenant_id: str, campaign_id: str, body: forecasts.Propose | forecasts.Review,
                      user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    return forecasts.record(campaign_store(db, user, tenant_id, campaign_id, write=True), campaign_id, body)
