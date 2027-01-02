"""Reads a CSV export of figures without guessing: what the bytes leave open becomes a question to the person, never an assumption.

A line that cannot be read is left out by number and reason. A blank cell is not measured and never zero. No database here."""
import csv
import io
import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from .input_rules import UNSTORABLE
from .text_search import plain

MAX_BYTES, MAX_LINES, MAX_COLUMNS, MAX_CELL, HEAD = 1_000_000, 5_000, 60, 2_000, 20
PACIFIC = "America/Los_Angeles"
# What each export is expected to hold. `documented` says whether the publisher names these figures in public help; none of them promises the
# exact headings of the file, so a heading that is not recognised is shown to the person and never read silently.
SOURCES = {
    "google_ads": dict(name="Google Ads", group="ads", zone=None, fields=("day", "campaign", "ad_group", "impressions", "clicks", "cost", "conversions"), documented=False),
    "meta_ads": dict(name="Meta Ads", group="ads", zone=None, fields=("day", "campaign", "ad_group", "ad", "impressions", "reach", "clicks", "cost"), documented=False),
    "analytics": dict(name="Google Analytics", group="web", zone=None, fields=("day", "channel", "page", "sessions", "users", "conversions", "revenue"), documented=False),
    # support.google.com/webmasters/answer/7576553 and /16984139 (read 2026-12-26): «~» and «-» on the screen are 0 in the file; the second
    # page and the reference of the Search Console API give the days in Pacific Time.
    "search_console": dict(name="Google Search Console", group="search", zone=PACIFIC, documented=True, zero_may_be_unknown=True,
                           fields=("day", "query", "page", "country", "device", "clicks", "impressions", "position")),
    "search_console_ai": dict(name="Google Search Console (AI)", group="ai", zone=PACIFIC, documented=True, zero_may_be_unknown=True,
                              fields=("day", "page", "country", "device", "clicks", "impressions")),
    "bing": dict(name="Bing Webmaster Tools", group="search", zone=None, fields=("day", "query", "page", "clicks", "impressions", "position"), documented=False),
    # blogs.bing.com/webmaster, 2026-02-10, names the figures; the columns of the file are not published.
    "bing_ai": dict(name="Bing Webmaster Tools (AI)", group="ai", zone=None, fields=("day", "query", "page", "citations", "cited_pages"), documented=False),
    "other": dict(name="Other", group="other", zone=None, fields=(), documented=False),
}
HEADINGS = {
    "day": ("day", "date", "ngày"), "event_id": ("event id", "event_id", "mã sự kiện", "transaction id"),
    "campaign": ("campaign", "campaign name", "chiến dịch", "tên chiến dịch"),
    "ad_group": ("ad group", "ad set name", "nhóm quảng cáo", "tên nhóm quảng cáo"), "ad": ("ad", "ad name", "quảng cáo", "tên quảng cáo"),
    "page": ("page", "top pages", "pages", "url", "landing page", "trang", "trang hàng đầu", "cited page"),
    "query": ("query", "queries", "top queries", "keyword", "grounding query", "grounding queries", "cụm từ tìm kiếm", "truy vấn", "truy vấn hàng đầu"),
    "country": ("country", "countries", "quốc gia"), "device": ("device", "devices", "thiết bị"),
    "channel": ("session source / medium", "session default channel group", "source / medium", "kênh"), "label": (),
    "impressions": ("impressions", "impr", "lượt hiển thị", "số lượt hiển thị", "hiển thị"),
    "clicks": ("clicks", "link clicks", "lượt nhấp", "số lượt nhấp", "lượt nhấp chuột"),
    "sessions": ("sessions", "phiên", "số phiên"), "citations": ("citations", "total citations", "lượt trích dẫn"),
    "conversions": ("conversions", "key events", "lượt chuyển đổi", "chuyển đổi"),
    "cost": ("cost", "amount spent", "spend", "chi phí", "số tiền đã chi tiêu"), "revenue": ("revenue", "total revenue", "doanh thu"),
    "users": ("users", "active users", "total users", "người dùng"), "reach": ("reach", "người tiếp cận"),
    "position": ("position", "average position", "avg position", "vị trí", "vị trí trung bình"), "cited_pages": ("average cited pages", "cited pages"),
    "currency": ("currency", "currency code", "mã đơn vị tiền tệ", "tiền tệ"),
}
KNOWN = {name: field for field, names in HEADINGS.items() for name in names}
TEXTS = ("campaign", "ad_group", "ad", "page", "query", "country", "device", "channel", "event_id", "label")
COUNTS, MONEY = ("impressions", "clicks", "sessions", "citations", "users", "reach"), ("cost", "revenue")
NOT_ADDED = ("users", "reach", "position", "cited_pages")  # one person on two days is one person, and an average has no sum
METRICS = (*COUNTS, "conversions", *MONEY, "position", "cited_pages")
PERSONAL = re.compile(r"e-?mail|\b(tele)?phone|dien thoai|\bho (va )?ten\b|\bsdt\b|\bcccd\b|full name|customer name|ten khach")  # without accents
BLANK = ("", "-", "--", "—", "–", "~", "n/a")
SHORT_DAY = re.compile(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})(?:[ T]\d{1,2}:\d\d(?::\d\d)?)?")
LONG_DAY = re.compile(r"(\d{4})([-/.]?)(\d{1,2})\2(\d{1,2})")
NAMELESS = re.compile(r"(total|grand total|tổng|tổng cộng)(\s*:.*)?", re.I)


class Unreadable(Exception):
    """Why one line is left out."""


class NotCsv(Exception):
    """The text does not follow the rules of CSV with this separator."""


def refuse(reason):
    raise HTTPException(422, reason)


def safe_cell(text):
    """Spreadsheets run a cell that starts with one of these characters as a formula; the apostrophe makes it text."""
    return "'" + text if text.lstrip()[:1] in tuple("=+-@|%＝＋－＠") or text[:1] in ("\t", "\r", "\n") else text


def tidy(cell):
    cell = unicodedata.normalize("NFC", cell).replace("\ufeff", "").strip()
    wrapped = re.fullmatch(r'="([^"]*)"', cell)  # some exports write an id as ="123" to keep a spreadsheet from rounding it
    return wrapped[1].strip() if wrapped else cell


def heading(cell):
    """The name to look up and the currency the heading states, as in «Amount spent (VND)»."""
    text = re.sub(r"\s+", " ", tidy(cell)).casefold()
    money = re.search(r"\s*\((vnd|usd)\)$", text)
    return (text[:money.start()] if money else text).rstrip("."), money[1].upper() if money else None


def decode(raw):
    if len(raw) > MAX_BYTES:
        refuse(f"The file is larger than {MAX_BYTES:,} bytes; export a shorter period and import the parts one by one")
    if raw[:2] == b"PK" or raw[:4] == b"\xd0\xcf\x11\xe0":
        refuse("This is a ZIP or Excel file; unpack it or save the sheet as CSV first")
    name = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    try:
        text = raw.decode(name)
    except UnicodeDecodeError:
        refuse("The text is not UTF-8 or UTF-16; save the file as «CSV UTF-8»")
    if UNSTORABLE.search(text):
        refuse("The file holds a NUL character")
    return text, "utf-16" if name == "utf-16" else "utf-8 with BOM" if raw[:3] == b"\xef\xbb\xbf" else "utf-8"


def lines(text, separator, most):
    """(line number, cells) of at most `most` lines that hold something; stops reading there."""
    reader, found = csv.reader(io.StringIO(text, newline=""), delimiter=separator, strict=True), 0
    begin = 1
    try:
        for cells in reader:
            number, begin = begin, reader.line_num + 1
            if any(len(cell) > MAX_CELL for cell in cells):
                raise NotCsv(f"Line {number} holds a cell over {MAX_CELL:,} characters; a quotation mark may not be closed")
            if any(cells := [tidy(cell) for cell in cells]):
                found += 1
                yield number, cells
                if found >= most:
                    return
    except csv.Error:
        raise NotCsv(f"Line {begin} is not valid CSV; check its quotation marks") from None


def suggested(cells, known=KNOWN):
    """{column: field}. A heading that occurs twice, or two headings for one field, is left to the person."""
    fields = [known.get(heading(cell)[0]) for cell in cells]
    return {n: field for n, field in enumerate(fields) if field and fields.count(field) == 1}


def find_header(text, known=KNOWN):
    hint = re.match(r'"?sep=([,;\t])"?\r?\n', text)
    best, problem = None, "There is no line of headings here"
    for candidate in [hint[1]] if hint else [",", ";", "\t"]:
        try:
            for number, cells in lines(text, candidate, HEAD):
                score = len(suggested(cells, known)), len(cells)
                if number > bool(hint) and (best is None or score > best[0]):
                    best = score, candidate, number, cells
        except NotCsv as wrong:  # a wrong separator breaks quoted cells
            problem = str(wrong)
    if best is None:
        refuse(problem)
    return best[1:]


def decimal_mark(cell, whole):
    """Which mark is the decimal one in this cell: "comma", "dot", None when it has none, "open" when 1.234 can mean both."""
    marks = re.sub(r"[^.,]", "", cell)
    if not marks:
        return None
    other = {",": "dot", ".": "comma"}
    if len(set(marks)) == 2 or len(marks) > 1:
        return {",": "comma", ".": "dot"}[marks[-1]] if len(set(marks)) == 2 else other[marks[0]]
    head, tail = re.sub(r"[^\d.,]", "", cell).split(marks)
    if len(tail) != 3 or head in ("", "0") or len(head) > 3:
        return {",": "comma", ".": "dot"}[marks]
    return other[marks] if whole else "open"  # a count and an amount in dong have no thousandths


def number(cell, field, numbers, currency):
    if cell.casefold() in BLANK:
        return None
    if field in MONEY and re.search(r"\$|usd" if currency == "VND" else "₫|đ|vnd", cell.casefold()):
        raise Unreadable("other_currency", field)
    text = re.sub(r"\s|vn[dđ]|usd|us\$|[₫đ$]", "", cell.casefold()).replace("−", "-")
    thousands, mark = (r"\.", ",") if numbers == "comma" else (",", r"\.")
    if not re.fullmatch(rf"[+-]?(\d{{1,3}}({thousands}\d{{3}})+|\d+)({mark}\d+)?", text):
        raise Unreadable("bad_number", field)
    value = Decimal(text.replace(".", "").replace(",", ".") if numbers == "comma" else text.replace(",", ""))
    if value < 0 and field not in MONEY:
        raise Unreadable("negative", field)
    value = value * 1_000_000 if field in MONEY and currency == "USD" else value
    if abs(value) >= 2**53:
        raise Unreadable("too_large", field)
    if field in COUNTS or field in MONEY:
        if value != value.to_integral_value():
            raise Unreadable("fraction", field)
        return int(value)
    return format(value.normalize(), "f")


def day_of(cell, dates, zone):
    try:
        if short := SHORT_DAY.fullmatch(cell):
            first, second, year = map(int, short.groups())
            return date(year, second, first) if dates == "dmy" else date(year, first, second)
        if re.fullmatch(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d.*", cell):
            moment = datetime.fromisoformat(cell)
            return (moment.astimezone(ZoneInfo(zone)) if moment.tzinfo else moment).date()
        year, _, month, day = LONG_DAY.fullmatch(cell).groups()
        return date(int(year), int(month), int(day))
    except (AttributeError, ValueError, OverflowError):
        raise Unreadable("bad_day", "day") from None


def day_order(cells, first, last):
    pairs = [tuple(map(int, found.groups())) for cell in cells if (found := SHORT_DAY.fullmatch(cell))]
    if not pairs or all(a == b for a, b, _ in pairs):
        return "dmy"
    fits = {"dmy": all(b <= 12 for _, b, _ in pairs), "mdy": all(a <= 12 for a, _, _ in pairs)}
    if all(fits.values()):  # both are possible days: the stated period decides, if it allows one only
        def inside(order):
            try:
                return all(first <= day_of(f"{a}/{b}/{year}", order, "UTC") <= last for a, b, year in pairs)
            except Unreadable:
                return False
        fits = {order: inside(order) for order in fits}
    return next(iter(order for order, good in fits.items() if good)) if sum(fits.values()) == 1 else None


def total(rows, metrics):
    """Sums of what was measured; None when nothing was."""
    found = {}
    for metric in metrics:
        if metric not in NOT_ADDED:
            values = [row["v"][metric] for row in rows if row["v"][metric] is not None]
            found[metric] = None if not values else format(sum(map(Decimal, values)), "f") if metric == "conversions" else sum(values)
    return found


def read(raw, terms):
    """The reading of one file under the stated terms: {questions, headings, reading, rows, left_out}. Without questions it can be saved."""
    text, encoding = decode(raw)
    separator, header_line, head = find_header(text)
    if len(head) > MAX_COLUMNS:
        refuse(f"The file has more than {MAX_COLUMNS} columns")
    if any(PERSONAL.search(plain(heading(cell)[0])) for cell in head):
        refuse("A column names people (mail, phone or full name); remove it before importing figures")
    fields = suggested(head) if terms.columns is None else {item.column: item.field for item in terms.columns}
    if len(set(fields.values())) != len(fields) or any(n >= len(head) for n in fields):
        refuse("Each field takes one column of the file")
    try:
        body = [item for item in lines(text, separator, MAX_LINES + HEAD + 1) if item[0] > header_line]
    except NotCsv as wrong:
        refuse(str(wrong))
    if len(body) > MAX_LINES:
        refuse(f"The file has more than {MAX_LINES:,} lines; export a shorter period and import the parts one by one")
    metrics, texts = [f for f in METRICS if f in fields.values()], [f for f in TEXTS if f in fields.values()]
    at, questions = {field: n for n, field in fields.items()}, []
    cells = {field: [row[n] for _, row in body if n < len(row)] for field, n in at.items()}
    if not metrics:
        questions.append({"about": "columns"})
    stated = {heading(head[at[field]])[1] for field in MONEY if field in at} - {None}
    if any(field in at for field in MONEY) and (terms.currency is None or stated - {terms.currency}):
        questions.append({"about": "currency", "examples": sorted(stated)})
    seen = {}
    for field in metrics:
        for cell in cells[field]:
            if re.search(r"\d", cell) and (mark := decimal_mark(cell, field in COUNTS or field in MONEY and terms.currency == "VND")):
                seen.setdefault(mark, cell)
    marks = set(seen) - {"open"}
    numbers = terms.numbers or ("dot" if not seen else marks.pop() if len(marks) == 1 else None)
    if numbers is None:
        questions.append({"about": "numbers", "examples": list(seen.values())})
    dates = terms.dates or (day_order(cells["day"], terms.from_day, terms.to_day) if "day" in at else "dmy")
    if dates is None:
        questions.append({"about": "dates", "examples": [cell for cell in cells["day"] if SHORT_DAY.fullmatch(cell)][:3]})
    headings = [{"column": n, "heading": cell, "field": fields.get(n), "example": next((row[n] for _, row in body if n < len(row) and row[n]), "")}
                for n, cell in enumerate(head)]
    answer = dict(questions=questions, headings=headings, rows=[], left_out=[], reading=dict(
        encoding=encoding, separator=separator, header_line=header_line, numbers=numbers, dates=dates,
        columns=[{"column": n, "heading": head[n], "field": fields[n]} for n in sorted(fields)]))
    if questions:
        return answer
    lines_of = {}
    for line, row in body:
        try:
            row = row[:len(head)] if not any(row[len(head):]) else row
            if NAMELESS.fullmatch(next(cell for cell in row if cell)):
                raise Unreadable("total_line", None)
            if len(row) != len(head):
                raise Unreadable("cells", None)
            if "currency" in at and row[at["currency"]].upper() != terms.currency:
                raise Unreadable("other_currency", "currency")
            of = {field: row[at[field]] for field in texts}
            if re.fullmatch(r"\d([.,]\d+)?e\+\d+", of.get("event_id", ""), re.I):
                raise Unreadable("damaged_id", "event_id")  # a spreadsheet rounded it
            if texts and all(value.casefold() in BLANK for value in of.values()) or "event_id" in at and of["event_id"].casefold() in BLANK:
                raise Unreadable("no_name", texts[0] if "event_id" not in at else "event_id")
            day = day_of(row[at["day"]], dates, terms.time_zone) if "day" in at else None
            if day and not terms.from_day <= day <= terms.to_day:
                raise Unreadable("outside_period", "day")
            values = {field: number(row[at[field]], field, numbers, terms.currency) for field in metrics}
            entry = {"line": line, "day": day.isoformat() if day else None, "of": of, "v": values}
            if (first := lines_of.setdefault(same(entry), line)) != line:
                raise Unreadable("repeats_line", first)
            answer["rows"].append(entry)
        except Unreadable as why:
            answer["left_out"].append({"line": line, "reason": why.args[0], "at": why.args[1], "text": " | ".join(row)[:120]})
    if not answer["rows"]:
        questions.append({"about": "rows"})
    return answer


def same(row):
    """What makes two rows the same thing measured: the event id when there is one, else the day and every name. The names are sorted
    because PostgreSQL gives them back in another order."""
    return row["of"].get("event_id") or (row["day"], *sorted(row["of"].items()))
