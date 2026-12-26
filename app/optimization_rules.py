"""The arithmetic and the rules of an optimization question (WF-19): its size and days, who is counted, and what one reading may say.

Nothing here reads the database. Standard library only: the Wilson and Newcombe intervals for small counts, and one share of the 5% error for
each planned look (Bonferroni), which holds however the looks depend on each other."""
from datetime import date, datetime, time, timedelta
from math import ceil, sqrt
from statistics import NormalDist
from typing import Annotated, Literal

from pydantic import Field, model_validator

from .campaign_operations_contracts import Id
from .knowledge_contracts import Input, Name
from .knowledge_store import parse_time
from .price_terms import ZONE

ALPHA, POWER, MAX_WEEKS = 0.05, 0.80, 12
GRACE_DAYS = 2  # receipts of the last follow-up day may be typed in this long; then the count is closed
MIXED_SHARE = 0.05  # more visitors than this in both groups: the groups are no longer two groups
RFQ, VISIT = "rfq", "appointment"
METRICS = {"rfq.received": RFQ, "rfq.qualified": RFQ, "appointment.requested": VISIT, "appointment.confirmed": VISIT, "appointment.completed": VISIT}


def whole(low, high):
    return Annotated[int, Field(strict=True, ge=low, le=high)]


class Definition(Input):
    plan_id: Id
    action_a: Id  # in use now
    action_b: Id  # the new one
    metric: Literal[tuple(METRICS)]
    follow_up_days: whole(1, 30)
    baseline_bp: whole(1, 9800)  # hundredths of a percent
    lift_bp: whole(1, 9800)  # the smallest gain that is worth a change
    looks: whole(1, 4)
    visitors_per_day: whole(1, 10_000_000)
    assignment: Literal["random", "not_random"]
    hypothesis: Name

    @model_validator(mode="after")
    def two_groups_and_a_reachable_gain(self):
        if self.action_a == self.action_b or self.baseline_bp + self.lift_bp > 9900:
            raise ValueError("Compare two different actions, with a gain that stays under 99 percent")
        return self


def quantile(alpha):
    return NormalDist().inv_cdf(1 - alpha / 2)


def share_interval(x, n, z):
    """Wilson score interval of one share; it stays sensible for small counts and for 0 or n."""
    p, w = x / n, z * z / n
    middle, half = (p + w / 2) / (1 + w), z * sqrt(p * (1 - p) / n + w / (4 * n)) / (1 + w)
    return (0.0 if x == 0 else middle - half), (1.0 if x == n else middle + half)


def difference_interval(x1, n1, x2, n2, z):
    """Newcombe's hybrid score interval of x1/n1 - x2/n2 (1998, independent groups, no continuity correction)."""
    p1, p2, (l1, u1), (l2, u2) = x1 / n1, x2 / n2, share_interval(x1, n1, z), share_interval(x2, n2, z)
    return p1 - p2 - sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), p1 - p2 + sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def per_group(p1, p2, alpha=ALPHA, power=POWER):
    """Visitors in each group for a two-sided comparison of two shares: the normal approximation of R's power.prop.test."""
    middle = (p1 + p2) / 2
    root = quantile(alpha) * sqrt(2 * middle * (1 - middle)) + NormalDist().inv_cdf(power) * sqrt(p1 * (1 - p1) + p2 * (1 - p2))
    return ceil((root / (p2 - p1)) ** 2)


def midnight(day):
    return datetime.combine(date.fromisoformat(day), time.min, ZONE)


def planned(body, today):
    """The question with its size, its window and its reading days. No look falls outside a whole week, so fewer weeks allow fewer looks."""
    base, looks, start = body.baseline_bp / 10000, body.looks, today + timedelta(days=1)
    while True:
        size = per_group(base, base + body.lift_bp / 10000, ALPHA / looks)
        weeks = ceil(ceil(2 * size / body.visitors_per_day) / 7)
        if weeks >= looks or looks == 1:
            break
        looks -= 1
    schedule = []
    if registrable := weeks <= MAX_WEEKS:
        for number in range(1, looks + 1):
            day = 7 * ceil(weeks * number / looks)
            schedule.append({"number": number, "day": day, "needed_per_group": ceil(size * day / (7 * weeks)), "ends_on": (start + timedelta(days=day - 1)).isoformat(),
                             "opens_on": (start + timedelta(days=day + body.follow_up_days + GRACE_DAYS)).isoformat()})
    return {**body.model_dump(include=set(Definition.model_fields)), "looks": looks, "alpha_per_look": ALPHA / looks, "power": POWER, "per_group": size,
            "total": 2 * size, "days": 7 * weeks, "registrable": registrable, "starts_on": start.isoformat(), "schedule": schedule}


def reached(asked, state, sessions, until):
    """Did one of these visits lead to the counted event in time? The receipt has to name the visit."""
    for row in state["leads" if METRICS[asked["metric"]] == RFQ else "appointments"].values():
        visit = sessions.get(row.get("session_id"))
        if not visit or row["plan_id"] != asked["plan_id"]:
            continue
        if METRICS[asked["metric"]] == RFQ:
            moments = [row["occurred_at"]] if asked["metric"] == "rfq.received" or not row["missing"] else []
        else:
            moments = [h["at"] for h in row["history"] if h["event"] == asked["metric"].split(".")[1] and h.get("step") not in ("reschedule", "reassign")]
        if any(parse_time(visit["occurred_at"]) <= parse_time(at) <= until for at in moments):
            return True
    return False


def count(asked, look, state):
    """Each person once, by the first visit, and only when that visit falls inside the registered window."""
    start = midnight(asked["starts_on"])
    cut, follow = start + timedelta(days=look["day"]), timedelta(days=asked["follow_up_days"])
    people, groups = {}, {asked["action_a"]: {"visitors": 0, "reached": 0}, asked["action_b"]: {"visitors": 0, "reached": 0}}
    for row in state["sessions"].values():
        if row["plan_id"] == asked["plan_id"] and row["action_id"] in groups and parse_time(row["occurred_at"]) < cut + follow:
            people.setdefault(row["visitor"], {})[row["id"]] = row
    mixed = seen_before = 0
    for visits in people.values():
        first = min(parse_time(v["occurred_at"]) for v in visits.values())
        if first >= cut:
            continue
        if first < start:
            seen_before += 1
        elif len(found := {v["action_id"] for v in visits.values()}) > 1:
            mixed += 1
        else:
            group = groups[found.pop()]
            group["visitors"] += 1
            group["reached"] += reached(asked, state, visits, first + follow)
    return {"a": groups[asked["action_a"]], "b": groups[asked["action_b"]], "mixed": mixed, "seen_before": seen_before}


def points(value):
    return f"{abs(value) * 100:.1f}".replace(".", ",")


def judge(asked, look, counts):
    """One planned reading. Every rule that is not met is named; only when all are met does the interval speak."""
    (a, x), (b, y) = ((counts[k]["visitors"], counts[k]["reached"]) for k in ("a", "b"))
    chance, last, lacking = asked["assignment"] == "random", look["number"] == asked["looks"], []
    if min(a, b) < look["needed_per_group"]:
        lacking.append({"code": "sample", "needed": look["needed_per_group"], "a": a, "b": b})
    if chance and abs(a - b) > 3.29 * sqrt(a + b):  # one in a thousand for a fair coin
        lacking.append({"code": "uneven", "a": a, "b": b})
    if counts["mixed"] > MIXED_SHARE * (a + b + counts["mixed"]):
        lacking.append({"code": "mixed", "visitors": counts["mixed"]})
    low, high = difference_interval(y, b, x, a, quantile(asked["alpha_per_look"])) if a and b else (-1.0, 1.0)
    verdict, new, old = "hold", f"phương án mới «{asked['action_b']}»", f"bản đang dùng «{asked['action_a']}»"
    text = "Tạm giữ nguyên (HOLD), chưa kết luận."
    worth = asked["lift_bp"] / 10000
    if not lacking and (low > 0 and high >= worth or high < 0):  # a sure gain below the smallest useful one is no reason to change
        span = f"{'cao' if low > 0 else 'thấp'} hơn từ {points(low if low > 0 else high)} đến {points(high if low > 0 else low)} điểm phần trăm"
        if not chance:
            verdict, text = "test", (f"Thử nghiệm chia ngẫu nhiên trước khi đổi: {new} đang {span}, nhưng khách không được chia nhóm ngẫu nhiên. "
                                     f"Cần {asked['per_group']} khách mỗi nhóm, khoảng {asked['days']} ngày.")
        elif low > 0:
            verdict, text = "change", f"Đổi sang {new}: tỷ lệ {span} so với {old}."
        else:
            verdict, text = "stop", f"Dừng {new}: tỷ lệ {span} so với {old}."
    elif not lacking:
        if not chance:
            lacking.append({"code": "not_random"})
        elif not last:
            lacking.append({"code": "wait"})
        elif high < worth:
            verdict, text = "keep", f"Giữ {old}: {new} không cho thấy mức tăng {points(worth)} điểm phần trăm mà câu hỏi đặt ra."
        else:
            lacking.append({"code": "unclear"})
    return {"verdict": verdict, "recommendation": text, "missing": lacking, "interval_bp": [round(low * 10000), round(high * 10000)] if a and b else None}
