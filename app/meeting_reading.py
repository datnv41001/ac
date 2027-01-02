"""The notes of a meeting, read by fixed rules into sentences that look like work (C9).

Nothing is stored or decided here and no model is called: the text is data, whatever it says. Every proposal is a run of the writer's own
words. A person or a day is filled in only when the words have one meaning; two possible meanings give a choice, and what nobody said stays
empty. A sentence that refuses, asks, suggests, sets a condition or is still open never becomes work by itself: it comes back with its
reason, without a person and without a day, and somebody has to take it up on purpose."""
import re
import unicodedata
from calendar import monthrange
from datetime import date, timedelta
from typing import NamedTuple

from .request_reading import Sentence, Words, fold

VERSION = "amc.meeting-reading/1"
LONGEST, TITLE = 600, 160  # of one sentence, and of the name of a task
NEAR = 180  # a day without a year that passed before the meeting belongs to the next year only when that is this close

# --- sentences ---------------------------------------------------------------------------------------------------------------------------
BULLET = re.compile(r"[ ]*(?:(?:[-–—•*+▪◦·]+|#{1,6}|\d{1,2}[.)](?=\s))[ ]*)*(?P<box>\[[ xX✓]?\][ ]*)?")
STOP = re.compile(r"[.!?;…]+(?=\s|$)")
SHORT = re.compile(r"(?:^|[^\w])(?:[acQPTqpt]|TP|Tp|Mr|Ms|Mrs|TS|ThS|BS)$")  # «a. Nam», «TP. Huế»: the dot ends no sentence
SPLIT = Words(r", ?(?:còn |và )?|; ?| và | còn ", whole=False)


def clean(text):
    """One form of the same notes: what is quoted later is a run of exactly this text."""
    return re.sub(r"[^\S\n]+", " ", unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))).strip()


def same(text):
    """The words alone, to tell whether two quotes are one sentence."""
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def _sentences(line):
    start = 0
    for m in STOP.finditer(line):
        if m[0] == "." and SHORT.search(line[start:m.start()]):
            continue
        yield line[start:m.end()].strip()
        start = m.end()
    if line[start:].strip():
        yield line[start:].strip()


# --- what never becomes work by itself ---------------------------------------------------------------------------------------------------
DO = (r"phụ trách|chịu trách nhiệm|đảm nhận|đảm nhiệm|nhận|lo|làm|viết|soạn|gửi|chụp|quay|dựng|thiết kế|đăng|gọi|liên hệ|kiểm tra|kiểm|chuẩn bị|hoàn thành|hoàn thiện"
      r"|hoàn tất|cập nhật|báo giá|báo cáo|báo lại|lập|sửa|chốt|đặt|tìm|theo dõi|lên|tổng hợp|rà soát|rà|trả lời|mời|in|mua|thuê|đo|nhập|xuất|tạo|chỉnh|duyệt|giao|chuyển"
      r"|thống kê|phân tích|ký|dịch|chạy|nộp|trình|đề nghị|hẹn|gặp|hỏi lại|nhắn|xin|lấy|mang|treo|dọn|ghi|tính|xem lại|xử lý|triển khai|tổ chức|phối hợp|hỗ trợ|bổ sung|đưa|gom|lọc|xếp|sắp xếp")
# These hold a word of refusal, of a suggestion or of the past and mean none of it.
HARMLESS = Words(r"không (?:quá|dưới|trễ|muộn|chậm|chỉ|những|gian|khí|sao)|không được (?:trễ|muộn|chậm|quá)|hàng không|số không"
                 r"|đã (?:chốt|thống nhất|quyết định|quyết|đồng ý|nhận(?: lời| việc| làm)?|duyệt|phân công|giao)"
                 r"|(?:bản|bài|gửi|làm|viết|soạn|lập|hoàn thiện|chuẩn bị|duyệt|file|các) đề xuất|trở nên")
REASONS = (  # the first that fits is the reason; an open point and a question hold for the whole sentence
    ("question", Words(r"ai (?=sẽ|là|nhận|làm|phụ trách|lo)|bao giờ|thế nào|hay không|được không|phải không|nhỉ|có nên|liệu")),
    ("undecided", Words(r"chưa (?:chốt|quyết|rõ|thống nhất|chắc|duyệt|đồng ý|ai)|không chắc|để sau|để bàn|bàn thêm|bàn sau|bàn lại|tính sau|xem sau|cần bàn|còn bàn|tạm thời|dự kiến|có lẽ|chắc là|hình như")),
    ("negated", Words(r"không|chưa|đừng|chẳng|khỏi (?:cần|phải|làm)|hủy|huỷ|hoãn(?! thành| thiện| tất)|tạm dừng|dừng|ngừng|từ chối|bỏ qua|bỏ việc|bỏ phần")),
    ("condition", Words(r"nếu|trong trường hợp|khi nào|tùy|tuỳ|giả sử")),
    ("suggestion", Words(r"nên|có thể|đề xuất|gợi ý|hay là|hay mình|giá mà|cân nhắc|thử xem|hay thử|ý tưởng|ý kiến")),
    ("done", Words(rf"(?:đã|vừa) (?:{DO}|xong)|xong rồi|hoàn thành rồi")),
)
WHOLE = ("question", "undecided")
AGAIN = Words(r"(?:việc|phần|cái|chuyện|ý|điều|bài) (?:này|đó|ấy|kia|trên)")
BUT = Words(r"^(?:nhưng|tuy nhiên)(?!\w)", whole=False)
HEAD_OPEN = Words(r"ý tưởng|câu hỏi|thắc mắc|tồn đọng|góp ý|ý kiến|để ngỏ|còn mở")
HEAD_TASKS = Words(r"việc (?:cần làm|phải làm|sau họp|tiếp theo|được giao)|phân công|công việc|đầu việc|to ?do|action(?: items?)?")


def reason_of(text, only=None):
    """Why these words are no work by themselves, or None."""
    s = Sentence(text)
    left = s.regex(HARMLESS).sub(lambda m: " " * len(m[0]), s.text)
    if "?" in text:
        return "question"
    return next((name for name, words in REASONS if (only is None or name in only) and s.has(words, left)), None)


# --- days --------------------------------------------------------------------------------------------------------------------------------
NUMBER = {word: n for n, word in enumerate("một hai ba bốn năm sáu bảy tám chín mười".split(), 1)}
NUMBER |= {fold(word): n for word, n in NUMBER.items()}
WEEKDAY = {"hai": 0, "ba": 1, "tư": 2, "tu": 2, "năm": 3, "nam": 3, "sáu": 4, "sau": 4, "bảy": 5, "bẩy": 5, "bay": 5}
NOT_DAY = "".join(rf"(?<!\b{word} )" for word in "bài lần phần mục người cái số bản đợt ý án".split())  # «phương án thứ hai», not «đại lý thứ hai»
NAMED = Words(NOT_DAY + r"(?:thứ (?P<w>hai|ba|tư|năm|sáu|bảy|bẩy|[2-7])(?![/\d])|t(?P<t>[2-7])(?![/\d])|(?P<s>chủ nhật|cn))"
              r"(?: (?P<q>tuần này|tuần sau|tuần tới|tuần trước|tuần rồi|này|tới(?! \d)|sau(?! khi| đó| \d)|vừa rồi|rồi|trước(?! khi| \d)))?")
DATE = Words(r"(?<![\w/.-])(?P<d>\d{1,2})(?P<m1>[/.-])(?P<m>\d{1,2})(?:[/.-](?P<y>\d{4}|\d\d))?(?![\w/-]|[.,]\d)", whole=False)
SPELLED = Words(r"(?P<d>\d{1,2}) tháng (?P<m>\d{1,2})(?:(?: năm |/)(?P<y>\d{4}))?(?![/\d])")
ONLY_DAY = Words(r"(?<!mỗi )(?<!hàng )(?<!một )ngày (?P<d>\d{1,2})(?! ?[/.-] ?\d| tháng \d|\d)(?: (?P<q>tháng này|tháng sau|tháng tới))?")
TODAY = Words(r"hôm nay|trong ngày(?! \d)|cuối ngày(?! \d)|chiều nay|tối nay")
TOMORROW = Words(r"(?:ngày|sáng|trưa|chiều|tối) mai")
MORROW = Words(r"(?<!khuyến )mai")
AFTER = Words(r"ngày kia|ngày mốt")
COUNTED = Words(rf"(?P<b>trong(?: vòng)? |sau )?(?P<n>\d{{1,3}}|{'|'.join(w for w in NUMBER if ord(max(w)) > 127 or w in ('hai', 'ba'))}) (?P<u>ngày|tuần)(?! làm việc)(?P<l> nữa| tới)?")
VAGUE = Words(r"(?P<w>cuối|đầu|giữa)? ?(?P<u>tuần|tháng|quý|năm) ?(?P<q>này|sau|tới|nay)?|sớm|gấp|asap|\d{1,3} ngày làm việc|trước tết|dịp tết")
STRONG = Words(r"(?P<w>trước|hạn(?: chót| cuối| nộp| là)?|deadline|chậm nhất|muộn nhất|đến|tới|hết|xong|kịp|nộp)"
               r"(?P<h>(?: |:|là|hết|ngày|hôm|sáng|trưa|chiều|tối|vào|trong|cuối|thứ \w+|t[2-7]|chủ nhật|cn|,|\(|\d{1,2} ?(?:h|g|giờ|:)(?:\d\d)?)*)$", whole=False)
SINCE = Words(r"(?<!\w)(?:sau|từ|kể từ|hôm|bắt đầu(?: từ| vào)?)(?: ngày| hôm)? ?$", whole=False)
EVENT = Words(r"họp|sự kiện|khai trương|hội chợ|diễn ra|ra mắt|công tác|nghỉ|gặp|khai mạc|đám|tiệc|lễ")
HOUR_AFTER = Words(r"^ ?(?:lúc )?\d{1,2} ?(?:h|g|giờ|:)", whole=False)


class Day(NamedTuple):
    """Words of a sentence that name a day, and the days they can mean from the day of the meeting on."""
    start: int
    end: int
    days: tuple
    sure: bool
    note: str | None = None
    strong: bool = False


def vn(day):
    return day.strftime("%d/%m/%Y")


def _date(year, month, day):
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _next_month(first):
    return first.replace(year=first.year + first.month // 12, month=first.month % 12 + 1, day=1)


def _weekday(m, met):
    number = 6 if m["s"] else int(m["t"] or m["w"]) - 2 if (m["t"] or m["w"]).isdigit() else WEEKDAY[m["w"]]
    monday, q = met - timedelta(days=met.weekday()), fold(m["q"] or "")
    here, coming = monday + timedelta(days=number), met + timedelta(days=(number - met.weekday()) % 7)
    if q in ("tuan truoc", "tuan roi", "vua roi", "roi", "truoc"):
        return None
    if q == "tuan nay":
        return (here,), True
    if q in ("tuan sau", "tuan toi"):
        return (here + timedelta(days=7),), True
    if q in ("toi", "sau"):  # of this week or of the next one: both are said
        later = here + timedelta(days=7)
        return ((coming,), True) if coming == later else (tuple(sorted({coming, later} - {met})), coming == met)
    if coming == met:  # said on that very weekday
        return (met, met + timedelta(days=7)), False
    return (coming,), True


def _numbered(m, met):
    """(days, sure, note) of 15/1, 15/1/2027 or «15 tháng 1»."""
    if m["y"]:
        found = _date(int(m["y"]) + (2000 if len(m["y"]) == 2 else 0), int(m["m"]), int(m["d"]))
        return ((found,), True, None) if found else ((), False, "«{}» không phải ngày có trên lịch.")
    found = _date(met.year, int(m["m"]), int(m["d"]))
    later = _date(met.year + 1, int(m["m"]), int(m["d"]))
    if not (found or later):
        return (), False, "«{}» không phải ngày có trên lịch."
    if found and found >= met:
        return (found,), True, None
    if later and (later - met).days <= NEAR:
        return (later,), True, None
    return (later,) if later else (), False, "«{}» đã qua trước ngày họp. Có phải năm sau không?"


def days_of(s, met):
    """Every day the sentence names, in its order; the days of the past are left out."""
    found, raw = [], s.raw

    def take(m, days, sure, note=None):
        if any(m.start() < f.end and f.start < m.end() for f in found):
            return
        before = s.text[:m.start()]
        strong = s.has(STRONG, before)
        if not strong and s.has(SINCE, before):
            days = ()
            note = "«{}» là mốc bắt đầu, không phải hạn."
        note = note and note.format(raw[m.start():m.end()])
        if strong and days and fold(strong["w"]) == "truoc" and not re.search(r"\d ?(?:h|g|:)", fold(strong["h"])) and not s.has(HOUR_AFTER, s.text[m.end():]):
            named, days = days, tuple(max(met, day - timedelta(days=1)) for day in days)  # «trước ngày 15» ends with the 14th
            if days != named:
                note = " ".join(filter(None, (note, f"Câu viết «trước {raw[m.start():m.end()]}» nên hạn là hết ngày liền trước.")))
        gone = [day for day in days if day < met]
        if gone and len(gone) == len(days):
            note, sure = f"«{raw[m.start():m.end()]}» đã qua trước ngày họp.", False
        found.append(Day(m.start(), m.end(), tuple(day for day in days if day >= met), sure, note, bool(strong)))

    for m in s.all(SPELLED):
        take(m, *_numbered(m, met))
    for m in s.all(DATE):
        before = s.text[:m.start()]
        weekday = re.search(r"(?:(?:thứ|thu) \w+|t[2-7]|cn|chủ nhật|chu nhat)[ ,(]*$", before)
        cued = s.has(STRONG, before) or weekday or re.search(r"(?:ngày|ngay|hôm|hom|mùng|mung|vào|vao) $", before)
        if not m["y"] and m["m1"] != "/" and not cued:  # «15-20 bài», «1.5 triệu»
            continue
        days, sure, note = _numbered(m, met)
        if days or cued or m["y"]:
            take(m, days, sure and bool(cued or m["y"]), note)
    dated = list(found)
    for m in s.all(NAMED):
        near = next((f for f in dated if 0 <= f.start - m.end() <= 8 or 0 <= m.start() - f.end <= 3), None)
        read = _weekday(m, met)
        if near and read and near.days:  # «thứ sáu, 08/01»: one day said twice, or two that do not agree
            number = read[0][0].weekday()
            shift = 1 if near.note and "liền trước" in near.note else 0
            if all((day + timedelta(days=shift)).weekday() != number for day in near.days):
                found[found.index(near)] = near._replace(days=tuple(sorted({*near.days, *(day for day in read[0] if day >= met)})), sure=False,
                                                         note=f"«{raw[m.start():m.end()]}» và «{raw[near.start:near.end]}» không phải một ngày.")
            continue
        if read:
            take(m, *read)
    for m in s.all(ONLY_DAY):
        number, q = int(m["d"]), fold(m["q"] or "")
        month = met.replace(day=1)
        if q in ("thang sau", "thang toi") or not q and number < met.day:
            month = _next_month(month)
        day = _date(month.year, month.month, number)
        take(m, (day,) if day else (), bool(day), None if day else "«{}» không phải ngày có trên lịch.")
    for words, n in ((TODAY, 0), (TOMORROW, 1), (AFTER, 2)):
        for m in s.all(words):
            take(m, (met + timedelta(days=n),), True)
    for m in s.all(MORROW) if s.marked else ():
        name = s.raw[m.start()].isupper()
        if name and not m.start():
            take(m, (met + timedelta(days=1),), False, "«{}» có thể là ngày mai, cũng có thể là tên người.")
        elif not (name or re.search(rf"(?:{HONOUR})\.? $", s.text[:m.start()])):
            take(m, (met + timedelta(days=1),), True)
    for m in s.all(COUNTED):
        if not (m["b"] or m["l"]):
            continue
        count = int(m["n"]) if m["n"].isdigit() else NUMBER[m["n"]]
        last = met + timedelta(days=count * (7 if m["u"] in ("tuần", "tuan") else 1))
        take(m, (last,), fold(m["l"] or "") == " nua", None if fold(m["l"] or "") == " nua" else "«{}» được tính từ ngày họp. Đúng ngày này không?")
    if not found:
        for m in s.all(VAGUE):
            days, w, u, q = (), fold(m["w"] or ""), fold(m["u"] or ""), fold(m["q"] or "")
            if u and not (w or q):
                continue
            if w == "cuoi" and u == "tuan":
                friday = met - timedelta(days=met.weekday()) + timedelta(days=4 + (7 if q in ("sau", "toi") else 0))
                days = tuple(friday + timedelta(days=n) for n in range(3))
            elif w == "cuoi" and u in ("thang", "quy", "nam"):
                month = {"thang": met.month, "quy": (met.month + 2) // 3 * 3, "nam": 12}[u]
                first = date(met.year, month, 1)
                if q in ("sau", "toi"):
                    first = _next_month(first) if u == "thang" else date(met.year + (u == "nam" or month == 12), 12 if u == "nam" else month % 12 + 3, 1)
                days = (first.replace(day=monthrange(first.year, first.month)[1]),)
            days = tuple(day for day in days if day >= met)
            found.append(Day(m.start(), m.end(), days, False, f"«{raw[m.start():m.end()].strip()}» chưa phải một ngày. Hạn là ngày nào?"))
            break
    return sorted(found)


def due_of(s, met):
    """{due, dues, due_note}: one day when the words say one, several to choose from, or nothing."""
    every = days_of(s, met)
    found = [day for day in every if day.strong] or every
    days = sorted({day for one in found for day in one.days})
    notes = list(dict.fromkeys(one.note for one in found if one.note))
    sure = len(days) == 1 and all(one.sure for one in found if one.days)
    if sure and not found[0].strong and s.has(EVENT, s.text[:next(one for one in found if one.days).start]):
        sure = False
        notes.append("Ngày này có thể là ngày của sự kiện. Có phải hạn của việc không?")
    if len(days) > 1 and not notes:
        notes.append("Câu này hiểu được nhiều ngày. Hãy chọn một.")
    return {"due": days[0].isoformat() if sure else None, "dues": [] if sure else [day.isoformat() for day in days], "due_note": " ".join(notes) or None}


# --- people ------------------------------------------------------------------------------------------------------------------------------
HONOUR = "anh|chị|em|bạn|cô|chú|bác|ông|bà|a|c|mr|ms|mrs"
HONOURS = {*HONOUR.split("|"), "chi", "ban", "co", "chu", "bac", "ong", "ba"}
TOKEN = re.compile(r"[^\W_]+(?:['’][^\W_]+)*|[^\w\s]")
DOES = Words(rf"^(?:(?:sẽ|cũng|vẫn|đã|đang|phải|cần|được giao|tiếp tục|chủ động|trực tiếp|cùng|thì|là người) )*(?:{DO}|sẽ|phải|cần|được giao)(?!\w)", whole=False)
SPEAKS = Words(r"^(?:cũng |đã |vừa )?(?:nói|bảo|hỏi(?! lại)|nhắc|cho biết|cho rằng|cho hay|báo(?! giá| cáo| lại)|chia sẻ|nêu|thắc mắc|đề xuất|góp ý|muốn|thấy|nghĩ|lo ngại|lo rằng|phản ánh|kể|khen|chê)(?!\w)", whole=False)
REFUSES = Words(r"^(?:cũng |vẫn |đã |xin )*(?:không|chưa|chẳng|từ chối|đừng|khỏi)(?!\w)", whole=False)
GIVEN = Words(r"(?<!\w)(?:(?:giao|phân công|bàn giao|chuyển)(?: việc| phần)?(?: này| đó)?(?: lại)?(?: cho)?|nhờ|do|để|người (?:làm|phụ trách|thực hiện|nhận|lo)(?: là)?:?|phụ trách(?: là|:)|@) ?(?=[\w@])", whole=False)
LEAD = {"và", "va", "còn", "con", "riêng", "rieng", "thì", "thi", "@"}
JOIN = {"và", "va", "&", "+", ",", "cùng", "cung", "với", "voi"}
MARKS = {",", ":", ";", "(", "–", "-", "—", "→", ">"}


# A capital at the start of a sentence followed by work is a name, also when nobody here has it, unless it is one of these.
THINGS = set("khách việc bài ảnh hàng giá đơn file video hãy nhớ nếu khi mọi cả ai team nhóm bên phòng tôi mình chúng bản mẫu nhà tất các những một".split())
UNNAMED = Words(rf"^(?:em|tôi|mình|chúng (?:tôi|ta|mình)|bên (?:em|mình|tôi)|(?:team|nhóm|phòng|bộ phận)(?: [^\W\d]+){{0,2}}) (?:sẽ |cần |phải )?(?:{DO})(?!\w)", whole=False)


class Token(NamedTuple):
    raw: str
    low: str
    start: int
    end: int


class People:
    """The colleagues who may take work, by the names they gave themselves."""

    def __init__(self, staff):
        self.rows = [(row["id"], tuple(unicodedata.normalize("NFC", row["name"]).casefold().split())) for row in staff if row["name"]]
        self.words = {word for _, name in self.rows for word in name}

    def match(self, words, bare):
        """(ids, strong): a whole name or its last words name somebody, any other word of a name only may."""
        words = tuple(word.casefold() for word in words)
        strong = [who for who, name in self.rows if name[-len(words):] == words]
        if strong:
            return strong, True
        weak = [who for who, name in self.rows if len(words) == 1 and words[0] in name[:1] + name[-2:] or len(words) > 1 and words == name[:len(words)]]
        if weak or not bare:
            return weak, False
        folded = tuple(fold(word) for word in words)
        return [who for who, name in self.rows if tuple(fold(word) for word in name)[-len(words):] == folded], False


class Who(NamedTuple):
    ids: list
    strong: bool
    honoured: bool
    words: str
    next: int  # the token after the name


def person_at(s, tokens, i, people):
    """The person named at this token: a colleague, or after a word of address also a name nobody here has."""
    honoured = False
    while i < len(tokens) and tokens[i].low in HONOURS and i + 1 < len(tokens):
        honoured, i = True, i + 1
        if tokens[i].raw == "." and i + 1 < len(tokens):
            i += 1
    run = []
    for token in tokens[i:i + 5]:
        if not token.raw[0].isalpha() or not (token.raw[0].isupper() or token.low in people.words or not s.marked and honoured and not run):
            break
        run.append(token)
    for n in range(len(run), 0, -1):
        ids, strong = people.match([token.raw for token in run[:n]], not s.marked)
        if ids and (strong or honoured or run[0].raw[0].isupper()):
            return Who(ids, strong, honoured, s.raw[run[0].start:run[n - 1].end], i + n)
    capital = [token for token in run if token.raw[0].isupper()]
    return Who([], False, True, s.raw[capital[0].start:capital[-1].end], i + len(run)) if honoured and capital else None


def doers(s, people, days=()):
    """Who the sentence says does the work, and whether it speaks of somebody doing or refusing anything at all."""
    tokens = [Token(m[0], s.text[m.start():m.end()], *m.span()) for m in TOKEN.finditer(s.raw)]
    starts = {0} | {i + 1 for i, token in enumerate(tokens) if token.raw in MARKS or token.low in ("thì", "thi")} | {
        i for i, token in enumerate(tokens) if any(day.end <= token.start <= day.end + 1 for day in days)}
    named, speaks_of_work = [], False

    def group(i):
        """A name and those joined to it: «Nam và chị Lan»."""
        who = person_at(s, tokens, i, people)
        all_of = [who] if who else []
        while who and who.next < len(tokens) and tokens[who.next].low in JOIN:
            who = person_at(s, tokens, who.next + 1, people)
            all_of += [who] if who else []
        return all_of

    def stranger(i):
        run = []
        for token in tokens[i:i + 4]:
            if not token.raw[0].isupper() or token.low in THINGS or s.has(DOES, s.text[token.start:]):
                break
            run.append(token)
        j = i + len(run)
        return [Who([], False, False, s.raw[run[0].start:run[-1].end], j)] if run and j < len(tokens) and s.has(DOES, s.text[tokens[j].start:]) else []

    for i in sorted(starts):
        while i < len(tokens) and tokens[i].low in LEAD:
            i += 1
        found = group(i) or stranger(i)
        if not found:
            continue
        j = found[-1].next
        rest = s.text[tokens[j].start:] if j < len(tokens) else ""
        if s.has(SPEAKS, rest):
            continue
        if s.has(REFUSES, rest):
            speaks_of_work = True
            continue
        alone = not rest or rest[0] in ").:"
        # Without a word of address or of work a capital letter may only start a sentence: «Hoa tươi», «Mai họp lại».
        if s.has(DOES, rest) or alone and i and not rest.startswith(":") and tokens[i - 1].raw in MARKS - {","} or rest.startswith(":") and i <= 1 or found[0].honoured and i == 0 and rest and not alone:
            speaks_of_work = True
            if i == 0 and found[0].words.casefold() == "mai" and not found[0].honoured:  # or tomorrow
                found[0] = found[0]._replace(strong=False)
            named += found
    for m in s.all(GIVEN):
        i = next((i for i, token in enumerate(tokens) if token.start >= m.end()), None)
        if i is not None and (found := group(i)):
            speaks_of_work = True
            named += found
    return named, speaks_of_work or bool(s.has(UNNAMED))


def person_of(named):
    """{person_id, people, person_note}: one colleague, several to choose from, or nobody."""
    groups = {who.words.casefold(): who for who in named}
    ids = list(dict.fromkeys(one for who in groups.values() for one in who.ids))
    unknown = [who.words for who in groups.values() if not who.ids]
    if len(groups) == 1 and len(ids) == 1 and next(iter(groups.values())).strong:
        return {"person_id": ids[0], "people": [], "person_note": None}
    notes = []
    if len(groups) > 1:
        notes.append("Câu này nhắc nhiều người: " + ", ".join(who.words for who in groups.values()) + ". Ai chịu trách nhiệm chính?")
    elif len(ids) > 1:
        notes.append(f"Có {len(ids)} đồng nghiệp hợp với tên «{next(iter(groups.values())).words}». Hãy chọn đúng người.")
    elif ids:
        notes.append(f"«{next(iter(groups.values())).words}» có phải người này không?")
    if unknown:
        notes.append("Chưa có đồng nghiệp nào nhận việc được mang tên " + ", ".join(f"«{words}»" for words in unknown) + ".")
    return {"person_id": None, "people": ids, "person_note": " ".join(notes) or None}


# --- work of a post ----------------------------------------------------------------------------------------------------------------------
POST = Words(r"(?:viết|đăng|làm|soạn|dựng|quay|lên|sửa|thiết kế)(?: [^\W\d]+){0,2} (?:bài(?! học| tập| báo cáo)|caption|video|clip|reel|status|story)|bài (?:đăng|viết|post)|caption")
CHANNELS = {"facebook": Words("facebook|fanpage|fb"), "instagram": Words("instagram|insta|ig"), "tiktok": Words("tiktok|tik tok"), "youtube": Words("youtube"),
            "zalo": Words("zalo"), "linkedin": Words("linkedin"), "website": Words("website|trang web|web|blog")}
WORK = Words(rf"phụ trách|chịu trách nhiệm|đảm nhận|hạn(?: chót| cuối| nộp)?|deadline|(?<!khách )cần|phải (?:{DO})|việc cần làm|to ?do|chậm nhất|muộn nhất")
STARTS = Words(rf"^(?:(?:hãy|nhớ|tiếp tục|và) )?(?:{DO})(?!\w)", whole=False)


def _pieces(sentence, people):
    """«Nam viết bài, Lan chụp ảnh» is two tasks: the sentence is cut where both sides begin with somebody who does something."""
    def begins(text):
        s = Sentence(text)
        token = TOKEN.match(text)
        if not token:
            return False
        first = text[token.start():]
        head = Sentence(first)
        tokens = [Token(m[0], head.text[m.start():m.end()], *m.span()) for m in TOKEN.finditer(first)]
        who = person_at(head, tokens, 0, people)
        rest = head.text[tokens[who.next].start:] if who and who.next < len(tokens) else ""
        return bool(who and (s.has(DOES, rest) or s.has(REFUSES, rest)))

    s, start, found = Sentence(sentence), 0, []
    for m in s.all(SPLIT):
        if begins(sentence[start:m.start()]) and begins(sentence[m.end():]):
            found.append(sentence[start:m.start()])
            start = m.end()
    return [*found, sentence[start:]]


def title_of(quote):
    words = quote.strip(" .,;:!?…")
    if len(words) <= TITLE:
        return words
    return words[:TITLE].rsplit(" ", 1)[0]


def _piece(quote, sentence, met, people, scope):
    """(looks like work, proposal) of one piece of a sentence."""
    s = Sentence(quote)
    days = days_of(s, met)
    named, speaks_of_work = doers(s, people, days)
    looks = bool(speaks_of_work or s.has(WORK) or any(day.strong for day in days) or (days or scope["item"]) and s.has(STARTS) or scope["tasks"])
    reason = scope["reason"] or reason_of(sentence, WHOLE) or reason_of(quote)
    item = {"quote": quote, "title": title_of(quote), "reason": reason, "person_id": None, "people": [], "person_note": None, "due": None, "dues": [],
            "due_note": None, "post": bool(s.has(POST)), "channel": None}
    channels = [name for name, words in CHANNELS.items() if s.has(words)]
    if item["post"] and len(channels) == 1:
        item["channel"] = channels[0]
    if looks and not reason:
        item |= person_of(named) | due_of(s, met)
        if not named and scope["people"]:
            item |= {"people": scope["people"], "person_note": "Tên người nằm ở dòng trên, không nằm trong câu này. Hãy chọn người."}
    return looks, item


def read(text, met, staff):
    """`staff` are the colleagues who may take work. The same notes, day and colleagues give the same answer."""
    people, items, others, too_long = People(staff), [], 0, 0
    nothing = {"reason": None, "tasks": False, "people": []}
    scope, listed, seen = nothing, False, set()
    for line in clean(text).split("\n"):
        mark = BULLET.match(line)
        body = line[mark.end():].strip()
        if not any(letter.isalnum() for letter in body):
            continue
        heading = len(body) <= LONGEST and (body.endswith(":") or "#" in mark[0])
        if heading:  # it speaks for the lines below it
            s = Sentence(body)
            named, _ = doers(s, people)
            scope = {"reason": reason_of(body) or ("undecided" if s.has(HEAD_OPEN) else None), "tasks": bool(s.has(HEAD_TASKS)),
                     "people": list(dict.fromkeys(one for who in named for one in who.ids))}
            scope["tasks"] |= bool(scope["people"])
            listed = False
            continue
        if listed and not mark[0].strip():  # the list under the heading has ended
            scope, listed = nothing, False
        listed |= bool(mark[0].strip())
        ticked = mark["box"] and re.search(r"[xX✓]", mark["box"])
        for sentence in _sentences(body):
            if len(sentence) > LONGEST:  # the person is told; nobody can check a proposal that quotes half a page
                too_long += 1
                continue
            s, last = Sentence(sentence), items[-1] if items else None
            reason = reason_of(sentence)
            short = len(sentence.split()) <= 8
            if last and not last["reason"] and reason in ("negated", "undecided") and (s.has(AGAIN) or short and s.has(BUT)):
                last |= {"reason": "later", "person_id": None, "people": [], "person_note": None, "due": None, "dues": [], "due_note": None}
                others += 1
                continue
            for quote in _pieces(sentence, people):
                quote = quote.strip()
                here = scope | ({"reason": "done"} if ticked else {}) | ({"tasks": True} if mark["box"] else {}) | {"item": bool(mark[0].strip())}
                looks, item = _piece(quote, sentence, met, people, here)
                if not looks:
                    others += 1
                elif same(quote) not in seen:
                    seen.add(same(quote))
                    items.append(item)
    return {"version": VERSION, "meeting_day": met.isoformat(), "items": items, "others": others, "too_long": too_long}
