"""Reads the CSV of orders a shop exports, by the rules of `figure_file`: what the file leaves open is asked, a line that cannot be read is
left out by number and reason, and only the columns somebody named are kept.

A line is a statement about an order, or one refund when its status says refund and it carries an event code, no total, or stands beside a
line of the same order that says something else. An order code is not the code of a ledger entry: only an event code tells two refunds
apart. No database here."""
import re
from datetime import date
from zoneinfo import ZoneInfo

from .figure_file import HEAD, MAX_COLUMNS, MAX_LINES, NAMELESS, SHORT_DAY, NotCsv, Unreadable, day_of, day_order, decimal_mark, decode, find_header
from .figure_file import heading, lines, number, refuse, suggested
from .text_search import plain

ZONE, MAX_STATUSES = "Asia/Ho_Chi_Minh", 40
DAY_ZONE = ZoneInfo(ZONE)
HEADINGS = {
    "code": ("mã đơn", "mã đơn hàng", "số đơn", "số đơn hàng", "order", "order id", "order code", "order number"),
    "event": ("mã sự kiện", "mã phiếu hoàn", "event id", "event code", "refund id"),
    "day": ("ngày", "ngày đơn", "ngày đặt", "ngày đặt hàng", "ngày tạo", "ngày bán", "date", "order date", "created at"),
    "state": ("trạng thái", "trạng thái đơn", "trạng thái đơn hàng", "tình trạng", "status", "order status"),
    "total": ("tổng", "tổng tiền", "tổng đơn", "tổng cộng", "thành tiền", "total", "order total", "total amount"),
    "refunded": ("tiền hoàn", "số tiền hoàn", "đã hoàn", "tổng hoàn", "refunded", "refund amount", "amount refunded"),
    "refund_day": ("ngày hoàn", "ngày hoàn tiền", "refund date", "refunded at"),
    "place": ("mã nơi", "mã điểm bán", "mã cửa hàng", "place code", "store code"),
    "source": ("mã nguồn", "source code"),
    "currency": ("loại tiền", "tiền tệ", "mã tiền tệ", "mã đơn vị tiền tệ", "currency", "currency code"),
}
KNOWN = {name: field for field, names in HEADINGS.items() for name in names}
REQUIRED = ("code", "day", "state", "total")
STATES = ("pending", "confirmed", "cancelled", "refund")
# Without accents. A code of a customer is no name, and an address says who somebody is as well as a name does.
PERSONAL = re.compile(r"mail|thu dien tu|phone|\bmobile\b|\btel\b|\bcell\b|dien thoai|\bdt\b|\bsdt\b|\bzalo\b|\bcccd\b|\bcmnd\b|\bho (va )?ten\b|^(ten|name)$"
                      r"|\bten (khach|nguoi)|^(khach|khach hang|nguoi (mua|nhan|dat|gui).*)$|dia chi|\baddress\b|(full|first|last) ?name"
                      r"|(customer|client|buyer|recipient|receiver|contact|billing|shipping) ?name|^(customer|client|buyer|recipient|receiver|contact)$")
MAIL, NUMBER = re.compile(r"[^\s@]@[^\s@]+\.\w"), re.compile(r"(\+?84|0)([35789]\d{8}|2\d{9})")
CODE = re.compile(r"[\w#][\w#./: -]{0,79}")  # never the first character of a formula
PLACE = re.compile(r"[A-Z0-9](?:[A-Z0-9-]{0,22}[A-Z0-9])?")
DAMAGED = re.compile(r"\d([.,]\d+)?E\+\d+", re.I)


def personal(head, body):
    """The columns that name people, as a person finds them in the file. A value is never repeated, also not one that stands in the first line."""
    def shown(text):
        return bool(MAIL.search(text) or NUMBER.fullmatch(re.sub(r"[\s.()-]", "", text)))
    found = []
    for n, name in enumerate(head):
        words = re.sub(r"[_\-.]+", " ", plain(re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name))).strip()
        value = shown(name)
        if value or PERSONAL.search(words) or any(shown(row[n]) for _, row in body if n < len(row)):
            found.append(f"cột {n + 1}" + (f" «{name[:60]}»" if name and not value else ""))
    return found


def label(cell):
    """A status as it is compared; «» is a status too, and somebody has to say what it means."""
    return re.sub(r"\s+", " ", cell).casefold()


def money(cell, field, numbers):
    try:
        value = number(cell, "revenue", numbers, "VND")
    except Unreadable as why:
        raise Unreadable(why.args[0], field) from None
    if value is not None and value < 0:
        raise Unreadable("negative", field)
    return value


def read(raw, terms, remembered):
    """{questions, headings, statuses, reading, rows, left_out}. `remembered` is {status: state} of the file before this one; without questions
    the reading can be saved."""
    text, encoding = decode(raw)
    separator, header_line, head = find_header(text, KNOWN)
    if len(head) > MAX_COLUMNS:
        refuse(f"The file has more than {MAX_COLUMNS} columns")
    try:
        body = [item for item in lines(text, separator, MAX_LINES + HEAD + 1) if item[0] > header_line]
    except NotCsv as wrong:
        refuse(str(wrong))
    if len(body) > MAX_LINES:
        refuse(f"The file has more than {MAX_LINES:,} lines; export a shorter period and import the parts one by one")
    if names := personal(head, body):
        refuse("Delete these columns before importing: " + ", ".join(names))
    fields = suggested(head, KNOWN) if terms.columns is None else {item.column: item.field for item in terms.columns}
    if len(set(fields.values())) != len(fields) or any(n >= len(head) for n in fields):
        refuse("Each field takes one column of the file")
    at = {field: n for n, field in fields.items()}
    summed = {line for line, row in body if NAMELESS.fullmatch(next(cell for cell in row if cell))}
    cells = {field: [row[n] for line, row in body if n < len(row) and line not in summed] for field, n in at.items()}
    if (any(heading(head[at[f]])[1] not in (None, "VND") for f in ("total", "refunded") if f in at)
            or any(re.search(r"[$€£¥]|usd|eur", cell, re.I) for f in ("total", "refunded") for cell in cells.get(f, ()))
            or any(cell and cell.casefold() not in ("vnd", "vnđ", "đ", "₫", "đồng") for cell in cells.get("currency", ()))):
        refuse("Only amounts in dong are taken; export the orders in VND")
    questions = [{"about": "columns", "examples": missing}] if (missing := [f for f in REQUIRED if f not in at]) else []
    marks = {}
    for cell in [*cells.get("total", ()), *cells.get("refunded", ())]:
        if re.search(r"\d", cell) and (mark := decimal_mark(cell, True)):
            marks.setdefault(mark, cell)
    numbers = terms.numbers or ("dot" if not marks else next(iter(marks)) if len(marks) == 1 else None)
    if numbers is None:
        questions.append({"about": "numbers", "examples": list(marks.values())})
    last = terms.taken_at.astimezone(DAY_ZONE).date()
    days = [cell for f in ("day", "refund_day") for cell in cells.get(f, ())]
    dates = terms.dates or day_order(days, date(2000, 1, 1), last)
    if dates is None:
        questions.append({"about": "dates", "examples": [cell for cell in days if SHORT_DAY.fullmatch(cell)][:3]})
    meant, found = {**remembered, **{label(item.label): item.state for item in terms.statuses or ()}}, {}
    for cell in cells.get("state", ()):
        kept = found.setdefault(label(cell), {"label": cell, "lines": 0})
        kept["lines"] += 1
    if len(found) > MAX_STATUSES:
        refuse(f"The column of the status holds more than {MAX_STATUSES} different values; choose another column")
    statuses = [{**kept, "state": meant.get(key)} for key, kept in sorted(found.items())]
    if any(item["state"] is None for item in statuses):
        questions.append({"about": "statuses", "examples": [item["label"] for item in statuses if item["state"] is None]})
    answer = dict(questions=questions, statuses=statuses, rows=[], left_out=[],
                  headings=[{"column": n, "heading": cell, "field": fields.get(n), "example": next((row[n] for _, row in body if n < len(row) and row[n]), "")}
                            for n, cell in enumerate(head)],
                  reading=dict(encoding=encoding, separator=separator, header_line=header_line, numbers=numbers, dates=dates,
                               columns=[{"column": n, "heading": head[n], "field": fields[n]} for n in sorted(fields)]))
    if questions:
        return answer

    def day(cell, field):
        try:
            found = day_of(cell, dates, ZONE)
        except Unreadable:
            raise Unreadable("bad_day", field) from None
        if not date(2000, 1, 1) <= found <= last:
            raise Unreadable("after_export" if found > last else "bad_day", field)
        return found.isoformat()

    def code(cell, field):
        cell = re.sub(r"\s+", " ", cell).upper()
        if DAMAGED.fullmatch(cell):
            raise Unreadable("damaged_id", field)  # a spreadsheet rounded it
        if not CODE.fullmatch(cell):
            raise Unreadable("bad_code" if cell else "no_code", field)
        return cell

    for line, row in body:
        try:
            row = row[:len(head)] if not any(row[len(head):]) else row
            if line in summed:
                raise Unreadable("total_line", None)
            if len(row) != len(head):
                raise Unreadable("cells", None)
            of = {field: row[n] for field, n in at.items()}
            entry = {"line": line, "code": code(of["code"], "code"), "event": code(of["event"], "event") if of.get("event") else "",
                     "state": meant[label(of["state"])]}
            total, refunded = money(of["total"], "total", numbers), money(of.get("refunded", ""), "refunded", numbers) or 0
            entry["refund_day"] = day(of["refund_day"], "refund_day") if of.get("refund_day") and refunded else None
            if total is None and entry["state"] != "refund":
                raise Unreadable("no_total", "total")
            entry["day"] = None if entry["state"] == "refund" and total is None and not of["day"] else day(of["day"], "day")
            for field in ("place", "source"):  # a code that cannot exist stays unknown, and what was written there is not kept
                value = of.get(field, "").upper()
                entry[field] = None if not value else value if PLACE.fullmatch(value) else "?"
            answer["rows"].append({**entry, "total": total, "refunded": refunded})
        except Unreadable as why:
            answer["left_out"].append({"line": line, "reason": why.args[0], "at": why.args[1]})
    stated = {row["code"] for row in answer["rows"] if row["state"] != "refund"}
    for row in answer["rows"]:
        row["refund"] = row["state"] == "refund" and bool(row["event"] or row["total"] is None or row["code"] in stated)
    if not answer["rows"]:
        questions.append({"about": "rows"})
    return answer
