"""Does the text of a paid statement tell people that it is advertising, and early enough? A reminder computed when the item is read.
It finds words only. AMC does not know whether the speaker is paid, and the notice may stand in a platform label or on the picture, so the
line asks, blocks nothing and is never stored. Source, read on 2 January 2027: the consolidated Advertising Law 225/2026/VBHN-LQ-VPQH,
Điều 15a khoản 3 điểm b (notice right before and during the advertising) and Điều 23 khoản 2 điểm đ (a mark on advertising in social posts)."""
import re
import unicodedata

from .text_hygiene import comparable

BASIS = ("Lời nhắc, không phải kết luận pháp lý. Theo Điều 15a khoản 3 và Điều 23 khoản 2 Luật Quảng cáo, "
         "văn bản hợp nhất 225/2026/VBHN-LQ-VPQH, đọc ngày 02/01/2027.")
TEXTS = {
    "missing": "Nếu người nói nhận tiền hoặc quà: người xem có được báo ngay từ đầu rằng đây là quảng cáo không? Máy chưa thấy lời báo "
               "trong nội dung này. Lời báo có thể nằm ở nhãn của nền tảng hoặc chữ trên hình.",
    "later": "Nếu người nói nhận tiền hoặc quà: lời báo quảng cáo đang đứng sau câu đầu. Có nên đưa lên đầu không?",
    "at_start": "Câu đầu có từ giống lời báo quảng cáo. Đó có đúng là lời báo cho nội dung này không? Người duyệt cần đọc lại.",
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
    # The source stands where there is something to do; a notice that was found needs one short line only.
    return {"state": state, "text": TEXTS[state], "basis": None if state == "at_start" else BASIS}
