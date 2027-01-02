"""C8a: review short excerpts, then hand them to Market only against independently approved catalog entries."""
import re
from itertools import combinations
from typing import Annotated
from unicodedata import normalize

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field

from . import market_observations as market
from .business_knowledge import reader, writer
from .claim_desk import no_cache
from .input_rules import Day, Offset, Stored
from .knowledge_authority import invalid, scoped_references
from .knowledge_contracts import Command, Input, Name
from .knowledge_models import KnowledgeCommand as Record, KnowledgeEvent, KnowledgeRevision as Revision
from .knowledge_store import aware, canonical, conflict, digest, in_window, missing, stamp
from .knowledge_watch import current
from .models import new_id
from .period_report import ZONE
from .redaction import HIDDEN, mask

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/research-desk",
                   tags=["Research desk"], dependencies=[Depends(no_cache)])
IDEA, CHALLENGE, TRANSFER = "research_idea", "research_challenge", "research_transfer"
Short = Annotated[str, Field(min_length=1, max_length=600), Stored]
_NUM = r"(?:(?<![\w%‰])[+−‑–-])?(?:(?<!\d)\d{1,3}(?: \d{3})+(?!\d)|\d+)(?:[.,]\d+)*(?:\s*(?:[%‰]|(?:nghìn|ngàn|triệu|tr|tỷ|tỉ|k)(?!\w)))?"  # 12 nghìn is not 12 tỷ
NUMBER = re.compile(_NUM)
SPAN = re.compile(rf"{_NUM}(?:\s*[‑–-]\s*{_NUM})*")  # a range is cut as little as a number


class Source(Input):
    publisher: Name
    document: Name
    date: Day
    rights: Name
    text: Annotated[str, Field(min_length=1, max_length=60000), Stored]
    paragraph: Annotated[int, Field(strict=True, ge=1, le=60000)]
    excerpt: Short


class Idea(Command):
    statement: Short
    sources: Annotated[list[Source], Field(min_length=1, max_length=4)]


class Challenge(Command):
    alternative: Short
    missing: Short


def _norm(value):
    return " ".join(normalize("NFC", value).replace("\ufeff", "").split())


def _safe(value):
    return mask(_norm(value))


def _numbers(value):
    """Compare whole numeric tokens. A decimal, a percentage and an unsigned count are different evidence."""
    return {re.sub(r"^[−‑–]", "-", re.sub(r"\s+", "", token.casefold())) for token in NUMBER.findall(value)}


def _intact_quote(line, quote):
    # Compare positions, not just values. A nearby 5% must not let someone crop 15% to 5%.
    boundaries = set(range(len(line) + 1))
    for token in SPAN.finditer(line):
        boundaries.difference_update(range(token.start() + 1, token.end()))
    start = line.find(quote)
    while start >= 0:
        if start in boundaries and start + len(quote) in boundaries:
            return True
        start = line.find(quote, start + 1)
    return False


def _source(src, today):
    if src.date > today:
        invalid("Ngày tài liệu không được ở tương lai.")
    lines = [_norm(line) for line in re.split(r"\r\n?|\n", src.text) if _norm(line)]
    quote = _norm(src.excerpt)
    if src.paragraph > len(lines) or quote not in lines[src.paragraph - 1]:
        invalid("Câu trích không khớp đoạn đã chọn.")
    whole = " ".join(lines)
    if whole == quote:
        invalid("Chỉ chọn một câu trích, không lưu cả tài liệu.")
    # Do not let a selection turn 15% into 5% or 15.
    line = lines[src.paragraph - 1]
    if not _intact_quote(line, quote):
        invalid("Câu trích cắt mất một phần số liệu.")
    return dict(publisher=_safe(src.publisher), document=_safe(src.document), rights=_safe(src.rights),
                date=src.date.isoformat(), digest=digest(whole), alike=digest(re.sub(r"\W+", "", whole.casefold())), paragraph=src.paragraph, excerpt=_safe(quote))


def _publisher(value):
    host = re.sub(r"^(?:https?://)?(?:www\.)?", "", value.casefold()).split("/")[0].strip().rstrip(".")
    site = re.fullmatch(r"(?:[\w-]+\.)*?([\w-]+\.(?:(?:com|net|org|gov|edu|co)\.)?[a-z]{2,})(?::\d+)?", host)
    return site[1] if site else host


def _independent(sources):
    """A publisher and a normalized document each count at most once. At most four entries, regardless of input order."""
    pairs = []
    for row in sources:
        publisher = row["publisher"]
        if HIDDEN not in publisher:
            pairs.append((_publisher(publisher), row["alike"]))
    for size in range(len(pairs), 0, -1):
        for group in combinations(pairs, size):
            if len({p for p, _ in group if p}) == len({d for _, d in group}) == size:
                return size
    return 0


def _records(s, ids):
    query = s.query(Record).where(Record.operation.in_((CHALLENGE, TRANSFER)), Record.result["idea_id"].as_string().in_(ids))
    return {(row.result["idea_id"], row.operation): row.result for row in s.db.scalars(query)}


def _idea(s, idea_id):
    row = s.db.scalar(s.query(Record).filter_by(operation=IDEA).where(Record.result["id"].as_string() == idea_id))
    if not row:
        missing()
    return row


def _matches(s, sources, at):
    """Require an exact, unambiguous catalog entry for each excerpt. Never reveal a restricted source via a button."""
    wanted = {(q["publisher"], q["document"], q["excerpt"]) for q in sources}
    if not wanted:
        return {}
    approved = current(s).where(Revision.kind == "source", KnowledgeEvent.state == "approved").with_only_columns(Revision.id)
    rows = s.db.scalars(s.query(Revision).where(Revision.id.in_(approved), Revision.visibility != "restricted"))
    matched = {}
    for row in rows:
        if not in_window(row.data, at):
            continue
        for entry in row.data["entries"]:
            key = tuple(_norm(v) for v in (row.data["publisher"], row.data["document"], entry["excerpt"]))
            if key not in wanted or any(HIDDEN in v for v in key):
                continue
            try:
                refs = scoped_references(s, row.data)
            except HTTPException as exc:
                if exc.status_code != 404:
                    raise
                continue
            if all(r.visibility != "restricted" for r in refs.values()):
                matched[key] = (row, entry) if key not in matched else None
    return matched


def _pins(matches, sources):
    return [matches.get((q["publisher"], q["document"], q["excerpt"])) for q in sources]


@router.get("")
def list_ideas(limit: Annotated[int, Query(ge=1, le=50)] = 20, offset: Offset = 0, s=Depends(reader)):
    rows, more = market._page(s, IDEA, limit, offset)
    related = _records(s, [r.result["id"] for r in rows])
    can_write = s.role != "viewer"
    items, needed = [], []
    for row in rows:
        idea = row.result
        key = idea["id"]
        challenge = related.get((key, CHALLENGE))
        ready = challenge is not None and idea["independent"] >= 2
        transferred = (key, TRANSFER) in related
        if can_write and ready and not transferred:
            needed.extend(idea["sources"])
        items.append(dict(**idea, challenge=challenge, ready=ready, transferred=transferred,
                          can_challenge=can_write and row.actor != s.actor and not challenge))
    matches = _matches(s, needed, s.now())
    for item in items:
        item["can_transfer"] = can_write and item["ready"] and not item["transferred"] and all(_pins(matches, item["sources"]))
    return {"items": items, "more": more}


@router.post("", status_code=201)
def create(body: Idea, s=Depends(writer)):
    def make(at):
        day = aware(at).astimezone(ZONE).date()
        sources = [_source(src, day) for src in body.sources]
        statement = _safe(body.statement)
        if not _numbers(statement) <= set().union(*(_numbers(row["excerpt"]) for row in sources)):
            invalid("Số liệu trong ý rút ra phải có trong câu trích.")
        return dict(id=new_id(), statement=statement, sources=sources, independent=_independent(sources),
                    at=stamp(at)), "internal", None
    return s.command(IDEA, body, make)


@router.post("/{idea_id}/challenges", status_code=201)
def challenge(idea_id: str, body: Challenge, s=Depends(writer)):
    def make(at):
        if _idea(s, idea_id).actor == s.actor:
            conflict("Cần một người khác phản biện.")
        if (idea_id, CHALLENGE) in _records(s, [idea_id]):
            conflict("Ý này đã có phản biện.")
        return dict(idea_id=idea_id, alternative=_safe(body.alternative), missing=_safe(body.missing),
                    at=stamp(at)), "internal", None
    return s.command(CHALLENGE, body, make, target=idea_id)


def _append(s, operation, result, at):
    s.insert(Record, "internal", operation=operation, key="research:" + result["id"], actor=s.actor,
             request_digest=digest(canonical(result)), result=result, effective_at=at, snapshot_id=None, queued_at=None)


@router.post("/{idea_id}/transfer", status_code=201)
def transfer(idea_id: str, body: Command, s=Depends(writer)):
    """Publish only to the internal observation journal, atomically with its conclusion and the transfer receipt."""
    def make(at):
        idea = _idea(s, idea_id).result
        related = _records(s, [idea_id])
        if (idea_id, TRANSFER) in related:
            conflict("Ý này đã chuyển sang quan sát.")
        if idea["independent"] < 2 or (idea_id, CHALLENGE) not in related:
            conflict("Cần hai nguồn độc lập và một phản biện.")
        pins = _pins(_matches(s, idea["sources"], at), idea["sources"])
        if not all(pins):
            conflict("Cần khớp từng câu trích với một mục nguồn đã duyệt còn hiệu lực.")
        ids = []
        for row, entry in {(row.id, entry["locator"]): (row, entry) for row, entry in pins}.values():  # a source given twice is one
            # A publication date is not an observation date. Unknown dates keep Market in needs_review.
            obs = dict(id=new_id(), source_revision=row.id, source_digest=row.digest, locator=entry["locator"],
                       excerpt=entry["excerpt"], observed_at=None, fresh_days=1)
            _append(s, market.OBSERVATION, obs, at)
            ids.append(obs["id"])
        conclusion = dict(id=new_id(), statement=idea["statement"], observations=ids)
        _append(s, market.CONCLUSION, conclusion, at)
        return dict(id=conclusion["id"], idea_id=idea_id, observations=ids, at=stamp(at)), "internal", None
    return s.command(TRANSFER, body, make, target=idea_id)
