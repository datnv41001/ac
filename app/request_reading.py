"""A request written in plain Vietnamese, read by fixed rules into the fields a plan needs (AD-28, docs/AMC-REQUEST-TO-TASKS.md).

Nothing is stored, created or approved here and no model is called: the text is data, whatever it says. Every value points at the words
it came from. «read» is used only when the words have one meaning; two possible meanings give «check» with a note, and a value that
would be a guess stays empty. Text without accents has more meanings than text with them, so each sentence is read in its own spelling."""
import re
import unicodedata
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from functools import lru_cache
from typing import Annotated, NamedTuple

from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .knowledge_contracts import Input
from .models import Brand, User
from .security import current_user, require_tenant
from .text_search import plain

router = APIRouter(prefix="/api/tenants/{tenant_id}/request-readings", tags=["Request reading"])
VERSION = "amc.request-reading/1"
ZONE = timezone(timedelta(hours=7))
LINE, MOST_DAYS, MOST_BUDGET = 240, 180, 1_000_000_000  # what the task form and the planner accept
DAYS = {"ngày": 1, "tuần": 7, "tháng": 30, "quý": 90, "năm": 365}
# id: (label, needed for a plan, question, who can answer)
FIELDS = {
    "goal": ("Mục tiêu", True, "Bạn muốn khách làm gì sau đợt này, ví dụ đặt lịch, hỏi giá hay mua hàng?", "Chủ doanh nghiệp"),
    "product": ("Sản phẩm hoặc dịch vụ", True, "Bạn muốn giới thiệu món hoặc dịch vụ nào?", "Chủ doanh nghiệp"),
    "audience": ("Nhóm khách hàng", True, "Ai sẽ mua hoặc dùng?", "Người gặp khách hằng ngày"),
    "channel": ("Kênh", True, "Bạn muốn gặp khách ở đâu, ví dụ Facebook, Zalo hay website?", "Người phụ trách kênh bán"),
    "region": ("Địa bàn", False, "Khách ở khu vực nào?", "Người gặp khách hằng ngày"),
    "budget": ("Trần chi phí truyền thông (đồng)", True, "Bạn chi nhiều nhất bao nhiêu tiền cho cả đợt?", "Người giữ ngân sách"),
    "time": ("Số ngày chạy", True, "Đợt này chạy bao nhiêu ngày, hoặc phải xong vào ngày nào?", "Chủ doanh nghiệp"),
    "target": ("Con số cần đạt", False, "Bạn cần bao nhiêu khách, đơn hoặc lịch hẹn?", "Chủ doanh nghiệp"),
}


@lru_cache(4096)
def _bare(c):
    return f if len(f := plain(c)) == 1 else c


def fold(text):
    """Lower case without accents, one character for one character: a place in the result is the same place in the text."""
    return "".join(map(_bare, text))


def unaccented(pattern):
    """The same pattern for bare text. Only accented letters change, so classes such as \\W keep their meaning."""
    return "".join(c if ord(c) < 128 else fold(c) for c in pattern)


class Words:
    """One pattern in its accented and its bare spelling; `whole` keeps it from matching inside a longer word."""

    def __init__(self, pattern, whole=True):
        pattern = rf"(?<!\w)(?:{pattern})(?!\w)" if whole else pattern
        self.pair = re.compile(pattern), re.compile(unaccented(pattern))


class Sentence:
    def __init__(self, raw):
        lowered = "".join(low if len(low := c.lower()) == 1 else c for c in raw)
        self.raw, self.marked = raw, fold(raw) != lowered
        self.text = lowered if self.marked else fold(raw)

    def regex(self, words):
        return words.pair[0 if self.marked else 1]

    def all(self, words):
        return self.regex(words).finditer(self.text)

    def has(self, words, text=None):
        return self.regex(words).search(self.text if text is None else text)


class Spot(NamedTuple):
    """Words of one sentence that were used."""
    sentence: Sentence
    start: int
    end: int

    @property
    def words(self):
        return self.sentence.raw[self.start:self.end].strip(" ,.!?;…")

    def meets(self, sentence, start, end):
        return self.sentence is sentence and self.start < end and start < self.end


class Found(NamedTuple):
    value: str
    sure: bool
    note: str | None
    spots: list


def unclear(note, spots):
    return Found("", False, note, spots)


def listed(values):
    return list(dict.fromkeys(values))


def named_words(spots):
    return "; ".join(listed(spot.words for spot in spots))


# What happened before is not what the user wants now: «đợt trước chạy Facebook trong 1 tháng ra 50 đơn». A word for now ends it.
BEFORE_NOW = Words(r"(?:đợt|tháng|năm|lần|tuần|quý|mùa) (?:trước|rồi|ngoái|vừa rồi|vừa qua)|trước đây|hồi đó|đã từng")
NOW = Words(r"giờ|bây giờ|nay|(?:đợt|tháng|năm|lần|tuần|quý|mùa) (?:này|tới|sau)|muốn|cần|mong|sắp|định")


def past(s, at):
    last = max((m.end() for m in s.all(BEFORE_NOW) if m.end() <= at), default=None)
    return last is not None and not s.has(NOW, s.text[last:at])


# --- money -----------------------------------------------------------------------------------------------------------------------------
NUM = r"(?:\d{1,3}(?:[.,]\d{3})+(?!\d)|\d+(?:[.,]\d{1,2})?)"
SCALE = {"nghìn": 3, "ngàn": 3, "k": 3, "triệu": 6, "tr": 6, "củ": 6, "tỷ": 9, "tỉ": 9}
SCALES = "|".join(SCALE)
POWER = SCALE | {fold(name): power for name, power in SCALE.items()}
MONEY = Words(rf"(?<![\w.,/])(?P<n>{NUM}) ?(?:(?P<s>{SCALES})(?P<tail>\d{{1,3}})?(?P<half> rưỡi)?)?(?: ?(?P<c>đồng|đ|vnđ|vnd|₫))?(?![\w%])", whole=False)
NOT_MONEY = Words(r"^ ?(?:khoai|sâm|hành|tỏi|cải|dền|nghệ|gừng|follow\w*|lượt|view|sub|like|người)(?!\w)", whole=False)
LOW_END = Words(rf"(?P<n>{NUM}) ?(?P<s>{SCALES})? ?(?:-|–|—|đến|tới) ?$", whole=False)
FOREIGN = Words(rf"(?:\$|€) ?{NUM}|{NUM} ?(?:\$|€|(?:usd|eur|euro|đô(?: la)?)(?!\w))", whole=False)
DIGIT = "một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|mươi|trăm|chục|vài|mấy|nửa|lăm"
SPELLED = Words(rf"(?:(?:{DIGIT}) )+(?:nghìn|ngàn|triệu|tỷ|tỉ)")
UNITS = "|".join(DAYS)
PERIOD = Words(rf"^ ?(?:/ ?|một |mỗi |1 |hàng |theo )(?P<u>{UNITS})(?!\w)", whole=False)
PERIOD_BEFORE = Words(rf"(?:mỗi|hàng) (?P<u>{UNITS})")
PER_ITEM = Words(rf"^ ?(?:/ ?|một |mỗi |1 )(?!(?:{UNITS}|đợt|chiến dịch)(?!\w))[^\W\d]", whole=False)
KINDS = (
    ("price", Words(r"(?<!báo )(?<!đánh )giá(?! trị)|bán với|học phí|vé|chỉ từ|giảm|trả góp|trả trước|ưu đãi|voucher|combo|tặng|lương|thuê|phí ship"
                    r"|đơn(?: hàng)? từ|hóa đơn|hoá đơn|(?:mỗi|một) (?:khách|đơn|lead|lượt|suất|phần|ly|hộp|tin nhắn|lịch hẹn)")),
    ("revenue", Words(r"doanh thu|doanh số|lợi nhuận|lãi|thu về|vốn")),
    ("spent", Words(r"(?:đã|từng|đang)(?: [^\W\d]+)? (?:chi|tiêu|đầu tư|bỏ ra|bỏ|mất|tốn)|tốn|mất|(?:tháng|tuần|năm|đợt|lần) trước|nợ")),
    ("budget", Words(r"ngân sách|kinh phí|chi phí|budget|đầu tư|bỏ ra|dự chi|chi(?! nhánh| tiết)|tiền (?:quảng cáo|chạy|marketing)|trong tầm|trần (?:quảng cáo|chi|chi phí)")),
)
SPEND_AFTER = Words(r"^ ?(?:cho |để |tiền |chạy |làm )+(?:việc |chiến dịch |tiền )?(?:quảng cáo|marketing|truyền thông|chiến dịch|ads)(?!\w)", whole=False)
FLOOR_BEFORE, FLOOR_AFTER = Words(r"(?:ít nhất|tối thiểu|hơn|trên|từ)(?: khoảng)? ?$", whole=False), Words(r"^ ?trở lên", whole=False)
ABOUT = Words(r"(?:khoảng|tầm|cỡ|chừng|gần) ?$", whole=False)


class Amount(NamedTuple):
    spot: Spot
    kind: str
    value: int | None
    unit: str | None = None
    problem: str | None = None
    remark: str | None = None


def number(raw):
    """A number in Vietnamese writing: three digits after a mark are thousands, one or two digits are a fraction."""
    grouped = bool(re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", raw))
    return Decimal(re.sub(r"[.,]", "", raw) if grouped else raw.replace(",", ".")), grouped


def dong(value):
    return f"{int(value):,}".replace(",", ".") + " đồng"


def unit_of(written):
    return next(name for name in DAYS if fold(name) == fold(written))


def last_part(text):
    """The clause a place stands in; the mark inside «1,5» ends nothing, and «ngân sách: 30 triệu» is one clause."""
    return re.split(r"[;:(]|,(?!\d)", text)[-1] if not re.search(r"[:(] ?$", text) else text


def money(s):
    """Every amount of a sentence with its kind. An amount that is a price, a turnover or past spending never becomes the budget."""
    found, last = [], 0
    for m in s.all(MONEY):
        if not (m["s"] or m["c"]) or s.has(NOT_MONEY, s.text[m.end():]):
            continue
        value, grouped = number(m["n"])
        power = POWER[m["s"]] if m["s"] else 0
        problem = "Số tiền này có thể đọc theo hai cách. Hãy điền lại bằng số." if grouped and power >= 6 else None
        value = value.scaleb(power)
        if m["tail"]:  # «1tr5» is one and a half million
            value += Decimal(m["tail"]).scaleb(power - len(m["tail"]))
        if m["half"]:
            value += Decimal(5).scaleb(power - 1)
        start, end, after = m.start(), m.end(), s.text[m.end():]
        if low := s.has(LOW_END, s.text[:start]):
            least = number(low["n"])[0].scaleb(POWER[low["s"]] if low["s"] else power)
            start, problem = low.start(), f"Bạn nêu một khoảng, từ {dong(least)} đến {dong(value)}. Hãy chọn một mức trần."
        before = last_part(s.text[last:start])
        cues = [(c.end(), c.end() - c.start(), kind) for kind, words in KINDS for c in s.regex(words).finditer(before)]
        kind = max(cues)[2] if cues else "budget" if s.has(SPEND_AFTER, after) else "loose"
        period = s.has(PERIOD, after)
        if not period and s.has(PER_ITEM, after):
            kind = "price"
        if past(s, m.start()):
            kind = "spent"
        if not problem and (s.has(FLOOR_BEFORE, before) or s.has(FLOOR_AFTER, after)):
            problem = f"Bạn nêu mức thấp nhất là {dong(value)}. Mức cao nhất là bao nhiêu?"
        unit = (period or s.has(PERIOD_BEFORE, before) or {"u": None})["u"]
        end += period.end() if period else 0
        found.append(Amount(Spot(s, start, end), kind, int(value), unit and unit_of(unit), problem,
                            "Bạn nói «khoảng». Con số này sẽ là trần, không được vượt." if s.has(ABOUT, before) else None))
        last = end
    for words, problem in ((FOREIGN, "Kế hoạch dùng tiền đồng. Hãy tự đổi rồi điền số đồng."), (SPELLED, "Số tiền viết bằng chữ. Hãy điền bằng số.")):
        for m in s.all(words):
            if not any(a.spot.meets(s, *m.span()) for a in found):
                found.append(Amount(Spot(s, *m.span()), "loose", None, None, problem))
    return found


def budget_of(amounts, time):
    """One ceiling for the whole campaign, or an empty value with the reason."""
    rows = [a for a in amounts if a.kind == "budget"] or [a for a in amounts if a.kind == "loose"]
    if not rows:
        return None
    spots = [a.spot for a in rows]
    if len({(a.value, a.unit) for a in rows}) > 1:
        return unclear(f"Có nhiều số tiền khác nhau: {named_words(spots)}. Số nào là trần cho cả đợt?", spots)
    _, kind, value, unit, problem, note = rows[0]
    if problem:
        return unclear(problem, spots)
    if unit:
        each = f"{dong(value)} mỗi {unit}"
        if not time or not time.value:
            return unclear(f"Bạn nêu {each}. Cần số ngày chạy để tính trần cho cả đợt.", spots)
        if int(time.value) % DAYS[unit]:
            return unclear(f"Bạn nêu {each}, không chia chẵn cho {time.value} ngày. Hãy điền trần cho cả đợt.", spots)
        times = int(time.value) // DAYS[unit]
        value, note = value * times, f"{each} × {times} {unit} = {dong(value * times)}."
    elif kind == "loose":
        note = "Bạn chưa nói số tiền này dùng vào việc gì. Nếu không phải trần chi phí thì hãy sửa."
    if value > MOST_BUDGET:
        note = " ".join(filter(None, (f"Phiếu nhận tối đa {dong(MOST_BUDGET)}.", note)))
    return Found(str(value), note is None, note, spots)


# --- time ------------------------------------------------------------------------------------------------------------------------------
COUNT = {word: n for n, word in enumerate("một hai ba bốn năm sáu bảy tám chín mười".split(), 1)}
COUNT |= {fold(word): n for word, n in COUNT.items()}
SPAN = Words(rf"(?P<n>\d{{1,3}}|(?:(?:{DIGIT}) )*(?:{DIGIT})) ?(?P<u>{UNITS})")
SPAN_CUE = Words(r"(?:trong|thời gian:?|kéo dài|chạy|vòng|suốt|chiến dịch|kế hoạch|đợt|làm)(?: khoảng| vòng| tầm)? ?$", whole=False)
SPAN_OTHER = Words(r"(?<!\w)(?:cách đây|trẻ|bé|con|gần|mỗi|sau|trước|liệu trình|khóa|khoá|gói|học|thẻ|hợp đồng|hoạt động|đã [^\W\d]+|được|từ)(?: [^\W\d]+){0,3} ?$", whole=False)
SPAN_TERMS = Words(r"(?<!\w)(?:giao|nhận hàng|bảo hành|đổi trả|hoàn tiền|trả góp|trả trước|thử việc)(?: [^\s,;]+){0,5} ?$", whole=False)  # a promise to the buyer
SPAN_PAST = Words(r"^ ?(?:(?:tuổi|trước|qua(?= ?(?:$|[,.;]))|nay|gần đây|gần nhất|một lần|\d+ lần|kinh nghiệm|cuối tuần|nào|đầu|\d+ đêm)(?!\w)|/)", whole=False)
LATER = Words(r"^ ?nữa(?!\w)", whole=False)
AFTER_CUE = "(?:" + "|".join(f"(?<={word} )" for word in "ngày mùng trước đến tới hết từ vào dịp hạn kịp lễ".split()) + ")"
DATES = (
    Words(r"(?<![\w/.-])(?P<d>\d{1,2})[/.-](?P<m>\d{1,2})[/.-](?P<y>\d{4})(?![\w/-])", whole=False),
    Words(r"(?P<d>\d{1,2}) tháng (?P<m>\d{1,2})(?: năm (?P<y>\d{4}))?"),
    Words(AFTER_CUE + r"(?P<d>\d{1,2})[/-](?P<m>\d{1,2})(?P<y>)(?![\w/-])", whole=False),
    Words(r"tháng (?P<d>)(?P<m>\d{1,2})(?:(?:/| năm )(?P<y>\d{4}))?(?![/\d])"),
)
ENDS = Words(r"(?P<w>trước|đến|tới|hết|hạn|chậm nhất|muộn nhất|kịp|xong|cuối)(?: hết| cuối| ngày| mùng| vào| là| trong)* ?$", whole=False)
STARTS = Words(r"(?:từ|bắt đầu|khai trương|ra mắt|mở cửa|mở bán)(?: từ| vào| ngày| mùng| đầu)* ?$", whole=False)
NAMED = Words(r"tết(?: nguyên đán| âm(?: lịch)?| dương(?: lịch)?)?|trung thu|noel|giáng sinh|black friday|khai giảng|mùa hè|mùa đông|cuối năm|đầu năm|cuối quý|cuối tháng(?! \d)")


def day_of(m, today):
    """The first and last day a match names, this year or the next one when no year is written; None for a day no calendar has."""
    year, month = int(m["y"] or today.year), int(m["m"])
    try:
        for year in (year, year + 1):
            first = date(year, month, int(m["d"] or 1))
            last = first if m["d"] else first.replace(day=monthrange(year, month)[1])
            if m["y"] or last >= today:
                return first, last
    except ValueError:
        return None


def vn(day):
    return day.strftime("%d/%m/%Y")


def time_of(sentences, amounts, today):
    """Days of the campaign: a stated length, the days between two dates, or the days from today until the last one."""
    lengths, starts, ends, open_points, spots = [], [], [], [], []
    for s in sentences:
        def free(m, s=s):
            return not any(spot.meets(s, *m.span()) for spot in [a.spot for a in amounts] + spots)

        for words in DATES:
            for m in s.all(words):
                if not free(m):
                    continue
                named, before, shown = day_of(m, today), s.text[:m.start()], s.raw[m.start():m.end()]
                end, start = s.has(ENDS, before), s.has(STARTS, before)
                spots.append(Spot(s, (end or start or m).start(), m.end()))
                if named is None:
                    open_points.append(f"«{shown}» không phải ngày có trên lịch.")
                elif end:
                    ends.append(named[0] - timedelta(days=1) if fold(end["w"]) == "truoc" else named[1])
                elif start and m["d"]:
                    starts.append(named[0])
                else:
                    open_points.append(f"Bạn nhắc «{shown}». Đợt này phải xong vào ngày nào?")
        for m in s.all(SPAN):
            before, after = s.text[:m.start()], s.text[m.end():]
            cue = s.has(SPAN_CUE, before)
            other = s.has(SPAN_OTHER, before[:cue.start()] if cue else before)
            if not free(m) or past(s, m.start()) or s.has(SPAN_PAST, after) or s.has(SPAN_TERMS, before) or other and not cue:
                continue
            unit, count = unit_of(m["u"]), int(m["n"]) if m["n"].isdigit() else COUNT.get(m["n"])
            spots.append(Spot(s, *m.span()))
            if count is None:
                open_points.append(f"Hãy điền «{s.raw[m.start():m.end()]}» bằng số ngày.")
            elif s.has(LATER, after):
                ends.append(today + timedelta(days=count * DAYS[unit]))
            elif count:
                lengths.append((count * DAYS[unit], unit, bool(cue and not other)))
    if not spots:
        spots = [Spot(s, *m.span()) for s in sentences for m in s.all(NAMED)]
        return unclear(f"Bạn nhắc «{spots[0].words}». Hãy điền số ngày chạy để biết ngày phải xong.", spots) if spots else None
    if len({days for days, *_ in lengths}) > 1 or len(set(ends)) > 1 or len(set(starts)) > 1:
        return unclear(f"Có nhiều mốc thời gian: {named_words(spots)}. Đợt này chạy bao nhiêu ngày?", spots)
    begin, last, notes = starts[0] if starts else today, ends[0] if ends else None, []
    if lengths:
        count, unit, sure = lengths[0]
        if last and begin + timedelta(days=count - 1) > last:
            return unclear(f"{count} ngày không vừa trước {vn(last)}. Đợt này chạy bao nhiêu ngày?", spots)
        if unit not in ("ngày", "tuần"):
            notes.append(f"Tính {DAYS[unit]} ngày một {unit}.")
        if not sure:
            notes.append("Bạn chưa nói rõ đây là thời gian chạy. Hãy xem lại.")
    elif last:
        if starts and last < begin and begin > today:
            last = date(last.year + 1, last.month, min(last.day, monthrange(last.year + 1, last.month)[1]))
        if last < max(begin, today):
            return unclear(f"Ngày {vn(last)} đã qua. Hãy điền số ngày chạy.", spots)
        count, sure = (last - begin).days + 1, bool(starts)
        notes.append(f"Từ {vn(begin)} đến hết {vn(last)}, tính cả hai đầu." + ("" if starts else " Ngày bắt đầu được lấy là hôm nay."))
    else:
        return unclear(open_points[0] if open_points else f"Bạn mới nêu ngày bắt đầu {vn(begin)}. Đợt này chạy bao nhiêu ngày?", spots)
    notes += open_points[:1]
    if count > MOST_DAYS:
        notes.insert(0, f"Một kế hoạch dài tối đa {MOST_DAYS} ngày.")
    return Found(str(count), sure and not open_points and count <= MOST_DAYS, " ".join(notes) or None, spots)


# --- channels ---------------------------------------------------------------------------------------------------------------------------
CHANNELS = {
    "Facebook": "facebook|fanpage|face|fb", "TikTok": "tiktok|tik tok|tóp tóp", "Zalo": "zalo(?: oa)?", "YouTube": "youtube|you tube|ytb",
    "Instagram": "instagram|insta|ig", "Google": "google(?: ads| maps| map| search)?|gg ads", "Shopee": "shopee", "Lazada": "lazada",
    "Email": "email|e-mail|thư điện tử", "Website": "website|trang web|web|landing page|trang đích", "Tờ rơi": "tờ rơi", "Báo": "báo chí|báo điện tử|(?<=trên )báo|(?<=đăng )báo",
}
CHANNEL = Words("|".join(f"(?P<c{i}>{pattern})" for i, pattern in enumerate(CHANNELS.values())))
NEGATED = Words(r"(?<!\w)(?:không|đừng|tránh|trừ|ngoại trừ|bỏ|chưa|chẳng|khỏi|ngừng|ngưng|dừng|thôi|khoan|hết)(?! quá| chỉ| những| dưới| ít| giới hạn)(?: [^\W\d]+){0,3} ?$", whole=False)
JOINED = Words(r"(?: |,|và|hoặc|hay|/|&|\+|cả)*", whole=False)
OWNED = Words(r"(?<!\w)(?:có|hạn chế|giảm|bớt)(?: [^\W\d]+){0,2} ?$", whole=False)
FAILING = Words(r"^(?: [^\W\d]+){0,4} (?:không|chưa|kém|ít|tệ)(?!\w)", whole=False)


def channels_of(sentences):
    wanted, refused, unsure, spots = [], [], False, []
    for s in sentences:
        last, was_refused = None, False
        for m in s.all(CHANNEL):
            name, before = list(CHANNELS)[int(m.lastgroup[1:])], s.text[:m.start()]
            chained = last is not None and s.regex(JOINED).fullmatch(s.text[last:m.start()])
            refuse = was_refused if chained else bool(s.has(NEGATED, last_part(before)))
            (refused if refuse else wanted).append(name)
            unsure |= not refuse and bool(past(s, m.start()) or s.has(OWNED, last_part(before)) or s.has(FAILING, s.text[m.end():]))
            no = refuse and not chained and s.regex(NEGATED).search(before, m.start() - len(last_part(before)))
            spots.append(Spot(s, no.start() if no else m.start(), m.end()))  # «không chạy TikTok» is quoted as a whole
            last, was_refused = m.end(), refuse
    if not spots:
        return None
    both = [name for name in listed(wanted) if name in refused]
    notes = ["Bạn vừa nhắc dùng vừa nhắc không dùng: " + ", ".join(both) + "."] if both else []
    if unsure:
        notes.append("Bạn nhắc kênh này nhưng chưa rõ có muốn chạy ở đó không.")
    keep = [name for name in listed(wanted) if name not in both]
    if only := [name for name in listed(refused) if name not in both]:
        notes.append("Không dùng: " + ", ".join(only) + ".")
    return Found(", ".join(keep), bool(keep) and not both and not unsure, " ".join(notes) or None, spots)


# --- phrases ----------------------------------------------------------------------------------------------------------------------------
PERSON = (r"người|khách|chị em|anh em|các mẹ|mẹ|bố mẹ|phụ nữ|phái nữ|nam giới|nữ|học sinh|sinh viên|phụ huynh|doanh nghiệp|nhà thầu|chủ|dân|gia đình|hộ|giới trẻ"
          r"|nhân viên|công nhân|trẻ em|cặp đôi|cô dâu|bạn trẻ|các bạn|đại lý|nhà hàng|khách sạn|công ty|bác sĩ|giáo viên|kế toán|bé|trẻ|bà nội trợ|nội trợ|ông bà|vợ chồng|tài xế|thợ|nông dân|du khách|cư dân|trường học|bệnh viện|văn phòng|(?:các|những) (?!sản phẩm|mặt hàng|dòng|dịch vụ|kênh|món|mẫu|chiến dịch|bài)[^\W\d]+")
AGE_AT = Words(r"^(?:,? ?(?:từ |trên |dưới |khoảng )?\d{1,2}(?: ?(?:-|đến|tới) ?\d{1,2})? (?:tháng )?tuổi)(?!\w)", whole=False)
STOP = Words(rf"[,;:()\n]|[.!?…]+(?=\s|$)| [-–—] |(?<!\w)(?:cho|dành cho|nhắm|hướng|để(?! bàn)|nhằm|trong|với|trên|qua|ở(?! xã hội| ghép)|tại|khu vực|quanh|từ|dưới|đến|tới|trước|vào|bằng"
             r"|(?<!quản lý )(?:ngân sách|kinh phí|chi phí)|giá|mà|nhưng|thì|sẽ|sắp|tối đa|khoảng|dịp|này|hiện|(?<!giặt )(?<!bàn )là|tôi|(?<!một )mình|(?<!trẻ )(?<!chị )(?<!anh )(?<!các )(?<!đàn )em(?! bé)|ạ|nhé|nha|khai trương|ra mắt|mở|chạy|bán|quảng cáo|phải|mỗi|đang|đã|không|chưa|muốn|cần|có"
             r"|của (?:tôi|mình|em|chúng tôi|bên|quán|shop|nhà)|và (?:muốn|cần|chạy|có|tôi|mình)|hàng (?:tháng|tuần|ngày)|tháng \d+"
             rf"|{NUM} ?(?:{SCALES}|đồng|{UNITS}|tuổi|khách|đơn))(?!\w)", whole=False)
# A stop is clear when what follows can only be another part. «nhà | ở xã hội», «quạt | để bàn», «giày | chạy bộ» may be cut in the
# middle, so those fields are marked for a look.
CLEAR_STOP = Words(rf"^ *(?:$|[,;:()\n.!?…»”\"]|[-–—] |(?:cho|dành cho|nhắm|nhằm|khu vực|quanh|dịp|tối đa|nhưng|mà|sẽ|sắp|này|ạ|nhé|nha|mỗi)(?!\w)|(?:tới|đến) (?:{PERSON})(?!\w)"
                   rf"|(?:trong|với|từ|đến|tới|trước|vào|khoảng|dưới|giá|chạy|ngân sách|kinh phí|chi phí)(?: (?:khoảng|tầm|vòng|hết|ngày|cuối|ngân sách|giá|kinh phí|chi phí|tiền|từ|trong|dưới|tối đa|là|quảng cáo))*:?"
                   rf" (?:\d|tháng|(?:{DIGIT}) (?:{UNITS})|tết|lễ|hè|mùa)"
                   r"|(?:qua|trên|chạy|bằng)(?: (?:kênh|quảng cáo|mạng|nền tảng|trang|ads))* (?:facebook|fb|fanpage|tiktok|zalo|google|youtube|instagram|shopee|lazada|email|web|website|mạng|báo|tờ rơi)"
                   r"|của (?:tôi|mình|em|chúng tôi|bên|quán|shop|nhà)|và (?:muốn|cần|chạy|có|tôi|mình)|tháng \d|hướng (?:đến|tới)"
                   rf"|{NUM} ?(?:{SCALES}|đồng|khách|đơn)(?!\w))", whole=False)
AT_PLACE = Words(r"^ (?:ở|tại) ", whole=False)
AUDIENCE = Words(r"(?<!\w)(?:(?:dành cho|nhắm (?:đến|tới|vào)|hướng (?:đến|tới)|tiếp cận|phục vụ|tập trung(?: vào)?(?= (?:phụ nữ|nam giới|sinh viên|học sinh|phụ huynh|người|doanh nghiệp|gia đình|nhóm|khách))|đối tượng(?: khách(?: hàng)?)?(?: chính| mục tiêu)?(?: là|:)?"
                 rf"|khách(?: hàng)?(?: mục tiêu| chính| chủ yếu| tiềm năng| của (?:tôi|em|mình|bên em|chúng tôi))*(?: là| gồm|:)) |(?:cho|từ) (?=(?:{PERSON})(?!\w))|(?:tới|đến) (?=(?!khách|nhà hàng|khách sạn)(?:{PERSON})(?!\w))|(?=khách (?:nam|nữ|đoàn|du lịch|nước ngoài|gia đình|trẻ|văn phòng|lẻ|sỉ)(?!\w)))", whole=False)
# What is counted when it is sold. A pure measure stays out of the product: «300 kg cà phê». Any other counting word stays in it, since
# «túi xách», «thùng rác» or «bộ phát wifi» would be cut in the middle: «bán 200 bộ bàn ghế» is a sale of «bộ bàn ghế».
MEASURE = r"cái|chiếc|kg|ký|kí|tạ(?! tay)|tấn|suất|lô|lít|mét|cuốn|quyển|đôi"
PIECE = MEASURE + (r"|bộ|cân(?! điện)|hộp|phần(?! mềm)|khóa|khoá|căn|thùng|chai|lọ|hũ|gói|túi|bao(?! cao su)|ly|cốc|cặp|con|cây|bó|bình|tuýp|quả|trái|tấm|viên")
QUANTITY = rf"(?:\d{{1,3}}(?:[.,]\d{{3}})+|\d+) ?(?!(?:{SCALES}|đồng|đ|vnđ|%|{UNITS}|đơn|khách|lượt)(?!\w)|[\d.,%])(?!(?:{PIECE})(?:$|[,.;!?]| (?:trong|mỗi|một|với|từ|đến|trước|trên|qua|tháng|ngày|tuần)(?!\w)))(?:(?:{MEASURE}) )?"
PRODUCT = Words(rf"(?<!\w)(?:(?:bán|thanh lý) (?:được |hết |thêm |ra )?{QUANTITY}(?=[^\W\d])|(?:ra mắt|khai trương|quảng bá|giới thiệu|mở bán|thanh lý|bán(?: sỉ| lẻ| buôn)?|quảng cáo|tiếp thị|tuyển sinh|kinh doanh|sản xuất|chuyên)(?: cho| về| được \d+ đơn)?"
                r"(?: (?:sản phẩm|mặt hàng|dòng|mẫu))? |(?:sản phẩm|mặt hàng)(?: chính)?(?: là|:)? )", whole=False)
# «bán bàn ghế cho quán cà phê»: the shop is the buyer, unless it is the writer's own.
SOLD_TO = Words(r"(?<!\w)(?:bán|cung cấp|phân phối)(?! hàng)(?: (?!cho )[\w.,]+){1,8} cho (?=(?:tiệm|quán|cửa hàng|shop|xưởng|phòng khám|trung tâm|salon|spa|phòng tập)(?!\w)(?! (?:của )?(?:tôi|mình|em|nhà)(?!\w)))", whole=False)
SERVICE = Words(r"(?<!\w)(?=(?:dịch vụ|khóa học|khoá học|lớp|khóa|khoá) )", whole=False)
PLACE = Words(r"(?<!\w)(?=(?:tiệm|quán|cửa hàng|shop|xưởng|phòng khám|trung tâm|nhà hàng|công ty|spa|phòng tập|salon|homestay|khách sạn) )", whole=False)
SELLER = Words(r"^(?:tiệm|quán|cửa hàng|shop|xưởng|phòng khám|trung tâm|công ty|salon|spa|nhà hàng|phòng tập|chi nhánh)(?!\w)", whole=False)
NO_PRODUCT = Words(r"^(?:(?:không|chưa|được|thêm|nhiều|hàng|hiệu quả|hơn|ra|online|sỉ|lẻ|chạy|của|đến|khách|nhanh|chậm|tốt|hết|lại|mỗi|và|ngày|tháng|tuần|hôm|facebook|google|tiktok|zalo"
                   rf"|{PERSON})(?!\w)|\d|(?:mới|sản phẩm|dịch vụ|khóa|khoá|khóa học|lớp|lớp học|tiệm|quán|shop|công ty|trung tâm)$)", whole=False)
ONLY_PLACE = Words(r"^\w+(?: hàng| khám| tâm| ty| tập| sạn)?$", whole=False)
REGION = Words(r"(?<!\w)(?:ở|tại|quanh|khu vực:?|địa bàn:?)(?: khu vực| quanh| địa bàn)? ", whole=False)
ADMIN = Words(r"^(?:quận|huyện|phường|thành phố|tp|tỉnh|miền|xã|thị trấn|thị xã|toàn quốc|cả nước)(?!\w)", whole=False)
NATIONWIDE = Words(r"toàn quốc|cả nước")
NO_REGION = Words(r"^(?:xã hội|nhà(?! trang)|trên|trong|đâu|đây|đó|sao|ngoài|mức|chỗ|cửa hàng|quán|tiệm|shop|công ty|facebook|google|tiktok|zalo|website|web|kênh|giai đoạn|lứa|độ|lớp)(?!\w)", whole=False)


# These words may also go on describing: «gia đình có trẻ nhỏ», «bánh không đường». The phrase keeps them and is marked for a look.
ON = Words(r"^(?:có|không|chưa|đang|đã|cần|muốn|bằng|từ)(?= \w)", whole=False)
HANGING = Words(r"(?: (?:có|không|chưa|đang|đã|cần|muốn|bằng|từ))+$", whole=False)


def phrase(s, at, goes_on=True):
    """The words from `at` up to the word that starts another part of the sentence; an age belongs to the people before it."""
    first = re.compile(r"\w*").match(s.text, at).end()
    end = at if s.marked and not s.raw[at:at + 1].isupper() else first  # the first word of a name is no stop: «Cần Thơ», and «da nang» without accents
    while m := s.regex(STOP).search(s.text, end):
        end = m.start()
        more = s.regex(AGE_AT).match(s.text[end:]) or goes_on and end > at and s.regex(ON).match(s.text[end:])
        if not more:
            break
        end += more.end()
    else:
        end = len(s.text)
    while end > at and s.text[end - 1] in " .!?…\"»”-–":
        end -= 1
    if hanging := s.regex(HANGING).search(s.text[at:end]):
        end = at + hanging.start()
    return Spot(s, at, end) if at < end <= at + 100 else None


def goes_on(spot):
    inside = spot.sentence.text[spot.start:spot.end]
    return any(spot.sentence.regex(ON).match(inside[m.end():]) for m in re.finditer(" ", inside) if not spot.sentence.regex(AGE_AT).match(inside[m.end():]))


def is_open(spot):
    """The phrase goes on, or stops at a word that may belong to it."""
    s, rest = spot.sentence, spot.sentence.text[spot.end:]
    place = s.regex(AT_PLACE).match(rest)
    named = place and (s.raw[spot.end + place.end():][:1].isupper() or s.has(ADMIN, rest[place.end():]))
    return goes_on(spot) or not (named or s.has(CLEAR_STOP, rest))


def phrases(sentences, words, refuse=None, goes_on=True):
    found = [phrase(s, m.end(), goes_on) for s in sentences for m in s.all(words)]
    return [spot for spot in found if spot and not (refuse and spot.sentence.has(refuse, spot.sentence.text[spot.start:spot.end]))]


def one_phrase(spots, used, doubt=is_open):
    """A phrase inside another is the same one. A short unused piece behind a comma may still belong to it, so it is pointed out."""
    spots = [spot for spot in spots if not any(len(o.words) > len(spot.words) and fold(spot.words) in fold(o.words) for o in spots)]
    if not spots:
        return None
    values, notes = listed(spot.words for spot in spots), []
    if len(values) > 1:
        notes.append("Đọc thấy nhiều ý: " + "; ".join(values) + ".")
    if any(not spot.sentence.marked or doubt(spot) for spot in spots):
        notes.append("Chưa chắc ý này bắt đầu và kết thúc ở đâu. Hãy xem lại.")
    s, _, end = spots[0]
    more = re.match(r",\s*([^,.;!?\n]+)", s.raw[end:])
    if more and len(more[1].split()) <= 5 and not any(u.meets(s, end + more.start(1), end + more.end(1)) for u in used):
        notes.append(f"Có thể còn thiếu ý sau dấu phẩy: «{more[1].strip()}».")
    return Found(values[0], not notes, " ".join(notes) or None, spots)


# --- goal -------------------------------------------------------------------------------------------------------------------------------
GOALS = tuple((label, action, Words(words)) for label, action, words in (  # the action of the buyer is named only when the words name it
    ("ra mắt", None, r"ra mắt|khai trương|mở bán"),
    ("nhận yêu cầu báo giá", "rfq", r"(?:yêu cầu|xin|nhận|hỏi|lấy) báo giá|hỏi giá"),
    ("có thông tin khách quan tâm", None, r"khách(?: hàng)? tiềm năng|để lại (?:số|thông tin|liên hệ)|leads?"),
    ("khách đặt lịch", "appointment", r"đặt (?:lịch|hẹn|chỗ|bàn)|lịch hẹn|(?:tăng|thêm|nhiều) lịch|hẹn khám|đăng ký khám"),
    ("khách đăng ký", "registration", r"tuyển sinh|đăng ký(?! khám| kinh doanh| mẫu)|ghi danh|(?:thêm|\d+) học viên"),
    ("bán được hàng", None, r"bán (?:được|thêm|nhiều|chạy|hết)|đơn hàng|(?:(?<=muốn )|(?<=cần )|(?<=mong )|(?<=phải )|(?<=định ))(?:bán|thanh lý) \d+(?! ?(?:nghìn|ngàn|k|triệu|tr|củ|tỷ|tỉ|đồng)(?!\w)|[\d.,%])|(?:ra|chốt|có|thêm|tăng|nhiều) đơn|\d+ đơn|(?:tăng|đẩy)(?: [^\W\d]+)? (?:doanh số|doanh thu)|xả hàng"),
    ("khách mua ngay", "purchase", r"đặt hàng|mua (?:online|trực tuyến|ngay)|thanh toán"),
    ("khách xin mẫu thử", "sample_request", r"(?:xin|nhận|gửi|đăng ký) mẫu(?: thử)?|dùng thử"),
    ("nhiều người biết đến", None, r"nhận biết|được biết(?: đến| tới)?|nhiều(?: [^\W\d]+){1,4} biết(?: đến| tới)?|độ phủ|phủ sóng"),
    ("khách cũ quay lại", None, r"khách (?:cũ|quen)|khách(?: hàng)? quay lại|quay lại mua"),
    ("có thêm khách", None, r"(?:thêm|nhiều|tăng|kiếm|tìm|hút|đông)(?: lượng| được| thêm)? khách(?! (?:cũ|quen|hàng tiềm năng|tiềm năng))(?: hàng)?|khách mới"),
))
WISH = Words(r"muốn|cần|mong|để")
OPENING = Words(r"^(?:\s|(?:dạ|xin chào|chào|(?:năm|tháng|tuần) (?:nay|này|sau)|hiện(?: tại)?|giờ|bên|chúng tôi|tôi|mình|em|anh|chị|đang|cũng|rất|muốn|cần|mong|định|nhờ|giúp|và)(?= ))+", whole=False)
WHY = Words(r"vì sao|tại sao|sao (?:lại |mà )?(?:không|chưa|ít)|do đâu")
TARGET = Words(r"(?:\d{1,3}(?:[.,]\d{3})+|\d+) ?(?:khách(?: hàng)?(?: mới| tiềm năng)?|đơn(?: hàng)?|học viên(?: mới)?|lịch hẹn|lượt (?:đặt(?: hàng| lịch| chỗ| bàn)?|đăng ký|xem|khách|mua)"
               r"|yêu cầu báo giá|leads?|người đăng ký)(?: ?(?:mỗi |một |/ ?)(?:ngày|tuần|tháng))?")
SALE = Words(rf"(?<!\w)(?:bán|thanh lý) (?:được |hết |thêm |ra )?(?P<q>(?:\d{{1,3}}(?:[.,]\d{{3}})+|\d+) ?(?:{PIECE}))(?!\w)", whole=False)
HAVE_NOW = Words(r"(?<!\w)(?:đang|hiện|đã|mới|chỉ|sẵn|trước)(?: [^\W\d]+){0,3} ?$", whole=False)
WANT = Words(r"muốn|cần|mục tiêu|đạt|kiếm|tăng|thêm|mong|phải có|kỳ vọng")
PERCENT = Words(r"(?<!\w)(?:tăng|thêm)(?: [^\W\d]+){0,3} \d+ ?(?:%|phần trăm(?!\w))", whole=False)


def goal_of(sentences):
    """The user's own clause, never a rewritten one; what kind of goal it is only decides the action of the buyer."""
    hits, spots = [], []
    for s in sentences:
        for label, action, words in GOALS if not s.has(WHY) else ():
            for m in s.all(words):
                start = m.start() - len(last_part(s.text[:m.start()]))
                stop = re.search(r",(?!\d)", s.text[m.end():])
                if not s.has(NEGATED, s.text[start:m.start()]) and not s.has(FAILING, s.text[m.end():]) and not past(s, m.start()):  # «khách cũ không quay lại» is a problem
                    hits.append((m.start(), label, action, s))
                    spots.append(Spot(s, start, m.end() + stop.start() if stop else len(s.text)))
    if not hits:
        return None, None
    first = spots[0]
    s, start, end = first
    at = min(m.start() for _, _, words in GOALS for m in s.all(words) if start <= m.start() < end)
    start = max((m.end() for m in s.all(WISH) if start <= m.start() < at), default=start)  # «quán tôi có 2 triệu, muốn …» starts at the wish
    if opening := s.regex(OPENING).match(s.text[start:end]):
        start += opening.end()
    words = s.raw[start:end].strip(" .!?…")
    labels, actions, notes = listed(label for _, label, *_ in hits), listed(action for _, _, action, _ in hits if action), []
    if len(labels) > 1:
        notes.append("Đọc thấy nhiều mục tiêu: " + "; ".join(labels) + ". Hãy giữ mục tiêu quan trọng nhất.")
    if not all(s.marked for *_, s in hits):
        notes.append("Câu viết không dấu, hãy xem lại.")
    return Found((words[:1].upper() + words[1:])[:LINE], not notes, " ".join(notes) or None, spots), actions[0] if len(actions) == 1 else None


def target_of(sentences):
    spots, sure, share = [], True, False
    for s in sentences:
        for m in s.all(TARGET) if not s.has(WHY) else ():
            if not s.has(HAVE_NOW, last_part(s.text[:m.start()])) and not past(s, m.start()):
                spots.append(Spot(s, *m.span()))
                sure &= bool(s.has(WANT, s.text[:m.start()]))
        for m in s.all(SALE) if not s.has(WHY) else ():
            before = last_part(s.text[:m.start()])
            if not s.has(HAVE_NOW, before) and not past(s, m.start()):
                spots.append(Spot(s, *m.span("q")))
                sure &= bool(s.has(WANT, before))
        for m in s.all(PERCENT):
            spots.append(Spot(s, *m.span()))
            share = True
    if not spots:
        return None
    if len({spot.words for spot in spots}) > 1:
        return unclear(f"Có nhiều con số: {named_words(spots)}. Con số nào là đích?", spots)
    note = "Cần nói rõ so với mức nào." if share else None if sure else "Bạn chưa nói rõ đây là con số cần đạt."
    return Found(spots[0].words, note is None, note, spots)


# --- the whole request -------------------------------------------------------------------------------------------------------------------
# «Xưởng mộc ở Bình Dương» says where the seller is; the buyers may be elsewhere.
AT_SELLER = Words(r"(?<!\w)(?:tiệm|quán|cửa hàng|shop|xưởng|nhà máy|phòng khám|nha khoa|trung tâm|trường|công ty|salon|spa|nhà hàng|phòng tập|phòng gym|chi nhánh|kho|dự án|homestay|khách sạn|resort|căn hộ|nhà phố)"
                  r"(?: (?!cho |khách |người |để )\w+){0,6} (?:ở|tại|quanh|khu vực) ?$", whole=False)


# Words that say nothing by themselves: they join parts or name a field. A piece with any other word that no field quotes is listed.
JOINING = ("tôi|mình|em|anh|chị|bên em|bên mình|bên tôi|bên|chúng tôi|chúng mình|nhà mình|bạn|ạ|nhé|nha|nhỉ|ơi|dạ|thôi|luôn|xin chào|chào|cảm ơn|cám ơn|alo|hello|xin|giúp|nhờ|hãy|và|hoặc|hay|cùng|với"
           "|là|thì|mà|nhưng|nếu|để|có thể|có|được|đang|đã|sẽ|sắp|vừa|cũng|rất|muốn|cần|mong|định|phải|chạy|trong|trên|qua|từ|đến|tới|vào|bằng|của|nên")
FILLER = (JOINING + "|cho|dành|ở|tại|quanh|chỉ|này|nay|giờ|hiện tại|hiện|không quá|tối đa|nhiều nhất|khoảng|tầm|cỡ|chừng|dưới|gần|thêm|một|mỗi|các|những|trước|hết"
          "|ngân sách|kinh phí|chi phí|budget|tổng|tiền|bỏ ra|dự chi|chi|trần|đầu tư|quảng cáo|marketing|truyền thông|ads|đăng|làm|vòng|kéo dài|thời gian|ngày|tuần|tháng|quý|năm|dịp|kênh|ưu tiên"
          "|khu vực|địa bàn|khách hàng|khách|đối tượng|sản phẩm|mặt hàng|dịch vụ|bán|giới thiệu|quảng bá|mục tiêu|kế hoạch|chiến dịch|đợt|shop|cửa hàng|quán|tiệm|công ty|cty|mở|kéo|phí|rao|tập trung|chủ yếu|bán sỉ|bán lẻ|bán buôn|thanh lý")
TRAILING = "cho|ở|tại|quanh|và|hoặc|với|trong|trên|qua|của|là|mà|thì|để|muốn|cần|ngân sách|tôi|mình|em|ạ|nhé|nha|thôi"  # «quy định» and «tiếng Anh» keep their last word
JOININGS, FILLERS, TRAILINGS = Words(JOINING), Words(FILLER), Words(TRAILING)
PLACING = Words(r"^(?:cho|dành cho|ở|tại|quanh|khu vực)(?!\w)", whole=False)
PIECES, TOKEN = re.compile(r"(?:[^,;:()\n.!?…]|[.,:](?=\w))+"), re.compile(r"[^\s«»“”\"]+")


def without(s, tokens, words):
    """The tokens that say more than `words`."""
    plain = {i for m in s.regex(words).finditer(s.text, tokens[0].start(), tokens[-1].end()) for i in range(*m.span())} if tokens else ()
    return [w for w in tokens if any(s.raw[i].isalnum() and i not in plain for i in range(*w.span()))]


def left_over(s, quoted, goal):
    """The pieces of a sentence that no field quotes and that say something. The goal is shown as written, so inside it only a group or a
    place that got no field of its own is pointed out."""
    for piece in PIECES.finditer(s.raw):
        runs = [[]]
        for w in TOKEN.finditer(s.raw, *piece.span()):
            if any(spot.meets(s, *w.span()) for spot in quoted):
                runs.append([])
            else:
                runs[-1].append(w)
        for run in runs:
            if without(s, run, FILLERS):
                start, end = without(s, run, JOININGS)[0].start(), without(s, run, TRAILINGS)[-1].end()
                if not any(spot.meets(s, start, end) for spot in goal) or s.has(PLACING, s.text[start:end]):
                    yield s.raw[start:end].strip(" -–—.,:")


def place_is_plain(spot):
    return bool(spot.sentence.has(AT_SELLER, spot.sentence.text[:spot.start])) or not (spot.words[:1].isupper() or spot.sentence.has(ADMIN, spot.sentence.text[spot.start:spot.end]))


def name_words(text):
    return f" {' '.join(re.findall(r'[^\W_]+', fold(unicodedata.normalize('NFC', text))))} "


def read(text, today, brands=()):
    """`brands` are (id, name) pairs the caller may see. The same text on the same day gives the same answer."""
    text = unicodedata.normalize("NFC", text).replace("\u00a0", " ")
    sentences = [Sentence(m[0]) for m in re.finditer(r"[^\n]+?(?:[.!?;…]+(?=\s|$)|(?=\n)|$)", text) if m[0].strip()]
    amounts = [amount for s in sentences for amount in money(s)]
    found = {"time": time_of(sentences, amounts, today), "channel": channels_of(sentences), "target": target_of(sentences)}
    found["budget"] = budget_of(amounts, found["time"])
    found["goal"], action = goal_of(sentences)

    def used(*names):
        return [a.spot for a in amounts] + [spot for name in names or found if found[name] for spot in found[name].spots]

    others = used("time", "channel", "target", "budget")
    found["region"] = one_phrase(phrases(sentences, REGION, NO_REGION, False) + [Spot(s, *m.span()) for s in sentences for m in s.all(NATIONWIDE)], others, place_is_plain)
    if found["region"] and any(spot.sentence.has(AT_SELLER, spot.sentence.text[:spot.start]) for spot in found["region"].spots):
        found["region"] = found["region"]._replace(note="Đây là nơi bạn bán. Khách của bạn cũng ở khu vực này chứ?")
    found["audience"] = one_phrase(phrases(sentences, AUDIENCE), others)
    buyers = phrases(sentences, SOLD_TO, goes_on=False)
    if not found["audience"] and buyers:
        found["audience"] = one_phrase(buyers, others)._replace(sure=False, note="Đây là nơi sẽ mua hàng của bạn, đúng không?")
    goods = one_phrase(phrases(sentences, PRODUCT, NO_PRODUCT) + phrases(sentences, SERVICE, NO_PRODUCT), others)
    buying = found["audience"].spots if found["audience"] else []
    shops = [spot for spot in phrases(sentences, PLACE, ONLY_PLACE, False) if not any(b.meets(spot.sentence, spot.start, spot.end) for b in buying)]
    shop = None if goods else one_phrase(shops, others)
    if shop or goods and goods.spots[0].sentence.has(SELLER, goods.spots[0].sentence.text[goods.spots[0].start:]):
        goods = (shop or goods)._replace(sure=False, note="Đây là nơi bán. Bạn muốn giới thiệu món hoặc dịch vụ nào?")
    found["product"] = goods
    goal = found["goal"].spots if found["goal"] else []
    quoted = [spot for name, value in found.items() if value and name != "goal" for spot in value.spots]
    unread = [words for s in sentences for words in left_over(s, quoted, goal)]
    whole = name_words(text)
    named = [key for key, name in brands if len(words := name_words(name)) > 4 and words in whole]
    fields = []
    for name, (label, needed, question, who) in FIELDS.items():
        value = found[name]
        fields.append({"id": name, "label": label, "needed": needed, "question": question, "who": who,
                       "state": "missing" if not value else "read" if value.sure else "check", "value": value.value if value else "",
                       "quotes": listed(spot.words for spot in value.spots) if value else [], "note": value.note if value else None})
    return {"version": VERSION, "read_on": today.isoformat(), "fields": fields, "buyer_action": action,
            "brand_id": named[0] if len(named) == 1 else None, "unread": listed(unread),
            "hint": "diagnosis" if any(s.has(WHY) for s in sentences) else None}


class Request(Input):
    text: Annotated[str, Field(min_length=10, max_length=4000)]


@router.post("")
def read_request(tenant_id: str, body: Request, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    """For staff who may write briefs. POST keeps the text out of addresses and access logs; nothing is written."""
    require_tenant(db, user, tenant_id, "editor")
    brands = [tuple(row) for row in db.execute(select(Brand.id, Brand.name).where(Brand.tenant_id == tenant_id))]
    return read(body.text, datetime.now(ZONE).date(), brands)
