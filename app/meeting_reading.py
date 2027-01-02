"""The notes of a meeting, read by fixed rules into sentences that look like work (C9).

Nothing is stored or decided here and no model is called: the text is data, whatever it says. Every proposal is a run of the writer's own
words. A person or a day is filled in only when the words have one meaning; two possible meanings give a choice, and what nobody said stays
empty. A sentence that refuses, asks, suggests, sets a condition or is still open never becomes work by itself: it comes back with its
reason, without a person and without a day, and somebody has to take it up on purpose."""
import re
import unicodedata
from bisect import bisect_left
from calendar import monthrange
from datetime import date, timedelta
from typing import NamedTuple

from .request_reading import Sentence, Words, fold

VERSION = "amc.meeting-reading/1"
LONGEST, TITLE = 600, 160  # of one sentence, and of the name of a task
NEAR = 180  # a day without a year that passed before the meeting belongs to the next year only when that is this close

# --- sentences ---------------------------------------------------------------------------------------------------------------------------
BULLET = re.compile(r"(?:[-–—•*+▪◦·# ]|\d{1,2}[.)](?=\s))*(?P<box>\[[ xX✓]?\] *)?")
STOP = re.compile(r"(?<![.!?;…])[.!?;…]+(?=\s|$)")
SHORT = re.compile(r"(?<!\w)(?:[acQPTqpt]|TP|Tp|Mr|Ms|Mrs|TS|ThS|BS)$")  # «a. Nam», «TP. Huế»: the dot ends no sentence
SPLIT = Words(r", ?(?:còn |và )?|; ?| và | còn ", whole=False)


def clean(text):
    """One form of the same notes: what is quoted later is a run of exactly this text."""
    return re.sub(r"[^\S\n]+", " ", unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))).strip()


def same(text):
    """The words alone, without the signs around them, to tell whether two quotes are one sentence."""
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFC", text).casefold()))


def part_of(whole, part):
    """Whether `part` is one or more whole pieces of this sentence, so that a task of the one is a task of the other."""
    s, wanted = Sentence(whole), same(part)
    cuts = [0, *(at for m in s.all(SPLIT) for at in m.span()), len(whole)]
    pieces = [same(whole[a:b]) for a, b in zip(cuts[::2], cuts[1::2])]
    for i in range(len(pieces)):
        run = ""
        for piece in pieces[i:]:
            run = f"{run} {piece}".strip()
            if run == wanted:
                return True
            if not wanted.startswith(run):
                break
    return False


def _trim(text, start, end):
    """The same run without the blanks at its ends."""
    run = text[start:end]
    return start + len(run) - len(run.lstrip()), end - len(run) + len(run.rstrip())


def _sentences(text, start, end):
    """(start, end) of every sentence of one line of the text."""
    for m in STOP.finditer(text, start, end):
        if m[0] == "." and SHORT.search(text[max(start, m.start() - 4):m.start()]):
            continue
        yield _trim(text, start, m.end())
        start = m.end()
    if text[start:end].strip():
        yield _trim(text, start, end)


# --- what never becomes work by itself ---------------------------------------------------------------------------------------------------
DO = (r"phụ trách|chịu trách nhiệm|đảm nhận|đảm nhiệm|nhận|lo|làm|viết|soạn|gửi|chụp|quay|dựng|thiết kế|đăng|gọi|liên hệ|kiểm tra|kiểm|chuẩn bị|hoàn thành|hoàn thiện"
      r"|hoàn tất|cập nhật|báo giá|báo cáo|báo lại|lập|sửa|chốt|đặt|tìm|theo dõi|lên|tổng hợp|rà soát|rà|trả lời|mời|in|mua|thuê|đo|nhập|xuất|tạo|chỉnh|duyệt|giao|chuyển"
      r"|thống kê|phân tích|ký|dịch|chạy|nộp|trình|đề nghị|hẹn|gặp|hỏi lại|nhắn|xin|lấy|mang|treo|dọn|ghi|tính|xem lại|xử lý|triển khai|tổ chức|phối hợp|hỗ trợ|bổ sung|đưa|gom|lọc|xếp|sắp xếp")
# These hold a word of refusal, of a suggestion or of the past and mean none of it.
HARMLESS = Words(r"không (?:quá|dưới|trễ|muộn|chậm|chỉ|những|gian|khí|sao)|không được (?:trễ|muộn|chậm|quá)|hàng không|số không"
                 r"|đã (?:chốt|thống nhất|quyết định|quyết|đồng ý|nhận(?: lời| việc| làm)?|duyệt|phân công|giao)"
                 r"|(?:bản|bài|gửi|làm|viết|soạn|lập|hoàn thiện|chuẩn bị|duyệt|file|các) đề xuất|trở nên")
NO_MORE = r"xin (?:rút|thôi|nghỉ|từ chối)|rút (?:lui|khỏi|tên)|thôi (?:không|phụ trách|nhận|làm)|hết phụ trách"
REASONS = (  # the first that fits is the reason; an open point and a question hold for the whole sentence
    ("question", Words(rf"ai(?= (?:sẽ|là|{DO})(?!\w))|bao giờ|(?:khi|hôm|ngày|lúc|chừng) nào(?= ?[.,!…)]|$)|thế nào|thì sao|hay không|được không|phải không|nhỉ|có nên|(?<!tài )(?<!số )(?<!dữ )(?<!nguyên )(?<!vật )(?<!chất )(?<!tư )(?<!nhiên )liệu")),
    ("undecided", Words(r"chưa (?:chốt|quyết|rõ|thống nhất|chắc|duyệt|đồng ý|ai)|không chắc|để sau|để bàn|bàn thêm|bàn sau|bàn lại|tính sau|xem sau|cần bàn|còn bàn|tạm thời|dự kiến|có lẽ|chắc là|hình như")),
    ("negated", Words(NO_MORE + rf"|ngưng|miễn (?=(?:{DO})(?!\w))|chả (?:gửi|làm|nhận|viết)|không|chưa|đừng|chẳng|khỏi (?:cần|phải|làm)|hủy|huỷ|hoãn(?! thành| thiện| tất)|tạm dừng|dừng|ngừng|từ chối|bỏ qua|bỏ việc|bỏ phần")),
    ("condition", Words(r"nếu|trong trường hợp|khi nào|tùy|tuỳ|giả sử")),
    ("suggestion", Words(r"nên|có thể|đề xuất|gợi ý|hay là|hay mình|(?<!báo )giá mà|cân nhắc|thử xem|hay thử|ý tưởng|ý kiến")),
    ("done", Words(rf"(?:đã|vừa) (?:{DO}|xong)|xong rồi|hoàn thành rồi|rồi(?= ?[.!…)]*$)")),
)
# «… trước thứ sáu à», «… chứ anh»: a question without its sign. Bare «a», «ha» and «chu» are also letters and names, so what stands before them counts.
ASKED = Words(r"(?<=\w)(?<!cho)(?<!với)(?<!của)(?<!loại)(?<!hạng)(?<!án)(?<!bản)(?<!mẫu)(?<!gặp)(?<!gọi) (?P<w>à|hả|hở|chứ|chăng)(?: (?:anh|chị|em|bạn|mọi người|cả nhà))?(?= ?[,.!…)]|$)", whole=False)
WHOLE = ("question", "undecided")
AGAIN = Words(r"(?:việc|phần|cái|chuyện|ý|điều|bài) (?:này|đó|ấy|kia|trên)")
# What is left of «Nam không nhận được việc này» when it says nothing new.
REFUSAL = Words(rf"(?<!\w)(?:không|chưa|chẳng|từ chối|rút|bận|nghỉ|ngưng|{NO_MORE})(?!\w)", whole=False)
EMPTY = {fold(word) for word in "được nổi kịp nữa đâu rồi lời việc phần này đó ấy kia trên nhé ạ nhận làm cho thể muốn còn đồng ý tham gia theo rảnh chịu phụ trách chắc lắm vì do khỏi lui nên và".split()}
NOBODY = Words(r"^(?:(?:nhưng|tuy nhiên|mà) ?,? ?)?(?:(?:anh|chị|em|bạn|cô|chú|bác) (?:ấy |này |đó )?)?(?:(?:cũng|vẫn|đã|đang|xin) ){0,3}(?=(?:không|chưa|chẳng|từ chối|rút|xin)(?!\w))", whole=False)
BUT = Words(r"^(?:nhưng|tuy nhiên)(?!\w)", whole=False)
HEAD_OPEN = Words(r"ý tưởng|câu hỏi|thắc mắc|tồn đọng|góp ý|ý kiến|để ngỏ|còn mở")
HEAD_TASKS = Words(r"việc (?:cần làm|phải làm|sau họp|tiếp theo|được giao)|phân công|công việc|đầu việc|to ?do|action(?: items?)?")
MACHINE = re.compile(r"(?<!\w)AI(?!\w)")


def meant(s):
    """The words of a sentence with the harmless ones blanked, place for place; «AI» in capitals is a machine and asks nothing."""
    text = s.regex(HARMLESS).sub(lambda m: " " * len(m[0]), s.text)
    for m in () if s.raw.isupper() else MACHINE.finditer(s.raw):
        text = text[:m.start()] + "  " + text[m.end():]
    return text


def reason_of(text, only=None):
    """Why these words are no work by themselves, or None."""
    s = Sentence(text)
    if "?" in text or any(text[m.start("w")].islower() for m in s.all(ASKED)):
        return "question"
    left = meant(s)
    return next((name for name, words in REASONS if (only is None or name in only) and s.has(words, left)), None)


# --- days --------------------------------------------------------------------------------------------------------------------------------
NUMBER = {word: n for n, word in enumerate("một hai ba bốn năm sáu bảy tám chín mười".split(), 1)}
NUMBER |= {fold(word): n for word, n in NUMBER.items()}
WEEKDAY = {"hai": 0, "ba": 1, "tư": 2, "tu": 2, "năm": 3, "nam": 3, "sáu": 4, "sau": 4, "bảy": 5, "bẩy": 5, "bay": 5}
NOT_DAY = "".join(rf"(?<!\b{word} )" for word in "bài lần phần mục người cái số bản đợt ý án".split())  # «phương án thứ hai», not «đại lý thứ hai»
NAMED = Words(NOT_DAY + r"(?:thứ (?P<w>hai|ba|tư|năm|sáu|bảy|bẩy|[2-7])(?![/\d])|t(?P<t>[2-7])(?![/\d])|(?P<s>chủ nhật|cn))"
              r"(?: (?P<q>tuần này|tuần sau nữa|tuần tới nữa|tuần sau|tuần tới|tuần trước|tuần rồi|này|tới(?! \d)|sau(?! khi| đó| \d)|vừa rồi|rồi|trước(?! khi| \d)))?")
DATE = Words(r"(?<![\w/.-])(?P<d>\d{1,2})(?P<m1>[/.-])(?P<m>\d{1,2})(?:[/.-](?P<y>\d{4}|\d\d))?(?![\w/-]|[.,]\d)", whole=False)
SPELLED = Words(r"(?P<d>\d{1,2}) tháng (?P<m>\d{1,2})(?:(?: năm |/)(?P<y>\d{4}))?(?![/\d])")
ONLY_DAY = Words(r"(?<!mỗi )(?<!hàng )(?<!một )ngày (?P<d>\d{1,2})(?! ?[/.-] ?\d| tháng \d|\d)(?: (?P<q>tháng này|tháng sau|tháng tới))?")
TODAY = Words(r"hôm nay|trong ngày(?! \d| mai| kia| mốt)|cuối ngày(?! \d)|chiều nay|tối nay")
TOMORROW = Words(r"(?:ngày|sáng|trưa|chiều|tối) mai")
MORROW = Words(r"(?<!khuyến )mai")
AFTER = Words(r"ngày kia|ngày mốt")
COUNTED = Words(rf"(?P<b>trong(?: vòng)? |sau )?(?P<n>\d{{1,3}}|{'|'.join(w for w in NUMBER if ord(max(w)) > 127 or w in ('hai', 'ba'))}) (?P<u>ngày|tuần)(?! làm việc)(?P<l> nữa| tới)?")
VAGUE = Words(r"(?:mùng )?\d{1,2} tết|(?:rằm )?(?:\d{1,2} )?tháng (?:chạp|giêng)|mùng \d{1,2}|trước tết|dịp tết"
              r"|(?P<w>cuối|đầu|giữa)? ?(?P<u>tuần|tháng|quý|năm) ?(?P<q>này|sau|tới|nay)?|sớm|gấp|asap|\d{1,3} ngày làm việc")
CUE = Words(r"trước|hạn(?: chót| cuối| nộp| là)?|deadline|chậm nhất|muộn nhất|đến|tới|hết|xong|kịp|nộp")
CLOCK = r"\d{1,2} ?(?:h|g|giờ|:)(?:\d\d)?"
# What may stand between such a word and its day, read one piece after the other: «hạn là 17h chiều thứ sáu, ngày …».
BETWEEN = Words(rf"[ :,(]|(?:là|hết|ngày|mùng|hôm|sáng|trưa|chiều|tối|vào|trong|cuối|lúc|khoảng|thứ \w+|t[2-7]|chủ nhật|cn|{CLOCK})(?!\w)", whole=False)
HOUR = re.compile(rf"(?<!\w){CLOCK}|(?<!\w){fold(CLOCK)}")
HOUR_AFTER = Words(rf"^ ?(?:lúc )?{CLOCK}", whole=False)
OWN = Words(r"^[ ,(–-]*(?:(?:ngày|tức|là|hôm) ){0,3}$", whole=False)  # between a weekday and its own date
ALSO = Words(r"^[ ,(]*(?:và|hoặc(?: là)?|hay(?: là)?|rồi|với|[&+/–-])?[ ,]*(?:(?:ngày|hôm|vào|là) ){0,3}$", whole=False)  # before one more day of the same kind
EITHER = Words(r"hoặc")
OR_ELSE = Words(r"^[ ,(]*(?:hoặc|hay)(?!\w)", whole=False)
LUNAR = Words(r"âm lịch|lịch âm")
LUNAR_AFTER = Words(r"^[ ,(]*(?:âm|âl|al|tết|tháng (?:chạp|giêng))(?!\w)", whole=False)
LUNAR_BEFORE = Words(r"(?<!\w)âm[ :,(]*(?:(?:ngày|là) ){0,2}$", whole=False)
AGAIN_AND_AGAIN = Words(r"(?:mỗi|từng) (?:ngày|tuần|tháng|quý|sáng|chiều|tối|thứ \w+|t[2-7]|chủ nhật|cn)|các (?:ngày thứ|thứ (?:hai|ba|tư|năm|sáu|bảy|[2-7])|t[2-7]|chủ nhật)"
                        r"|(?:hàng|hằng) ngày(?! (?:mai|kia|mốt|\d))|(?:hàng|hằng) (?:tuần|tháng|quý)(?! (?:này|sau|tới|trước(?! thứ| ngày| \d)|rồi|\d))|định kỳ")
LENGTH = r"(?:\d{1,3}|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|vài|mấy) (?:ngày|tuần|tháng|hôm|tiếng)"
LENGTH_BEFORE = Words(rf"(?<!\w){LENGTH} $", whole=False)
LENGTH_AFTER = Words(rf"^,? ?{LENGTH}(?!\w)", whole=False)
SINCE = Words(r"(?<!\w)(?:sau|từ|kể từ|hôm|bắt đầu(?: từ| vào)?)(?: ngày| hôm)? ?$", whole=False)
EVENT = Words(r"họp|sự kiện|khai trương|hội chợ|diễn ra|ra mắt|công tác|nghỉ|gặp|khai mạc|đám|tiệc|lễ|theo (?:mẫu|bản)")
NEARBY = 80  # of the words before a day, how many letters may hold its cue


class Day(NamedTuple):
    """Words of a sentence that name a day, and the days they can mean from the day of the meeting on."""
    start: int
    end: int
    days: tuple
    sure: bool
    note: str | None = None
    strong: bool = False


class Cue(NamedTuple):
    """The word that makes a day a deadline: «trước», «hạn», «xong»."""
    start: int
    word: str
    hour: bool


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
    if q in ("tuan sau", "tuan toi", "tuan sau nua", "tuan toi nua"):
        return (here + timedelta(days=14 if q.endswith("nua") else 7),), True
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


def _cue(s, at):
    """The cue of the day that begins at this place, or None. The words between are taken one by one, so a long row of them costs one walk."""
    for m in s.regex(CUE).finditer(s.text, max(0, at - NEARBY), at):
        place = m.end()
        while place < at and (step := s.regex(BETWEEN).match(s.text, place, at)):
            place = step.end()
        if place == at:
            return Cue(m.start(), fold(m[0]), bool(HOUR.search(s.text, m.end(), at)))
    return None


def _pairs(s, dates, weekdays):
    """{place of a weekday: place of its own date} of «thứ hai 04/01, thứ sáu 08/01». A date has one weekday: the one that fits it, then the nearest."""
    near = []
    for w, (m, read) in enumerate(weekdays):
        for d, (at, days, _, _) in enumerate(dates):
            gap = s.text[m.end():at.start()] if m.end() <= at.start() else s.text[at.end():m.start()]
            if len(gap) <= 20 and s.has(OWN, gap):
                fits = bool(read and days and {day.weekday() for day in read[0]} & {day.weekday() for day in days})
                near.append((not fits, len(gap), m.end() > at.start(), w, d))
    pairs = {}
    for *_, w, d in sorted(near):
        if w not in pairs and d not in pairs.values():
            pairs[w] = d
    return pairs


def days_of(s, met):
    """Every day the sentence names, in its order; the days of the past are left out."""
    found, raw = [], s.raw
    lunar, again = s.has(LUNAR), s.has(AGAIN_AND_AGAIN)

    def take(m, days, sure, note=None, numbered=False):
        if any(m.start() < f.end and f.start < m.end() for f in found):
            return
        start, end = m.span()
        before, after = s.text[max(0, start - NEARBY):start], s.text[end:end + NEARBY]
        cue = _cue(s, start)
        if not cue and s.has(SINCE, before):
            days = ()
            note = "«{}» là mốc bắt đầu, không phải hạn."
        if numbered and days and (lunar or s.has(LUNAR_AFTER, after) or s.has(LUNAR_BEFORE, before)):
            days, sure, note = (), False, "«{}» là ngày âm lịch. Hãy chọn ngày dương."
        if again and days:
            sure, note = False, f"«{raw[again.start():again.end()]}» là việc lặp lại. Hạn lần đầu là ngày nào?"
        note = note and note.format(raw[start:end])
        if cue and days and cue.word == "truoc" and not cue.hour and not s.has(HOUR_AFTER, after):
            if s.has(LENGTH_BEFORE, s.text[max(0, cue.start - NEARBY):cue.start]) or s.has(LENGTH_AFTER, after):  # «3 ngày trước 15/1»
                sure, note = False, f"Hạn được đếm lùi từ «{raw[start:end]}». Hạn là ngày nào?"
            else:
                named, days = days, tuple(max(met, day - timedelta(days=1)) for day in days)  # «trước ngày 15» ends with the 14th
                if days != named:
                    note = " ".join(filter(None, (note, f"Câu viết «trước {raw[start:end]}» nên hạn là hết ngày liền trước.")))
        if days and all(day < met for day in days):
            note = f"«{raw[start:end]}» đã qua trước ngày họp."
        found.append(Day(start, end, tuple(day for day in days if day >= met), sure, note, bool(cue)))

    dates = [(m, *_numbered(m, met)) for m in s.all(SPELLED)]
    for m in s.all(DATE):
        before = s.text[max(0, m.start() - NEARBY):m.start()]
        cued = _cue(s, m.start()) or re.search(r"(?:(?:thứ|thu) \w+|\bt[2-7]|\bcn|chủ nhật|chu nhat)[ ,(]*$|(?:ngày|ngay|hôm|hom|mùng|mung|vào|vao) $", before)
        if not m["y"] and m["m1"] != "/" and not cued:  # «15-20 bài», «1.5 triệu»
            continue
        days, sure, note = _numbered(m, met)
        if days or cued or m["y"]:
            dates.append((m, days, sure and bool(cued or m["y"]), note))
    weekdays = [(m, _weekday(m, met)) for m in s.all(NAMED)]
    pairs = _pairs(s, dates, weekdays)
    for w, d in pairs.items():  # «thứ sáu, 08/01»: one day said twice, or two that do not agree
        (named, read), (m, days, sure, note) = weekdays[w], dates[d]
        if read and days and all(day.weekday() != read[0][0].weekday() for day in days):
            days, sure = tuple(sorted({*days, *(day for day in read[0] if day >= met)})), False
            note = f"«{raw[named.start():named.end()]}» và «{raw[m.start():m.end()]}» không phải một ngày."
        dates[d] = (m, days, sure or bool(read and days and not note), note)
    for m, days, sure, note in dates:
        take(m, days, sure, note, numbered=True)
    for w, (m, read) in enumerate(weekdays):
        if read and w not in pairs:
            take(m, *read)
    for m in s.all(ONLY_DAY):
        number, q = int(m["d"]), fold(m["q"] or "")
        month = met.replace(day=1)
        if q in ("thang sau", "thang toi") or not q and number < met.day:
            month = _next_month(month)
        day = _date(month.year, month.month, number)
        take(m, (day,) if day else (), bool(day), None if day else "«{}» không phải ngày có trên lịch.", numbered=True)
    for words, n in ((TODAY, 0), (TOMORROW, 1), (AFTER, 2)):
        for m in s.all(words):
            take(m, (met + timedelta(days=n),), True)
    for m in s.all(MORROW) if s.marked else ():
        name = s.raw[m.start()].isupper()
        if name and not m.start():
            take(m, (met + timedelta(days=1),), False, "«{}» có thể là ngày mai, cũng có thể là tên người.")
        elif not (name or re.search(rf"(?:{HONOUR})\.? $", s.text[max(0, m.start() - 10):m.start()])):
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
    return _together(s, sorted(found))


def _together(s, found):
    """«hạn 5/1 hoặc 7/1», «hạn 5/1, 7/1»: a day joined to a deadline is meant as one too, and then nobody has said which."""
    for i, day in enumerate(found):
        if i and (gap := s.text[found[i - 1].end:day.start]) is not None and (s.has(EITHER, gap) or len(gap) <= 30 and s.has(ALSO, gap)):
            strong = day.strong or found[i - 1].strong
            found[i - 1], found[i] = found[i - 1]._replace(strong=strong), day._replace(strong=strong)
        if s.has(OR_ELSE, s.text[day.end:day.end + 20]):
            found[i] = found[i]._replace(sure=False)
    return found


def due_of(s, met):
    """{due, dues, due_note}: one day when the words say one, several to choose from, or nothing."""
    every = days_of(s, met)
    found = [day for day in every if day.strong] or every
    days = sorted({day for one in found for day in one.days})
    notes = list(dict.fromkeys(one.note for one in found if one.note))
    sure = len(days) == 1 and all(one.sure for one in found)
    if sure and not found[0].strong and s.has(EVENT, s.text[:next(one for one in found if one.days).start]):
        sure = False
        notes.append("Ngày này có thể là ngày của sự kiện. Có phải hạn của việc không?")
    if len(days) > 1 and sum(bool(one.days) for one in found) > 1 or len(days) > 1 and not notes:
        notes.append("Câu này nhắc nhiều ngày. Hãy chọn một.")
    if days and not sure and not notes:
        notes.append("Chưa chắc ngày này là hạn. Hạn là ngày nào?")
    return {"due": days[0].isoformat() if sure else None, "dues": [] if sure else [day.isoformat() for day in days], "due_note": " ".join(notes) or None}


# --- people ------------------------------------------------------------------------------------------------------------------------------
HONOUR = "anh|chị|em|bạn|cô|chú|bác|ông|bà|a|c|mr|ms|mrs"
HONOURS = {*HONOUR.split("|"), "chi", "ban", "co", "chu", "bac", "ong", "ba"}
TOKEN = re.compile(r"[^\W_]+(?:['’][^\W_]+)*|[^\w\s]")
DOES = Words(rf"^(?:(?:sẽ|cũng|vẫn|đã|đang|phải|cần|được giao|tiếp tục|chủ động|trực tiếp|cùng|thì|là người) ){{0,4}}(?:{DO}|sẽ|phải|cần|được giao)(?!\w)", whole=False)
SPEAKS = Words(r"^(?:cũng |đã |vừa )?(?:nói|bảo|hỏi(?! lại)|nhắc|cho biết|cho rằng|cho hay|báo(?! giá| cáo| lại)|chia sẻ|nêu|thắc mắc|đề xuất|góp ý|muốn|thấy|nghĩ|lo ngại|lo rằng|phản ánh|kể|khen|chê)(?!\w)", whole=False)
# The escaped letter keeps «bận» out of bare text, where it cannot be told from «bán» and «bạn».
REFUSES = Words(rf"^(?:(?:cũng|vẫn|đã|đang|sẽ|xin|thì) ){{0,3}}(?:không|chưa|chẳng|từ chối|đừng|khỏi|b\u1eadn|nghỉ|rút|{NO_MORE})(?!\w)", whole=False)
GIVEN = Words(r"(?<!\w)(?:(?:giao|phân công|bàn giao|chuyển)(?: việc| phần)?(?: này| đó)?(?: lại)?(?: cho)?|nhờ|do|để|người (?:làm|phụ trách|thực hiện|nhận|lo)(?: là)?:?|phụ trách(?: là|:)|@) ?(?=[\w@])", whole=False)
# «Lan mời Nam viết bài»: one asks and another is asked, so the sentence does not say who is in charge.
ASKS = Words(r"^(?:(?:sẽ|cũng|đã|vừa|phải|cần) ){0,3}(?:đề nghị|mời|nhắn|xin|hẹn|gọi|cần|gặp|hỏi lại|đưa|hỗ trợ|phối hợp)(?: với| cho)?(?!\w)", whole=False)
OUTSIDE = Words(r"^\(?(?:bên|khách|phía)(?!\w)", whole=False)  # «anh Nam bên xưởng» may be another Nam
LEAD = {"và", "va", "còn", "con", "riêng", "rieng", "thì", "thi", "@", "nhưng", "nhung", "tuy", "nhiên", "nhien", "mà", "ma"}
ONE_OF = {"hoặc", "hoac", "hay", "/"}
JOIN = {"và", "va", "&", "+", ",", "cùng", "cung", "với", "voi", *ONE_OF}
ANYBODY = {"ai", "người", "nguoi", "một", "mot", "team", "nhóm", "nhom", "bên", "ben"}
MARKS = {",", ":", ";", "(", "–", "-", "—", "→", ">"}


# A capital at the start of a sentence followed by work is a name, also when nobody here has it, unless it is one of these.
THINGS = set("khách việc bài ảnh hàng giá đơn file video hãy nhớ nếu khi mọi cả ai team nhóm bên phòng tôi mình chúng bản mẫu nhà tất các những một người phần kế lịch hạn mục"
             " không chưa facebook fanpage instagram tiktok youtube zalo linkedin website".split())
UNNAMED = Words(rf"^(?:em|tôi|mình|chúng (?:tôi|ta|mình)|bên (?:em|mình|tôi)|(?:team|nhóm|phòng|bộ phận)(?: [^\W\d]+){{0,2}}) (?:sẽ |cần |phải )?(?:{DO})(?!\w)", whole=False)
FRONT = 120  # how many letters after a name can say what the person does


class Token(NamedTuple):
    raw: str
    low: str
    start: int
    end: int


def tokens_of(s):
    return [Token(m[0], s.text[m.start():m.end()], *m.span()) for m in TOKEN.finditer(s.raw)]


class People:
    """The colleagues who may take work, by the names they gave themselves."""

    def __init__(self, staff):
        self.words, self.ends, self.parts, self.bare = set(), {}, {}, {}
        for row in staff:
            name = tuple(unicodedata.normalize("NFC", row["name"] or "").casefold().split())
            self.words |= {*name}
            folded = tuple(map(fold, name))
            for n in range(len(name)):
                self.ends.setdefault(name[n:], []).append(row["id"])
                self.bare.setdefault(folded[n:], []).append(row["id"])
            for part in {(word,) for word in name[:1] + name[-2:]} | {name[:n] for n in range(2, len(name))}:
                self.parts.setdefault(part, []).append(row["id"])

    def match(self, words, bare):
        """(ids, strong): a whole name or its last words name somebody, any other word of a name only may."""
        words = tuple(word.casefold() for word in words)
        if strong := self.ends.get(words):
            return strong, True
        return self.parts.get(words) or bare and self.bare.get(tuple(map(fold, words))) or [], False


class Who(NamedTuple):
    ids: list
    strong: bool
    honoured: bool
    words: str
    next: int  # the token after the name


def after(s, tokens, i):
    """What follows from this token on, as far as it can matter."""
    return s.text[tokens[i].start:tokens[i].start + FRONT] if i < len(tokens) else ""


def person_at(s, tokens, i, people):
    """The person named at this token: a colleague, or after a word of address also a name nobody here has."""
    honoured = False
    while i < len(tokens) and tokens[i].low in HONOURS and i + 1 < len(tokens):
        honoured, i = True, i + 1
        if tokens[i].raw == "." and i + 1 < len(tokens):
            i += 1
    run = []
    for n, token in enumerate(tokens[i:i + 5], i):
        if not token.raw[0].isalpha() or not (token.raw[0].isupper() or token.low in people.words or not s.marked and honoured and not run):
            break
        if run and token.low not in people.words and (token.low in THINGS or s.has(DOES, after(s, tokens, n))):  # «Lan Viết bài»
            break
        run.append(token)
    for n in range(len(run), 0, -1):
        ids, strong = people.match([token.raw for token in run[:n]], not s.marked)
        if ids and (strong or honoured or run[0].raw[0].isupper()):
            longer = n  # «Lan Phương» is not our Lan
            while longer < len(run) and run[longer].raw[0].isupper():
                longer += 1
            return Who(ids, strong and longer == n, honoured, s.raw[run[0].start:run[longer - 1].end], i + longer)
    capital = [token for token in run if token.raw[0].isupper()]
    return Who([], False, True, s.raw[capital[0].start:capital[-1].end], i + len(run)) if honoured and capital else None


def stranger_at(s, tokens, i):
    """A name nobody here has, with no word of address: capitals, and then what the person does or refuses."""
    j = i
    while j < min(i + 4, len(tokens)) and tokens[j].raw[0].isupper() and tokens[j].low not in THINGS and not s.has(DOES, after(s, tokens, j)):
        j += 1
    rest = after(s, tokens, j)
    if j > i and (s.has(DOES, rest) or s.has(REFUSES, rest)):
        return Who([], False, False, s.raw[tokens[i].start:tokens[j - 1].end], j)
    return None


def doers(s, people, days=()):
    """Who the sentence says does the work, who refuses it, and whether it speaks of somebody doing or refusing anything at all."""
    tokens, text = tokens_of(s), meant(s)
    ends = {end for day in days for end in (day.end, day.end + 1)}
    starts = {0} | {i + 1 for i, token in enumerate(tokens) if token.raw in MARKS or token.low in ("thì", "thi")} | {i for i, token in enumerate(tokens) if token.start in ends}
    named, refused, speaks_of_work, known = [], [], False, {}

    def at(i):
        if i not in known:
            known[i] = person_at(s, tokens, i, people) if i < len(tokens) else None
        return known[i]

    def group(i):
        """A name and those joined to it: «Nam và chị Lan», «Nam (hoặc Lan)»."""
        who = at(i)
        all_of, one_of, opened = [who] if who else [], False, False
        while who and len(all_of) < 8:
            k = who.next
            while k < min(who.next + 3, len(tokens)) and tokens[k].low in JOIN | {"("}:
                k += 1
            joined = {token.low for token in tokens[who.next:k]}
            who = at(k) if joined & JOIN else None
            one_of |= bool(joined & {"hoặc", "hoac"} or "hay" in joined and k < len(tokens) and tokens[k].low in ANYBODY)  # «Nam hoặc ai đó»
            opened |= "(" in joined
            all_of += [who] if who else []
        if opened and all_of[-1].next < len(tokens) and tokens[all_of[-1].next].raw == ")":
            all_of[-1] = all_of[-1]._replace(next=all_of[-1].next + 1)
        if all_of and (one_of or s.has(OUTSIDE, after(s, tokens, all_of[-1].next))):
            all_of = [who._replace(strong=False) for who in all_of]
        return all_of

    def either(i):
        return group(i) or [who for who in (stranger_at(s, tokens, i),) if who]

    past = 0
    for i in sorted(starts):
        if i < past:  # inside the names already read
            continue
        while i < len(tokens) and tokens[i].low in LEAD:
            i += 1
        found = either(i)
        if not found:
            continue
        j = past = found[-1].next
        rest = after(s, tokens, j)
        if s.has(SPEAKS, rest):
            continue
        if s.has(REFUSES, text[tokens[j].start:tokens[j].start + FRONT] if rest else ""):
            speaks_of_work = True
            refused += found
            continue
        if rest and not s.has(DOES, rest):  # «Nam không chỉ gửi báo giá»: the harmless words say nothing of the work
            rest = text[tokens[j].start:tokens[j].start + FRONT].lstrip() or rest
        alone = not rest or rest[0] in ").:"
        # Without a word of address or of work a capital letter may only start a sentence: «Hoa tươi», «Mai họp lại».
        if s.has(DOES, rest) or alone and i and not rest.startswith(":") and tokens[i - 1].raw in MARKS - {","} or rest.startswith(":") and i <= 1 or found[0].honoured and i == 0 and rest and not alone:
            speaks_of_work = True
            if i == 0 and found[0].words.casefold() == "mai" and not found[0].honoured:  # or tomorrow
                found[0] = found[0]._replace(strong=False)
            if asks := s.has(ASKS, rest):
                k = next((k for k in range(j, min(j + 8, len(tokens))) if tokens[k].start >= tokens[j].start + asks.end()), len(tokens))
                other = either(k)
                if other and s.has(DOES, after(s, tokens, other[-1].next)):
                    found = found + other
            named += found
    places = [token.start for token in tokens]
    for m in s.all(GIVEN):
        if found := group(bisect_left(places, m.end())):
            speaks_of_work = True
            named += found
    return named, refused, speaks_of_work or bool(s.has(UNNAMED))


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


def _pieces(s, people):
    """(start, end) of each task of «Nam viết bài, Lan chụp ảnh»: the sentence is cut where both sides begin with somebody who does something.
    A name nobody here has cuts it as well, so a colleague who changes a name does not change the pieces."""
    tokens, known = tokens_of(s), {}
    places = [token.start for token in tokens]

    def begins(at):
        i = bisect_left(places, at)
        if i not in known:
            who = i < len(tokens) and (person_at(s, tokens, i, people) or stranger_at(s, tokens, i))
            rest = after(s, tokens, who.next) if who else ""
            known[i] = bool(rest and (s.has(DOES, rest) or s.has(REFUSES, rest)))
        return known[i]

    start, found = 0, []
    for m in s.all(SPLIT):
        if begins(start) and begins(m.end()):
            found.append((start, m.start()))
            start = m.end()
    return [_trim(s.raw, *piece) for piece in (*found, (start, len(s.raw)))]


def title_of(quote):
    words = quote.strip(" .,;:!?…")
    if len(words) <= TITLE:
        return words
    return words[:TITLE].rsplit(" ", 1)[0]


def _piece(quote, sentence, met, people, scope):
    """(looks like work, proposal, who does it, who refuses it) of one piece of a sentence."""
    s = Sentence(quote)
    days = days_of(s, met)
    named, refused, speaks_of_work = doers(s, people, days)
    looks = bool(speaks_of_work or s.has(WORK) or any(day.strong for day in days) or (days or scope["item"]) and s.has(STARTS) or scope["tasks"])
    reason = scope["reason"] or reason_of(sentence, WHOLE) or ("negated" if refused and not named else reason_of(quote))
    item = {"quote": quote, "title": title_of(quote), "reason": reason, "person_id": None, "people": [], "person_note": None, "due": None, "dues": [],
            "due_note": None, "post": bool(s.has(POST)), "channel": None}
    channels = [name for name, words in CHANNELS.items() if s.has(words)]
    if item["post"] and len(channels) == 1:
        item["channel"] = channels[0]
    if looks and not reason:
        item |= person_of(named) | due_of(s, met)
        if not named and scope["people"]:
            item |= {"people": scope["people"], "person_note": "Tên người nằm ở dòng trên, không nằm trong câu này. Hãy chọn người."}
    return looks, item, named, refused


def _means(named):
    """What tells one person from another across sentences: the colleague, and the last word of the name."""
    return {one for who in named for one in who.ids} | {"«" + fold(who.words.split()[-1]) for who in named}


def _taken_back(quote, refused, doing):
    """The proposal that a short refusal right after it takes back: «Nam gửi báo giá. Nam không nhận.» A refusal that names new work does not."""
    s = Sentence(quote)
    alone = s.has(NOBODY)
    if not (refused or alone):
        return None
    words = same(fold(s.regex(REFUSAL).sub(" ", s.text if refused else s.text[alone.end():])))
    left = {*words.split()} - EMPTY - HONOURS - LEAD - {word for who in refused for word in same(fold(who.words)).split()}
    for item, who in reversed(doing[-12:] if refused else doing[-1:]):
        if (not refused or _means(refused) & who) and left <= {*same(fold(item["quote"])).split()}:
            return item
    return None


def read(text, met, staff):
    """`staff` are the colleagues who may take work. The same notes, day and colleagues give the same answer.

    `start` and `end` are the place of the quote in `text`, the notes as they were read, counted in characters."""
    people, items, others, too_long = People(staff), [], 0, 0
    nothing = {"reason": None, "tasks": False, "people": []}
    scope, listed, seen, doing = nothing, False, set(), []
    text, below = clean(text), 0

    def take_back(item):
        item |= {"reason": "later", "person_id": None, "people": [], "person_note": None, "due": None, "dues": [], "due_note": None}
        doing[:] = [pair for pair in doing if pair[0] is not item]

    for line in text.split("\n"):
        above, below = below, below + len(line) + 1
        mark = BULLET.match(line)
        from_, to = _trim(text, above + mark.end(), above + len(line))
        body = text[from_:to]
        if not any(letter.isalnum() for letter in body):
            continue
        heading = len(body) <= LONGEST and (body.endswith(":") or "#" in mark[0])
        if heading:  # it speaks for the lines below it
            s = Sentence(body)
            named, _, _ = doers(s, people)
            scope = {"reason": reason_of(body) or ("undecided" if s.has(HEAD_OPEN) else None), "tasks": bool(s.has(HEAD_TASKS)),
                     "people": list(dict.fromkeys(one for who in named for one in who.ids))}
            scope["tasks"] |= bool(scope["people"])
            listed = False
            continue
        if listed and not mark[0].strip():  # the list under the heading has ended
            scope, listed = nothing, False
        listed |= bool(mark[0].strip())
        ticked = mark["box"] and re.search(r"[xX✓]", mark["box"])
        for first, last in _sentences(text, from_, to):
            sentence = text[first:last]
            if not same(sentence):  # signs alone
                continue
            if len(sentence) > LONGEST:  # the person is told; nobody can check a proposal that quotes half a page
                too_long += 1
                continue
            s, before = Sentence(sentence), items[-1] if items else None
            reason = reason_of(sentence)
            short = len(sentence.split()) <= 8
            if before and not before["reason"] and reason in ("negated", "undecided") and (s.has(AGAIN) or short and s.has(BUT)):
                take_back(before)
                others += 1
                continue
            for start, end in _pieces(s, people):
                quote = sentence[start:end]
                here = scope | ({"reason": "done"} if ticked else {}) | ({"tasks": True} if mark["box"] else {}) | {"item": bool(mark[0].strip())}
                looks, item, named, refused = _piece(quote, sentence, met, people, here)
                if not named and item["reason"] in ("negated", "undecided") and (earlier := _taken_back(quote, refused, doing)):
                    take_back(earlier)
                    others += 1
                elif not looks:
                    others += 1
                elif (key := (same(quote), "?" in quote)) not in seen:  # a question does not hide its answer
                    seen.add(key)
                    items.append(item | {"start": first + start, "end": first + end, "sentence": sentence})
                    if not item["reason"]:
                        doing.append((items[-1], _means(named) | {*item["people"]}))
    return {"version": VERSION, "meeting_day": met.isoformat(), "text": text, "items": items, "others": others, "too_long": too_long}
