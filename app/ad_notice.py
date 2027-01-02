"""Does the text of a statement tell people that it is advertising? A reminder computed when the item is read.
It finds words only. AMC does not know whether this is advertising, who counts as an influencer, or what people see and hear besides the text.
So every state asks, blocks nothing and is never stored, and no state says that the duty is met: a notice in the first sentence covers «right
before», not «during». Source, read on 2 January 2027: the consolidated Advertising Law 225/2026/VBHN-LQ-VPQH, both rules in force since
1 January 2026. Điều 15a khoản 3 điểm b: an influencer gives notice right before and during the advertising. Điều 23 khoản 2 điểm a and đ:
advertising on the net carries a clear mark, and so does sponsored content of a social network user. The law asks platforms for a marking
feature (điểm d) and does not say that this label alone is enough."""
import re
import unicodedata

from .text_hygiene import comparable

BASIS = ("Lời nhắc, không phải kết luận pháp lý. Luật Quảng cáo: người có ảnh hưởng phải báo ngay trước và trong khi quảng cáo "
         "(Điều 15a khoản 3); quảng cáo trên mạng phải có dấu hiệu phân biệt (Điều 23 khoản 2). Hai quy định này có hiệu lực từ 01/01/2026. "
         "Nguồn: văn bản hợp nhất 225/2026/VBHN-LQ-VPQH, đọc ngày 02/01/2027.")
_IF = "Nếu đây là quảng cáo, kể cả khi người nói chỉ được tặng quà hoặc tài trợ dưới hình thức khác: "
TEXTS = {
    "missing": _IF + "người xem có được báo ngay trước và trong khi quảng cáo không? Máy chưa thấy lời báo trong nội dung này. "
               "Lời báo có thể là chữ, hình hoặc tiếng. Luật không nói rõ chỉ dùng nhãn của nền tảng là đủ.",
    "later": _IF + "lời báo đang đứng sau câu đầu. Người xem có được báo ngay trước và trong khi quảng cáo không? Có cần đưa lời báo lên đầu không?",
    "at_start": "Câu đầu có từ giống lời báo quảng cáo. Đó có đúng là lời báo cho nội dung này không? Trong khi quảng cáo, người xem có còn "
                "được báo không? Người duyệt cần đọc lại.",
}
# A sponsor of a race or a gift from a relative is no notice: «tài trợ» counts only when it is said of the content itself.
_CONTENT = r"\b(?:bài|bài viết|clip|video|nội dung|livestream|phiên live)(?: này)?"
NOTICE = (
    r"#(?:quảng_?cáo|quangcao|qc|ads?|sponsored|được_?tài_?trợ|duoctaitro|tài_?trợ|taitro)\b",
    r"[\[(] ?(?:qc|quảng cáo|ads?|tài trợ|được tài trợ) ?[\])]",
    r"^\W*(?:qc|quảng cáo) ?[:|–-]",
    r"\b(?:đây|này) là (?:\w+ ){0,3}quảng cáo\b", r"\b(?:bài|clip|video|nội dung|livestream|phiên live) quảng cáo\b", r"\bhợp tác quảng cáo\b",
    _CONTENT + r" (?:được |do )(?:[^.!?,\n]{1,40} )?tài trợ\b", _CONTENT + r" tài trợ bởi\b", r"\bsponsored\b", r"\bpaid partnership\b",
)
DENIED = r"\b(?:không|chưa|chẳng|ko)\b(?:[^\w.!?,;\n]+\w+){0,3}[^\w.!?,;\n]*$"


def _bare(text):
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c)).replace("đ", "d")


def state_of(text):
    """«at_start» only when the first sentence or line carries the notice; a hashtag at the end of a post comes too late."""
    shown = comparable(text).casefold().strip()
    shape = _bare if _bare(shown) == shown else str
    starts = [found.start() for pattern in NOTICE for found in re.finditer(shape(pattern), shown) if not re.search(shape(DENIED), shown[:found.start()])]
    if not starts:
        return "missing"
    first = re.search(r"[.!?](?=\s)|\n", shown)
    return "at_start" if first is None or min(starts) < first.start() else "later"


def notice(kind, text):
    """Only a statement is asked about: image rights and claims are not words that a person says for pay."""
    if kind != "statement":
        return None
    state = state_of(text)
    return {"state": state, "text": TEXTS[state], "basis": BASIS}
