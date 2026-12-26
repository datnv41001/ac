"""The figures of the weekly report (WF-18), derived from the sandbox journal on read: every fact carries its value, its source and the
receipts it was added up from. What nobody recorded is None, never zero; what cannot be measured names the reason."""
from datetime import date, datetime, time, timedelta

from .campaign_operations import entries, state_of
from .campaign_planner import history
from .knowledge_store import aware, canonical, digest, parse_time
from .period_report import ZONE, ledger
from .task_stop import tasks
from .weekly_report_text import said

ORDERS, VISITS, TRAFFIC, PLAN = "sổ đơn hàng", "sổ lịch hẹn", "sổ lượt vào trang", "kế hoạch đã duyệt"
SECTIONS = {"orders": "Đơn hàng theo tuần khách hỏi mua", "money": "Tiền sửa, hoàn và hủy trong tuần", "visits": "Lịch hẹn theo tuần khách yêu cầu",
            "unmeasured": "Chưa đo được và lý do", "exceptions": "Điều bất thường"}


def bounds(monday):
    start = datetime.combine(monday, time(0), ZONE)
    return start, start + timedelta(days=7)


def _week(moment):
    day = parse_time(moment).astimezone(ZONE).date()
    return day - timedelta(days=day.weekday())


def _known(rows, entity, end):
    """The cases of one kind as they stood when the week ended, by the time things happened, each with its receipts."""
    found = {}
    for event in sorted((r.result for r in rows if r.result["entity"] == entity), key=lambda e: e["sequence"]):
        value = event["value"]
        moment = value.get("last_event_at") or value["occurred_at"]
        if parse_time(moment) < end:
            case = found.setdefault(event["entity_id"], {"receipts": [], "steps": {}})
            case["row"], case["asked"] = value, _week(value["occurred_at"])
            case["receipts"].append(event["id"])
            step = "confirmed" if value.get("confirmed") and entity == "leads" else value.get("state")
            case["steps"].setdefault(step, (moment, event["id"]))
    return list(found.values())


def _fact(key, label, value, unit, source, receipts=(), **more):
    fact = {"key": key, "label": label, "value": value, "unit": unit, "source": source, "receipts": list(receipts), **more}
    return {**fact, "said": said(fact)}


def span(monday):
    return f"{monday:%d/%m}–{monday + timedelta(days=6):%d/%m/%Y}"


def _groups(key, label, items, source):
    """One fact for each earlier or same week the items go back to; items are (week, amount or None, receipt)."""
    for week in sorted({item[0] for item in items}):
        mine = [item for item in items if item[0] == week]
        money = mine[0][1] is not None
        yield _fact(f"{key}:{week}", f"{label} {span(week)}", sum(i[1] for i in mine) if money else len(mine), "vnd" if money else "count", source,
                    [i[2] for i in mine], count=len(mine))


def _orders(leads, book, week):
    asked = [c for c in leads if c["asked"] == week]
    done = [c["steps"]["confirmed"][1] for c in asked if "confirmed" in c["steps"]]
    sales = [e for e in book if e["kind"] == "sale" and _week(e["occurred_at"]) == week]
    since = {c["row"]["id"]: c["asked"] for c in leads}
    yield _fact("requests", "Yêu cầu mua nhận trong tuần", len(asked) or None, "count", ORDERS, [c["receipts"][0] for c in asked])
    if asked:
        yield _fact("requests_ordered", "Trong đó đã thành đơn tính đến hết tuần", len(done), "count", ORDERS, done or [c["receipts"][-1] for c in asked], of=len(asked))
    yield _fact("orders", "Đơn được xác nhận trong tuần", len(sales) or None, "count", ORDERS, [e["receipt_id"] for e in sales])
    yield from _groups("cohort", "Đơn xác nhận trong tuần, của khách hỏi mua tuần",
                       [(since[e["rfq_id"]], e["amount_vnd"], e["receipt_id"]) for e in sales], ORDERS)


def _money(leads, book, week):
    mine = [e for e in book if _week(e["occurred_at"]) == week]
    sold = {c["row"]["id"]: _week(c["steps"]["confirmed"][0]) for c in leads if "confirmed" in c["steps"]}

    def of(kind, sign=1):
        rows = [e for e in mine if e["kind"] == kind]
        return sum(sign * e["amount_vnd"] for e in rows) if rows else None, [e["receipt_id"] for e in rows], rows
    value, receipts, rows = of("refund", -1)
    yield _fact("refunds", "Tiền hoàn cho khách trong tuần", value, "vnd", ORDERS, receipts)
    yield from _groups("refund", "Hoàn trong tuần này cho đơn xác nhận tuần", [(sold[e["rfq_id"]], -e["amount_vnd"], e["receipt_id"]) for e in rows], ORDERS)
    for key, kind, sign, label in (("cancellations", "cancellation", -1, "Tiền của đơn đã xác nhận bị hủy trong tuần"),
                                   ("corrections", "correction", 1, "Số tiền đơn sửa lại trong tuần")):
        value, receipts, rows = of(kind, sign)
        if rows:
            yield _fact(key, label, value, "vnd", ORDERS, receipts)
    yield _fact("net", "Tiền đơn hàng của tuần, sau khi cộng trừ phần sửa, hoàn và hủy", sum(e["amount_vnd"] for e in mine) if mine else None, "vnd",
                ORDERS, [e["receipt_id"] for e in mine])


def _visits(visits, week):
    asked = [c for c in visits if c["asked"] == week]
    yield _fact("visits_asked", "Lịch hẹn khách yêu cầu trong tuần", len(asked) or None, "count", VISITS, [c["receipts"][0] for c in asked])
    if asked:
        sure = [c["steps"]["confirmed"][1] for c in asked if "confirmed" in c["steps"]]
        yield _fact("visits_confirmed", "Trong đó đã được xác nhận tính đến hết tuần", len(sure), "count", VISITS, sure or [c["receipts"][-1] for c in asked], of=len(asked))
    done = [(c["asked"], None, c["steps"]["completed"][1]) for c in visits if "completed" in c["steps"] and _week(c["steps"]["completed"][0]) == week]
    yield _fact("visits_done", "Buổi hẹn hoàn tất trong tuần", len(done) or None, "count", VISITS, [d[2] for d in done])
    yield from _groups("visit", "Buổi hoàn tất trong tuần, của khách yêu cầu tuần", done, VISITS)


def _unmeasured(asked, sessions, visits, plan, week):
    pages = {s["row"]["id"]: s["row"] for s in sessions}

    def traced(row):
        page = pages.get(row.get("session_id"))
        return page and page["action_id"] and page["plan_id"] == row["plan_id"] and parse_time(page["occurred_at"]) <= parse_time(row["occurred_at"])
    if lost := [c["receipts"][0] for c in asked if not traced(c["row"])]:
        yield _fact("unattributed", "Yêu cầu chưa biết đến từ quảng cáo hay bài viết nào", len(lost), "count", "sổ yêu cầu", lost, of=len(asked), count=len(asked),
                    why="thiếu mã lượt vào trang hoặc biên nhận quảng cáo đi kèm yêu cầu")
    here = [s for s in sessions if s["asked"] == week]
    yield _fact("visits", "Lượt vào trang trong tuần", len(here) or None, "count", TRAFFIC, [s["receipts"][0] for s in here],
                why="chỉ đếm lượt đã ghi vào sổ, không phải mọi lượt" if here else "chưa có lượt vào trang nào được ghi vào sổ")
    yield _fact("ads", "Lượt hiển thị, lượt bấm và tiền quảng cáo", None, "count", "chưa có nguồn", why="báo cáo chưa nối với tài khoản quảng cáo")
    yield _fact("bank", "Tiền thực nhận", None, "vnd", "chưa có nguồn", why="sổ là số liệu mô phỏng, chưa đối chiếu với ngân hàng hoặc phần mềm kế toán")
    if visits:
        yield _fact("visit_money", "Tiền thu từ lịch hẹn", None, "vnd", VISITS, why="sổ lịch hẹn không ghi số tiền")
    if not plan:
        yield _fact("work", "Tiến độ công việc", None, "count", PLAN, why="chưa có kế hoạch nào được duyệt trước khi tuần kết thúc")


def _exceptions(rows, leads, visits, plan, week, end):
    late = [r.result["id"] for r in rows if r.result["entity"] in ("leads", "appointments") and parse_time(r.result["recorded_at"]) >= end
            and _week(r.result["value"].get("last_event_at") or r.result["value"]["occurred_at"]) == week]
    if late:
        yield _fact("late_records", "Phiếu của tuần được ghi sau khi tuần kết thúc", len(late), "count", "sổ đơn hàng và lịch hẹn", late)
    lacking = [c["receipts"][-1] for c in leads if c["asked"] == week and c["row"]["state"] == "received"]
    if lacking:
        yield _fact("incomplete", "Yêu cầu mua còn thiếu thông tin", len(lacking), "count", ORDERS, lacking)
    for state, label in (("no_show", "Buổi hẹn khách không đến"), ("cancelled", "Lịch hẹn bị hủy")):
        if gone := [c["steps"][state][1] for c in visits if state in c["steps"] and _week(c["steps"][state][0]) == week]:
            yield _fact(state, label, len(gone), "count", VISITS, gone)
    if plan:
        def at(event):  # a customer's acceptance counts from its own time, whenever the team recorded it
            return (event["value"].get("acceptance") or {}).get("at") if event["kind"] == "unit_receipt" else event["recorded_at"]
        last = end - timedelta(seconds=1)
        state, today = state_of(r for r in rows if parse_time(at(r.result) or r.result["recorded_at"]) < end), (aware(last).date() - aware(parse_time(plan["approval"]["at"])).date()).days + 1
        if behind := [t["output"] for t in tasks({**plan, "status": "approved"}, state, last) if t["status"] != "done" and t["effective_due_day"] < today]:
            yield _fact("late_work", "Việc trễ hạn khi tuần kết thúc", len(behind), "count", PLAN, names=behind)


def derive(s, campaign_id, week):
    """Every figure of the week with its receipts. The digest covers the figures only, not the moment they were read."""
    monday, rows = date.fromisoformat(week), entries(s, campaign_id)
    start, end = bounds(monday)
    plans = [p for p in history(s, campaign_id) if p["approval"] and aware(parse_time(p["approval"]["at"])) < end]
    plan = max(plans, key=lambda p: p["revision"], default=None)
    leads, visits, sessions = (_known(rows, entity, end) for entity in ("leads", "appointments", "sessions"))
    book = [e for e in ledger(rows) if parse_time(e["occurred_at"]) < end]
    asked = [c for c in leads + visits if c["asked"] == monday]
    found = {"orders": _orders(leads, book, monday), "money": _money(leads, book, monday), "visits": _visits(visits, monday) if visits else (),
             "unmeasured": _unmeasured(asked, sessions, visits, plan, monday), "exceptions": _exceptions(rows, leads, visits, plan, monday, end)}
    basis = {"campaign_id": campaign_id, "week": week, "period": {"starts_at": start.isoformat(), "ends_before": end.isoformat(), "time_zone": "Asia/Ho_Chi_Minh"},
             "sections": [{"key": key, "title": SECTIONS[key], "facts": facts} for key, items in found.items() if (facts := list(items)) or key == "exceptions"]}
    return {**basis, "digest": digest(canonical(basis))}
