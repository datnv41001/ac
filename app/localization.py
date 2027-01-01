"""The translation of an approved text into another locale, with an optional change of units (MKT-20).

A person writes the translation; no model is called. The product reads both texts line by line and names every price, currency,
quantity, date, audience and qualifier that was lost, changed or added. A translation with a finding is never handed over, and a
clean one is handed over by another approver. A price is never converted: amount, currency and the unit it is charged per stay."""
import re
import unicodedata
from bisect import bisect
from decimal import Decimal
from fractions import Fraction
from itertools import zip_longest
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased

from .c3_projection import unpack
from .campaign_planner import KINDS, campaign_store, selection
from .database import get_db
from .delivery import lock_document
from .knowledge_contracts import Input, Key, Note, Ref
from .knowledge_models import KnowledgeCommand
from .knowledge_store import canonical, conflict, digest, missing
from .models import Brand, Campaign, Client, Deliverable, User, new_id
from .workforce_models import WorkforceRun
from .product_guide_studio import check_document, subject_runs
from .revision_qa import content_digest
from .c3_boundaries import bound_run, run_for
from .security import current_user, require_tenant

router = APIRouter(prefix="/api/tenants/{tenant_id}/deliverables/{did}/localizations", tags=["Localization"])
MADE, SENT = "localization", "localization_handover"
ROUNDING = ("Exact factor, rounded half up once to two decimals, below one to three digits. "
            "A price, and what stands after a per sign, is never converted.")
SHA256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]

# Unit: what it measures, its exact size in the base unit, the Vietnamese and the English way to write it.
MEASURES = {
    "kg": ("mass", "1", "kg|ki-?lô-?gam", "kg|kilograms?|kilos?"), "g": ("mass", "0.001", "(?-i:g)|gam", "(?-i:g)|grams?"),
    "tonne": ("mass", "1000", "tấn", "tonnes?|metric tons?"), "lb": ("mass", "0.45359237", "lb|pound|pao", "lbs?|pounds?"),
    "oz": ("mass", "0.028349523125", "oz|ounce|ao-?xơ", "oz|ounces?"),
    "m²": ("area", "1", "m2|mét vuông", "m2|sq m|square met(?:er|re)s?"),
    "sq ft": ("area", "0.09290304", "ft2|sq ft|foot vuông|feet vuông", r"ft2|sq\.? ?ft|square (?:feet|foot)"),
    "ha": ("area", "10000", "ha|héc-?ta", "ha|hectares?"), "acre": ("area", "4046.8564224", "acre|mẫu Anh", "acres?"),
    "m³": ("volume", "1000", "m3|mét khối", "m3|cubic met(?:er|re)s?"), "cu ft": ("volume", "28.316846592", "ft3|feet khối|foot khối", r"ft3|cu\.? ?ft|cubic (?:feet|foot)"),
    "L": ("volume", "1", "l|lít", "l|lit(?:er|re)s?"), "ml": ("volume", "0.001", "ml|mi-?li-?lít", "ml|millilit(?:er|re)s?"),
    "gal": ("volume", "3.785411784", "gallon|ga-?lông", "gal|gallons?"), "fl oz": ("volume", "0.0295735295625", "fl oz", r"fl\.? oz|fluid ounces?"),
    "km": ("length", "1000", "km|ki-?lô-?mét", "km|kilomet(?:er|re)s?"), "m": ("length", "1", "(?-i:m)|mét", "(?-i:m)|met(?:er|re)s?"),
    "cm": ("length", "0.01", "cm", "cm|centimet(?:er|re)s?"), "mm": ("length", "0.001", "mm", "mm|millimet(?:er|re)s?"),
    "mile": ("length", "1609.344", "dặm|mile", "mi|miles?"), "ft": ("length", "0.3048", "ft|foot|feet", "ft|foot|feet"), "in": ("length", "0.0254", "inch|in-?sơ", "inch(?:es)?"),
    "minute": ("time", "1", "phút", "minutes?"), "hour": ("time", "60", "giờ|h", "hours?|hrs?|h"), "day": ("time", "1440", "ngày", "days?"),
    "week": ("time", "10080", "tuần", "weeks?"), "month": ("calendar", "1", "tháng", "months?"), "year": ("calendar", "12", "năm", "years?"),
    "%": ("share", "1", "%|phần trăm", "%|per ?cent"), "°C": ("celsius", "1", "°c|độ c", "°c|degrees? c(?:elsius)?"),
    "°F": ("fahrenheit", "1", "°f|độ f", "°f|degrees? f(?:ahrenheit)?"),
}
COUNTED = {"box": ("hộp", "box(?:es)?"), "panel": ("tấm", "panels?|sheets?|boards?"), "portion": ("suất|khẩu phần", "portions?|servings?"),
           "bottle": ("chai", "bottles?"), "bag": ("túi|bao", "bags?|sacks?"), "set": ("bộ", "sets?|kits?"), "pack": ("gói", "packs?|packages?"),
           "machine": ("máy", "machines?"), "piece": ("chiếc|cái", "pieces?"), "service": ("dịch vụ", "services?"),
           "participant": ("người", "persons?|people|participants?"), "visit": ("lượt|lần", "visits?")}
DOLLARS = {"AUD": "Úc", "CAD": "Canada", "SGD": "Sing(?:apore)?"}
CURRENCY = {"VND": "VND|VNĐ|₫|đồng|đ|dong",
            "USD": rf"USD|US\$|\$|đô la(?: Mỹ)?(?! (?:{'|'.join(DOLLARS.values())}|Hồng Kông|Đài Loan|New Zealand))|(?:US )?dollars?", "EUR": "EUR|€|euros?", "JPY": "JPY|¥|yên|yen",
            "GBP": "GBP|£", "AUD": rf"AUD|A\$|đô la {DOLLARS['AUD']}|Australian dollars?", "CAD": rf"CAD|C\$|đô la {DOLLARS['CAD']}|Canadian dollars?",
            "SGD": rf"SGD|S\$|đô la {DOLLARS['SGD']}|Singapore dollars?", "THB": "THB|฿|baht",
            "CNY": "CNY|RMB|nhân dân tệ|yuan", "KRW": r"KRW|₩|won(?! ?\d)"}
SCALE = {3: "nghìn|ngàn|thousand|k", 6: "triệu|tr|million", 9: "tỷ|tỉ|billion|bn"}
MONTHS = "jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
ISO = r"(?P<y>\d{4})-(?P<m>\d\d)-(?P<d>\d\d)"
DATES = {
    "vi-VN": (ISO, r"(?P<d>\d{1,2})[/.-](?P<m>\d{1,2})[/.-](?P<y>\d{4})", r"(?P<d>\d{1,2}) tháng (?P<m>\d{1,2})(?!\d| ngày)(?: ?(?:năm |/)(?P<y>\d{4}))?",
              r"tháng (?P<m>\d{1,2}) ?(?:năm |/)(?P<y>\d{4})", r"(?:ngày|đến|hết|từ|trước) (?P<d>\d{1,2})/(?P<m>\d{1,2})"),
    "en-US": (ISO, r"(?P<m>\d{1,2})/(?P<d>\d{1,2})/(?P<y>\d{4})", rf"(?P<m>{MONTHS})\.? (?P<d>\d{{1,2}})(?:st|nd|rd|th)?(?:,? (?P<y>\d{{4}}))?",
              rf"(?P<d>\d{{1,2}})(?:st|nd|rd|th)? (?P<m>{MONTHS})(?:,? (?P<y>\d{{4}}))?", rf"(?P<m>{MONTHS}),? (?P<y>\d{{4}})",
              r"(?:on|by|until|till|through|before|from|to) (?P<m>\d{1,2})/(?P<d>\d{1,2})"),
}
TAX = {"vi-VN": r"(?:\d+ ?% )?(?:thuế|vat)", "en-US": r"(?:\d+ ?% )?(?:sales )?(?:tax(?:es)?|vat)"}
# Words that carry a condition or a buyer whether or not the brief lists them; an earlier row wins over a later one.
WORDS = (
    ("qualifier", "tax excluded", rf"chưa(?:(?: bao)? gồm| có| tính)? {TAX['vi-VN']}|không(?:(?: bao)? gồm| có| tính) {TAX['vi-VN']}|(?:trước|cộng|\+) ?{TAX['vi-VN']}",
     rf"{TAX['en-US']}(?: is| are)? (?:not (?:yet )?included|excluded|extra)|(?:exclud(?:es|ing)|excl\.?|not includ(?:e|ing)|before|plus|\+|without) ?{TAX['en-US']}"),
    ("qualifier", "tax included", rf"(?:gồm(?: cả)?|có|đã tính|sau) {TAX['vi-VN']}",
     rf"{TAX['en-US']}(?: is| are)? included|(?:includ(?:es|ing)|incl\.?|inclusive of|with|after) {TAX['en-US']}"),
    ("qualifier", "maximum", "tối đa(?! h[oó]a)|nhiều nhất|không (?:vượt )?quá|lên (?:đến|tới)|trở xuống", "maximum|at most|up to|no more than|or (?:less|fewer)"),
    ("qualifier", "minimum", "tối thiểu|ít nhất|trở lên|không (?:dưới|ít hơn)", "minimum|at least|no (?:less|fewer) than|(?:or|and) (?:more|above|over|up)"),
    ("audience", "retail", "(?:bán|khách|khách hàng|giá|mua) lẻ", "retail(?:ers?)?"),
    ("audience", "wholesale", "(?:bán|khách|khách hàng|giá|mua) (?:sỉ|buôn)", "wholesale(?:rs?)?"),
    # From here on a word counts only directly before a number: «from 5 boxes», not «from our workshop».
    ("qualifier", "minimum", "từ", "from|starting (?:at|from)"), ("qualifier", "about", "khoảng|xấp xỉ|gần", "about|around|approximately|roughly|nearly|almost"),
    ("qualifier", "over", "hơn|trên(?! (?:một|mỗi|1 (?!nghìn|ngàn|triệu|tr|tỷ|tỉ)))", "over|above|more than"), ("qualifier", "under", "dưới", "under|below|less than|fewer than"),
)
BEFORE_NUMBER = 6
NEGATIVE = {"vi-VN": "không|chưa|chẳng|đừng|(?<!khấu )trừ", "en-US": r"not?|never|without|except|exclud\w+|cannot|non|unless|\w+n't"}
ONLY = {"vi-VN": "chỉ|duy nhất", "en-US": "only|solely|exclusively"}
NUM = r"\d+(?:[.,]\d+)*"


def word(pattern):
    return rf"(?<!\w)(?:{pattern})(?!\w)"


def named(table, written):
    return next((code for code, pattern in table.items() if written and re.fullmatch(pattern, written, re.I)), None)


def units_of(locale):
    side = 0 if locale == "vi-VN" else 1
    return {code: row[2 + side] for code, row in MEASURES.items()} | {code: row[side] for code, row in COUNTED.items()}


def number_pattern(locale):
    money, units = "|".join(CURRENCY.values()), "|".join(units_of(locale).values())
    return re.compile(
        rf"(?:(?<!\w)(?P<pre>{money}) ?)?(?P<sign>(?<!\S)[-−])?(?P<num>{NUM})(?: ?(?P<scale>{'|'.join(SCALE.values())})(?!\w))?"
        rf"(?:[ -]?(?P<suf>{money}|{units})(?!\w))?(?: ?(?:/|(?:mỗi|một|per|an?|each|every)(?!\w)) ?(?P<many>{NUM})? ?(?P<per>{units})(?!\w)"
        r"| ?(?:/|(?:mỗi|per|each|every)(?!\w)) ?(?P<odd>[^\W\d]+))?", re.I)


NUMBER = {locale: number_pattern(locale) for locale in DATES}
WRITTEN = {locale: [(kind, meaning, re.compile(word(row[side]), re.I)) for kind, meaning, *row in WORDS] for side, locale in enumerate(("vi-VN", "en-US"))}


def clean(text):
    return " ".join("".join(c for c in unicodedata.normalize("NFKC", text) if unicodedata.category(c) != "Cf").split())


def amount(raw, locale, approved=False):
    """The value of a number written in the form of its locale; anything else stays the raw text and equals no value. An approved
    text may also write «2.5» for «2,5», which no locale reads as a thousand."""
    if len(raw) > 24:
        return raw
    group, point = (".", ",") if locale == "vi-VN" else (",", ".")
    whole = re.fullmatch(rf"(?:\d{{1,3}}(?:\{group}\d{{3}})+|\d+)(?:\{point}\d+)?", raw)
    if approved and re.fullmatch(rf"\d+\{group}\d{{1,2}}", raw):
        return Decimal(raw.replace(group, "."))
    return Decimal(raw.replace(group, "").replace(point, ".")) if whole else raw


def read(line, locale, approved=False):
    """The dates, prices and quantities of one line in reading order: kind, value, how it is written, start and end."""
    found, rest = [], line

    def date(match):
        part = match.groupdict()
        month = part["m"] if part["m"].isdigit() else 1 + "jan feb mar apr may jun jul aug sep oct nov dec".split().index(part["m"][:3].lower())
        year, month, day = (int(v) if v else None for v in (part.get("y"), month, part.get("d")))
        real = 1 <= month <= 12 and (day is None or 1 <= day <= 31)
        found.append((match.start(), "date", (year, month, day) if real else match[0], match[0], match.start(), match.end()))
        return "\0" * len(match[0])

    for pattern in DATES[locale]:
        rest = re.sub(rf"(?<![\w/.,-]){pattern}(?![\w/]|[.,-]\d)", date, rest, flags=re.I)
    units, later = units_of(locale), None
    for m in reversed(list(NUMBER[locale].finditer(rest))):
        value, scale = amount(m["num"], locale, approved), named(SCALE, m["scale"])
        money = "/".join(sorted({c for c in (named(CURRENCY, m["pre"]), named(CURRENCY, m["suf"])) if c}))
        what, basis = money or named(units, m["suf"]) or "?", (1 if m["per"] or m["odd"] else None, named(units, m["per"]) or ("?" if m["odd"] else None))
        if m["many"]:
            basis = amount(m["many"], locale, approved), basis[1]
        # «2-3 hours» and «500-760 thousand VND»: the first number of a range takes what stands after the second one.
        if later and what == "?" and basis[1] is None and re.fullmatch(r" ?(?:[-–—~]|đến|tới|to) ?", rest[m.end():later[0]], re.I):
            what, basis, scale = later[1], later[2], scale or later[3]
        later = m.start(), what, basis, scale
        if isinstance(value, Decimal):
            value = value.scaleb(scale or 0) * (-1 if m["sign"] else 1)
            value = m["num"] if what in ("VND", "JPY") and value != value.to_integral_value() else value  # these currencies have no fraction
        kind = "price" if set(what.split("/")) <= set(CURRENCY) else "quantity"
        found.append((m.start(), kind, (value, what, *basis), m[0], m.start(), m.end()))
    rest = NUMBER[locale].sub(lambda m: "\0" * len(m[0]), rest)
    for m in re.finditer(word(f"(?:{'|'.join(SCALE.values())}) (?:{'|'.join(CURRENCY.values())})"), rest, re.I):
        found.append((m.start(), "price", "in words: " + m[0], m[0], m.start(), m.end()))
    for m in re.finditer(rf"(?<!\w)(?:{'|'.join(CURRENCY)}|₫|€|£|\$)(?!\w)", rest):
        found.append((m.start(), "currency", named(CURRENCY, m[0]), m[0], m.start(), m.end()))
    return [row[1:] for row in sorted(found, key=lambda row: row[0])]


def convert(value, unit, target):
    exact = Fraction(value) * Fraction(MEASURES[unit][1]) / Fraction(MEASURES[target][1])
    places = next(n for n in range(2, 99) if not exact or abs(exact) * 10 ** n >= 100)
    return Decimal(int((abs(exact) * 10 ** places * 2 + 1) // 2) * (-1 if exact < 0 else 1)).scaleb(-places)


def phrase(text):
    return clean(text or "").rstrip(".!? ")


def meanings(line, locale, phrases, numbers):
    """The audience and the qualifiers of one line: the approved terms by their agreed phrase, then the fixed words. Each keeps its
    negation, its «only», and which number it stands with: a price for tax, buyers and terms, any number for a limit."""
    def found(m, kind, meaning, text, among, says, own):
        before, after = (re.split(r"[.,;:!?()]", part) for part in (text[max(0, m.start() - 200):m.start()], text[m.end():m.end() + 200]))
        around = " ".join([*before[-1].split()[-3:], own, *after[0].split()[:3]])

        def far(place):
            start, end = among[place][3:]
            gap = line[m.end():start] if start >= m.end() else line[end:m.start()]
            return len(re.findall(r"[.,;:!?()]", gap)), len(gap), start < m.start()

        following = bisect(among, m.start(), key=lambda row: row[3])
        near = min((n for n in (following - 1, following) if 0 <= n < len(among)), key=far, default=None)
        place = None if near is None else (among[near][0], ranks[among[near][3]])
        return m.start(), kind, (meaning, *(t in says and bool(re.search(word(t[locale]), around, re.I)) for t in (NEGATIVE, ONLY)), place), \
            m[0] + (f" [{among[near][2]}]" if near is not None else "")

    prices, terms = [n for n in numbers if n[0] == "price"], sorted(phrases.items(), key=lambda item: -len(item[1]))
    quantities = [n for n in numbers if n[0] != "price"]
    rows, rest, limits, ranks = [], line, set(), {n[3]: rank for side in (prices, quantities) for rank, n in enumerate(side)}
    for m in re.finditer(word("|".join(f"({re.escape(text)})" for _, text in terms)), line, re.I) if terms else ():
        rows.append(found(m, *terms[m.lastindex - 1][0], line, prices, (NEGATIVE, ONLY), m[0]))
    for n, (kind, meaning, pattern) in enumerate(WRITTEN[locale]):
        for m in pattern.finditer(rest):
            if n < BEFORE_NUMBER or m.end() + 1 in ranks:
                limit = kind == "qualifier" and not meaning.startswith("tax")
                says = (NEGATIVE, ONLY) if kind == "audience" else (NEGATIVE,) if limit else ()
                row = found(m, kind, meaning, rest, numbers if limit else prices, says, "")
                if row[2] not in limits:
                    rows.append(row)
                if limit:
                    limits.add(row[2])  # «từ 5 hộp trở lên» is one minimum, said twice
        rest = pattern.sub(lambda m: "\0" * len(m[0]), rest)
    return [row[1:] for row in sorted(rows, key=lambda row: row[0])]


def same(kind, approved, found):
    if kind in ("audience", "qualifier"):
        return approved[:2] == found[:2] and approved[2] <= found[2] and approved[3] == found[3]  # «only» may be added, never dropped
    if not isinstance(approved, tuple) or not isinstance(found, tuple) or kind == "date":
        return approved == found
    # «10 ván» and «10 planks»: a counted noun this table does not know agrees with any counted noun, never with a measure.
    return all(a == b or {a, b} == {"?"} | ({a, b} & set(COUNTED)) for a, b in zip(approved, found))


def compare(kind, line, approved, found):
    def finding(problem, a, b, name=kind):
        return {"line": line, "kind": name, "problem": problem, "approved": a, "found": b}

    left, lost = list(found), []
    for item in approved:
        hit = next((f for f in left[:40] if f[1] == item[1]), None) or next((f for f in left[:40] if same(kind, item[1], f[1])), None)
        if hit:
            left.remove(hit)
        else:
            lost.append(item)
    if not lost and not left and kind != "qualifier" and not all(same(kind, a[1], b[1]) for a, b in zip(approved, found)):
        # The same prices in another order would belong to another audience.
        yield finding("order", *(" … ".join(row[2] for row in rows) for rows in (approved, found)))
    for a, b in zip_longest(lost, left):
        swapped = a and b and kind == "price" and a[1][0] == b[1][0] and a[1][1] != b[1][1]
        yield finding("changed" if a and b else "lost" if a else "added", a and a[2], b and b[2], "currency" if swapped else kind)


def required(projection):
    """The audience and every qualifier or price condition of the approved brief, each once."""
    facts = projection["facts"]
    wordings = [q for f in facts for q in [*f.get("qualifiers", []), *(f.get("price") or {}).get("conditions", [])]]
    return {projection["audience"]: "audience", **{q: "qualifier" for q in wordings if q != projection["audience"]}}


def check(approved, translated, locales, units, needed, terms):
    """Every finding between an approved text and its translation, the conversions, the approved terms the text does not state, and
    the numbers whose noun this product cannot read, which a person compares."""
    sides, findings, unstated, conversions, by_hand = [[clean(row) for row in text.splitlines() if row.strip()] for text in (approved, translated)], [], [], [], []
    if len(sides[0]) != len(sides[1]):
        findings.append({"line": None, "kind": "text", "problem": "lines", "approved": str(len(sides[0])), "found": str(len(sides[1]))})
        sides = [[" ".join(side)] for side in sides]
    phrases, agreed, whole = ({}, {}), [], " ".join(sides[0])
    for wording, kind in needed.items():
        term = terms.get(wording)
        verbatim = re.search(word(re.escape(phrase(wording))), whole, re.I)
        source, target = phrase(wording) if verbatim else phrase(term and term.source), phrase(term and term.target)
        if term and not source and not target:
            unstated.append(wording)
        elif not term or not source or not re.search(word(re.escape(source)), whole, re.I):
            findings.append({"line": None, "kind": kind, "problem": "unaccounted", "approved": wording, "found": term and (term.source or term.target)})
        elif not target:
            findings.append({"line": None, "kind": kind, "problem": "lost", "approved": wording, "found": None})
        elif (source.casefold(), target.casefold()) in agreed:
            continue  # another spelling of the same condition
        elif any(value.casefold() in side for value, side in zip((source, target), zip(*agreed))):
            findings.append({"line": None, "kind": kind, "problem": "ambiguous", "approved": wording, "found": target})
        else:
            phrases[0][kind, wording], phrases[1][kind, wording] = source, target
            agreed.append((source.casefold(), target.casefold()))
    for number, (old, new) in enumerate(zip(*sides), 1):
        want, got = read(old, locales[0], approved=True), read(new, locales[1])
        for i, (kind, value, written, *place) in enumerate(want):
            if kind == "quantity" and value[1] in units and isinstance(value[0], Decimal):
                result = convert(value[0], value[1], units[value[1]])
                want[i] = kind, (result, units[value[1]], *value[2:]), written, *place
                conversions.append({"line": number, "written": written, "value": format(result.normalize(), "f"), "unit": units[value[1]]})
        numbers = [[row for row in side if row[0] in ("price", "quantity") and isinstance(row[1], tuple)] for side in (want, got)]
        for a, b in zip(*numbers):
            nouns = [line[row[3]:row[4]] + ("" if row[1][3] else re.match(r"(?: [^\W\d]+)?", line[row[4]:])[0]) for line, row in ((old, a), (new, b))]
            if "?" in (a[1][3], b[1][3]) or "?" in (a[1][1], b[1][1]) and nouns != [a[2], b[2]]:
                by_hand.append({"line": number, "approved": nouns[0], "found": nouns[1]})
        want, got = want + meanings(old, locales[0], phrases[0], numbers[0]), got + meanings(new, locales[1], phrases[1], numbers[1])
        for kind in ("price", "currency", "quantity", "date", "audience", "qualifier"):
            findings += compare(kind, number, *([row for row in side if row[0] == kind] for side in (want, got)))
    return findings, conversions, unstated, by_hand


class Term(Input):
    approved: Note
    source: Note | None = None  # how the approved text says it, when it does not repeat the approved wording
    target: Note | None = None


class Translation(Input):
    key: Key
    manifest_id: Ref
    expected_content_digest: SHA256
    target_locale: Literal["vi-VN", "en-US"]
    units: Annotated[dict[str, str], Field(max_length=8)] = Field(default_factory=dict)
    title: Annotated[str, Field(min_length=2, max_length=160)]
    text: Annotated[str, Field(min_length=1, max_length=30000)]
    terms: Annotated[list[Term], Field(max_length=60)]

    @model_validator(mode="after")
    def convertible(self):
        for unit, target in self.units.items():
            if unit == target or unit not in MEASURES or target not in MEASURES or MEASURES[unit][0] != MEASURES[target][0]:
                raise ValueError(f"No conversion from {unit} to {target}")
        if len({t.approved for t in self.terms}) != len(self.terms):
            raise ValueError("Give each approved term once")
        if any("\0" in (text or "") for text in (self.key, self.title, self.text, *(v for t in self.terms for v in (t.source, t.target)))):
            raise ValueError("A text cannot hold a NUL character")
        return self


class Handover(Input):
    key: Key
    expected_digest: SHA256
    confirm_unstated: Annotated[list[Note], Field(max_length=60)]


def _open(db, user, tenant_id, did, *, write):
    require_tenant(db, user, tenant_id, "editor" if write else "viewer")
    if write:
        lock_document(db, did)
    doc = db.scalar(select(Deliverable).filter_by(tenant_id=tenant_id, id=did))
    if doc is None:
        missing()
    store = campaign_store(db, user, tenant_id, doc.campaign_id, write=write)
    if check_document(db, user, doc):
        conflict("An internal guide has no translation for handover")
    return store, doc


def _rows(store, did):
    """The translations of one deliverable, oldest first, each with its state as it stands now."""
    kept = store.db.scalars(store.query(KnowledgeCommand).where(
        KnowledgeCommand.operation.in_((MADE, SENT)), KnowledgeCommand.result["deliverable_id"].as_string() == did)).all()
    sent = {r.result["id"] for r in kept if r.operation == SENT}
    # Time first: an editor counts only the revisions they may see, so two rows can hold the same number.
    rows = [r.result for r in sorted((r for r in kept if r.operation == MADE), key=lambda r: (r.effective_at, r.result["revision"], r.id))]
    newest = {row["target"]["locale"]: row["id"] for row in rows}
    return [{**row, "state": "handed_over" if row["id"] in sent else row["state"] if row["id"] in newest.values() else "superseded"} for row in rows]


def _source(store, doc, manifest_id, expected, *, lock_target=True, batch=None):
    """The approved revision of the text and the approved brief it is checked against, both as they stand now."""
    preview = doc.content.get("client_preview") or ""
    if not preview.strip():
        conflict("This deliverable has no text to translate")
    current = content_digest(doc.title, preview)
    if doc.status not in ("approved", "shared") or doc.qa_approved_revision != doc.qa_revision or doc.qa_approved_digest != current:
        conflict("Only an approved text can be translated")
    if current != expected:
        raise HTTPException(412, "The approved text changed. Reload it and translate the current revision.")
    run = run_for(store.db, doc) if batch is None else batch.runs.get(doc.id)
    if run and run.knowledge["c3_manifest"]["id"] != manifest_id:
        conflict("Use the manifest this text was written from")
    if batch is not None:
        assert not lock_target and store.approver
        snap, _, projection = batch.brief(store, doc.campaign_id, manifest_id)
        return snap, projection
    if store.approver:
        snap, _, projection = selection(store, doc.campaign_id, manifest_id, stage="qa", lock_target=lock_target)
        return snap, projection
    # PostgreSQL shows the recipient's membership to approvers only, so an editor translates against the pinned brief.
    # The approver who hands the translation over runs the full check above; a stale brief stops there.
    snap, body = unpack(store, manifest_id)
    if snap.campaign_id != doc.campaign_id or body["options"]["workflow"] not in KINDS:
        missing()
    return snap, body["projection"]


@router.get("")
def localizations(tenant_id: str, did: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store, _ = _open(db, user, tenant_id, did, write=False)
    return _rows(store, did)


@router.post("", status_code=201)
def submit_translation(tenant_id: str, did: str, body: Translation, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store, doc = _open(db, user, tenant_id, did, write=True)

    def make(_):
        snap, projection = _source(store, doc, body.manifest_id, body.expected_content_digest)
        locale, needed, terms = projection["locale"], required(projection), {t.approved: t for t in body.terms}
        if locale not in DATES or locale == body.target_locale:
            conflict("Choose the other supported locale: vi-VN or en-US")
        if set(terms) - set(needed):
            raise HTTPException(422, "A term must repeat the audience or a qualifier of the approved brief")
        findings, conversions, unstated, by_hand = check(f"{doc.title}\n{doc.content['client_preview']}", f"{body.title}\n{body.text}",
                                                (locale, body.target_locale), body.units, needed, terms)
        row = {"id": new_id(), "deliverable_id": did, "revision": len(_rows(store, did)) + 1, "state": "blocked" if findings else "ready",
               "source": {"locale": locale, "digest": body.expected_content_digest, "qa_revision": doc.qa_revision, "manifest_id": snap.id, "manifest_digest": snap.digest},
               "target": {"locale": body.target_locale, "title": body.title, "text": body.text}, "terms": [t.model_dump() for t in body.terms],
               "findings": findings, "compare_by_hand": by_hand, "unstated": unstated, "conversions": conversions, "rounding": ROUNDING, "translator": store.actor}
        return {**row, "digest": digest(canonical(row))}, snap.visibility, None

    return store.command(MADE, body, make, target=did)


def _check_handover(store, doc, row, *, body: Handover | None, batch=None):
    """Only POST supplies a confirmation and locks the source. Both paths recheck the current brief."""
    if body is not None and row["digest"] != body.expected_digest:
        conflict("The translation differs from the one you read. Reload it.")
    if row["findings"]:
        conflict("The translation cannot be handed over: " + "; ".join(
            f"{f['kind']} {f['problem']} ({f['approved'] or '-'} -> {f['found'] or '-'})" for f in row["findings"][:20]))
    if row["state"] in ("handed_over", "superseded"):
        conflict("Hand over the newest translation of this locale, once")
    if row["translator"] == store.actor:
        raise HTTPException(403, "Another approver must hand over your translation")
    if body is not None and sorted(body.confirm_unstated) != sorted(row["unstated"]):
        conflict("Confirm exactly the approved terms the text does not state: " + "; ".join(row["unstated"]))
    snap, _ = _source(store, doc, row["source"]["manifest_id"], row["source"]["digest"], lock_target=body is not None, batch=batch)
    if snap.digest != row["source"]["manifest_digest"]:
        conflict("The approved brief changed. Translate against the current one.")
    if doc.qa_revision != row["source"]["qa_revision"]:  # the same words approved again are another revision, as on the claim sheet
        raise HTTPException(412, "The approved text has a new revision. Translate the current one.")
    return snap


_EXCLUDED = (403, 404, 409, 412, 422)
QUEUE_PAGE = 10


class _QueueRead:
    """Request-local only. A shared brief check never substitutes for a document's own QA checks."""

    def __init__(self, db, tenant_id, ids):
        self.briefs = {}
        self.excluded = set(subject_runs(db, tenant_id, ids))
        self.runs = {}
        for run in db.scalars(select(WorkforceRun).where(WorkforceRun.tenant_id == tenant_id, WorkforceRun.deliverable_id.in_(ids))):
            if run.deliverable_id in self.runs:
                self.excluded.add(run.deliverable_id)
            self.runs[run.deliverable_id] = bound_run(run)

    def brief(self, store, campaign, manifest):
        key = campaign, manifest
        if key not in self.briefs:
            try:
                self.briefs[key] = selection(store, campaign, manifest, stage="qa", lock_target=False)
            except HTTPException as exc:
                if exc.status_code not in _EXCLUDED:
                    raise
                self.briefs[key] = None
        if self.briefs[key] is None:
            missing()
        return self.briefs[key]


def _pending_page(db, tenant, actor, client, locale, offset):
    # Rank before filtering: a newer blocked, self-authored or sent translation replaces its predecessor.
    record = KnowledgeCommand
    doc = Deliverable
    result = record.result
    did = result["deliverable_id"].as_string()
    language = result["target"]["locale"].as_string()
    rank = func.row_number().over(partition_by=(did, language),
                                  order_by=(record.effective_at.desc(), result["revision"].as_integer().desc(), record.id.desc()))
    latest = (select(record.id.label("command"), did.label("document"), language.label("locale"),
                     result["id"].as_string().label("translation"), rank.label("position"))
              .join_from(record, doc, (doc.id == did) & (doc.tenant_id == record.tenant_id))
              .join(Campaign, (Campaign.id == doc.campaign_id) & (Campaign.tenant_id == tenant))
              .join(Brand, (Brand.id == Campaign.brand_id) & (Brand.tenant_id == tenant))
              .where(record.tenant_id == tenant, record.operation == MADE, record.brand_id == Brand.id,
                     record.client_id == Brand.client_id, doc.status.in_(("approved", "shared"))))
    if client is not None:
        latest = latest.where(record.client_id == client)
    if locale is not None:
        latest = latest.where(language == locale)
    latest = latest.subquery()
    sent = aliased(record)
    handed = select(sent.id).where(sent.tenant_id == tenant, sent.operation == SENT, sent.client_id == record.client_id,
                                   sent.brand_id == record.brand_id, sent.result["deliverable_id"].as_string() == latest.c.document,
                                   sent.result["id"].as_string() == latest.c.translation).exists()
    return db.execute(select(doc, record.result, record.client_id).select_from(latest)
                      .join(record, record.id == latest.c.command).join(doc, doc.id == latest.c.document)
                      .where(latest.c.position == 1, ~handed, result["state"].as_string() == "ready",
                             result["translator"].as_string() != actor, doc.qa_revision == result["source"]["qa_revision"].as_integer())
                      .order_by(record.client_id, latest.c.document, latest.c.locale)
                      .offset(offset).limit(QUEUE_PAGE + 1)).all()


def translation_queue(db, user, tenant_id, client_id, locale, offset):
    require_tenant(db, user, tenant_id, "admin")
    if client_id is not None and not db.scalar(select(Client.id).filter_by(tenant_id=tenant_id, id=client_id)):
        missing()
    page = _pending_page(db, tenant_id, user.id, client_id, locale, offset)
    answer = {"total": 0, "items": [], "page_size": QUEUE_PAGE}
    if not page:
        return answer
    if len(page) > QUEUE_PAGE:
        answer["next_offset"] = offset + QUEUE_PAGE
        page = page[:QUEUE_PAGE]
    batch = _QueueRead(db, tenant_id, {doc.id for doc, _, _ in page})
    stores = {}
    for doc, row, client in page:
        if doc.id in batch.excluded:
            continue
        cid = doc.campaign_id
        if cid not in stores:
            stores[cid] = campaign_store(db, user, tenant_id, cid, write=False)
        store = stores[cid]
        if not store.approver or store.scope["client_id"] != client:
            missing()
        try:
            _check_handover(store, doc, row, body=None, batch=batch)
        except HTTPException as exc:
            if exc.status_code not in _EXCLUDED:
                raise
            continue
        answer["items"].append({"deliverable_id": doc.id, "campaign_id": cid, "client_id": client, "title": doc.title,
                                "locale": row["target"]["locale"], "revision": row["revision"], "translation_id": row["id"]})
    answer["total"] = len(answer["items"])
    return answer


@router.get("/handover-candidates")
def handover_candidates(tenant_id: str, did: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_tenant(db, user, tenant_id, "admin")
    store, doc = _open(db, user, tenant_id, did, write=False)
    if not store.approver:
        missing()
    candidates = []
    # Resolve supersession before filtering. Even a blocked or self-authored revision replaces its predecessor.
    for row in _rows(store, did):
        if row["state"] != "ready":
            continue
        try:
            _check_handover(store, doc, row, body=None)
        except HTTPException as exc:
            if exc.status_code not in _EXCLUDED:
                raise
            continue
        candidates.append({**row, "source_title": doc.title, "source_preview": doc.content["client_preview"]})
    return candidates


@router.post("/{lid}/handover")
def hand_over(tenant_id: str, did: str, lid: str, body: Handover, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store, doc = _open(db, user, tenant_id, did, write=True)
    if not store.approver:
        missing()

    def make(_):
        row = next((r for r in _rows(store, did) if r["id"] == lid), None)
        if row is None:
            missing()
        snap = _check_handover(store, doc, row, body=body)
        return {"id": lid, "deliverable_id": did, "translation_digest": row["digest"], "source_digest": row["source"]["digest"], **row["target"],
                "conversions": row["conversions"], "unstated": row["unstated"], "translator": row["translator"], "approved_by": store.actor}, snap.visibility, None

    return store.command(SENT, body, make, target=[did, lid])
