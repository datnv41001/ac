"""The words of the weekly report. One plain text for the portal, the approval and the printed page: a heading is a line in capitals, an item
starts with "- ". The screen lays out exactly this text, so what is printed is what was approved."""
from datetime import date

from .knowledge_store import parse_time
from .period_report import ZONE

DAYS = ("thứ Hai", "thứ Ba", "thứ Tư", "thứ Năm", "thứ Sáu", "thứ Bảy", "Chủ nhật")


def _count(value):
    return f"{value:,}".replace(",", ".")


def said(fact):
    """The figure in words. A figure nobody recorded says so; it is never a zero."""
    value = fact["value"]
    if value is None:
        text = "chưa đo được" if fact.get("why") else "chưa ghi nhận phiếu nào"
    elif fact["unit"] == "vnd":
        text = _count(value) + " đ" + (f" ({_count(fact['count'])} phiếu)" if "count" in fact else "")
    else:
        text = _count(value) + (f" trên {_count(fact['of'])}" if "of" in fact else "")
    if fact.get("names"):
        text += " (" + ", ".join(fact["names"]) + ")"
    return text + (f", vì {fact['why']}" if fact.get("why") and value is None else f"; {fact['why']}" if fact.get("why") else "")


def _source(fact):
    codes = [receipt[:8] for receipt in fact["receipts"]]
    more = f" và {_count(len(codes) - 3)} phiếu khác" if len(codes) > 3 else ""
    return fact["source"] + (", phiếu " + ", ".join(codes[:3]) + more if codes else "")


def _day(value):
    day = date.fromisoformat(value)
    return f"{DAYS[day.weekday()]} {day:%d/%m/%Y}"


def render(names, report, as_of, *, revision, actions=(), changes=(), reason=""):
    first, after = (parse_time(report["period"][key]).date() for key in ("starts_at", "ends_before"))
    last, read = date.fromordinal(after.toordinal() - 1), parse_time(as_of).astimezone(ZONE)
    lines = [f"Khách hàng: {names['client']}. Thương hiệu: {names['brand']}. Chiến dịch: {names['campaign']}.",
             f"Kỳ báo cáo: từ 00:00 {_day(first.isoformat())} đến hết {_day(last.isoformat())}, giờ Việt Nam. Mọi con số dưới đây tính theo kỳ này.",
             f"Bản {revision}, số liệu ghi trong sổ đến {read:%H:%M} ngày {read:%d/%m/%Y}. Đây là số liệu mô phỏng."]
    for section in report["sections"]:
        lines += ["", section["title"].upper()]
        lines += [f"- {fact['label']}: {fact['said']}. Nguồn: {_source(fact)}." for fact in section["facts"]]
        if not section["facts"]:
            lines.append("- Chưa thấy điều bất thường trong các phiếu đã ghi của tuần. Nguồn: sổ đơn hàng, sổ lịch hẹn và kế hoạch đã duyệt.")
    lines += ["", "VIỆC LÀM TIẾP"]
    lines += [f"- {a['what'].rstrip('.')}. Người làm: {a['owner_name']}. Hạn: {_day(a['due'])}." for a in actions] or ["- Chưa nhập việc nào."]
    if reason:
        lines += ["", f"THAY ĐỔI SO VỚI BẢN {revision - 1}", f"- Lý do làm bản mới: {reason.rstrip('.')}."]
        lines += [f"- {c['label']}: trước là {c['before_said'] or 'không có mục này'}; nay là {c['after_said'] or 'không còn mục này'}." for c in changes]
        if not changes:
            lines.append("- Các con số không đổi.")
    return "\n".join(lines)
