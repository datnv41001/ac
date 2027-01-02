"""What a person typed about themselves, outside the journal, and its erasure by two administrators (B9).

The journal keeps the form, its purpose, place, consents and match keys. Name, number, mail and need lie in `lead_contacts` and, masked, in
`lead_contact_masks`. One administrator asks with a reason, another one agrees, and then exactly the named forms lose both copies. The form
still counts everywhere, and a block still works, because both stand on the journal. Nothing is erased by the clock: a day to keep a
contact only marks the card. Forms from before these tables keep their contact in the journal, which nobody can change."""
import re
from datetime import date
from itertools import batched

from sqlalchemy import delete, select, text
from sqlalchemy.exc import DBAPIError

from .intake_places import day_of
from .knowledge_store import conflict, missing, stamp
from .lead_contact_models import LeadContact, LeadContactMask, LeadErasureDecision, LeadErasureRequest
from .models import AuditEvent, new_id
from .staff_directory import staff
from .text_search import plain

GONE = {"masked": True, "erased": True, "name": None, "phone": None, "email": None, "need": None}
FIELDS = ("name", "phone", "email", "need")
ROLES = {"owner": "chủ workspace", "admin": "quản trị viên"}
TITLES = {"anh", "chị", "cô", "chú", "bác", "ông", "bà", "em", "bạn", "khách"}
VERDICTS = {"approve": "approved", "reject": "rejected", "withdraw": "withdrawn"}


def _of(s, table, *columns):
    return select(*(columns or [table])).where(table.tenant_id == s.scope["tenant_id"], table.client_id == s.scope["client_id"])


def save(s, form_id, body, masked, at):
    """Both copies of a new form, in the transaction that writes the form to the journal."""
    scope = {k: s.scope[k] for k in ("tenant_id", "client_id")}
    s.db.add(LeadContact(form_id=form_id, **scope, brand_id=body.brand_id, recorded_by=s.actor, recorded_at=at, **body.model_dump(include=set(FIELDS))))
    s.db.flush()
    s.db.add(LeadContactMask(form_id=form_id, **scope, keep_until=body.keep_until, **{k: masked[k] for k in FIELDS}))
    s.db.flush()


def full(s, form):
    """The full contact of one form. Its caller has checked the right and the purpose, and writes down that it was opened."""
    row = s.db.scalar(_of(s, LeadContact).where(LeadContact.form_id == form["form_id"], LeadContact.brand_id == form["brand_id"]))
    return row or conflict("Thông tin của phiếu này đã được xóa.")


def view(asked, decided=None):
    shown = {k: getattr(asked, k) for k in ("id", "lead_id", "scope", "form_ids", "reason", "asked_by")} | {"asked_at": stamp(asked.asked_at)}
    return shown | {"decision": decided and decided.decision, "decided_by": decided and decided.decided_by, "decided_at": stamp(decided.decided_at) if decided else None}


class Book:
    """The requests of one customer and the forms past their day, read once for a whole page."""

    def __init__(self, s):
        self.s, self.masks = s, {}
        rows = s.db.execute(_of(s, LeadErasureRequest, LeadErasureRequest, LeadErasureDecision)
                            .outerjoin(LeadErasureDecision, LeadErasureDecision.request_id == LeadErasureRequest.id)
                            .order_by(LeadErasureRequest.asked_at, LeadErasureRequest.id)).all()
        self.requests = [view(asked, decided) for asked, decided in rows]
        self.waiting = {form: q for q in self.requests if not q["decision"] for form in q["form_ids"]}
        self.erased = {form: q for q in self.requests if q["decision"] == "approved" for form in q["form_ids"]}
        today = date.fromisoformat(day_of(s.now()))
        self.overdue = set(s.db.scalars(_of(s, LeadContactMask, LeadContactMask.form_id).where(LeadContactMask.keep_until < today)))

    def read(self, leads):
        for some in batched((f["form_id"] for lead in leads for f in lead["forms"]), 500):
            self.masks |= {row.form_id: row for row in self.s.db.scalars(_of(self.s, LeadContactMask).where(LeadContactMask.form_id.in_(some)))}
        return self

    def state(self, form):
        """`old`: in the journal, cannot be erased here. `kept`, `asked`: in the tables. `erased`: gone."""
        if "contact" in form:
            return "old"
        return "asked" if form["form_id"] in self.waiting else "kept" if form["form_id"] in self.masks else "erased"

    def show(self, form):
        """(the contact the staff reads, what is known about its erasure)"""
        key, state = form["form_id"], self.state(form)
        if state == "old":
            return form["contact"], {"state": state}
        if state == "erased":
            done = self.erased.get(key) or {}
            return dict(GONE), {"state": state, "at": done.get("decided_at"), "by": done.get("decided_by"), "request_id": done.get("id")}
        row = self.masks[key]
        return {"masked": True, **{k: getattr(row, k) for k in FIELDS}}, {
            "state": state, "keep_until": row.keep_until and row.keep_until.isoformat(), "overdue": key in self.overdue}

    def needs_a_look(self, lead):
        return any(f["form_id"] in self.waiting or f["form_id"] in self.overdue for f in lead["forms"])

    def of(self, lead):
        mine = {f["form_id"] for f in lead["forms"]}
        return [q for q in self.requests if mine & set(q["form_ids"])]


def administrators(s):
    return [row for row in staff(s.db, s.scope["tenant_id"]) if row["role"] in ROLES]


def _names_the_person(reason, name):
    """A reason stays after the erasure, so it must not carry the name: two words of it in a row, one with a capital, also the first of the
    sentence, or one after the word a person is called by; with or without accents."""
    said, called = re.findall(r"[^\W_]+", reason), re.findall(r"[^\W_]+", name)
    low, exact, bare = " " + " ".join(map(plain, said)) + " ", {word.casefold() for word in called}, set(map(plain, called))

    def own(word):  # a word with accents is another word without them: «hàng» is not «Hằng», but «Hang» may be
        return word.casefold() in exact or plain(word) == word.casefold() and plain(word) in bare

    return (any(f" {plain(a)} {plain(b)} " in low for a, b in zip(called, called[1:]))
            or any(own(word) and (word[0].isupper() or before.casefold() in TITLES) for before, word in zip(["", *said], said)))


def _record(s, event, lead_id, asked, at):
    s.db.add(AuditEvent(tenant_id=s.scope["tenant_id"], user_id=s.actor, subject_id=lead_id, event=event, occurred_at=at,
                        details={"request_id": asked.id, "scope": asked.scope, "form_ids": asked.form_ids, "reason": asked.reason}))
    s.db.flush()


def _read(s, lead_id, body, read_leads):
    """The card as the person read it: another form or a move in between means reading it again."""
    leads, _ = read_leads(s)
    lead = leads.get(lead_id) or missing()
    if lead["revision"] != body.expected_revision:
        conflict("The lead changed since it was read; reload it")
    return lead


def _still_kept(book, lead):
    return {f["form_id"] for f in lead["forms"] if book.state(f) != "erased"}


def ask(s, lead_id, body, read_leads):
    if not s.approver:
        missing()
    before = s.db.scalar(_of(s, LeadErasureRequest).where(LeadErasureRequest.asked_by == s.actor, LeadErasureRequest.request_key == body.key))
    if before:
        if (before.lead_id, before.scope, before.form_ids, before.reason) != (lead_id, body.scope, body.form_ids, body.reason):
            conflict("Command key already used with different inputs")
        return view(before, s.db.get(LeadErasureDecision, before.id))
    lead = _read(s, lead_id, body, read_leads)
    forms = {f["form_id"]: f for f in lead["forms"]}
    if not set(body.form_ids) <= set(forms):
        missing()
    book = Book(s).read([lead])
    states = {book.state(forms[key]) for key in body.form_ids}
    if "old" in states:
        conflict("Phiếu ghi trước đây nằm trong nhật ký, chưa xóa được theo cách này.")
    if "erased" in states:
        conflict("Thông tin của phiếu này đã được xóa.")
    if "asked" in states:
        conflict("Phiếu này đã có đề nghị xóa đang chờ duyệt.")
    if body.scope == "person" and set(body.form_ids) != _still_kept(book, lead):
        conflict("Muốn xóa cả khách thì phải chọn đủ mọi phiếu còn thông tin trên thẻ.")
    if any(_names_the_person(body.reason, full(s, forms[key]).name) for key in body.form_ids):
        conflict("Căn cứ còn lại sau khi xóa. Hãy viết lại, đừng ghi tên khách.")
    at = s.now()
    asked = LeadErasureRequest(id=new_id(), tenant_id=s.scope["tenant_id"], client_id=s.scope["client_id"], lead_id=lead_id, scope=body.scope,
                               form_ids=body.form_ids, reason=body.reason, request_key=body.key, asked_by=s.actor, asked_at=at)
    s.db.add(asked)
    s.db.flush()
    s.db.refresh(asked)  # PostgreSQL writes its own clock
    _record(s, "lead.erasure_asked", lead_id, asked, at)
    answer = view(asked)
    s.db.commit()
    return answer


def _erase(s, asked, verdict, at):
    if s.postgres:
        try:
            s.db.execute(text("SELECT amc_acl.decide_lead_erasure(:request,:verdict)"), {"request": asked.id, "verdict": verdict})
        except DBAPIError as refusal:
            if getattr(refusal.orig, "sqlstate", None) in ("42501", "55000", "23505", "23514"):
                s.db.rollback()
                conflict("Đề nghị hoặc quyền duyệt vừa thay đổi. Hãy đọc lại.")
            raise
        return
    s.db.add(LeadErasureDecision(request_id=asked.id, tenant_id=asked.tenant_id, client_id=asked.client_id, asked_by=asked.asked_by,
                                 decision=verdict, decided_by=s.actor, decided_at=at))
    s.db.flush()
    if verdict == "approved":
        for table in (LeadContactMask, LeadContact):
            gone = s.db.execute(delete(table).where(table.tenant_id == asked.tenant_id, table.client_id == asked.client_id, table.form_id.in_(asked.form_ids)))
            if gone.rowcount != len(asked.form_ids):
                conflict("Đề nghị hoặc quyền duyệt vừa thay đổi. Hãy đọc lại.")


def decide(s, lead_id, request_id, body, read_leads):
    if not s.approver:
        missing()
    asked = s.db.scalar(_of(s, LeadErasureRequest).where(LeadErasureRequest.id == request_id)) or missing()
    leads, _ = read_leads(s)
    if not {f["form_id"] for f in (leads.get(lead_id) or missing())["forms"]} & set(asked.form_ids):
        missing()
    verdict, mine = VERDICTS[body.decision], asked.asked_by == s.actor
    before = s.db.get(LeadErasureDecision, asked.id)
    if before:
        if (before.decision, before.decided_by) != (verdict, s.actor):
            conflict("Đề nghị này đã có quyết định.")
        return view(asked, before)
    lead = _read(s, lead_id, body, lambda _: (leads, None))
    if mine and verdict != "withdrawn":
        others = [row["name"] or ROLES[row["role"]] for row in administrators(s) if row["id"] != s.actor]
        conflict("Bạn là người đề nghị nên không tự duyệt được. " + (f"Người duyệt được: {', '.join(others)}." if others else
                                                                    "Nhóm chưa có quản trị viên thứ hai, hãy mời thêm một người."))
    if not mine and verdict == "withdrawn":
        conflict("Chỉ người đề nghị mới rút lại được.")
    if verdict == "approved":
        if not any(row["id"] == asked.asked_by for row in administrators(s)):
            conflict("Người đề nghị không còn quyền quản trị. Hãy chọn không xóa rồi đề nghị lại.")
        if not set(asked.form_ids) <= {f["form_id"] for f in lead["forms"]}:  # the card would show fewer forms than are erased
            conflict("Có phiếu trong đề nghị đã chuyển sang thẻ khác. Hãy chọn không xóa rồi đề nghị lại.")
        if asked.scope == "person" and set(asked.form_ids) != _still_kept(Book(s).read([lead]), lead):
            conflict("Khách có thêm phiếu hoặc phiếu đã chuyển thẻ. Hãy chọn không xóa rồi đề nghị lại.")
    at = s.now()
    _erase(s, asked, verdict, at)
    event = {"approved": "lead.contact_erased", "rejected": "lead.erasure_rejected", "withdrawn": "lead.erasure_withdrawn"}[verdict]
    _record(s, event, lead_id, asked, at)
    s.db.expire_all()
    answer = view(asked, s.db.get(LeadErasureDecision, asked.id))
    s.db.commit()
    return answer
