"""Monthly campaign outcomes and money, read from one scoped sandbox journal."""
from collections import Counter
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from . import campaign_operations as operations, period_report as periods
from .campaign_planner import campaign_store
from .campaign_role_desk import Desk, Role, ROUTING, scope_rows
from .claim_desk import no_cache
from .database import get_db
from .knowledge_models import KnowledgeCommand
from .knowledge_store import aware, missing, parse_time
from .models import User
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}",
                   tags=["Campaign RevOps"], dependencies=[Depends(no_cache)])


def first_closes(versions):
    """Take the first terminal revision per opportunity BEFORE filtering by month."""
    seen = set()
    for deal_id, status, at in versions:
        if deal_id and status in {"won", "lost"} and deal_id not in seen:
            seen.add(deal_id)
            yield {"status": status, "at": at}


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
    ).with_only_columns(deal["id"].as_string(), deal["status"].as_string(), value["last_event_at"].as_string())
    return first_closes(desk.db.execute(query.order_by(event["sequence"].as_integer())))


def outcomes(campaign_id, month, now, closes):
    current = periods.month_of(now)
    if month is None:
        month = current
    if month > current:
        raise HTTPException(422, "Chọn tháng hiện tại hoặc một tháng trước đó.")
    counts = Counter(row["status"] for row in closes if periods.month_of(parse_time(row["at"])) == month)
    won, lost = counts["won"], counts["lost"]
    closed = won + lost
    if not closed:
        suggestions = ["Chưa có cơ hội đóng. Sales kiểm tra các phiếu đang chờ và thời hạn phản hồi."]
    elif lost:
        suggestions = ["Marketing và Sales cùng xem lý do mất cơ hội, đối chiếu đối tượng mục tiêu và điều kiện chào bán."]
    else:
        suggestions = ["Sales đối chiếu các cơ hội thắng với đơn đã xác nhận trước khi điều chỉnh mục tiêu."]
    return dict(synthetic=True, campaign_id=campaign_id, month=month, as_of=now.isoformat(),
                status="running" if month == current else "ended", won=won, lost=lost, closed=closed,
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


def source_action(lead, state):
    """A landing asset or visitor match alone gives no media credit."""
    session = state["sessions"].get(lead.get("session_id"))
    if not session or not session.get("action_id") or session["plan_id"] != lead["plan_id"]:
        return None
    action = state["actions"].get(session["action_id"])
    if (not action or action["state"] != "executed" or action["plan_id"] != lead["plan_id"]
            or not action.get("executed_at") or not session.get("occurred_at") or not lead.get("occurred_at")):
        return None
    if parse_time(action["executed_at"]) <= parse_time(session["occurred_at"]) <= parse_time(lead["occurred_at"]):
        return session["action_id"]


def by_source(state, month, entries):
    """One executed cost per action, independent of the number of orders it led to."""
    costs = {key: action["cost_vnd"] for key, action in state["actions"].items()
             if action["state"] == "executed" and action.get("executed_at")
             and periods.month_of(parse_time(action["executed_at"])) == month}
    credit = Counter()
    unknown = unknown_count = 0
    for entry in entries:
        key = source_action(state["leads"][entry["rfq_id"]], state)
        if key is None:
            unknown_count += 1
            unknown += entry["amount_vnd"]
        else:
            credit[key] += entry["amount_vnd"]
    return dict(cost_vnd=sum(costs.values()) if costs else None,
                attributed_vnd=sum(credit.values()) if entries else None, unattributed_vnd=unknown if entries else None,
                unattributed_entries=unknown_count,
                sources=[dict(action_id=key, cost_vnd=costs.get(key), net_vnd=credit.get(key))
                         for key in sorted(costs.keys() | credit.keys())])


def reconcile(campaign_id, month, now, rows):
    versions = (event["value"] for event in sorted((r.result for r in rows if r.result["entity"] == "leads"),
                                                  key=lambda event: event["sequence"]) if event["value"].get("opportunity"))
    closes = first_closes((v["opportunity"]["id"], v["opportunity"]["status"], v["last_event_at"]) for v in versions)
    result = outcomes(campaign_id, month, now, closes)
    month = result["month"]
    number = periods._number(month)
    book = periods.ledger(rows)
    period = periods._period(number, book, periods._number(periods.month_of(now)))
    figures = period["figures"]
    forecast = benchmark(book, number, figures["net_vnd"])
    amounts = by_source(operations.state_of(rows), month, period["entries"])
    notes = result["recommendations"]
    if amounts["unattributed_entries"]:
        notes.append("Marketing kiểm tra liên kết giữa phiên truy cập và hoạt động đã chạy trước khi phân bổ ngân sách.")
    if figures["refunds_vnd"] or figures["cancellations_vnd"]:
        notes.append("Đối chiếu hoàn tiền và hủy đơn với kỳ bán gốc trước khi đánh giá hiệu quả.")
    if forecast["forecast_vnd"] != forecast["previous_actual_vnd"]:
        notes.append("Kỳ trước có điều chỉnh nhập muộn. Giữ mốc dự báo đầu kỳ và đối chiếu phần chênh lệch.")
    if result["status"] == "ended" and (forecast["variance_vnd"] or 0) < 0:
        notes.append("Doanh thu ròng dưới mốc đầu kỳ. Rà soát đơn chờ xác nhận và nguồn khách trước khi đổi kế hoạch.")
    return dict(result, currency="VND", recorded_late=period["recorded_late"], figures=figures, forecast=forecast, **amounts)


@router.get("/revops")
def financial_report(tenant_id: str, campaign_id: str, user: Annotated[User, Depends(current_user)],
                     db: Annotated[Session, Depends(get_db)], month: periods.Month = None):
    store = campaign_store(db, user, tenant_id, campaign_id, write=False)
    if not store.approver:
        missing()
    rows = operations.entries(store, campaign_id)
    return reconcile(campaign_id, month, aware(store.now()), rows)


@router.get("/business-desk/{role}/revops")
def team_report(tenant_id: str, campaign_id: str, role: Role, user: Annotated[User, Depends(current_user)],
                db: Annotated[Session, Depends(get_db)], month: periods.Month = None):
    desk = Desk(db, user, tenant_id, campaign_id, role, write=False)
    closes = desk_closes(desk)
    return outcomes(campaign_id, month, aware(desk.store.now()), closes)
