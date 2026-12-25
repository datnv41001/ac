"""Community desk (MKT-09): comments of a page the tenant is permitted to read are classified, and a complaint gets an owner.

An approver records the permission to read one page until a day; comments enter only under a permission in force for exactly their
page, as synthetic rows handed in by staff: no social network is contacted and no reply is written. The class comes from fixed
phrases and names the ones it found. An approver names the owner of a complaint; that person accepts it with a due time."""
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import AfterValidator, Field

from . import input_rules
from .business_knowledge import reader, writer
from .campaign_operations_contracts import Id
from .knowledge_contracts import Input, Key, Ref
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import conflict, missing, parse_time, stamp
from .models import Membership, new_id

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/community", tags=["Community desk"])
PERMIT, WITHDRAW, READ, OWNER, ACCEPT = OPS = ("community_permit", "community_withdraw", "community_comments", "community_owner", "community_accept")
RULE = ("comment-rule/1: fixed phrases; the first class found wins in the order complaint, spam, purchase_interest, question, praise. "
        "Negated praise is a complaint; a negated defect, wish to buy or thanks does not count. No phrase found: unknown, a person reads it.")
ORDER = ("complaint", "spam", "purchase_interest", "question", "praise")
# (class, what a negation in front does: nothing, "drops" the phrase, or "flips" it into a complaint; Vietnamese, English)
PHRASES = [(label, negated, vi.split("|"), en.split("|")) for label, negated, vi, en in (
    ("complaint", "drops", "lỗi|bị lỗi|hàng lỗi|lỗi rồi|hỏng|bị hỏng|gãy|bị gãy|móp|bị móp|hư rồi|bị hư|vỡ|bị vỡ|nứt|bị nứt|trầy|bị trầy|bẩn|giao trễ|giao hàng trễ|bị trễ|đến trễ|quá trễ|trễ hẹn|"
     "giao chậm|giao hàng chậm|chậm quá|phản hồi chậm|chờ lâu|đợi lâu|giao nhầm|giao sai|giao thiếu|quá tệ|tệ quá|rất tệ|tệ lắm|quá kém|kém quá|"
     "phục vụ kém|chất lượng kém|thất vọng|chán quá|khác hình|lừa đảo|khiếu nại|bực mình|thái độ kém|thái độ tệ|bị dị ứng|tính sai tiền",
     "broken|broke|damaged|defective|faulty|arrived late|came late|was late|is late|too late|days late|hours late|late delivery|delayed|was cold|were cold|arrived cold|rude|dirty|disappointed|disappointing|terrible|horrible|awful|worst|bad|scam|"
     "complaint|complaints|wrong item|wrong size|wrong order|overcharged|crashes|crashed|crashing|bug|poor quality|poor service|waste of money"),
    ("complaint", None, "hoàn tiền|trả lại tiền|không nhận được|chưa nhận|chưa nhận được|chưa giao|không trả lời|chưa trả lời|không phản hồi|không hoạt động|"
     "không dùng được|không giao|không giống|không đúng|không tốt|không đẹp|không ngon|đừng mua",
     "refund|money back|never arrived|not arrived|hasnt arrived|didnt arrive|doesnt work|not working|stopped working|no reply|no response|"
     "still waiting|dont buy"),
    ("spam", None, "việc nhẹ lương cao|kiếm tiền online|nhấn vào link|bấm vào link|tăng follow|cá cược|nhà cái",
     "click here|click the link|make money|earn money online|work from home|free followers|casino|crypto giveaway"),
    ("purchase_interest", "drops", "muốn mua|cần mua|muốn đặt|cần đặt|đặt mua|đặt lịch|đặt bàn|giá bao nhiêu|bao nhiêu tiền|nhiêu tiền|giá sao|"
     "xin giá|báo giá|còn hàng|mua ở đâu|muốn đăng ký",
     "how much|price|prices|pricing|quote|want to buy|like to buy|like to order|want to order|where can i buy|in stock|book a|sign up"),
    ("question", None, "cho hỏi|cho mình hỏi|làm sao|thế nào|khi nào|ở đâu|mấy giờ|bao lâu", "how do|how can|what time|when do|when will|where is|can i|can you"),
    ("praise", "drops", "cảm ơn", "thank you|thanks"),
    ("praise", "flips", "đẹp|tốt|ngon|hài lòng|rất hài lòng|tuyệt vời|xuất sắc|rất thích|đẹp lắm|đẹp quá|ngon lắm|ngon quá|tốt lắm|rất tốt|mua lại|quay lại",
     "good|great|excellent|amazing|perfect|love|delicious|friendly|beautiful|recommend|satisfied|happy|buy again|come back"))]
NOTS = ({"không", "chưa", "chẳng"}, {"not", "never", "no", "without", "isnt", "wasnt", "arent", "werent", "dont", "doesnt", "didnt", "cant",
                                      "cannot", "couldnt", "wont", "wouldnt", "havent", "hasnt", "hadnt"})
FILLER = set("bị hề có gì thấy từng bao giờ thực sự thật được bi he co gi thay tung bao gio thuc su that duoc be been a any the very really so all at too".split())
TAIL = set("shop ạ a vậy vay nhỉ nhi ad admin em anh chị chi bạn ban . , ; : !".split())
CONTACT = re.compile(r"[^\s@]+@[^\s@]+\.\w+|(?<!\d)(?<!\d[.,])(?:\+\d|0)(?:[ .\-()]{0,2}\d){8,12}(?!\d)")


def _unmarked(value):
    return "".join(c for c in unicodedata.normalize("NFD", value) if not unicodedata.combining(c)).replace("đ", "d")


def classify(text):
    """Pure and deterministic: the class, the phrases found for every class, and the rule that decided."""
    plain = re.sub(r"['’]", "", unicodedata.normalize("NFC", text).casefold())
    plain = re.sub(r"https?://\S+|www\.\S+|xin lỗi", " . ", plain)
    # A comment typed without any Vietnamese mark is compared without marks; one short word is ambiguous there and is left out.
    bare = _unmarked(plain) == plain
    words = re.findall(r"\w+|[.,;:!?\n]", re.sub(r"(?<!\d )\b(?:ko|k|khong|hông)\b", "không", plain))
    negations = (NOTS[0] | {"chua", "chang"} if bare else NOTS[0], NOTS[1])
    found = {label: [] for label in ORDER}
    for label, negated, vietnamese, english in PHRASES:
        for phrase, nots in [(p, negations[0]) for p in vietnamese if not bare or " " in p] + [(p, negations[1]) for p in english]:
            parts = [w if w == "không" else _unmarked(w) for w in phrase.split()] if bare else phrase.split()
            for start in (i for i, w in enumerate(words) if w == parts[0] and words[i:i + len(parts)] == parts):
                before = start - 1
                while before >= max(0, start - 3) and words[before] in FILLER:
                    before -= 1
                if not (negated and before >= 0 and words[before] in nots):
                    found[label].append(phrase)
                elif negated == "flips":
                    found["complaint"].append(" ".join(words[before:start + len(parts)]))
    last = next((w for w in reversed(words) if w not in TAIL), None)
    found["question"] += [mark for mark, asked in (("?", "?" in words), ("không", last == "không")) if asked]
    # Of two phrases that overlap the longer one explains the class.
    matched = {label: [p for p in dict.fromkeys(found[label]) if not any(p != q and f" {p} " in f" {q} " for q in found[label])]
               for label in ORDER if found[label]}
    return {"label": next(iter(matched), "unknown"), "matched": matched}


Line = Annotated[str, Field(min_length=1, max_length=160, pattern=r"^[^\x00-\x1f\x7f]+$")]
Page = Annotated[Line, AfterValidator(lambda name: unicodedata.normalize("NFC", name))]
Moment = Annotated[input_rules.Moment, Field(ge=datetime(2000, 1, 1, tzinfo=timezone.utc), lt=datetime(2100, 1, 1, tzinfo=timezone.utc))]
Revision = Annotated[int, Field(strict=True, ge=0)]
Channel = Literal["facebook", "instagram", "tiktok", "youtube", "zalo", "linkedin", "forum"]


class Permission(Input):
    key: Key
    channel: Channel
    page: Page
    basis: Literal["brand_owned_page", "written_consent"]
    valid_until: Moment
    note: Line


class Withdrawal(Input):
    key: Key
    note: Line


class Comment(Input):
    ref: Line
    page: Page
    posted_at: Moment
    text: Annotated[str, Field(min_length=1, max_length=1000, pattern=r"^[^\x00-\x08\x0b-\x1f\x7f]+$")]


class Batch(Input):
    key: Key
    synthetic: Literal[True]
    permission_id: Ref
    channel: Channel
    comments: Annotated[list[Comment], Field(min_length=1, max_length=50)]


class Naming(Input):
    key: Key
    owner_id: Id
    expected_revision: Revision
    note: Line
    treat_as_complaint: bool = False


class Acceptance(Input):
    key: Key
    expected_revision: Revision
    due_at: Moment


def _desk(s):
    """Everything recorded for the brand: permissions with their state now, comments in reading order, the newest step per complaint."""
    now, rows = s.now(), {op: [] for op in OPS}
    for row in s.db.scalars(s.query(Record).where(Record.operation.in_(OPS)).order_by(Record.effective_at, Record.id)):
        rows[row.operation].append(row.result)
    ended = {w["id"] for w in rows[WITHDRAW]}
    permits = {p["id"]: {**p, "state": "withdrawn" if p["id"] in ended else "expired" if parse_time(p["valid_until"]) <= now else "in_force"}
               for p in rows[PERMIT]}
    comments = {c["id"]: c for batch in rows[READ] for c in batch["comments"]}
    steps = {}
    for step in sorted(rows[OWNER] + rows[ACCEPT], key=lambda x: x["revision"]):
        steps[step["comment_id"]] = step
    return permits, comments, steps


@router.get("")
def desk(s=Depends(reader)):
    permits, comments, steps = _desk(s)
    open_pages = {(p["channel"], p["page"]) for p in permits.values() if p["state"] == "in_force"}
    unowned = {"state": "unowned", "revision": 0, "owner_id": None, "due_at": None}
    return {"synthetic": True, "rule": RULE, "permissions": list(permits.values()), "comments": [
        {**c, "text": c["text"] if (c["channel"], c["page"]) in open_pages else None,
         "complaint": steps.get(c["id"]) or (unowned if c["label"] == "complaint" else None)} for c in comments.values()]}


def approver(s=Depends(writer)):
    if not s.approver:
        missing()
    return s


@router.post("/permissions", status_code=201)
def permit(body: Permission, s=Depends(approver)):
    def make(at):
        if not at < body.valid_until <= at + timedelta(days=366):
            conflict("A permission ends in the future, within one year")
        return {"id": new_id(), **body.model_dump(exclude={"key", "valid_until"}), "valid_until": stamp(body.valid_until),
                "granted_by": s.actor, "granted_at": stamp(at)}, "internal", None
    return s.command(PERMIT, body, make)


@router.post("/permissions/{permission_id}/withdraw")
def withdraw(permission_id: str, body: Withdrawal, s=Depends(approver)):
    def make(at):
        found = _desk(s)[0].get(permission_id)
        if not found:
            missing()
        if found["state"] == "withdrawn":
            conflict("The permission is already withdrawn")
        return {"id": permission_id, "state": "withdrawn", "note": body.note, "withdrawn_by": s.actor, "withdrawn_at": stamp(at)}, "internal", None
    return s.command(WITHDRAW, body, make, target=permission_id)


@router.post("/comments", status_code=201)
def read_comments(body: Batch, s=Depends(writer)):
    def make(at):
        permits, known, _ = _desk(s)
        found = permits.get(body.permission_id)
        if not found:
            missing()
        if found["state"] != "in_force":
            conflict("The permission to read this page is " + found["state"])
        if any((body.channel, c.page) != (found["channel"], found["page"]) for c in body.comments):
            conflict("Every comment must come from the page the permission names")
        if any(c.posted_at > at for c in body.comments):
            conflict("A comment cannot be posted in the future")
        seen = {(c["channel"], c["page"], c["ref"], c["text"]) for c in known.values()}
        fresh, already = [], []
        for c in body.comments:
            kept = CONTACT.sub("[contact]", c.text)
            if (body.channel, c.page, c.ref, kept) in seen:
                already.append(c.ref)
                continue
            seen.add((body.channel, c.page, c.ref, kept))
            fresh.append({"id": new_id(), "ref": c.ref, "channel": body.channel, "page": c.page, "permission_id": found["id"],
                          "posted_at": stamp(c.posted_at), "read_at": stamp(at), "text": kept, **classify(kept)})
        return {"rule": RULE, "comments": fresh, "already_read": already}, "internal", None
    done = s.command(READ, body, make)
    # The text is read on the desk only, where it closes with the permission; a replay must not bring it back.
    return {**done, "comments": [{k: v for k, v in c.items() if k != "text"} for c in done["comments"]]}


@router.post("/complaints/{comment_id}/owner")
def name_owner(comment_id: str, body: Naming, s=Depends(approver)):
    def make(at):
        _, comments, steps = _desk(s)
        comment = comments.get(comment_id)
        member = s.db.get(Membership, {"tenant_id": s.scope["tenant_id"], "user_id": body.owner_id})
        if not comment or not member or member.role == "client_viewer":
            missing()
        if member.role == "viewer":
            conflict("The owner must be staff who may write")
        current = steps.get(comment_id)
        if not (current or comment["label"] == "complaint" or body.treat_as_complaint):
            conflict("The rule did not find a complaint; say treat_as_complaint when a person did")
        if body.expected_revision != (current["revision"] if current else 0):
            conflict("The complaint changed; reload the desk")
        return {"comment_id": comment_id, "revision": body.expected_revision + 1, "state": "named", "owner_id": body.owner_id, "note": body.note,
                "named_by": s.actor, "named_at": stamp(at), "due_at": None}, "internal", None
    return s.command(OWNER, body, make, target=comment_id)


@router.post("/complaints/{comment_id}/accept")
def accept(comment_id: str, body: Acceptance, s=Depends(writer)):
    def make(at):
        current = _desk(s)[2].get(comment_id)
        if not current or current["owner_id"] != s.actor:
            missing()
        if current["revision"] != body.expected_revision or current["state"] != "named":
            conflict("The complaint changed; reload the desk")
        if not at < body.due_at <= at + timedelta(days=30):
            conflict("The due time lies in the future, within 30 days")
        return {**current, "revision": current["revision"] + 1, "state": "accepted", "accepted_at": stamp(at), "due_at": stamp(body.due_at)}, "internal", None
    return s.command(ACCEPT, body, make, target=comment_id)
