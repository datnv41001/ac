"""B4 · Per-customer contact safeguards for synthetic forms. No call, message or provider integration."""
from datetime import timedelta

from . import lead_contacts
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import aware, conflict, missing, parse_time, stamp
from .models import AuditEvent, new_id
from .period_report import ZONE

BLOCK, LIFT, CALL, VIEW = "no_contact", "no_contact_lift", "call_log", "contact_view"
# Lab examples for advertising only, pending review before any real use.
OPEN, CLOSE = 8, 17
HOLD = timedelta(minutes=15)
INTERVAL = timedelta(hours=24)


class History:
    """All brands of a customer share the same channel-specific opaque match key. Lead splits never reset it."""

    def __init__(self, s):
        rows = s.db.scalars(s.query(Record).where(Record.operation.in_((BLOCK, LIFT, CALL, VIEW))))
        self.sequence = 0
        self.reservations = {}
        self.blocks, self.lifts, self.calls, self.finished, self.latest = {}, {}, {}, set(), {}
        for row in sorted((record.result for record in rows), key=lambda item: item["sequence"]):
            token = row["token"]
            self.sequence = row["sequence"]
            if row["action"] == "block" or row.get("outcome") == "do_not_call":
                self.blocks[token] = row
                self.lifts.pop(token, None)
            elif row["action"] == "lift":
                self.blocks.pop(token, None)
                self.lifts[token] = row
            if row["action"] == "prepare":
                self.calls[token] = self.reservations[row["call_id"]] = row
            elif row["action"] == "result":
                self.finished.add(row["call_id"])
                self.latest[token] = parse_time(row["at"])

    def active(self, token, at):
        call = self.calls.get(token)
        if call and call["call_id"] not in self.finished and parse_time(call["expires_at"]) > at:
            return call

    def summary(self, form, actor, at):
        result = {}
        for channel, token in form["match"].items():
            block = self.blocks.get(token)
            item = result[channel] = dict(blocked=bool(block), block_id=block["block_id"] if block else None)
            if channel == "phone":
                call = self.active(token, at)
                retry = self.latest[token] + INTERVAL if token in self.latest else None
                item.update(active=None, unfinished=None, retry_at=stamp(retry) if retry and retry > at else None)
                if call:
                    item["active"] = dict(id=call["call_id"], purpose=call["purpose"], expires_at=call["expires_at"])
                last = self.calls.get(token)
                # A talk may take longer than the hold: its result is still asked for, or the 24 hours would never start.
                if last and last["call_id"] not in self.finished and (last["actor"], last["form_id"]) == (actor, form["form_id"]):
                    item["unfinished"] = last["call_id"]
        return result


def _consent(leads, lead_id, form, body, token, at):
    consent = next((c for c in form["consents"] if c["purpose"] == body.purpose), None)
    if not consent or body.purpose in form["withdrawn"] or (consent.get("valid_until") and parse_time(consent["valid_until"]) <= at):
        conflict("Không có đồng ý còn hiệu lực cho mục đích này.")
    for lead in leads.values():
        for other in lead["forms"]:
            revoked = other["withdrawn"].get(body.purpose)
            if (lead["id"] == lead_id or other["match"].get(body.channel) == token) and revoked and parse_time(revoked["at"]) >= parse_time(form["received_at"]):
                conflict("Khách đã rút đồng ý. Cần căn cứ mới đúng mục đích.")


def _check_call(history, token, purpose, at):
    if call := history.active(token, at):
        conflict("Đã giữ lượt gọi đến " + parse_time(call["expires_at"]).astimezone(ZONE).strftime("%H:%M %d/%m") + ".")
    if purpose != "offers":
        return
    local = at.astimezone(ZONE)
    earliest = max(local, history.latest[token].astimezone(ZONE) + INTERVAL) if token in history.latest else local
    if earliest.hour >= CLOSE:
        earliest = (earliest + timedelta(days=1)).replace(hour=OPEN, minute=0, second=0, microsecond=0)
    elif earliest.hour < OPEN:
        earliest = earliest.replace(hour=OPEN, minute=0, second=0, microsecond=0)
    if earliest > local:
        conflict("Chưa đến lượt gọi quảng cáo. Thử lại từ " + earliest.strftime("%H:%M:%S %d/%m/%Y") + " giờ Việt Nam.")


def _open(s, lead_id, form, body, at):
    if "contact" in form:  # recorded before the contacts left the journal
        row = s.db.scalar(s.query(Record).filter_by(operation="lead_contact", brand_id=form["brand_id"]).where(
            Record.result["form_id"].as_string() == body.form_id))
        kept = row.result if row else missing()
    else:
        row = lead_contacts.full(s, form)
        kept = {k: getattr(row, k) for k in lead_contacts.FIELDS}
    if not kept.get(body.channel):
        missing()
    s.db.add(AuditEvent(tenant_id=s.scope["tenant_id"], user_id=s.actor, subject_id=lead_id, event="lead.contact_opened",
                        occurred_at=at, details=dict(reason=body.reason, action=body.action, purpose=body.purpose, at=stamp(at),
                                                     form_id=body.form_id, channel=body.channel)))
    s.db.flush()
    return {"value": kept[body.channel], "name": kept["name"]}


def decide(s, lead_id, body, read_leads):
    """Desk holds the client lock through commit. A replay can return a receipt but can never reopen personal data."""
    if body.action != "block" and not s.approver:
        missing()
    value = None

    def make(now):
        nonlocal value
        at = aware(now)
        leads, _ = read_leads(s)
        lead = leads.get(lead_id) or missing()
        form = next((f for f in lead["forms"] if f["form_id"] == body.form_id), None) or missing()
        token = form["match"].get(body.channel) or missing()
        if lead["revision"] != body.expected_revision:
            conflict("Thẻ khách đã thay đổi. Hãy tải lại.")
        history = History(s)
        block = history.blocks.get(token)
        item = dict(id=new_id(), sequence=history.sequence + 1, token=token, channel=body.channel, reason=body.reason,
                    action=body.action, lead_id=lead_id, form_id=body.form_id, actor=s.actor, at=stamp(at))
        if body.action == "block":
            if block:
                conflict("Liên hệ này đã bị chặn.")
            item["block_id"] = new_id()
        elif body.action == "result":
            call = history.reservations.get(body.call_id)
            if not call or call["token"] != token or call["form_id"] != body.form_id or call["actor"] != s.actor:
                missing()
            if body.call_id in history.finished:
                conflict("Lượt gọi đã có kết quả.")
            item.update(call_id=body.call_id, outcome=body.outcome, purpose=call["purpose"])
            if body.outcome == "do_not_call":
                item["block_id"] = new_id()
        else:
            _consent(leads, lead_id, form, body, token, at)
            item["purpose"] = body.purpose
            if body.action == "lift":
                if not block or block["block_id"] != body.block_id:
                    missing()
                if form["by"] == s.actor or parse_time(form["received_at"]) <= parse_time(block["at"]):
                    conflict("Cần đồng ý mới sau khi chặn và người khác duyệt.")
                item["block_id"] = body.block_id
            else:
                if block:
                    conflict("Khách đã yêu cầu ngừng liên hệ.")
                lift = history.lifts.get(token)
                if lift and (lift["form_id"], lift["purpose"]) != (body.form_id, body.purpose) and parse_time(form["received_at"]) <= parse_time(lift["at"]):
                    conflict("Chỉ được dùng căn cứ đã duyệt khi gỡ chặn.")
                held = history.active(token, at)
                mine = held and (held["actor"], held["form_id"], held["purpose"]) == (s.actor, body.form_id, body.purpose)
                if body.channel == "phone" and (body.purpose == "newsletter" or (body.action == "view" and body.purpose == "offers" and not mine)):
                    conflict("Không thể mở số cho mục đích này. Gọi quảng cáo cần chuẩn bị lượt gọi.")
                if body.action == "prepare":
                    _check_call(history, token, body.purpose, at)
                    close = at.astimezone(ZONE).replace(hour=CLOSE, minute=0, second=0, microsecond=0)
                    item.update(call_id=new_id(), expires_at=stamp(min(at + HOLD, close) if body.purpose == "offers" else at + HOLD))
                value = _open(s, lead_id, form, body, at)
        return item, "internal", None

    op = {"block": BLOCK, "lift": LIFT, "prepare": CALL, "result": CALL, "view": VIEW}[body.action]
    receipt = s.command(op, body, make, target=lead_id)
    answer = {k: v for k, v in receipt.items() if k not in ("token", "sequence")}
    if body.action in ("prepare", "view"):
        if value is None:
            conflict("Lượt này đã được ghi. Không mở lại liên hệ từ biên nhận cũ.")
        answer.update(value)
    return answer
