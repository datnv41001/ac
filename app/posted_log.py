"""The log of posts that really went out (C2), laid beside the plan of the post board (C1): on time, late, missing, or not in the plan.

Nothing is read from a channel and no link is opened: a person says what went out. A link counts once. A post is joined to a card by a person,
the machine only names the cards that fit; the time of the plan is kept with that join, so a later change of the card rewrites nothing.
A planned post without an entry is missing only when somebody has said that the log of that channel is complete up to a moment after it;
until then it is unknown."""
import base64
import re
from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Literal
from urllib.parse import parse_qsl, urlencode, urlsplit

from fastapi import APIRouter, Depends, Query
from pydantic import Field, model_validator

from . import figure_file as file
from . import input_rules
from .business_knowledge import reader, writer
from .community_desk import CONTACT
from .knowledge_authority import invalid
from .knowledge_contracts import Input, Key, Ref
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import aware, conflict, missing, parse_time, stamp
from .models import new_id
from .period_report import ZONE
from .post_board import Channel, Line, Moment, Note, cards
from .text_search import plain

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/posted-log", tags=["Posted log"])
ENTRY, END, MATCH, CLOSED = OPS = ("posted_entry", "posted_entry_end", "posted_entry_match", "posted_week_closed")
LATE, TWICE, MOST, NEAR = 60, timedelta(minutes=10), 500, 3
LINK = 1000  # characters; MOST of them in one request stay under http_limits.MAX_BODY
HOSTS = {"facebook": ("facebook.com", "fb.com", "fb.watch"), "instagram": ("instagram.com",), "tiktok": ("tiktok.com",),
         "youtube": ("youtube.com", "youtu.be"), "zalo": ("zalo.me",), "linkedin": ("linkedin.com", "lnkd.in")}
KEPT = ("v", "story_fbid", "fbid", "id", "p")  # what names a post of a network; the rest of a query follows people around
# A website names its posts with any word, so there only what is known to follow people is left behind, and two posts never become one.
FOLLOWS = re.compile(r"(?:utm|mc|pk|mtm|hsa|ga)_.*|_g[al]|_hs.*|(?:fb|g|d|ms|tt|tw|y|ya|zn)cl(?:k?id|src)|gad_.*|srsltid|mibextid|[gw]braid|igsh(?:id)?|zarsrc|ref|ref_?src|"
                     r".*(?:mail|phone|token|session|sessid|password|passwd).*|sdt|tel|ho_?ten|pwd|auth|user(?:_?(?:id|name))?|sig(?:nature)?", re.I)


def _of_a_person(name, value):
    """Whether this part of a website's address follows or names a person. A short number called «sid» is the number of an article."""
    return bool(FOLLOWS.fullmatch(name) or CONTACT.search(f"{name} {value}")) or name.casefold() == "sid" and not re.fullmatch(r"\d{1,9}", value)


CLOCK = re.compile(r"(?:.*[ T])?([01]?\d|2[0-3])[:hg]([0-5]\d)(?::([0-5]\d)(?:\.\d+)?)? ?(Z|[+-]\d\d:?\d\d)?")
NAMES = {"facebook": "facebook", "fb": "facebook", "fanpage": "facebook", "instagram": "instagram", "ig": "instagram", "tiktok": "tiktok", "tik tok": "tiktok",
         "youtube": "youtube", "zalo": "zalo", "zalo oa": "zalo", "linkedin": "linkedin", "website": "website", "web": "website", "trang web": "website"}
HEADINGS = {"channel": ("kênh", "channel", "nền tảng", "platform"), "day": ("ngày đăng", "ngày", "thời gian đăng", "thời gian", "date", "posted at", "published at"),
            "hour": ("giờ đăng", "giờ", "time"), "link": ("liên kết", "đường dẫn", "link", "url", "permalink"), "title": ("tiêu đề", "tên bài", "title")}
KNOWN = {name: field for field, names in HEADINGS.items() for name in names}


class Posted(Input):
    channel: Channel
    posted_at: Moment
    link: Annotated[str, Field(min_length=1, max_length=LINK)]
    title: Line | None = None
    card_id: Ref | None = None


class Entries(Input):
    key: Key
    entries: Annotated[list[Posted], Field(min_length=1, max_length=MOST)]


class FileIn(Input):
    content: Annotated[str, Field(min_length=1, max_length=file.MAX_BYTES * 4 // 3 + 100, json_schema_extra={"contentEncoding": "base64"})]
    dates: Literal["dmy", "mdy"] | None = None


class End(Input):
    key: Key
    reason: Annotated[Note, Field(min_length=1)]


class Match(Input):
    key: Key
    expected_card_id: Ref | None
    card_id: Ref | None


class Closing(Input):
    key: Key
    channel: Channel
    week: input_rules.Day

    @model_validator(mode="after")
    def monday(self):
        if self.week.weekday():
            raise ValueError("A week starts on a Monday")
        return self


def channel_of(host):
    return next((channel for channel, names in HOSTS.items() for name in names if host == name or host.endswith("." + name)), None)


def link_of(raw):
    """(the address of the post as it is compared, its channel), or None. Who shared it and where it was clicked is left behind."""
    if len(raw) > LINK or not raw.isascii() or re.search(r"[\x00-\x20\x7f\\<>\"]", raw):
        return None
    try:
        parts = urlsplit(raw if "://" in raw else "https://" + raw)
        host, port = parts.hostname or "", parts.port
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or "@" in parts.netloc or port not in (None, 80, 443) or not re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}", host):
        return None
    host, path = re.sub(r"^(?:www|m|mobile)\.", "", host), parts.path.rstrip("/")
    if host == "youtu.be" and path:
        host, path, parts = "youtube.com", "/watch", parts._replace(query=urlencode({"v": path[1:]}))
    channel = channel_of(host) or "website"
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=channel == "website")
             if (k in KEPT if channel != "website" else not _of_a_person(k, v))]
    if channel != "website" and not path:
        return None  # the front page of a network is no post
    found = f"https://{host}{path}" + ("?" + "&".join(urlencode([part]) if part[1] else urlencode([part])[:-1] for part in sorted(query)) if query else "")
    return (found, channel) if len(found) <= 500 else None


def moment_of(day, hour, dates):
    """When a line says the post went out. A time zone in either cell counts, and the seconds stay, so a post of the future is seen as one."""
    at = CLOCK.fullmatch(day) if re.match(r"\d{4}-\d\d-\d\d[ T]", day) else None
    own = CLOCK.fullmatch(hour)
    if at and at[4] and hour and not (own and (int(own[1]), own[2]) == (int(at[1]), at[2])):  # the same clock twice is the same moment
        try:
            start = moment_of(day, "", dates).astimezone(ZONE)
        except OverflowError:
            _unreadable("bad_day")
        if (start.hour, start.minute, start.second) == (0, 0, 0):  # only a date, which the program wrote as midnight of Vietnam in UTC
            day, at = f"{start:%Y-%m-%d}", None
    if at and (not hour or at[4] and (at[1], at[2], at[3] or "00") != ("00", "00", "00")):
        hour = day  # the whole moment stands in one cell
    clock = CLOCK.fullmatch(hour or day) or _unreadable("no_hour")
    date_ = file.day_of(day[:10] if at else day, dates, "Asia/Ho_Chi_Minh")
    zone = clock[4] or at and at[4]
    try:
        return datetime(date_.year, date_.month, date_.day, int(clock[1]), int(clock[2]), int(clock[3] or 0), tzinfo=datetime.strptime(zone, "%z").tzinfo if zone else ZONE)
    except ValueError:
        _unreadable("no_hour")


def log(s):
    """({entry_id: entry}, {(channel, monday): closing}) of the brand as they stand now."""
    found, closed = {}, {}
    rows = [(row.operation, row.result) for row in s.db.scalars(s.query(Record).where(Record.operation.in_(OPS)))]
    for operation, result in rows:
        if operation == ENTRY:
            found.update({entry["entry_id"]: {"digest": None, **entry, "by": result["by"], "at": result["at"], "end": None, "n": 0} for entry in result["entries"]})
    for operation, result in rows:
        if operation == END:
            found[result["entry_id"]]["end"] = {k: result[k] for k in ("reason", "by", "at")}
        elif operation == MATCH and result["n"] > found[result["entry_id"]]["n"]:
            # The digest names the approved text of the card the post was made from (D5), not of a card somebody joins it to later.
            found[result["entry_id"]].update({k: result[k] for k in ("card_id", "planned_at", "n")} | {"digest": None})
        elif operation == CLOSED:
            place = result["channel"], result["week"]
            closed[place] = max(closed.get(place, result), result, key=lambda row: row["through"])
    return found, closed


def _day(moment):
    return moment.astimezone(ZONE).date()


def fitting(channel, moment, known, taken):
    """Cards this post may be, the nearest hour first: the same channel, the same day, a time on the plan and nothing joined to them yet."""
    near = [(abs(parse_time(card["publish_at"]) - moment), card["card_id"]) for card in known.values()
            if card["channel"] == channel and card["publish_at"] and card["state"] in ("scheduled", "approved") and card["card_id"] not in taken
            and _day(parse_time(card["publish_at"])) == _day(moment)]
    return [card_id for _, card_id in sorted(near)[:NEAR]]


def _taken(entries):
    return {entry["card_id"] for entry in entries.values() if entry["card_id"] and not entry["end"]}


def joined(s):
    """{card_id: the entry that says it went out}, for the post board."""
    return {entry["card_id"]: entry for entry in log(s)[0].values() if entry["card_id"] and not entry["end"]}


def _joined(card_id, channel, known, taken):
    """The planned time of the card a person joins a post to."""
    card = known.get(card_id) or missing()
    if card["channel"] != channel:
        conflict("The card is for another channel")
    if card_id in taken:
        conflict("Another post is already joined to this card")
    return card["publish_at"]


@router.get("")
def week(monday: Annotated[date | None, Query(alias="week")] = None, late_after: Annotated[int, Query(ge=0, le=1440)] = LATE, s=Depends(reader)):
    """The plan of one week and what went out. A post belongs to the week it was planned for; one without a plan to the week it went out."""
    now = aware(s.now())
    monday = monday or _day(now) - timedelta(days=_day(now).weekday())
    if monday.weekday():
        invalid("A week starts on a Monday")
    entries, closed = log(s)
    known, live = cards(s), {key: entry for key, entry in entries.items() if not entry["end"]}
    taken, late, rows = _taken(entries), timedelta(minutes=late_after), []
    days = {(monday + timedelta(days=n)).isoformat() for n in range(7)}

    def of_card(card_id):
        return {k: known[card_id][k] for k in ("card_id", "title", "channel", "state", "publish_at")} | {
            "approved": known[card_id]["state"] in ("approved", "scheduled")} if card_id else None

    for entry in live.values():
        planned, posted = entry["planned_at"], parse_time(entry["posted_at"])
        if (planned or entry["posted_at"])[:10] not in days:
            continue
        minutes = round((posted - parse_time(planned)).total_seconds() / 60) if planned else None
        kind = "unplanned" if not planned else "late" if posted - parse_time(planned) > late else "on_time"
        rows.append({"kind": kind, "minutes": minutes, "planned_at": planned, "card": of_card(entry["card_id"]), "entry": entry,
                     "fits": [] if entry["card_id"] else [of_card(card_id) for card_id in fitting(entry["channel"], posted, known, taken)]})
    for card in known.values():
        if card["state"] != "scheduled" or card["card_id"] in taken or card["publish_at"][:10] not in days:
            continue
        planned, through = parse_time(card["publish_at"]), closed.get((card["channel"], monday.isoformat()))
        kind = ("upcoming" if planned > now else "missing" if through and planned + late <= parse_time(through["through"]) else "unknown")
        rows.append({"kind": kind, "minutes": None, "planned_at": card["publish_at"], "card": of_card(card["card_id"]), "entry": None, "fits": []})
    rows.sort(key=lambda row: row["planned_at"] or row["entry"]["posted_at"])
    here = sorted((row["entry"] for row in rows if row["entry"]), key=lambda entry: entry["posted_at"])
    twice = [[one["entry_id"], two["entry_id"]] for n, one in enumerate(here) for two in here[n + 1:]
             if one["channel"] == two["channel"] and parse_time(two["posted_at"]) - parse_time(one["posted_at"]) <= TWICE]
    used = sorted({(row["card"] or row["entry"])["channel"] for row in rows} | {channel for channel, of in closed if of == monday.isoformat()})
    return {"week": monday.isoformat(), "today": _day(now).isoformat(), "late_after": late_after, "rows": rows, "maybe_twice": twice,
            "counts": {kind: sum(row["kind"] == kind for row in rows) for kind in ("on_time", "late", "missing", "unplanned", "unknown", "upcoming")},
            "without_approval": sum(bool(row["entry"] and not (row["card"] and row["card"]["approved"])) for row in rows),
            "channels": [{"channel": channel, "closed": closed.get((channel, monday.isoformat()))} for channel in used],
            "removed": [entry for entry in entries.values() if entry["end"] and entry["posted_at"][:10] in days]}


def new_entries(s, items, at, **more):
    """(what the log takes, the links it has already). What it has is named and not counted again."""
    entries, _ = log(s)
    known, taken, made, skipped = cards(s), _taken(entries), [], []
    links = {entry["link"] for entry in entries.values() if not entry["end"]}
    for item in items:
        found = link_of(item.link)
        if not found or found[1] != item.channel:
            invalid("The link is no address of a post on this channel")
        if item.posted_at > at:
            conflict("A post of the future has not gone out yet")
        if found[0] in links:
            skipped.append(found[0])
            continue
        planned = _joined(item.card_id, item.channel, known, taken) if item.card_id else None
        links.add(found[0])
        taken.add(item.card_id)
        made.append({"entry_id": new_id(), "channel": item.channel, "posted_at": item.posted_at.astimezone(ZONE).isoformat(), "link": found[0],
                     "title": item.title, "card_id": item.card_id, "planned_at": planned, **more})
    if not made:
        conflict("The log has this link already")
    return made, skipped


@router.post("", status_code=201)
def add(body: Entries, s=Depends(writer)):
    """One post or the lines of a checked file."""
    def make(at):
        made, skipped = new_entries(s, body.entries, at)
        return {"entries": made, "skipped": skipped, "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(ENTRY, body, make)


@router.post("/file")
def check(body: FileIn, s=Depends(writer)):
    """What a file says, line by line. Nothing is saved: the person sends the lines they keep."""
    try:
        raw = base64.b64decode(body.content, validate=True)
    except ValueError:
        file.refuse("The file did not arrive whole; choose it again")
    text, _ = file.decode(raw)
    separator, header, head = file.find_header(text, KNOWN)
    if any(file.PERSONAL.search(plain(file.heading(cell)[0])) for cell in head):
        file.refuse("A column names people (mail, phone or full name); remove it first")
    at = {field: n for n, field in file.suggested(head, KNOWN).items()}
    if lacking := [HEADINGS[field][0] for field in ("day", "link") if field not in at]:
        file.refuse("The file lacks these columns: " + ", ".join(lacking))
    try:
        rows = [row for row in file.lines(text, separator, MOST + file.HEAD + 1) if row[0] > header]
    except file.NotCsv as wrong:
        file.refuse(str(wrong))
    if len(rows) > MOST:
        file.refuse(f"The file has more than {MOST} lines; import the parts one by one")
    now = aware(s.now())
    cell = lambda row, field: row[at[field]] if field in at and at[field] < len(row) else ""  # noqa: E731
    dates = body.dates or file.day_order([cell(row, "day") for _, row in rows], date(2000, 1, 1), _day(now))
    if dates is None:
        return {"ask_dates": True, "lines": [], "left_out": []}
    entries, _ = log(s)
    known, taken, links = cards(s), _taken(entries), {entry["link"] for entry in entries.values() if not entry["end"]}
    good, left = [], []
    for number, row in rows:
        try:
            found = link_of(cell(row, "link")) or _unreadable("bad_link")
            channel = NAMES.get(re.sub(r"\s+", " ", cell(row, "channel")).casefold()) if cell(row, "channel") else found[1]
            if channel != found[1]:
                _unreadable("other_channel" if channel else "unknown_channel")
            moment = moment_of(cell(row, "day"), cell(row, "hour"), dates)
            if moment > now:
                _unreadable("future")
            if moment < datetime(2000, 1, 1, tzinfo=timezone.utc):
                _unreadable("bad_day")
            if found[0] in links:
                _unreadable("repeated")
        except file.Unreadable as why:
            left.append({"line": number, "reason": why.args[0]})
            continue
        links.add(found[0])
        title = re.sub(r"[\x00-\x1f\x7f]+", " ", cell(row, "title")).strip()[:160] or None
        good.append({"line": number, "channel": channel, "posted_at": moment.astimezone(ZONE).isoformat(), "link": found[0], "title": title,
                     "fits": [{k: known[card_id][k] for k in ("card_id", "title", "publish_at")} for card_id in fitting(channel, moment, known, taken)]})
    return {"ask_dates": False, "lines": good, "left_out": left}


def _unreadable(reason):
    raise file.Unreadable(reason)


@router.post("/weeks", status_code=201)
def close_week(body: Closing, s=Depends(writer)):
    """Somebody says that everything this channel posted in the week, up to this moment, stands in the log."""
    def make(at):
        start = datetime(body.week.year, body.week.month, body.week.day, tzinfo=ZONE)
        if start > at:
            conflict("The week has not begun")
        # One day more than the week, so that a post of Sunday night can still be late before it is missing.
        through = min(aware(at), start + timedelta(days=8)).astimezone(timezone.utc)
        before = log(s)[1].get((body.channel, body.week.isoformat()))
        if before and parse_time(before["through"]) >= through:
            conflict("The week is closed already")
        return {"channel": body.channel, "week": body.week.isoformat(), "through": through.isoformat(), "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(CLOSED, body, make)


def _live(s, entry_id):
    entries, _ = log(s)
    entry = entries.get(entry_id) or missing()
    if entry["end"]:
        conflict("The entry was taken out already")
    return entry, entries


@router.post("/{entry_id}/end", status_code=201)
def take_out(entry_id: str, body: End, s=Depends(writer)):
    """A wrong entry leaves the counts and stays readable with the reason."""
    def make(at):
        _live(s, entry_id)
        return {"entry_id": entry_id, "reason": body.reason, "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(END, body, make, target=entry_id)


@router.post("/{entry_id}/card", status_code=201)
def join(entry_id: str, body: Match, s=Depends(writer)):
    def make(at):
        entry, entries = _live(s, entry_id)
        if entry["card_id"] != body.expected_card_id:
            conflict("The entry changed since you read it")
        if body.card_id == entry["card_id"]:
            conflict("The entry has this card already")
        planned = _joined(body.card_id, entry["channel"], cards(s), _taken(entries)) if body.card_id else None
        return {"entry_id": entry_id, "card_id": body.card_id, "planned_at": planned, "n": entry["n"] + 1, "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(MATCH, body, make, target=entry_id)
