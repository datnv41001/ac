"""What stands in the way of one post before it goes out (C5): the approved records of the brand and the rules of its platform.

Nothing of this is stored: every read compares the post with the records and rules of that moment, so a price that changes after the
approval holds the approved post too. The journal keeps only what a person said about exactly this text: the answers to what a machine
cannot see (`post_check`), and why an administrator lets a platform reminder go (`post_check_pass`).

A difference with a record has no way around it: the text or the record is corrected. A post is compared with records that every member
of staff can read, and only a public one is a source, so an editor and an administrator are told the same; where a record rests on a part
an editor may not read, the editor is told to ask an administrator. This is a reminder computed from words and numbers, not a legal
conclusion."""
import json
import re
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from functools import cached_property
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field

from . import ad_notice
from .business_knowledge import reader, writer
from .c3_assets import LEXICONS, number
from .claim_desk import display
from .community_desk import CONTACT
from .knowledge_authority import eligible, linked
from .knowledge_contracts import Input, Key
from .knowledge_models import KnowledgeCommand as Record, KnowledgeRevision as Revision
from .knowledge_store import canonical, conflict, digest, missing, parse_time, stamp
from .localization import COUNTED, CURRENCY, MEASURES, NUM, amount, clean, named, read, units_of, word
from .period_report import ZONE
from .post_board import Note, cards
from .text_hygiene import comparable

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/post-board/{card_id}", tags=["Post checks"])
CHECK, PASS = OPS = ("post_check", "post_check_pass")
RULES = json.loads((Path(__file__).resolve().parents[1] / "catalog/platform-rules.json").read_text(encoding="utf-8"))["rules"]
MEASURED = {  # what a machine counts in a card, by the topic of the rule; a card holds no picture, so its size is asked of a person
    "length": lambda card: len(card["text"]), "length_utf16": lambda card: len(card["text"].encode("utf-16-le")) // 2, "title": lambda card: len(card["title"]),
    "hashtags": lambda card: len(re.findall(r"(?<!\w)#\w+", card["text"])), "mentions": lambda card: len(re.findall(r"(?<![\w.])@\w+", card["text"])),
}
AI_NOTICE = re.compile(word(r"(?:làm|tạo|dựng|vẽ|sinh)(?: ra)? (?:bằng|bởi|từ) (?:ai|trí tuệ nhân tạo)|(?:do|hình|ảnh|video|giọng) ai(?: tạo| làm)?|"
                            r"ai[- ]generated|(?:made|created|generated) (?:with|by) ai") + r"|#(?:ai|aigc|taobangai)\b", re.I)

UNIT_NAMES = {**LEXICONS["vi-VN"]["units"], "service": "dịch vụ", "visit": "lượt"}
WRITTEN_UNIT = {"subscription_month": "month", "subscription_year": "year"}
MILLIONS = re.compile(r"(?<![\w.,])(\d{1,3})(?:tr(\d{1,3})(?:k|nghìn|ngàn)?| ?(?:triệu|tr) (?:(\d{1,3}) ?(?:k|nghìn|ngàn)|(rưỡi)))(?:(?!\w)|(?=đ))", re.I)
CLAUSE = re.compile(r"[.!?;,](?=\s)|\n")
SENTENCE = re.compile(r"[.!?](?=\s)|\n")
NO_PROMOTION = re.compile(r"(?<!\w)(?:(?:đã hết|đã kết thúc|(?:không|chưa) (?:có|còn|áp dụng))(?: \w+){0,2}|không|(?<!sắp )(?<!kẻo )(?<!khi )(?<!chưa )hết) $", re.I)
BULLET = re.compile(r"(?:[-•*+–]|\d{1,2}[.)]) ?")
PRICE_CUE = re.compile(word("giá") + r"(?! trị)", re.I)
SHORT_CUE = re.compile(word("chỉ|còn|sale|giảm|từ|mỗi|với"), re.I)
OTHER_MONEY = re.compile(r"(?<!\w)(?:giảm(?: giá)?|tặng|hoàn|voucher|tiết kiệm|hỗ trợ|đơn(?: hàng)?(?: từ| trên)?|phí \w+(?: \w+)?)(?: (?!còn|xuống|chỉ)[^\W\d]+){0,2} ?$", re.I)
PROMOTION = re.compile(word("khuyến mãi|khuyến mại|ưu đãi|giảm giá|sale|voucher") + r"|(?<!\w)giảm (?:(?:đến|tới|ngay|thêm|sốc|còn) ){0,2}\d+(?:[.,]\d+)? ?%|(?<!\w)mua \d+ tặng \d+(?!\w)", re.I)
LAST_DAY = re.compile(word("đến|tới|hết|hạn|hạn chót|hsd|kết thúc|until|till|through") + r"(?: (?:hết|ngày|cuối|là|vào))*[ :]*$", re.I)
SOLD_OUT = re.compile(r"(?<!kẻo )(?<!khi )(?<!đến )(?<!sắp )(?<!chưa )(?<!nếu )(?:(?<!\w)(?:tạm hết|hết|không còn|cháy) hàng(?!\w)|(?<!\w)(?:sold out|out of stock)(?!\w))", re.I)
PEOPLE = re.compile(r" ?(?:khách|người|lượt|sản phẩm|đơn|bài|sao|năm)(?!\w)", re.I)
IN_STOCK = re.compile(r"(?<!không )(?<!\w)(?:còn hàng|sẵn hàng|hàng có sẵn|có sẵn hàng|in stock)(?!\w)", re.I)


class Answers(Input):
    """What a person says about the rules that a machine cannot check, for exactly the text with this digest."""
    key: Key
    digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    answers: Annotated[dict[Annotated[str, Field(max_length=64)], Literal["met", "not_applicable", "not_met"]], Field(min_length=1, max_length=40)]


class Pass(Input):
    key: Key
    digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    rule: Annotated[str, Field(max_length=64)]
    reason: Annotated[Note, Field(min_length=1)]


def _day(value):
    return f"{value:%d/%m/%Y}"


def _last_day(data):
    """The last calendar day on which the record holds: midnight of the first is still the day before."""
    return (parse_time(data["valid_until"]) - timedelta(microseconds=1)).astimezone(ZONE).date() if data.get("valid_until") else None


def _cash(price):
    return Decimal(price["amount_minor"]).scaleb(0 if price["currency"] in ("VND", "JPY") else -2)


def _shown(price):
    lexicon = LEXICONS["vi-VN"]
    return (f"{number(_cash(price), 'vi-VN')} {price['currency']} / {number(price['basis_quantity'], 'vi-VN')} {UNIT_NAMES[price['unit']]}, "
            f"{lexicon['tax'][price['tax']]}")


def _rate(value, quantity, unit):
    kind = MEASURES.get(unit, ("",))[0]
    if kind in ("mass", "area"):
        return kind, Fraction(value) / Fraction(quantity) / Fraction(MEASURES[unit][1])
    return unit, Fraction(value) / Fraction(quantity)


def _fit(found, price):
    """How a price of the text stands to one of a record: 0 the same, 1 no unit written, 2 a unit no record knows, 3 another unit, 4 another price."""
    unit, cash = WRITTEN_UNIT.get(price["unit"], price["unit"]), _cash(price)
    if found["currency"] != price["currency"]:
        return 4
    if found["unit"] is None:
        whole = price["unit"] in ("piece", "machine", "service") and Decimal(price["basis_quantity"]) == 1
        return 4 if found["value"] != cash else 0 if whole else 1
    written, approved = _rate(found["value"], found["quantity"], found["unit"]), _rate(cash, price["basis_quantity"], unit)
    if written[0] == approved[0]:
        return 0 if written[1] == approved[1] else 4
    loose = found["unit"] not in UNIT_NAMES and found["unit"] in (*COUNTED, "?") and unit in COUNTED
    return 4 if cash != found["value"] else 2 if loose else 3


def _expand(match):
    """«1tr250» and «1 triệu 250 nghìn» are one amount; the reader of numbers would see two."""
    millions, joined, spaced, half = match.groups()
    thousands = int(joined.ljust(3, "0")) if joined else 500 if half else int(spaced)
    follows = re.match(rf" ?(?:{'|'.join(CURRENCY.values())})(?!\w)", match.string[match.end():], re.I)
    return number(int(millions) * 1_000_000 + thousands * 1000, "vi-VN") + ("" if follows else "đ")


class Text:
    """The title and the text of a card, one clean line under the other, with what they say about money and time."""

    def __init__(self, card, names):
        rows = (clean(row) for row in comparable(CONTACT.sub(" ", card["title"] + "\n" + card["text"])).splitlines())
        self.text = "\n".join(MILLIONS.sub(_expand, row) for row in rows)
        self.names = [(m.start(), m[0].casefold()) for m in re.finditer(word("|".join(map(re.escape, names))), self.text, re.I)] if names else []
        self.ends = [m.start() for m in CLAUSE.finditer(self.text)]
        self.prices, self.doubts, self.last_days, start = [], [], [], 0
        for row in self.text.split("\n"):
            for item in read(row, "vi-VN"):
                self._take(start, *item)
            start += len(row) + 1

    def clause(self, at):
        return max((e + 1 for e in self.ends if e < at), default=0), min((e for e in self.ends if e >= at), default=len(self.text))

    def about(self, at):
        """The goods a figure belongs to: named before it in the same clause, then after it there, then the last ones before it."""
        first, last = self.clause(at)
        here = [row for row in self.names if first <= row[0] < last]
        for rows, pick in (([r for r in here if r[0] < at], -1), (here, 0), ([r for r in self.names if r[0] < at], -1), (self.names, 0)):
            if rows:
                return rows[pick][1]
        return None

    def _bare(self, first, last):
        """Whether a piece of the text holds goods and nothing else, as the items of a list do."""
        rest = self.text[first:last].casefold()
        for name in sorted({name for _, name in self.names}, key=len, reverse=True):
            rest = rest.replace(name, " ")
        return rest != self.text[first:last].casefold() and not re.sub(r"(?<!\w)(?:và|cùng|cả|\d[\d.,]* ?(?:đồng|vnđ|vnd|đ|k))(?!\w)|[\W\d_]", "", rest)

    def _listed(self, end):
        """The goods of the lines right under a promotion that ends its line, as far as those lines are a list."""
        found, here = [], self.text.find("\n", end)
        if here < 0 or re.search(r"\w", self.text[end:here]):
            return []
        while here >= 0:
            first, here = here + 1, self.text.find("\n", here + 1)
            last = here if here >= 0 else len(self.text)
            if self.text[first:last].strip() and not BULLET.match(self.text, first) and not self._bare(first, last):
                break
            found += [name for at, name in self.names if first <= at < last]
        return found

    def promoted(self):
        """{goods: (words, whether the text says so)}. A promotion is meant for the goods of its own part of the sentence, then for those of the
        sentence, of the list under it, and at last for the nearest ones. All the others it may be meant for, which a person decides."""
        found, ends = {}, [m.start() for m in SENTENCE.finditer(self.text)]
        told = [self.clause(m.start()) for m in PROMOTION.finditer(self.text) if not NO_PROMOTION.search(self.text[self.clause(m.start())[0]:m.start()])]
        told = [at for at, _ in self.names if any(begin <= at < stop for begin, stop in told)]  # the goods some promotion names itself
        for said in PROMOTION.finditer(self.text):
            first, last = max((e for e in ends if e < said.start()), default=-1), min((e for e in ends if e >= said.end()), default=len(self.text))
            named, (begin, stop) = [row for row in self.names if first < row[0] < last], self.clause(said.start())
            above = [at for at, _ in self.names if at < said.start()][-1:]
            if NO_PROMOTION.search(self.text[begin:said.start()]):
                sure = []
            elif named:
                sure = [name for at, name in named if begin <= at < stop or self._bare(*self.clause(at))] or [name for _, name in named if not any(first < at < last for at in told)]
            else:  # after a promotion that named its goods, a loose «#sale» is no news about the goods that only stand above it
                sure = self._listed(last) or ([self.about(said.start())] if not told or above and self._bare(*self.clause(above[0])) else [])
            for name in sure:
                if not found.get(name, ("", False))[1]:
                    found[name] = said[0], True
            for _, name in named or self.names:
                found.setdefault(name, (said[0], False))
        return found

    def _take(self, start, kind, value, raw, begin, end):
        at = start + begin
        before = self.text[self.clause(at)[0]:at]
        if kind == "date":
            if isinstance(value, tuple) and LAST_DAY.search(before + re.split(r"\d", raw)[0]):
                self.last_days.append((at, value, raw))
            return
        if kind not in ("price", "quantity") or not isinstance(value, tuple):
            if kind == "price":
                self.doubts.append(raw)
            return
        figure, what, quantity, unit = value
        if isinstance(figure, str):  # «1,250,000» and «25.00» are written the English way
            figure = amount(re.search(NUM, raw)[0], "en-US")
        if unit == "?":
            unit = named(units_of("en-US"), raw.split()[-1].split("/")[-1]) or "?"
        known = isinstance(figure, Decimal) and not isinstance(quantity, str)
        if kind == "quantity":
            short = re.search(r"\d ?(?:k|nghìn|ngàn|triệu|tr|tỷ|tỉ)(?!\w)", raw, re.I)
            if what != "?" or not known or figure < 1000 or PEOPLE.match(self.text, start + end):
                return
            large = figure >= 10_000
            goods = any(self.clause(at)[0] <= place < at for place, _ in self.names)
            if not (unit or PRICE_CUE.search(before) or short and SHORT_CUE.search(before) or (short or large) and goods):
                if large:
                    self.doubts.append(raw)
                return
            what = "VND"
        if not known or not quantity and quantity is not None or "/" in what:
            self.doubts.append(raw)
            return
        self.prices.append({"at": at, "value": abs(figure), "currency": what, "quantity": quantity or 1, "unit": unit, "raw": raw,
                            "other": bool(OTHER_MONEY.search(before))})


class Records:
    """The offers and stock declarations of the brand that the text can be held against, at the hour the post goes out."""

    def __init__(self, s, at, when):
        self.s, self.at, self.when, self.states = s, at, when, {}
        goods = self.rows("product", "service", "variant")
        self.subject = {row.id: row.subject for row in goods}
        self.parent = {row.subject: self.subject.get(row.data["product"]) for row in goods if row.kind == "variant"}
        self.names = {}
        for row in goods:
            self.names.setdefault(clean(row.data["name"]).casefold(), set()).add(row.subject)
        self.label = {row.subject: row.data["name"] for row in sorted(goods, key=lambda row: row.revision)}
        self.kept = {}

    @cached_property
    def statements(self):
        """The newest public claims that state an amount, each with its goods. Whether one is in force is asked only when its amount is needed."""
        found = []
        for row in self.s.db.scalars(self.s.query(Revision).filter_by(kind="claim", visibility="public").order_by(Revision.created_at.desc(), Revision.id).limit(200)):
            stated = row.data["assertion"]
            if prices := Text({"title": "", "text": "\n".join([stated["wording"], *stated["qualifiers"]])}, []).prices:
                found.append((row, {self.subject.get(stated["placement"][k]) for k in ("product", "variant")} - {None}, prices))
        return found

    def rows(self, *kinds):
        query = self.s.query(Revision).where(Revision.kind.in_(kinds), Revision.visibility != "restricted")
        return self.s.db.scalars(query.order_by(Revision.created_at.desc(), Revision.id)).all()

    def of(self, kind, name):
        """The records of this kind for the goods with this name, or for all goods when the text names none."""
        if kind not in self.kept:
            self.kept[kind] = self.rows(kind)
        if name is None:
            return self.kept[kind]
        subjects = self.names[name]

        def about(row, wanted):
            place = row.data["placement"]
            return {self.subject.get(place["variant"]), self.subject.get(place["product"])} & wanted - {None}

        exact = [row for row in self.kept[kind] if about(row, subjects)]
        return exact or [row for row in self.kept[kind] if not row.data["placement"]["variant"] and about(row, {self.parent.get(x) for x in subjects})]

    def state(self, row, when=None):
        key = row.id, when
        if key not in self.states:
            self.states[key] = self.s.summary(row, when or self.when)["state"]
        return self.states[key]

    def item(self, row):
        place = row.data["placement"]
        subject = self.subject.get(place["variant"]) or self.subject.get(place["product"])
        return self.label.get(subject)

    def broken(self, row):
        """Why a current offer is no source: what it rests on is no longer approved. Its stock declaration is compared by itself."""
        try:
            for target in linked(self.s, row):
                if target.kind != "availability":
                    eligible(self.s, target, self.at, {})
        except HTTPException as refused:
            return "record_hidden" if refused.status_code == 404 and not self.s.approver else "record_lapsed"
        return None


def _finding(issue, state, post=None, record=None, item=None, row=None):
    return {"issue": issue, "state": state, "post": post, "record": record, "item": item,
            "revision": {"id": row.id, "subject": row.subject, "revision": row.revision} if row else None}


def _listed(values):
    values = list(dict.fromkeys(values))
    return " · ".join(values[:3]) + (" …" if len(values) > 3 else "")


def _claimed(s, records, price, name):
    """An approved public statement about these goods, or about any when the text names none, that says the same amount."""
    for row, about, prices in records.statements:
        if (name is None or about & records.names[name]) and any(
                (p["value"], p["currency"]) == (price["value"], price["currency"]) and price["unit"] in (None, p["unit"]) for p in prices) and display(s, row):
            return row
    return None


def _price(s, records, price, name):
    offers = [row for row in records.of("offer", name) if row.data.get("price")]
    public = [row for row in offers if row.visibility == "public"]
    fits = [(_fit(price, row.data["price"]), row) for row in public]
    current = [(fit, row) for fit, row in fits if records.state(row) == "approved"]
    fit, row = min(current, key=lambda pair: pair[0], default=(4, None))

    def say(issue, state, row=None, more=""):
        return _finding(issue, state, price["raw"], _shown(row.data["price"]) + more if row else None, records.item(row) if row else name and records.label[min(records.names[name])], row)

    if fit < 3:
        if broken := records.broken(row):
            return say(broken, "held", row)
        if name is None:
            return say("goods_unnamed", "ask", row)
        return say(("price_ok", "unit_unstated", "unit_unsure")[fit], "ask" if fit else "match", row)
    if claim := _claimed(s, records, price, name):
        return _finding("price_ok", "match", price["raw"], claim.data["assertion"]["wording"], name and records.label[min(records.names[name])], claim)
    if fit == 3:
        return say("unit_differs", "held", row)
    if current and name is not None and not price["other"]:
        return say("price_differs", "held", row) | {"record": _listed(_shown(r.data["price"]) for _, r in current)}
    if over := next((row for fit, row in fits if fit < 3 and records.state(row) == "expired"), None):
        return say("price_expired", "held", over, f", hết hạn {_day(_last_day(over.data))}")
    inside = next((row for row in offers if row.visibility == "internal" and _fit(price, row.data["price"]) < 3 and records.state(row) == "approved"), None)
    return say("record_not_public" if inside else "price_without_source", "held", inside)


def _written_day(value, near):
    """A date as the text means it: without a year the one nearest to the hour of the post, without a day the end of the month."""
    year, month, day = value
    found = []
    for y in [year] if year else [near.year - 1, near.year, near.year + 1]:
        try:
            found.append(date(y, month, day) if day else date(y + month // 12, month % 12 + 1, 1) - timedelta(days=1))
        except ValueError:
            continue
    return min(found, key=lambda d: abs(d - near), default=None)


def _terms(records, text, near, priced_expired):
    """The last day of an offer and the promotion the text speaks of. A day counts only beside a price or a promotion."""
    promotion = PROMOTION.search(text.text)
    if not promotion and not text.prices:
        return
    for at, value, raw in text.last_days:
        day, about = _written_day(value, near), text.about(at)
        dated = [row for row in records.of("offer", about) if row.visibility == "public" and row.data.get("valid_until") and records.state(row) == "approved"]
        row = next((row for row in dated if _last_day(row.data) == day), dated[0] if dated else None)
        record = _listed(_day(_last_day(r.data)) for r in dated) or None
        if day and day < near:
            yield _finding("day_passed", "held", raw, record, row and records.item(row), row)
        elif not dated:
            yield _finding("day_without_record", "ask", raw)
        elif _last_day(row.data) == day:
            yield _finding("day_ok", "match", raw, _day(day), records.item(row), row)
        else:
            yield _finding("day_differs", "held", raw, record, records.item(row), row)
    if not promotion:
        return
    for name, (words, sure) in text.promoted().items():  # each goods by itself: an offer that runs says nothing about another one
        dated = [row for row in records.of("offer", name) if row.visibility == "public" and row.data.get("valid_until")]
        running = [row for row in dated if records.state(row) == "approved"]
        over = [row for row in dated if records.state(row) == "expired"]
        if running and sure:
            yield _finding("promotion_ok", "match", words, "đến hết " + _day(_last_day(running[0].data)), records.item(running[0]), running[0])
        elif over and not running and name not in priced_expired:
            row = max(over, key=lambda row: _last_day(row.data))
            yield _finding("promotion_over", "held" if sure else "ask", words, "hết hạn " + _day(_last_day(row.data)), records.item(row), row)
        elif not dated and sure:
            yield _finding("promotion_without_record", "ask", words)
    for share in re.findall(r"(?<!\w)giảm (?:đến |tới )?\d+(?:[.,]\d+)? ?%", text.text, re.I):
        yield _finding("promotion_amount", "ask", share)


STOCK = {"available": "còn hàng", "unavailable": "hết hàng"}


def _stock(records, text):
    said = [(m.start(), m[0], status) for pattern, status in ((SOLD_OUT, "unavailable"), (IN_STOCK, "available")) for m in pattern.finditer(text.text)]

    def declared(name):
        rows = [row for row in records.of("availability", name) if row.visibility == "public"]
        # A declaration of stock is short-lived, so it is read as of now: the card is opened again before the post goes out.
        return [row for row in rows if records.state(row, records.at) == "approved" and row.data["status"] in STOCK and parse_time(row.data["observed_at"]) <= records.at]

    for at, raw, status in said:
        name = text.about(at)
        rows = declared(name) if name else []
        same = [row for row in rows if row.data["status"] == status]
        row = (same or rows or [None])[0]
        issue, state = (("stock_without_record", "ask") if not rows else ("stock_differs", "held") if not same else
                        ("stock_partly", "ask") if len(same) < len(rows) else ("stock_ok", "match"))
        yield _finding(issue, state, raw, _listed(STOCK[r.data["status"]] for r in rows) or None, records.item(row) if row else None, row)
    told = {text.about(at) for at, _, _ in said}
    for name in dict.fromkeys(name for _, name in text.names if name not in told):
        rows = declared(name)
        if rows and all(row.data["status"] == "unavailable" for row in rows):
            yield _finding("stock_out_unsaid", "ask", None, STOCK["unavailable"], records.item(rows[0]), rows[0])


def record_findings(s, card, at):
    """What the text says about price, unit, last day and stock, against the records at the hour the post goes out."""
    when = max(at, parse_time(card["publish_at"])) if card.get("publish_at") else at
    records = Records(s, at, when)
    text = Text(card, sorted(records.names, key=len, reverse=True))
    prices = {(price["raw"], price["other"], name): price for price in text.prices for name in [text.about(price["at"])]}
    found = [_price(s, records, price, name) for (_, _, name), price in prices.items()]
    expired = {name for (_, _, name), row in zip(prices, found, strict=True) if row["issue"] == "price_expired"}
    found += [_finding("maybe_price", "ask", raw) for raw in text.doubts]
    found += _terms(records, text, when.astimezone(ZONE).date(), expired)
    found += _stock(records, text)
    return [row for n, row in enumerate(found) if row not in found[:n]]


def _subject(card):
    return digest(canonical({k: card[k] for k in ("channel", "title", "text")}))


def _said(s, card_id, subject):
    """The newest answer and pass for each rule, for exactly this text and this reading of the rule."""
    query = s.query(Record).where(Record.operation.in_(OPS), Record.result["card_id"].as_string() == card_id)
    answers, passes = {}, {}
    for row in sorted((r.result for r in s.db.scalars(query)), key=lambda r: r["at"]):
        if row["digest"] == subject:
            for rule, answer in row.get("answers", {}).items():
                answers[rule, answer["read_on"]] = {"answer": answer["answer"], "by": row["by"], "at": row["at"]}
            if "rule" in row:
                passes[row["rule"], row["read_on"]] = {k: row[k] for k in ("reason", "by", "at")}
    return answers, passes


def rule_findings(card, answers, passes, today):
    """Each rule of the channel with its state. A rule past its date is never «met»; what breaks it still holds the post."""
    for rule in RULES:
        if rule["channel"] != card["channel"]:
            continue
        key, late = (rule["id"], rule["read_on"]), today >= date.fromisoformat(rule["reread_on"])
        answer = answers.get(key)
        measured = MEASURED[rule["topic"]](card) if rule["topic"] in MEASURED else None
        state = ("met" if measured <= rule["max"] else "not_met") if measured is not None else answer["answer"] if answer else "ask"
        broken = state == "not_met"
        yield {**rule, "by_machine": measured is not None, "measured": measured, "answer": answer, "reread": late, "pass": passes.get(key) if broken else None,
               "state": "passed" if broken and key in passes else "reread" if late and not broken else state}


def check(s, card, at):
    subject = _subject(card)
    answers, passes = _said(s, card["card_id"], subject)
    records, rules = record_findings(s, card, at), list(rule_findings(card, answers, passes, at.astimezone(ZONE).date()))
    last = max((r["answer"] for r in rules if r["answer"]), key=lambda a: a["at"], default=None)
    return {"card_id": card["card_id"], "digest": subject, "as_of": stamp(at), "checked": last and {"by": last["by"], "at": last["at"]},
            "held": any(r["state"] == "held" for r in records) or any(r["state"] == "not_met" for r in rules),
            "open": sum(r["state"] in ("ask", "reread") for r in [*records, *rules]), "records": records, "rules": rules,
            "labels": {"advertising": ad_notice.notice("statement", card["text"]), "ai_named": bool(AI_NOTICE.search(comparable(card["text"])))}}


def stop_held(s, card, at):
    """The guard of the post board: a held post gets no hour."""
    if check(s, card, at)["held"]:
        conflict("The post is held by the checks before it goes out")


def _card(s, card_id):
    return cards(s, card_id).get(card_id) or missing()


def _seen(s, card_id, body):
    card = _card(s, card_id)
    if _subject(card) != body.digest:
        conflict("The post changed since you read it")
    return card


@router.get("/check")
def read_check(card_id: str, s=Depends(reader)):
    return check(s, _card(s, card_id), s.now())


@router.post("/checks")
def answer_check(card_id: str, body: Answers, s=Depends(writer)):
    def make(at):
        card = _seen(s, card_id, body)
        asked = {r["id"]: r["read_on"] for r in RULES if r["channel"] == card["channel"] and r["topic"] not in MEASURED}
        if set(body.answers) - set(asked):
            conflict("This question is not one of this post")
        return {"card_id": card_id, "digest": body.digest, "answers": {rule: {"answer": said, "read_on": asked[rule]} for rule, said in body.answers.items()},
                "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(CHECK, body, make, target=card_id)


@router.post("/check-passes")
def pass_reminder(card_id: str, body: Pass, s=Depends(writer)):
    if not s.approver:
        missing()

    def make(at):
        broken = {r["id"]: r["read_on"] for r in check(s, _seen(s, card_id, body), at)["rules"] if r["state"] == "not_met"}
        if body.rule not in broken:
            conflict("Only a platform reminder that holds this post is passed")
        return {"card_id": card_id, "digest": body.digest, "rule": body.rule, "read_on": broken[body.rule], "reason": body.reason,
                "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(PASS, body, make, target=card_id)
