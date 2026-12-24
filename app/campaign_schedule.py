"""Backward scheduling of a plan from its time of use (MKT-06: «Lập lịch ngược từ thời điểm dùng»).

Due days are counted from the day the plan is approved, exactly as the calendar of the content pack counts them. With a time
of use, the last package is pinned to the day before it and every other package keeps the lead it has before the last one in
the forward schedule. Too little time stops the proposal; an approval that comes too late stops the approval.
"""
from datetime import date, timedelta

from .knowledge_store import aware, conflict


def plan_day(now):
    """The calendar day a proposal or an approval falls on (UTC, like the calendar of the content pack)."""
    return aware(now).date()


def backward_due_day(forward_due_day, duration_days, lead):
    return lead - (duration_days - forward_due_day)


def lead_before_time_of_use(usage_date, duration_days, now):
    """Days between the proposal and the time of use; a stop when the plan cannot be finished before it."""
    lead = (usage_date - plan_day(now)).days
    if lead < duration_days:
        conflict(f"Không đủ thời gian trước thời điểm dùng: cần ít nhất {duration_days} ngày, còn {lead} ngày. Dời thời điểm dùng hoặc rút thời hạn.")
    return lead


def approval_fits_time_of_use(plan, now):
    """Called before a plan is approved: the latest due day must still fall before the time of use."""
    usage = plan.get("usage_date")
    if not usage:
        return None
    latest = date.fromisoformat(usage) - timedelta(days=max(p["due_day"] for p in plan["work_packages"]))
    if plan_day(now) > latest:
        conflict("Kế hoạch sẽ không kịp thời điểm dùng nếu duyệt bây giờ. Lập kế hoạch mới với thời điểm dùng hoặc thời hạn khác.")
