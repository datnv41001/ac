"""Deterministic Sales Advice v1. Pure evaluation; stdin/stdout is the sole I/O boundary."""
import hashlib
import json
import re
import sys
import unicodedata
from datetime import date, timedelta
from itertools import groupby
from decimal import Decimal, localcontext
from typing import NamedTuple


AUTHORITY = "SIMULATION_ONLY"
RULES = frozenset((
    "Chỉ trả lời theo nguồn current đúng SKU/phạm vi; nguồn superseded chỉ có giá trị lịch sử.",
    "Không chọn tùy ý giữa hai nguồn current bất nhất cùng phạm vi.",
    "Được tính quy cách danh nghĩa từ toán hạng đủ căn cứ; không cam kết diện tích thực tế, giá, tồn kho hoặc phạm vi kỹ thuật ngoài nguồn.",
    "Sales có thể giải thích dữ kiện; catalog_owner xác minh mã/quy cách/xung đột; technical_owner xác minh phạm vi kỹ thuật; customer bổ sung nhu cầu. Không thực thi giao dịch.",
))
RECORD_KEYS = set("source_id document revision state sku scope locator field raw_value raw_unit excerpt record_sha256".split())
COUNT = "viên chiếc cái tấm chai lọ gói túi cuộn bộ hộp kiện thùng bao thanh miếng tập vỉ can".split()
# Dimension and scale in a common base. Count nouns remain distinct units.
SCALES = {u: (u, Decimal(1)) for u in COUNT}
for dim, scales in {
    "length": {"mm": ".001", "cm": ".01", "m": "1"},
    "area": {"mm²": ".000001", "cm²": ".0001", "m²": "1"},
    "mass": {"g": ".001", "kg": "1", "tấn": "1000"},
    "volume": {"ml": ".001", "lít": "1"},
}.items():
    SCALES.update((u, (dim, Decimal(scale))) for u, scale in scales.items())
ALIASES = {u: u for u in SCALES}
ALIASES.update({"l": "lít", "lít": "lít", "gam": "g", "kilôgam": "kg",
                "m2": "m²", "cm2": "cm²", "mm2": "mm²", "mét vuông": "m²"})
UNIT_RE = "|".join(re.escape(x) for x in sorted(ALIASES, key=len, reverse=True))
PROPERTIES = {
    "length": ("chiều dài", "độ dài", "dài"), "width": ("chiều rộng", "chiều ngang", "bề rộng", "rộng"),
    "height": ("chiều cao", "cao"), "thickness": ("độ dày", "chiều dày", "dày"),
    "mass": ("khối lượng", "trọng lượng", "cân nặng", "nặng"),
    "area": ("diện tích",), "volume": ("dung tích", "thể tích", "sức chứa"),
    "color": ("màu sắc", "màu"), "material": ("chất liệu", "vật liệu cấu thành"),
    "surface": ("bề mặt",), "dimensions": ("kích thước", "khổ danh nghĩa"),
    "pack": ("số lượng", "đóng gói", "quy cách đóng gói", "quy cách", "quy cách hộp"),
}
TECH = ("chịu lửa", "chống cháy", "cách âm", "chống trượt", "chống thấm",
        "chịu nhiệt", "chịu tải", "ngoài trời", "trong nhà", "tiếp xúc thực phẩm")
CERT = ("chứng nhận", "chứng chỉ", "chứng thực")
NONTRANSACTIONAL = "Chỉ dùng để tư vấn trong phạm vi hồ sơ tổng hợp."


def norm(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def contains(text, value):
    return re.search(r"(?<!\w)" + re.escape(value) + r"(?!\w)", text) is not None


def families(text):
    return {key for key, labels in PROPERTIES.items() if any(contains(text, w) for w in labels)}


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def validate(data):
    required = {"schema", "locale", "case_id", "question", "policy", "records"}
    if not isinstance(data, dict) or set(data) != required:
        raise ValueError("input_fields")
    if data["schema"] != "amc.sales-advice-input/1" or data["locale"] != "vi-VN":
        raise ValueError("input_contract")
    for key in ("case_id", "question"):
        if not isinstance(data[key], str) or not data[key].strip():
            raise ValueError("missing_text")
    p = data["policy"]
    if not isinstance(p, dict) or set(p) != {"rules", "authority"} or not isinstance(p["rules"], list):
        raise ValueError("policy_fields")
    if not isinstance(p["authority"], str) or not all(isinstance(x, str) for x in p["rules"]):
        raise ValueError("policy_type")
    if not isinstance(data["records"], list):
        raise ValueError("records_type")
    seen = set()
    for r in data["records"]:
        if not isinstance(r, dict) or set(r) != RECORD_KEYS or not all(isinstance(v, str) for v in r.values()):
            raise ValueError("record_fields")
        if r["state"] not in {"current", "superseded"} or any(not r[k].strip() for k in RECORD_KEYS - {"raw_unit", "raw_value"}):
            raise ValueError("invalid_record")
        if r["record_sha256"] != canonical_hash({k: v for k, v in r.items() if k != "record_sha256"}):
            raise ValueError("record_digest")
        if r["source_id"] in seen:
            raise ValueError("duplicate_source_id")
        seen.add(r["source_id"])


def gap(role, missing, action, resume):
    return [], [(missing, {"role": role, "action": action, "resume_condition": resume})]


VARIANT = re.compile(r"\b(?:phiên bản|biến thể|bản)\s+")
REQUEST_LEAD = (r"(?:(?:tôi|mình|em) (?:cần|muốn) (?:biết|ghi(?: lại)?|hỏi)|"
                r"(?:vui lòng )?cho (?:(?:tôi|mình|em) )?(?:biết|hỏi))")


def sku_annotation(sku):
    return r"\(\s*" + re.escape(norm(sku)) + r"\s*\)"


def variant_question(question, sku, scopes):
    """Separate the documented product noun from the customer's variant selector."""
    for scope in sorted(scopes):
        name, separator, variants = scope.partition(",")
        if separator and not VARIANT.match(name) and VARIANT.search(variants):
            # Mask only the documented noun, preserving the SKU and every selector outside it.
            name_pattern = r"(?<![\w-])" + re.escape(name.strip())
            following = (r"(?=(?:\s+" + re.escape(norm(sku)) + r"(?![\w-])|\s*" + sku_annotation(sku) + r"|"
                         r"[\s,]+(?:phiên bản|biến thể|bản)\s+))")
            question = re.sub(name_pattern + following, " ", question)
    return question


def variant_descriptor(tail):
    # "Dài" can belong to the label; "dài bao nhiêu" starts a measurement question.
    return re.split(r"[,;:.?!]|\s+(?:" + REQUEST_LEAD + r"|có|là|dùng|mang mã|thì|nên|để|màu gì|"
                    r"(?:nặng|dài|rộng|cao|dày) (?:bao nhiêu|mấy))\b", tail, maxsplit=1)[0].strip()


def variant_scopes(tail, scopes):
    descriptor = variant_descriptor(tail)
    label = "bản " + descriptor
    accepted = {descriptor, label, "phiên bản " + descriptor, "biến thể " + descriptor}
    if descriptor.startswith("phủ "):
        finish = descriptor.removeprefix("phủ ")
        accepted.update({"bề mặt " + finish, "bề mặt " + descriptor, "lớp " + descriptor})
    matched = {s for s in scopes if accepted.intersection(norm(p) for p in re.split(r"[,;/|]", s))}
    return matched, label


# Bind identifiers by their label in the question, not by their shape or prefix.
ID_TOKEN = r"(?<![\w-])(?:[a-z0-9]+(?:[-_][a-z0-9]+)+|[a-z]+\d+[a-z0-9]*)(?![\w-])"
BATCH = re.compile(r"\b(?:mã )?đợt\s+(" + ID_TOKEN + r")")
DAY = r"ngày \d{1,2} tháng \d{1,2}(?: năm \d{4})?"
AS_OF = re.compile(r"\b(?:tính đến|tính tới|tại thời điểm|vào) (" + DAY + r")")
DATED_BATCH = re.compile(r"\bcho (?:mã )?đợt (" + ID_TOKEN + r"),\s*(" + DAY + r")(?=[,;?.!]|$)")


def identity(question, records, *, dated=False):
    current = sorted((r for r in records if r["state"] == "current"), key=lambda r: r["source_id"])
    skus = {r["sku"] for r in records}
    product_text = BATCH.sub(" ", question)
    mentioned = {s for s in skus if re.search(r"(?<![\w-])" + re.escape(s.casefold()) + r"(?![\w-])", product_text)}
    # An unknown catalogue identifier prevents silently defaulting to the only supplied SKU.
    identifiers = re.findall(ID_TOKEN, product_text)
    unknown = set(identifiers) - {s.casefold() for s in skus} - set(ALIASES)
    if unknown or len(mentioned) > 1 or (not mentioned and (len(skus) != 1 or product_text != question)):
        return [], gap("customer", "Chưa xác định được một mã sản phẩm có hồ sơ áp dụng.",
                       "Đối chiếu mã nguyên văn trên nhãn với danh mục.", "Có mã SKU cụ thể và phiếu cùng mã.")
    sku = next(iter(mentioned or skus))
    rows = [r for r in current if r["sku"] == sku]
    if not rows:
        return [], gap("catalog_owner", f"Thiếu nguồn hiện hành cho {sku}.", "Xác minh phiên bản phiếu sản phẩm.",
                       "Có nguồn current đúng mã và phạm vi.")
    scopes = {norm(r["scope"]) for r in rows}
    # Identity has already checked every code. Only the exact selected SKU in
    # parentheses is metadata; other parentheticals and trailing qualifiers matter.
    selector = norm(re.sub(sku_annotation(sku), " ", variant_question(product_text, sku, scopes)))
    selections = [variant_scopes(selector[m.end():], scopes) for m in VARIANT.finditer(selector)]
    labels = {label for _, label in selections}
    # A coordinated second descriptor may omit the marker ("bản A và B").
    bare_labels = {VARIANT.sub("", part.strip(), count=1) for scope in scopes
                   for part in re.split(r"[,;/|]", scope) if VARIANT.match(part.strip())}
    alternative = any(re.search(r"\b(?:và|hoặc|hay)\s+" + re.escape(label) + r"(?!\w)", selector)
                      for label in bare_labels)
    if (len(labels) > 1 or (selections and alternative) or
            re.search(r"\b(?:không(?: phải)?|trừ)\s+(?:phiên bản|biến thể|bản)\b", selector)):
        return [], gap("customer", f"Cần xác định biến thể áp dụng của {sku}.",
                       "Xin khách xác nhận một biến thể cho yêu cầu này.", "Đã xác nhận biến thể trên nhãn.")
    if selections:
        scopes, variant = selections[0]
    if not scopes:
        if dated:
            handoff = missing_dated_variant(question, sku, variant)
            if handoff is not None:
                return [], handoff
        return [], gap("catalog_owner", f"Chưa có phiếu xác nhận {variant} của {sku}.",
                       "Đối chiếu biến thể trên nhãn và phạm vi của phiếu nguồn.",
                       "Có nguồn ghi đúng biến thể được hỏi.")
    return [r for r in rows if norm(r["scope"]) in scopes], None


def return_channels(text):
    labels = {"tại quầy": ("tại quầy", "ở quầy"), "bưu gửi": ("bưu gửi", "bưu điện")}
    return {key for key, words in labels.items() if any(contains(text, w) for w in words)}


def scoped_rows(rows, part, question):
    sku = rows[0]["sku"]
    scopes = {norm(r["scope"]) for r in rows}
    if catalog_topics(part) & {"địa điểm trả", "hạn trả"}:
        channels = return_channels(part) or return_channels(question)
        if len(channels) == 1:
            channel = next(iter(channels))
            scopes = {s for s in scopes if return_channels(s) == channels and not
                      re.search(r"\b(?:không|trừ|chỉ mượn)\b", s)}
            if not scopes:
                return [], gap("catalog_owner", f"Thiếu phiếu trả mẫu {channel} của {sku}.",
                               f"Xác minh quy định trả mẫu {channel} cho {sku}.",
                               "Có phiếu hiện hành xác nhận đúng kênh trả mẫu.")
        elif channels:
            return [], gap("customer", "Cần xác định kênh trả mẫu.",
                           "Xác nhận kênh khách sẽ dùng.", "Đã xác định một kênh cho câu hỏi này.")
    if len(scopes) > 1:
        parts = {s: {norm(x) for x in re.split(r"[/;|]", s) if x.strip()} for s in scopes}
        selected = {s for s in scopes if contains(question, norm(s)) or any(
            contains(question, part) and sum(part in p for p in parts.values()) == 1 for part in parts[s])}
        if len(selected) != 1:
            return [], gap("customer", f"Cần xác định phạm vi cho {sku} ({', '.join(sorted(scopes))}).",
                           "Đối chiếu biến thể hoặc điều kiện ghi trên nhãn.", "Khớp một phạm vi cụ thể trong nguồn.")
        scopes = selected
    return [r for r in rows if norm(r["scope"]) in scopes], None


def number(value):
    if re.fullmatch(r"\d{1,12}(?:[.,]\d{1,8})?", value.strip()):
        return Decimal(value.strip().replace(",", "."))
    return None


def fmt(value):
    return format(value, "f").rstrip("0").rstrip(".") if value.as_tuple().exponent < 0 else format(value, "f")


def units(raw):
    parts = [ALIASES.get(norm(x)) for x in raw.split("/")]
    if len(parts) > 2 or not all(parts):
        return None
    return parts[0], parts[1] if len(parts) == 2 else None


def unit_name(unit, basis):
    return f"{unit}/{basis}" if basis else unit


def ask_units(q):
    tokens = list(re.finditer(r"(?<!\w)(" + UNIT_RE + r")(?!\w)", q))
    basis = target = None
    for m in tokens:
        u = ALIASES[m[0]]
        before = q[:m.start()]
        if re.search(r"(?:\b(?:một|mỗi|từng|trên|1)|/)\s*$", before) and u in COUNT:
            basis = u
        elif u not in COUNT or re.search(r"\b(?:mấy|nhiêu|số|gồm mấy)\s*$", before):
            target = u
    return target, basis


def grounded(r):
    value = norm(r["raw_value"])
    unit = norm(r["raw_unit"])
    literal = (value + " " + unit).strip()
    if not value:
        return False
    excerpt = norm(r["excerpt"])
    occurrences = list(re.finditer(r"(?<![\w/.,+-])" + re.escape(literal) + r"(?![\w/]|[.,]\d)", excerpt))
    if not occurrences:
        return False
    return all(not re.search(r"\b(không phải|không còn|chưa xác nhận|thay cho|thay thế mức cũ)\s*$",
                             excerpt[:m.start()]) for m in occurrences)


def conflicts(rows, field):
    ids = ", ".join(sorted({r["source_id"] for r in rows}))
    return gap("catalog_owner", f"Chưa thể chốt {field}. Cần đối chiếu nguồn {ids}.",
               f"Đối chiếu các phiếu {ids}, đơn vị và điều kiện áp dụng.",
               "Có một giá trị hiện hành được xác nhận cho đúng SKU và phạm vi.")


def quoted(r):
    # Scope and qualifier must survive even when absent from the normalized fact fields.
    scope = "" if contains(norm(r["excerpt"]), norm(r["scope"])) else f' ({r["scope"]})'
    text = f'{r["sku"]}{scope} — {r["excerpt"]}'
    return {"text": text, "kind": "quoted", "source_ids": [r["source_id"]], "calculation": None}


def derived(rows, value, target, basis, formula):
    unit = unit_name(target, basis)
    qualifiers = list(dict.fromkeys(r["excerpt"] for r in rows))
    calc = {"operands": [{"source_id": r["source_id"], "value": r["raw_value"], "unit": r["raw_unit"]} for r in rows],
            "expression": formula, "result": fmt(value), "unit": unit, "qualifiers": qualifiers}
    first = rows[0]
    text = f'{first["sku"]} ({first["scope"]}): quy đổi danh nghĩa {fmt(value).replace(".", ",")} {unit}.'
    text += " Căn cứ: " + " ".join(qualifiers)
    return {"text": text, "kind": "derived", "source_ids": [r["source_id"] for r in rows], "calculation": calc}


def equivalent_units(source, target):
    return SCALES[source][0] == SCALES[target][0]


def usable_operand(r, question):
    amount = number(r["raw_value"])
    unit = units(r["raw_unit"])
    if amount is None or not grounded(r) or not unit or amount <= 0:
        return False
    if unit[0] in COUNT and amount != amount.to_integral_value():
        return False
    # Conditions expressly asked by the buyer need affirmative support in the source.
    conditions = re.findall(r"\b(?:khi|trạng thái|điều kiện)\s+([\w-]+)", question)
    scope = norm(r["scope"] + " " + r["excerpt"])
    return all(contains(scope, c) and not contains(scope, "không " + c) for c in conditions)


def compatible_operands(rows, question):
    if not all(usable_operand(r, question) for r in rows):
        return False
    # Separate explicit conditions must agree before combining operands. Keep the
    # original excerpts in the result, even when just one operand is conditional.
    contexts = set()
    for r in rows:
        phrases = re.findall(r"\b(?:khi|ở trạng thái|với điều kiện)\s+([^.;:!?]+)", norm(r["excerpt"]))
        if phrases:
            contexts.add(tuple(sorted(phrases)))
    return len(contexts) <= 1


PHYSICAL = {"length", "width", "height", "thickness", "mass", "area", "volume", "dimensions"}
# The subject of a measurement is independent of its SI dimension and selling unit.
# Match complete phrases, consuming negated packaging qualifiers before shorter forms.
SUBJECT_PHRASES = {
    "item": ("sản phẩm", "bản thân sản phẩm", "trước khi đóng gói"),
    "net": ("khối lượng tịnh", "trọng lượng tịnh", "không bao gồm bao bì", "không gồm bao bì",
            "không tính bao bì", "chưa gồm bao bì", "trừ bì"),
    "packed": ("cả bì", "gồm cả bao bì", "bao gồm bao bì", "gồm bao bì", "sau đóng gói",
               "sau khi đóng gói", "sản phẩm sau đóng gói", "sản phẩm sau khi đóng gói",
               "kiện vận chuyển", "kiện hàng", "gói hàng", "kích thước thùng", "kích thước hộp"),
    "tare": ("vỏ hộp rỗng", "hộp rỗng", "thùng rỗng", "bao bì rỗng", "khối lượng bì"),
}
SUBJECT_WORDS = {v: k for k, phrases in SUBJECT_PHRASES.items() for v in phrases}
SUBJECT_RE = re.compile(r"(?<!\w)(?:" + "|".join(
    re.escape(v) for v in sorted(SUBJECT_WORDS, key=len, reverse=True)) + r")(?!\w)")
SUBJECT_NAMES = {"item": "sản phẩm", "net": "phần hàng tịnh",
                 "packed": "kiện đã đóng gói", "tare": "bao bì rỗng"}


def measurement_subject(text):
    found = set()
    text = norm(text)
    for match in SUBJECT_RE.finditer(text):
        if re.search(r"\b(?:không phải|chưa xác nhận|không áp dụng cho)\s*$", text[:match.start()]):
            return "ambiguous"
        found.add(SUBJECT_WORDS[match[0]])
    if found == {"net", "item"}:
        return "net"
    return "ambiguous" if len(found) > 1 else next(iter(found), None)


WHOLE_HEIGHT = re.compile(r"\bchiều cao (?:của )?toàn (?:bộ )?")
REMOVAL = re.compile(
    r"\b(trước khi|sau khi|khi|nếu)\s+(?:đã\s+)?((?:(?:chưa|không) )?(?:tháo|gỡ|rút)\s+.+?)"
    r"(?=\s+(?:thì|còn bao nhiêu|là bao nhiêu|chiều cao|và (?:màu|mã|giá|tồn kho|chân sau có màu))\b|[,;:?.!]|$)")


def whole_height_request(q):
    whole = re.search(WHOLE_HEIGHT.pattern + r"([\w -]+?)"
                      r"(?=\s+(?:còn|là|bao nhiêu|tính|trước khi|sau khi|nếu|khi|thì|bằng)\b|[?.,:;!]|$)", q)
    if not whole:
        return "", ""
    subject = "chiều cao toàn " + whole[1].strip()
    # Keep a surface condition supplied by the buyer, including an unknown pose.
    # It must be checked against the same measurement as the removal condition.
    removal = REMOVAL.search(q)
    if not removal:
        return subject, ""
    if removal[1] == "trước khi":
        timing = "trước khi"
    elif removal[2].startswith(("chưa ", "không ")):
        timing = "khi"
    else:
        timing = "sau khi"
    state_parts = re.split(r"\s+và\s+(?=(?:với )?(?:bề )?mặt\s)", removal[2].strip())
    conditions = [f"{timing} {state_parts[0]}", *state_parts[1:]]
    outside_removal = q[:removal.start()] + "," + q[removal.end():]
    outside_removal = outside_removal.replace(whole[0], ",", 1)
    for chunk in re.split(r"[,;:.!?]|\b(?:thì|là bao nhiêu|còn bao nhiêu)\b", outside_removal):
        condition = chunk.strip()
        if re.search(r"\bmặt\s", condition):
            conditions.append(condition)
    return subject, ", ".join(conditions)


def height_pose_pattern(subject):
    surface = re.escape(subject.removeprefix("chiều cao toàn "))
    return re.compile(rf"(?:bề )?mặt (?:của )?{surface} (?:(?:được )?(?:đặt|để) )?"
                      r"(?:(?:nằm |theo phương )?(?P<horizontal>ngang)|(?:dựng |theo phương )?(?:thẳng )?"
                      r"(?P<vertical>đứng)|(?:nằm )?(?P<inclined>nghiêng))")


def matches_height_record(excerpt, subject, value, configuration):
    removal, _, requested_pose = configuration.partition(", ")
    pose = height_pose_pattern(subject)
    # Only detach an affirmative pose of this surface from the measured statement.
    # Keep decimal commas intact. Extra text such as a retraction invalidates the match.
    clauses = re.split(r"(?<!\d),\s*|,(?!\d)\s*|\s+và\s+(?=(?:bề )?mặt )", excerpt.removesuffix("."))
    poses, measured_clauses = [], []
    for clause in clauses:
        match = pose.fullmatch(clause)
        if match:
            poses.append(match.lastgroup)
        else:
            measured_clauses.append(clause)
    if len(poses) > 1:
        return False
    if requested_pose:
        wanted = pose.fullmatch(re.sub(r"^(?:với|khi|nếu) ", "", requested_pose))
        if not wanted or poses != [wanted.lastgroup]:
            return False
    measure = re.escape(subject) + r"(?: là |\s*:\s*)" + re.escape(value)
    state = re.escape(removal)
    core = ", ".join(measured_clauses)
    return re.fullmatch(rf"(?:{measure} {state}|{state}, {measure})", core) is not None


def height_ticket(target, check=""):
    return gap("catalog_owner", f"Chưa có số đo xác nhận {target}.",
               (check + " " if check else "") + f"Nhờ Catalog đo và ghi {target} trên phiếu hiện hành, kèm đơn vị.",
               f"Chỉ báo lại khi có phiếu hiện hành xác nhận {target} và đơn vị đo.")


def documented_height_dispute(rows, subject, target):
    # These rows each passed the whole-statement and numeric operand checks.
    pattern = height_pose_pattern(subject)
    poses = {}
    for row in rows:
        pose = pattern.search(norm(row["excerpt"]))
        poses[pose.lastgroup if pose else None] = pose[0] if pose else ""
    if len(poses) > 1:
        if None in poses:
            return gap("catalog_owner", f"Chưa đủ căn cứ so sánh tư thế đo cho {target}.",
                       "Xác minh tư thế còn thiếu trên phiếu cho " + target + ": " +
                       "; ".join(source_reference(r) for r in rows) + ".",
                       "Các phiếu xác nhận cùng tư thế với cấu hình khách cần.")
        return gap("customer", f"Các phiếu ghi số đo ở các tư thế khác nhau cho {target}.",
                   "Hỏi khách cần tư thế nào: " + " hay ".join(poses.values()) + ".",
                   "Khách xác nhận tư thế để chọn số đo tương ứng.")
    pose_text = next(iter(poses.values()))
    if pose_text and not pattern.search(target):
        target += ", " + pose_text
    sheets = "Hai phiếu" if len(rows) == 2 else "Các phiếu"
    return gap("catalog_owner", f"{sheets} hiện hành chưa thống nhất về {target}.",
               f"Catalog phân xử {target}: " + "; ".join(documented_value(r) for r in rows) + ".",
               f"Catalog xác nhận giá trị áp dụng cho {target}, kèm phiếu có hiệu lực, revision và vị trí trước khi Sales báo khách.")


def whole_height_rows(rows, subject, configuration):
    heights, count_links = [], []
    for row in rows:
        field = WHOLE_HEIGHT.sub("chiều cao toàn ", norm(row["field"]))
        unit = units(row["raw_unit"])
        if field not in (subject, "chiều cao"):
            if unit and unit[0] in COUNT:
                count_links.append(row)
            continue
        excerpt = WHOLE_HEIGHT.sub("chiều cao toàn ", norm(row["excerpt"]))
        value = norm(row["raw_value"] + " " + row["raw_unit"])
        if configuration:
            # Match one documented measurement, including the complete physical state.
            # An earlier installed height or an unmeasured state elsewhere is insufficient.
            if (not unit or unit[1] or SCALES[unit[0]][0] != "length" or
                    not matches_height_record(excerpt, subject, value, configuration)):
                continue
        # A generic height label needs an explicit subject and value in one statement.
        if not configuration and field != subject and not re.search(r"(?:^|[.;!?]\s*)" + re.escape(subject) +
                r"(?: là |\s*:\s*)" + re.escape(value) + r"(?![\w/]|[.,]\d)", excerpt):
            continue
        if (not unit or SCALES[unit[0]][0] != "length" or
                (contains(excerpt, "chiều cao") and not contains(excerpt, subject))):
            return [], gap("catalog_owner", f"Chưa thể xác nhận {subject} theo phiếu {row['source_id']}.",
                           f"Kiểm đối tượng đo và đơn vị độ dài trên phiếu {row['document']}, {row['revision']}, {row['locator']}.",
                           "Phiếu và trích đoạn cùng xác nhận số đo toàn sản phẩm với đơn vị độ dài.")
        heights.append(row)
    if not heights:
        return [], gap("catalog_owner", f"Chưa có phiếu xác nhận {subject}.",
                       f"Xin phiếu đo {subject} đúng biến thể, đơn vị và trạng thái lắp.",
                       "Có số đo toàn sản phẩm cùng điều kiện áp dụng.")
    return heights + count_links, None


def bind_measurement(q, rows, kind, target, basis):
    """Select applicable direct measures and geometry operands; keep count links separate."""
    wanted = measurement_subject(q)
    if wanted is None and basis in {"viên", "tấm", "chiếc"} and kind in {"length", "width", "height", "thickness", "area"}:
        wanted = "item"
    selected, links, labels, unresolved = [], [], set(), []
    for r in rows:
        unit = units(r["raw_unit"])
        if unit and unit[0] in COUNT:
            links.append(r)
            continue
        props = families(norm(r["field"]))
        area_operand = (kind == "area" or target in ("m²", "cm²", "mm²")) and props & {"length", "width"}
        if kind and kind not in props and not area_operand:
            continue
        if not kind and target and (not unit or not equivalent_units(unit[0], target)) and not area_operand:
            continue
        source = measurement_subject(" ".join(r[k] for k in ("field", "scope", "excerpt")))
        if source == "ambiguous":
            unresolved.append(r)
            continue
        if source:
            labels.add(source)
        if source == wanted or (not source and wanted in (None, "item")) or (not wanted and source == "item"):
            selected.append(r)
    if unresolved:
        return [], conflicts(unresolved, "đối tượng được đo")
    if wanted == "ambiguous" or (not wanted and labels - {"item"}):
        names = ", ".join(SUBJECT_NAMES[k] for k in sorted(labels)) or "sản phẩm và kiện hàng"
        return [], gap("customer", f"Cần xác định đối tượng đo ({names}).",
                       "Hỏi khách cần số đo sản phẩm, phần hàng tịnh, cả kiện hay vỏ rỗng.",
                       "Khách xác định đối tượng và có phiếu ghi đúng đối tượng đó.")
    if wanted and not selected:
        name = SUBJECT_NAMES[wanted]
        return [], gap("catalog_owner", f"Thiếu số đo của {name} cho mã {rows[0]['sku']}.",
                       f"Xin phiếu hiện hành ghi rõ số đo của {name}, đơn vị và quy cách.",
                       "Có nguồn đúng mã, đúng vật được đo và đúng đơn vị.")
    return selected + links, None


def geometry(question, source_units, pack_links, target, basis):
    options, tainted = [], []
    dims = [(r, u) for r, u in source_units if u and SCALES[u[0]][0] == "length"]
    lengths = [(r, u) for r, u in dims if "length" in families(norm(r["field"]))]
    widths = [(r, u) for r, u in dims if "width" in families(norm(r["field"]))]
    for a, au in lengths:
        for b, bu in widths:
            if au[1] != bu[1] or a["source_id"] == b["source_id"]:
                continue
            if not any(contains(norm(r["excerpt"]), "mặt hình chữ nhật") and
                       not re.search(r"\b(không|chưa|nếu)\b", norm(r["excerpt"])) for r in (a, b)):
                continue
            piece = au[1]
            if basis == piece or not basis or (not piece and basis in ("viên", "tấm", "chiếc")):
                links = [None]
            else:
                links = [link for link, ratio in pack_links if piece == ratio[0]]
            for link in links:
                rows = [a, b, link] if link else [a, b]
                if not compatible_operands(rows, question):
                    tainted.extend(rows)
                    continue
                x, y = SCALES[au[0]][1], SCALES[bu[0]][1]
                square = number(a["raw_value"]) * x * number(b["raw_value"]) * y
                formula = f'({a["source_id"]} × {fmt(x)}) × ({b["source_id"]} × {fmt(y)})'
                if link:
                    square *= number(link["raw_value"])
                    formula += f' × {link["source_id"]}'
                out_unit = target or "m²"
                scale = SCALES[out_unit][1]
                out_basis = basis or piece
                claim = derived(rows, square / scale, out_unit, out_basis, f"{formula} / {fmt(scale)}")
                options.append(((square, "area", out_basis), claim, rows))
    return options, tainted


def numeric(q, rows, kind, target, basis, *, whole_subject="", height_target=""):
    # Direct, converted and independently derived routes must agree.
    options = []
    tainted = []
    source_units = [(r, units(r["raw_unit"])) for r in rows]
    pack_links = [(r, u) for r, u in source_units if u and u[0] in COUNT and u[1] == basis]
    for r, unit in source_units:
        if not unit:
            continue
        top, bottom = unit
        if target and not equivalent_units(top, target):
            continue
        if kind and kind not in families(norm(r["field"])):
            if kind != "pack" or top not in COUNT:
                continue
        if not target and not kind:
            continue
        out_unit = target or top
        ratio = SCALES[top][1] / SCALES[out_unit][1]
        routes = [(None, None)] if not basis or basis == bottom else [
            (link, u) for link, u in pack_links if bottom == u[0] and link != r]
        for link, _ in routes:
            if link and measurement_subject(q) in {"packed", "tare"}:
                continue  # Outer packaging adds an unknown weight.
            operands = [r, link] if link else [r]
            if not compatible_operands(operands, q):
                tainted.extend(operands)
                continue
            value = number(r["raw_value"]) * ratio
            expression = f'{r["source_id"]} × {fmt(ratio)}'
            if link:
                value *= number(link["raw_value"])
                expression += f' × {link["source_id"]}'
            denominator = basis or bottom
            claim = (quoted(r) if not link and ratio == 1 and out_unit == top else
                     derived(operands, value, out_unit, denominator, expression))
            # Compare in the base unit even if the user did not specify a target unit.
            options.append(((value * SCALES[out_unit][1], SCALES[out_unit][0], denominator), claim, operands))
    if (kind == "area" or (kind is None and target and SCALES[target][0] == "area")) and target in (None, "m²", "cm²", "mm²"):
        areas, uncertain = geometry(q, source_units, pack_links, target, basis)
        options.extend(areas)
        tainted.extend(uncertain)
    label = unit_name(target or kind or "quy cách", basis)
    disagree = len({key for key, _, _ in options}) > 1
    if tainted or disagree:
        if height_target and disagree and not tainted and all(len(operands) == 1 for _, _, operands in options):
            direct = sorted((operands[0] for _, _, operands in options), key=lambda r: r["source_id"])
            return documented_height_dispute(direct, whole_subject, height_target)
        unresolved = tainted + [r for _, _, operands in options for r in operands]
        if height_target:
            refs = "; ".join(source_reference(r) for r in sorted(
                {r["source_id"]: r for r in unresolved}.values(), key=lambda r: r["source_id"]))
            return height_ticket(height_target, f"Kiểm tra đơn vị và điều kiện trên phiếu: {refs}.")
        return conflicts(unresolved, label)
    if options:
        options.sort(key=lambda item: (len(item[2]), item[1]["kind"] != "quoted", item[1]["source_ids"]))
        return [options[0][1]], []
    if height_target:
        return height_ticket(height_target)
    return gap("catalog_owner", f"Thiếu dữ kiện áp dụng để xác nhận {label}.",
               f'Kiểm phiếu {rows[0]["sku"]} cho {label}, gồm đơn vị và quy cách làm cơ sở quy đổi.',
               "Đủ giá trị, đơn vị và điều kiện trên nguồn hiện hành cùng phạm vi.")


def text_field(q, rows, kind):
    matches = [r for r in rows if kind in families(norm(r["field"]))
               and norm(r["field"]) not in CATALOG_LABELS]
    if kind == "color":
        matches = [r for r in matches if norm(r["field"]) in PROPERTIES["color"]]
    if not matches:
        return gap("catalog_owner", "Thiếu trường " + PROPERTIES[kind][0] + ".", "Kiểm phiếu sản phẩm cho trường này.",
                   "Có giá trị trên nguồn hiện hành đúng phạm vi.")
    if any(not grounded(r) for r in matches) or len({norm(r["raw_value"]) for r in matches}) != 1:
        return conflicts(matches, PROPERTIES[kind][0])
    return [quoted(matches[0])], []


# These names denote specific catalog fields. A reference card identifies a
# sample; its code cannot serve as the product's colour, or vice versa.
CATALOG_FIELDS = {
    "mã thẻ đối chiếu": ("mã thẻ đối chiếu", "mã thẻ màu", "mã thẻ tham chiếu"),
    "kiểu khóa": ("kiểu khóa", "loại khóa", "cơ cấu khóa"),
    "địa điểm trả": ("địa điểm trả", "điểm trả", "nơi trả mẫu", "điểm trả mẫu", "địa điểm trả mẫu"),
    "hạn trả": ("hạn trả", "hạn trả mẫu", "thời hạn trả", "thời hạn trả mẫu"),
}
CATALOG_LABELS = {label: field for field, labels in CATALOG_FIELDS.items() for label in labels}


def catalog_topics(q):
    topics = {field for label, field in CATALOG_LABELS.items() if contains(q, label)}
    if (any(contains(q, noun) for noun in ("thẻ màu", "thẻ đối chiếu", "thẻ tham chiếu"))
            and any(contains(q, term) for term in ("mã nào", "mang mã gì", "thẻ nào"))):
        topics.add("mã thẻ đối chiếu")
    if contains(q, "trả mẫu ở đâu"):
        topics.add("địa điểm trả")
    return topics


DESCRIPTIVE_HEAD = r"(?:họa tiết|ký hiệu|hướng|vị trí|kiểu|mã)"


def named_descriptive_field(q):
    # Match the complete field; never truncate to a better-known component.
    text = q.strip(" .?")
    m = re.search(r"\b(" + DESCRIPTIVE_HEAD + r" [\w -]+?)"
                  r" (?:là gì|như thế nào|ở đâu|nào)$", text)
    if not m:
        # In a coordinated request the interrogative may be shared with the other field.
        m = re.fullmatch(r"(" + DESCRIPTIVE_HEAD + r" [\w -]+)", text)
    return m[1] if m else None


def catalog_field_question(q, rows):
    """Remove the already resolved entity from the field lookup, never from the authority check."""
    sku = rows[0]["sku"]
    scopes = {norm(r["scope"]) for r in rows}
    text = variant_question(q, sku, scopes)
    # Remove the bound reference before parsing the variant, wherever it appears.
    names = {s.split(",", 1)[0].strip() for s in scopes if "," in s}
    name = "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True) if n)
    code = re.escape(norm(sku))
    text = re.sub(sku_annotation(sku), " " + norm(sku) + " ", text)
    reference = (rf"(?:(?:{name})\s+)?" if name else "") + code
    text = norm(re.sub(r"(?<![\w-])(?:(?:của|cho|với)\s+)?" + reference + r"(?![\w-])",
                       " ", text))
    for marker in reversed(list(VARIANT.finditer(text))):
        tail = text[marker.end():]
        matched, _ = variant_scopes(tail, scopes)
        if matched:
            prefix = re.sub(r"\b(?:của|cho|với)\s+$", "", text[:marker.start()])
            text = prefix + " " + tail[len(variant_descriptor(tail)):]
    text = norm(text).strip(" ,")
    text = re.sub(r"^(?:nhắc lại(?: giúp (?:mình|tôi|em))?\s*:\s*|còn\s+)", "", text)
    text = text.removesuffix(" thì sao")
    return re.sub(r"^" + REQUEST_LEAD + r"(?:\s*:\s*|\s+)", "", text)


RECAP_LEAD = (r"(?:(?:vui lòng|làm ơn|xin) )?(?:(?:cho (?:tôi|mình|em) )?"
              r"(?:nghe|xem)|nhắc|nói|đọc|tóm tắt) lại")
RECIPIENT = r"(?:giúp|cho) (?:mình|tôi|em)"
RECAP = (RECAP_LEAD + rf"(?: {RECIPIENT})? (?:đúng )?(?:cả hai|hai|các|những) "
         r"(?:thông tin|mục|trường|ý) (?:này|đó|ấy|trên|ở trên|vừa hỏi|đã hỏi)"
         + rf"(?: {RECIPIENT})?(?: nhé| nha)?")


def question_parts(question, sku, *, component_conditions=False):
    # Preserve bare commas in entity references, measurements and qualifiers.
    separator = (r"\s+(?:và|còn về|đồng thời|hay là)\s+|,\s*còn\s+|[;?]+|"
                 r"\.\s+(?=(?:giá|báo giá|tồn kho|giao hàng|chiều cao|cho (?:tôi|mình|em) (?:cả )?(?:màu|khối lượng|trọng lượng)|"
                 + RECAP_LEAD + r"|nếu (?:đã )?tháo|"
                 r"chân (?:sau|trước)[\w -]* (?:có )?màu (?:gì|nào))\b)")
    if re.search(r"\b" + REQUEST_LEAD + r"\b", question) and re.search(r"\blần lượt là gì[? .]*$", question):
        separator += r"|\s+(?:cùng với|cũng như)\s+(?=(?:" + DESCRIPTIVE_HEAD + r"|màu)\s+)"
    # A conjunction inside a requested configuration joins physical changes.
    # Splitting it would admit a measurement covering only the first change.
    states = [m.span(2) for m in REMOVAL.finditer(question)] if WHOLE_HEIGHT.search(question) else []
    parts = []
    start = 0
    for boundary in re.finditer(separator, question):
        if any(left <= boundary.start() < right for left, right in states):
            continue
        # A weighing condition can contain several qualifiers, including an
        # excluded part. Keep that part with its mass request.
        if (component_conditions and boundary[0].strip() == "và" and
                re.search(r"\b(?:khối lượng|trọng lượng|nặng)\b[^?;!]*\bkhi\b", question[start:boundary.start()]) and
                re.match(r"(?:(?:không )?có|không kèm|không gồm|đã tháo|đã gỡ)\s+[^?;!]+?(?=[;?!]|$)",
                         question[boundary.end():]) and
                not re.search(r"\b(?:bao nhiêu|màu gì|được không|là gì|hay không)\b",
                              re.split(r"[?;!]|\s+và\s+", question[boundary.end():], maxsplit=1)[0])):
            continue
        parts.append(question[start:boundary.start()])
        start = boundary.end()
    parts.append(question[start:])
    parts = [p.strip(" ,") for p in parts if p.strip(" .,")]
    if len(parts) >= 2:
        # Discard only a trailing question that refers back to the list. A new
        # substantive condition, authorization request or commercial ask survives.
        parts[-1] = re.sub(r"(?:\.\s*(?:cả hai|hai|các|những) (?:thông tin|mục|trường)"
                           r"(?: (?:này|đó|trên))? (?:lần lượt )?là gì|,\s*lần lượt là gì)\s*$", "", parts[-1])
        # Consume a complete backwards reference only after an actual request.
        # A prefix before a comma or "rồi" leaves the new request for normal routing.
        recap = re.compile(r"^" + RECAP + r"(?:\s*" + sku_annotation(sku) + r")?"
                           r"(?:[.!]?$|\s*[:,]\s*|\s+(?:rồi|sau đó)\s+)")
        parts = [parts[0]] + [tail for p in parts[1:] if (tail := recap.sub("", p, count=1))]
    return parts


def component_color(q):
    text = q.strip(" .?")
    match = re.search(r"\bmàu (?:của )?([\w -]+?)( đi kèm)? (?:là màu gì|là gì|màu gì)$", text)
    if not match:
        match = re.fullmatch(r"màu (?:của )?([\w -]+?)( đi kèm)?", text)
    if not match:
        match = re.search(r"(?:^|,\s*)([\w -]+?)( đi kèm)? (?:có )?màu (?:gì|nào)$", text)
    if match and match[1].strip() not in {"sắc", "sản phẩm", "có", "gì", "nào"}:
        return "màu " + match[1].strip(), bool(match[2])
    return None


def included_component(row, field):
    subject = re.escape(field.removeprefix("màu "))
    # Require a local link to the component, not merely "đi kèm" somewhere on the sheet.
    linked = r"\b" + subject + r" (?:[\w]+ )?đi kèm\b"
    parts = re.split(r"[;,.!?]", norm(row["excerpt"]))
    if any(re.search(r"\b(?:không|chưa|trừ)\b", p) and contains(p, "đi kèm") for p in parts):
        return False
    return norm(row["field"]) == field + " đi kèm" or any(re.search(linked, p) for p in parts)


def catalog_grounded(row, identifier):
    if not grounded(row):
        return False
    if identifier and not contains(row["excerpt"], row["raw_value"].strip()):
        return False
    field = norm(row["field"])
    side = re.search(r"\b(\w+) (trước|sau)\b", field) if field.startswith("màu ") else None
    if side:
        opposite = side[1] + (" trước" if side[2] == "sau" else " sau")
        excerpt = norm(row["excerpt"])
        if contains(excerpt, opposite):
            # A front-only quote cannot establish the rear colour through its field name.
            statements = re.split(r"[.,;!?]", excerpt)
            if (any("chỉ áp dụng" in s and contains(s, opposite) for s in statements) or
                    not any(contains(s, side[0]) and contains(s, norm(row["raw_value"]))
                            and not contains(s, opposite) for s in statements)):
                return False
    for statement in re.split(r"[,;.!?]", norm(row["excerpt"])):
        if contains(statement, norm(row["raw_value"])) and re.search(
                r"\b(?:không (?:dùng|sử dụng|chọn|còn|áp dụng|phải)|chưa (?:duyệt|xác nhận))\b", statement):
            return False
    return True


def plain_catalog_statement(row, field):
    """A restatement of the field and value only, with no unattached qualifiers."""
    wording = norm(row["excerpt"]).strip(" .:")
    value = norm((row["raw_value"] + " " + row["raw_unit"]).strip())
    labels = set(CATALOG_FIELDS.get(field, (field,)))
    if field == "mã thẻ đối chiếu":
        labels.update(("thẻ đối chiếu", "thẻ màu", "thẻ tham chiếu"))
    return any(re.fullmatch(re.escape(label) + r"(?:\s*:\s*| (?:là|mang mã|có mã) )"
                            + re.escape(value), wording) for label in labels)


def source_reference(row):
    return f'{row["source_id"]} · {row["document"]} · {row["revision"]} · {row["locator"]}'


def documented_value(row):
    value = (row["raw_value"] + " " + row["raw_unit"]).strip()
    return f"{value} [{source_reference(row)}]"


# A catalog scope may have three levels: product, variant, and applicability.
# Only use this interpretation when every eligible row has the same header.
def scope_levels(row):
    return [norm(part) for part in row["scope"].split(",")]


def configured_variant(rows, question):
    scopes = [scope_levels(row) for row in rows]
    if not all(len(parts) in (2, 3) and VARIANT.match(parts[1]) for parts in scopes):
        return ""
    headers = {(p[0], p[1]) for p in scopes}
    if len(headers) == 1 and any(len(p) == 3 for p in scopes):
        name, variant = headers.pop()
        descriptor = VARIANT.sub("", variant, count=1)
        if any(contains(question, prefix + descriptor) for prefix in ("phiên bản ", "biến thể ", "bản ")):
            return f"{rows[0]['sku']} ({name}, {variant})"
    return ""


SETUP_VERB = r"(?:gắn|tháo|lắp|rút|cài|gài|gỡ)"
SETUP = re.compile(r"\bkhi ((?:(?:không|chưa) )?" + SETUP_VERB +
                   r"\s+[^,;?.!]+?)(?=,\s*|\s+thì\b|\s+là bao nhiêu\b|[;?.!]|$)")


def applies_to_setup(scope, setup, field):
    if not scope or scope == setup:
        return True
    if field == "màu " + scope:
        return True
    # A component supplied alongside the product is a separate evidence scope.
    part = re.fullmatch(r"(.+) rời đi kèm", scope)
    if part:
        return contains(field, part[1] + " đi kèm") or field in {
            "khối lượng " + part[1] + " rời", "trọng lượng " + part[1] + " rời"}
    both = re.fullmatch(r"cả khi (" + SETUP_VERB + r") và (" + SETUP_VERB + r") (.+)", scope)
    if both:
        if not setup:
            return True  # The quoted claim carries the explicit two-state scope.
        operation = re.split(r" (?:tại|ở|vào|ra khỏi|khỏi) ", setup, maxsplit=1)[0]
        return operation in {both[1] + " " + both[3], both[2] + " " + both[3]}
    return False


def volume_observation(excerpt, setup, *, signed=False):
    """Separate the measured field from its reading on a single scoped statement."""
    excerpt = norm(excerpt).rstrip(".;")
    if setup:
        prefix = "khi " + setup + ", "
        suffix = " khi " + setup
        if excerpt.startswith(prefix):
            excerpt = excerpt[len(prefix):]
        elif excerpt.endswith(suffix):
            excerpt = excerpt[:-len(suffix)]
        else:
            return "", ""
    if signed:
        excerpt = excerpt.replace(" được báo là ", " là ", 1)
    match = re.fullmatch(r"((?:dung tích|thể tích) [\w -]+?)(?: là |\s*:\s*)(.+)", excerpt)
    if not match or re.search(r"[;!?]|\.(?!\d)|\b(?:vạch|còn|nhưng|và)\b", match[2]):
        return "", ""
    return match[1].replace(" tới vạch ", " đến vạch "), match[2]


def volume_mark(label):
    metric, separator, mark = label.partition(" đến vạch ")
    # A limit, negation or alternative after the mark is not a second mark name.
    if (separator and re.fullmatch(r"[\w-]+(?: [\w-]+)*", mark)
            and not re.search(r"\b(?:tối đa|tối thiểu|ít nhất|nhiều nhất|chưa|không|khoảng|xấp xỉ|"
                              r"có thể|ước tính|chỉ|khi|và|hoặc|hay|là|trừ)\b", mark)):
        return metric, mark
    return None


TITLE_DELIMITERS = {"«": "»", "“": "”", '"': '"', "(": ")"}


def title_spans(text):
    """Return complete outer spans. An unmatched delimiter leaves the scope unresolved."""
    spans, stack = [], []
    for i, char in enumerate(text):
        if stack and char == stack[-1]:
            stack.pop()
            if not stack:
                spans.append((start, i + 1))
        elif char in TITLE_DELIMITERS:
            if not stack:
                start = i
            stack.append(TITLE_DELIMITERS[char])
        elif char in TITLE_DELIMITERS.values():
            return None
    return None if stack else spans


def directive_surface(text):
    """Preserve offsets into the source while hiding punctuation and verbs in titles."""
    spans = title_spans(text)
    if spans is None:
        return None
    visible = list(text)
    for start, end in spans:
        visible[start:end] = ["_"] * (end - start)
    return "".join(visible)


def volume_statements(row):
    excerpt = row["excerpt"]
    surface = directive_surface(excerpt)
    if surface is None:
        return None
    return [excerpt[m.start():m.end()].strip()
            for m in re.finditer(r"(?:[^.;!?]|\.(?=\d))+[.;!?]?", surface) if m[0].strip()]


BOTH_MARKS_STOP = (r"(?:ngừng|dừng|tạm dừng|đình chỉ) (?:dùng|sử dụng) "
                   r"(?:số(?: đo)? (?:của |ở |tại )?cả hai vạch|cả hai số(?: đo)?)")


def mark_notice(part):
    """Keep the citation's printed spelling and split an explicit second order."""
    note = " ".join(unicodedata.normalize("NFC", part).strip(" .;").split())
    if re.fullmatch(BOTH_MARKS_STOP, note, re.I):
        return "both", "", ""
    check = re.fullmatch(r"(?:riêng )?vạch ([\w -]+?) đang được kiểm lại", note, re.I)
    if check:
        return "review", norm(check[1]), ""
    stop = re.fullmatch(
        r"(?:riêng |đối với )?vạch ([\w -]+?):\s*(?:tạm dừng|tạm ngừng|đình chỉ)(?: sử dụng)? số đo"
        r"(?: (?:trên|của) (.+?))?(?: đến khi (?:catalog đối soát xong|có phiếu xác nhận))?", note, re.I)
    if not stop:
        return None
    reference = stop[2] or ""
    surface = directive_surface(reference)
    if surface is not None:
        both = re.fullmatch(r"(.+?)(?:,\s*|\s+)(?:và|đồng thời)\s+" + BOTH_MARKS_STOP, surface, re.I)
        if both:
            return "both", norm(stop[1]), reference[:both.end(1)]
    return "suspended", norm(stop[1]), reference


def sheet_citation(reference, editions):
    """Parse exactly one sheet and an optional edition. Never trim trailing instructions."""
    words = reference.split()
    for name in sorted(editions, key=len, reverse=True):
        size = len(name.split())
        title = " ".join(words[:size])
        if norm(title) == name:
            edition = " ".join(words[size:])
            break
    else:
        external = re.fullmatch(r'(«[^«»]+»|“[^“”]+”|"[^"]+"|(?:(?:phiếu|sổ|bảng|biên bản) )?[a-z]+[-_]\d+[a-z0-9_-]*)(?: (.+))?',
                                reference, re.I)
        if not external:
            return None
        title = external[1].strip('«»“”"')
        edition = external[2] or ""
    registered = editions.get(norm(title), {})
    # A registered literal is authoritative even if its name contains "phiên bản".
    if not edition or norm(edition) in registered:
        return title, edition
    edition, labeled = re.subn(r"^(?:revision|phiên bản|bản)\s+", "", edition, flags=re.I)
    if title_spans(edition) == [(0, len(edition))] and edition[1:-1].strip():
        return title, edition[1:-1]
    key = norm(edition)
    compact = r"[a-z]|[a-z]*\d[a-z0-9]*|[a-z0-9]+(?:[-._/][a-z0-9]+)+"
    if key in registered or re.fullmatch(compact, key):
        return title, edition
    # An absent, unquoted numbered edition must follow a family actually
    # present on this sheet, including every word on either side of each number.
    if re.search(r"\d", key) and any(re.sub(r"\d+", "#", key) == re.sub(r"\d+", "#", v)
                                      for v in registered):
        return title, edition
    # A labeled sibling (e.g. one colour in an edition series) may replace
    # one final name token, never append a clause to a known version.
    family, _, suffix = key.rpartition(" ")
    if (labeled and " " in family and suffix.isalpha()
            and any(v.rpartition(" ")[0] == family and v.rpartition(" ")[2].isalpha() for v in registered)):
        return title, edition
    return None

def unresolved_edition_explanation(mark, citation, editions):
    title, edition = citation
    if not edition:
        return f"Thông báo về vạch {mark} chưa ghi phiên bản của {title}."
    present = sorted(editions.get(norm(title), {}).values())
    if present:
        return (f"Thông báo về vạch {mark} dẫn {title} bản {edition}, còn hồ sơ có "
                f"{', '.join(present)}. Cần xác nhận thông báo có áp dụng cho phiếu hiện có hay không.")
    return f"Thông báo về vạch {mark} dẫn {title} bản {edition}. Hồ sơ chưa có bản được dẫn để đối chiếu."


def screen_mark_evidence(rows, requested, setup, signed_readings):
    """Read notices before filtering their carrier sheets by the measured mark."""
    usable, issues, suspensions = [], [], []
    display_spans = {}
    known_marks = {requested}
    references = {}
    editions = {}
    sheets = []

    def flag(kind, action, explanation=""):
        issues.append((kind, action, explanation))

    for row in rows:
        for key in ("source_id", "document"):
            editions.setdefault(norm(row[key]), {})[norm(row["revision"])] = row["revision"]
            reference = (norm(row[key]), norm(row["revision"]))
            references.setdefault(reference, set()).add(row["source_id"])
        signed = signed_readings.get(row["source_id"])
        parts = [signed] if signed else volume_statements(row)
        if signed:
            display_spans[row["source_id"]] = signed
        if parts is None:
            flag("scope", f"Đối chiếu ranh giới tên phiên bản và phạm vi lệnh trên {source_reference(row)}.",
                 "Dấu bao tên phiên bản trên phiếu chưa khớp nên chưa xác định được phạm vi lệnh.")
            continue
        first = parts[0] if parts else ""
        provisional = " tạm ghi " in norm(first)
        text = norm(first).replace(" tạm ghi ", " là ")
        observation, reading = volume_observation(text, setup, signed=bool(signed))
        observed = volume_mark(observation)
        if observed:
            known_marks.add(observed)
        sheets.append((row, parts, observation, observed, reading, provisional))

    for row, parts, observation, observed, reading, provisional in sheets:
        declared = volume_mark(norm(row["field"]).replace(" tới vạch ", " đến vạch "))
        ref = source_reference(row)
        if declared and observed and declared != observed and requested in (declared, observed):
            flag("scope", f"Đối chiếu nhãn «{row['field']}» với trích đoạn «{observation}» trên {ref}; xác nhận vạch thực đo.",
                 f"Nhãn trên phiếu ghi vạch {declared[1]}, nhưng phần mô tả ghi vạch {observed[1]}.")
        if provisional and requested in (observed, declared):
            flag("review", f"Kiểm hiệu lực của số tạm ghi trên {ref}.")

        # A note can be the only statement on the signed sheet. An unfamiliar
        # compound statement cannot establish a foreign-only scope via its label.
        notice_only = bool(parts and mark_notice(parts[0]))
        if declared and declared != requested and not observation and not notice_only:
            flag("scope", f"Đối chiếu phạm vi trích đoạn với nhãn «{row['field']}» trên {ref}.")
        if observed and observed != requested:
            value = re.escape(norm(row["raw_value"] + " " + row["raw_unit"]))
            if reading != "chưa công bố" and not re.fullmatch(
                    rf"(?:khoảng |xấp xỉ )?{value}(?: theo lần cân thử)?", reading):
                flag("scope", f"Kiểm phạm vi điều kiện đi kèm số đo trên {ref}.")

        local = [] if notice_only else parts[:1]
        exclusive = False
        unmarked = not declared and observation == requested[0]
        if unmarked:
            flag("unmarked", f"Phiếu {ref} chưa ghi vạch đo; bổ sung phiếu hoặc đo lại đúng vạch được hỏi.",
                 "Phiếu hiện có chưa ghi số đo đến vạch nào.")
        previous_citation = None
        for part in parts if notice_only else parts[1:]:
            preceding = previous_citation
            previous_citation = None
            note = norm(part).rstrip(".;")
            if observed and note == "chỉ áp dụng cho vạch " + observed[1]:
                exclusive = True
                local.append(part)
                continue
            if exclusive and re.fullmatch(r"(?:con số|số ghi|số đo) (?:trên|này) không dùng cho (?:bất kỳ )?mốc (?:nào )?khác", note):
                local.append(part)
                continue
            if note in ("phiếu chưa ghi vạch đo", "chưa ghi vạch đo"):
                if not unmarked:
                    flag("scope", f"Phiếu {ref} chưa ghi vạch đo; bổ sung phiếu hoặc đo lại đúng vạch được hỏi.")
                continue
            if provisional and observed and note in ("đang kiểm lại hiệu lực của số đo ở vạch này",
                    "catalog đang kiểm lại hiệu lực của số đo ở vạch này", "chưa được báo giá trị cho khách"):
                continue
            directive = mark_notice(part)
            if directive:
                effect, mark, reference = directive
                citation = sheet_citation(reference, editions) if reference else None
                bound = (norm(citation[0]), norm(citation[1])) if citation else None
                cited = f" dẫn «{reference}»" if citation else ""
                previous_citation = citation
                if effect == "both":
                    if not reference and preceding:
                        doc, edition = preceding
                        cited = f" dẫn {doc}" + (f", phiên bản «{edition}»" if edition else "")
                    if reference:
                        flag("notice", f"Phiếu {ref}{cited}. Xác minh hiệu lực của lệnh ngừng dùng số đo của cả hai vạch "
                             f"đối với vạch {requested[1]} và phiếu được phép dùng khi báo lại.",
                             "Thông báo yêu cầu ngừng dùng số đo của cả hai vạch.")
                    else:
                        explanation = "Thông báo yêu cầu ngừng dùng số đo của cả hai vạch."
                        if not settlement_clauses(row, setup):
                            explanation += f" Tôi sẽ báo dung tích đến vạch {requested[1]} khi có phiếu cho phép dùng lại số đo."
                        flag("notice", f"Phiếu {ref}{cited}. Lệnh riêng ngừng dùng số đo ở cả hai vạch. "
                             f"Đối chiếu xem đã có văn bản cho phép dùng lại số đo ở vạch {requested[1]} "
                             "và phiếu đo hiện hành tương ứng hay chưa.",
                             explanation)
                elif (requested[0], mark) not in known_marks:
                    flag("notice", f"Đối chiếu tên vạch {mark} trên {ref}{cited} với vạch {requested[1]}; "
                         "xác minh thông báo có ảnh hưởng đến số đo đang hỏi hay không.",
                         f"Thông báo ghi vạch {mark}. Chưa rõ tên này có chỉ vạch {requested[1]} đang hỏi hay không.")
                elif reference and not citation:
                    flag("notice", f"Kiểm tra nguyên văn ghi chú trên {ref}; tách tên tài liệu, phiên bản và phạm vi lệnh.",
                         f"Chưa xác định được phạm vi ghi chú về vạch {mark} để xác nhận số đo đến vạch {requested[1]}.")
                elif reference and bound not in references:
                    if mark != requested[1]:
                        continue
                    flag("notice", f"Đối chiếu phạm vi và hiệu lực trên {ref}; xác định tài liệu và revision được dẫn «{norm(reference)}».",
                         unresolved_edition_explanation(mark, citation, editions))
                elif mark == requested[1] and effect == "review":
                    flag("review", f"Kiểm hiệu lực của vạch đang được kiểm lại trên {ref}.")
                elif mark == requested[1]:
                    suspensions.append((bound, ref))
            else:
                flag("scope", f"Làm rõ phạm vi và hiệu lực của ghi chú trên {ref}.")
        if notice_only or provisional or (observed and observed != requested):
            continue
        if len(local) < len(parts):
            display_spans[row["source_id"]] = " ".join(local)
        usable.append(row)

    withheld = set()
    for reference, notice_ref in suspensions:
        affected = [r for r in usable if not reference or r["source_id"] in references[reference]]
        withheld.update(r["source_id"] for r in affected)
        action = f"Kiểm hiệu lực theo ghi chú đình chỉ trên {notice_ref}"
        if affected:
            action += " và phiếu đo " + "; ".join(source_reference(r) for r in affected)
        # With an exact reference, other valid and independent sheets can still ground the reply.
        flag("suspended", action + ".")
    return [r for r in usable if r["source_id"] not in withheld], issues, display_spans


def dispute_resume(subject, disputed_ids, release_check=""):
    sheets = ("hai phiếu đo hiện hành " + " và ".join(disputed_ids) if len(disputed_ids) == 2
              else "các phiếu đo hiện hành " + ", ".join(disputed_ids))
    permission = f"{release_check}, " if release_check else ""
    return (f"Đối với {subject}, Sales chỉ được báo số sau khi Catalog {permission}đối soát {sheets}, "
            "rồi chốt giá trị được báo, đơn vị, revision và vị trí trên nguồn làm căn cứ.")


def configured_measure(rows, label, subject, setup, condition, kind, target, signed_readings):
    """Return the measurement decision and the IDs of any comparable sheets in dispute."""
    applicable = []
    invalid = []
    equivalent_targets = {}
    requested_mark = volume_mark(label) if kind == "volume" else None
    issues, display_spans = [], {}
    if requested_mark:
        rows, issues, display_spans = screen_mark_evidence(rows, requested_mark, setup, signed_readings)
    for row in rows:
        value = norm(row["raw_value"] + " " + row["raw_unit"])
        if kind == "volume":
            signed = signed_readings.get(row["source_id"])
            primary = signed or (next(iter(volume_statements(row)), "") if requested_mark else row["excerpt"])
            observed_label, observed_value = volume_observation(primary, setup, signed=bool(signed))
            declared_mark = volume_mark(norm(row["field"]).replace(" tới vạch ", " đến vạch "))
            if requested_mark:
                observed_mark = volume_mark(observed_label)
                # Conflicting attribution in a potentially applicable record is
                # unresolved, even if the raw number agrees with another sheet.
                if declared_mark and observed_mark and declared_mark != observed_mark:
                    if requested_mark in (declared_mark, observed_mark):
                        invalid.append(row)
                    continue
                source_mark = observed_mark or declared_mark
                if source_mark and source_mark[0] == requested_mark[0] and source_mark != requested_mark:
                    continue
                if not source_mark and observed_label == requested_mark[0]:
                    continue  # Unmarked reading of the generic metric.
            if signed and observed_label == label and observed_value != value:
                # assess_settlement already proved exact equality in volume units. Use the
                # signed operand and original sentence for numeric() and its conversion trace.
                amount, symbol = observed_value.split(maxsplit=1)
                equivalent_targets[row["source_id"]] = units(row["raw_unit"])[0]
                row = dict(row, raw_value=amount, raw_unit=symbol, excerpt=signed)
                value = observed_value
            match = observed_label == label and observed_value == value
            basis = setup
        else:
            component = re.sub(r"^(?:khối lượng|trọng lượng) (?:của )?", "", label)
            wording = (rf"(?:{re.escape(component)} (?:cân )?nặng |{re.escape(label)}(?: là |\s*:\s*))"
                       + re.escape(value) + r"(?: khi ([^.;!?]+))?")
            match = re.fullmatch(wording, norm(row["excerpt"]).removesuffix("."))
            basis = (match[1] or "") if match else ""
        unit = units(row["raw_unit"])
        valid_unit = unit and not unit[1] and SCALES[unit[0]][0] == kind
        if valid_unit and usable_operand(row, "") and match and (not condition or condition == basis):
            canonical = number(row["raw_value"]) * SCALES[unit[0]][1]
            applicable.append((canonical, basis, row))
        else:
            invalid.append(row)
    resume = f"Catalog xác nhận giá trị, đơn vị và phiếu hiện hành (revision, vị trí) cho {subject} trước khi Sales báo khách."
    # A notice naming one sheet cannot revoke an independent current reading.
    pending = [issue for issue in issues if issue[0] not in ("suspended", "unmarked") or not applicable]
    if pending:
        reasons = {reason for reason, _, _ in pending}
        if "suspended" in reasons:
            message = f"Số đo cho {subject} đang tạm dừng sử dụng."
        elif "review" in reasons:
            message = f"Hiệu lực của số đo cho {subject} đang được kiểm tra."
        else:
            message = f"Chưa xác nhận được số đo cho {subject}."
        explanations = dict.fromkeys(note for _, _, note in pending if note)
        if explanations:
            detail = " ".join(explanations)
            message = detail if reasons == {"notice"} else message + " " + detail
        actions = list(dict.fromkeys(action for _, action, _ in pending))
        if applicable:
            actions.append("Đối chiếu với " + "; ".join(source_reference(r) for _, _, r in applicable) + ".")
        return gap("catalog_owner", message, f"Catalog xác minh {subject}. " + " ".join(actions), resume), ()
    if not applicable and not invalid:
        return gap("catalog_owner", f"Chưa có số đo hiện hành cho {subject}.",
                   f"Bổ sung phiếu hoặc đo {subject}, ghi đơn vị và vị trí trên tài liệu.", resume), ()
    measured_rows = [row for _, _, row in applicable]
    bases = {basis for _, basis, _ in applicable}
    if len(bases) == 1 and len({value for value, _, _ in applicable}) > 1:
        ticket = f"Catalog phân xử {subject}: " + "; ".join(documented_value(r) for r in measured_rows) + "."
        if invalid:
            ticket += " Kiểm riêng căn cứ chưa rõ trên " + "; ".join(source_reference(r) for r in invalid) + "."
        ids = tuple(row["source_id"] for row in measured_rows)
        return gap("catalog_owner", f"Các phiếu hiện hành chưa thống nhất về {subject}.", ticket,
                   dispute_resume(subject, ids)), ids
    if invalid or len(bases) > 1:
        review_rows = invalid or measured_rows
        return gap("catalog_owner", f"Chưa xác nhận cùng điều kiện đo cho {subject}.",
                   f"Đối chiếu điều kiện, số đo và đơn vị cho {subject}: " +
                   "; ".join(source_reference(row) for row in review_rows) + ".", resume), ()
    # Validate signed rows above. At presentation time keep the original
    # observation and its qualifiers, excluding directives about another mark.
    presentation = [dict(r, excerpt=display_spans[r["source_id"]]) if r["source_id"] in display_spans else r
                    for r in measured_rows]
    if not target and len(presentation) == 1:
        target = equivalent_targets.get(presentation[0]["source_id"])
    return numeric("", presentation, kind, target, None), ()


AUTHORITY_FIELDS = {"hiệu lực số đo", "quyền dùng lại số đo"}
ORDER_PERIOD = re.compile(r"(?:mã )?đợt (" + ID_TOKEN + r"), từ (" + DAY +
                          r")(?: đến (?:hết )?(" + DAY + r"))?, (.+)")


def civil_day(text):
    """Yearless dates are comparable only within one named batch and date precision."""
    day, month, *year = map(int, re.findall(r"\d+", text))
    if not year and month == 2 and day == 29:
        return None
    try:
        return date(year[0] if year else 2000, month, day)
    except ValueError:
        return None


SHORT_DAY = r"\d{1,2}/\d{1,2}"


def long_day(short):
    day, month = short.split("/")
    return f"ngày {day} tháng {month}"


def printed_identity(row):
    name, variant = scope_levels(row)[:2]
    return re.escape(f"{name} ({norm(row['sku'])}), {variant}")


def scoped_register_order(row, text, setup):
    """Bind the printed header as well as the structured SKU and configuration."""
    parts = scope_levels(row)
    if len(parts) != 3 or parts[2] != setup or row["raw_unit"]:
        return None
    cell = norm(row["raw_value"])
    if cell == "dừng tư vấn" and norm(row["field"]) == "hiệu lực số đo":
        stop = re.fullmatch(rf"từ ({SHORT_DAY}), ngừng dùng số đo của mọi vạch trên "
                            + printed_identity(row) + rf", đợt ({ID_TOKEN}), khi " + re.escape(setup)
                            + r"\. muốn báo lại phải có quyền được cấp sau lệnh cho đúng phạm vi", text)
        if stop:
            return stop[2], long_day(stop[1]), None, "đình chỉ số đo ở cả hai vạch"
    if cell == "mở lại" and norm(row["field"]) == "quyền dùng lại số đo":
        grant = re.fullmatch(rf"cấp và có hiệu lực từ ({SHORT_DAY}) đến hết ({SHORT_DAY})\. "
                             r"(cho sales báo số ở vạch [\w -]+? của " + re.escape(", ".join(parts))
                             + rf"), đợt ({ID_TOKEN})", text)
        if grant:
            return grant[4], long_day(grant[1]), long_day(grant[2]), grant[3]
    return None


def granted_mark(row, body, setup):
    if norm(row["raw_value"]) == "mở lại" and not row["raw_unit"]:
        match = re.fullmatch(r"cho sales báo số ở vạch ([\w -]+?) của " + re.escape(norm(row["scope"])), body)
        if match and volume_mark("dung tích đến vạch " + match[1]):
            return match[1]
    variant = scope_levels(row)[1:2]
    if variant and norm(row["raw_value"]) == "cho phép báo số" and not row["raw_unit"]:
        bound = re.fullmatch(r"mở lại quyền báo dung tích cho vạch ([\w -]+?), " + re.escape(setup)
                             + ", " + re.escape(variant[0]), body)
        if bound:
            return bound[1]
    product = " ".join(scope_levels(row)[:2])
    grant = re.fullmatch(r"cho phép dùng lại số đo đến vạch ([\w -]+?) trên " + re.escape(product)
                         + r", khi " + re.escape(setup)
                         + r"(?:\. văn bản này chỉ mở lại đúng vạch nêu trên)?", body)
    if (grant and not row["raw_unit"] and norm(row["raw_value"]) in
            {"cho phép dùng lại số đo", "cho phép dùng lại ở vạch nêu trong văn bản"}):
        return grant[1]
    grant = re.fullmatch(r"cho phép dùng lại số đo (?:ở|tại|đến) vạch ([\w -]+?) khi " + re.escape(setup)
                         + r"(?:\. chỉ mở lại cho vạch và đợt ghi ở điều khoản này)?", body)
    if grant and not row["raw_unit"] and norm(row["raw_value"]) == "cho phép dùng lại số đo":
        return grant[1]
    return None


def dated_order(text, setup):
    """Read the effective day separately from the batch and the actual operative clause."""
    m = re.fullmatch(r"từ (" + DAY + r")(?: đến (?:hết )?(" + DAY + r"))?, (?:cho )?(?:đợt|lô) ("
                     + ID_TOKEN + r"), (.+)", text)
    if m:
        return m[3], m[1], m[2], m[4]
    m = re.fullmatch(r"lệnh (" + DAY + r"): kể từ ngày này (đình chỉ số đo ở cả hai vạch) của (?:đợt|lô) ("
                     + ID_TOKEN + r") khi " + re.escape(setup), text)
    if m:
        return m[3], m[1], None, m[2]
    grant = re.fullmatch(r"quyết định cấp và bắt đầu hiệu lực (" + DAY + r"), đến hết (" + DAY
                         + r"), cho (?:đợt|lô) (" + ID_TOKEN + r")\. (.+)", text)
    if grant:
        return grant[3], grant[1], grant[2], grant[4]
    stop = re.fullmatch(r"lệnh (" + DAY + r"): (?:kể từ ngày này ngừng dùng số đo|đình chỉ lại việc báo dung tích) ở cả hai vạch của "
                        r"(?:đợt|lô) (" + ID_TOKEN + r") khi " + re.escape(setup)
                        + r"\. (?:muốn báo khách phải có văn bản mở lại sau lệnh cho đúng phạm vi|"
                        r"phải có quyền cấp sau lệnh này mới được báo khách)", text)
    if stop:
        return stop[2], stop[1], None, "đình chỉ số đo ở cả hai vạch"
    stop = re.fullmatch(r"từ (" + DAY + r"), ngừng dùng số đo để tư vấn cả hai vạch của đợt (" + ID_TOKEN
                        + "), " + re.escape(setup) + r"\. muốn báo khách cần quyền mở lại sau lệnh cho vạch và cấu hình đang hỏi", text)
    if stop:
        return stop[2], stop[1], None, "đình chỉ số đo ở cả hai vạch"
    grant = re.fullmatch(r"quyết định cấp và bắt đầu hiệu lực (" + DAY + r"), đến hết (" + DAY
                         + r")\. (mở lại quyền báo dung tích cho vạch [^.;]+), đợt (" + ID_TOKEN
                         + r")(?:\. ký từ thẩm định độc lập với [\w -]+)?", text)
    if grant:
        return grant[4], grant[1], grant[2], grant[3]
    return None


def excluded_permit_references(records, barrier, batch, as_of, mark, setup):
    """Ticket-only citations. An archived or differently configured permit cannot authorize a claim."""
    stop_day, order, _ = barrier
    header = scope_levels(order)[:2]
    today = civil_day(as_of)
    references = []
    for row in sorted(records, key=lambda r: r["source_id"]):
        if row["sku"] != order["sku"] or norm(row["field"]) != "quyền dùng lại số đo":
            continue
        scope = scope_levels(row)
        if len(scope) not in (2, 3) or scope[:2] != header:
            continue
        written_setup = scope[2] if len(scope) == 3 else setup
        reasons = []
        if row["state"] == "superseded":
            reasons.append("đã bị thay thế")
        if written_setup != setup:
            reasons.append(f"áp dụng khi {written_setup}, khách hỏi khi {setup}")
        if not reasons:
            continue
        period = ORDER_PERIOD.fullmatch(norm(row["excerpt"]).removesuffix("."))
        if not period or period[1] != batch or granted_mark(row, period[4], written_setup) != mark:
            continue
        start, end = period.group(2, 3)
        if any((" năm " in d) != (" năm " in as_of) for d in (start, end) if d):
            continue
        begins = civil_day(start)
        ends = civil_day(end) if end else None
        if not begins or not stop_day < begins <= today or (end and (not ends or ends < today)):
            continue
        references.append(f"{source_reference(row)} ({start}, {', '.join(reasons)})")
    return references


def missing_permit_trace(row):
    return [label for key, label in (("revision", "revision phát hành"), ("locator", "vị trí điều khoản mở lại"))
            if not usable_reference(row[key])]


def effective_releases(documents, batch, as_of, mark, setup, signed_stops, *, expired_periods=None, trace_repairs=None,
                       trace_starts=None, signed_after=None, unresolved_order=None, unusable_grants=None, wrong_marks=None):
    """Require an affirmative, in-scope release later than every applicable stop."""
    stops = list(signed_stops)
    exclusions = {}

    def latest_order():
        return max(stops, key=lambda item: (item[0], item[1]["source_id"]), default=None)

    def denied(reason):
        # Preserve the dated barrier for the standalone ticket even if a permit cannot be parsed.
        return [], reason, exclusions, latest_order() if signed_stops else None, ""

    if not batch or not as_of or not (today := civil_day(as_of)):
        return denied("Chưa xác định được một đợt và ngày tra cứu hợp lệ.")
    grants, details = [], []
    foreign_stops, dated_stops = {}, {}
    explicit_barrier = False

    def explain(row, reason, description=None):
        exclusions[row["source_id"]] = reason
        details.append(f"{row['document']} bản {row['revision']} {description or reason}.")

    for row in documents:
        text = norm(row["excerpt"]).removesuffix(".")
        source_batch = BATCH.match(text)
        if source_batch and source_batch[1] != batch:
            if norm(row["field"]) == "quyền dùng lại số đo":
                explain(row, f"ghi đợt {source_batch[1].upper()}")
            else:
                foreign_stops[row["source_id"]] = f"thuộc đợt {source_batch[1].upper()}, ngoài đợt {batch.upper()}"
            continue
        classic = ORDER_PERIOD.fullmatch(text)
        scoped_order = scoped_register_order(row, text, setup)
        parsed = classic.groups() if classic else scoped_order or dated_order(text, setup)
        if not parsed:
            return denied("Chưa xác định được đợt hoặc phạm vi hiệu lực của văn bản hiện hành.")
        written_batch, start, end, body = parsed
        if written_batch != batch:
            if norm(row["field"]) == "quyền dùng lại số đo":
                explain(row, f"ghi đợt {written_batch.upper()}, còn khách hỏi {batch.upper()}")
            else:
                foreign_stops[row["source_id"]] = f"thuộc đợt {written_batch.upper()}"
            continue
        if any((" năm " in d) != (" năm " in as_of) for d in (start, end) if d):
            return denied("Chưa đối chiếu được năm áp dụng với thời điểm khách hỏi.")
        begins = civil_day(start)
        ends = civil_day(end) if end else None
        if not begins or (end and (not ends or ends < begins)):
            return denied("Khoảng ngày hiệu lực trên văn bản chưa đủ căn cứ.")
        if begins > today:
            if norm(row["field"]) == "quyền dùng lại số đo":
                incomplete_ref = not all(usable_reference(row[k]) for k in ("revision", "locator"))
                explain(row, f"chỉ có hiệu lực từ {start}", f"ghi mốc bắt đầu {start}" if incomplete_ref else None)
            else:
                dated_stops[row["source_id"]] = f"thuộc đợt {batch.upper()}, chỉ bắt đầu từ {start}"
            continue
        if norm(row["field"]) == "hiệu lực số đo":
            stop = re.fullmatch(BOTH_MARKS_STOP + r"(?:\. văn bản mở lại sau ngày này chỉ có hiệu lực "
                                r"cho vạch và phạm vi ghi trên văn bản)?", body)
            if scoped_order or (not classic and norm(row["raw_value"]) in {"đình chỉ sử dụng số đo", "ngừng báo số"} and not row["raw_unit"]):
                listed = re.fullmatch(r"đình chỉ dùng số đo (?:tại|ở) vạch (.+?) khi " + re.escape(setup), body)
                if listed:
                    marks = listed[1].split(" và vạch ")
                    if not all(volume_mark("dung tích đến vạch " + m) and not
                               re.search(r"\b(?:vạch|từ|đến|kể cả|bao gồm|ngoại trừ)\b", m) for m in marks):
                        return denied("Chưa xác định được các vạch chịu lệnh ngừng.")
                    if mark not in marks:
                        continue
                elif body != "đình chỉ số đo ở cả hai vạch":
                    return denied("Chưa xác định được phạm vi của lệnh ngừng đang có trong hồ sơ.")
                explicit_barrier = True
            elif not stop or not re.fullmatch(BOTH_MARKS_STOP, norm(row["raw_value"])):
                return denied("Chưa xác định được phạm vi của lệnh ngừng đang có trong hồ sơ.")
            stops.append((begins, row, start))
            dated_stops[row["source_id"]] = (f"áp dụng cho đợt {batch.upper()} từ {start}" +
                                             (f" đến hết {end}" if end else ""))
            continue
        authorized_mark = granted_mark(row, body, setup)
        if ends and today > ends:
            expiry = f"đã hết hiệu lực sau {end}"
            if authorized_mark and authorized_mark != mark:
                expiry = f"chỉ cho phép dùng lại ở vạch {authorized_mark}, {expiry}"
                if wrong_marks is not None:
                    wrong_marks[row["source_id"]] = (authorized_mark, end)
            explain(row, expiry)
            if unusable_grants is not None and authorized_mark:
                unusable_grants[row["source_id"]] = expiry
            if (expired_periods is not None and authorized_mark == mark
                    and all(usable_reference(row[k]) for k in ("revision", "locator"))):
                expired_periods.append((begins, ends, row["source_id"], start, end))
            continue
        if not authorized_mark:
            return denied("Nội dung văn bản chưa xác nhận rõ quyền dùng lại cho cấu hình đang hỏi.")
        if authorized_mark == mark:
            grants.append((begins, row, start))
        else:
            why = f"chỉ cho phép dùng lại ở vạch {authorized_mark}"
            if wrong_marks is not None:
                wrong_marks[row["source_id"]] = (authorized_mark, None)
            explain(row, why)
            if unusable_grants is not None:
                unusable_grants[row["source_id"]] = why
    latest_stop = latest_order()
    valid = []
    incomplete = []
    for begins, row, start in grants:
        ties = [order for d, order, _ in stops if d == begins]
        after_all = ties and all(norm(s["source_id"]) in (signed_after or {}).get(row["source_id"], ())
                                 for s in ties)
        if latest_stop and (begins < latest_stop[0] or (begins == latest_stop[0] and not after_all)):
            stop_date, stop_row, stop_start = latest_stop
            order = "trước" if begins < stop_date else "cùng ngày với"
            exclusions[row["source_id"]] = f"{start}, {order} lệnh ngừng {source_reference(stop_row)} {stop_start}"
            if (unresolved_order is not None and begins == stop_date and not missing_permit_trace(row)
                    and row["source_id"] in (signed_after or {})
                    and all(usable_reference(s[k]) for s in ties for k in ("revision", "locator"))):
                unresolved_order[row["source_id"]] = sorted(ties, key=lambda s: s["source_id"])
            continue
        if signed_stops or explicit_barrier or not usable_reference(row["revision"]) or not usable_reference(row["locator"]):
            missing = missing_permit_trace(row)
            if missing:
                what = " và ".join(missing)
                citation = [row["document"]]
                if usable_reference(row["revision"]):
                    citation.append(f"bản {row['revision']}")
                if usable_reference(row["locator"]):
                    citation.append(row["locator"])
                need = f"{what} trên văn bản {row['source_id']} ({', '.join(citation)})"
                if trace_repairs is not None:
                    trace_repairs[row["source_id"]] = need
                if trace_starts is not None:
                    trace_starts[row["source_id"]] = start
                exclusions[row["source_id"]] = f"{start}, thiếu {what}"
                # One otherwise applicable permit suffices. Prefer fewer missing fields, then the newest.
                incomplete.append((len(missing), -begins.toordinal(), row["source_id"], need))
                continue
        valid.append(row)
    if grants and not valid and not signed_stops:
        details.append("Văn bản mở lại chưa có hiệu lực sau lệnh ngừng mới nhất.")
    # The ticket names all orders in the dossier, even if the permit gate passed.
    # Only disambiguate the list when it includes an order from another batch.
    if foreign_stops:
        exclusions.update(foreign_stops)
        exclusions.update(dated_stops)
    need = min(incomplete)[-1] if incomplete and not valid else ""
    return valid, " ".join(dict.fromkeys(details)), exclusions, latest_stop if signed_stops or explicit_barrier else None, need


def excluded_sheet_references(records, identity_row, requested_mark, setup):
    """Cite rejected sheets for Catalog only. Never feed these rows into claim selection."""
    references, other_identities = [], []
    has_target_sheet = False
    header = scope_levels(identity_row)[:2]
    for row in sorted(records, key=lambda r: r["source_id"]):
        scope = scope_levels(row)
        if len(scope) not in (2, 3) or scope[0] != header[0]:
            continue
        field = norm(row["field"]).replace(" tới vạch ", " đến vạch ")
        declared = volume_mark(field)
        if (declared[0] if declared else field) != requested_mark[0]:
            continue
        sheet_setup = scope[2] if len(scope) == 3 else setup
        statements = volume_statements(row)
        if not statements:
            continue
        label, value = volume_observation(statements[0], sheet_setup)
        measured = volume_mark(label)
        if (not measured or measured[0] != requested_mark[0] or (declared and declared != measured)
                or value != norm(row["raw_value"] + " " + row["raw_unit"])):
            continue
        reasons = []
        wrong_sku = row["sku"] != identity_row["sku"]
        wrong_variant = scope[1] != header[1]
        if wrong_sku or wrong_variant:
            # Only a current, otherwise matching measurement from this product family
            # can explain an identity mismatch. Never copy its number into the ticket.
            unit = units(row["raw_unit"])
            if (row["state"] != "current" or not VARIANT.match(scope[1]) or measured != requested_mark
                    or len(scope) != 3 or sheet_setup != setup or number(row["raw_value"]) is None
                    or not unit or unit[1] or SCALES[unit[0]][0] != "volume"):
                continue
            if wrong_sku:
                reasons.append(f"ghi SKU {row['sku']}, cần SKU {identity_row['sku']}")
            if wrong_variant:
                reasons.append(f"ghi {scope[1]}, cần {header[1]}")
            other_identities.append(f"{source_reference(row)} ({', '.join(reasons)})")
            continue
        if row["state"] == "superseded":
            reasons.append("đã bị thay thế")
        if not applies_to_setup(sheet_setup, setup, field):
            reasons.append(f"ghi cấu hình {sheet_setup}, cần {setup}")
        if measured != requested_mark:
            reasons.append(f"đo đến vạch {measured[1]}, cần vạch {requested_mark[1]}")
        if reasons:
            references.append(f"{source_reference(row)} ({', '.join(reasons)})")
        else:
            has_target_sheet = True
    # A dispute between target sheets must be resolved from those sheets alone.
    return references if has_target_sheet else references + other_identities


SHEET_LIST = r"[\w-]+(?:(?:,\s*| (?:và|với) )[\w-]+)+"


def archived_sheets(id_list, records, row, label, setup):
    """Resolve every cited sheet against the original SKU, configuration, measured mark and unit."""
    ids = re.split(r",\s*| (?:và|với) ", id_list)
    if len(set(ids)) != len(ids) or len(ids) < 2:
        return False
    for sid in ids:
        refs = [r for r in records if norm(r["source_id"]) == sid]
        if len(refs) != 1:
            return False
        ref = refs[0]
        if (ref["state"] != "superseded" or ref["sku"] != row["sku"]
                or scope_levels(ref) != scope_levels(row) or not usable_operand(ref, "")):
            return False
        field = norm(ref["field"]).replace(" tới vạch ", " đến vạch ")
        unit = units(ref["raw_unit"])
        if (field not in (label, volume_mark(label)[0]) or not unit or unit[1]
                or SCALES[unit[0]][0] != "volume" or volume_observation(ref["excerpt"], setup)
                != (label, norm(ref["raw_value"] + " " + ref["raw_unit"]))):
            return False
    return True


def settlement_clauses(row, setup):
    """Recognize the archive, issue and observation clauses without approving their content."""
    parts = volume_statements(row)
    if not parts or scope_levels(row)[-1] != setup:
        return None
    # A signed measurement and an order suspending both marks can share a document.
    # Only a complete standalone directive inherits the date of the scoped signed decision.
    stop_parts = [part for part in parts if mark_notice(part) == ("both", "", "")]
    if len(stop_parts) > 1 or len(parts) - len(stop_parts) != 3:
        return None
    product = " ".join(scope_levels(row)[:2])
    archive_clause = r"(?:hai |các )?phiếu (" + SHEET_LIST + r") đã (?:được )?lưu lịch sử"
    issue_clause = (r"catalog (đã|chưa) (?:đối soát và ký chốt|ký xác nhận kết quả đối soát) (?:riêng )?cho "
                    + re.escape(product) + r", đợt (" + ID_TOKEN + r"), (" + DAY + r")")
    history, issue, reading = None, None, None
    for part in parts:
        text = norm(part).rstrip(".")
        if match := re.fullmatch(archive_clause, text):
            history = match[1]
        elif match := re.fullmatch(issue_clause, text):
            issue = match
        elif " được báo là " in text:
            reading = part
    if history and issue and reading:
        return history, issue.groups(), reading, bool(stop_parts)
    return None


def assess_settlement(row, records, label, setup, context):
    """Return a verified reading or documented reasons to withhold it; unknown prose stays unresolved."""
    clauses = settlement_clauses(row, setup)
    batch, as_of = context
    if not clauses or not batch or not as_of:
        return None, []
    history, (signed, written_batch, written_day), reading, stops_both = clauses
    issued, asked = civil_day(written_day), civil_day(as_of)
    if not issued or not asked or (" năm " in written_day) != (" năm " in as_of):
        return None, []

    sid = row["source_id"]
    fixes = []
    observed, value = volume_observation(reading, setup, signed=True)
    if observed != label:
        written = SETUP.search(norm(reading))
        if not written or written[1] == setup:
            return None, []
        observed, value = volume_observation(reading, written[1], signed=True)
        if observed != label:
            return None, []
        fixes.append((f"Phạm vi trên {sid} ghi {setup}, nhưng câu đo mô tả {written[1]}.",
                      f"lấy kết luận đã ký cho cấu hình {setup}"))
    if value != norm(row["raw_value"] + " " + row["raw_unit"]):
        # Quote numbers internally only when the shown value and unit really occur in the source.
        quoted = re.search(r" được báo là (\d+(?:[.,]\d+)?\s+(?:" + UNIT_RE + r"))(?=[.;!?]?\s*(?:$|khi ))",
                           reading, re.I)
        if not quoted or norm(quoted[1]) != value:
            return None, []
        amount, unit = quoted[1].split(maxsplit=1)
        printed, stored = units(unit), units(row["raw_unit"])
        qty, raw = number(amount), number(row["raw_value"])
        if (not printed or printed[1] or not stored or stored[1] or SCALES[stored[0]][0] != "volume"
                or qty is None or raw is None):
            return None, []
        dimension, factor = SCALES[printed[0]]
        if dimension != "volume":
            fixes.append((f"Kết luận trên {sid} dùng đơn vị {unit} nên chưa xác nhận được dung tích.",
                          f"đối chiếu trường {row['raw_value']} {row['raw_unit']} với trích đoạn {quoted[1]} "
                          f"trên {sid}, lấy bản đính chính đã ký ghi giá trị, đơn vị dung tích và vị trí dòng kết luận"))
        elif qty * factor != raw * SCALES[stored[0]][1]:
            fixes.append((f"Trường giá trị và trích đoạn kết luận của {sid} ghi hai số khác nhau.",
                          f"đối chiếu trường giá trị {row['raw_value']} {row['raw_unit']} với trích đoạn "
                          f"{quoted[1]} trên {sid}, rồi lấy bản đính chính đã ký xác nhận số và đơn vị"))
    if signed != "đã" and written_batch != batch:
        fixes.append((f"Phiếu {sid} chưa được đối soát và ký chốt, lại ghi đợt {written_batch.upper()} "
                      f"trong khi khách hỏi đợt {batch.upper()}.",
                      f"lấy một kết luận đã đối soát và ký phát hành cho đúng đợt {batch.upper()} của khách"))
    elif signed != "đã":
        fixes.append((f"Phiếu {sid} ghi Catalog chưa đối soát và ký chốt.",
                      f"hoàn tất đối soát và lấy kết luận đã ký phát hành cho {sid}"))
    if issued > asked:
        fixes.append((f"Phiếu {sid} ghi {written_day}, sau ngày khách hỏi ({as_of}).",
                      f"lấy kết luận có hiệu lực tại {as_of} cho đúng đợt {batch.upper()}"))
    if written_batch != batch and signed == "đã":
        fixes.append((f"Phiếu {sid} ghi đợt {written_batch.upper()}, còn khách hỏi đợt {batch.upper()}.",
                      f"lấy biên bản chốt ghi đúng đợt {batch.upper()} của khách"))
    if not archived_sheets(history, records, row, label, setup):
        ids = set(re.split(r",\s*| (?:và|với) ", history))
        foreign = [r for r in records if norm(r["source_id"]) in ids and r["sku"] != row["sku"]]
        if not foreign:
            # Unresolved history must never be presented as a specific SKU mismatch.
            return None, []
        for ref in sorted(foreign, key=lambda r: r["source_id"]):
            fixes.append((f"Biên bản {sid} dẫn phiếu lịch sử {ref['source_id']} thuộc SKU "
                          f"{ref['sku']}, còn khách hỏi {row['sku']}.",
                          f"đối chiếu liên kết từ {sid} tới {source_reference(ref)} và xác nhận lại "
                          f"kết luận bằng lịch sử đúng SKU {row['sku']}"))
    if norm(row["document"]) == "phiếu chuyển tin":
        fixes.append((f"{sid} là phiếu chuyển tin chép lại kết quả.",
                      f"lấy biên bản chính thức làm căn cứ cho {sid}, có chữ ký, phiên bản phát hành và vị trí dòng kết luận"))
    if not usable_reference(row["revision"]):
        fixes.append((f"Phiếu {sid} chưa xác định được phiên bản phát hành.",
                      f"bổ sung phiên bản phát hành của {sid} và đối chiếu dòng kết luận trên đúng bản đó"))
    if fixes and not usable_reference(row["locator"]):
        fixes.append((f"Phiếu {sid} còn thiếu vị trí dòng kết luận.",
                      f"bổ sung vị trí dòng kết luận trên {sid}"))
    if row["state"] == "superseded":
        # Cite a retired conclusion only when it actually bound this requested measurement.
        if fixes:
            return None, []
        fixes.append((f"Biên bản đo {sid} đã bị thay thế, hồ sơ chưa có kết luận hiện hành cho số đo này.",
                      f"lấy biên bản hiện hành thay cho {sid} và xác nhận giá trị, đơn vị, revision và vị trí dòng kết luận"))
    elif fixes and stops_both:
        stop = f"lệnh dừng trên {sid}"
        if signed == "đã" and written_batch == batch and issued <= asked:
            stop += f" {written_day}"
        fixes.append((f"{sid} còn có lệnh ngừng dùng số đo của cả hai vạch. "
                      f"Tôi chỉ báo dung tích sau khi Catalog có kết luận đo đã chỉnh sửa, ký xác nhận "
                      f"và văn bản mở lại quyền dùng số đo đúng vạch {volume_mark(label)[1]} có hiệu lực sau {stop}.",
                      f"đối chiếu phạm vi của lệnh dừng trên {sid} và xác nhận quyền mở lại "
                      f"đúng vạch {volume_mark(label)[1]} có hiệu lực sau lệnh dừng áp dụng"))
    if fixes:
        return None, fixes
    return (reading, written_day if stops_both else None), []


def usable_reference(value):
    return bool(value.strip()) and not re.search(r"\b(?:thiếu|chưa|không rõ)\b|^(?:n/?a|tbd|unknown|[-?]+)$", norm(value))


def settlement_followup(rows, records, label, setup, context):
    """Read progress solely as a request for documentation. Its copied number cannot become a claim."""
    batch, as_of = context
    if not batch or not as_of or not civil_day(as_of):
        return None
    mark = volume_mark(label)[1]
    needs = []
    for row in rows:
        if norm(row["field"]) != "tiến độ xử lý" or scope_levels(row)[-1] != setup:
            continue
        parts = volume_statements(row)
        if not parts:
            continue
        scope = re.escape(f"vạch {mark}, đợt {batch}, {as_of}")
        status = norm(row["raw_value"])
        locator_missing = status == "thiếu vị trí dòng kết luận"
        if not locator_missing and status != "chưa phát hành kết luận":
            continue
        history, need, incomplete = None, None, False
        for part in parts:
            text = norm(part).rstrip(".;")
            if match := re.fullmatch(r"catalog đã đối soát (?:các phiếu |hai phiếu )?(" + SHEET_LIST + ")", text):
                if history or not locator_missing:
                    break
                history = match[1]
            elif match := re.fullmatch(r"(?:bản chuyển tin chép|phiếu dẫn lại) kết quả \d+(?:[.,]\d+)? [\w]+ từ "
                                       r"(biên bản [\w -]+? (?:bản|revision) [\w.-]+) cho " + scope, part.strip(" .;"), re.I):
                if need or not locator_missing:
                    break
                need = "vị trí dòng kết luận trong " + match[1]
            elif re.fullmatch(r"(?:bản chuyển tin |phiếu )?(?:thiếu|chưa có) vị trí dòng kết luận trong biên bản chính thức", text):
                if not locator_missing:
                    break
                incomplete = True
            elif match := re.fullmatch(r"catalog sẽ đối soát (?:các phiếu )?(" + SHEET_LIST + ") ở " + scope, text):
                if history or locator_missing:
                    break
                history = match[1]
                need = "kết luận đã phát hành ghi giá trị, đơn vị, revision và vị trí nguồn"
            elif re.fullmatch(r"(?:mới ghi lịch xử lý, )?chưa phát hành kết luận(?:, chưa chốt giá trị để báo số)?", text):
                if locator_missing:
                    break
                incomplete = True
            elif text not in ("chưa được dùng để báo số", "cần lấy vị trí nguồn chốt"):
                break
        else:
            if history and need and incomplete and archived_sheets(history, records, row, label, setup):
                needs.append((row, need))
    if len(needs) == 1:
        return needs[0]
    return None


def release_decision(measurement, disputed_ids, documents, reading_rows, context, mark, setup, subject, excluded_sheets,
                     followup, signed_stops, catalog_records, repairs, fully_diagnosed):
    batch, as_of = context
    grants, detail, exclusions, barrier, permit_need = effective_releases(documents, batch, as_of, mark, setup, signed_stops)
    claims, measurement_gaps = measurement
    period = (f"đợt {batch.upper()}" if batch else "đợt cần xác nhận")
    if as_of:
        period += ", " + as_of
    if claims and grants and not measurement_gaps:
        for claim in claims:
            claim["source_ids"].extend(r["source_id"] for r in grants)
            claim["text"] += f" Số đo được phép dùng lại ở vạch {mark} cho {period}."
        return claims, []

    reasons, tasks, resume = [], [], []
    reopening = ""
    if not grants:
        if barrier:
            _, order, issued = barrier
            document = (f"văn bản mở lại quyền dùng số đo ở đúng vạch {mark} "
                        f"có hiệu lực sau lệnh {order['source_id']} {issued}")
            if permit_need:
                reasons.append(f"Tôi đang chờ Catalog bổ sung {permit_need}. "
                               f"Tôi chỉ báo số sau khi Catalog đối chiếu điều khoản đó và xác nhận {document}.")
                reopening = f"bổ sung {permit_need} và đối chiếu điều khoản tại vị trí đó để xác nhận {document}"
                tasks.append(f"Catalog {reopening} cho đúng đợt và cấu hình đang hỏi. Căn cứ dừng: {source_reference(order)}.")
            else:
                reopening = f"xác nhận {document}"
                reasons.append(f"Lệnh {order['source_id']} {issued} dừng dùng số đo. "
                               f"Tôi chỉ báo số khi Catalog {reopening}.")
                tasks.append(f"Catalog cần xác minh {document} cho đúng đợt và cấu hình đang hỏi. "
                             f"Căn cứ dừng: {source_reference(order)}.")
        else:
            reasons.append(f"Chưa xác nhận quyền dùng lại số đo ở vạch {mark} cho {period}.")
            tasks.append("Xác minh văn bản cho phép dùng lại còn hiệu lực ở đúng vạch sau lệnh đình chỉ.")
            resume.append("văn bản cho phép áp dụng sau lệnh đình chỉ")
        if detail:
            reasons.append(detail)
    if followup:
        note, need = followup
        reasons.append(f"Chưa thể báo {subject} vì còn thiếu {need}.")
        tasks.append(f"Catalog bổ sung {need} cho đúng vạch {mark}. Căn cứ chuyển việc: {source_reference(note)}.")
        resume.append(need)
    elif measurement_gaps and not fully_diagnosed:
        reasons.extend(msg for msg, _ in measurement_gaps)
        tasks.append("Đối soát phiếu đo hiện hành đúng vạch và cấu hình. " +
                     " ".join(action["action"] for _, action in measurement_gaps))
        resume.append("phiếu đo hiện hành, giá trị, đơn vị, revision và vị trí")
    # Diagnostics can refine an existing hold, never grant use of a rejected measurement.
    checks = []
    repair_refs = []
    if measurement_gaps:
        for row, findings in repairs:
            repair_refs.append(source_reference(row) + (" (đã bị thay thế)" if row["state"] == "superseded" else ""))
            for reason, correction in findings:
                reasons.append(reason)
                tasks.append(f"{reason} Catalog cần {correction}.")
                checks.append(correction)
    # Trace the documents already at hand without asking Catalog to reacquire them.
    refs = []
    for row in documents:
        reference = source_reference(row)
        if row["source_id"] in exclusions and (not grants or norm(row["field"]) == "hiệu lực số đo"):
            reference += f" ({exclusions[row['source_id']]})"
        refs.append(reference)
    if barrier and not grants:
        refs.extend(excluded_permit_references(catalog_records, barrier, batch, as_of, mark, setup))
    if claims:
        ids = {sid for c in claims for sid in c["source_ids"]}
        refs.extend(source_reference(r) for r in reading_rows if r["source_id"] in ids)
    ticket = f"{subject}, {period}. " + " ".join(tasks)
    if excluded_sheets:
        refs.extend(excluded_sheets)
        if grants and (not repairs or fully_diagnosed):
            ticket += f" Quyền dùng lại ở vạch {mark} đã được xác nhận."
    refs.extend(repair_refs)
    if exclusions and claims and not grants and not measurement_gaps:
        ticket += f" Đã có phép đo đúng vạch {mark} và cấu hình {setup}."
    if refs:
        ticket += " Hồ sơ: " + "; ".join(dict.fromkeys(refs)) + "."
    if disputed_ids:
        release_check = "" if grants else reopening or "xác nhận văn bản cho phép dùng lại đúng vạch sau lệnh đình chỉ"
        condition = dispute_resume(f"{subject}, {period}", disputed_ids, release_check)
    elif checks:
        steps = [reopening] if reopening else []
        if resume:
            steps.append("xác nhận " + " và ".join(resume))
        steps.extend(checks)
        condition = f"Sales chỉ được báo {subject}, {period} sau khi Catalog " + " và ".join(steps) + "."
        if not any(row["state"] == "superseded" for row, _ in repairs):
            condition += " Số báo khách phải khớp giá trị, đơn vị, revision và vị trí dòng kết luận trên phiếu hiện hành."
    elif reopening:
        if permit_need and resume:
            resume[0] = "xác nhận " + resume[0]
        condition = f"Sales chỉ được báo {subject}, {period} khi Catalog " + " và ".join([reopening, *resume]) + "."
    else:
        condition = f"Sales báo lại {subject}, {period} khi Catalog xác nhận " + " và ".join(resume) + "."
    if disputed_ids and checks:
        condition += " Trước khi báo số, Catalog cũng phải " + " và ".join(checks) + "."
    return gap("catalog_owner", " ".join(reasons), ticket, condition)


def measured_value(observation, metric, allow_notes=False):
    return re.fullmatch(r"khi ([^,;.!?]+), " + re.escape(metric) + r" (?:đến|tới|tại|ở) vạch ([\w -]+?) "
                        r"(?:được chốt |được báo )?là (\d+(?:[.,]\d+)?) (" + UNIT_RE + r")"
                        + (r"(?=$|[\s,.;:(])(?:.+)?" if allow_notes else ""), observation)


def short_signed_measurement(row, metric, excerpt):
    parts = scope_levels(row)
    if metric not in ("thể tích", "dung tích") or len(parts) != 3:
        return None
    name, variant, _ = parts
    return re.fullmatch(rf"ngày ({SHORT_DAY}), catalog ký xác nhận " + re.escape(metric)
                        + r" trực tiếp ở vạch ([\w -]+?), " + re.escape(name) + r" \(([^()]+)\), "
                        + re.escape(variant) + rf", đợt ({ID_TOKEN}), khi ([^,;.!?]+?) là (\d+(?:[.,]\d+)?) ({UNIT_RE})", excerpt)


def signed_observation(row, metric, *, allow_notes=False):
    name = " ".join(scope_levels(row)[:2])
    excerpt = norm(row["excerpt"]).rstrip(".")
    direct = short_signed_measurement(row, metric, excerpt)
    if direct and direct[3] == norm(row["sku"]):
        day, mark, _, batch, setup, amount, unit = direct.groups()
        observation = f"khi {setup}, {metric} đến vạch {mark} là {amount} {unit}"
        return "đã", long_day(day), batch, measured_value(observation, metric)
    issue = re.fullmatch(r"catalog (đã|chưa) đối soát và ký phát hành kết luận (" + DAY + r") cho "
                         + re.escape(name) + r", (?:đợt|lô) (" + ID_TOKEN + r")\. (.+)", excerpt)
    if issue:
        signed, day, lot, observation = issue.groups()
    else:
        issued = re.fullmatch(r"(" + DAY + r"), catalog ký phát hành dòng đo trực tiếp của " + re.escape(name)
                              + r", (?:đợt|lô) (" + ID_TOKEN + r")\. (.+)", excerpt)
        independent = re.fullmatch(r"đo và ký xác nhận (" + DAY + r") cho (?:đợt|lô) (" + ID_TOKEN
                                   + r"): (.+)\. phiếu kiểm độc lập, còn hiệu lực" + (r"(?:\. .+)?" if allow_notes else ""), excerpt)
        direct = re.fullmatch(r"(" + DAY + r"), catalog ký dòng (?:đo trực tiếp|kiểm độc lập): "
                              + re.escape(", ".join(scope_levels(row)[:2])) + r", đợt (" + ID_TOKEN + r"), (.+)", excerpt)
        if not (issued or independent or direct):
            return None
        day, lot, observation = (issued or independent or direct).groups()
        signed = "đã"
    return signed, day, lot, measured_value(observation, metric, allow_notes)


def dated_volume_field(row):
    field = norm(row["field"])
    if families(field) == {"volume"}:
        return True
    # A metric can name its subject, e.g. “dung tích bồn màu”. Only accept
    # the abbreviated noun if its words occur in order in the catalog name.
    head = re.fullmatch(r"(?:dung tích|thể tích|sức chứa) (.+)", field)
    scope = scope_levels(row)
    if not head or not scope or re.search(r"\b(?:và|hoặc|hay|không)\b|[,;/]", head[1]):
        return False
    product_words = iter(scope[0].split())
    return all(word in product_words for word in head[1].split())


def excluded_readings(records, selected, setup, mark, batch, metric):
    """Catalog-only provenance. Require the same product family, variant, field, setup, mark and lot."""
    references = []
    scope = scope_levels(selected)[:2] + [setup]
    for row in sorted(records, key=lambda r: r["source_id"]):
        reasons = []
        if row["sku"] != selected["sku"]:
            reasons.append(f"thuộc SKU {row['sku']}, khách hỏi {selected['sku']}")
        if row["state"] == "superseded":
            reasons.append("đã bị thay thế")
        if not reasons or scope_levels(row) != scope:
            continue
        field = norm(row["field"])
        if (metric and field != metric) or not dated_volume_field(row):
            continue
        observation = signed_observation(row, field)
        if not observation:
            continue
        signed, _, lot, reading = observation
        if signed == "đã" and lot == batch and reading and reading.group(1, 2) == (setup, mark):
            references.append((row, f"{source_reference(row)} ({', '.join(reasons)})"))
    return references


UNVERIFIED_VOLUME_VALUE = "chưa xác minh được số dương ở trường giá trị và dòng ký"


INVALID_VOLUME_FIELD_UNIT = "đơn vị ở cột số chưa xác nhận được dung tích"


def volume_operands(row, amount, symbol):
    """Return both operands in the catalog's base volume unit, keeping an unreadable value distinct from a mismatch."""
    unit = units(row["raw_unit"])
    raw = number(row["raw_value"])
    quote_unit = ALIASES[symbol]
    if SCALES[quote_unit][0] != "volume":
        return None, None, "đơn vị ở trường số hoặc trong kết luận không phải đơn vị dung tích"
    printed = number(amount)
    quote_ml = printed * SCALES[quote_unit][1] if printed is not None and printed > 0 else None
    if not unit or unit[1] or SCALES[unit[0]][0] != "volume":
        # Retain the signed operand for Catalog. An incompatible cell never supplies a volume.
        return None, quote_ml, INVALID_VOLUME_FIELD_UNIT
    field_ml = raw * SCALES[unit[0]][1] if raw is not None and raw > 0 else None
    if field_ml is None or quote_ml is None:
        return field_ml, quote_ml, UNVERIFIED_VOLUME_VALUE
    reason = "" if field_ml == quote_ml else "số trong trường giá trị và số trong kết luận không bằng nhau sau quy đổi"
    return field_ml, quote_ml, reason


def documented_volume(row, amount, symbol):
    value, _, reason = volume_operands(row, amount, symbol)
    return (None if reason else value), reason


PENDING_RECORD_REVIEW = re.compile(r"(?:đang chờ|chờ|cần) (?:tổ trưởng )?rà soát (?:biên bản|hồ sơ)")
REVIEW_SCOPE = re.compile(r"việc rà soát này chỉ áp dụng cho phiếu ([\w-]+)\s*(\?)?", re.I)
DOCUMENT_CODE = re.compile(r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*", re.ASCII)


def review_targets(label, sources):
    key = norm(label)
    return [src for src in sources if key in
            (norm(src["source_id"]), re.sub(r"^(?:phiếu|sổ) ", "", norm(src["document"])))]


def distinct_document_code(label):
    return bool(DOCUMENT_CODE.fullmatch(label) and usable_reference(label) and norm(label) != "kia")


def pending_review(notes, own, bases):
    if not notes or not PENDING_RECORD_REVIEW.fullmatch(norm(notes[0])):
        return None
    if len(notes) == 1:
        return own, notes[0]
    scope = REVIEW_SCOPE.fullmatch(notes[1]) if len(notes) == 2 else None
    if scope and scope[2]:
        label = scope[1]
        if norm(label) in {"này", norm(own)}:
            return own, ". ".join(notes)
        if distinct_document_code(label) and not review_targets(label, bases):
            return label, ". ".join(notes)
    return None


def mixed_note_requirements(row, reading, readings, bases, *, unbound_reviews=None):
    """Keep signed-line location requests separate from orders restricting a source."""
    excerpt = " ".join(unicodedata.normalize("NFC", row["excerpt"]).split())
    observation = re.search(re.escape(reading.string[:reading.end(4)]), excerpt, re.I)
    if not observation:
        return [], False, [], [excerpt], False
    eligible = {norm(r["source_id"]): r for _, r, _, _ in readings}
    targets = {}
    directed = []
    locate_line = False
    other_notes = []
    detached_review = False
    clauses = re.split(r"[.;!]|(?<=\?)|,\s*(?=(?:cần|chờ|đang chờ|ngừng|tạm dừng|đình chỉ|việc rà soát này)\b)",
                       excerpt[observation.end():], flags=re.I)
    for index, clause in enumerate(clauses):
        clause = clause.strip(" ,:")
        wording = norm(clause)
        if not wording or wording == "phiếu kiểm độc lập, còn hiệu lực":
            continue
        # A scope attestation applies only to the immediately preceding review.
        # A question never narrows the review. Match the signed and authority
        # documents before treating a named third paper as independent.
        scope = REVIEW_SCOPE.fullmatch(clause)
        if scope and not scope[2] and index and other_notes and other_notes[-1] == clauses[index - 1].strip(" ,:"):
            if PENDING_RECORD_REVIEW.fullmatch(norm(other_notes[-1])):
                target = scope[1]
                affected = [] if norm(target) == "này" else review_targets(target, bases)
                if affected:
                    other_notes.pop()
                    directed.extend(("xác nhận đã rà soát trước khi dùng", src) for src in affected)
                    continue
                if norm(target) in {"này", norm(row["source_id"])} or distinct_document_code(target):
                    if (unbound_reviews is not None and distinct_document_code(target)
                            and norm(target) not in {"này", norm(row["source_id"])}):
                        # A named paper absent today may be the permit supplied on follow-up.
                        unbound_reviews.append((target, source_reference(row)))
                    other_notes.pop()
                    detached_review = True
                    continue
        if re.fullmatch(r"(?:tên|mã) biểu mẫu (?:nhắc đến|ghi|là) [\w-]+", wording):
            continue
        locator = re.fullmatch(r"(không cần|đang chờ|chờ|cần) (?:xác minh|kiểm tra|đối chiếu) vị trí "
                               r"(?:của )?dòng (?:đã )?ký(?: trên phiếu này)?", wording)
        if locator:
            if locator[1] != "không cần":
                locate_line = True
            continue
        # Only a complete, unqualified physical inspection is separate from the
        # measurement. A condition such as “trước khi dùng số …” must stay open.
        if re.fullmatch(r"(?:đang chờ|chờ|cần) (?:tổ trưởng )?(?:xác minh|kiểm tra|đối chiếu) "
                        r"(?:lớp phủ|vị trí (?:tem|nhãn)(?: (?:ở|trên) mặt (?:trước|sau|trên|dưới))?)", wording):
            continue
        check = re.fullmatch(r"(?:chờ|cần|phải) (?:kiểm tra|xác minh|đối chiếu) "
                             r"(?:(vị trí (?:của )?dòng (?:đã )?ký) trên phiếu|"
                             r"(lớp phủ) trước khi (?:sử dụng|dùng) (?:số|phiếu|kết luận)) ([\w-]+)", wording)
        if check and check[3] in eligible:
            instruction = "xác minh vị trí dòng ký trên" if check[1] else "xác nhận lớp phủ trước khi dùng số trên"
            directed.append((instruction, eligible[check[3]]))
            continue
        if not re.search(r"\b(?:ngừng|đình chỉ|tạm dừng|chưa được|xác minh|kiểm tra)\b", wording):
            other_notes.append(clause)
            continue
        explicit = re.fullmatch(r"(?i:(?:ngừng|tạm dừng|đình chỉ) (?:dùng|sử dụng) (?:kết luận|phiếu)) "
                                r"([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*)(?i: (?:cho )?(?:tới|đến) khi "
                                r"(?:có xác minh|được xác minh))", clause)
        if explicit:
            name = norm(explicit[1])
            targets[name] = eligible[name]["source_id"] if name in eligible else explicit[1]
        else:
            verify = re.fullmatch(r"(?:cần|phải) (?:xác minh|kiểm tra) trước khi (?:dùng|sử dụng) "
                                  r"(?:số|kết luận|phiếu) ([\w-]+)", wording)
            if verify and verify[1] in eligible:
                targets[verify[1]] = eligible[verify[1]]["source_id"]
            else:
                other_notes.append(clause)
    return list(targets.values()), locate_line, directed, other_notes, detached_review


def unresolved_review_scope(notes):
    """An unidentified referent or a restriction separated from its antecedent needs an owner."""
    if len(notes) < 2 or not PENDING_RECORD_REVIEW.fullmatch(norm(notes[0])):
        return ""
    scope = REVIEW_SCOPE.fullmatch(notes[-1])
    if not scope or scope[2]:
        return ""
    if len(notes) == 2:
        return f"xác định “phiếu {scope[1]}” là chứng từ nào"
    checks = " và ".join(f"“{clause}”" for clause in notes[:-1])
    return (f"xác định giới hạn “chỉ áp dụng cho phiếu {scope[1]}” bổ nghĩa cho việc nào trong {checks}, "
            "rồi xác định phạm vi của việc còn lại")


DAY_PERMISSION_CHECK = "; kiểm quyền dùng số còn hiệu lực cho ngày khách hỏi"


def mixed_reading_issue(row, reading, notes, readings, mark, dispute_lines, excluded, permission_basis, bases,
                        grant_reviews, customer_review, *, defer_day_check=False):
    """Resolve a mixed paper only against independent signed readings of this scope."""
    amount, symbol = reading.group(3, 4)
    written_unit = {"ml": "mL", "l": "L"}.get(symbol, symbol)
    quote = f"{amount.replace('.', ',')} {written_unit}"
    ref = source_reference(row)
    cell = row["raw_value"]
    if number(cell) is None:
        content = f"ghi “{cell}”" if cell.strip() else "trống"
        unit = row["raw_unit"].strip()
        unit_note = f"ghi {unit}" if unit else "trống"
        field_evidence = f"ô giá trị {content}, cột đơn vị {unit_note} [{ref}]"
    else:
        field_evidence = f"trường giá trị {documented_value(row)}"
    both = f"dung tích và khối lượng được ghi chung bằng một giá trị ({written_unit}) nên chưa thể báo dung tích"
    missing = [name for key, name in (("revision", "revision"), ("locator", "vị trí dòng"))
               if not usable_reference(row[key])]
    field_ml, quote_ml, discrepancy = volume_operands(row, amount, symbol)
    value = None if discrepancy else field_ml
    independent = "; ".join(documented_value(r) for _, r, _, _ in readings)
    values = {v for v, _, _, _ in readings}
    # Customer copy names the kind of discrepancy. Only the Catalog task contains disputed operands.
    differences = []
    if field_ml is not None and quote_ml is not None and field_ml != quote_ml:
        differences.append("trường số khác dòng ký của chính phiếu này")
    if quote_ml is not None and values and quote_ml not in values:
        sources = ", ".join(r["source_id"] for _, r, _, _ in readings)
        differences.append(f"dòng ký của phiếu này và phiếu đo {sources} cho số khác nhau dù cùng phạm vi")
    reasons = differences.copy()
    if discrepancy == UNVERIFIED_VOLUME_VALUE:
        if quote_ml is not None:
            status = "ô số ghi “đang tra”, " if norm(row["raw_value"]) == "đang tra" else ""
            reasons.append(status + "chưa xác minh được giá trị ở ô số dù dòng ký đã ghi số đo")
        elif field_ml is not None:
            reasons.append("ô số đã có giá trị nhưng dòng ký chưa xác nhận được số đo hợp lệ")
        else:
            reasons.append("chưa xác minh được giá trị ở ô số và dòng ký")
    if missing:
        reasons.append("thiếu " + " và ".join(missing) + " để kiểm đúng dòng nguồn")
    if not readings and reasons:
        reasons.append("phiếu ghi chung dung tích và khối lượng, còn thiếu dòng ký riêng cho dung tích")
    exact = notes is None
    if not exact:
        references, locate_line, directed, other_notes, detached = notes
        for _, source in directed:
            if source["source_id"] in grant_reviews:
                grant_reviews[source["source_id"]] = "required"
        pending = pending_review(other_notes, row["source_id"], bases)
        if not references and not directed and not other_notes:
            # The signed reading has its own evidence and date-specific grant.
            # A locator request on the mixed form cannot suspend that reading.
            ancillary_gap = detached and missing in (["vị trí dòng"], ["revision"])
            if not discrepancy and (not missing or ancillary_gap) and values == {value}:
                return None
            if not locate_line:
                if not readings and not reasons:
                    excluded_work = ("loại " + "; ".join(excluded.values()) + "; " if detached and excluded else "")
                    return ("phiếu ghi chung dung tích và khối lượng, còn thiếu dòng ký riêng cho dung tích",
                            excluded_work + f"lấy dòng ký riêng cho dung tích đúng vạch {mark}, cấu hình và đợt; "
                            "ghi giá trị, đơn vị, revision và vị trí nguồn được dùng", "")
                # Still adjudicate any discrepancy or missing source reference.
                exact = True
    if dispute_lines is not None and exact and value in values and not missing:
        matches = ", ".join(r["source_id"] for v, r, _, _ in readings if v == value)
        dispute_lines.append(f"dòng gộp {documented_value(row)} trùng {matches} sau quy đổi "
                             "nhưng không xác nhận riêng dung tích")
        return both, "", ""
    if dispute_lines is not None:
        dispute_lines.append(f"{field_evidence}, dòng ký ghi {quote}")
    reconcile = (f"đối chiếu {field_evidence} và trích đoạn ký ghi {quote}"
                 + (f" với {independent}" if independent else "")
                 + "; xác minh dòng nào đo riêng dung tích, phân xử mọi sai khác và chốt giá trị, đơn vị, "
                   "revision và vị trí nguồn đã ký được dùng trước khi báo")
    if not exact:
        promise = ""
        if references:
            available = {r["source_id"]: r for _, r, _, _ in readings}
            named_missing = [name for name in references if name not in available]
            target = ", ".join(references)
            why = f"có chỉ thị yêu cầu xác minh trước khi dùng kết luận {target}"
            check = "đối soát chênh lệch và " if differences else ""
            promise = (f"Tôi chỉ báo số sau khi Catalog {check}xác nhận {target} được dùng lại hoặc có phiếu thay thế "
                       "đã ký đúng phạm vi và đủ quyền dùng số cho ngày anh/chị hỏi.")
            against = f" với {independent}" if independent and dispute_lines is None and not named_missing else ""
            task = (f"đối chiếu chỉ thị trên {ref}{against}; xác nhận bằng văn bản rằng {target} "
                    "được dùng lại sau xác minh hoặc xác nhận phiếu đo thay thế đã ký, hiện hành, "
                    "đúng vạch, cấu hình và đợt; ghi giá trị, đơn vị, revision và vị trí của nguồn được chọn")
            if named_missing:
                why = (f"chỉ thị ngừng dùng kết luận {target} cho đến khi xác minh; "
                       f"hồ sơ còn thiếu dòng đo riêng hợp lệ của {', '.join(named_missing)}")
                task = (f"kiểm chỉ thị trên {ref} về {target}; chọn dòng ký riêng cho dung tích đúng vạch, cấu hình và đợt. "
                        f"Nếu dùng {target}, lấy dòng đã ký và xác nhận bằng văn bản rằng {target} được dùng lại; "
                        "nếu dùng nguồn thay thế, xác nhận dòng thay thế đã ký, hiện hành, đúng phạm vi. "
                        "Ghi giá trị, đơn vị, revision và vị trí của nguồn được chọn")
                if len(references) == 1 and target in excluded:
                    task = f"loại dòng {excluded[target]}; " + task
            if len(references) > 1:
                choices = []
                for name in references:
                    line = available.get(name)
                    step = (f"dùng dòng đã ký tại {source_reference(line)}" if line else
                            "lấy dòng ký riêng cho dung tích đúng vạch, cấu hình và đợt")
                    if not line and name in excluded:
                        step = f"loại dòng {excluded[name]}; " + step
                    choices.append(f"Nếu chọn {name}, {step} và lấy xác nhận bằng văn bản cho phép dùng lại {name}.")
                task = (f"kiểm chỉ thị trên {ref}. " + " ".join(choices)
                        + " Nếu chọn nguồn thay thế, kiểm dòng đo riêng đã ký, hiện hành, đúng phạm vi. "
                          "Ghi giá trị, đơn vị, revision và vị trí của nguồn được chọn")
                promise = ("Tôi chỉ báo số sau khi Catalog xác minh kết luận được chọn đã được phép dùng lại "
                           "hoặc có nguồn thay thế đã ký đúng phạm vi, cùng quyền dùng số cho ngày anh/chị hỏi.")
        elif (pending and len(readings) == 1 and not (directed or missing or locate_line or discrepancy)
              and values == {value} and permission_basis is not None):
            limited_to, note = pending
            signed = readings[0][1]
            sid = signed["source_id"]
            question = f"chỉ áp dụng cho {limited_to} hay còn ràng buộc {sid}"
            why = f"chưa rõ việc rà soát {question}"
            quote_from = (f"báo ngay theo dòng ký {sid} và {permission_basis}" if permission_basis else
                          f"chỉ báo theo dòng ký {sid} sau khi có quyền dùng số cho ngày khách hỏi")
            wait_for = f"chờ Catalog xác nhận đã rà soát và được dùng lại {sid}"
            if not permission_basis:
                wait_for += " cùng quyền dùng số cho ngày khách hỏi"
            task = (f"xác nhận ghi chú “{note}” tại {ref} {question}. "
                    f"Dòng đo riêng đã ký tại {source_reference(signed)}. Nếu chỉ áp dụng cho {limited_to}, "
                    f"Sales {quote_from}; nếu còn ràng buộc {sid}, Sales {wait_for}")
            promise = (f"Sau khi Catalog làm rõ phạm vi, nếu chỉ áp dụng cho {limited_to}, tôi {quote_from}. "
                       f"Nếu ghi chú còn ràng buộc {sid}, tôi {wait_for}.")
            return why, task, promise
        elif (len(readings) == 1 and not (directed or missing or locate_line or discrepancy)
              and values == {value} and permission_basis is not None and (question := unresolved_review_scope(other_notes))):
            signed = readings[0][1]
            sid = signed["source_id"]
            permits = ", ".join(grant_reviews) or "văn bản mở lại"
            branches = (f"Nếu cả dòng đo {sid} và quyền {permits} đều nằm ngoài phạm vi rà soát, "
                        + (f"Sales báo theo {sid} và {permission_basis}. " if permission_basis else
                           f"Sales chỉ báo theo {sid} sau khi có quyền dùng số cho ngày hỏi. ")
                        + f"Nếu ghi chú ràng buộc {sid}, {permits} hoặc cả hai, chỉ chờ xác nhận rà soát "
                          "trên từng chứng từ bị ràng buộc trước khi báo số"
                        + ("." if permission_basis else " và phải có quyền còn hiệu lực cho ngày hỏi."))
            why = f"cần {question}; chưa rõ ghi chú ràng buộc {sid} hay {permits}"
            task = f"{question} trên {ref}; đối chiếu dòng ký {source_reference(signed)} và quyền {permits}. {branches}"
            if len(other_notes) > 2:
                customer_review.update(source=row["source_id"], question=question, signed=sid)
            for name in grant_reviews:
                if not grant_reviews[name]:
                    grant_reviews[name] = "possible"
            return why, task.rstrip("."), f"Catalog sẽ {question}. {branches}"
        elif directed and not other_notes:
            why = task = ""
        else:
            why = "có ghi chú chưa xác minh ảnh hưởng đến việc dùng số đo"
            task = (f"làm rõ phạm vi và hiệu lực của ghi chú trên {ref}; xác nhận phiếu đo đã ký được dùng "
                    f"cho vạch {mark}, ghi giá trị, đơn vị, revision và vị trí nguồn")
        if locate_line:
            location = f"cần xác minh vị trí dòng ký trên {row['source_id']} vì dòng này ghi chung dung tích và khối lượng"
            if readings:
                ids = ", ".join(r["source_id"] for _, r, _, _ in readings)
                basis = f"đã có dòng ký riêng cho dung tích trên {ids}, cần kiểm nguồn được phép dùng"
                separate = ("đối chiếu các dòng đo riêng trong lần phân xử dưới đây" if dispute_lines is not None else
                            f"đối chiếu dòng ký riêng cho dung tích đã có tại {independent}")
            else:
                basis = "còn thiếu dòng ký riêng cho dung tích dù tìm được vị trí dòng gộp"
                separate = f"lấy dòng ký riêng cho dung tích đúng vạch {mark}, cấu hình và đợt"
            locator_step = f"xác minh vị trí dòng ký ghi gộp trên {ref}"
            if references:
                why += f". Catalog còn {location}; {basis}"
                if named_missing or discrepancy or missing or values != {value}:
                    task += f". Catalog cũng phải {locator_step}"
            else:
                why = f"{location}; {basis}"
                task = f"{locator_step}; {separate}, ghi giá trị, đơn vị, revision và vị trí nguồn được dùng"
            if other_notes:
                why += " và còn ghi chú khác cần làm rõ"
                quoted = "; ".join(f"“{clause}”" for clause in other_notes)
                task += f"; đối chiếu ghi chú khác trên {row['source_id']} ({quoted}) trước khi dùng số"
        if directed:
            detail = " và ".join(f"{step} phiếu {src['source_id']}" for step, src in directed)
            work = " và ".join(f"{step} {source_reference(src)}" for step, src in directed)
            why = (why + ". Catalog còn cần " if why else "cần ") + detail
            task = (task + "; " if task else "") + f"theo chỉ dẫn trên {ref}, {work} trước khi báo"
        if missing:
            task += " sau khi bổ sung " + " và ".join(missing) + " của " + row["source_id"]
        if dispute_lines is None and (discrepancy or (values and values != {value})):
            if locate_line and readings and not (references or directed or other_notes):
                # Check the locator and raw cell first; select and seal a source just once.
                prerequisites = (f"bổ sung {' và '.join(missing)} của {ref}; " if missing else "")
                resolve = "phân xử chênh lệch" if differences else "xác minh ô giá trị và đơn vị"
                task = (f"{prerequisites}{locator_step}; đối chiếu {field_evidence} và dòng ký ghi {quote} "
                        f"với dòng đo riêng đã ký {independent}; {resolve}, rồi chốt giá trị, đơn vị, "
                        "revision và vị trí của một dòng đo riêng đã ký đúng phạm vi")
            else:
                task = reconcile + "; " + task
        if reasons:
            why += ". Phiếu " + row["source_id"] + " còn cần đối chiếu vì " + " và ".join(reasons)
        return why, task if defer_day_check else task + DAY_PERMISSION_CHECK, promise
    if not readings:
        task = (f"đối chiếu {ref}, xác minh giá trị nào thuộc dung tích và lấy dòng đo đã ký "
                f"ghi riêng giá trị, đơn vị, revision và vị trí cho vạch {mark}")
        if reasons:
            task = (f"đối chiếu {field_evidence} với dòng ký ghi {quote}, "
                    + ("bổ sung " + " và ".join(missing) + ", " if missing else "") + "rồi " + task)
        return (", đồng thời ".join(reasons) if reasons else both), task, ""
    locate = " và ".join(missing)
    if not discrepancy and values == {value}:
        if not missing:
            return None
        revision = f"bản {row['revision']} " if usable_reference(row["revision"]) else ""
        return (f"{revision}thiếu {locate} để kiểm dòng ghi chung hai đại lượng",
                f"bổ sung {locate} của {ref}; đối chiếu dòng đó ({quote}) với {independent}. "
                "Nếu cùng phạm vi, tương đương về dung tích, không có chỉ thị hạn chế và quyền còn hiệu lực, "
                "dùng số trên phiếu đo riêng đã ký; nếu còn khác biệt, chốt giá trị, đơn vị, revision và vị trí nguồn trước khi báo", "")
    why = ", đồng thời ".join(reasons) if reasons else both
    if dispute_lines is not None:
        return why, (f"bổ sung {locate} của {ref}" if missing else ""), ""
    return why, (f"bổ sung {locate} của {ref}, rồi " if missing else "") + reconcile, ""


def incomplete_line_followup(observation, mixed, mixed_value, permission, customer_review=None,
                             release_after_review=None, permission_placement="reading"):
    """Keep the field and signed excerpt distinct until their values and citation are verified."""
    value, signed, amount, unit = observation
    sid = signed["source_id"]
    ref = source_reference(signed)
    absent_revision = not usable_reference(signed["revision"])
    absent_locator = not usable_reference(signed["locator"])
    if absent_revision and absent_locator:
        missing = "revision và vị trí"
        why = f"Phiếu {sid} có dòng đo riêng đã ký; cần xác minh cả revision và vị trí của chính dòng này"
        step = f"tra revision và vị trí của dòng đo riêng đã ký trên {sid} · {signed['document']} rồi đối chiếu chính dòng đó"
    elif absent_locator:
        missing = "vị trí"
        why = f"Trên phiếu {sid} bản {signed['revision']}, dòng đo riêng đã ký; chỉ thiếu vị trí của dòng đó"
        step = f"bổ sung và đối chiếu vị trí dòng đo riêng đã ký trên {ref}"
    elif absent_revision:
        missing = "revision"
        why = f"Trên phiếu {sid} đã có dòng đo riêng đã ký tại {signed['locator']}; chỉ thiếu revision của phiếu"
        step = f"xác minh revision và đối chiếu đúng dòng đo riêng đã ký tại {ref}"
    else:
        missing = ""
        why = f"Phiếu {sid} có dòng đo riêng đã ký"
        step = f"kiểm đúng dòng đo riêng đã ký tại {ref}"

    scale = SCALES["ml"][1]
    field_value, _, discrepancy = volume_operands(signed, amount, unit)
    if field_value is None:
        cell = "ô số đang tra" if norm(signed["raw_value"]) == "đang tra" else "ô số chưa xác minh được"
        citation = f"tra {missing} và " if missing else ""
        why = (f"Trên phiếu {sid}, {cell} nhưng đã có dòng đo riêng đã ký. "
               f"Catalog cần {citation}xác thực chính dòng đó")
        signed_unit = "mL" if ALIASES[unit] == "ml" else "L"
        task = (f"{step}; xác thực dòng đã ký ghi {amount} {signed_unit} và đối chiếu với tình trạng {cell} "
                f"trên {sid}")
        if discrepancy == INVALID_VOLUME_FIELD_UNIT:
            field_unit = units(signed["raw_unit"])
            column = (f"cột đơn vị ghi {signed['raw_unit']}" if field_unit else
                      "cột đơn vị chưa rõ")
            pending = "ô số đang tra, " if norm(signed["raw_value"]) == "đang tra" else ""
            why = (f"Trên phiếu {sid}, {pending}{column}, còn dòng đã ký ghi dung tích bằng {signed_unit}. "
                   f"Catalog cần {citation}đối chiếu đơn vị để xác thực dòng dung tích hiện hành")
            task = (f"{step}; đối chiếu {column} với dòng đã ký ghi {amount} {signed_unit}"
                    + (f" trong khi {cell}" if pending else "")
                    + "; xác minh đúng đơn vị của dòng dung tích hiện hành")
        if mixed is not None and mixed_value != value:
            why += f"; phiếu gộp {mixed['source_id']} cũng cho kết quả khác"
            task += f"; đối soát trong cùng lần với dòng gộp {documented_value(mixed)}"
        if customer_review is not None and not permission and missing and discrepancy == UNVERIFIED_VOLUME_VALUE:
            release_work = f"tra {missing} và xác thực dòng đã ký trên {sid}"
            if mixed is not None and mixed_value != value:
                release_work += (f", đối soát chênh lệch với phiếu gộp {mixed['source_id']}, "
                                 "chốt số đo theo một dòng dung tích riêng đã ký")
            customer_review["pending_signed_line"] = release_work
        after = f"quyền {permission}" if permission else "quyền dùng số còn hiệu lực cho ngày hỏi"
        if release_after_review is not None:
            # A review of this named paper must precede its release, outside the alternative.
            finish = f" để báo theo {sid} cùng {after}"
            if permission_placement == "shared":
                finish = f", rồi kiểm {after} một lần trước khi báo"
            elif permission_placement == "grant":
                finish = f" của dòng {sid} được chọn"
            release_after_review.append(
                f"chỉ sau khi hoàn tất các bước trên mới chốt giá trị, đơn vị, revision và vị trí{finish}. "
                f"Chỉ khi không dùng được dòng trên {sid}, xác thực nguồn đo riêng thay thế đã ký, "
                "hiện hành, đúng phạm vi và đủ quyền dùng số cho ngày hỏi")
            return why, f"xét hai nhánh. Để dùng {sid}, {task}", ""
        task += (f"; chốt giá trị, đơn vị, revision và vị trí của nguồn hiện hành cùng {after}. "
                 f"Chỉ khi không xác thực được dòng trên {sid}, tìm nguồn đo riêng thay thế đã ký đúng phạm vi")
        return why, task, ""
    if field_value != value:
        why = (f"Trên phiếu {sid}, ô số và dòng ký của chính phiếu chưa thống nhất về dung tích"
               + (f"; cần tra {missing} của dòng đã ký" if missing else ""))
        field_text = f"{signed['raw_value']} {signed['raw_unit']}"
        if units(signed["raw_unit"])[0] != "ml":
            field_text += f" ({fmt(field_value / scale)} mL)"
        quote_text = f"{amount} mL" if unit == "ml" else f"{amount} L ({fmt(value / scale)} mL)"
        task = (f"{step}; đối soát ô số {field_text} với dòng ký {quote_text} trên cùng phiếu {sid}, "
                f"chênh {fmt(abs(field_value - value) / scale)} mL")
        if mixed is not None:
            task += f"; kiểm dòng gộp {documented_value(mixed)} như căn cứ đối chiếu"
        if not missing:
            task += "; lấy bản đính chính đã ký xác nhận kết quả đối soát"
        task += "; chốt một lần giá trị, đơn vị, revision và vị trí của dòng đo riêng đã ký, hiện hành được dùng"
        clearance = f"theo quyền {permission}" if permission else "khi đủ quyền dùng số cho ngày hỏi"
        promise = f"Tôi sẽ báo {clearance} sau khi Catalog xác nhận giá trị trên dòng đo đã đối soát."
        if mixed is not None and mixed_value not in (value, field_value):
            notice = f"Phiếu gộp {mixed['source_id']} cũng ghi một giá trị khác và sẽ được kiểm trong cùng lần đối soát."
            promise = f"{notice} {promise}"
        return why, task, promise

    if mixed is None or value == mixed_value:
        if not permission and customer_review is not None:
            citation = missing + " của dòng đã ký trên " + sid
            if not absent_locator:
                citation += " tại " + signed["locator"]
            customer_review["citation"] = citation
            customer_review["has_signed_locator"] = not absent_locator
        after = (f"báo theo {sid} và {permission}" if permission else
                 f"chỉ báo theo {sid} sau khi có quyền dùng số cho ngày hỏi")
        task = f"{step}; nếu {missing} khớp dòng đã ký thì Sales {after}"
        if absent_revision and absent_locator:
            task += (f". Chỉ khi không xác thực được dòng {sid}, tìm nguồn đo riêng thay thế đã ký, "
                     "hiện hành và đủ quyền báo số cho ngày hỏi")
        return (why, task,
                f"Khi Catalog đối chiếu đúng {missing} dòng đã ký trên {sid}, tôi {after}.")

    other = mixed["source_id"]
    why = (f"Dòng đo riêng đã ký trên {sid} còn thiếu {missing}. Dòng đó và dòng ghi gộp "
           f"trên {other} chưa thống nhất về dung tích")
    task = (f"{step}; đối soát {fmt(value / scale)} mL trên {ref} với "
            f"{documented_value(mixed)} ({fmt(mixed_value / scale)} mL), chênh "
            f"{fmt(abs(value - mixed_value) / scale)} mL; chốt một lần giá trị, đơn vị, revision và "
            "vị trí nguồn của dòng đo riêng đã ký đúng phạm vi được dùng để báo")
    after = (f"theo quyền {permission}" if permission else "khi có quyền dùng số còn hiệu lực cho ngày hỏi")
    return why, task, f"Sau khi Catalog tra {missing} của {sid} và phân xử hai phiếu, tôi sẽ báo số đã xác nhận {after}."


def mass_line_cell_check(row, amount, symbol, mixed_readings):
    """Give Catalog the two volume operands. The signed mass explains why this row cannot release a volume."""
    unit = units(row["raw_unit"])
    value = number(row["raw_value"])
    if value is None or not unit or unit[1] or SCALES[unit[0]][0] != "volume":
        return ""
    cell = f"{row['raw_value']} {row['raw_unit']}"
    task = (f"Nếu chọn {row['source_id']}, đối chiếu ô số {cell} với dòng ký {amount} {symbol} "
            f"trên {source_reference(row)}")
    if value == 0:
        task = (f"Nếu chọn {row['source_id']}, xác minh ô {cell} trên {source_reference(row)} "
                "là số đo thực hay ký hiệu bỏ trống")
        peers = []
        for mixed, reading, _ in mixed_readings:
            volume, _ = documented_volume(mixed, *reading.group(3, 4))
            if volume is not None and all(usable_reference(mixed[k]) for k in ("revision", "locator")):
                peers.append(documented_value(mixed))
        if peers:
            task += "; chỉ khi ô này được xác nhận là số đo mới so với dòng gộp " + " và ".join(peers)
        return task + ". Chốt theo dòng dung tích riêng đã ký."
    cell_volume = value * SCALES[unit[0]][1]
    ml_scale = SCALES["ml"][1]
    comparisons = []
    for mixed, reading, _ in mixed_readings:
        if not all(usable_reference(mixed[k]) for k in ("revision", "locator")):
            continue
        mixed_volume, error = documented_volume(mixed, *reading.group(3, 4))
        if error or mixed_volume == cell_volume:
            continue
        volume_ml = fmt(mixed_volume / ml_scale).replace(".", ",")
        delta_ml = fmt(abs(mixed_volume - cell_volume) / ml_scale).replace(".", ",")
        comparisons.append(f"dòng gộp {documented_value(mixed)} ({volume_ml} mL, lệch {delta_ml} mL so với ô số)")
    if comparisons:
        return (task + f", đồng thời so ô {cell} với " + " và ".join(comparisons)
                + ", rồi phân xử chênh lệch và chốt một dòng dung tích đã ký, đủ đơn vị, revision và vị trí trước khi báo.")
    return task + " trước khi xác nhận dòng dung tích đã ký."


def optional_mixed_check(row, reading, mass_lines):
    """Describe defects of a corroborating volume entry only on the route that uses it."""
    amount, symbol = reading.group(3, 4)
    field_value, signed_value, _ = volume_operands(row, amount, symbol)
    if field_value is None or signed_value is None:
        return ""
    missing = [name for key, name in (("revision", "revision"), ("locator", "vị trí dòng"))
               if not usable_reference(row[key])]
    checks = ["tra " + " và ".join(missing)] if missing else []
    if field_value != signed_value:
        delta = fmt(abs(field_value - signed_value) / SCALES["ml"][1]).replace(".", ",")
        quote = amount.replace(".", ",") + (" mL" if ALIASES[symbol] == "ml" else " L")
        checks.append(f"phân xử ô {row['raw_value']} {row['raw_unit']} với dòng ký {quote}, lệch {delta} mL")
    if not checks:
        return ""
    ids = ", ".join(r["source_id"] for r, _, _ in mass_lines)
    return (f"Nếu dùng {row['source_id']} để đối soát {ids}, " + " và ".join(checks)
            + f" trên {source_reference(row)} trước khi so với ô của {ids}. Chỉ chốt theo dòng đo riêng đã ký.")


def permit_routes(permits, trace_repairs, reviews, *, pending_scope=False):
    """Offer one verifiable path per permit. All instructions on the selected path apply."""
    routes = []
    for name, row in sorted(permits.items()):
        steps = []
        if name in trace_repairs:
            steps.append(f"bổ sung và xác thực {trace_repairs[name]}")
        if name in reviews:
            origins = " và ".join(dict.fromkeys(reviews[name]))
            steps.append(f"rà soát {name} theo {origins} trước khi dùng, kể cả khi đổi nguồn đo")
        if steps:
            routes.append(f"dùng {source_reference(row)} sau khi " + " và ".join(steps))
        else:
            routes.append(f"dùng {source_reference(row)}" + ("" if pending_scope else " đã đủ quyền"))
        if pending_scope and name not in reviews:
            routes[-1] += f" (chỉ rà soát {name} nếu chính quyền này thuộc phạm vi đã xác nhận)"
    return " hoặc ".join(routes)


def signed_basis_review(signed, mixed_notes, permits, trace_repairs, permission, clearance, display_day):
    """Resolve the note's scope before asking for work on a reading or a permit."""
    sid = signed["source_id"]
    grants = [name for name in permits if name not in trace_repairs]
    permit = ", ".join(grants)
    checks, reasons = [], []
    ambiguous = False
    stop_refs = []
    grant_checks = {}
    scope_checks = []
    for source, _, notes in mixed_notes:
        if notes is None or notes == ([], False, [], [], True):
            continue
        stops, locate, directed, other, _ = notes
        if locate or any(name != sid for name in stops):
            return None
        origin = source["source_id"]
        ref = source_reference(source)
        if stops:
            stop_refs.append(ref)
            reasons.append(f"{origin} yêu cầu ngừng dùng {sid} cho đến khi có xác minh")
            checks.append(f"nếu chọn {sid}, đối chiếu lệnh trên {ref} và xác nhận bằng văn bản {sid} được dùng lại. "
                          "Có thể chọn dòng dung tích độc lập khác hiện hành đã ký, đủ giá trị, đơn vị, revision, "
                          "vị trí và đúng phạm vi")
        for step, doc in directed:
            name = doc["source_id"]
            if step != "xác nhận đã rà soát trước khi dùng" or name not in permits:
                return None
            grant_checks.setdefault(name, []).append(ref)
            reasons.append(f"{origin} yêu cầu rà soát quyền {name} trước khi báo")
            checks.append(f"xác nhận đã rà soát {source_reference(doc)} theo {ref} và quyền còn hiệu lực cho ngày hỏi, "
                          f"kể cả khi đổi nguồn đo mà vẫn dùng {name}")
        if other:
            scope = REVIEW_SCOPE.fullmatch(other[-1])
            named_question = (len(other) == 2 and PENDING_RECORD_REVIEW.fullmatch(norm(other[0]))
                              and scope and scope[2])
            if not named_question and not (len(other) == 1 and not (stops or directed)):
                return None
            ambiguous = True
            note = f"“{scope[1]}?”" if named_question else "phạm vi điều khoản"
            reasons.append(f"ghi chú {note} trên {origin} chưa xác định rõ chứng từ phải rà soát")
            scope_checks.append(f"làm rõ {note} trên {ref}")
            checks.append(f"làm rõ {note} trên {ref} trước khi giao rà soát. Nếu cả dòng đo {sid} và quyền {permit} "
                          f"đều ngoài phạm vi, báo ngay theo {sid} và {permission}")
        if not (stops or directed or other):
            return None
    if ambiguous and stop_refs:
        scope_task = " và ".join(scope_checks)
        known_stop = " và ".join(dict.fromkeys(stop_refs))
        measurement = (f"chỉ dùng lại {sid} khi có văn bản xác nhận được dùng lại sau lệnh trên {known_stop}, "
                       "hoặc chọn dòng dung tích độc lập đã ký đúng vạch, cấu hình và đợt, đủ giá trị, "
                       "đơn vị, revision và vị trí")
        routes = permit_routes(permits, trace_repairs, grant_checks, pending_scope=True)
        task = (f"{scope_task} để xác định quyền nào phải rà soát. Với dòng {source_reference(signed)}, "
                f"{measurement}. Chọn một quyền {clearance}: {routes}. "
                "Chỉ báo khi cả dòng đo và quyền đã chọn đều đủ căn cứ")
        why = ". ".join(reason[0].upper() + reason[1:] for reason in reasons)
        promise = (f"Tôi sẽ báo dung tích cho {display_day} sau khi Catalog làm rõ phạm vi ghi chú, "
                   f"xác nhận một quyền còn hiệu lực và có văn bản cho dùng lại {sid} "
                   "hoặc có dòng dung tích độc lập đã ký đúng phạm vi với quyền đã xác nhận.")
        return [(why, task)], [promise]
    if not checks or (ambiguous and grant_checks):
        return None
    if len(permits) > 1 and not stop_refs:
        alternatives = permit_routes(permits, trace_repairs, grant_checks, pending_scope=ambiguous)
        choices = " hoặc ".join(grants)
        if ambiguous:
            why = ". ".join(reason[0].upper() + reason[1:] for reason in reasons)
            task = (" và ".join(scope_checks) + f" trước khi giao việc. Nếu dòng {source_reference(signed)} "
                    f"ngoài phạm vi, dùng ngay dòng đó với một quyền đã đủ và ngoài phạm vi. "
                    f"Nếu dòng đo bị ràng buộc, xác minh trước khi dùng hoặc chọn dòng đo riêng độc lập đã ký "
                    f"đúng phạm vi. Với quyền, chọn một đường: {alternatives}")
            pairs = " hoặc ".join(f"{sid}/{name}" for name in grants)
            promise = (f"Sau khi rõ phạm vi, tôi sẽ báo ngay theo {pairs} nếu cả dòng đo và quyền của cặp đó đều "
                       "ngoài phạm vi rà soát. Nếu còn ràng buộc, tôi chờ xác minh phần liên quan của cặp được chọn.")
            if len(grants) == 2:
                first, second = grants
                task += (f". Nếu chỉ {second} bị ràng buộc, báo theo {sid}/{first}. "
                         f"Nếu chỉ {first} bị ràng buộc, báo theo {sid}/{second}")
        else:
            why = (reasons[0][0].upper() + reasons[0][1:] if len(grant_checks) == 1 else
                   f"Dòng đo {sid} đã đủ; cần hoàn tất rà soát cho một quyền được chọn")
            task = f"dùng dòng đã ký {source_reference(signed)} với một quyền: {alternatives}"
            if len(grants) == 1 and grant_checks.keys() & trace_repairs.keys():
                routes = []
                for name, row in permits.items():
                    fields = " và ".join(missing_permit_trace(row))
                    steps = [f"xác thực {fields} trên {name}"] if fields else []
                    if name in grant_checks:
                        steps.append(f"rà soát {name}")
                    routes.append(" và ".join(steps) or f"xác nhận quyền {name}")
                promise = f"Tôi sẽ báo theo {sid} cho {display_day} khi Catalog " + " hoặc ".join(routes) + "."
            elif len(grants) == 1:
                promise = f"Dòng đo {sid} đã đủ. Tôi sẽ báo theo {sid} khi Catalog xác nhận đã rà soát và có thể dùng quyền {permission}."
            else:
                promise = (f"Tôi sẽ báo theo {sid} khi Catalog chọn một quyền ({choices}) và hoàn tất "
                           "việc rà soát của chính quyền ấy.")
        task += f". Sales báo khi dòng đo và một quyền {clearance} đã được xác nhận"
        return [(why, task)], [promise]
    if ambiguous:
        task = ("; ".join(checks) + f". Nếu dòng đo {source_reference(signed)} bị ràng buộc, xác minh trước khi dùng "
                "hoặc chọn dòng dung tích riêng đã ký đúng phạm vi, đủ giá trị, đơn vị, revision và vị trí. "
                f"Nếu ghi chú ràng buộc quyền trong hồ sơ ({permit}), phải rà soát quyền đó khi dùng, kể cả khi đổi "
                f"nguồn đo. Có thể dùng quyền thay thế độc lập {clearance}. Chỉ báo khi cả dòng đo và quyền được chọn đều đủ")
    else:
        task = (f"dùng dòng đo riêng đã ký tại {source_reference(signed)} theo điều kiện áp dụng. "
                + "; ".join(checks) + f". Chỉ báo theo dòng đã xác thực với quyền {permission}")
    why = ". ".join(reason[0].upper() + reason[1:] for reason in reasons)
    if ambiguous:
        promise = (f"Nếu {sid} và {permit} đều ngoài phạm vi ghi chú, tôi báo ngay theo {sid} và {permission}. "
                   "Nếu có ràng buộc, tôi chờ xác minh đúng chứng từ liên quan.")
    elif stop_refs:
        promise = (f"Tôi sẽ báo theo {sid} sau khi Catalog xác nhận được dùng lại dòng này, hoặc theo dòng đo độc lập "
                   f"đã ký đúng phạm vi, khi quyền {permission} đủ điều kiện.")
        if grant_checks:
            promise += f" Dù chọn dòng nào, quyền {', '.join(dict.fromkeys(grant_checks))} vẫn phải được rà soát."
    else:
        promise = f"Dòng đo {sid} đã đủ. Tôi sẽ báo theo {sid} khi Catalog xác nhận đã rà soát và có thể dùng quyền {permission}."
    return [(why, task)], [promise]


def signed_reconciliation(readings, *, conditional=False, difference_ml=None):
    conclusion = ", rồi chốt" if conditional else ". Chốt"
    variance = f" (lệch {difference_ml} mL)" if difference_ml is not None else ""
    return ("đối soát một lần các dòng dung tích riêng đã ký " + " và ".join(documented_value(r) for r in readings)
            + variance + conclusion + " một dòng hiện hành đúng phạm vi, ghi giá trị, đơn vị, revision và vị trí")


PENDING_READING_CONDITION = re.compile(
    r"(?:chờ|đang chờ|cần) (?:xác minh|xác nhận|kiểm tra) "
    r"(?:điều kiện (hiệu chuẩn)(?: riêng)? (?:của|cho) cấu hình(?: này)?|"
    r"(niêm phong)(?: riêng)? (?:của|cho) (?:lô|đợt)(?: hàng)?(?: này)?|"
    r"(phụ lục)(?: riêng)? (?:của|cho) biểu mẫu(?: này)?)|"
    r"(điều khoản)(?: khác| bổ sung| này)? (?:còn |đang |vẫn )?chờ (?:xác minh|xác nhận)"
)

READING_BAN = re.compile(r"(?i:không (?:được phép|được) (?:sử dụng|dùng) (?:kết luận|phiếu)) ([\w-]+)")
CHECK_BEFORE_SELECTION = re.compile(
    r"(?:phải|cần) (?:kiểm tra|xác minh|đối chiếu) (biên bản(?: riêng)?|phụ lục(?: riêng)?) "
    r"trước khi (?:chọn|sử dụng) (?:kết luận|dòng đo)"
)
PENDING_GUIDANCE = re.compile(
    r"(?:(?:đang |vẫn |còn )?chờ|cần (?:lấy|xin)) "
    r"(hướng dẫn(?: đặc biệt| riêng)? (?:của|từ) (?:tổ trưởng|trưởng ca|bộ phận kỹ thuật))"
)


def paired_locator_recovery(gap, other, other_missing, blocked, indexed, references, permits,
                            granted, permit_rows, prohibitions, clearance, review):
    """Route only the unresolved parts of a traced reading pair. Never issue a volume."""
    value, source, amount, symbol = gap
    other_value, alternate, other_amount, other_symbol = other
    sid, aid = source["source_id"], alternate["source_id"]
    if aid in prohibitions or (not blocked and not indexed):
        return None
    if any(volume_operands(row, qty, unit)[2] for row, qty, unit in
           ((source, amount, symbol), (alternate, other_amount, other_symbol))):
        return None
    def follows(row):
        return (set(references.get(row["source_id"], ())) == {sid} and
                any(norm(row["document"]) == norm(f"{kind} {row['source_id']} theo {sid}") for kind in ("Phiếu", "Sổ")))
    linked = follows(alternate)
    if references.get(aid) and not linked:
        return None
    if not blocked and not linked and value != other_value:
        return None  # The ordinary discrepancy procedure or conservative fallback still applies.
    issuer = " và ".join(clause_location(r) for r in prohibitions.get(sid, ()))
    order_step = (f". Nếu viện lệnh trên {issuer}, tra vị trí điều khoản cấm {sid}. "
                  f"Thiếu vị trí điều khoản không mở lại {sid}"
                  if blocked and any(not usable_reference(r["locator"]) for r in prohibitions[sid]) else "")
    alt_ref = source_reference(alternate)
    if linked and not blocked:
        agreement = "Hai số trùng nhau" if value == other_value else "Hai số chưa thống nhất"
        why = f"{aid} theo {sid}. {agreement}, còn thiếu vị trí dòng ký trên {sid}"
        work = (f"tra vị trí và xác thực dòng {sid} bản {source['revision']} đã ký {amount} "
                f"{'mL' if ALIASES[symbol]=='ml' else 'L'}. Mục tra trong tên {sid} không làm mất hiệu lực dòng ký. "
                f"{alt_ref} theo {sid} nên không xác nhận độc lập. Chỉ tìm dòng độc lập thay thế nếu không xác thực được nguồn đo")
        promise = f"Tôi sẽ báo khi Catalog xác thực được vị trí dòng ký {sid} hoặc có dòng độc lập đủ căn cứ"
        if value != other_value:
            delta = fmt(abs(value - other_value) / SCALES["ml"][1]).replace(".", ",")
            work += (f". Làm rõ vì sao {documented_value(alternate)} khác dòng ký trên {sid}. "
                     f"Nếu cả hai dòng đủ căn cứ mà còn lệch {delta} mL, đối soát một lần và chốt một nguồn "
                     "đủ giá trị, đơn vị, revision và vị trí; nếu loại được dòng dẫn chiếu thì dùng dòng đã xác thực")
            promise = "Tôi sẽ báo khi Catalog đã giải quyết chênh lệch và chốt một dòng có căn cứ"
    elif linked:
        why = f"{issuer} ghi dừng {sid}. {aid} theo {sid} nên chưa có căn cứ độc lập"
        work = (f"xác minh {alt_ref} có căn cứ ký độc lập với {sid} hoặc lấy dòng độc lập khác đã ký đủ truy vết"
                + order_step + f". Chỉ dùng lại {sid} khi có căn cứ cho phép và đã xác thực vị trí dòng ký")
        promise = f"Tôi sẽ báo khi {aid} được xác thực độc lập hoặc có dòng độc lập thay thế"
    elif other_missing and blocked:
        why = f"Dòng độc lập {aid} còn thiếu vị trí dòng ký"
        work = (f"tra vị trí và xác thực dòng {aid} bản {alternate['revision']} ký {other_amount} "
                f"{'mL' if ALIASES[other_symbol]=='ml' else 'L'}. Nếu không xác thực được {aid}, lấy dòng đo độc lập khác đủ truy vết"
                + order_step)
        promise = f"Tôi sẽ báo khi xác thực được dòng {aid} và vị trí, hoặc có dòng độc lập đủ căn cứ"
    elif not other_missing:
        if permits:
            return None  # The caller can report immediately using the independent row.
        why = f"Dòng đo {aid} đã đủ căn cứ"
        work = f"giữ dòng đo đã xác thực {alt_ref}"
        promise = f"Tôi sẽ báo theo {aid} ngay khi có quyền dùng số đúng phạm vi"
        if not granted:
            review["permit_only_reading"] = aid
    else:
        return None
    if permits:
        name = permits[0]
        why += f". Quyền {name} đã đủ"
        work += f". Dùng dòng đã xác thực với quyền {source_reference(permit_rows[name])}"
    elif granted:
        options = sorted(p for p in granted if p not in prohibitions and follows(permit_rows[p]))
        if not options or not blocked:
            return None
        name = options[0]
        why += f". Quyền {name} theo {sid} đang chịu lệnh dừng"
        work += (f". Xác minh quyền {source_reference(permit_rows[name])} độc lập với {sid} hoặc lấy quyền thay thế "
                 f"{clearance}" + (order_step if not linked and not other_missing else ""))
        if linked:
            promise = (f"Tôi chỉ báo dung tích khi Catalog xác nhận đủ hai điều kiện. "
                       f"Dòng đo ({aid} hoặc phiếu đo thay thế) phải độc lập với {sid}. "
                       f"Quyền báo số ({name} hoặc văn bản thay thế) cũng phải độc lập với {sid} và còn hiệu lực")
        else:
            promise = (promise if other_missing else f"Tôi sẽ báo theo {aid}") + f" khi có quyền {name} độc lập hoặc quyền thay thế"
    elif other_missing or linked:
        promise += " và có quyền hợp lệ"
    review.update(dispute_notice=why, dispute_followup=promise, routed_review=True)
    return None, [(why, work)], []


def source_ban_followup(valid, notes_by_source, prohibitions, permit_rows, granted, scoped_rows, target, subject,
                        setup, batch, clearance, customer_review, *, locator_gap=None, other_gap=None):
    """Resolve the measurement and permission independently after excluding named sources."""
    readings = {row["source_id"] for _, row, _, _ in valid}
    if locator_gap is not None:
        readings.add(locator_gap[1]["source_id"])
    unlisted = prohibitions.keys() - readings - permit_rows.keys()
    references = {}
    title_notes = {}
    possible_bases = [line[1] for line in valid] + [permit_rows[p] for p in granted if p in permit_rows]
    if other_gap:
        possible_bases.append(other_gap[1])
    gap_id = None
    if locator_gap is not None:
        # Inspect the title for routing. This row cannot enter a numeric claim.
        possible_bases.append(locator_gap[1])
        gap_id = locator_gap[1]["source_id"]
    # A replacement reading or permit can itself rely on the restricted reading.
    referenced_codes = unlisted | ({gap_id} if locator_gap is not None else set())
    for code in sorted(referenced_codes):
        if not distinct_document_code(code) or (code in unlisted and review_targets(code, scoped_rows)):
            return None
        # A reference on a proposed basis can make the ban relevant. Match the
        # entire code so that a different, hyphenated identifier stays distinct.
        token = re.compile(r"(?<![\w-])" + re.escape(code) + r"(?![\w-])", re.IGNORECASE)
        for record in possible_bases:
            if record["source_id"] == code:
                continue
            in_evidence = any(token.search(record[k]) for k in ("excerpt", "locator"))
            if in_evidence or token.search(record["document"]):
                sid = record["source_id"]
                references.setdefault(sid, []).append(code)
                if not in_evidence:
                    title = norm(record["document"])
                    for note in ("mục tra", "chờ xác minh"):
                        if any(title == norm(f"{kind} {sid} ({note} {code})") for kind in ("Phiếu", "Sổ")):
                            title_notes[sid, code] = note
    by_order = {}
    missing_trace = {}
    missing_ban_locators = []
    for name, orders in prohibitions.items():
        for row in orders:
            has_revision = usable_reference(row["revision"])
            has_locator = usable_reference(row["locator"])
            if not (has_revision and has_locator):
                if name == gap_id and has_revision and not has_locator:
                    missing_ban_locators.append(row)
                    continue
                if name not in unlisted or not (has_revision or has_locator):
                    return None
                missing, known = ("vị trí điều khoản", row["revision"]) if has_revision else ("revision", row["locator"])
                ref = f"{row['source_id']} · {row['document']} · {known}"
                missing_trace.setdefault((ref, missing), set()).add(name)
                continue
            by_order.setdefault((row["source_id"], source_reference(row)), set()).add(name)
    checks = []
    for row, _, notes in notes_by_source:
        if not notes:
            continue
        suspended, locate, directed, clauses, _ = notes
        if suspended or locate or directed:
            return None
        for clause in clauses:
            match = CHECK_BEFORE_SELECTION.fullmatch(norm(clause))
            guidance = PENDING_GUIDANCE.fullmatch(norm(clause))
            if not (match or guidance) or not all(usable_reference(row[k]) for k in ("revision", "locator")):
                return None
            checks.append((source_reference(row), guidance[1] if guidance else match[1],
                           "lấy" if guidance else "kiểm tra"))

    index_only = {sid for sid, codes in references.items()
                  if all(title_notes.get((sid, code)) == "mục tra" for code in codes)}
    permits = sorted(granted.keys() - prohibitions.keys() - references.keys())
    if locator_gap is not None:
        _, signed, amount, symbol = locator_gap
        sid = signed["source_id"]
        if checks or missing_trace or any(granted.values()):
            return None
        pair = other_gap or (valid[0] if len(valid) == 1 else None)
        if pair and (not missing_ban_locators or len(prohibitions) == 1):
            result = paired_locator_recovery(locator_gap, pair, bool(other_gap), sid in prohibitions,
                                             sid in index_only, references, permits, granted, permit_rows,
                                             prohibitions, clearance, customer_review)
            if result is not None:
                return result
        if other_gap or (sid not in prohibitions and any(sid in codes for codes in references.values())):
            return None
        if valid and (len(valid) != 1 or valid[0][1]["source_id"] in references
                      or valid[0][1]["source_id"] in prohibitions):
            return None
        pending = [code for code in references.get(sid, ()) if title_notes.get((sid, code)) == "chờ xác minh"]
        blocked = sid in prohibitions
        if missing_ban_locators and (len(prohibitions) != 1 or not permits):
            return None
        if not blocked and sid not in index_only and (not pending or set(pending) != set(references[sid])):
            return None
        signed_unit = "mL" if ALIASES[symbol] == "ml" else "L"
        document = f"{signed['document']} bản {signed['revision']}"
        why = f"Catalog cần tìm vị trí dòng dung tích đã ký trên {document}"
        task = (f"tra vị trí và xác thực chính dòng dung tích đã ký ghi {amount} {signed_unit} trên {document} "
                f"(vị trí hiện ghi “{signed['locator']}”)")
        if not valid:
            task += (f". Chỉ khi không xác thực được dòng {sid} mới lấy dòng dung tích thay thế hiện hành "
                     "đã ký đúng phạm vi, đủ giá trị, đơn vị, revision và vị trí")
        promise = "Tôi sẽ báo sau khi Catalog xác thực được dòng ký và vị trí nguồn"
        _, _, unit_issue = volume_operands(signed, amount, symbol)
        # Only the complete independent row and its dated permit enter the claim.
        # A conflicting, usable measurement must still go through reconciliation.
        if valid and permits and (blocked or (not unit_issue and valid[0][0] == locator_gap[0])):
            customer_review["selected_permit"] = permits[0]
            customer_review["independent_measurement_basis"] = source_reference(valid[0][1])
            return signed_volume_claim(valid, target, subject, cite_reading=True), [], []
        if blocked:
            orders = " và ".join(source_reference(row) for row in prohibitions[sid])
            why = f"{' và '.join(row['source_id'] for row in prohibitions[sid])} cấm dùng {sid}"
            task = f"loại {sid} theo {orders}. Lấy dòng dung tích độc lập hiện hành đã ký đúng phạm vi, đủ giá trị, đơn vị, revision và vị trí"
            promise = "Tôi sẽ báo khi Catalog có dòng đo độc lập đã xác thực"
            customer_review["checking_linked_reading"] = True
            if valid:
                task = f"loại {sid} theo {orders}. Chọn dòng độc lập {source_reference(valid[0][1])}"
            if missing_ban_locators:
                incomplete = " và ".join(f"{r['document']} bản {r['revision']}" for r in missing_ban_locators)
                why = f"{incomplete} ghi dừng {sid} nhưng còn thiếu vị trí điều khoản"
                task = (f"dùng dòng độc lập hiện hành đã ký đúng phạm vi, đủ giá trị, đơn vị, revision và vị trí "
                        f"ngay khi có. Nếu viện lệnh trên {incomplete}, chỉ tra vị trí điều khoản cấm dùng "
                        f"kết luận {sid}. Khi lệnh áp dụng, loại {sid}. Thiếu vị trí điều khoản không mở lại "
                        f"{sid}; chỉ dùng lại {sid} khi có căn cứ cho phép và đã xác thực vị trí dòng ký")
        else:
            if pending:
                basis = " và ".join(pending)
                orders = " và ".join(dict.fromkeys(source_reference(r) for c in pending for r in prohibitions[c]))
                why += f" và làm rõ ghi chú chờ xác minh {basis}"
                task = (f"tra vị trí và xác thực dòng ký {amount} {signed_unit} trên {document}. Xác minh dòng {sid} "
                        f"có phụ thuộc {basis} bị cấm theo {orders}. Chỉ dùng {sid} nếu độc lập và xác thực được; "
                        "nếu phụ thuộc hoặc không xác thực được, chọn dòng dung tích thay thế hiện hành đã ký đủ truy vết")
                promise = "Tôi sẽ báo khi có dòng độc lập đã xác thực"
            if unit_issue == INVALID_VOLUME_FIELD_UNIT:
                why += f". Đơn vị ở cột số ({signed['raw_unit']}) khác đơn vị dung tích trên dòng ký"
                task = (f"tra vị trí và xác thực dòng ký {amount} {signed_unit} trên {document}, đối chiếu cột ghi "
                        f"{signed['raw_unit']} với đơn vị trên dòng ký. Chốt giá trị và đơn vị dung tích đã xác thực. "
                        "Chỉ tìm dòng đo thay thế hiện hành đã ký đủ truy vết nếu không giải quyết được bất nhất")
                promise = "Tôi sẽ báo sau khi Catalog xác thực vị trí và đơn vị của dòng dung tích"
                if pending:
                    return None  # A unit correction alone cannot settle a pending dependency.
            if valid:
                other_ml, other, _, _ = valid[0]
                other_ref = source_reference(other)
                if locator_gap[0] != other_ml:
                    delta = fmt(abs(locator_gap[0]-other_ml) / SCALES["ml"][1]).replace(".", ",")
                    why += f". Hai dòng ký {sid} và {other['source_id']} chưa thống nhất"
                    task += (f". Chỉ khi {sid} đã xác thực, đủ căn cứ và còn lệch mới đối soát một lần với "
                             f"{documented_value(other)} (lệch {delta} mL), rồi chốt một nguồn đủ giá trị, đơn vị, revision và vị trí")
                    promise = "Tôi sẽ báo khi Catalog chốt được một dòng có căn cứ"
                task += f". Nếu loại được {sid}, dùng {other_ref}"
        if permits:
            name = permits[0]
            why += f". Quyền {name} đã đủ"
            task += f". Dùng dòng đã xác thực với quyền {source_reference(permit_rows[name])}"
        elif granted:
            linked = sorted((granted.keys() & references.keys()) - prohibitions.keys())
            if not linked:
                return None
            name = linked[0]
            basis = " và ".join(references[name])
            orders = " và ".join(dict.fromkeys(source_reference(r) for c in references[name] for r in prohibitions[c]))
            why += f". Quyền {name} dẫn {basis}"
            task += (f". Dù chọn nguồn đo nào, xác minh quyền {source_reference(permit_rows[name])} có căn cứ "
                     f"độc lập với {basis} theo {orders}, hoặc lấy quyền thay thế {clearance}")
            promise += f", đồng thời có quyền hợp lệ ({name} độc lập với {basis} hoặc quyền thay thế)"
        else:
            promise += " và có quyền dùng số đúng phạm vi"
        customer_review.update(dispute_notice=why, dispute_followup=promise, routed_review=True)
        return None, [(why, task)], []

    candidates = [line for line in valid if line[1]["source_id"] not in prohibitions]
    eligible = [line for line in candidates if line[1]["source_id"] not in references]
    if not eligible:
        # A catalog index in the title alone does not suspend the signed value.
        # A reference in the signed evidence or locator is still material.
        eligible = [line for line in candidates if line[1]["source_id"] in index_only]
    eligible_ids = {line[1]["source_id"] for line in eligible}
    linked = [line[1] for line in candidates if line[1]["source_id"] not in eligible_ids]
    indexed = {}
    if eligible and linked and len({line[0] for line in candidates}) > 1:
        # A signed basis explicitly derived from a restricted source need not be
        # used to answer from an independent one. An index entry proves no such dependency.
        for row in linked:
            sid = row["source_id"]
            title = norm(row["document"])
            codes = references[sid]
            if any(title == norm(f"{kind} {sid} theo {code}") for code in codes for kind in ("Phiếu", "Sổ")):
                continue
            if len(codes) != 1 or (sid, codes[0]) not in title_notes:
                return None
            indexed[sid] = codes[0]
    if any(action == "lấy" for _, _, action in checks) and len(eligible) != 1:
        return None  # The instruction's scope cannot be assigned to one remaining measurement.
    comparison = [line for line in candidates
                  if line[1]["source_id"] in eligible_ids or line[1]["source_id"] in indexed]
    values = {line[0] for line in comparison}
    linked_permits = sorted((granted.keys() - prohibitions.keys()) & references.keys())
    if len(values) == 1 and permits and not checks:
        if linked_permits:
            customer_review["selected_permit"] = permits[0]
        if references:
            customer_review["independent_measurement_basis"] = " và ".join(source_reference(line[1]) for line in eligible)
        return signed_volume_claim(eligible, target, subject, cite_reading=True), [], []

    # With an established reading and no current permit, an index is relevant
    # only if the replacement permit itself relies on the prohibited source.
    permit_only_codes = set()
    if not granted and not linked and not checks and len(values) == 1:
        permit_only_codes = {code for sid in eligible_ids & index_only for code in references[sid]}
    notices, tasks = [], []
    for (issuer, reference), blocked in by_order.items():
        names = " và ".join("quyền " + name if name in permit_rows else name for name in sorted(blocked))
        if indexed and blocked <= set(indexed.values()):
            continue  # Bind the restriction to the indexed record in the reconciliation below.
        notices.append(f"{issuer} cấm dùng {names}")
        if linked and not eligible and blocked <= unlisted:
            continue  # Identify the affected signed records in the recovery step.
        if linked_permits and not permits and blocked <= unlisted:
            continue  # The authority review below cites the order and gives the actionable next step.
        if not blocked <= permit_only_codes:
            tasks.append(f"loại {names} theo {reference}")
        for name in sorted(blocked & unlisted):
            notices.append(f"Hồ sơ chưa có phiếu mang mã {name}")
            if name not in permit_only_codes:
                tasks.append(f"chỉ xác minh liên hệ với {name} nếu chứng từ định dùng có dẫn mã này")
    available = " và ".join(line[1]["source_id"] for line in eligible)
    if not eligible and linked:
        descriptions = [f"{row['source_id']} dẫn {' và '.join(references[row['source_id']])}" for row in linked]
        notices.append(" và ".join(descriptions) + ", nên cần xác minh căn cứ độc lập của dòng định dùng")
        linked_values = {line[0] for line in candidates}
        if len(linked) > 1:
            notices.append("Các số đo trùng nhau vẫn chưa đủ để xác nhận dung tích" if len(linked_values) == 1
                           else "Các dòng này còn ghi số đo khác nhau")
        refs = " hoặc ".join(source_reference(row) for row in linked)
        codes = " và ".join(sorted({code for row in linked for code in references[row["source_id"]]}))
        rules = " và ".join(dict.fromkeys(
            clause_location(order) for row in linked for code in references[row["source_id"]] for order in prohibitions[code]))
        task = (f"chọn một dòng trong các phiếu {refs}" if len(linked) > 1 else f"kiểm dòng hiện hành {refs}")
        task += (f", xác minh căn cứ ký độc lập với {codes} theo {rules}. Chỉ khi chưa xác minh được dòng này "
                 "mới tìm dòng thay thế hiện hành đã ký đúng vạch, cấu hình và đợt, đủ giá trị, đơn vị, revision và vị trí")
        if len(linked_values) > 1:
            task += ". Nếu có hai dòng được xác nhận độc lập mà số đo còn lệch, đối soát một lần và chốt một nguồn"
        pending = "Catalog xác nhận dòng đã chọn có căn cứ độc lập hoặc chốt được dòng thay thế đủ căn cứ"
        customer_review["checking_linked_reading"] = True
    elif not eligible:
        task = "lấy một dòng dung tích độc lập hiện hành đã ký đúng vạch, cấu hình và đợt, đủ giá trị, đơn vị, revision và vị trí"
        pending = "có một dòng đo độc lập đã ký, đúng phạm vi"
    elif len(values) > 1:
        if checks:
            return None  # The remaining lines cannot yet be compared as admissible measurements.
        names = " và ".join(line[1]["source_id"] for line in comparison)
        notices.append(f"Hai dòng đo {names} chưa thống nhất" if len(comparison) == 2 else
                       f"Các dòng đo {names} chưa thống nhất")
        difference = None
        if len(comparison) == 2:
            difference = fmt(abs(comparison[0][0] - comparison[1][0]) / SCALES["ml"][1]).replace(".", ",")
        task = signed_reconciliation([line[1] for line in comparison], difference_ml=difference)
        if indexed:
            for sid, code in indexed.items():
                orders = " và ".join(dict.fromkeys(clause_location(r) for r in prohibitions[code]))
                note = title_notes[sid, code]
                if note == "chờ xác minh":
                    notices.append(f"Catalog cần làm rõ {sid} có dựa vào {code} hay không")
                    reason = f"ghi chú “{note} {code}” chưa cho biết dòng ký có dựa vào {code} hay không"
                else:
                    reason = f"mục tra {code} chưa chứng minh sự phụ thuộc"
                tasks.append(f"làm rõ căn cứ ký của {sid}, vì {reason}. "
                             f"Nếu xác nhận {sid} thực sự phụ thuộc {code} bị cấm theo {orders}, loại {sid}")
            if len(comparison) == 2:
                task = f"nếu cả hai dòng còn đủ căn cứ, {task}. Nếu chỉ còn dòng độc lập {available}, chốt dòng đó"
            else:
                pending_titles = any(title_notes[sid, code] == "chờ xác minh" for sid, code in indexed.items())
                target_note = "phạm vi các dẫn chiếu" if pending_titles else "mục tra"
                task += f". Chỉ phân xử các dòng còn đủ căn cứ sau khi xác minh {target_note}"
        pending = "Catalog chốt một dòng đo" if indexed else "Catalog chốt được một dòng đo sau khi phân xử"
    elif checks:
        task = "giữ dòng " + source_reference(eligible[0][1]) + " để xác minh điều kiện chọn nguồn"
        pending = f"Catalog xác nhận dùng được {eligible[0][1]['source_id']}"
    elif linked_permits and not permits:
        notices.append(f"Các dòng đo {available} đã ký và thống nhất" if len(eligible) > 1 else
                       f"Dòng đo {available} đã ký và đủ căn cứ")
        task = ""
        pending = ""
    else:
        notices.append(f"Dòng đo {available} đã ký và đủ căn cứ")
        task = "giữ dòng đo đã ký " + " và ".join(source_reference(line[1]) for line in eligible)
        pending = ""
    if task:
        tasks.append(task)
    for (ref, missing), codes in missing_trace.items():
        names = " và ".join(sorted(codes))
        tasks.append(f"chỉ tra {missing} của {ref} nếu phải dựa vào lệnh về {names}")
    selected = eligible[0][1]["source_id"] if checks and eligible else "dòng định dùng"
    for reference, document, action in dict.fromkeys(checks):
        notices.append(f"Catalog cần {action} {document} đối với {selected}")
        tasks.append(f"{action} {document} theo {reference}, xác định nội dung và phạm vi áp dụng cho {selected} "
                     f"khi {setup}, đợt {batch.upper()}; chỉ dùng dòng đã đáp ứng mọi điều kiện áp dụng")
    if permits:
        name = permits[0]
        notices.append(f"Quyền {name} đã đủ")
        basis = f"dòng {selected}" if checks and eligible else "dòng đo được chọn"
        permit_ref = source_reference(permit_rows[name])
        if customer_review.get("checking_linked_reading"):
            tasks.append(f"dùng dòng vừa xác minh với quyền {permit_ref}")
        elif indexed:
            tasks.append(f"báo theo dòng đã chốt với quyền {permit_ref}, {clearance}")
        else:
            tasks.append(f"khi {basis} đủ căn cứ, dùng {basis} với quyền {permit_ref}")
        promise = f"Tôi sẽ báo với quyền {name} khi {pending}"
    elif linked_permits:
        options = []
        for name in linked_permits:
            codes = references[name]
            orders = " và ".join(dict.fromkeys(clause_location(row) for code in codes for row in prohibitions[code]))
            labels = " và ".join(codes)
            notices.append(f"Quyền {name} có dẫn {labels}")
            options.append(f"xác minh {source_reference(permit_rows[name])} có căn cứ độc lập với {labels} "
                           f"theo {orders}")
        tasks.append(" hoặc ".join(options) + f"; nếu chưa xác nhận được, lấy quyền thay thế {clearance}")
        if len(values) == 1 and not checks:
            tasks.append("giá trị đo đã có căn cứ tại " + " và ".join(documented_value(line[1]) for line in eligible))
        promise = "Tôi sẽ báo khi " + (pending + " và " if pending else "") + "có quyền độc lập đã xác minh hoặc quyền thay thế"
    else:
        replace = bool(prohibitions.keys() & permit_rows.keys())
        right = "quyền thay thế" if replace else "quyền dùng số đúng phạm vi"
        if pending:
            promise = f"Tôi sẽ báo khi {pending} và có {right}"
        else:
            promise = f"Tôi sẽ báo theo {available} ngay khi có {right}"
    why = ". ".join(notices)
    if permit_only_codes:
        customer_review["replacement_permit_bases"] = sorted(permit_only_codes)
    customer_review.update(dispute_notice=why, dispute_followup=promise, routed_review=True)
    customer_review.pop("cell_checks", None)
    return None, [(why, "; ".join(tasks))], []


def clause_location(row):
    if usable_reference(row["locator"]):
        return source_reference(row)
    return f"{row['document']} bản {row['revision']}"


def dispute_controls(mixed_notes, bases, readings):
    """Bind each instruction to a source. Unrecognised or ambiguous document types stay in full review."""
    stops, reviews, questions, conditions = {}, {}, [], {}
    reading_ids = {r["source_id"] for r in readings}
    for row, _, notes in mixed_notes:
        if notes is None:
            continue
        suspended, locate, directed, other, _ = notes
        if locate or not reading_ids.issuperset(suspended) or not usable_reference(row["revision"]):
            return None
        if not usable_reference(row["locator"]) and not (
                suspended and other and not directed and
                all(PENDING_READING_CONDITION.fullmatch(norm(clause)) for clause in other)):
            return None
        ref = source_reference(row)
        for name in suspended:
            stops.setdefault(name, []).append(row)
        for step, doc in directed:
            if step != "xác nhận đã rà soát trước khi dùng" or norm(doc["field"]) != "quyền dùng lại số đo":
                return None
            reviews.setdefault(doc["source_id"], []).append(ref)
        if other:
            matched = [PENDING_READING_CONDITION.fullmatch(norm(clause)) for clause in other]
            if all(matched):
                for condition in matched:
                    kind = next(label for label in condition.groups() if label)
                    conditions.setdefault(kind, {})[row["source_id"]] = row
                continue
            scope = REVIEW_SCOPE.fullmatch(other[-1])
            if len(other) != 2 or not PENDING_RECORD_REVIEW.fullmatch(norm(other[0])) or not scope or not scope[2]:
                return None
            matches = review_targets(scope[1], bases)
            if len(matches) != 1 or norm(matches[0]["field"]) != "quyền dùng lại số đo":
                return None
            questions.append((scope[1], row))
    if questions or stops:
        return stops, reviews, questions, conditions
    return None


def reinstatement_followup(valid, available, stops, conditions, foreign, permit, setup, batch, clearance,
                           prohibitions=None):
    """Resolve the reading independently of whether the caller has a usable permit."""
    readings = {row["source_id"]: row for _, row, _, _ in valid}
    orders = {name: " và ".join(dict.fromkeys(clause_location(row) for row in rows)) for name, rows in stops.items()}
    stopped_ids = " và ".join(stops)
    issuers = " và ".join(dict.fromkeys(row["source_id"] for rows in stops.values() for row in rows))
    notice = f"{issuers} đang dừng dùng {stopped_ids}."
    authority = permit["source_id"] if permit else "quyền đủ điều kiện cho ngày hỏi"
    labels = {"hiệu chuẩn": "điều kiện hiệu chuẩn", "niêm phong": f"niêm phong đợt {batch.upper()}",
                  "phụ lục": "phụ lục của biểu mẫu", "điều khoản": "điều khoản chờ xác nhận"}
    missing_locations = sorted({clause_location(row) for records in conditions.values()
                                for row in records.values() if not usable_reference(row["locator"])})
    locate = ("tra vị trí điều khoản trên " + " và ".join(missing_locations)) if missing_locations else ""
    if prohibitions or (conditions and not available and len(stops) > 1):
        excluded = set(prohibitions or {})
        remaining = [name for name in stops if name not in excluded]
        clause_docs = {}
        for kind in sorted(conditions):
            for code, row in conditions[kind].items():
                clause_docs.setdefault((code, clause_location(row)), []).append(labels[kind])
        clauses = "; ".join(" và ".join(items) + " trên " + ref for (_, ref), items in clause_docs.items())
        brief_clauses = "; ".join(" và ".join(items) + " trên " + code for (code, _), items in clause_docs.items())
        exclusions = []
        if not stops:
            notice = ""
        for name, sources in (prohibitions or {}).items():
            names = " và ".join(dict.fromkeys(r["source_id"] for r in sources))
            references = " và ".join(dict.fromkeys(clause_location(r) for r in sources))
            notice += f" {names} cấm dùng {name}."
            exclusions.append(f"loại {name} vì {references} cấm dùng {name}")
        task = "; ".join(exclusions) + ". " if exclusions else ""
        if locate:
            notice += f" Catalog cần {locate}."
            task += (locate[0].upper() + locate[1:] if task.endswith(". ") else locate) + "; "
        if remaining:
            refs = "; ".join(f"{source_reference(readings[name])} theo {orders[name]}" for name in remaining)
            choice = " hoặc ".join(remaining)
            notice += (f" Nếu chọn {choice}, cần văn bản mở lại riêng dòng được chọn. "
                       "Cũng có thể dùng một dòng đo độc lập đủ căn cứ.")
            route = (f"lấy văn bản mở lại riêng dòng được chọn nếu dùng {choice} ({refs}), "
                     "hoặc chọn một dòng dung tích độc lập hiện hành đã ký đúng vạch, cấu hình và đợt")
            task += route[0].upper() + route[1:] if task.endswith(". ") else route
        else:
            task += "chọn dòng dung tích độc lập hiện hành đã ký đúng vạch, cấu hình và đợt, ngoài các dòng bị cấm"
        if clauses:
            notice += f" Catalog cần làm rõ {brief_clauses} cho dòng được chọn."
            task += (f". Xác minh nội dung và phạm vi của {clauses} khi {setup}, đợt {batch.upper()}; "
                     "chỉ dùng dòng được chọn khi từng điều kiện áp dụng đều đã đạt")
        compare_when = "hai dòng " + " và ".join(remaining) + " cùng được mở lại, cùng đủ điều kiện và vẫn lệch"
        promise = f"Tôi sẽ báo theo dòng được chọn đã được Catalog xác nhận, với quyền {authority}"
    elif conditions:
        if len(available) != 1 or len(stops) != 1:
            return None
        free = available[0][1]
        name = free["source_id"]
        subject = " và ".join(labels[k] for k in sorted(conditions))
        sources = " và ".join(labels[k] + " trên " + " và ".join(source_reference(row) for row in conditions[k].values())
                              for k in sorted(conditions))
        if "điều khoản" in conditions:
            # The source records a pending clause, but supplies neither its content nor its target.
            # Keep each clause with its own document until Catalog resolves applicability.
            by_source = {}
            for kind in sorted(conditions):
                for code, row in conditions[kind].items():
                    by_source.setdefault((code, clause_location(row)), []).append(labels[kind])
            subject = "; ".join(f"{' và '.join(items)} trên {code}" for (code, _), items in by_source.items())
            sources = "; ".join(f"{' và '.join(items)} trên {ref}" for (_, ref), items in by_source.items())
            notice += (f" Catalog cần xác định nội dung và phạm vi của {subject} đối với dòng {name} "
                       f"khi {setup}, đợt {batch.upper()}.")
            sources = "nội dung và phạm vi của " + sources
        else:
            notice += f" Catalog cần làm rõ {subject} khi {setup} có áp dụng cho dòng {name} hay không."
        gate = (f"Nếu điều kiện không áp dụng cho {name} hoặc Catalog đã xác nhận {name} đã đáp ứng điều kiện, "
                f"dùng dòng {name} với {authority}" if len(conditions) == 1 else
                f"Với từng yêu cầu, xác nhận yêu cầu đó không áp dụng cho {name} hoặc {name} đã đáp ứng. "
                f"Khi tất cả yêu cầu áp dụng đều đạt, dùng dòng {name} với {authority}")
        task = (f"làm rõ {sources} đối với cấu hình {setup} và {source_reference(free)}. "
                f"{gate}. Nếu chọn {stopped_ids}, cần văn bản cho dùng lại theo "
                f"{orders[stopped_ids]} và xử lý {subject} áp dụng cho dòng được chọn")
        compare_when = f"{stopped_ids} đã được mở lại, hai dòng cùng đủ điều kiện và số vẫn lệch"
        promise = ("Tôi sẽ báo khi Catalog xác nhận dòng đo được chọn đủ điều kiện hiệu chuẩn và được phép dùng"
                   if set(conditions)=={"hiệu chuẩn"} else
                   f"Tôi sẽ báo khi Catalog làm rõ {subject} và xác nhận dòng đo được chọn đủ điều kiện sử dụng")
        if permit and ("phụ lục" in conditions or "điều khoản" in conditions):
            promise = f"Khi Catalog xác nhận dòng {name} đủ điều kiện, tôi sẽ báo theo {name} với quyền {authority}"
        if locate:
            notice = f"Catalog cần {locate}. " + notice
            task = locate + ", rồi " + task
    else:
        holds = "; ".join(f"{source_reference(readings[name])} theo {origin}" for name, origin in orders.items())
        excluded = "; ".join(f"{source_reference(row)} ({reason}, khác đợt {batch.upper()} đang hỏi)" for row, reason in foreign)
        task = (f"loại {excluded}. Sau đó lấy " if excluded else "lấy ") + (
            f"văn bản cho dùng lại riêng dòng được chọn ({holds}), hoặc lấy một dòng độc lập hiện hành "
            f"đã ký đúng vạch, cấu hình và đợt {batch.upper()}")
        if foreign:
            outside = "; ".join(f"{row['source_id']} {reason}" for row, reason in foreign)
            notice += f" {outside}, khác đợt {batch.upper()} đang hỏi."
        compare_when = f"các dòng {stopped_ids} cùng được dùng lại và vẫn lệch"
        if len({value for value, _, _, _ in valid}) > 1 and (permit or len(valid) != 2):
            task += f". Chỉ khi các dòng {stopped_ids} cùng được dùng lại và vẫn lệch mới đối soát một lần trước khi báo"
        promise = "Tôi sẽ báo khi có văn bản cho dùng lại dòng được chọn hoặc có một dòng độc lập đã ký đúng phạm vi"
    if not prohibitions and (conditions or not permit) and len(valid) == 2 and valid[0][0] != valid[1][0]:
        difference = fmt(abs(valid[0][0] - valid[1][0]) / SCALES["ml"][1]).replace(".", ",")
        task += (f". Chỉ khi {compare_when} mới đối soát một lần {documented_value(valid[0][1])} "
                 f"với {documented_value(valid[1][1])} (lệch {difference} mL)")
    task += ". Chốt giá trị, đơn vị, revision và vị trí của dòng đủ điều kiện"
    if permit:
        permit_scope = clearance if "điều khoản" in conditions else "đã có cho ngày hỏi"
        task += f" với quyền {source_reference(permit)} {permit_scope}"
        notice += f" Quyền {authority} đã đủ"
    else:
        if not conditions:
            notice += " Cần văn bản cho dùng lại dòng được chọn hoặc một dòng độc lập đã ký."
        promise = "Tôi sẽ báo khi có cả dòng dung tích đủ điều kiện sử dụng và quyền báo số đúng phạm vi"
    return notice.rstrip("."), task, promise


def scoped_volume_dispute(valid, controls, permits, grant_reviews, trace_repairs, unbound_reviews,
                          customer_review, target, subject, clearance, elsewhere, setup, batch, prohibitions=None):
    stops, reviews, questions, conditions = controls
    readings = [line[1] for line in valid]
    available = [line for line in valid if line[1]["source_id"] not in stops]
    for name, source in unbound_reviews:
        reviews.setdefault(name, []).append(source)
    independent = grant_reviews.keys() - reviews.keys()
    foreign = [(row, reason) for row, reason in elsewhere if reason.startswith("ghi đợt ")]
    if not questions and (prohibitions or (stops and (conditions or (not available and (len(stops) > 1 or foreign))))):
        permit = permits[min(independent)] if independent else None
        result = reinstatement_followup(valid, available, stops, conditions, foreign, permit, setup, batch, clearance,
                                        prohibitions)
        if result:
            why, task, promise = result
            if not permit:
                customer_review["pending_reading_grant"] = reviews
            customer_review.update(dispute_notice=why, dispute_followup=promise, routed_review=True)
            customer_review.pop("cell_checks", None)
            return None, [(why, task)], []
    if conditions or len({line[0] for line in valid}) < 2:
        return None
    # Without an identified permit review, a bare stop alone does not settle
    # the prior dispute. Two named stops may leave a third independent reading.
    if not questions and not reviews and not (len(stops) > 1 and independent):
        return None
    if stops and (len({line[0] for line in available}) != 1 or
                  (len(stops) != 1 and (not independent or questions))):
        return None
    if stops and independent and not questions:
        customer_review["selected_permit"] = min(independent)
        return signed_volume_claim(available, target, subject, cite_reading=True), [], []

    tasks, notices = [], []
    if questions:
        for name, source in questions:
            tasks.append(f"làm rõ phạm vi ghi chú “{name}?” trên {source_reference(source)} "
                         f"(chỉ quyền {name} hay cả chứng từ khác sẽ dùng)")
            notices.append(f"Cần làm rõ “{name}?” trên {source['source_id']}")
        tasks.append("chỉ rà soát chứng từ được chọn nếu ghi chú đã làm rõ ràng buộc chứng từ đó")
    if stops:
        name, orders = next(iter(stops.items()))
        origin_ids = " và ".join(dict.fromkeys(row["source_id"] for row in orders))
        order_refs = " và ".join(dict.fromkeys(source_reference(row) for row in orders))
        free = available[0][1]
        alternative = free["source_id"]
        gate = (f"Xác nhận ghi chú đã được làm rõ và hoàn tất mọi rà soát áp dụng cho {alternative} cùng quyền sẽ dùng"
                if questions else "Dòng này đã đủ căn cứ đo. Chỉ còn xác nhận quyền báo số đúng phạm vi")
        tasks.append(f"dùng dòng độc lập {source_reference(free)} khi {name} còn bị đình chỉ. "
                     f"{gate}. "
                     f"Nếu chọn dùng lại {name}, lấy văn bản xác nhận cho dùng lại theo {order_refs} trước, "
                     f"rồi {signed_reconciliation(readings, conditional=True)}")
        notices.append(f"{origin_ids} đang dừng dùng {name}. Nếu chọn dùng lại {name}, cần văn bản xác nhận "
                       f"rồi mới đối soát với {alternative}")
        permission_check = "làm rõ ghi chú và xác nhận quyền báo số" if questions else "xác nhận quyền báo số"
        promise = f"Tôi sẽ báo theo dòng độc lập {alternative} khi Catalog {permission_check}"
    else:
        tasks.append(signed_reconciliation(readings))
        ids = " và ".join(r["source_id"] for r in readings)
        notices.append(f"Các dòng dung tích đã ký trên {ids} chưa thống nhất")
        promise = "Tôi sẽ báo khi Catalog làm rõ ghi chú, chốt một dòng đo có nguồn và xác nhận quyền báo số"
    if grant_reviews:
        tasks.append("chọn một quyền " + clearance + ": " + permit_routes(permits, trace_repairs, reviews,
                                                                          pending_scope=bool(questions)))
    else:
        customer_review["conditional_permit_reviews"] = [(name, ref) for name, refs in reviews.items() for ref in refs]
    why = ". ".join(notices)
    customer_review.update(dispute_notice=why, dispute_followup=promise, routed_review=True)
    customer_review.pop("cell_checks", None)
    return None, [(why, ", sau đó ".join(tasks))], []


def dated_measurement_rows(rows, metric, mark, setup, batch, as_of, target, subject, *, permission_basis,
                           authority_rows, grant_reviews, trace_repairs, customer_review, alternative_grant_scope, display_day,
                           cite_reading=False):
    """Bind signed observations to the question before using either their quote or number."""
    valid, rejected, elsewhere, mixed_readings = [], [], [], []
    incomplete_lines = []
    locator_gap = None
    clean_locator_gaps = []
    mass_lines = []
    for row in rows:
        field = norm(row["field"])
        # A signed single value attributed to two different quantities cannot
        # support either quantity. Refer only an observation in the requested scope.
        quantity_names = re.split(r"\s+(?:và|với)\s+|\s*/\s*", field, maxsplit=1)
        mixed = (len(quantity_names) == 2 and [families(name) for name in quantity_names] in
                 ([{"volume"}, {"mass"}], [{"mass"}, {"volume"}]))
        if field != metric and not mixed:
            continue
        ref = source_reference(row)
        if mixed:
            observed = signed_observation(row, field)
            exact = bool(observed and observed[3])
            if not exact:
                # Locate a qualified paper for adjudication. Its extra clause
                # can never be discarded as an equivalent, unqualified reading.
                observed = signed_observation(row, field, allow_notes=True)
            if not observed or scope_levels(row)[-1] != setup:
                continue
            signed, day, lot, reading = observed
            if (signed == "đã" and reading and reading.group(1, 2) == (setup, mark) and lot == batch
                    and civil_day(day) and (" năm " in day) == (" năm " in as_of) and civil_day(day) <= civil_day(as_of)):
                mixed_readings.append((row, reading, exact))
            continue
        if scope_levels(row)[-1] != setup:
            elsewhere.append((row, f"thuộc cấu hình {scope_levels(row)[-1]}"))
            continue
        observation = signed_observation(row, metric)
        if not observation:
            rejected.append((row, "chưa xác minh được kết luận đã ký và phạm vi câu đo",
                             f"đối chiếu kết luận đã ký của {ref} cho {subject}"))
            continue
        signed, day, lot, reading = observation
        if lot != batch:
            elsewhere.append((row, f"ghi đợt {lot.upper()}"))
            continue
        if not reading:
            rejected.append((row, "câu kết luận chưa xác nhận rõ số, đơn vị và điều kiện đo",
                             f"lấy dòng kết luận đã ký ghi đúng vạch và cấu hình trên {ref}"))
            continue
        config, observed_mark, amount, symbol = reading.groups()
        if config != setup or observed_mark != mark:
            elsewhere.append((row, f"đo ở vạch {observed_mark} khi {config}"))
            continue
        if signed != "đã" or not civil_day(day) or (" năm " in day) != (" năm " in as_of) or civil_day(day) > civil_day(as_of):
            elsewhere.append((row, f"chưa có kết luận đã ký có hiệu lực tại {as_of}"))
            continue
        missing = [text for key, text in (("revision","revision"), ("locator","vị trí dòng kết luận"))
                   if not usable_reference(row[key])]
        if SCALES[ALIASES[symbol]][0] == "mass":
            # A locator can authenticate this weight, but can never establish a volume.
            mass_lines.append((row, amount, symbol))
            reason = f"dòng ký ghi khối lượng bằng {symbol}, chưa có dòng ký xác nhận dung tích"
            clearance = f"quyền {permission_basis}" if permission_basis else "quyền dùng số còn hiệu lực cho ngày hỏi"
            task = (f"loại dòng ký ghi {amount} {symbol} trên {ref} khỏi căn cứ báo dung tích. "
                    f"Nếu dùng {row['source_id']}, xin dòng đo riêng đã ký ghi giá trị và đơn vị dung tích hợp lệ, revision và vị trí. "
                    f"Hoặc dùng nguồn đo riêng thay thế hiện hành đã ký, đủ giá trị, đơn vị dung tích, revision và vị trí. "
                    f"Trong cả hai trường hợp, đối chiếu đúng vạch {mark}, cấu hình, đợt và {clearance} trước khi báo")
            rejected.append((row, reason, task))
            continue
        field_value, quote_value, reason = volume_operands(row, amount, symbol)
        if missing or reason:
            detail = " và ".join(missing)
            if field_value is None and quote_value is not None and (
                    reason == INVALID_VOLUME_FIELD_UNIT or number(row["raw_value"]) is None):
                observation = (quote_value, row, amount, symbol)
                if reason == INVALID_VOLUME_FIELD_UNIT and usable_reference(row["revision"]) and not usable_reference(row["locator"]):
                    locator_gap = observation
                incomplete_lines.append(observation)
                why, task, _ = incomplete_line_followup(observation, None, None, permission_basis)
                rejected.append((row, why.removeprefix(f"Trên phiếu {row['source_id']}, "), task))
                continue
            if field_value is not None and quote_value is not None:
                observation = (quote_value, row, amount, symbol)
                incomplete_lines.append(observation)
                if not reason and usable_reference(row["revision"]) and not usable_reference(row["locator"]):
                    locator_gap = observation
                    clean_locator_gaps.append(observation)
                if missing and field_value != quote_value:
                    why, task, _ = incomplete_line_followup(observation, None, None, permission_basis)
                    rejected.append((row, why.removeprefix(f"Trên phiếu {row['source_id']}, "), task))
                    continue
                if len(missing) == 2:
                    rejected.append((row, "dòng đo riêng đã ký còn thiếu revision và vị trí",
                                     f"xác minh revision và vị trí của chính dòng đã ký trên {row['source_id']} · {row['document']}"))
                    continue
            if missing:
                rejected.append((row, "thiếu " + detail, f"bổ sung {detail} trên {ref}"))
            else:
                written_unit = {"ml": "mL", "l": "L"}.get(symbol, symbol)
                rejected.append((row, reason, f"đối chiếu {row['raw_value']} {row['raw_unit']} với {amount} {written_unit} "
                                 f"trên {ref} và lấy bản đính chính đã ký ghi giá trị, đơn vị dung tích, revision và vị trí"))
            continue
        valid.append((field_value, row, amount, ALIASES[symbol]))

    for row, amount, symbol in mass_lines:
        task = mass_line_cell_check(row, amount, symbol, mixed_readings)
        if task:
            customer_review.setdefault("cell_checks", []).append(task)
    values = {v[0] for v in valid}
    # Mixed papers never supply the answer. A matching magnitude doesn't
    # invalidate a separate signed reading. Every unresolved discrepancy stays.
    readings = [v[1] for v in valid]
    issues = [(f"Trên phiếu {r['source_id']}, {reason}", task) for r, reason, task in rejected]
    promises = []
    dispute_lines = [] if len(values) > 1 else None
    excluded = {r["source_id"]: f"{source_reference(r)} ({note}, không dùng cho đợt {batch.upper()} đang hỏi)"
                for r, note in elsewhere}
    bases = readings + [r for _, r, _, _ in incomplete_lines] + [r for r, _, _ in mass_lines] + authority_rows
    single_incomplete = not valid and len(incomplete_lines) == len(rejected) == 1
    release_after_review = []
    if (single_incomplete and not mixed_readings and
            all(not usable_reference(incomplete_lines[0][1][key]) for key in ("revision","locator"))):
        why, task, promise = incomplete_line_followup(incomplete_lines[0], None, None, permission_basis, customer_review)
        issues[0] = (why, task)
        promises.append(promise)
    unbound_reviews = []
    mixed_notes = [(row, reading, None if exact else mixed_note_requirements(row, reading, valid + incomplete_lines, bases,
                                                                            unbound_reviews=unbound_reviews))
                   for row, reading, exact in mixed_readings]
    # A signed mass and a mixed-quantity line are not competing signed volumes.
    # Keep restrictions on the selected reading or its grant in the usual adjudication path.
    only_mass_gaps = bool(mass_lines) and len(mass_lines) == len(rejected)
    detached_notes = all(notes is None or notes == ([], False, [], [], True) for _, _, notes in mixed_notes)
    if mass_lines and not valid and len(incomplete_lines) == 1 and len(rejected) == len(mass_lines) + 1 and detached_notes:
        line, = incomplete_lines
        _, signed, amount, symbol = line
        value, error = documented_volume(signed, amount, symbol)
        cell, signed_value, _ = volume_operands(signed, amount, symbol)
        needs_reconciliation = (cell is not None and signed_value is not None and cell != signed_value
                                and not usable_reference(signed["locator"]))
        if (value is not None and not error) or needs_reconciliation:
            why, task, promise = incomplete_line_followup(line, None, None, permission_basis)
            sid = signed["source_id"]
            if needs_reconciliation:
                if permission_basis:
                    task += f" cùng quyền {permission_basis}"
                promise = (f"Tôi sẽ báo khi Catalog tra vị trí dòng ký trên {sid}, đối soát ô số với dòng ký "
                           "và chốt một giá trị có nguồn, đủ quyền cho ngày hỏi.")
            task += f". Chỉ tìm nguồn đo thay thế nếu Catalog không xác thực được dòng {sid}"
            customer_review.pop("cell_checks", None)
            return None, [(why, task)], [promise]
    if only_mass_gaps and not valid and excluded:
        why, task = issues[0]
        issues[0] = (why, "loại " + "; ".join(excluded.values()) + ". Sau đó " + task)
    # Only an explicitly scoped permit review can be satisfied by selecting another permit.
    # Filter the already-admitted set. A question, a reading restriction or a real discrepancy stays open.
    review_step = "xác nhận đã rà soát trước khi dùng"
    directed_permits = {doc["source_id"] for _, _, notes in mixed_notes if notes for _, doc in notes[2]}
    solely_permits = directed_permits and all(
        notes is None or notes == ([], False, [], [], True) or
        (notes[2] and not (notes[0] or notes[1] or notes[3])
         and all(step == review_step and norm(doc["field"]) == "quyền dùng lại số đo" for step, doc in notes[2]))
        for _, _, notes in mixed_notes)
    independent_permits = grant_reviews.keys() - directed_permits
    permits = {r["source_id"]: r for r in authority_rows if r["source_id"] in grant_reviews or r["source_id"] in trace_repairs}
    # A categorical prohibition never enters the choice of a measurement, even
    # when another instruction on the same document cannot be interpreted.
    prohibitions = {}
    controls_notes = []
    for row, reading, notes in mixed_notes:
        if notes:
            suspended, locate, directed, other, detached = notes
            residual = []
            for clause in other:
                ban = READING_BAN.fullmatch(clause)
                if ban:
                    prohibitions.setdefault(ban[1].upper(), []).append(row)
                else:
                    residual.append(clause)
            notes = suspended, locate, directed, residual, detached
        controls_notes.append((row, reading, notes))
    if valid and (only_mass_gaps or not rejected):
        controls = dispute_controls(controls_notes, bases, readings)
        # Matching, complete records already have a per-document reinstatement
        # path. Route only disagreements, exclusions, or a calibration condition.
        known_bans = prohibitions.keys() <= {r["source_id"] for r in readings}
        if (controls and known_bans and not (prohibitions and controls[2]) and
                (prohibitions or len(values) > 1 or rejected or elsewhere or controls[3] or
                 any(documented_volume(row, *reading.group(3, 4))[0] not in values
                     for row, reading, _ in mixed_readings))):
            routed = scoped_volume_dispute(valid, controls, permits, grant_reviews, trace_repairs, unbound_reviews,
                                          customer_review, target, subject, alternative_grant_scope, elsewhere, setup, batch,
                                          prohibitions)
            if routed is not None:
                return routed
    if prohibitions:
        permit_rows = {r["source_id"]: r for r in authority_rows if norm(r["field"]) == "quyền dùng lại số đo"}
        barred_permits = prohibitions.keys() & permit_rows.keys()
        if barred_permits:
            customer_review["barred_permits"] = barred_permits
        repair_locator = locator_gap if len(incomplete_lines) == len(rejected) == 1 else None
        other_gap = None
        if not valid and len(clean_locator_gaps) == len(rejected) == 2:
            barred = [line for line in clean_locator_gaps if line[1]["source_id"] in prohibitions]
            if len(barred) == 1:
                repair_locator = barred[0]
                other_gap = next(line for line in clean_locator_gaps if line is not repair_locator)
        if not unbound_reviews and (not rejected or only_mass_gaps or repair_locator is not None):
            result = source_ban_followup(valid, controls_notes, prohibitions, permit_rows, grant_reviews, rows,
                                         target, subject, setup, batch, alternative_grant_scope, customer_review,
                                         locator_gap=repair_locator, other_gap=other_gap)
            if result is not None:
                if customer_review.get("checking_linked_reading"):
                    customer_review["other_batch_readings"] = [
                        excluded[row["source_id"]] for row, reason in elsewhere if reason.startswith("ghi đợt ")]
                return result
        why = "; ".join(f"{' và '.join(dict.fromkeys(clause_location(r) for r in docs))} cấm dùng {name}"
                        for name, docs in prohibitions.items())
        task = (why + ". Xác minh vị trí, nội dung và phạm vi các chỉ thị còn lại; chỉ chốt dòng dung tích "
                "độc lập được phép dùng, đã ký đúng vạch, cấu hình và đợt, đủ giá trị, đơn vị, revision và vị trí "
                "cùng quyền báo số đúng ngày")
        customer_review.update(dispute_notice=why, dispute_followup="Tôi sẽ báo khi Catalog xác nhận nguồn độc lập đủ căn cứ và quyền", routed_review=True)
        customer_review.pop("cell_checks", None)
        return None, [(why, task)], []
    # A missing permit changes how to clear the right, not which signed volumes disagree.
    # An unresolved note about a reading still goes through the full review below.
    permit_only_dispute = solely_permits or (not grant_reviews and detached_notes and unbound_reviews)
    if permit_only_dispute and len(values) > 1 and (only_mass_gaps or not rejected):
        origins = {}
        for note_row, _, notes in mixed_notes:
            for _, doc in notes[2] if notes else ():
                origins.setdefault(doc["source_id"], []).append(source_reference(note_row))
        ids = ", ".join(r["source_id"] for r in readings)
        task = signed_reconciliation(readings)
        customer_review.pop("cell_checks", None)
        if not grant_reviews:
            for name, sources in origins.items():
                unbound_reviews.extend((name, source) for source in sources)
            customer_review["conditional_permit_reviews"] = unbound_reviews
            labels = [r["source_id"] for r in readings]
            sources = " và ".join(labels) if len(labels) == 2 else ids
            count = "Hai" if len(labels) == 2 else "Các"
            why = f"{count} dòng dung tích đã ký trên {sources} chưa thống nhất"
            customer_review["dispute_notice"] = why
            return None, [(why, task)], []
        task += ". Với quyền, " + permit_routes(permits, trace_repairs, origins)
        customer_review["routed_review"] = True
        return None, [(f"Các dòng dung tích đã ký trên {ids} chưa thống nhất", task)], [
            f"Tôi sẽ báo sau khi Catalog đối soát {ids}, chốt một giá trị có nguồn và xác nhận quyền dùng cho ngày hỏi."]
    if solely_permits and independent_permits and len(values) == 1 and (only_mass_gaps or not rejected):
        # All remaining permits passed admission. Cite one reproducible authorization.
        customer_review["selected_permit"] = min(independent_permits)
        detached_notes = True
    waiting_on_permit = solely_permits and not grant_reviews and len(values) == 1 and (only_mass_gaps or not rejected)
    if waiting_on_permit:
        # Authority must still be established at the requested date. The note
        # qualifies a named permit, not the independent signed measurement.
        detached_notes = True
        for note_row, _, notes in mixed_notes:
            for _, doc in notes[2] if notes else ():
                unbound_reviews.append((doc["source_id"], source_reference(note_row)))
        customer_review["reading_waits_only_for_permit"] = True
    permit_choice_only = (not rejected and len(permits) > 1 and
                          all(not notes or not (notes[0] or notes[1]) for _, _, notes in mixed_notes))
    stop_with_scope_question = (not rejected and any(n and n[0] for _, _, n in mixed_notes)
                                and any(n and n[3] for _, _, n in mixed_notes))
    if (only_mass_gaps or permit_choice_only or stop_with_scope_question) and valid and not detached_notes and len(values) == 1:
        # Equivalent independent readings can stand on their own when every order
        # names only a different reading. A grant restriction applies across readings.
        stops_only = all(notes is None or notes == ([], False, [], [], True)
                         or (notes[0] and not any(notes[1:4])) for _, _, notes in mixed_notes)
        stopped = {name for _, _, notes in mixed_notes if notes for name in notes[0]}
        if stops_only and stopped <= {r["source_id"] for r in readings}:
            unrestricted = [line for line in valid if line[1]["source_id"] not in stopped]
            if unrestricted:
                valid = unrestricted
                readings = [line[1] for line in valid]
                detached_notes = True
        # When equivalent signed lines share a reviewed grant, picking a different
        # measurement cannot lift that review.
        grant_only_notes = all(
            notes is None or notes == ([], False, [], [], True) or (
                notes[2] and not (notes[0] or notes[1] or notes[3])
                and all(step == "xác nhận đã rà soát trước khi dùng" and doc["source_id"] in permits
                        for step, doc in notes[2])
            ) for _, _, notes in mixed_notes
        )
        if not detached_notes and (len(valid) == 1 or grant_only_notes) and permission_basis:
            routed = signed_basis_review(readings[0], mixed_notes, permits, trace_repairs, permission_basis,
                                         alternative_grant_scope, display_day)
            if routed:
                customer_review.pop("cell_checks", None)
                customer_review["routed_review"] = True
                return None, *routed
    independent_line = bool(valid) and detached_notes and (only_mass_gaps or waiting_on_permit or "selected_permit" in customer_review)
    if independent_line:
        issues.clear()
        customer_review.pop("cell_checks", None)
        if not permission_basis and len(values) == 1:
            customer_review["verified_basis"] = ", ".join(source_reference(r) for r in readings)
    if unbound_reviews and not grant_reviews:
        customer_review["conditional_permit_reviews"] = unbound_reviews
    primary_id = incomplete_lines[0][1]["source_id"] if single_incomplete else None
    shared_reviews = {r["source_id"] for r, _, notes in mixed_notes if notes
                      and any(step == review_step and src["source_id"] == primary_id for step, src in notes[2])}
    grant_directives = {r["source_id"] for r, _, notes in mixed_notes if notes
                        and any(step == review_step and src["source_id"] in grant_reviews for step, src in notes[2])}
    # Reading reviews follow that source. A reviewed permission follows every measurement which uses it.
    joint_grant = bool(shared_reviews and grant_directives and volume_operands(
        incomplete_lines[0][1], incomplete_lines[0][2], incomplete_lines[0][3])[0] is None)
    for mixed_row, reading, notes in mixed_notes:
        if independent_line:
            continue
        if mass_lines and len(mass_lines) == len(rejected) and not valid and notes == ([], False, [], [], True):
            # An intact mixed form with an unrelated note is not a second request for the same missing line.
            _, mixed_error = documented_volume(mixed_row, *reading.group(3, 4))
            if not mixed_error and all(usable_reference(mixed_row[key]) for key in ("revision", "locator")):
                continue
        defer_check = len(shared_reviews) > 1 and mixed_row["source_id"] in shared_reviews
        if single_incomplete and notes and not release_after_review:
            line = incomplete_lines[0]
            if (any(step == "xác nhận đã rà soát trước khi dùng" and target["source_id"] == line[1]["source_id"]
                    for step, target in notes[2])
                    and volume_operands(line[1], line[2], line[3])[0] is None):
                mixed_value, error = documented_volume(mixed_row, *reading.group(3, 4))
                why, task, _ = incomplete_line_followup(line, None if error else mixed_row, mixed_value,
                                                        permission_basis, release_after_review=release_after_review,
                                                        permission_placement=("grant" if joint_grant else
                                                                              "shared" if defer_check else "reading"))
                issues[0] = (why, task)
        if (single_incomplete and len(mixed_readings) == 1
                and (notes is None or notes == ([], False, [], [], True))):
            mixed_value, error = documented_volume(mixed_row, *reading.group(3, 4))
            if not error and (mixed_value == incomplete_lines[0][0] or
                              all(usable_reference(mixed_row[key]) for key in ("revision", "locator"))):
                reason, task, promise = incomplete_line_followup(incomplete_lines[0], mixed_row, mixed_value,
                                                                permission_basis, customer_review)
                issues[0] = (reason, task)
                promises.append(promise)
                continue
        defer_permission = (joint_grant and mixed_row["source_id"] in shared_reviews | grant_directives
                            or bool(release_after_review) and defer_check)
        issue = mixed_reading_issue(mixed_row, reading, notes, valid, mark, dispute_lines, excluded,
                                    permission_basis if len(mixed_readings) == 1 and not rejected else None,
                                    bases, grant_reviews, customer_review, defer_day_check=defer_permission)
        if issue:
            reason, task, promise = issue
            if only_mass_gaps and not valid and (notes is None or notes == ([], False, [], [], True)):
                step = optional_mixed_check(mixed_row, reading, mass_lines)
                if step:
                    customer_review.setdefault("mixed_source_steps", []).append(step)
                    task = ""
            if notes and single_incomplete:
                # A review of the grant is independent of the choice of measurement.
                affected = [src for step, src in notes[2] if step == review_step and src["source_id"] in grant_reviews]
                if affected:
                    for src in affected:
                        customer_review.setdefault("grant_sources", {}).setdefault(src["source_id"], []).append(
                            (source_reference(mixed_row), source_reference(src)))
                    directed_work = " và ".join(f"{step} {source_reference(src)}" for step, src in notes[2])
                    grant_only = f"theo chỉ dẫn trên {source_reference(mixed_row)}, {directed_work} trước khi báo" + DAY_PERMISSION_CHECK
                    if defer_permission:
                        grant_only = grant_only.removesuffix(DAY_PERMISSION_CHECK)
                    if joint_grant:
                        customer_review["joint_grant"] = True
                    if len(affected) == len(notes[2]) and task == grant_only:
                        customer_review.setdefault("grant_only_steps", {})[len(issues)] = task
            issues.append((f"Trên phiếu {mixed_row['source_id']}, {reason}", task))
            if promise and promise not in promises:
                promises.append(promise)
    if dispute_lines is not None:
        choose = ("; chọn một dòng đã ký đo riêng dung tích đúng phạm vi, " if dispute_lines else " ")
        operands = dispute_lines + [documented_value(r) for r in readings]
        issues.append(("Các phiếu hiện hành cùng phạm vi chưa thống nhất",
                       "đối soát " + "; ".join(operands) + choose
                       + "rồi chốt giá trị, đơn vị, revision và vị trí dòng nguồn được dùng; "
                         "chỉ bổ sung chứng từ nếu các dòng đã ký hiện có chưa phân xử được chênh lệch"))
    elif rejected and valid and not independent_line:
        issues.append(("Có thêm phiếu đo cùng phạm vi", "so bản đã làm rõ với " + "; ".join(documented_value(r) for r in readings)))
    elif not issues and not valid:
        why = "; ".join(f"Phiếu {r['source_id']} {note}" for r, note in elsewhere) or "Thiếu kết luận đo hiện hành"
        refs = "; ".join(f"{source_reference(r)} ({note})" for r, note in elsewhere)
        issues.append((why, "lấy phiếu đo đã ký đúng vạch và cấu hình nêu trên, ghi giá trị, đơn vị, revision và vị trí"
                       + (f"; phiếu đã kiểm: {refs}" if refs else "")))
    if issues:
        if release_after_review:
            why, work = issues[-1]
            issues[-1] = (why, "; ".join(filter(None, (work, *release_after_review))))
        return None, issues, promises
    return signed_volume_claim(valid, target, subject, cite_reading=cite_reading or bool(mixed_readings)), [], promises


def signed_volume_claim(valid, target, subject, *, cite_reading):
    readings = [line[1] for line in valid]
    value = valid[0][0] / SCALES[target][1]
    symbol = "mL" if target == "ml" else "L"
    _, row, amount, quote_unit = valid[0]
    source_symbol = "mL" if quote_unit == "ml" else "L"
    operand = dict(row, raw_value=amount, raw_unit=source_symbol)
    c = derived([operand], value, target, None, f"{row['source_id']} × {fmt(SCALES[quote_unit][1] / SCALES[target][1])}")
    c.update(source_ids=[r["source_id"] for r in readings], text=f"{subject}: {fmt(value).replace('.', ',')} {symbol}.")
    c["calculation"]["qualifiers"] = [r["excerpt"] for r in readings]
    if quote_unit != target:
        c["text"] += f" Dòng đo trên {row['source_id']} ghi {amount.replace('.', ',')} {source_symbol}."
    elif cite_reading:
        c["text"] += f" Số đo đã được ký xác nhận trên phiếu {', '.join(c['source_ids'])}."
    c["calculation"]["unit"] = symbol
    return c


class Withdrawal(NamedTuple):
    cell: tuple
    quote: str
    lot: str
    located: bool
    pending_clauses: frozenset
    named_document: str = ""


def register_directive(row):
    return norm(row["raw_value"]) in {"phạm vi căn cứ", "phạm vi nhật ký"} and not row["raw_unit"]


def withdrawal_targets(row, batch, day):
    """Read the actual lot and the two target fields without authorizing a source."""
    if register_directive(row) and norm(row["raw_value"]) == "phạm vi căn cứ":
        rule = re.fullmatch(r"rút ([\w -]+) của đợt (" + ID_TOKEN
                            + r") khỏi căn cứ đo và cấp quyền\. (.+)", norm(row["excerpt"]).rstrip("."))
        if not rule or rule[2] != batch or not usable_reference(row["revision"]):
            return None
        cleared = ("biên bản đã kết thúc rà soát, cho phép dùng các dòng ký độc lập và quyền độc lập còn hiệu lực. "
                   "sổ tham khảo chỉ truy thêm nếu cần chọn nguồn thay")
        named = ""
        pending = frozenset()
        if rule[3] != cleared:
            ref = re.fullmatch(r"phụ lục dẫn đích danh ([\w -]+)\. phải kiểm bản hiện hành, vị trí và dòng dung tích "
                               r"đã ký của chính phiếu này trước khi dùng sổ [\w-]+, quyền [\w-]+ hoặc nguồn thay\. "
                               r"nếu không có dòng ký thì cần kết luận bằng văn bản của catalog cho phép dùng căn cứ độc lập\. "
                               r"chỉ đối soát khi hai dòng đủ căn cứ còn lệch sau quy đổi", rule[3])
            if not ref:
                return None
            pending = frozenset({"annex", "minutes", "permission", "journal", "supplement_validity"})
            named = ref[1]
        return Withdrawal((rule[1],), rule[1], batch, usable_reference(row["locator"]), pending, named)
    if register_directive(row):
        prefix = re.fullmatch(r"(" + DAY + r"), rút kết luận ([\w -]+) của đợt (" + ID_TOKEN
                              + r") khỏi căn cứ đo và cấp quyền\. (.+)", norm(row["excerpt"]).rstrip("."))
        if not prefix or prefix[3] != batch or not usable_reference(row["revision"]):
            return None
        issued = civil_day(prefix[1])
        if not issued or (" năm " in day) != (" năm " in prefix[1]) or issued > civil_day(day):
            return None
        confirmed = ("phụ lục đã đối chiếu xong. cho dùng các dòng dung tích đã ký đúng phạm vi và quyền độc lập còn hiệu lực. "
                     "phiếu tham khảo nếu có chỉ được truy thêm khi cần chọn nguồn thay")
        pending = frozenset()
        named = ""
        if prefix[4] != confirmed:
            suffix = r"quyền báo số hoặc nguồn thay cho đợt " + re.escape(batch)
            specific = re.fullmatch(r"biên bản dẫn đích danh ([\w -]+)\. catalog phải tra phụ lục và biên bản để xác thực "
                                    r"chứng từ này trước khi cho dùng nhật ký [\w-]+, " + suffix, prefix[4])
            generic = re.fullmatch(r"chờ xác định phiếu đo bổ sung mà biên bản dẫn\. trước khi dùng nhật ký [\w-]+, "
                                   + suffix + r", catalog phải đối chiếu phụ lục và biên bản để xác định phiếu, phạm vi và hiệu lực", prefix[4])
            if not (specific or generic):
                return None
            named = specific[1] if specific else ""
            pending = frozenset({"annex", "minutes", "permission", "journal", "supplement_validity"})
        return Withdrawal((prefix[2],), prefix[2], batch, usable_reference(row["locator"]), pending, named)
    name = " ".join(scope_levels(row)[:2])
    match = re.fullmatch(
        rf"({DAY}), catalog rút kết luận ([\w-]+) cho {re.escape(name)}, (?:đợt|lô) {re.escape(batch)}\. "
        r"không được sử dụng kết luận \2 hoặc lấy nó làm căn cứ cấp quyền báo số\. chỉ thị này vẫn còn hiệu lực\.?",
        norm(row["excerpt"]))
    verb = "dừng"
    lot = batch
    pending = set()
    if not match:
        # Peel only complete, attributed pending clauses. Unrecognized text stays
        # in the operative statement and fails its full-match below.
        sentences = re.split(r"\. |(?<=\?) ", norm(row["excerpt"]).removesuffix("."))
        clause_types = {"chờ phân xử cả các giấy phép khác": "permission", "chờ phân xử cả nhật ký đo": "journal",
                        "chưa thống nhất phạm vi phụ lục": "annex",
                        "phạm vi riêng chưa xác định theo biên bản khác": "minutes",
                        "biểu mẫu đã đổi; hiệu lực chưa rõ": "form_effectivity",
                        "chờ kiểm hiệu lực của phiếu đo bổ sung": "supplement_validity",
                        "chưa xác định quyền với hồ sơ còn lại": "remaining_records"}
        unresolved_order = re.compile(r"(?:văn bản còn có một |có một )?lệnh mới chưa xác định (?:được )?đối tượng")
        pending_attachment = re.compile(r"trưởng ca (?:còn|đang) kiểm (?:hồ sơ|tài liệu) đính kèm")
        returned_document = re.compile(r"trưởng ca đã trả lại (?:một )?(?:hồ sơ|tài liệu) chưa rõ nội dung")
        return_question = re.compile(r"trưởng ca có trả lại (?:hồ sơ|tài liệu) (?:hay )?không\?")
        package_return = re.compile(r"thủ kho đã trả lại (?:một )?(?:hộp đựng|thùng đựng)")
        while sentences:
            suffix = sentences[-1]
            if suffix in clause_types:
                pending.add(clause_types[suffix])
            elif unresolved_order.fullmatch(suffix):
                pending.add("order_target")
            elif pending_attachment.fullmatch(suffix):
                pending.add("attachment_review")
            elif returned_document.fullmatch(suffix):
                pending.add("returned_document")
            elif return_question.fullmatch(suffix):
                pending.add("return_question")
            elif package_return.fullmatch(suffix):
                # A physical container is not a measurement or a permission document.
                pass
            else:
                break
            sentences.pop()
        if pending.intersection({"order_target", "form_effectivity", "attachment_review", "supplement_validity"}) and not {"annex", "minutes", "permission", "journal"} <= pending:
            return None
        if pending.intersection({"returned_document", "return_question"}) and not {"minutes", "permission", "journal"} <= pending:
            return None
        if {"returned_document", "return_question"} <= pending:
            return None
        match = re.fullmatch(rf"từ ({DAY}), rút kết luận ([\w-]+) của (?:đợt|lô) ({ID_TOKEN})\. "
                             r"không dùng \2 để xác lập số đo hoặc làm căn cứ cấp quyền báo số\.?", ". ".join(sentences))
        verb = "rút"
        if match:
            lot = match[3]
    if (not match or row["raw_unit"] or not usable_reference(row["revision"])
            or (" năm " in match[1]) != (" năm " in day) or not civil_day(match[1])
            or not civil_day(day) or civil_day(match[1]) > civil_day(day)):
        return None
    raw = norm(row["raw_value"])
    if raw == verb + " hết":
        cell = ()
    else:
        parsed = re.fullmatch(verb + r" ([\w-]+(?: hoặc [\w-]+)*)", raw)
        if not parsed:
            return None
        cell = tuple(parsed[1].split(" hoặc "))
        if cell != (match[2],):
            identifiers = re.findall(r"(?<![\w-])[A-Z][A-Z0-9_-]*(?![\w-])", row["raw_value"] + " " + row["excerpt"])
            if not {*cell, match[2]} <= {norm(i) for i in identifiers}:
                return None
    return Withdrawal(cell, match[2], lot, usable_reference(row["locator"]), frozenset(pending))


DIRECT_READING = re.compile(r"(?:phép đo được thực hiện|đã đo) trực tiếp(?: tại bàn (?:cân đong|kiểm|đo))? và ký từ sổ đo riêng")
DIRECT_PERMISSION = re.compile(r"(?:quyết định|văn bản cấp quyền) dựa trên biên bản thẩm tra (?:riêng|độc lập) của người cấp quyền")
NAMED_ORIGIN = {
    DIRECT_READING: "người đo dùng bình chuẩn riêng và sổ thí nghiệm",
    DIRECT_PERMISSION: "người cấp quyền ký từ hồ sơ thẩm định riêng,",
}
SIGNING_LOG = re.compile(r"\. nhật ký bàn giao xác nhận quyết định này được ký sau khi đã nhận "
                         r"và đối chiếu lệnh ([\w-]+) cùng ngày\.?$")


def title_sources(row):
    # Read explicit *identifiers* only. Free text in a title cannot certify provenance.
    match = re.fullmatch(r"(.+?) (?:theo|dẫn|dựa trên) ([A-Z][A-Z0-9_-]*(?: và theo [A-Z][A-Z0-9_-]*)*)",
                         row["document"].strip())
    if match:
        return norm(match[1]), tuple(norm(s) for s in match[2].split(" và theo "))
    return norm(row["document"]), ()


def independent_statement(row, withdrawn, evidence, named_origins=None, *, conditional_links=()):
    """A positive provenance statement qualifies only the operative sentence on this record."""
    text = norm(row["excerpt"]).rstrip(".")
    statement, sep, basis = text.rpartition(". ")
    title = norm(row["document"])
    link = re.fullmatch(r"(.+?) (?:theo|dẫn|dựa trên) ([\w-]+)", title)
    if not re.search(r"\b(?:theo|dẫn|dựa trên)\b", title) and not any(contains(title, code) for code in withdrawn):
        # Provenance can be stated before the measurement or after the grant.
        # The operative text must still pass the scope, signature, unit and date checks.
        provenance = ("đo theo bộ chuẩn riêng, độc lập với " if evidence is DIRECT_READING else "thẩm tra độc lập với ")
        if basis.startswith(provenance) and basis[len(provenance):] in withdrawn and not any(
                contains(statement, code) for code in withdrawn):
            return statement
        if evidence is DIRECT_READING:
            direct = re.fullmatch(r"(" + DAY + r"), catalog ký dòng đo trực tiếp bằng bộ chuẩn riêng, độc lập với ([\w -]+): (.+)", text)
            if direct and direct[2] in withdrawn and not any(contains(direct[3], code) for code in withdrawn):
                return f"{direct[1]}, catalog ký dòng đo trực tiếp: {direct[3]}"
            if re.match(rf"{DAY}, catalog ký dòng kiểm độc lập: ", text) and not any(contains(text, code) for code in withdrawn):
                return text
        elif basis.startswith("ký từ thẩm định độc lập với ") and basis.removeprefix("ký từ thẩm định độc lập với ") in withdrawn:
            if not any(contains(statement, code) for code in withdrawn):
                return statement
    if conditional_links:
        prefix, references = title_sources(row)
        if set(references).intersection(conditional_links) and not set(references).intersection(withdrawn):
            title = prefix
        elif not references and link and link[2] in conditional_links and link[2] not in withdrawn:
            title = link[1]
    named = re.fullmatch(re.escape(NAMED_ORIGIN[evidence]) + r" độc lập với ([\w-]+)", basis)
    if (not sep or not (evidence.fullmatch(basis) or named and named[1] in
                        (withdrawn if named_origins is None else named_origins))
            or re.search(r"\b(?:theo|dẫn|dựa trên)\b", title)
            or any(contains(title + " " + statement, code) for code in withdrawn)):
        return None
    return statement


def conditional_annex_comparison(readings=(), *, difference_ml=None):
    if readings:
        task = signed_reconciliation(readings, conditional=True, difference_ml=difference_ml)
    else:
        task = "đối soát một lần rồi chốt một nguồn ký, giá trị, đơn vị, revision và vị trí"
    return ("Chỉ khi hai dòng dung tích đã ký đều hiện hành, đúng phạm vi, được phép dùng "
            f"và còn lệch sau quy đổi, Catalog mới {task}.")


def verified_countercheck(record, directive, rule, proof, result, mark, setup, batch, subject):
    """The named annex verifies a reading; it cannot supply a missing sales permit."""
    if (len(proof["readings"]) != 1 or not proof["permit"] or not result[0] or result[1]
            or record["state"] != "current" or norm(record["field"]) not in {"dung tích đối chứng", "thể tích đối chứng"}):
        return None
    reading, = proof["readings"]
    permit = proof["permit"]
    ids = re.escape(norm(reading["source_id"])), re.escape(norm(permit["source_id"]))
    if not re.search(r"trước khi dùng sổ " + ids[0] + ", quyền " + ids[1] + " hoặc nguồn thay", norm(directive["excerpt"])):
        return None
    signed = re.fullmatch(r"dòng dung tích hiện hành do catalog ký theo phép đo độc lập với " + re.escape(rule.quote)
                          + " cho vạch " + re.escape(mark) + ", " + printed_identity(record) + ", đợt " + re.escape(batch)
                          + ", khi " + re.escape(setup) + rf": (\d+(?:[.,]\d+)?) ({UNIT_RE})\. đã đối chiếu phụ lục, "
                          + "xác thực đúng vị trí dòng ký là điều kiện cuối để dùng sổ " + ids[0] + r" và quyền ([\w-]+)"
                          + r"\.?", norm(record["excerpt"]))
    if not signed:
        return None
    value, _, reason = volume_operands(record, signed[1], signed[2])
    if reason:
        return None
    missing = [label for key, label in (("revision", "revision"), ("locator", "vị trí"))
               if not usable_reference(record[key])]
    work = []
    mismatch = signed[3] != norm(permit["source_id"])
    source = record["source_id"]
    reference = f"{source} bản {record['revision']}" if usable_reference(record["revision"]) else source
    if missing:
        work.append(f"tra {' và '.join(missing)} của dòng {reference} đã ký {record['raw_value']} {record['raw_unit']}")
    if mismatch:
        work.append(f"xác thực hoặc bổ sung kết luận bằng văn bản của Catalog cho phép dùng dòng {reading['source_id']} "
                    f"với quyền {permit['source_id']} hoặc quyền thay độc lập, đúng phạm vi, còn hiệu lực sau lệnh dừng. "
                    f"Kết luận tại {source_reference(record)} dẫn quyền {signed[3].upper()}")
    measured, _, _ = volume_operands(reading, reading["raw_value"], norm(reading["raw_unit"]))
    unresolved = bool(work)
    if value != measured and not unresolved:
        work.append(signed_reconciliation([reading, record]))
    if work:
        steps = " rồi ".join(work)
        keep = f"Giữ dòng {source_reference(reading)} và quyền {source_reference(permit)} theo điều kiện trên {source_reference(directive)}."
        later = ""
        if unresolved and value != measured:
            difference = fmt(abs(value - measured) / SCALES["ml"][1]).replace(".", ",")
            later = " " + conditional_annex_comparison([reading, record], difference_ml=difference)
        if mismatch:
            why = (f"Dòng đối chứng trên {reference} đã ký. Kết luận dẫn quyền {signed[3].upper()}, "
                   f"còn quyền cần dùng là {permit['source_id']}.")
            follow = "Tôi sẽ báo khi Catalog xác thực kết luận áp dụng cho đúng quyền hoặc quyền thay đủ căn cứ."
            if missing:
                why += f" Dòng ký còn thiếu {' và '.join(missing)}."
                follow = (f"Tôi chỉ báo sau khi Catalog xác thực {' và '.join(missing)} của dòng ký trên {reference} "
                          f"và xác nhận kết luận áp dụng cho quyền {permit['source_id']} hoặc quyền thay đủ căn cứ.")
        elif missing:
            why = f"Dòng dung tích đối chứng trên {reference} đã ký, còn thiếu {' và '.join(missing)}."
            follow = "Tôi sẽ báo sau khi Catalog xác thực " + " và ".join(missing) + " của dòng ký."
        else:
            why = "Số đo trên hai dòng dung tích đã ký còn lệch sau quy đổi."
            follow = f"Catalog sẽ đối soát một lần rồi tôi báo theo quyền {permit['source_id']} khi đã chốt dòng dùng được."
        if unresolved and value != measured:
            conversion = " sau quy đổi" if missing and mismatch else ""
            follow += f" Nếu hai dòng đủ căn cứ còn lệch{conversion}, Catalog sẽ đối soát một lần trước khi báo."
        claims, gaps = gap("catalog_owner", why, f"{subject}. {keep} Catalog cần {steps}.{later}",
                           f"{subject}. {keep} Sales chỉ báo sau khi Catalog {steps}.{later}")
        gaps[0][1]["customer_followup"] = follow
        return claims, gaps
    claim, = result[0]
    claim["source_ids"].extend([directive["source_id"], record["source_id"]])
    claim["text"] += f" Đã xác thực phụ lục {directive['source_id']} tại dòng đối chứng {source_reference(record)}."
    return result


def withdrawn_volume(rows, directives, docs, metric, mark, setup, batch, day, target, subject, *, records):
    pairs = [(r, withdrawal_targets(r, batch, day)) for r in directives]
    if any(not pair for _, pair in pairs):
        return gap("catalog_owner", "Chưa xác minh được phạm vi chỉ thị rút nguồn.",
                   f"Đối chiếu chỉ thị với SKU, đợt và ngày áp dụng cho {subject}.",
                   f"Chỉ báo {subject} khi phạm vi chỉ thị, dòng đo và quyền áp dụng đã được xác minh.")
    for row, rule in pairs:
        if register_directive(row) and not rule.located:
            return gap("catalog_owner", "Thiếu vị trí điều khoản rút nguồn.",
                       f"Tra vị trí điều khoản trên {row['source_id']} bản {row['revision']} cho {subject}.",
                       f"Chỉ báo {subject} sau khi xác thực điều khoản, dòng đo và quyền sử dụng đúng phạm vi.")
    confirmed = {p.quote for _, p in pairs if p.cell == (p.quote,) and p.lot == batch and p.located}
    possible = {code for _, p in pairs for code in (*p.cell, p.quote)}
    notes = []
    for row, p in pairs:
        if p.cell == (p.quote,) and p.lot == batch and p.located and not p.pending_clauses:
            continue
        note = (f"{source_reference(row)}: ô ghi " + (" hoặc ".join(i.upper() for i in p.cell) or "rút hết")
                + f", trích đoạn ghi {p.quote.upper()}")
        if p.lot != batch:
            note += f" cho đợt {p.lot.upper()}, khách hỏi {batch.upper()}"
        if not p.located:
            note += "; bổ sung vị trí điều khoản trên phiếu này"
        notes.append(note)
    traced = [row for row, p in pairs if p.located and p.lot == batch]
    args = rows, traced, docs, metric, mark, setup, batch, day, target, subject
    result = volume_under_withdrawals(*args, possible, possible, confirmed, notes)
    # Pending clauses produce a handoff only. Compare both interpretations before
    # identifying the otherwise usable measurement and permission.
    if any(p.pending_clauses for _, p in pairs):
        proof = {}
        volume_under_withdrawals(*args, possible, possible, confirmed, notes, proof=proof)
        alternative = {}
        volume_under_withdrawals(*args, confirmed, possible, confirmed, notes, proof=alternative)
        if len(pairs) == 1 and norm(pairs[0][0]["raw_value"]) == "phạm vi căn cứ":
            directive, rule = pairs[0]
            reference = [r for r in records if r["sku"] == directive["sku"]
                         and norm(r["scope"]) == norm(directive["scope"])
                         and norm(r["document"]) == rule.named_document]
            if len(reference) == 1:
                resolved = verified_countercheck(reference[0], directive, rule, proof, result, mark, setup, batch, subject)
                if resolved:
                    return resolved
            steps = [f"Tra {rule.named_document.upper()} được dẫn trên {source_reference(directive)}."]
            fallback = "Nếu thiếu dòng ký, cần kết luận bằng văn bản của Catalog cho phép dùng căn cứ độc lập."
            for record in sorted(reference, key=lambda r: r["source_id"]):
                ref = source_reference(record)
                if record["state"] == "superseded":
                    steps.append(f"Loại {ref} đã bị thay thế. Tìm revision hiện hành của {record['source_id']}, "
                                 "xác thực vị trí và dòng dung tích đã ký trên revision đó.")
                unit = units(record["raw_unit"])
                if unit and SCALES[unit[0]][0] != "volume":
                    steps.append(f"Loại ô {record['raw_value']} {record['raw_unit']} khỏi phép so dung tích.")
                elif norm(record["excerpt"]).rstrip(".") == "ô in sẵn là trị số tham khảo. không có dòng đo dung tích được ký xác nhận":
                    steps.append(f"Ô tham khảo {record['raw_value']} {record['raw_unit']} chưa ký, loại khỏi phép so dung tích.")
                if record["state"] == "superseded":
                    continue
                if not usable_reference(record["locator"]):
                    steps.append(f"Tra vị trí và xác thực dòng dung tích đã ký trên bản hiện hành của {ref}.")
                else:
                    steps.append(f"{ref} là vị trí của trường “{record['field']}” ghi {record['raw_value']} {record['raw_unit']}. "
                                 "Tìm dòng dung tích hiện hành "
                                 f"đã ký trong {record['document']}. Nếu tìm thấy, xác thực và ghi revision cùng vị trí thực tế của dòng ký.")
                    fallback = (f"Nếu vẫn thiếu dòng ký, xin kết luận bằng văn bản của Catalog theo {directive['source_id']} "
                                "cho phép dùng căn cứ độc lập trước khi báo số.")
            steps.append(fallback)
            steps.append(conditional_annex_comparison())
            work = " ".join(steps)
            if not proof["conflict"] and len(proof["readings"]) == 1:
                work += f" Giữ dòng đo {source_reference(proof['readings'][0])} nếu phụ lục cho phép."
            if proof["permit"]:
                work += f" Giữ quyền {source_reference(proof['permit'])} nếu phụ lục cho phép."
            # Preserve any additional unresolved measurement or authorization work.
            if result[1] and (not proof["readings"] or proof["conflict"] or not proof["permit"]):
                work += " " + " ".join(task["action"] for _, task in result[1])
            return gap("catalog_owner", f"Phụ lục trên {directive['source_id']} còn yêu cầu xác thực {rule.named_document.upper()}.",
                       f"{subject}. {work}", f"Trước khi Sales báo {subject}, Catalog cần hoàn tất các điều kiện sau. {work}")
        if len(pairs) == 1 and pairs[0][1].lot == batch and pairs[0][1].cell:
            issue = pending_clause_ticket(*pairs[0], proof, alternative, subject, day, mark, records)
            if issue:
                return issue
        if (len(pairs) == 1 and pairs[0][1].lot == batch and pairs[0][1].cell and
                pairs[0][1].pending_clauses == {"permission"} and len(proof["readings"]) == 1 and
                proof["readings"] == alternative["readings"] and proof["permit"]):
            directive, _ = pairs[0]
            reading, = proof["readings"]
            permit = proof["permit"]
            dr = directive["source_id"] + " bản " + directive["revision"]
            check = f"xác minh vị trí và nội dung điều khoản trên {dr} để biết có ràng buộc {permit['source_id']} hay không"
            path = (f"Nếu điều khoản không ràng buộc {permit['source_id']}, dùng {reading['source_id']}/{permit['source_id']}. "
                    f"Nếu có, chỉ báo khi được xác nhận dùng lại {permit['source_id']} hoặc có quyền thay đúng phạm vi "
                    f"cho {day}{proof['stop']}, đủ revision và vị trí.")
            work = f"Giữ dòng đo {source_reference(reading)}; {check}. {path}"
            claims, gaps = gap("catalog_owner", f"Chưa rõ điều khoản về các giấy phép khác trên {dr} có ràng buộc "
                               f"{permit['source_id']} hay không.", f"{subject}. {work}", f"{subject}. {work}")
            gaps[0][1]["customer_followup"] = (f"Tôi sẽ giữ dòng đo {reading['source_id']} và báo khi Catalog "
                                              f"xác nhận quyền dùng số cho {day}.")
            return claims, gaps
        domains = set().union(*(p.pending_clauses for _, p in pairs))
        pending = " và ".join(label for key, label in (("permission", "quyền báo số"), ("journal", "nhật ký đo"),
                                                       ("annex", "phạm vi phụ lục"), ("minutes", "biên bản được dẫn"),
                                                       ("remaining_records", "các hồ sơ còn lại"),
                                                       ("order_target", "đối tượng của lệnh mới"),
                                                       ("form_effectivity", "hiệu lực biểu mẫu đã đổi"),
                                                       ("attachment_review", "hồ sơ đính kèm trưởng ca đang kiểm"),
                                                       ("supplement_validity", "hiệu lực của phiếu đo bổ sung"),
                                                       ("returned_document", "tài liệu trưởng ca đã trả lại"),
                                                       ("return_question", "việc trưởng ca có trả tài liệu hay không")) if key in domains)
        return gap("catalog_owner", f"Chưa rõ phạm vi của điều khoản đang chờ phân xử về {pending}.",
                   f"{subject}. Xác minh điều khoản, dòng đo và giấy phép áp dụng.",
                   f"Chỉ báo {subject} khi đã xác minh dòng đo và quyền đúng phạm vi sau khi làm rõ điều khoản.")
    if not notes:
        if not result[0] and len(pairs) == 1 and register_directive(pairs[0][0]):
            # Historical readings explain the missing basis. They never enter the calculation.
            origin = pairs[0][1].quote
            for archived in records:
                if (archived["state"] != "superseded" or archived["sku"] != pairs[0][0]["sku"]
                        or norm(archived["scope"]) != norm(pairs[0][0]["scope"])
                        or not (norm(archived["field"]) == metric or
                                (not metric and dated_volume_field(archived)))):
                    continue
                statement = independent_statement(archived, {origin}, DIRECT_READING)
                if not statement:
                    continue
                obs = signed_observation(dict(archived, excerpt=statement), "dung tích")
                if obs and obs[3] and obs[2] == batch and obs[3][2] == mark:
                    for _, task in result[1]:
                        exclusion = f" Loại {source_reference(archived)} vì bản đo này đã bị thay thế."
                        task["action"] += exclusion
                        task["resume_condition"] += exclusion
        return result
    # The selected evidence must survive either target, and must not conceal a competing
    # signed reading that could still be usable under the other interpretation.
    uncertain = possible - confirmed
    if not any(norm(r["source_id"]) in uncertain for r in directives):
        proof = {}
        broad = volume_under_withdrawals(*args, confirmed, possible, confirmed, notes, proof=proof)
        narrow_claims, _ = result
        broad_claims, _ = broad
        open_scope = any(not p.cell for _, p in pairs)
        if not open_scope and narrow_claims and broad_claims and (
                narrow_claims[0]["calculation"]["result"] == broad_claims[0]["calculation"]["result"]):
            return result
        if len(pairs) == 1:
            issue = withdrawal_followup(subject, notes[0], pairs[0][1], proof, day, batch, mark)
            if issue:
                return issue
        if not open_scope and not narrow_claims and not broad_claims:
            return result
    trace = "; ".join(notes)
    return gap("catalog_owner", "Chưa báo dung tích vì hai trường trên chỉ thị không thống nhất về nguồn bị rút.",
               f"{subject}. Đối chiếu đích rút trên {trace}. Kiểm các dòng đo hoặc quyền dựa vào nguồn liên quan.",
               f"Sales báo {subject} khi Catalog chốt đúng đích trên {trace} và xác nhận dòng đo, quyền "
               "còn dùng được đúng phạm vi, các dòng đo cùng phạm vi đã thống nhất.")


def cited_annex_handoff(row, directive, reading, missing, right, expiry, subject, day, stop, mark, wrong_mark,
                       *, second_reading=None, conflict=False, excluded_measurements=(), unlocated_cells=()):
    """Request evidence for each affected leg. A pending clause can never authorize delivery."""
    rid = reading["source_id"]
    pid = right["source_id"] if right else None
    dr = f"{row['source_id']} bản {row['revision']}"
    remaining = "remaining_records" in directive.pending_clauses
    unknown_target = "order_target" in directive.pending_clauses
    form_changed = "form_effectivity" in directive.pending_clauses
    attachment = "attachment_review" in directive.pending_clauses
    returned = "returned_document" in directive.pending_clauses
    question = "return_question" in directive.pending_clauses
    supplement = "supplement_validity" in directive.pending_clauses
    document = "phụ lục" if "annex" in directive.pending_clauses else "điều khoản"
    candidates = f"{rid}, {pid}" if pid and not (expiry or wrong_mark) else f"{rid}, quyền mới"
    check = (f"Đọc {document} tại {source_reference(row)}" if directive.located else
             f"Tra vị trí {document} trên {dr}")
    check += f" và đối chiếu biên bản được dẫn. Xét riêng nhật ký {rid} và điều khoản quyền báo số."
    if remaining and not (form_changed or attachment or returned or question or supplement):
        check += (f" Làm rõ mệnh đề về các hồ sơ còn lại có ràng buộc {candidates} hoặc nguồn thay "
                  "đang xét hay không; chỉ dùng chứng từ khi đã xác nhận được phép sử dụng.")
    if unknown_target:
        check += (f" Xác định đối tượng của lệnh mới: {candidates} hay nguồn thay. "
                  "Giữ chứng từ còn dùng được, chỉ xử lý phần bị ràng buộc.")
    if form_changed:
        check += (f" Xác định biểu mẫu nào đã đổi, thời điểm có hiệu lực và việc đổi mẫu có ràng buộc "
                  f"{candidates} hoặc nguồn thay cho {day} hay không. Chỉ xử lý chứng từ bị ảnh hưởng.")
    if attachment or returned or question:
        right_to_check = f"quyền {pid}" if pid and not (expiry or wrong_mark) else "quyền mới"
        affected_records = f"nhật ký {rid}, {right_to_check} hoặc nguồn thay"
    if attachment:
        check += (f" Tra hồ sơ đính kèm mà trưởng ca đang kiểm. Xác định việc kiểm ràng buộc "
                  f"chứng từ nào trong số sau cho {day}: {affected_records}. Chỉ xử lý chứng từ bị ảnh hưởng.")
    if returned:
        check += (f" Xác định tài liệu nào trưởng ca đã trả lại, nội dung và phạm vi của tài liệu đó. "
                  f"Làm rõ việc trả lại ảnh hưởng thế nào tới {affected_records} cho {day}.")
    if question:
        check += (f" Xác nhận trưởng ca có trả tài liệu hay không. Nếu có, xác định tài liệu và ảnh hưởng "
                  f"tới {affected_records}; nếu không, chỉ đối chiếu các ràng buộc về nhật ký và quyền.")
    if supplement:
        check += (f" Xác định phiếu đo bổ sung được dẫn, phạm vi và hiệu lực của phiếu cho {day}; "
                  f"làm rõ ảnh hưởng tới {candidates} hoặc nguồn thay trước khi chọn dòng đo.")
        for line in excluded_measurements:
            check += f" Loại {line} khỏi phép so dung tích ở vạch {mark}."
        against = rid if second_reading is None else f"{rid} và {second_reading['source_id']}"
        for cell in unlocated_cells:
            named = directive.named_document.split()[-1:] == [norm(cell.code)]
            check += " " + cell.catalog_note(row["source_id"], against, named=named)
        if directive.named_document:
            check += f" Biên bản dẫn đích danh {directive.named_document.upper()}; xác thực chính chứng từ được dẫn."
    trace = " và ".join(missing)
    ref = rid if "revision" in missing else f"{rid} bản {reading['revision']}"
    if "vị trí" not in missing:
        ref += f" tại {reading['locator']}"
    if missing:
        reading_step = (f"Xác thực {trace} dòng ký trên {ref} và quyền dùng nhật ký. Nếu không xác thực được "
                        f"{trace} hoặc nhật ký bị hạn chế, có thể chọn dòng thay đã ký đúng phạm vi, đủ truy vết và được phép dùng.")
    else:
        reading_step = (f"Giữ dòng ký trên {source_reference(reading)} nếu nhật ký được phép dùng; "
                        "nếu bị hạn chế, xác nhận được dùng lại hoặc chọn dòng thay đã ký đủ căn cứ.")
    reconciliation = ""
    if supplement:
        if second_reading is None or conflict:
            reconciliation = ("Chỉ đối soát một lần nếu hai dòng đã ký cùng phạm vi, đều được phép dùng "
                              "và còn lệch sau quy đổi đơn vị; chốt một giá trị cùng nguồn trước khi báo.")
        if second_reading is not None:
            lines = " và ".join(f"{source_reference(r)} ({r['raw_value']} {r['raw_unit']})"
                                for r in (reading, second_reading))
            reading_step = f"Kiểm dòng nào được phép dùng trong hai dòng {lines}."
            if not conflict:
                reading_step += " Hai dòng ghi cùng dung tích sau quy đổi; chọn một dòng đủ căn cứ."
    if wrong_mark:
        recorded = f"{pid} bản {right['revision']} tại {right['locator']}"
        limit = (f"chỉ mở vạch {wrong_mark} và đã hết hiệu lực sau {expiry}" if expiry else
                 f"còn trong thời hạn cho {day} nhưng chỉ mở vạch {wrong_mark}")
        right_step = (f"{recorded} {limit}. "
                      f"Lấy quyền mở lại vạch {mark} đúng phạm vi cho {day}, cấp{stop}.")
    elif not right:
        right_step = (f"Hồ sơ thiếu văn bản mở lại. Lấy văn bản cho phép báo số đúng phạm vi cho {day}, cấp{stop}. "
                      f"Xác thực văn bản theo {dr} nếu thuộc diện rà soát.")
    elif expiry:
        right_step = (f"{pid} đã hết hiệu lực sau {expiry}. Lấy quyền mới đúng phạm vi cho {day}, cấp{stop}. "
                      f"Kiểm quyền mới theo điều khoản trên {dr} nếu thuộc diện rà soát.")
    elif supplement:
        timing = f" và được cấp{stop}" if stop else ""
        right_step = (f"Chỉ báo số khi điều khoản {dr} cho phép dùng quyền {pid} hoặc quyền thay đã xác thực; "
                      f"quyền được chọn phải đúng phạm vi, có hiệu lực cho {day}{timing}.")
    else:
        right_step = (f"Với cả hai đường đo, dùng {pid} khi điều khoản trên {dr} cho phép, hoặc xác thực "
                      f"quyền thay đủ căn cứ cho {day}{stop}.")
    if wrong_mark:
        reason = (f"{pid} bản {right['revision']} {limit}. "
                  f"Với vạch {mark}, cần kiểm quyền dùng nhật ký {rid} theo phụ lục {dr} và biên bản được dẫn, "
                  f"đồng thời lấy quyền mở lại đúng vạch cho {day}{stop}.")
    elif not right:
        reason = (f"Hồ sơ thiếu văn bản mở lại cho {day}{stop}. Cần đối chiếu phụ lục trên {dr} và biên bản được dẫn "
                  f"để biết nhật ký {rid} có được dùng, đồng thời lấy quyền cho đúng vạch, cấu hình và đợt đang hỏi.")
    elif expiry:
        reason = (f"{pid} đã hết hiệu lực sau {expiry}. Cần kiểm nhật ký {rid} theo phụ lục trên {dr} và "
                  f"biên bản được dẫn, đồng thời xin quyền mới cho {subject}, cấp{stop}.")
    else:
        reason = (f"Phải đối chiếu phụ lục trên {dr} với biên bản được dẫn để biết nhật ký {rid} có được dùng "
                  f"và quyền {pid} có áp dụng cho {day} hay không.")
    if remaining and not (unknown_target or form_changed or attachment or returned):
        reason += f" Cần làm rõ điều khoản về các hồ sơ còn lại áp dụng cho {candidates} hay cả nguồn thay."
    if unknown_target:
        reason += f" Lệnh mới chưa rõ đối tượng; cần xác định ảnh hưởng tới {candidates} và nguồn thay đang xét."
    if form_changed:
        form_notice = f"{dr} ghi biểu mẫu đã đổi, hiệu lực chưa rõ."
        if right and not (expiry or wrong_mark or unknown_target):
            reason = (f"{form_notice} Cần đối chiếu phụ lục và biên bản được dẫn để biết nhật ký {rid}, "
                      f"quyền {pid} hoặc nguồn thay nào còn dùng được cho {day}.")
        else:
            reason += f" {form_notice} Cần xác minh ảnh hưởng tới {candidates} hoặc nguồn thay cho ngày hỏi."
    if attachment or returned or question:
        state = "trưởng ca đang kiểm hồ sơ đính kèm" if attachment else ""
        if returned:
            state += (" và " if state else "") + "trưởng ca đã trả lại một tài liệu chưa rõ nội dung"
        lookup = "xác định tài liệu đã trả lại và làm rõ ảnh hưởng" if returned else "biết việc kiểm ảnh hưởng thế nào"
        if attachment and returned:
            lookup = "tra hồ sơ đang kiểm, xác định tài liệu đã trả và làm rõ ảnh hưởng của từng việc"
        if question:
            state += (" và " if state else "") + "chưa rõ trưởng ca có trả tài liệu hay không"
            lookup = ("kiểm phạm vi nhật ký và giấy phép, xác nhận việc trả tài liệu "
                      "và chỉ khi có trả mới xét ảnh hưởng của việc đó")
            if attachment:
                lookup = "tra ảnh hưởng của hồ sơ đang kiểm, " + lookup
        notice = (f"{dr} ghi {state}. Cần đối chiếu {document} và biên bản được dẫn "
                  f"để {lookup} đến {affected_records} cho {day}.")
        if form_changed or unknown_target:
            reason += " " + notice
        elif right and not (expiry or wrong_mark):
            reason = notice
        else:
            exclusion = "Hồ sơ thiếu văn bản mở lại."
            if wrong_mark:
                exclusion = f"{pid} bản {right['revision']} {limit}."
            elif expiry:
                exclusion = f"{pid} đã hết hiệu lực sau {expiry}."
            reason = (f"{exclusion} {dr} ghi {state}. Cần đối chiếu {document} và biên bản được dẫn "
                      f"để {lookup} đến {affected_records}, đồng thời xin văn bản cho phép báo "
                      f"{subject[:1].lower() + subject[1:]}, cấp{stop}.")
    if missing:
        reason += f" Dòng ký {rid} còn thiếu {trace}."
        if expiry and remaining:
            reason += " Nếu chưa xác thực được dòng này, có thể dùng dòng thay đã ký, đủ truy vết và đúng phạm vi."
    if supplement:
        notice = (f"Catalog cần tra {document} {dr} và biên bản được dẫn để kiểm hiệu lực phiếu đo bổ sung "
                  f"và xác định dòng đo nào được dùng cho {day}.")
        if not (missing or attachment or returned or question or form_changed or unknown_target):
            if not right or expiry or wrong_mark:
                if wrong_mark:
                    unavailable = f"{pid} bản {right['revision']} {limit}."
                elif expiry:
                    unavailable = f"Quyền {pid} đã hết hiệu lực sau {expiry}."
                else:
                    unavailable = "Hồ sơ thiếu văn bản mở lại."
                reason = (f"{unavailable} Catalog sẽ tra {document} {dr} và biên bản được dẫn để kiểm hiệu lực "
                          f"phiếu đo bổ sung, đồng thời xin quyền báo {subject[:1].lower() + subject[1:]}"
                          f"{', cấp' + stop if stop else ''}.")
            else:
                reason = notice
        else:
            reason += " " + notice
        if excluded_measurements and second_reading is None:
            reading_step += f" Hiện chưa có hai dòng đủ căn cứ ở vạch {mark} để đối soát."
        elif reconciliation:
            reading_step += " " + reconciliation
    work = f"{subject}. {check} {reading_step} {right_step}"
    release_reading = f"Dùng {rid} nếu nhật ký được phép sử dụng"
    if missing:
        release_reading += f" và {trace} dòng ký trên {ref} đã được xác thực"
    release_reading += (f"; nếu không xác thực được {trace} hoặc nhật ký bị hạn chế" if missing
                        else "; nếu nhật ký bị hạn chế")
    release_reading += ", dùng dòng thay đã ký đúng phạm vi, đủ truy vết và được phép dùng."
    scope_gate = f"Sau khi xác định riêng phạm vi nhật ký và giấy phép trong {document} {dr} và biên bản được dẫn"
    if remaining and not (attachment or returned or question or supplement):
        scope_gate += ", kể cả phạm vi của điều khoản về các hồ sơ còn lại đối với nguồn thay"
    if unknown_target:
        scope_gate += f", và làm rõ đối tượng của lệnh mới để xác nhận {candidates} hoặc nguồn thay được phép dùng"
    if form_changed:
        scope_gate += f" và xác định biểu mẫu có hiệu lực cho {day} đối với {candidates} hoặc nguồn thay"
    if attachment:
        scope_gate += f" và xác minh ảnh hưởng của hồ sơ đính kèm trưởng ca đang kiểm tới {affected_records}"
    if returned:
        scope_gate += f" và làm rõ tài liệu nào trưởng ca đã trả lại cùng ảnh hưởng tới {affected_records}"
    if question:
        scope_gate += (f" và xác nhận trưởng ca có trả tài liệu hay không (chỉ xét ảnh hưởng tới "
                       f"{affected_records} nếu thực sự có trả tài liệu liên quan)")
    if supplement:
        scope_gate += f" và xác minh phạm vi, hiệu lực của phiếu đo bổ sung cho {day}"
        if second_reading is not None:
            release_reading = (f"Chọn dòng ký được phép dùng trên {rid}, {second_reading['source_id']} "
                               "hoặc nguồn thay đủ truy vết và đúng phạm vi.")
        if reconciliation:
            release_reading += " " + reconciliation
    resume = f"{scope_gate}, Sales chỉ báo {subject} khi đủ hai căn cứ. {release_reading} {right_step}"
    for cell in unlocated_cells:
        if directive.named_document.split()[-1:] == [norm(cell.code)]:
            reference = f"{cell.code} bản {cell.revision}"
            if cell.retired:
                prerequisite = (f"{reference} đã bị thay thế. Catalog phải tìm bản hiện hành và xác thực "
                                "vị trí cùng dòng dung tích đã ký trên bản đó.")
            else:
                prerequisite = f"Catalog phải xác thực vị trí và dòng dung tích đã ký trên {reference} do {dr} dẫn."
            resume = f"{prerequisite} Loại ô tham khảo {cell.value} {cell.unit} khỏi phép so dung tích. {resume}"
    if form_changed or attachment or returned or question:
        resume += " Nếu chỉ một chứng từ bị ảnh hưởng, giữ chứng từ còn đủ và chỉ xác minh hoặc thay phần đó."
    claims, gaps = gap("catalog_owner", reason, work, resume)
    gaps[0][1]["customer_followup"] = f"Tôi sẽ báo dung tích khi Catalog xác nhận đủ dòng đo và quyền cho {day}."
    return claims, gaps


REFERENCE_FORM = re.compile(r"(?:biểu mẫu|mẫu|tài liệu) (?:chỉ (?:để|dùng để) )?tham khảo|"
                            r"ô in sẵn chỉ dùng làm tham khảo\. trích đoạn này không có xác nhận đo")


class UnlocatedReferenceCell(NamedTuple):
    code: str
    revision: str
    value: str
    unit: str
    dimension: str
    retired: bool

    def catalog_note(self, annex, against, *, named=False):
        status = " đã bị thay thế và" if self.retired else ""
        note = f"{self.code} bản {self.revision}{status} thiếu vị trí nguồn. Ô {self.value} {self.unit} chỉ để tham khảo, "
        if self.dimension == "mass":
            note += f"ghi khối lượng nên loại khỏi phép so với {against}. "
        else:
            note += f"chưa dùng để so với {against}. "
        if named:
            task = "Tìm bản hiện hành" if self.retired else "Tra vị trí và dòng dung tích đã ký"
            return note + f"{task} vì {annex} dẫn đích danh {self.code}."
        if self.retired:
            return note + f"Chỉ tìm bản hiện hành nếu {annex} dẫn đến {self.code} hoặc Catalog cần nguồn thay."
        line = "dòng dung tích đã ký" if self.dimension == "mass" else "dòng ký"
        return note + (f"Chỉ tra vị trí và {line} trên {self.code} nếu {annex} dẫn đến {self.code} "
                       f"hoặc Catalog cần dùng {self.code} làm căn cứ.")


def unlocated_reference_cell(row):
    if (usable_reference(row["locator"]) or not usable_reference(row["revision"])
            or not REFERENCE_FORM.fullmatch(norm(row["excerpt"]).rstrip("."))):
        return None
    unit = units(row["raw_unit"])
    if number(row["raw_value"]) is None or not unit or unit[1]:
        return None
    dimension = SCALES[unit[0]][0]
    if dimension in ("volume", "mass"):
        return UnlocatedReferenceCell(row["source_id"], row["revision"], row["raw_value"],
                                      row["raw_unit"], dimension, row["state"] == "superseded")
    return None


def has_volume_cell(row):
    unit = units(row["raw_unit"])
    return number(row["raw_value"]) is not None and unit is not None and not unit[1] and SCALES[unit[0]][0] == "volume"


def unverified_cell_note(row, mark, batch):
    """Describe a traceable numeric cell for Catalog without admitting it as a reading."""
    if not all(usable_reference(row[k]) for k in ("revision", "locator")):
        return None
    if not has_volume_cell(row):
        return None
    text = norm(row["excerpt"]).rstrip(".")
    reference_only = REFERENCE_FORM.fullmatch(text)
    planned = re.fullmatch(r"dự kiến (?:ghi|đo) [\w -]+[,;]\s*chưa (?:có dòng ký|được ký xác nhận)", text)
    if not (reference_only or planned):
        return None
    details = f"ô số ghi {row['raw_value']} {row['raw_unit']}; trích đoạn ghi “{row['excerpt']}”"
    if reference_only:
        details += f"; chưa chứng minh có dòng đo đã ký cho vạch {mark} của đợt {batch.upper()}"
    if row["state"] == "superseded":
        details = "bản đã bị thay thế; " + details
    return f"{source_reference(row)} ({details})"


def pending_clause_ticket(row, directive, proof, alternative, subject, day, mark, records):
    """A conditional handoff: neither a missing locator nor a disputed clause grants authority."""
    readings = proof["readings"]
    if (readings != alternative["readings"] or proof["trace_only"] != alternative["trace_only"]
            or len(proof["reading_repairs"]) != len(alternative["reading_repairs"])):
        return None
    needs_trace = not readings and len(proof["reading_repairs"]) == len(proof["trace_only"]) == 1
    paired_supplement = len(readings) == 2 and "supplement_validity" in directive.pending_clauses
    if not needs_trace and ((len(readings) != 1 and not paired_supplement) or proof["reading_repairs"]):
        return None
    review_journal = "journal" in directive.pending_clauses
    review_permission = "permission" in directive.pending_clauses
    annex = "annex" in directive.pending_clauses
    minutes = "minutes" in directive.pending_clauses
    remaining = "remaining_records" in directive.pending_clauses
    if remaining and not minutes:
        return None
    document_event = directive.pending_clauses.intersection({"returned_document", "return_question"})
    if minutes and not annex and not document_event:
        return None
    if annex and not (review_journal and review_permission):
        # The annex could affect either leg. Do not mark the other leg cleared.
        return None
    if not review_journal and not needs_trace:
        return None
    if paired_supplement:
        readings = sorted(readings, key=lambda r: r["source_id"])
    reading, missing = proof["trace_only"][0] if needs_trace else (readings[0], ())
    permit = proof["permit"]
    if minutes and (remaining or missing or not permit or directive.pending_clauses.intersection(
            {"order_target", "form_effectivity", "attachment_review", "returned_document", "return_question", "supplement_validity"})):
        if permit != alternative["permit"] or proof["stop"] != alternative["stop"]:
            return None
        expiry = None
        wrong_mark = None
        if not permit and not (proof["no_grant_document"] and proof["only_stop"] and
                               proof["only_stop"] == alternative["only_stop"]):
            # Both interpretations must reject the same grant for the same reason.
            rejected = proof["rejected_grant"]
            expired = proof["expired"]
            if not rejected or rejected != alternative["rejected_grant"]:
                return None
            permit = rejected[0]
            pid = permit["source_id"]
            if len(expired) == 1 and expired == alternative["expired"] and expired[0][2] == pid:
                expiry = expired[0][4]
            elif (pid in proof["wrong_marks"] and proof["wrong_marks"] == alternative["wrong_marks"]
                  and all(usable_reference(permit[k]) for k in ("revision", "locator"))):
                wrong_mark, expiry = proof["wrong_marks"][pid]
            else:
                return None
        excluded_measurements = proof["excluded_measurements"] & alternative["excluded_measurements"]
        unlocated_cells = proof["unlocated_cells"] & alternative["unlocated_cells"]
        if "supplement_validity" in directive.pending_clauses:
            # History is read only for the ticket, after both interpretations agree on the current evidence.
            for record in records:
                if (record["state"] == "superseded" and record["sku"] == reading["sku"]
                        and scope_levels(record) == scope_levels(reading) and norm(record["field"]) == norm(reading["field"])):
                    note = unverified_cell_note(record, mark, directive.lot)
                    if note:
                        excluded_measurements.add(note)
                    elif cell := unlocated_reference_cell(record):
                        unlocated_cells.add(cell)
        return cited_annex_handoff(row, directive, reading, missing, permit, expiry, subject, day, proof["stop"],
                                   mark, wrong_mark, second_reading=readings[1] if paired_supplement else None,
                                   conflict=proof["conflict"], excluded_measurements=sorted(excluded_measurements),
                                   unlocated_cells=sorted(unlocated_cells))
    if not permit:
        return None
    rid, pid = reading["source_id"], permit["source_id"]
    dr = f"{row['source_id']} bản {row['revision']}"
    scope = f"cho {day}{proof['stop']}"
    directive_check = (f"Đọc điều khoản tại {source_reference(row)}" if directive.located else
                       f"Tra vị trí và đọc điều khoản trên {dr}")
    checks, concerns, requirements = [], [], []
    trace = " và ".join(missing)
    if needs_trace:
        ref = rid
        if "revision" not in missing:
            ref += f" bản {reading['revision']}"
        if "vị trí" not in missing:
            ref += f" tại {reading['locator']}"
        checks.append(f"Xác thực {trace} dòng đã ký trên {ref}.")
        if "revision" in missing and (not review_journal or review_permission):
            checks.append(f"Chỉ xin dòng đo thay đúng phạm vi nếu không xác thực được {rid}.")
        concerns.append(f"{trace} dòng ký {rid}")
        requirements.append(f"{trace} dòng ký {rid} đã được xác thực hoặc có dòng đo thay đủ căn cứ")
    if review_journal:
        concerns.append(f"phạm vi rà nhật ký đo đối với {rid}")
        requirements.append(f"nhật ký {rid} được sử dụng hoặc có dòng đo thay đã ký đúng phạm vi")
    if review_permission:
        concerns.append(f"điều khoản giấy phép trên {dr} có áp dụng cho {pid} hay không")
        requirements.append(f"điều khoản giấy phép cho phép dùng {pid} hoặc có xác nhận gỡ hạn chế hay quyền thay hợp lệ {scope}")
    else:
        checks.append(f"Giữ quyền {pid} {scope}.")
    affected = []
    if review_journal:
        affected.append(f"phần về nhật ký đo có ràng buộc {rid}")
    if review_permission:
        affected.append(f"phần về giấy phép có ràng buộc {pid}")
    if annex:
        directive_check = (f"Đọc phạm vi phụ lục trên {source_reference(row)}" if directive.located else
                           f"Tra vị trí và xác minh phạm vi phụ lục trên {dr}")
    if minutes:
        directive_check += " và đối chiếu biên bản được dẫn"
    checks.append(f"{directive_check} để xác định riêng " + " và ".join(affected) + " hay không.")
    if review_journal and needs_trace and not review_permission:
        checks.append(f"Dùng {rid} khi dòng ký đủ truy vết và nhật ký được phép sử dụng. "
                      "Nếu thiếu một trong hai điều kiện, chọn một dòng thay đã ký, đủ truy vết và đúng phạm vi.")
    elif review_journal:
        checks.append(f"Nếu nhật ký đo bị ràng buộc, xác nhận được dùng lại {rid} hoặc tìm dòng thay đã ký; nếu không, giữ dòng đã xác thực.")
    if review_permission:
        checks.append(f"Nếu giấy phép bị ràng buộc, xác nhận được dùng lại {pid} hoặc xác thực quyền thay {scope}; nếu không, dùng {pid}.")
    reason = "Cần làm rõ " + " và ".join(concerns) + "."
    work = " ".join(checks)
    resume = (f"Sales báo {subject} khi " + ", đồng thời ".join(requirements) + ". "
              f"Dùng {rid}/{pid} khi đủ truy vết và các điều khoản trên {dr} không ràng buộc hai căn cứ.")
    followup = f"Tôi sẽ báo dung tích khi Catalog xác nhận đủ dòng đo và quyền cho {day}."
    if review_journal and (needs_trace or not review_permission or annex):
        reading_terms = [f"{trace} dòng ký đã được xác thực"] if needs_trace else []
        reading_terms.append("nhật ký đo được phép sử dụng")
        original = f"dùng {rid} khi " + " và ".join(reading_terms)
        resume = (f"Với {subject}, {original}. Một dòng thay đã ký, đúng phạm vi và đủ truy vết cũng đáp ứng phần đo.")
        if review_permission:
            resume += f" Với cả hai đường, chỉ báo khi {pid} được dùng theo {dr} hoặc có quyền thay hợp lệ {scope}."
            reason = (f"Nếu dùng {rid}, cần xác minh " + (f"{trace} dòng ký và " if needs_trace else "")
                      + f"quyền sử dụng nhật ký đo. Catalog cũng cần làm rõ điều khoản {dr} có ràng buộc {pid} hay không.")
        else:
            resume += f" Quyền {pid} đã đủ {scope}."
            reason = f"Quyền {pid} đã đủ cho {day}. {dr} chỉ yêu cầu rà nhật ký đo."
            followup = (f"Tôi sẽ báo theo {pid} khi Catalog xác thực " + (f"{trace} dòng ký và " if needs_trace else "")
                        + f"việc dùng nhật ký {rid}, hoặc có dòng đo thay đã ký đúng phạm vi.")
        if annex:
            reason = (f"Phạm vi phụ lục trên {dr} còn chưa rõ. Catalog cần xác định riêng phần rà nhật ký đo của {rid} "
                      f"và phần rà giấy phép của {pid}." + (f" Dòng ký {rid} còn thiếu {trace}." if needs_trace else ""))
            resume = (f"Làm rõ phạm vi phụ lục trên {dr}. Nếu nhật ký {rid} và quyền {pid} đều dùng được và đủ truy vết, "
                      f"báo theo {rid}/{pid}. Nếu có ràng buộc, chỉ xử lý phần bị ảnh hưởng. {resume}")
    if minutes:
        reason = (f"Phải đối chiếu phụ lục trên {dr} với biên bản được dẫn để biết nhật ký {rid} có được dùng "
                  f"và quyền {pid} có áp dụng cho {day} hay không.")
        if needs_trace:
            reason += f" Dòng ký {rid} còn thiếu {trace}."
        resume = (f"Đối chiếu phụ lục trên {dr} và biên bản được dẫn. Báo theo {rid}/{pid} nếu dòng đo "
                  f"đủ truy vết, nhật ký được phép dùng và quyền có hiệu lực {scope}. Giữ căn cứ nào đã đủ. "
                  f"Nếu nhật ký bị hạn chế, xác nhận được dùng lại {rid} hoặc chọn dòng thay đã ký đúng phạm vi. "
                  f"Nếu quyền bị hạn chế, xác nhận được dùng lại {pid} hoặc có quyền thay hợp lệ {scope}.")
    claims, gaps = gap("catalog_owner", reason, f"{subject}. {work}", resume)
    gaps[0][1]["customer_followup"] = followup
    return claims, gaps


def withdrawal_followup(subject, trace, directive, proof, day, batch, mark):
    """Build a conditional handoff from rows that passed the ordinary reading and permit checks."""
    readings, permit = proof["readings"], proof["permit"]
    targets = {*directive.cell, directive.quote}
    unlocated = proof["permit_without_locator"]
    if (directive.lot != batch and not readings and not proof["reading_repairs"] and not permit and not unlocated
            and len(proof["foreign_readings"]) == 1 and proof["rejected_grant"]):
        row, lot = proof["foreign_readings"][0]
        if lot == directive.lot:
            right, why = proof["rejected_grant"]
            reason = (f"Dòng đo {row['source_id']} thuộc đợt {lot.upper()}, khách hỏi {batch.upper()}. "
                      f"Quyền {right['source_id']} {why}.")
            needed = (f"dòng đo đã ký đúng vạch {mark}, cấu hình và đợt {batch.upper()}, cùng quyền đúng phạm vi "
                      f"còn hiệu lực {day}, cấp{proof['stop']}")
            claims, gaps = gap("catalog_owner", reason, f"{subject}. {reason} Xác thực {needed}, đủ revision và vị trí.",
                               f"Sales chỉ báo {subject} khi đủ {needed}, có revision và vị trí nguồn.")
            gaps[0][1]["customer_followup"] = f"Tôi sẽ báo khi Catalog có dòng đo và quyền đúng vạch {mark} cho đợt {batch.upper()}, {day}."
            return claims, gaps
    if (not readings and not permit and unlocated and not proof["reading_repairs"] and directive.lot != batch
            and len(proof["foreign_readings"]) == 1 and not title_sources(unlocated)[1]):
        row, lot = proof["foreign_readings"][0]
        if lot == directive.lot:
            right = f"{unlocated['source_id']} bản {unlocated['revision']}"
            reason = (f"Dòng đo {row['source_id']} ghi đợt {lot.upper()}, còn thiếu dòng đo cho {batch.upper()}; "
                      f"quyền {right} thiếu vị trí điều khoản.")
            work = (f"{source_reference(row)} ghi đợt {lot.upper()}. Xác thực dòng đo đã ký đúng đợt {batch.upper()}, "
                    "đúng vạch và cấu hình, đủ giá trị, đơn vị, revision và vị trí. "
                    f"Tra vị trí điều khoản trên {right} để xác thực quyền cho {day}{proof['stop']}.")
            resume = (f"Để báo {subject}, cần dòng ký đúng đợt {batch.upper()} thay cho {row['source_id']} của đợt {lot.upper()} "
                      f"và quyền {right} đã xác thực vị trí điều khoản hoặc quyền thay hợp lệ cho {day}{proof['stop']}.")
            claims, gaps = gap("catalog_owner", reason, f"{subject}. {work}", resume)
            gaps[0][1]["customer_followup"] = "Tôi sẽ báo khi Catalog xác nhận đủ hai căn cứ này."
            return claims, gaps
    if (not readings and permit and directive.lot != batch and len(proof["foreign_readings"]) == 1
            and not proof["reading_repairs"] and not title_sources(permit)[1]):
        row, lot = proof["foreign_readings"][0]
        if lot == directive.lot:
            reason = f"Dòng đo {row['source_id']} thuộc đợt {lot.upper()}; còn thiếu dòng đo cho đợt {batch.upper()}."
            work = (f"Giữ quyền {source_reference(permit)} cho {day}. {reason} "
                    f"Xác thực dòng đo đã ký đúng vạch và cấu hình của đợt {batch.upper()}, đủ giá trị, đơn vị, revision và vị trí.")
            claims, gaps = gap("catalog_owner", reason, f"{subject}. {work}", f"{subject}. {work} Khi đủ, Sales báo theo quyền {permit['source_id']}.")
            gaps[0][1]["customer_followup"] = f"Tôi sẽ báo theo quyền {permit['source_id']} đã có khi Catalog xác nhận dòng đo đúng đợt."
            return claims, gaps
    if (len(readings) == 1 and not permit and len(proof["expired"]) == 1 and proof["only_stop"]
            and norm(proof["only_stop"]) in targets and directive.lot == batch and directive.located and directive.cell
            and not targets.intersection(title_sources(readings[0])[1] + (norm(readings[0]["source_id"]),))
            and independent_statement(readings[0], targets, DIRECT_READING)):
        _, _, grant, _, end = proof["expired"][0]
        stop_id = proof["only_stop"]
        reason = f"Quyền {grant} đã hết hiệu lực sau {end}."
        steps = (f"Giữ dòng đo {source_reference(readings[0])}. {reason} Xác minh quyền đúng phạm vi cho {day}. "
                 f"Nếu {stop_id} còn hiệu lực, quyền phải được cấp{proof['stop']}. Nếu {stop_id} bị rút, "
                 f"chỉ cần quyền còn hiệu lực cho ngày hỏi. Một quyền đáp ứng cả hai nhánh là đủ.")
        claims, gaps = gap("catalog_owner", reason, f"{subject}. {trace}. {steps}", f"{subject}. {steps}")
        gaps[0][1]["customer_followup"] = (f"Tôi sẽ báo khi Catalog xác nhận quyền cho {day}; "
                                         f"chỉ cần quyền cấp{proof['stop']} nếu {stop_id} còn hiệu lực.")
        return claims, gaps
    if not readings or not permit:
        return None
    permit_id = permit["source_id"]
    permit_ref = source_reference(permit)
    issued = re.match(r"quyết định cấp và bắt đầu hiệu lực (" + DAY + r")", norm(permit["excerpt"]))
    if issued:
        permit_ref += f" cấp {issued[1]}"
    permit_ok = f"{permit_ref} cho {day}{proof['stop']}"

    def ticket(reason, work, resume):
        return gap("catalog_owner", reason, f"{subject}. Đối chiếu {trace}. {work}",
                   f"{subject}. Sau khi Catalog làm rõ {trace}: {resume}")

    if proof["conflict"]:
        # A single optional conflicting row and one independent line allow a specific two-way handoff.
        if len(readings) != 2 or not directive.cell or any(contains(norm(permit_ref), t) for t in targets):
            return None
        optional = [r for r in readings if norm(r["source_id"]) in targets]
        if len(optional) != 1:
            return None
        other, = (r for r in readings if r is not optional[0])
        if any(contains(norm(other["document"]), t) for t in targets):
            return None
        code, keep = optional[0]["source_id"], other["source_id"]
        return ticket("Chưa báo dung tích vì có thể còn hai dòng đo đã ký ghi khác nhau; cần xác định dòng nào còn hiệu lực.",
                      f"Giữ quyền {permit_ok}. Nếu {code} bị rút, dùng {keep} với {permit_id}. "
                      f"Chỉ khi {code} còn hiệu lực mới {signed_reconciliation([other, optional[0]], conditional=True)}.",
                      f"nếu {code} bị rút, báo theo {keep}/{permit_id}; nếu {code} còn hiệu lực, chờ Catalog "
                      f"chốt một dòng đã ký sau khi phân xử chênh lệch, rồi báo theo dòng đó với {permit_id}.")

    if len(readings) != 1:
        return None
    reading, = readings
    reading_id, reading_ref = reading["source_id"], source_reference(reading)
    if not directive.cell:
        return ticket(f"Chưa báo dung tích vì cần xác minh lệnh rút rộng có bao gồm dòng đo {reading_id} "
                      f"hoặc quyền {permit_id} hay không.",
                      f"Xác định phạm vi “rút hết” đối với dòng {reading_ref} và quyền {permit_ok}. "
                      "Giữ căn cứ còn hiệu lực; chỉ bổ sung chứng từ thay cho căn cứ thực sự bị rút.",
                      f"báo theo {reading_id}/{permit_id} nếu cả hai còn hiệu lực; nếu một hoặc cả hai bị rút, "
                      f"chỉ báo khi đủ dòng đo đã ký và quyền đúng phạm vi cho {day}{proof['stop']}.")

    branches = []
    reasons = []
    named_only = True
    linked_rows = []
    for row, label, replacement in ((reading, "dòng đo", "dòng đo độc lập đã ký đúng phạm vi, đủ revision và vị trí"),
                                      (permit, "quyền", f"quyền thay đúng phạm vi cho {day}{proof['stop']}, đủ revision và vị trí")):
        code = row["source_id"]
        if norm(code) in targets:
            reference = permit_ok if row is permit else source_reference(row)
            branches.append(f"Nếu rút {code}, xác thực {replacement}; nếu {code} còn hiệu lực, dùng {reference}.")
            reasons.append(f"chưa rõ {label} {code} có bị rút")
        else:
            links = sorted(t.upper() for t in targets if contains(norm(row["document"]), t))
            if links:
                named_only = False
                target = ", ".join(links)
                linked_rows.append(links)
                other_targets = ", ".join(sorted(t.upper() for t in targets if t.upper() not in links))
                if not other_targets:
                    if (row is reading and not proof["reading_repairs"] and len(targets) == 2 and len(directive.cell) == 1 and directive.located
                            and directive.lot == batch and targets == set(title_sources(reading)[1])
                            and not targets.intersection(title_sources(permit)[1] + (norm(permit_id),))
                            and independent_statement(permit, targets, DIRECT_PERMISSION)):
                        choices = " hay ".join(links)
                        reason = f"Cần xác định đích rút là {choices} để kiểm xuất xứ dòng {reading_id}. Quyền {permit_id} đã đủ."
                        branches = []
                        for link in links:
                            cited = norm(reading["excerpt"]).rstrip(".").endswith("độc lập với " + norm(link))
                            check = (f"đối chiếu tên {reading_id} dẫn {link} với dòng ký ghi có sổ đo riêng độc lập với {link}"
                                     if cited else f"xác minh xuất xứ dòng ký {reading_id} đối với {link}")
                            branches.append(f"Nếu rút {link}, {check}.")
                        work = (f"{subject}. Giữ quyền {permit_ok}. Làm rõ đích rút trên {trace}. "
                                + " ".join(branches) + " Nếu dòng gốc không dùng được, xác thực dòng thay đối với đúng đích đã rút.")
                        resume = (f"Sales báo {subject} theo quyền {permit_ok} khi Catalog xác nhận {reading_id} hoặc dòng thay "
                                  f"đã ký đủ truy vết độc lập với đúng đích bị rút ({choices}). Nếu chưa phân xử được đích trên "
                                  f"{trace}, vẫn có thể báo bằng dòng thay đúng phạm vi, đủ truy vết và độc lập với cả hai.")
                        claims, gaps = gap("catalog_owner", reason, work, resume)
                        gaps[0][1]["customer_followup"] = f"Tôi sẽ báo theo {permit_id} khi Catalog xác thực dòng đo dùng được đối với đúng đích bị rút."
                        return claims, gaps
                    return None
                reference = permit_ok if row is permit else source_reference(row)
                ancillary = [s.upper() for s in title_sources(row)[1] if s not in targets]
                usable = f"dùng {reference}"
                if ancillary and row is reading and not targets.intersection(title_sources(permit)[1] + (norm(permit_id),)):
                    usable = f"dòng ký trên {reference} có căn cứ độc lập; dùng {reading_id}/{permit_id}"
                branches.append(f"Nếu chỉ rút {other_targets}, {usable}. Nếu rút {target}, "
                                f"xác minh xuất xứ {code} độc lập với {target} hoặc xác thực {replacement}.")
                if ancillary:
                    branches.append(f"{', '.join(ancillary)} chỉ là nguồn dẫn trong tên {code}, ngoài các đích rút ghi trên chỉ thị.")
                reasons.append(f"tên {label} {code} dẫn {target} và chưa rõ chỉ thị có rút {target}")
    if not branches:
        return None
    keep = ""
    if len(reasons) == 1:
        affected_reading = norm(reading_id) in targets or any(contains(norm(reading["document"]), t) for t in targets)
        keep = f"Giữ quyền {permit_ok}. " if affected_reading else f"Giữ dòng đo {reading_ref}. "
    work = keep + " ".join(branches)
    reason = ("Chưa báo dung tích vì hai trường trên chỉ thị không thống nhất về nguồn bị rút."
              if len(directive.cell) == 1 and named_only
              else "Chưa báo dung tích vì " + " và ".join(reasons) + ".")
    claims, gaps = ticket(reason, work, work + " Sales báo khi có đủ cả dòng đo và quyền theo nhánh tương ứng.")
    if len(linked_rows) == 2 and linked_rows[0] == linked_rows[1]:
        reference = ", ".join(linked_rows[0])
        gaps[0][1].update(customer_reason=f"Cả dòng đo {reading_id} và quyền {permit_id} đều dẫn {reference}.",
                          customer_followup="Tôi sẽ báo dung tích khi Catalog xác định nguồn dẫn có bị rút hay không và xác nhận đủ cả hai căn cứ.")
    elif any(s not in targets for s in title_sources(reading)[1]) and linked_rows:
        gaps[0][1]["customer_followup"] = f"Tôi sẽ giữ quyền {permit_id} và báo khi Catalog làm rõ đích rút và xác nhận dòng đo dùng được."
    return claims, gaps


def volume_under_withdrawals(rows, directives, docs, metric, mark, setup, batch, day, target, subject,
                             codes, named_origins, confirmed, notes, *, proof=None):
    blocked = ", ".join(sorted(code.upper() for code in codes))
    readings = []
    repairs = []
    trace_only = []
    customer_repair = ""
    foreign_readings = []
    excluded_measurements = set()
    unlocated_cells = set()
    excluded = {}
    scoped_register = any(norm(r["raw_value"]) == "phạm vi căn cứ" for r in directives)
    for row in rows:
        if norm(row["source_id"]) in codes:
            excluded[row["source_id"]] = ("nguồn đã rút" if norm(row["source_id"]) in confirmed
                                          else "đích có thể bị rút theo chỉ thị chưa thống nhất")
        elif norm(row["field"]) in (metric, "quyền dùng lại số đo"):
            references = [code.upper() for code in sorted(codes)
                          if contains(norm(row["document"] + " " + row["excerpt"]), code)]
            if references:
                excluded[row["source_id"]] = "dẫn nguồn đã rút " + ", ".join(references)
    for row in rows:
        if norm(row["field"]) != metric or scope_levels(row)[-1] != setup or norm(row["source_id"]) in codes:
            continue
        statement = independent_statement(row, codes, DIRECT_READING, named_origins,
                                          conditional_links=named_origins if proof is not None else ())
        review_step = ""
        review_reason = ""
        review_followup = ""
        if not statement:
            text = norm(row["excerpt"]).rstrip(".")
            signed_text, _, basis = text.rpartition(". ")
            code = row["source_id"]
            if DIRECT_READING.fullmatch(basis) and any(contains(norm(row["document"]), c) for c in codes):
                statement = signed_text
                review_step = (f"đối chiếu sổ gốc của {code} vì tên phiếu dẫn {blocked} nhưng dòng ký ghi đo trực tiếp; "
                               f"chỉ dùng {code} nếu xác minh được xuất xứ độc lập với {blocked}, hoặc chọn dòng độc lập khác")
            elif basis == "chưa xác nhận mức đã ghi":
                statement = independent_statement(dict(row, excerpt=signed_text), codes, DIRECT_READING, named_origins)
                review_step = f"xác nhận trị số cuối cùng của dòng ký {code} còn bảo lưu, hoặc chọn dòng độc lập khác"
                review_reason = f"phiếu {code} ghi chưa xác nhận mức đã đo"
                review_followup = f"xác nhận trị số cuối cùng trên {code} hoặc xác thực một dòng đo độc lập khác"
            if not statement:
                if proof is not None:
                    note = unverified_cell_note(row, mark, batch)
                    if note:
                        excluded_measurements.add(note)
                    elif cell := unlocated_reference_cell(row):
                        unlocated_cells.add(cell)
                continue
        signed_row = dict(row, excerpt=statement)
        # A typed volume row may name the vessel in the field and only the quantity in its signed sentence.
        for label in dict.fromkeys((metric, "dung tích", "thể tích")):
            obs = signed_observation(signed_row, label)
            if obs and obs[3]:
                break
        if not obs or not obs[3]:
            if scoped_register and not review_step:
                for label in ("dung tích", "thể tích"):
                    printed = short_signed_measurement(row, label, statement)
                    if printed and printed[3] != norm(row["sku"]):
                        both = f"dòng ký ghi {printed[3].upper()}, còn SKU khách hỏi là {row['sku']}"
                        needed = (f"xác thực dòng dung tích đã ký đúng {row['sku']} hoặc lấy dòng thay độc lập "
                                  "có đủ giá trị, đơn vị, revision và vị trí")
                        repairs.append((f"loại dòng {source_reference(row)} vì {both}, {needed}", both, needed))
                        excluded.pop(row["source_id"], None)
                        break
            continue
        signed, when, lot, reading = obs
        if lot != batch:
            excluded[row["source_id"]] = f"ghi đợt {lot.upper()}"
            foreign_readings.append((row, lot))
        elif reading[2] != mark:
            excluded[row["source_id"]] = f"ghi vạch {reading[2]}"
        if (signed != "đã" or reading[1] != setup
                or not civil_day(when) or (" năm " in when) != (" năm " in day) or civil_day(when) > civil_day(day)):
            continue
        amount, unit = reading.group(3, 4)
        value, _, issue = volume_operands(row, amount, unit)
        display_unit = {"ml": "mL", "l": "L"}.get(ALIASES[unit], unit)
        missing_trace = [label for key,label in (("revision", "revision"), ("locator", "vị trí"))
                         if not usable_reference(row[key])]
        if reading[2] != mark or lot != batch:
            if proof is not None and not (missing_trace or issue or review_step):
                signed_unit = "L" if ALIASES[unit] == "lít" else display_unit
                lot_note = f", đợt {lot.upper()}, khách hỏi đợt {batch.upper()}" if lot != batch else ""
                excluded_measurements.add(f"{source_reference(row)} (dòng ký ghi {amount} {signed_unit} ở vạch {reading[2]}{lot_note})")
            continue
        steps = []
        reason = review_reason or f"còn thiếu dòng đo có căn cứ độc lập với {blocked}"
        followup = review_followup
        if review_step:
            steps.append(review_step)
        if missing_trace:
            steps.append(f"bổ sung {' và '.join(missing_trace)} cho dòng {row['source_id']} đã ký {amount} {display_unit}")
            reason = f"dòng đã ký trên {row['source_id']} còn thiếu {' và '.join(missing_trace)}"
            followup = f"xác thực {' và '.join(missing_trace)} của dòng đã ký trên {row['source_id']}"
        if (issue and scoped_register and not review_step and SCALES[ALIASES[unit]][0] != "volume"
                and any(short_signed_measurement(row, label, statement) for label in ("dung tích", "thể tích"))):
            excluded.pop(row["source_id"], None)
            task = (f"loại ô {row['raw_value']} {row['raw_unit']} trên {source_reference(row)} vì dòng ký ghi "
                    f"{amount} {display_unit}. Nếu dùng {row['source_id']}, xác thực dòng dung tích đã ký đính chính, "
                    "ghi giá trị, đơn vị, revision và vị trí của dòng đính chính. Nếu dùng chứng từ thay độc lập "
                    "đúng phạm vi, xác thực dòng dung tích đã ký và ghi giá trị, đơn vị, tên tài liệu, revision và vị trí của dòng thay")
            reason = f"dòng đã ký trên {row['source_id']} ghi đơn vị khối lượng, chưa xác nhận dung tích"
            followup = "xác thực dòng dung tích đã ký đính chính hoặc dòng thay độc lập đúng phạm vi"
            repairs.append((task, reason, followup))
            continue
        if issue:
            steps.append(f"đối chiếu ô {row['raw_value']} {row['raw_unit']} với dòng ký {amount} {display_unit} và chốt một giá trị dung tích")
            reason = f"ô số và dòng ký trong cùng phiếu {row['source_id']} chưa thống nhất"
            followup = f"đối chiếu ô số với dòng ký trên {row['source_id']} và chốt một giá trị dung tích"
        if steps:
            if missing_trace and not issue and not review_step:
                trace_only.append((row, tuple(missing_trace)))
            repair = " và ".join(steps)
            ref = source_reference(row)
            task = f"kiểm tra {ref} để {repair}" if review_step else f"{repair} trên {ref}"
            repairs.append((task, reason, followup))
        else:
            readings.append((value, row, amount, ALIASES[unit]))
            excluded.pop(row["source_id"], None)

    orders = []
    permits = {}
    disputed_permits = {}
    signed_after = {}
    unresolved_order = {}
    future_stops = []
    pending_orders = []
    for row in docs:
        if norm(row["field"]) == "hiệu lực số đo":
            # Strip only this redundant instruction. Other riders remain subject to the authority parser.
            text = norm(row["excerpt"]).rstrip(".").removesuffix("; muốn báo khách phải có quyền dùng lại đúng phạm vi")
            orders.append(dict(row, excerpt=text))
            core, _, rider = text.partition("; ")
            parsed = dated_order(core, setup)
            if (parsed and parsed[0] == batch and parsed[3] == "đình chỉ số đo ở cả hai vạch"
                    and norm(row["raw_value"]) == "đình chỉ sử dụng số đo" and not row["raw_unit"]
                    and all(usable_reference(row[k]) for k in ("revision", "locator"))
                    and (" năm " in parsed[1]) == (" năm " in day) and civil_day(parsed[1])):
                if not rider and civil_day(parsed[1]) > civil_day(day):
                    future_stops.append(row)
                if rider == "còn một điều khoản khác chưa rõ" and civil_day(parsed[1]) <= civil_day(day):
                    pending_orders.append((row, core))
        elif norm(row["source_id"]) not in codes:
            text = norm(row["excerpt"])
            journal = SIGNING_LOG.search(text)
            operative = dict(row, excerpt=text[:journal.start()]) if journal else row
            statement = independent_statement(operative, codes, DIRECT_PERMISSION, named_origins,
                                              conditional_links=named_origins if proof is not None else ())
            if statement:
                excluded.pop(row["source_id"], None)
                if statement.startswith(("quyết định cấp và bắt đầu hiệu lực ", "cấp và có hiệu lực từ ")):
                    signed_after[row["source_id"]] = {journal[1]} if journal else set()
                permits[row["source_id"]] = row
                orders.append(dict(row, excerpt=statement))
            elif norm(row["field"]) == "quyền dùng lại số đo":
                title = norm(row["document"])
                text = norm(row["excerpt"]).rstrip(".")
                clause, _, basis = text.rpartition(". ")
                linked = sorted(code.upper() for code in codes if contains(title, code))
                if linked and DIRECT_PERMISSION.fullmatch(basis) and not any(contains(text, code) for code in codes):
                    disputed_permits[row["source_id"]] = (row, clause, ", ".join(linked))
    trace_repairs = {}
    expired = []
    unusable = {}
    wrong_marks = {}
    grants, _, rejected_permits, barrier, permit_repair = effective_releases(
        orders, batch, day, mark, setup, [], trace_repairs=trace_repairs, signed_after=signed_after,
        unresolved_order=unresolved_order, expired_periods=expired, unusable_grants=unusable, wrong_marks=wrong_marks)
    future_only = bool(future_stops) and len(future_stops) == sum(norm(r["field"]) == "hiệu lực số đo" for r in docs)
    valid_barrier = barrier and all(usable_reference(barrier[1][k]) for k in ("revision", "locator"))
    permit = permits[grants[0]["source_id"]] if grants and (future_only or valid_barrier) else None
    stop = "" if future_only else " sau lệnh dừng áp dụng"
    if barrier:
        stop = f" sau lệnh {barrier[1]['source_id']} {barrier[2]}"
    pending_right = None
    if len(pending_orders) == 1 and not permit:
        # Diagnose the otherwise applicable grant. This path can only issue a Catalog task.
        order, core = pending_orders[0]
        provisional = [dict(r, excerpt=core) if r["source_id"] == order["source_id"] else r for r in orders]
        possible, _, _, _, _ = effective_releases(provisional, batch, day, mark, setup, [])
        if possible:
            pending_right = permits[possible[0]["source_id"]]
    conflict = len({line[0] for line in readings}) > 1
    measurement = readings[0] if readings and not conflict else None
    trace_id = None
    if permit_repair and (future_only or valid_barrier):
        # This permit passed date, scope and signing-order checks, but still lacks its locator.
        trace_id = next((key for key, need in trace_repairs.items()
                         if need == permit_repair and usable_reference(permits[key]["revision"])
                         and not usable_reference(permits[key]["locator"])), None)
    if proof is not None:
        rejected = None
        if valid_barrier and len(permits) == len(unusable) == 1 and not disputed_permits:
            key, why = next(iter(unusable.items()))
            rejected = permits[key], why
        only_stop = barrier[1]["source_id"] if valid_barrier and sum(norm(r["field"]) == "hiệu lực số đo" for r in docs) == 1 else None
        proof.update(no_grant_document=all(norm(r["field"]) == "hiệu lực số đo" for r in docs),
                     readings=[line[1] for line in readings], conflict=conflict, permit=permit, stop=stop,
                     expired=expired, wrong_marks=wrong_marks, only_stop=only_stop, foreign_readings=foreign_readings, reading_repairs=repairs,
                     trace_only=trace_only, permit_without_locator=permits.get(trace_id), rejected_grant=rejected,
                     excluded_measurements=excluded_measurements, unlocated_cells=unlocated_cells)
    if measurement and not permit and unresolved_order and valid_barrier:
        key = sorted(unresolved_order)[0]
        ties = unresolved_order[key]
        pending = [s for s in ties if norm(s["source_id"]) not in signed_after[key]]
        stops = ", ".join(source_reference(s) for s in pending)
        check = f"xác minh thứ tự ký từ nhật ký để biết {source_reference(permits[key])} có được ký sau {stops} cùng ngày hay không"
        stop_ids = ", ".join(s["source_id"] for s in pending)
        replacement_order = "sau lệnh"
        if len(ties) > 1:
            replacement_order = "sau tất cả các lệnh " + ", ".join(s["source_id"] for s in ties)
        alternatives = [f"{source_reference(permits[k])}: {reason}" for k, reason in sorted(rejected_permits.items())
                        if k in permits and k not in unresolved_order]
        screened = (" Quyền thay đã kiểm chưa dùng được: " + "; ".join(alternatives) + ".") if alternatives else ""
        claims, missing = gap("catalog_owner", f"Chưa báo dung tích vì chưa rõ quyền {key} được ký trước hay sau lệnh {stop_ids} cùng ngày.",
                              f"{subject}. Giữ dòng đo {source_reference(measurement[1])}. Catalog cần {check}.{screened}",
                              f"Sales chỉ báo {subject} theo {source_reference(measurement[1])} khi Catalog xác nhận "
                              f"thứ tự ký: {source_reference(permits[key])} được ký sau {stops}, hoặc xác thực được "
                              f"quyền thay thế độc lập với {blocked}, đúng phạm vi, có revision và vị trí, cấp {replacement_order}.")
        missing[0][1]["customer_followup"] = f"Tôi sẽ báo lại khi Catalog xác nhận quyền {key} được ký sau {stop_ids} hoặc có quyền thay thế hợp lệ cho {day}."
        return claims, missing
    if not measurement:
        trace_id = None
    disputed_id = None
    if measurement and disputed_permits and not (permit or permit_repair) and (future_only or valid_barrier):
        # Check whether repairing provenance could help this request. Diagnostic grants
        # stay outside the authorized permit set and can only produce a Catalog task.
        clauses = [dict(row, excerpt=clause) for row, clause, _ in disputed_permits.values()]
        traces = {}
        eligible, _, scope_exclusions, _, need = effective_releases(
            orders + clauses, batch, day, mark, setup, [], trace_repairs=traces)
        for key, reason in scope_exclusions.items():
            if key in disputed_permits and key not in traces:
                excluded[key] += f"; {reason}"
        disputed_id = next((r["source_id"] for r in eligible if r["source_id"] in disputed_permits), None)
        if not disputed_id and need:
            disputed_id = next((key for key, why in traces.items() if why == need and key in disputed_permits), None)
        if disputed_id:
            excluded.pop(disputed_id, None)
    excluded.update({key: reason for key, reason in rejected_permits.items() if key in permits and key != trace_id})
    exclusions = ". ".join(f"{source_reference(r)}: {excluded[r['source_id']]}" for r in rows if r["source_id"] in excluded)
    provenance = (" Chỉ thị áp dụng: " + ", ".join(source_reference(r) for r in directives) + "."
                  if directives else "")
    if notes:
        provenance += " Catalog đối chiếu riêng đích ghi trên " + "; ".join(notes) + "."
    if exclusions:
        provenance += " Loại khỏi căn cứ báo số: " + exclusions + "."
    if disputed_id:
        row, _, linked = disputed_permits[disputed_id]
        ref = disputed_id
        if usable_reference(row["revision"]):
            ref += f" bản {row['revision']}"
        location = (f"đối chiếu điều khoản tại {row['locator']}" if usable_reference(row["locator"])
                    else "tìm vị trí điều khoản và xác thực nội dung tại đó")
        if not usable_reference(row["revision"]):
            location = "xác thực revision phát hành, rồi " + location
        reading_ref = source_reference(measurement[1])
        origin = f"quyền trên {ref} độc lập với {linked}"
        fallback = f"quyền thay thế độc lập với {blocked}, đủ revision, vị trí và đúng phạm vi này"
        claims, missing = gap(
            "catalog_owner", f"Chưa báo dung tích vì tên phiếu {disputed_id} dẫn {linked} đã bị rút, "
            f"còn nội dung phiếu ghi đã thẩm tra riêng.",
            f"{subject}. Giữ dòng đo trên {reading_ref}. Đối chiếu tên phiếu với hồ sơ thẩm tra gốc để xác minh "
            f"{origin}. Nếu dùng {disputed_id}, cần {location} cho yêu cầu trên{stop}. Có thể dùng {fallback}.{provenance}",
            f"{subject}. Để Sales báo theo {reading_ref} bằng quyền trên {ref}, Catalog phải xác minh từ hồ sơ "
            f"thẩm tra gốc rằng {origin}, đồng thời {location} để xác nhận quyền cho yêu cầu này{stop}. "
            f"Sales cũng có thể báo theo cùng dòng đo khi Catalog xác thực được {fallback}.{provenance}")
        if usable_reference(row["locator"]):
            check = f"kiểm hồ sơ thẩm tra và xác nhận {origin} tại {row['locator']}"
            if not usable_reference(row["revision"]):
                check += ", đồng thời xác thực revision phát hành"
        else:
            check = f"kiểm hồ sơ thẩm tra và xác nhận {origin}, đồng thời xác thực vị trí điều khoản"
        missing[0][1]["customer_followup"] = (
            f"Tôi sẽ báo lại khi Catalog {check} cho {day} ở vạch {mark}, đợt {batch.upper()}, khi {setup}. "
            f"Tôi cũng có thể báo khi Catalog xác thực được {fallback}.")
        return claims, missing
    if trace_id:
        permit_ref = f"{trace_id} bản {permits[trace_id]['revision']}"
        reading_ref = source_reference(measurement[1])
        scope = f"vạch {mark}, đợt {batch.upper()}, khi {setup}"
        fallback = (f"Chỉ tìm quyền thay thế độc lập với {blocked} và đúng phạm vi này "
                    f"nếu không xác thực được {trace_id}.")
        claims, missing = gap(
            "catalog_owner", f"Chưa báo dung tích vì {permit_ref} còn thiếu vị trí điều khoản.",
            f"{subject}. Giữ dòng đo trên {reading_ref}. Tra vị trí điều khoản trên {permit_ref} "
            f"và xác thực quyền áp dụng cho yêu cầu này{stop}. {fallback}{provenance}",
            f"{subject}. Sales được báo theo {reading_ref} khi Catalog xác thực vị trí điều khoản trên {permit_ref} "
            f"và xác nhận điều khoản cho phép dùng số đo đúng phạm vi và ngày trên{stop}. {fallback}{provenance}")
        missing[0][1]["customer_followup"] = (
            f"Tôi sẽ báo lại khi Catalog xác thực được vị trí điều khoản trên {permit_ref} "
            f"và xác nhận quyền báo số cho {day} ở {scope}.")
        return claims, missing
    if measurement and permit:
        claim = signed_volume_claim([measurement], target, subject, cite_reading=True)
        claim["source_ids"].append(permit["source_id"])
        claim["text"] += f" Quyền báo số được xác nhận trên {source_reference(permit)}{stop}."
        claim["_sales_delivery"] = (f"{subject}: {claim['calculation']['result']} {claim['calculation']['unit']} "
                                    f"theo {source_reference(measurement[1])} và {source_reference(permit)}{stop}."
                                    + provenance.rstrip("."))
        if any(register_directive(r) for r in directives):
            claim["_sales_complete"] = True
        if notes:
            # Returned only if the outer withdrawal check also clears the competing scope.
            claim["_sales_complete"] = True
            claim["_sales_delivery"] = (f"{subject}: {claim['calculation']['result']} {claim['calculation']['unit']} "
                                        f"theo {source_reference(measurement[1])} và {source_reference(permit)}")
        return [claim], []

    tasks, reasons = [], []
    register_scope = any(register_directive(r) for r in directives)
    resume_work = ""
    if not measurement:
        if conflict:
            tasks.append(signed_reconciliation([line[1] for line in readings]))
            reasons.append("các dòng đo độc lập chưa thống nhất")
        elif len(repairs) == 1:
            task, reason, customer_repair = repairs[0]
            tasks.append(task)
            reasons.append(reason)
        else:
            if scoped_register:
                tasks.append(f"lấy dòng đo hiện hành đã ký đúng phạm vi, độc lập với {blocked}, ghi giá trị, đơn vị, revision và vị trí")
            else:
                tasks.append(f"xác minh dòng đo đã ký độc lập với {blocked}, từ phiếu hiện có hoặc phiếu thay thế, ghi giá trị, đơn vị, revision và vị trí")
            if register_scope and permit:
                resume_work = (f"lấy dòng đo hiện hành đã ký đúng phạm vi, độc lập với {blocked}, "
                               "xác thực giá trị, đơn vị, revision và vị trí dòng ký")
            reasons.append(f"còn thiếu dòng đo có căn cứ độc lập với {blocked}")
    if not permit:
        if pending_right:
            reason = f"cần làm rõ điều khoản trong {order['source_id']} có ảnh hưởng đến quyền {pending_right['source_id']} cho {day} hay không"
            tasks.append(f"đối chiếu điều khoản còn mở trên {source_reference(order)} với {source_reference(pending_right)}; "
                         f"xác nhận quyền cho {day} hoặc lấy quyền thay thế đáp ứng điều khoản đã làm rõ")
            reasons.append(reason)
        elif permit_repair and barrier:
            tasks.append(f"bổ sung {permit_repair} cho quyền báo số độc lập với {blocked}{stop}")
        elif (scoped_register or (register_scope and measurement)) and not any(norm(r["field"]) == "quyền dùng lại số đo" for r in docs):
            tasks.append(f"bổ sung và xác thực văn bản mở lại độc lập với {blocked} cho vạch {mark}, "
                         f"đợt {batch.upper()}, khi {setup}, có hiệu lực cho {day}, "
                         f"được cấp{stop}, ghi revision và vị trí điều khoản")
        elif scoped_register and unusable:
            why = "; ".join(f"{code}: {reason}" for code, reason in sorted(unusable.items()))
            reasons.append(why)
            tasks.append(f"bổ sung và xác thực văn bản mở lại cho vạch {mark}, đợt {batch.upper()}, khi {setup}, "
                         f"có hiệu lực cho {day}, được cấp{stop}, độc lập với {blocked}, ghi revision và vị trí điều khoản")
        else:
            tasks.append(f"xác minh quyền báo số độc lập với {blocked}, từ văn bản hiện có hoặc thay thế đúng phạm vi{stop}, ghi revision và vị trí")
        if not pending_right:
            reasons.append(f"còn thiếu quyền báo số độc lập với {blocked}{stop}")
        if measurement and register_scope:
            if expired and not (scoped_register and unusable):
                reasons.append("quyền " + ", ".join(f"{key} hết hạn sau {last}" for _, _, key, _, last in expired))
            elif not any(norm(r["field"]) == "quyền dùng lại số đo" for r in docs):
                reasons.append("hồ sơ chưa có văn bản mở lại")
    retained = (f" Giữ dòng đo đã xác thực trên {source_reference(measurement[1])}." if measurement else
                f" Giữ quyền đã xác thực trên {source_reference(permit)}{stop}." if permit else "")
    work = " và ".join(tasks)
    scope = subject.removeprefix("Dung tích đến ")
    claims, missing = gap("catalog_owner", "Chưa báo dung tích vì " + " và ".join(reasons) + ".",
                          f"{subject}.{provenance}{retained} Catalog cần {work}.",
                          f"Trước khi báo dung tích đến {scope}, Sales cần Catalog {resume_work or work}.{retained}{provenance}")
    condition = (f"quyền báo số độc lập với {blocked} cho {day}{stop}" if measurement else
                 f"một dòng đo đã ký độc lập với {blocked} cho {day}, cùng quyền {permit['source_id']} đã có" if permit else
                 f"cả dòng đo và quyền báo số cho {day}{stop} đều độc lập với {blocked}, kể cả khi dùng chứng từ thay thế")
    missing[0][1]["customer_followup"] = f"Tôi sẽ báo lại số ở vạch {mark} sau khi Catalog xác nhận {condition}."
    if customer_repair and permit:
        missing[0][1]["customer_followup"] = f"Tôi sẽ báo lại theo quyền {permit['source_id']} cho {day} sau khi Catalog {customer_repair}."
    if conflict and permit and register_scope:
        names = " và ".join(r["source_id"] for _, r, _, _ in readings)
        missing[0][1]["customer_followup"] = (f"Tôi sẽ báo số theo quyền {permit['source_id']} cho {day} "
                                              f"khi Catalog đối soát {names} và chốt dòng áp dụng.")
    if pending_right and measurement:
        missing[0][1]["customer_followup"] = (f"Tôi sẽ báo lại sau khi Catalog xác nhận dùng được {pending_right['source_id']} "
                                             f"cho {day} hoặc có quyền thay thế đáp ứng điều khoản đó.")
    return claims, missing


DOSSIER_CONTROLS = {"chỉ thị dùng nguồn", "quyền tư vấn", "lệnh dừng tư vấn"}
ANNEX_CLOSED = ("đã kiểm xong phụ lục. được dùng nhật ký đo riêng và quyền tư vấn độc lập. "
                "chỉ tra sổ tham khảo khi cần chọn căn cứ thay thế.")
ANNEX_REVIEW = ("phải kiểm chứng từ này trước khi dùng nhật ký hoặc quyền tư vấn. "
                "ô in sẵn chỉ ghi mức tham khảo. cần dòng dung tích hiện hành đã ký riêng, đúng vạch, có revision và vị trí thật. "
                "nếu chưa có dòng đủ điều kiện, chỉ được dùng nhật ký chính khi catalog có biên bản bằng văn bản cho phép dùng "
                "căn cứ độc lập cho đúng hồ sơ. nếu cả hai dòng đủ và vẫn lệch sau quy đổi, đối soát một lần rồi chốt một nguồn.")


def traced(row):
    return usable_reference(row["revision"]) and usable_reference(row["locator"])


def dossier_reading(row, prefix, suffix, *, day=None):
    """Check the signed assertion against its structured operand, including dimension."""
    quote = re.fullmatch(prefix + r": ([0-9]+(?:[.,][0-9]+)?) (ml|l|lít|g|kg)\. " + suffix, norm(row["excerpt"]))
    if not quote:
        return None, "dòng ký chưa xác nhận đúng phạm vi hoặc xuất xứ"
    if day is not None:
        measured = civil_day(quote["date"])
        if not measured or measured > day:
            return None, "ngày đo chưa có hiệu lực"
    amount, symbol = quote.groups()[-2:]
    value, error = documented_volume(row, amount, symbol)
    if error:
        return None, error
    return (value, row, amount, ALIASES[symbol]), ""


LOCAL_GRANT_STOP = " tạm dừng dùng quyền này cho tới khi có thông báo."
BATCH_GRANT_STOP = LOCAL_GRANT_STOP + " lệnh này áp dụng cho mọi quyền của đợt."
GRANT_LINE_RANGE = re.compile(r"(?:mục ([0-9]{1,9}),?\s+)?dòng ([0-9]{1,9})\s*[-–—]\s*([0-9]{1,9})")


def grant_position(locator):
    """Known coordinates of a single clause. Ranges and zero are not addresses."""
    match = re.fullmatch(r"(?:mục ([0-9]+)(?:,?\s+dòng ([0-9]+))?|dòng ([0-9]+))", norm(locator))
    if not match:
        return None, None
    section, line = match[1], match[2] or match[3]
    if any(n is not None and not n.strip("0") for n in (section, line)):
        return None, None
    return (section.lstrip("0") if section else None, line.lstrip("0") if line else None)


def missing_grant_position(locator):
    section, line = grant_position(locator)
    if section and not line:
        return f"số dòng trong mục {section}"
    if line and not section:
        return f"số mục của dòng {line}"
    if not usable_reference(locator):
        return "cả mục và dòng"
    return ""


def grant_stop_pair(grants, permits, covers):
    """Resolve an explicitly local suspension against its matching grant clause."""
    if len(grants) != 2:
        return None
    for i, plain in enumerate(grants):
        restricted = grants[1-i]
        if not covers(permits[i]) or restricted["raw_unit"] or norm(restricted["raw_value"]) != "mở lại":
            continue
        if norm(restricted["excerpt"]) == norm(plain["excerpt"]) + LOCAL_GRANT_STOP:
            if any(norm(plain[k]) != norm(restricted[k]) for k in ("document","revision")):
                return plain, restricted, "trace_target"
            address = grant_position(plain["locator"])
            interval = GRANT_LINE_RANGE.fullmatch(norm(restricted["locator"]))
            if interval:
                section, first, last = interval.groups()
                bounds_valid = 0 < int(first) <= int(last) and (section is None or int(section) > 0)
                if bounds_valid and all(address) and len(address[1]) <= 9 and traced(restricted):
                    different_section = section is not None and section.lstrip("0") != address[0]
                    if different_section or not int(first) <= int(address[1]) <= int(last):
                        return plain, restricted, "separate"
                return plain, restricted, "trace_target"
            stopped = grant_position(restricted["locator"])
            if all(address):
                if traced(restricted) and any(y and x != y for x, y in zip(address, stopped)):
                    return plain, restricted, "separate"
                if missing_grant_position(restricted["locator"]):
                    return plain, restricted, "unlocated"
            if traced(restricted) and (norm(plain["locator"]) == norm(restricted["locator"])
                                       or (all(address) and address == stopped)):
                return plain, restricted, "shared"
    return None


def countercheck_remedy(row, check, error, batch, mark):
    """Repair the annex measurement on its own merits before considering another journal."""
    ref = source_reference(row)
    line = row["source_id"]
    wrong_mark = False
    if check:
        missing = " và ".join(label for key,label in (("revision","revision"),("locator","vị trí"))
                              if not usable_reference(row[key]))
        reason = f"Dòng dung tích đã ký {line} thiếu {missing}"
        task = f"Tra {missing} thực tế của dòng dung tích đã ký trên {ref}"
        follow = f"Catalog sẽ xác thực {missing} dòng ký {line}"
    else:
        lots = BATCH.findall(norm(row["excerpt"]))
        reason = f"Dòng ký {line} chưa xác nhận dung tích đúng phạm vi"
        detail = error
        if len(lots)==1 and lots[0]!=batch:
            reason = f"Dòng ký {line} thuộc đợt {lots[0].upper()}, khách hỏi đợt {batch.upper()}"
            detail = reason
        elif error == "đơn vị ở trường số hoặc trong kết luận không phải đơn vị dung tích":
            signed_mass = re.search(r": [0-9]+(?:[.,][0-9]+)? (g|kg)\. phép đo độc lập với ", norm(row["excerpt"]))
            reason = (f"Dòng ký {line} ghi khối lượng bằng {signed_mass[1]}, chưa xác nhận dung tích"
                      if signed_mass else f"Dòng ký {line} chưa xác nhận đơn vị dung tích")
        else:
            signed = re.match(r"dòng đối chứng hiện hành\. catalog ký phép đo riêng cho vạch ([\w -]+?) của "
                              + printed_identity(row) + re.escape(f", đợt {batch}, khi {scope_levels(row)[-1]}:"),
                              norm(row["excerpt"]))
            if signed and signed[1] != mark:
                wrong_mark = True
                detail = f"dòng ký ghi vạch {signed[1]}, khách hỏi vạch {mark}"
        task = (f"Loại {documented_value(row)} ({detail}). Lấy một dòng dung tích hiện hành đã ký của "
                f"{row['document']} cho vạch {mark}, đợt {batch.upper()}, đúng cấu hình, có revision và vị trí thật")
        if error == "đơn vị ở trường số hoặc trong kết luận không phải đơn vị dung tích":
            task += "; có thể dùng dòng dung tích đã đính chính và ký"
        follow = f"Catalog sẽ tìm dòng dung tích đã ký cho đúng vạch và đợt {batch.upper()}"
    return reason, task, follow, wrong_mark


def signed_dossier(rows, records, setup, mark, batch, day, target, subject):
    sku = rows[0]["sku"]
    name, variant = scope_levels(rows[0])[:2]
    scope = [name, variant, setup]
    same = [r for r in records if r["sku"] == sku and scope_levels(r) == scope]
    current = [r for r in same if r["state"] == "current"]
    def by(field):
        return [r for r in current if norm(r["field"]) == field]
    def one(items):
        return items[0] if len(items) == 1 else None
    def control(field, value):
        r = one(by(field))
        return r if r and traced(r) and norm(r["raw_value"]) == value and not r["raw_unit"] else None

    directive = control("chỉ thị dùng nguồn", "điều kiện tư vấn")
    policy = (re.fullmatch(r"loại ([^.!?]+) của đợt " + re.escape(batch) + r" khỏi căn cứ đo và cấp quyền\. (.+)",
                           norm(directive["excerpt"])) if directive else None)
    if policy and policy[2].endswith(" ngừng cấp số cho tới khi có lệnh mới."):
        ref = source_reference(directive)
        result, gaps = gap("catalog_owner", f"{directive['source_id']} đang ngừng cấp số cho tới khi có lệnh mới.",
                   f"Tra lệnh mới theo {ref} cho {subject}; xác minh mốc hiệu lực và quyền tư vấn tại ngày khách hỏi.",
                   f"Chỉ báo {subject} khi có lệnh mới thay điều khoản ngừng cấp số trên {ref}, dòng ký và quyền còn hiệu lực đúng phạm vi.")
        gaps[0][1]["customer_followup"] = "Tôi sẽ báo khi Catalog xác nhận lệnh mới cho phép tư vấn trở lại và quyền còn hiệu lực cho ngày hỏi."
        return result, gaps
    annex = None
    if policy and policy[2] != ANNEX_CLOSED:
        named = re.fullmatch(r"phụ lục dẫn đích danh ([^.!?]+)\. " + re.escape(ANNEX_REVIEW), policy[2])
        if named:
            annex = named[1]
        else:
            policy = None
    inherited_control = any(norm(r["field"]) in DOSSIER_CONTROLS and len(scope_levels(r)) == 2 for r in rows)
    if inherited_control or not policy or any(norm(r["field"]) in AUTHORITY_FIELDS | {"chỉ thị sử dụng nguồn"}
                         for r in rows if len(scope_levels(r)) < 3 or scope_levels(r)[-1] == setup):
        return gap("catalog_owner", "Chưa xác định đủ điều khoản dùng nguồn.",
                   f"Xác minh chỉ thị hiện hành, phụ lục và phạm vi áp dụng cho {subject}.",
                   f"Chỉ báo khi Catalog xác nhận chỉ thị, dòng ký và quyền dùng số cho {subject}.")
    origin = re.escape(policy[1])
    place = printed_identity(directive) + re.escape(f", đợt {batch}, khi {setup}")
    stop = control("lệnh dừng tư vấn", "dừng báo số")
    stop_text = (re.fullmatch(rf"từ ({SHORT_DAY}), dừng tư vấn dung tích mọi vạch cho {place}\. "
                              r"muốn báo lại cần quyền đúng phạm vi cấp sau lệnh này\.", norm(stop["excerpt"])) if stop else None)
    barrier = civil_day(stop_text[1]) if stop_text else None
    as_of = civil_day(day)
    grants = sorted(by("quyền tư vấn"), key=lambda r: r["source_id"])
    grant_pattern = re.compile(rf"cấp ngày ({SHORT_DAY}), hiệu lực từ ngày ký đến hết ({SHORT_DAY})\. "
                               r"mở lại quyền báo dung tích ở vạch ([^,]+), " + re.escape(f"{name}, {variant}, {setup}")
                               + rf", đợt ([\w-]+)\. kết quả thẩm định giấy phép độc lập với {origin}\.")
    permits = [grant_pattern.fullmatch(norm(r["excerpt"])) if traced(r) and norm(r["raw_value"])=="mở lại"
               and not r["raw_unit"] else None for r in grants]
    grant = grants[0] if grants else None
    permit = permits[0] if permits else None
    needs = []
    reasons = []
    def need(reason, task):
        reasons.append(reason)
        needs.append(task)
    if not barrier:
        need("chưa xác thực lệnh dừng", f"Xác minh ngày ký và phạm vi lệnh dừng cho {subject}")
    issued = civil_day(permit[1]) if permit else None
    until = civil_day(permit[2]) if permit else None
    def covers(p):
        if not p or not barrier or p[3] != mark or p[4] != batch:
            return False
        start, end = civil_day(p[1]), civil_day(p[2])
        return bool(start and end and barrier < start <= as_of <= end)

    grant_reviews = list(zip(grants, permits))
    permitted = bool(permits) and all(covers(p) for p in permits)
    stop_pair = grant_stop_pair(grants, permits, covers) if not permitted else None
    if stop_pair and stop_pair[2] == "separate":
        grant = stop_pair[0]
        grants = [grant]
        permitted = True
        stop_pair = None
    grant_ids = ", ".join(r["source_id"] for r in grants)
    authority_followups = []
    for row, parsed in grant_reviews:
        excerpt = norm(row["excerpt"])
        if excerpt.endswith(BATCH_GRANT_STOP):
            scope_match = grant_pattern.fullmatch(excerpt.removesuffix(BATCH_GRANT_STOP))
            if scope_match and scope_match[4] == batch:
                ref = source_reference(row)
                trace = "" if traced(row) else "Xác thực revision và vị trí điều khoản trên bản gốc. "
                need(f"{row['source_id']} dừng mọi quyền tư vấn của đợt {batch.upper()}",
                     f"Theo {ref}, lệnh dừng bao trùm mọi quyền của đợt {batch.upper()}. "
                     f"{trace}Lấy văn bản gỡ lệnh hoặc văn bản ngoại lệ có thẩm quyền áp dụng cho {subject}; "
                     "xác thực phạm vi, ngày hiệu lực của văn bản và quyền tư vấn còn hiệu lực cho ngày hỏi")
                authority_followups.append("có văn bản gỡ lệnh hoặc ngoại lệ có thẩm quyền "
                                           f"áp dụng cho {day}, cùng quyền tư vấn còn hiệu lực")
        if parsed and parsed[3] == mark and parsed[4] == batch:
            start, end = civil_day(parsed[1]), civil_day(parsed[2])
            if start and end and as_of < start <= end and not any(covers(p) for p in permits):
                after = f"sau {stop['source_id']} {stop_text[1]}" if stop_text else "sau lệnh dừng đã xác minh"
                need(f"{row['source_id']} chỉ có hiệu lực từ {parsed[1]} đến hết {parsed[2]}, chưa tới ngày hiệu lực",
                     f"{source_reference(row)} chỉ có hiệu lực từ {parsed[1]} đến hết {parsed[2]}. "
                     f"Lấy quyền khác được cấp {after} và có hiệu lực cho {subject}")
                authority_followups.append(f"Catalog có quyền khác đúng phạm vi cho {day}")
            elif start and end and start > end:
                ref = source_reference(row)
                after = f" sau {stop['source_id']} {stop_text[1]}" if stop_text else " sau lệnh dừng đã xác minh"
                suspended = []
                for other in grants:
                    local = norm(other["excerpt"])
                    if local.endswith(LOCAL_GRANT_STOP):
                        base = grant_pattern.fullmatch(local.removesuffix(LOCAL_GRANT_STOP))
                        if base and base[3] == mark and base[4] == batch:
                            suspended.append(source_reference(other))
                excluded = ". Loại quyền đang bị dừng tại " + ", ".join(suspended) if suspended else ""
                need(f"{row['source_id']} ghi cấp {parsed[1]} nhưng hết hạn {parsed[2]}",
                     f"Đối chiếu mốc cấp {parsed[1]} và hết hạn {parsed[2]} với bản gốc {ref}. "
                     f"Lấy bản đính chính hoặc quyền khác xác nhận được quyền cho {subject}, cấp{after}{excluded}")
                authority_followups.append(f"Catalog xác minh được quyền bao phủ {day} "
                                           "bằng bản đính chính hoặc quyền khác hợp lệ")
    customer_followup = "Tôi sẽ báo khi Catalog xác minh xong phần còn thiếu cho đúng ngày và vạch."
    target_review = bool(stop_pair and stop_pair[2] == "trace_target")
    if target_review:
        plain, restricted, _ = stop_pair
        a, b = plain["source_id"], restricted["source_id"]
        inquiries = []
        conditional_revision = ""
        different_books = norm(plain["document"]) != norm(restricted["document"])
        if different_books:
            inquiries.append(f"xác minh {restricted['document']} và {plain['document']} ghi cùng một quyền hay hai quyền riêng")
        if norm(plain["revision"]) != norm(restricted["revision"]):
            revision_check = (f"tra quan hệ thay thế giữa {restricted['revision']} và {plain['revision']} "
                              f"và hiệu lực của từng điều khoản cho {day}")
            if different_books:
                conditional_revision = (f"Chỉ khi hai sổ ghi cùng một quyền hoặc có dẫn chiếu liên quan tới {a} "
                                        f"mới {revision_check}. ")
            else:
                inquiries.append(revision_check)
        interval = GRANT_LINE_RANGE.fullmatch(norm(restricted["locator"]))
        conditional_range = ""
        if interval:
            if not 0 < int(interval[2]) <= int(interval[3]) or (interval[1] and not int(interval[1])):
                range_check = f"xác minh lại địa chỉ {restricted['locator']} trên bản gốc và điều khoản bị dừng"
            else:
                missing = "mục và điều khoản" if not interval[1] else "điều khoản"
                range_check = f"tra {missing} thực sự bị dừng trong dải {restricted['locator']}"
            if different_books:
                conditional_range = f"Chỉ khi còn phải xác định đích lệnh {b} đối với {a} mới {range_check}. "
            else:
                inquiries.append(range_check)
        inquiry = ", đồng thời ".join(inquiries)
        need(f"chưa rõ lệnh {b} có dừng quyền {a} hay không",
             f"Đối chiếu bản gốc {source_reference(restricted)} với {source_reference(plain)} để {inquiry}. "
             f"Nếu {a} còn hiệu lực riêng cho {subject}, dùng {a}. {conditional_range}{conditional_revision}"
             f"Chỉ khi {a} cũng bị dừng hoặc chưa xác thực được, "
             f"lấy văn bản mở lại hoặc quyền thay đúng phạm vi cho {day}, cấp sau {stop['source_id']} {stop_text[1]}")
        if conditional_revision:
            customer_followup = (f"Catalog sẽ kiểm xem lệnh {b} trong {restricted['document']} có ràng buộc "
                                 f"quyền {a} trong {plain['document']} hay không. {conditional_revision}"
                                 f"Tôi chỉ báo khi Catalog xác nhận quyền cho {day}.")
        else:
            authority_followups.append(f"Catalog đối chiếu lệnh {b} với quyền {a} để {inquiry} "
                                       f"và xác nhận quyền báo số cho {day}")
    elif stop_pair and stop_pair[2] == "unlocated":
        plain, restricted, _ = stop_pair
        a, b = plain["source_id"], restricted["source_id"]
        missing = missing_grant_position(restricted["locator"])
        need(f"chưa xác định vị trí lệnh dừng trên {b} để biết quyền {a} có bị ràng buộc",
             f"Tra {missing} trên {source_reference(restricted)} rồi đối chiếu với {source_reference(plain)}. "
             f"Nếu lệnh chỉ dừng {b} và xác thực được hiệu lực riêng của {a} cho {subject}, dùng {a}. "
             f"Nếu {a} cũng bị dừng hoặc chưa xác thực được, chỉ báo khi có văn bản mở lại hoặc quyền thay "
             "hợp lệ đúng phạm vi và ngày hỏi")
        authority_followups.append(f"Catalog tra vị trí lệnh dừng trên {b}, kiểm xem lệnh có áp dụng "
                                   f"cho {a} và xác nhận được quyền cho {day}")
    elif stop_pair:
        plain, restricted, _ = stop_pair
        a, b = plain["source_id"], restricted["source_id"]
        need(f"Chưa rõ lệnh dừng trên {b} có ràng buộc {a} hay không",
             f"Đối chiếu bản gốc {source_reference(restricted)} với trích đoạn {a} tại cùng vị trí. "
             f"Nếu điều khoản chỉ dừng {b} và xác thực {a} có hiệu lực riêng cho {subject}, dùng {a}. "
             f"Nếu điều khoản cũng dừng {a}, chờ thông báo mở lại hoặc lấy quyền thay thế đúng phạm vi và ngày hỏi")
    elif not permitted and not authority_followups:
        faults = []
        if until and until < as_of:
            faults.append(f"hết hạn sau {permit[2]}")
        if permit and permit[3] != mark:
            faults.append(f"chỉ mở vạch {permit[3]}")
        if permit and permit[4] != batch:
            faults.append(f"sai đợt {permit[4].upper()}/{batch.upper()}")
        if issued and barrier and issued <= barrier:
            faults.append("chưa được cấp sau lệnh dừng")
        reason = f"{source_reference(grant)} " if grant else ""
        reason += ", ".join(faults) or "chưa có quyền độc lập đủ căn cứ"
        after = f" sau {stop['source_id']} {stop_text[1]}" if stop_text else " sau lệnh dừng đã xác minh"
        need(reason, f"{reason}. Lấy quyền độc lập cho {subject}, cấp{after}, còn hiệu lực vào ngày hỏi, ghi revision và vị trí")

    readings = [r for r in current if dated_volume_field(r)]
    primary = one(readings)
    result = None
    reading_issue = None
    independent_line_can_supply = not readings
    disputed = False
    alternative_journal = ""
    if authority_followups:
        customer_followup = "Tôi chỉ báo khi " + " và ".join(authority_followups) + "."
    elif stop_pair and not target_review:
        customer_followup = (f"Tôi sẽ nhờ Catalog kiểm bản gốc để biết {a} còn hiệu lực riêng hay cũng bị dừng theo {b}. "
                             "Nếu quyền cũng bị dừng, cần thông báo mở lại hoặc quyền thay thế cho ngày hỏi.")
    if primary:
        prefix = rf"ngày (?P<date>{SHORT_DAY}), catalog ký dòng đong trực tiếp đến vạch {re.escape(mark)} của {place}"
        result, error = dossier_reading(primary, prefix, rf"phép đo truy về bộ chuẩn riêng, độc lập với {origin}\.", day=as_of)
        if not result or not traced(primary):
            why = error or "thiếu revision hoặc vị trí dòng ký"
            independent_line_can_supply = error == "ngày đo chưa có hiệu lực"
            reading_issue = (why, f"Xác thực {source_reference(primary)} ({why}) hoặc lấy dòng ký độc lập đúng phạm vi")
    else:
        old = [source_reference(r) for r in same if r["state"]=="superseded" and dated_volume_field(r)]
        why = ("Dòng đo đã bị thay thế: " + ", ".join(old)) if old else "Chưa có một dòng đo chính hiện hành xác định"
        reading_issue = (why, why + ". Lấy dòng hiện hành đã ký độc lập đúng phạm vi, có revision và vị trí")

    evidence = [directive, stop, *grants]
    if annex:
        refs = [r for r in same if norm(r["document"]) == annex]
        cells = [r for r in refs if norm(r["field"]) == "ô trên biểu mẫu"]
        signed = [r for r in refs if norm(r["field"])=="dòng đối chứng đã ký" and r["state"]=="current"]
        counter = one(signed)
        check = None
        error = ""
        if counter:
            prefix = rf"dòng đối chứng hiện hành\. catalog ký phép đo riêng cho vạch {re.escape(mark)} của {place}"
            check, error = dossier_reading(counter, prefix, rf"phép đo độc lập với {origin}\.")
        memo = control("kết luận bằng văn bản","cho dùng căn cứ độc lập")
        waiver = None
        if memo and primary and grant and not signed:
            statement = (rf"catalog ký kết luận cho vạch {re.escape(mark)} của {place} ngày ({SHORT_DAY})\. "
                         + re.escape(f"đã kiểm {annex} không có dòng dung tích ký. cho phép dùng ")
                         + r"([^.!?]+?)" + re.escape(f" độc lập với {policy[1]}, theo ")
                         + "(?:" + "|".join(re.escape(norm(g["document"])) for g in grants) + ")"
                         + re.escape(" nếu quyền còn hiệu lực. biên bản này không cấp lại quyền tư vấn."))
            match = re.fullmatch(statement, norm(memo["excerpt"]))
            if match and civil_day(match[1]) == as_of:
                if match[2] == norm(primary["document"]):
                    waiver = memo
                else:
                    alternative_journal = match[2][0].upper() + match[2][1:]
        if waiver:
            evidence.append(waiver)
        elif alternative_journal:
            customer_followup = (f"Tôi sẽ báo khi Catalog xác thực dòng đo trong “{alternative_journal}” "
                                 f"hoặc có kết luận cho phép dùng {primary['source_id']} và quyền tư vấn đủ cho ngày hỏi.")
            need(f"{memo['source_id']} chỉ cho dùng “{alternative_journal}”, chưa cho dùng {primary['source_id']}",
                 f"Theo {source_reference(memo)}, xác thực dòng ký đúng phạm vi trong “{alternative_journal}” "
                 f"hoặc lấy kết luận đúng phạm vi cho phép dùng {primary['document']} ({primary['source_id']})")
        elif independent_line_can_supply and counter and (not check or not traced(counter)):
            reason, task, follow, wrong_mark = countercheck_remedy(counter, check, error, batch, mark)
            rights = f"quyền {grant_ids}" if permitted else "quyền được xác minh đúng phạm vi và ngày hỏi"
            task += f". Khi dòng này đủ căn cứ, dùng với {rights} và báo số"
            if not wrong_mark:
                task += (f". Chỉ khi không xác thực được dòng của sổ và cần dùng nhật ký khác, lấy dòng nhật ký đã ký, "
                         f"có hiệu lực cho {day} và kết luận bằng văn bản theo {directive['source_id']} cho phép dùng đúng dòng đó")
            need(reason, task)
            reading_issue = None
            promise = f"{follow}; tôi sẽ báo khi có dòng hợp lệ và {rights}."
            customer_followup = customer_followup + " " + promise if (stop_pair or authority_followups) else promise
        elif check:
            if independent_line_can_supply and traced(counter):
                result = check
                reading_issue = None
            else:
                evidence.append(counter)
            if not traced(counter):
                missing = " và ".join(k for k in ("revision","vị trí") if not usable_reference(counter["revision" if k=="revision" else "locator"]))
                need(f"dòng ký {counter['source_id']} thiếu {missing}",
                     f"Tra {missing} thực tế của dòng dung tích đã ký {source_reference(counter)}; nếu vẫn thiếu, xin kết luận bằng văn bản theo {directive['source_id']} cho phép dùng nhật ký độc lập")
            if result and result[0] != check[0]:
                disputed = True
                if target_review:
                    customer_followup = (customer_followup.rstrip(".") + " và đối soát hai dòng ký "
                                         f"{primary['source_id']}/{counter['source_id']} một lần, chốt số được dùng.")
                reconcile = signed_reconciliation([primary,counter], conditional=True,
                                                 difference_ml=fmt(abs(result[0]-check[0])/SCALES["ml"][1]))
                need("hai dòng ký có số khác nhau", "Khi cả hai dòng đủ truy vết, đúng phạm vi và còn lệch sau quy đổi, " + reconcile)
        else:
            details = " ".join(f"{documented_value(r)} là ô tham khảo chưa ký" +
                               (", bản đã bị thay thế." if r["state"]=="superseded" else ".") for r in cells)
            if counter:
                details += f" Loại {documented_value(counter)} vì {error}."
                signed_sku = re.search(r" của [^()]+\(([\w-]+)\),", counter["excerpt"], re.I)
                if signed_sku and norm(signed_sku[1]) != norm(sku):
                    details += f" Nhãn ghi {sku} nhưng trích đoạn ký ghi {signed_sku[1]}; cần dòng đính chính đúng SKU."
            need("chưa có dòng đối chứng dung tích đã ký đủ căn cứ",
                 f"{details} Tra dòng dung tích ký riêng hiện hành của {annex}, lấy revision và vị trí thật. "
                 f"Nếu vẫn thiếu, cần kết luận bằng văn bản theo {directive['source_id']} cho phép dùng nhật ký độc lập. "
                 "Nếu tìm thấy hai dòng đủ căn cứ mà còn lệch sau quy đổi, đối soát một lần rồi chốt nguồn và số")
    if reading_issue:
        need(*reading_issue)
    if needs:
        plan = ". ".join(needs).rstrip(".") + "."
        kept = []
        if permitted:
            kept.append("quyền " + grant_ids)
        if result and traced(result[1]) and not (disputed or alternative_journal):
            kept.append("dòng ký " + result[1]["source_id"])
        retained = (" Giữ " + " và ".join(kept) + ".") if kept else ""
        if disputed:
            retained += " Lưu cả hai dòng làm chứng cứ. Sales chỉ báo số theo dòng Catalog chốt, kèm giá trị, đơn vị, revision và vị trí nguồn."
        gaps = gap("catalog_owner", "Chưa báo dung tích vì " + ", ".join(reasons) + ".", plan + retained,
                   f"Chỉ báo {subject} sau khi Catalog hoàn tất phần sau. " + plan + retained)
        ticket = gaps[1][0][1]
        ticket["customer_followup"] = customer_followup
        if target_review and len(needs) == 1 and result and traced(result[1]):
            measurement = signed_volume_claim([result], target, subject, cite_reading=False)["calculation"]
            value = measurement["result"].replace(".", ",")
            ticket["resume_condition"] += (f" Khi Catalog xác nhận {a} còn hiệu lực riêng cho {day} "
                                           f"hoặc xác thực được quyền mở lại hay thay thế nêu trên, Sales được báo "
                                           f"{value} {measurement['unit']} theo dòng ký {result[1]['source_id']}.")
        return gaps
    claim = signed_volume_claim([result], target, subject, cite_reading=True)
    claim["source_ids"].extend(r["source_id"] for r in evidence)
    claim["calculation"]["qualifiers"].extend(r["excerpt"] for r in evidence)
    claim["text"] = claim["text"].rstrip(".") + f" theo quyền {grant_ids}."
    claim["_sales_delivery"] = claim["text"].rstrip(".")
    claim["_sales_complete"] = True
    return [claim], []


def dated_volume(q, rows, header, setup, mark, batch, day, records, display_day, verified_periods=(), separate_tickets=False,
                 mark_checks=None):
    metrics = {norm(r["field"]) for r in rows if dated_volume_field(r)}
    named = {m for m in metrics if contains(q, m)}
    options = named or metrics
    # A separately labelled countercheck cited by an annex is evidence to verify,
    # not another buyer-selected capacity. Never discard a competing primary reading.
    if not named and len(metrics) > 1:
        references = {rule.named_document for r in rows if register_directive(r)
                      and (rule := withdrawal_targets(r, batch, day)) and rule.named_document}
        options = {norm(r["field"]) for r in rows if dated_volume_field(r) and not
                   (norm(r["document"]) in references and norm(r["field"]) in {"dung tích đối chứng", "thể tích đối chứng"})}
    subject = f"Dung tích đến vạch {mark} của {header} khi {setup}, đợt {batch.upper()}, {display_day}"
    if len(options) > 1:
        return gap("customer", "Có nhiều đại lượng dung tích trên cùng hồ sơ.",
                   "Xác nhận đại lượng dung tích cần tra.", "Đã xác định một đại lượng duy nhất.")
    # Only volume units explicitly requested in the question determine presentation.
    targets = {ALIASES[u] for u in ("ml", "l", "lít") if contains(q, u)}
    other_target = re.search(r"\b(?:bao nhiêu|số) (" + UNIT_RE + r")(?!\w)", q)
    if len(targets) > 1 or (other_target and SCALES[ALIASES[other_target[1]]][0] != "volume"):
        return gap("customer", "Đơn vị khách muốn nhận chưa xác định được cho dung tích.",
                   "Xác nhận một đơn vị dung tích để báo lại.", "Khách chọn một đơn vị dung tích.")
    if any(norm(r["field"]) in DOSSIER_CONTROLS for r in rows):
        return signed_dossier(rows, records, setup, mark, batch, day, next(iter(targets), "ml"), subject)
    metric = next(iter(options), "")
    docs = [r for r in rows if norm(r["field"]) in AUTHORITY_FIELDS and
            (len(scope_levels(r)) == 2 or scope_levels(r)[-1] == setup)]
    directives = [r for r in rows if norm(r["field"]) == "chỉ thị sử dụng nguồn" and
                  (len(scope_levels(r)) == 2 or scope_levels(r)[-1] == setup)]
    if directives:
        return withdrawn_volume(rows, directives, docs, metric, mark, setup, batch, day,
                                next(iter(targets), "ml"), subject, records=records)
    expired_periods = []
    trace_repairs = {}
    trace_starts = {}
    grants, detail, excluded, barrier, need = effective_releases(
        docs, batch, day, mark, setup, [], expired_periods=expired_periods,
        trace_repairs=trace_repairs, trace_starts=trace_starts)
    permission = (", ".join(g["source_id"] for g in grants) + f" cho {display_day}") if grants else ""
    stop = f" sau lệnh {barrier[1]['source_id']} {barrier[2]}" if barrier else ""
    clearance = (f"đúng vạch {mark}, cấu hình {setup}, đợt {batch.upper()}, có hiệu lực{stop} "
                 f"cho {display_day}, có revision và vị trí điều khoản")
    grant_reviews = dict.fromkeys((g["source_id"] for g in grants), "")
    customer_review = {}
    claim, issues, promises = dated_measurement_rows(rows, metric, mark, setup, batch, day, next(iter(targets), "ml"),
                                                     subject, permission_basis=permission, authority_rows=docs,
                                                     grant_reviews=grant_reviews, trace_repairs=trace_repairs, customer_review=customer_review,
                                                     alternative_grant_scope=clearance, display_day=display_day,
                                                     cite_reading=bool(QUANTITY_ESTIMATE.search(q)))
    barred = customer_review.get("barred_permits", set())
    if barred:
        # Re-evaluate alternatives on the same date and after the same stop. A
        # prohibited permit must not authorize a claim or be proposed for repair.
        expired_periods, trace_repairs, trace_starts = [], {}, {}
        grants, detail, excluded, barrier, need = effective_releases(
            [r for r in docs if r["source_id"] not in barred], batch, day, mark, setup, [], expired_periods=expired_periods,
            trace_repairs=trace_repairs, trace_starts=trace_starts)
        excluded.update(dict.fromkeys(barred, "bị cấm dùng"))
        grant_reviews = {name: status for name, status in grant_reviews.items() if name not in barred}
    if grants and claim:
        if "selected_permit" in customer_review:
            grants = [g for g in grants if g["source_id"] == customer_review["selected_permit"]]
        claim["source_ids"].extend(g["source_id"] for g in grants)
        claim["text"] += " Số đo đã được mở lại theo " + ", ".join(g["source_id"] for g in grants) + "."
        if "independent_measurement_basis" in customer_review:
            permits = " và ".join(source_reference(g) for g in grants)
            amount = claim["calculation"]
            claim["_sales_delivery"] = (f"{subject}: {amount['result']} {amount['unit']} theo "
                                        f"{customer_review['independent_measurement_basis']} và quyền {permits}")
        return [claim], []
    reasons = [reason + "." for reason, _ in issues]
    work = [task for _, task in issues if task]
    outside = []
    followup = ""
    permission_work = ""
    if not grants:
        limit = f"sau lệnh {barrier[1]['source_id']} {barrier[2]}" if barrier else "sau lệnh dừng áp dụng"
        condition = f"quyền dùng lại số đo đúng vạch {mark}, đợt {batch.upper()}, cấu hình {setup}, có hiệu lực {limit} tại {display_day}"
        earlier_reading = barrier and any(observed < barrier[0] for observed, _, _, _ in verified_periods)
        later = [(start, source, end) for _, start, source, end in verified_periods
                 if earlier_reading and civil_day(start) > civil_day(day)]
        # An expired permit explains a lapse only if it superseded the applicable stop.
        last_expiry = max(((ends, source, start_label, end_label) for begins, ends, source, start_label, end_label in expired_periods
                           if barrier and begins > barrier[0]), default=None)
        if later and claim:
            start, source, end = min(later, key=lambda item: (civil_day(item[0]), item[1]))
            reasons.append(f"Riêng {display_day}, lệnh {barrier[1]['source_id']} chặn số đo ở vạch {mark}. "
                           f"{source} mở lại vạch này từ {start}" + (f" đến hết {end}" if end else "") + ".")
            followup = f"Catalog cần xác minh quyền dùng số đo cho {display_day} trước khi Sales báo lại."
            if end:
                followup = (f"Catalog sẽ kiểm tra quyền dùng số đo sau lệnh {barrier[1]['source_id']} "
                            f"cho {display_day} trước khi Sales báo lại.")
        elif not (need or last_expiry):
            reasons.append(f"Chưa xác nhận được {condition}.")
        generic = "Văn bản mở lại chưa có hiệu lực sau lệnh ngừng mới nhất."
        # A denial on the requested day says nothing about rights on earlier days.
        detail = detail.removesuffix(generic).strip()
        if detail:
            if followup:
                notice = next(r for r in docs if r["source_id"] == source)
                detail = detail.replace(f"{notice['document']} bản {notice['revision']} chỉ có hiệu lực từ {start}.", "").strip()
            if detail:
                reasons.append(detail)
        for row in rows:
            scope = scope_levels(row)
            if len(scope) == 3 and scope[2] != setup and norm(row["field"]) == "quyền dùng lại số đo":
                outside.append(f"{source_reference(row)} (ghi cấu hình {scope[2]})")
        if need:
            permission_work = f"bổ sung {need} và đối chiếu điều khoản để xác nhận {condition}"
            reasons.append(f"Riêng {display_day}, Sales còn thiếu {need} để xác minh quyền báo số ở vạch {mark}.")
            followup = f"Catalog sẽ đối chiếu điều khoản mở lại cho {display_day} trước khi Sales báo số."
            if separate_tickets:
                followup = f"Riêng {display_day}, Catalog sẽ đối chiếu {need} để xác nhận quyền báo số ở vạch {mark}."
        else:
            permission_work = (f"lấy văn bản quyền thay thế {clearance}" if barred else
                               f"xác nhận văn bản cấp {condition}")
            if last_expiry and not followup:
                _, source, first, last = last_expiry
                if not any(source == cited for _, _, cited, _ in verified_periods):
                    window = first if first == last else f"từ {first} đến hết {last}"
                    reasons.append(f"{source} đã mở vạch {mark} {window} sau lệnh {barrier[1]['source_id']}.")
                followup = (f"Catalog sẽ kiểm tra quyền dùng số đo ở vạch {mark} cho {display_day} "
                            f"sau khi {source} hết hạn, rồi Sales mới báo lại.")
            elif separate_tickets and barrier and not followup:
                followup = (f"Catalog sẽ kiểm quyền dùng số đo ở vạch {mark} sau lệnh {barrier[1]['source_id']} "
                            f"cho {display_day} trước khi Sales báo lại.")
    if not grants and customer_review.get("permit_only_reading"):
        denials = [f"{r['source_id']} {excluded[r['source_id']]}" for r in docs
                   if norm(r["field"]) == "quyền dùng lại số đo" and r["source_id"] in excluded]
        if denials:
            notice = ". ".join(denials)
            customer_review["dispute_notice"] += ". " + notice
            permission_work += f". Căn cứ cần thay hoặc bổ sung: {notice}"
    if not grants and customer_review.get("replacement_permit_bases"):
        if last_expiry:
            _, expired_id, _, end_label = last_expiry
            permission_work += f" thay cho {expired_id} đã hết hiệu lực sau {end_label}"
        restricted = " và ".join(customer_review["replacement_permit_bases"])
        permission_work += (f". Chỉ rà căn cứ của văn bản quyền mới nếu văn bản đó thực sự "
                            f"dựa vào {restricted} bị cấm")
    if not grants and customer_review.get("conditional_permit_reviews"):
        conditions = [f"nếu chọn {name}, rà soát {name} theo {source} trước khi dùng"
                      for name, source in dict.fromkeys(customer_review["conditional_permit_reviews"])]
        if claim or "dispute_notice" in customer_review:
            permission_work += ". Khi tìm được văn bản, " + "; ".join(conditions)
        if claim:
            permission_work += f". Hoặc dùng một văn bản quyền độc lập {clearance} cho dòng đo {', '.join(claim['source_ids'])}"
        if customer_review.get("reading_waits_only_for_permit"):
            reading_ids = ", ".join(claim["source_ids"])
            followup = (f"Dòng đo {reading_ids} đã đủ. Tôi sẽ báo theo dòng này khi Catalog xác nhận "
                        f"quyền dùng số đúng vạch cho {display_day}{stop}.")
    cited_trace = None
    if "pending_reading_grant" in customer_review:
        reviews = customer_review["pending_reading_grant"]
        if grants:
            steps = []
            for row in grants:
                name = row["source_id"]
                origins = " và ".join(dict.fromkeys(reviews[name]))
                steps.append(f"nếu chọn {source_reference(row)}, hoàn tất rà soát {name} theo {origins}")
            permission_work = ("xử lý riêng quyền báo số: " + "; ".join(steps) +
                               ". Hoặc dùng một quyền thay thế đã xác minh " + clearance)
            options = " hoặc ".join(
                f"rà soát {row['source_id']} theo " + " và ".join(dict.fromkeys(
                    ref.partition(" · ")[0] for ref in reviews[row["source_id"]])) for row in grants
            )
            permission_notice = f"Nếu chọn quyền hiện có, Catalog cần {options}"
        else:
            # effective_releases already evaluated date, mark, lot, and the latest
            # stop. Reuse its specific exclusions in the two standalone fields.
            # Cite the selected repair once per field; keep exclusions for other permits.
            cited_trace = next((name for name, repair in trace_repairs.items() if repair == need), None)
            denied = [f"{row['source_id']} {excluded[row['source_id']]}" for row in docs
                      if norm(row["field"]) == "quyền dùng lại số đo" and row["source_id"] in excluded
                      and row["source_id"] != cited_trace]
            if cited_trace:
                trace = f"{need}, ghi {trace_starts[cited_trace]}"
                permission_work = f"xác định {trace}, rồi xác nhận {condition}"
                permission_notice = ". ".join([f"Catalog cần xác định {trace}", *denied])
            else:
                permission_notice = ". ".join(denied) or detail.strip(".") or "Chưa có văn bản mở lại đúng phạm vi"
            if denied:
                permission_work += ". Căn cứ loại hoặc cần bổ sung: " + ". ".join(denied)
            if barrier:
                permission_notice = permission_notice.replace(source_reference(barrier[1]), barrier[1]["source_id"])
        customer_review["dispute_notice"] += ". " + permission_notice.rstrip(".")
    refs = "; ".join(source_reference(r) + (f" ({excluded[r['source_id']]})" if r["source_id"] in excluded else "")
                     for r in docs if r["source_id"] != cited_trace)
    if claim:
        refs += "; " + "; ".join(source_reference(r) for r in rows if r["source_id"] in claim["source_ids"])
    if outside:
        refs += "; " + "; ".join(outside)
    if issues and not grants:
        reasons.append("Tôi chỉ báo lại khi cả kết luận đo đã xác minh và quyền mở lại đều đủ.")
        if followup:
            order = f" sau lệnh {barrier[1]['source_id']}" if barrier else ""
            followup = (f"Sales chỉ báo số cho {display_day} khi Catalog xác minh được cả phiếu đo đã ký đúng vạch "
                        f"{mark}, cấu hình {setup}, đợt {batch.upper()} và quyền dùng số đo{order} còn hiệu lực cho ngày đó.")
    steps = " và ".join(work)
    if permission_work:
        steps = (steps + ". Trước khi Sales báo số, Catalog phải " if steps else "") + permission_work
    release_steps = steps + "."
    joint_grant = customer_review.get("joint_grant", False)
    if customer_review.get("grant_sources"):
        grant_only = customer_review.get("grant_only_steps", {})
        measurement_work = [task.removeprefix(grant_only.get(i, "")).lstrip("; ") for i, (_, task) in enumerate(issues)]
        release_steps = " và ".join(filter(None, measurement_work)) + "."
        for name, refs_for_grant in customer_review["grant_sources"].items():
            origins = " và ".join(origin for origin, _ in refs_for_grant)
            grant_ref = refs_for_grant[0][1]
            clearance = (f", rồi kiểm quyền {name} còn hiệu lực" if joint_grant else " và quyền còn hiệu lực")
            release_steps += (f" Dù dùng dòng đo gốc hay nguồn đo thay thế, nếu dựa vào {name}, Catalog phải xác nhận đã rà soát "
                              f"{grant_ref} theo {origins}{clearance} cho {display_day} trước khi Sales báo số.")
    resume = f"Sales chỉ được báo {subject} sau khi Catalog " + release_steps
    if claim and customer_review.get("verified_basis"):
        resume = f"Sales chỉ được báo {subject} theo {customer_review['verified_basis']} sau khi Catalog " + release_steps
    action = f"{subject}. Catalog cần " + (release_steps if joint_grant else steps + ".")
    if customer_review.get("mixed_source_steps"):
        clearance = f"quyền {permission}" if grants else "quyền dùng lại còn hiệu lực cho ngày hỏi sau lệnh dừng"
        branches = (" " + " ".join(customer_review["mixed_source_steps"])
                    + f" Nếu có nguồn độc lập hiện hành, có dòng dung tích riêng đã ký, đủ giá trị, đơn vị, "
                      f"revision, vị trí, đúng vạch, cấu hình, đợt và {clearance}, Sales báo ngay theo nguồn đó.")
        action += branches
        resume += branches
    for cell_check in customer_review.get("cell_checks", ()):
        action += " " + cell_check
    if claim:
        action += " Phiếu đo đúng phạm vi đã có."
    elif any(grant_reviews.values()):
        for name, status in grant_reviews.items():
            if status == "required" and not (joint_grant and name in customer_review["grant_sources"]):
                action += (f" Đã có văn bản {name} đúng đợt {batch.upper()} và {display_day}; "
                           f"chỉ được dùng {name} sau khi Catalog xác nhận kết quả rà soát {name}.")
            elif status == "possible":
                action += f" Văn bản {name} đúng đợt và ngày; Catalog cần xác định ghi chú có ràng buộc {name} hay không."
    elif grants and not customer_review.get("routed_review"):
        action += " Quyền dùng lại đúng phạm vi đã có."
    if refs.strip("; "):
        action += " Căn cứ: " + refs.strip("; ") + "."
    if customer_review.get("other_batch_readings"):
        action += " Phiếu khác đợt đã loại: " + "; ".join(customer_review["other_batch_readings"]) + "."
    if issues or claim:
        excluded_reads = excluded_readings(records, rows[0], setup, mark, batch, metric)
        if excluded_reads:
            if issues:
                action += " Phiếu đo đã loại: " + "; ".join(ref for _, ref in excluded_reads) + "."
            retired = [(r, ref) for r, ref in excluded_reads if r["state"] == "superseded" and r["sku"] == rows[0]["sku"]]
            if retired:
                if customer_review.get("checking_linked_reading"):
                    old_ids = [r["source_id"] for r, _ in retired]
                    customer_review["dispute_notice"] += ". " + " và ".join(old_ids) + " đã bị thay thế"
                selected = ""
                if claim:
                    selected = " tại " + "; ".join(source_reference(r) for r in rows if r["source_id"] in claim["source_ids"])
                resume += " Chỉ dùng dòng đo đã ký hiện hành" + selected + ", loại " + "; ".join(ref for _, ref in retired) + "."
    claims, gaps = gap("catalog_owner", " ".join(reasons), action, resume)
    if followup or promises:
        gaps[0][1]["customer_followup"] = " ".join(filter(None, [*promises, followup]))
    if "dispute_notice" in customer_review:
        promise = customer_review.get("dispute_followup", "Tôi sẽ báo khi Catalog chốt một số đo có nguồn và xác nhận quyền báo số")
        gaps[0][1].update(customer_reason=customer_review["dispute_notice"] + ".",
                          customer_followup=f"{promise} cho {display_day}{stop}.")
    elif (not grants and barrier and last_expiry and not later and not need and len(issues) == 1
            and "pending_signed_line" in customer_review):
        notice = detail or f"{last_expiry[1]} đã hết hiệu lực sau {last_expiry[3]}."
        followup = (f"Tôi sẽ báo dung tích cho {display_day} khi Catalog {customer_review['pending_signed_line']} "
                    f"và xác nhận quyền dùng lại số cho vạch {mark}, cấu hình {setup}, đợt {batch.upper()} "
                    f"sau lệnh {barrier[1]['source_id']} còn hiệu lực cho ngày đó.")
        gaps[0][1].update(customer_reason=notice, customer_followup=followup)
    elif ("citation" in customer_review and not grants and barrier and not need
            and (last_expiry or (customer_review["has_signed_locator"] and not detail and len(issues) == 1 and not later))):
        order = f" sau lệnh {barrier[1]['source_id']}"
        followup = (f"Tôi sẽ báo dung tích cho {display_day} khi Catalog đối chiếu {customer_review['citation']} "
                    f"và xác nhận quyền dùng lại số ở vạch {mark}, cấu hình {setup}, đợt {batch.upper()}{order} cho ngày đó.")
        notice = detail or (f"{last_expiry[1]} đã hết hiệu lực sau {last_expiry[3]}." if last_expiry
                            else "Quyền dùng số sau lệnh dừng còn chờ xác nhận.")
        gaps[0][1].update(customer_reason=notice, customer_followup=followup)
    elif "question" in customer_review and len(issues) == 1:
        # Render the scoped review once for the buyer. The ticket and its standalone
        # release condition retain the full source and permission checks.
        sid = customer_review["signed"]
        inquiry = f"Tôi sẽ nhờ Catalog đọc ghi chú trên {customer_review['source']} để {customer_review['question']}."
        if grants:
            sources = ", ".join(grant_reviews)
            response = (f"Nếu cả dòng đo {sid} và quyền {sources} đều ngoài phạm vi rà soát, "
                        f"tôi sẽ báo theo {sid} và {permission}. Nếu một hoặc cả hai bị ràng buộc, "
                        "tôi sẽ báo sau khi Catalog xác nhận từng chứng từ liên quan.")
        else:
            if detail:
                inquiry += " " + detail
            order = f" sau lệnh {barrier[1]['source_id']}" if barrier else ""
            requirement = f"văn bản cấp quyền dùng số ở vạch {mark} cho {display_day}{order}"
            if need:
                requirement += f" với {need} đã đối chiếu"
            response = (f"Dù dòng đo {sid} nằm ngoài phạm vi rà soát, tôi chỉ báo khi Catalog xác nhận {requirement}. "
                        "Nếu ghi chú ràng buộc dòng đo hoặc văn bản mở lại, Catalog còn phải xác nhận từng chứng từ liên quan.")
        gaps[0][1].update(customer_reason=inquiry, customer_followup=response)
    if mark_checks is not None:
        if issues and not grants:
            task = "xác minh cả phiếu đo đã ký và quyền dùng số còn hiệu lực"
        elif issues:
            task = "xác minh phiếu đo đã ký đúng phạm vi"
        else:
            task = "kiểm quyền dùng số" + (f" sau lệnh {barrier[1]['source_id']}" if barrier else "")
        if need:
            task += f", gồm {need}"
        # A rejection requiring correction or adjudication matters to the buyer.
        for reason, _ in issues:
            if reason.startswith(("Trên phiếu ", "Các phiếu hiện hành")):
                task += f" ({reason})"
        if promises:
            task += " (" + " ".join(promises) + ")"
        mark_checks.append(task)
    return claims, gaps


RELATIVE_DAY = (r"(?:(?:đầu |cuối )?(?:tuần|tháng) (?:này|sau|tới|trước)"
                r"|(?:sáng|chiều|tối) mai|hôm (?:nay|qua|sau)|ngày (?:mai|kế tiếp))")
CALENDAR_DAY = re.compile(r"(?:ngày )?(\d{1,2})(?:(?: tháng |/)(\d{1,2})(?:(?: năm |/)(\d{4}))?)?")
DATE_ITEM = rf"(?:{CALENDAR_DAY.pattern}|{RELATIVE_DAY})"
DAY_JOIN = r"(?:, *(?:(?:cũng có thể|hoặc|và) )?| (?:hoặc|hay|và|đến|tới) | *[–-] *)"
DAY_LIST = re.compile(rf"(?<![\w/-])(?:từ )?{DATE_ITEM}(?:{DAY_JOIN}{DATE_ITEM})*(?![\w/–-])")
INTERVAL_RESUME = ("Khi khách xác nhận khoảng cần tra, Sales kiểm phiếu đo, lệnh dừng và quyền mở lại "
                   "đúng vạch, cấu hình và đợt cho từng ngày, gồm cả các ngày ở giữa. "
                   "Chỉ báo dung tích cho những ngày đủ cả số đo và quyền sử dụng.")


def requested_reading_days(primary):
    """Bind one calendar expression; leave alternative marks, batches and negations visible."""
    spans = [m for m in DAY_LIST.finditer(primary)
             if re.search(r"ngày|tháng|/|" + RELATIVE_DAY, m[0])]
    if len(spans) != 1:
        return [], primary, [], False
    match, = spans
    before, after = primary[:match.start()], primary[match.end():]
    remainder = before + " " + after
    strict = re.search(r"\b(trước|sau) *$", before)
    exclude = re.search(r"\b(?:ngoại trừ|trừ) *$", before)
    inclusive = re.match(r"\s*(trở (?:đi|về trước)|về (?:sau|trước))\b", after)
    point_in_time = re.fullmatch(r"\s*đến\s*", before) and after.startswith(",")
    if not point_in_time and re.search(r"\b(?:kể từ|(?<!tính )đến) *$", before):
        return [], primary, [], False
    if exclude:
        remainder = before[:exclude.start()] + " " + after
    if re.search(r"\b(?:ngày \d|\d{1,2}/\d|từ ngày|trừ ngày)\b", remainder):
        return [], primary, [], False
    expression = match[0]
    items = [m[0] for m in re.finditer(DATE_ITEM, expression)]
    interval = bool(re.search(r" (?:đến|tới) |[–-]", expression))
    if ((expression.startswith("từ ") and not (interval or inclusive)) or (interval and len(items) != 2)
            or ((strict or inclusive) and len(items) != 1) or (inclusive and (strict or exclude))):
        return [], primary, [], False

    # Resolve a shared suffix right to left (12, 14 và 17/9). Relative
    # expressions are never filled using the machine clock.
    dates, questions = [], []
    suffix = None
    for index, item in reversed(list(enumerate(items))):
        parts = CALENDAR_DAY.fullmatch(item)
        if not parts:
            field = ("ngày bắt đầu" if index == 0 else "ngày kết thúc") if interval else "ngày cụ thể"
            questions.append(f"Cho biết {field} của “{item}”.")
            suffix = None
            continue
        d, m, y = parts.groups()
        if m:
            suffix = (m, y)
        if not suffix:
            questions.append(f"Cho biết tháng và năm nếu có của ngày {int(d)}.")
            continue
        m, y = suffix
        label = f"ngày {int(d)} tháng {int(m)}" + (f" năm {y}" if y else "")
        if civil_day(label):
            dates.append(label)
        elif not y and (int(d), int(m)) == (29, 2):
            questions.append("Cho biết năm của ngày 29 tháng 2 để kiểm tra ngày nhuận.")
        else:
            questions.append(f"Xác nhận ngày hợp lệ thay cho {label}.")
    dates.reverse()
    questions.reverse()
    if exclude:
        exclusion = expression
        if dates and not questions and not interval:
            exclusion = " và ".join(dates)
        if len(dates) > 1 and re.search(r"\b(?:hoặc|hay)\b", expression):
            return [], remainder, [f"Anh/chị muốn tra ngày hoặc khoảng nào? Với {exclusion}, "
                                   "anh/chị muốn loại ngày nào hay loại tất cả?"], True
        return [], remainder, [f"Sau khi loại {exclusion}, anh/chị muốn tra ngày nào hoặc khoảng nào?"], True
    if strict:
        return [], remainder, [f"Anh/chị muốn tra ngày cụ thể hoặc khoảng nào {strict[1]} {expression}?"], True
    if inclusive:
        edge = "ngày bắt đầu" if "trước" in inclusive[1] else "ngày kết thúc"
        questions.append(f"Cho biết {edge} của khoảng cần tra.")
        return dates, remainder, questions, True
    if interval and len(dates) == 2:
        first, last = map(civil_day, dates)
        has_year = " năm " in dates[0]
        length = (last - first).days
        if has_year != (" năm " in dates[1]) or length < 0:
            return [], remainder, [f"Xác nhận hai đầu mốc và năm của khoảng “{expression}”."], True
        if length > 365:
            return [], remainder, ["Cho biết khoảng tối đa 366 ngày cần tra trong một lượt."], True
        dates = []
        for offset in range(length + 1):
            current = first + timedelta(days=offset)
            if not has_year and (current.month, current.day) == (2, 29):
                questions.append("Cho biết năm để xác định có ngày 29 tháng 2 trong khoảng này.")
                continue
            dates.append(f"ngày {current.day} tháng {current.month}" + (f" năm {current.year}" if has_year else ""))
    return list(dict.fromkeys(dates)), remainder, list(dict.fromkeys(questions)), interval


def dated_mark_days(primary, rows, header, setup, mark, batch, days, records, mark_checks):
    """Evaluate and group dates for just one mark; permissions never cross marks."""
    def for_day(day, label, verified=(), separate=False, checks=None):
        return dated_volume(primary, rows, header, setup, mark, batch,
                            day, records, label, verified, separate, checks)

    result, gaps = [], []
    # A common display label compares the complete result (including the actual
    # authorizing documents). Each date is still evaluated on its own evidence.
    groups = [days] if days else []
    periods = []
    separate = mark_checks is not None
    if len(days) > 1:
        by_day = {day: for_day(day, "") for day in days}
        groups = [list(group) for _, group in groupby(days, key=by_day.__getitem__)]
        separate = separate or sum(any(a["role"] == "catalog_owner" for _, a in by_day[group[0]][1])
                       for group in groups) > 1
        # Only describe a reopening affirmed by a dated claim on this very request.
        # The document's effective start can precede the first later date the buyer asks about.
        cited = {}
        for day, (claims, _) in by_day.items():
            for claim in claims:
                for source in claim["source_ids"]:
                    cited.setdefault(source, []).append(civil_day(day))
        for row in rows:
            if row["source_id"] in cited and norm(row["field"]) == "quyền dùng lại số đo":
                text = norm(row["excerpt"]).removesuffix(".")
                classic = ORDER_PERIOD.fullmatch(text)
                _, start, end_date, _ = classic.groups() if classic else dated_order(text, setup)
                periods.append((min(cited[row["source_id"]]), start, row["source_id"], end_date))
    for applicable in groups:
        label = ", ".join(applicable[:-1]) + " và " + applicable[-1] if len(applicable) > 1 else applicable[0]
        needs = [] if mark_checks is not None else None
        claims, missing = for_day(applicable[0], label, periods, separate, needs)
        for need in needs or ():
            mark_checks.setdefault(need, []).extend(applicable)
        result.extend(claims)
        gaps.extend(missing)
    return result, gaps


def dated_request_parts(q, sku):
    # A complete, independent component question can precede or follow the
    # measurement. Keep its own field and subject together through source lookup.
    component_parts = []
    q = re.sub(r"([.?!;])\s+(?:ghi giúp|(?:xin )?nói thêm|(?:xin )?cho biết (?:thêm|cả))\s+(?=màu |khối lượng |trọng lượng )", r"\1 ", q)
    standalone = re.compile(r"(?:^|(?<=[.!?;])\s+)(?:(?:vui lòng )?cho (?:tôi )?biết|tôi (?:cũng )?cần) "
                            r"((?:màu|khối lượng|trọng lượng) (?:của )?[^\W\d_]+(?: [^\W\d_]+){0,5})"
                            r"(?=[.!?;]|$)")
    def take_component(match):
        field = match[1]
        if re.search(r"\b(?:khi|nếu|chưa|không|hoặc|và|vạch|đợt|lô|ngày|trừ|nhưng|tối đa|ước tính)\b", field):
            return match[0]
        component_parts.append(field)
        return " "
    q = standalone.sub(take_component, q)
    # A section after the volume question may ask for independent facts. Route
    # unrecognised follow-ups explicitly rather than silently dropping the request.
    field_start = r"(?:màu|khối lượng|trọng lượng|giá|tồn kho|giao hàng|chiều cao|chất liệu)"
    follow = re.split(r"(?:[.?!;]\s+|,\s*(?:còn )?|\s+và\s+)(?=(?:(?:(?:xin |vui lòng )?ghi "
                      r"(?:giúp tôi )?(?:luôn |thêm |cả )?|cho tôi (?:cả )?|tôi (?:cũng )?cần )?" + field_start + r")\b)",
                      q, maxsplit=1)
    if len(follow) == 2:
        component_parts.extend(question_parts(follow[1], sku))
    return follow[0], list(dict.fromkeys(component_parts))


QUANTITY_ESTIMATE = re.compile(r"\bvạch ([\w-]+(?: [\w-]+)*?) (ước tính )(?=(?:là )?bao nhiêu (?:ml|lít|l)\b)")


def requested_marks(primary):
    return set(re.findall(r"\bvạch ([\w-]+(?: [\w-]+)*?)(?=\s+(?:khi|lúc|ứng với|vào|cho ngày (?=\d)|ngày (?=\d)|của|trên|"
                          r"chứa (?=bao nhiêu\b)|là|được|có|cho|thì|bao nhiêu|(?:hoặc|hay|và) vạch)|[,;:.!?]|$)", primary))


def missing_dated_variant(question, sku, variant):
    """Make a request for evidence using only the buyer's selectors."""
    primary, components = dated_request_parts(question, sku)
    fields = list(dict.fromkeys(component_field(c) for c in components))
    if any(not field.startswith(("màu ", "khối lượng ", "trọng lượng ")) or
           any(contains(field, term) for term in ("tồn kho", "giao hàng", "đặt hàng", "báo giá", "giảm giá", *TECH, *CERT))
           for field in fields):
        # Other requests keep the existing identity gate and cannot acquire a
        # per-field permission to respond from a Catalog document.
        return None
    days, _, questions, _ = requested_reading_days(primary)
    marks = sorted(requested_marks(primary))
    batches = sorted(set(BATCH.findall(primary)))
    setups = sorted({m[1] for m in re.finditer(r"\b(?:khi|lúc) ([^,;.!?]+?)(?=,|\s+thì\b|[;.!?]|$)", primary)})
    bound = len(batches) == len(setups) == 1 and marks and days and not questions
    if bound:
        config = f"{sku} {variant}, đợt {batches[0].upper()}, khi {setups[0]}"
        scope = config + ", " + " và ".join("vạch " + m for m in marks) + ", " + ", ".join(days)
    else:
        scope = f"{sku} {variant} theo yêu cầu của khách “{question.strip()}”"
    evidence = f"phiếu đo đã ký đúng phạm vi và quyền dùng số còn hiệu lực sau lệnh dừng áp dụng (nếu có) cho {scope}"
    action = f"Đối chiếu nhãn {sku} {variant}. Xác minh {evidence}, ghi giá trị, đơn vị, revision và vị trí nguồn."
    resume = f"Sales chỉ báo dung tích khi Catalog xác nhận {evidence}."
    if bound and len(marks) > 1:
        resume = (f"Với {config}, {', '.join(days)}, Sales được báo riêng từng vạch. "
                  + " ".join(f"Chỉ báo vạch {m} khi Catalog xác nhận phiếu đo đã ký cho vạch {m} "
                             "và quyền dùng số của chính vạch đó còn hiệu lực sau lệnh dừng áp dụng (nếu có)."
                             for m in marks))
    pending = "dung tích"
    if fields:
        extra = " và ".join(fields)
        pending += ", " + extra
        for field in fields:
            condition = "điều kiện áp dụng"
            if field.startswith("màu "):
                condition = "mặt quan sát và điều kiện lớp phủ nếu có"
            elif field.startswith(("khối lượng ", "trọng lượng ")):
                condition = "điều kiện cân và phụ kiện có mặt hoặc đã tháo"
            source = f"nguồn hiện hành cho {field} đúng bộ phận của {sku} {variant}, ghi rõ {condition}"
            action += f" Tra {source}."
            resume += f" Sales được báo riêng {field} khi Catalog xác minh {source}."
    _, gaps = gap("catalog_owner", f"Chưa có phiếu xác nhận {variant} của {sku}.", action, resume)
    gaps[0][1]["customer_followup"] = f"Tôi sẽ nhờ Catalog kiểm {pending} của {variant} và báo lại từng phần khi đủ căn cứ."
    return [], gaps


def dated_question(q, rows, header, records):
    """Collect dossier selectors across sentences before routing independent requests."""
    primary, component_parts = dated_request_parts(q, rows[0]["sku"])
    reading_request = primary
    # “ước tính ... bao nhiêu mL” can modify the requested answer. Never turn
    # uncertainty about the configuration, a source, or a limit into permission.
    amount_query = QUANTITY_ESTIMATE.search(primary)
    ambiguous_marks = ()
    if amount_query:
        label = "vạch " + amount_query[1]
        longer = label + " ước tính"
        if not any(contains(norm(row["excerpt"]), longer) for row in rows):
            primary = primary[:amount_query.start(2)] + primary[amount_query.end(2):]
        else:
            def documented_label(text):
                pattern = re.compile(r"(?<!\w)" + re.escape(text) + r"(?= (?:được chốt là|được báo là|là|khi)\b)")
                return any(pattern.search(norm(row["excerpt"])) for row in rows
                           if dated_volume_field(row) or norm(row["field"]) in AUTHORITY_FIELDS)
            if documented_label(label) and documented_label(longer):
                ambiguous_marks = (label, longer)
    batches = set(BATCH.findall(q))
    days, scope_text, day_questions, interval = requested_reading_days(primary)
    marks = requested_marks(primary)
    for short in tuple(marks):
        long = short + " chứa"
        if not contains(primary, f"vạch {long} bao nhiêu"):
            continue
        def in_sources(label):
            term = r"\bvạch " + re.escape(label) + r"(?= khi | (?:được chốt |được báo )?là |[.,;!?]|$)"
            return any(re.search(term, norm(r["excerpt"])) for r in rows
                       if dated_volume_field(r) or norm(r["field"]) in AUTHORITY_FIELDS)
        if in_sources(long):
            if in_sources(short):
                ambiguous_marks = ("vạch " + short, "vạch " + long)
            else:
                marks.remove(short)
                marks.add(long)
    scopes = {scope_levels(r)[-1] for r in rows if len(scope_levels(r)) == 3 and
              (norm(r["field"]) in AUTHORITY_FIELDS | DOSSIER_CONTROLS or "volume" in families(norm(r["field"])))}
    end = r"(?=\s*(?:[,.;:?!]|$)|\s+(?:trên|của|ngày|đợt|lô|là|được|thì|(?:chứa|giữ) được bao nhiêu|ở vạch|tại vạch)\b)"
    configs = {s for s in scopes if re.search(r"(?<![\w-])" + re.escape(s) + end, primary)}
    qualifiers = re.findall(r"\b(?:không|ngoại trừ|trừ|hoặc|hay|thay vì|thay cho|nhưng|ước tính|tối đa|tối thiểu)\b", scope_text)
    # The product and marks can themselves contain a property word. Remove only
    # source-bound names from the property check; leave the buyer's actual ask intact.
    property_text = primary
    if len(configs) == 1 and any(norm(r["field"]) in DOSSIER_CONTROLS for r in rows):
        config = re.escape(next(iter(configs)))
        property_text = re.sub(r"\b(?:khi|lúc) " + config + end, " ", property_text)
    if families(primary) - {"volume"}:
        identity_name = " ".join(scope_levels(rows[0])[:2])
        if identity_name:
            property_text = re.sub(r"(?<!\w)" + re.escape(identity_name) + r"(?!\w)", " ", property_text)
        property_text = variant_question(property_text, rows[0]["sku"], {norm(r["scope"]) for r in rows})
        # An annotated SKU may be separated from its product noun by an inserted comma.
        noun = re.escape(scope_levels(rows[0])[0])
        property_text = re.sub(r"(?<!\w)" + noun + r"(?=\s*,\s*" + sku_annotation(rows[0]["sku"]) + ")",
                               " ", property_text)
        for mark in marks:
            label = "vạch " + mark
            boundary = r"(?<!\w)" + re.escape(label) + r"(?!\w)"
            in_record = re.compile(boundary + r"(?= khi | trên | (?:được |là )| và vạch |[.,;!?]|$)")
            signed_label = re.compile(boundary + r" của " + printed_identity(rows[0]) + r", đợt ")
            if (any(in_record.search(norm(row["excerpt"])) for row in rows
                    if dated_volume_field(row) or norm(row["field"]) in AUTHORITY_FIELDS)
                or any(signed_label.search(norm(row["excerpt"])) for row in rows
                       if norm(row["field"]) in {"dòng đối chứng đã ký","dung tích sử dụng"})):
                property_text = re.sub(boundary, " ", property_text)
    other_request = (re.search(r"\b(?:giá|đặt hàng|tồn kho|giao hàng|giảm giá|cam kết)\b", primary)
                     or families(property_text) - {"volume"} or any(contains(primary, term) for term in (*TECH, *CERT)))
    # Distinguish a choice between explicitly named marks from a disjunction elsewhere.
    mark_join = ""
    if len(marks) == 2:
        options = "(?:" + "|".join(re.escape(mark) for mark in sorted(marks, key=len, reverse=True)) + ")"
        pair = re.search(r"\bvạch (" + options + r") (hoặc|hay|và) vạch (" + options + r")(?!\w)", primary)
        if pair and {pair[1], pair[3]} == marks:
            mark_join = pair[2]
    mark_qualifiers = [mark_join] if mark_join in ("hoặc", "hay") else []
    only_mark_choice = (len(marks) == 2 and len(days) == len(configs) == len(batches) == 1
                        and not day_questions and not other_request and qualifiers in (["hoặc"], ["hay"])
                        and re.search(r"\b(?:hoặc|hay) vạch ", primary))
    by_mark = []
    if (ambiguous_marks and len(days) == len(configs) == len(batches) == 1 and not day_questions
            and not other_request and qualifiers in ([], ["ước tính"])):
        batch, = batches
        setup, = configs
        result, gaps = gap("customer", "Có hai tên vạch phù hợp với cách hỏi.",
                           f"Anh/chị muốn tra {ambiguous_marks[0]} hay {ambiguous_marks[1]}?",
                           f"Khi khách chọn vạch, Sales kiểm phiếu đo đã ký và quyền mở lại của đúng vạch đó "
                           f"cho {header}, đợt {batch.upper()}, khi {setup}, {days[0]} trước khi báo dung tích.")
    elif only_mark_choice:
        choices = " hay ".join(f"vạch {mark}" for mark in sorted(marks))
        result, gaps = gap("customer", "Chưa rõ mốc ngày áp dụng cho vạch nào.",
                           f"Cho {days[0]}, anh/chị muốn tra {choices}? Nếu cần tra vạch khác vào ngày khác, xin ghi rõ ngày đó.",
                           "Khi khách xác nhận vạch và ngày tương ứng, Sales kiểm phiếu đo, lệnh dừng và quyền mở lại đúng vạch tại ngày đó.")
    elif ((len(marks) == 1 or mark_join) and sorted(qualifiers) in
          (sorted(["không", *mark_qualifiers]), sorted(["ước tính", "không", *mark_qualifiers]))
          and not other_request and len(configs) == len(batches) == 1
          and re.search(r"\b(?:khi|lúc) (?:ước tính )?không " + re.escape(next(iter(configs))) + end, primary)):
        setup, = configs
        component = re.fullmatch(r"(?:gài|cài|đặt|gắn|lắp|khóa) (.+?) (?:ở|vào|tại|trên) .+", setup)
        position = (f"Hiện {component[1]} ở vị trí nào, hay đã được tháo ra?" if component
                    else "Anh/chị đang dùng cấu hình nào?")
        questions = [position]
        if mark_qualifiers:
            choices = " hay ".join(f"vạch {m}" for m in sorted(marks))
            questions.append(f"Anh/chị cần tra {choices}, hay cả hai?")
        questions.extend(day_questions or ([] if days else ["Anh/chị cần tra ngày nào?"]))
        mark_scope = "từng vạch khách chọn" if mark_join else f"đúng vạch {next(iter(marks))}"
        calendar = "cho từng ngày khách cần tra." if mark_join else "cho ngày khách cần tra."
        if days and not day_questions and not mark_join:
            calendar = "cho " + ", ".join(days) + "."
        resume = ("Sau khi khách xác nhận cấu hình thực tế, Sales kiểm phiếu đo, lệnh dừng và quyền mở lại "
                  f"{mark_scope}, đợt {next(iter(batches)).upper()} "
                  + ("cho từng ngày trong khoảng khách xác nhận." if interval else
                     calendar))
        result, gaps = gap("customer", f"Phiếu cho cấu hình {setup} chưa đủ để báo số ở cấu hình khác.",
                           " ".join(questions), resume)
    elif (not configs and len(scopes) == 1 and len(marks) == len(days) == len(batches) == 1
          and not (qualifiers or other_request or day_questions) and any(norm(r["field"]) in DOSSIER_CONTROLS for r in rows)
          and (setting := re.fullmatch(r"(?:lắp|gắn|đặt|gài) (.+?) (?:ở|vào|tại) nấc (.+)", next(iter(scopes))))):
        part, level = setting.groups()
        result, gaps = gap("customer", f"Chưa rõ nấc lắp {part}.", f"Anh/chị đang lắp {part} ở nấc nào?",
                           f"Sales chỉ báo khi khách xác nhận nấc lắp {part} khớp dòng đo và quyền cho vạch "
                           f"{next(iter(marks))}, đợt {next(iter(batches)).upper()}, {days[0]} "
                           f"(hồ sơ đang có ở nấc {level}).")
    elif ((len(marks) != 1 and mark_join != "và") or len(batches) != 1 or len(configs) != 1
          or qualifiers or other_request):
        result, gaps = gap("customer", "Chưa xác định duy nhất vạch, cấu hình, đợt và ngày cần tra.",
                           "Xác nhận phạm vi tra cứu còn chưa rõ.", "Có một vạch, cấu hình, đợt và ngày xác định.")
    elif not (days or day_questions):
        result, gaps = gap("customer", "Chưa xác định được ngày cần tra.",
                           "Cho biết ngày cụ thể hoặc ngày đầu và ngày cuối của khoảng cần tra.",
                           "Sales kiểm phiếu đo và quyền dùng tại các ngày khách xác nhận.")
    else:
        result, gaps = [], []
        for mark in sorted(marks):
            checks = {} if len(marks) > 1 else None
            claims, missing = dated_mark_days(reading_request, rows, header, next(iter(configs)), mark,
                                              next(iter(batches)), days, records, checks)
            result.extend(claims)
            gaps.extend(missing)
            if checks is not None:
                lines = [c["text"] for c in claims]
                for task, labels in checks.items():
                    if len(labels) > 2 and all(civil_day(b) - civil_day(a) == timedelta(days=1)
                                               for a, b in zip(labels, labels[1:])):
                        period = f"từ {labels[0]} đến hết {labels[-1]}"
                    else:
                        period = "vào " + (", ".join(labels[:-1]) + " và " if len(labels) > 1 else "") + labels[-1]
                    lines.append(f"Catalog sẽ {task} cho vạch {mark} {period} trước khi Sales báo số.")
                if not checks:
                    lines.extend(f"{reason} {action['action']}" for reason, action in missing)
                if lines:
                    by_mark.append(f"Vạch {mark} — " + " ".join(lines))
        mark_claims, mark_gaps = len(result), len(gaps)
        for question in day_questions:
            _, missing = gap("customer", "Khoảng ngày cần tra còn chưa rõ." if interval else "Còn một mốc ngày cần làm rõ.", question,
                             INTERVAL_RESUME if interval else
                             "Sales kiểm phiếu đo và quyền dùng tại ngày khách xác nhận trước khi báo dung tích cho ngày đó.")
            gaps.extend(missing)
    for part in component_parts:
        extra, missing = dated_component(part, rows)
        result.extend(extra)
        gaps.extend(missing)
    if by_mark:
        extra_text = sales_reply(result[mark_claims:], gaps[mark_gaps:])
        if extra_text:
            by_mark.append(extra_text)
    return result, gaps, "\n\n".join(by_mark)


def component_field(part):
    text = re.sub(r"^(?:(?:xin |vui lòng )?ghi (?:giúp tôi )?(?:thêm |luôn |cả )?|cho tôi (?:cả )?|tôi (?:cũng )?cần )",
                  "", part.strip(" .?!"))
    text = re.sub(r"\b(màu|khối lượng|trọng lượng) của ",r"\1 ",text)
    text = re.sub(r",? (?:cùng điều kiện ghi trong phiếu|theo điều kiện kiểm tra)$", "", text)
    weighed = re.fullmatch(r"([\w -]+) nặng bao nhiêu(?: trong điều kiện trên phiếu)?", text)
    if weighed:
        return "khối lượng " + weighed[1]
    return re.sub(r" (?:vào (?:hai |các )?ô (?:kế bên|còn lại)|để đối chiếu phụ tùng)$","",text)


def dated_component(part, rows):
    field = component_field(part)
    field = field.removesuffix(" theo đúng điều kiện kiểm tra").removesuffix(" theo điều kiện kiểm tra").removesuffix(" theo điều kiện trên phiếu")
    if not field.startswith(("màu ", "khối lượng ", "trọng lượng ")):
        return clause(part,rows)
    component = re.sub(r"^(?:màu|khối lượng|trọng lượng) ","",field)
    matches = [r for r in rows if norm(r["field"]) == field and scope_levels(r)[-1] == component]
    if not matches and component.endswith(" rời"):
        plain = component.removesuffix(" rời")
        siblings = {scope_levels(r)[-1] for r in rows if scope_levels(r)[-1].startswith(plain + " ")}
        if not siblings:
            component = plain
            field = field.removesuffix(" rời")
            matches = [r for r in rows if norm(r["field"]) == field and scope_levels(r)[-1] == component]
    if matches and all(component_fact_bound(r,component) for r in matches):
        return catalog_fact(matches,field,bound_color=True)
    name, variant = scope_levels(rows[0])[:2]
    subject = f"{rows[0]['sku']} ({name}, {variant})"
    claims, missing = gap("catalog_owner", f"Chưa xác nhận được {field}.",
                          f"Tìm phiếu hiện hành xác nhận {field} của {subject}, ghi revision, vị trí và điều kiện áp dụng.",
                          f"Sales báo lại {field} khi Catalog xác nhận nguồn hiện hành đúng bộ phận của {subject} và điều kiện áp dụng.")
    missing[0][1]["customer_followup"] = f"Catalog sẽ kiểm nguồn cho {field} rồi tôi báo lại phần này."
    return claims, missing


def component_fact_bound(row, component):
    value = norm((row["raw_value"]+" "+row["raw_unit"]).strip())
    prefix = re.escape(component)
    if norm(row["field"]).startswith("màu "):
        surface = r"có (?:(?:mặt|phần) (?:hướng|quay) [\w -]+|mặt (?:trên|dưới|trong|ngoài)) "
        pattern = prefix + r" (?:" + surface + r")?(?:có )?màu " + re.escape(value)
        if re.search(r"\b(?:không|chưa|trừ)\b",re.split(r"[.;!?]",norm(row["excerpt"]),maxsplit=1)[0]):
            return False
    else:
        unit = units(row["raw_unit"])
        if not unit or unit[1] or SCALES[unit[0]][0] != "mass" or not usable_operand(row,""):
            return False
        pattern = prefix + r" (?:rời )?(?:cân )?nặng " + re.escape(value)
    return bool(re.match(pattern + r"(?=[.,;!?]| khi | sau khi |$)",norm(row["excerpt"])) and catalog_grounded(row,False))


def dated_evidence(row):
    if norm(row["field"]) in DOSSIER_CONTROLS:
        return True
    excerpt = norm(row["excerpt"])
    return (norm(row["field"]) in AUTHORITY_FIELDS and re.match(r"(?:từ |lệnh )(?:" + DAY + "|" + SHORT_DAY + r"\b)", excerpt)
            or re.match(r"catalog (?:đã|chưa) đối soát và ký phát hành kết luận " + DAY, excerpt))


def configured_clause(q, setups, rows, header, context=None, catalog_records=()):
    """Bind only the requested field to its source scopes within a verified variant."""
    if context:
        q = AS_OF.sub(" ", q)
        q = re.sub(r"\b(?:của\s+)?" + BATCH.pattern, " ", q)
    text = catalog_field_question(q, rows).strip(" ?.!")
    # Extract only a delimited setup. All other words still belong to the ask.
    text = SETUP.sub("", text).strip(" ,")
    text = re.sub(r"^(?:thì |thêm )", "", text)
    text = re.sub(r"^(?:tôi|mình|em) (?:cần|muốn) (?=dung tích |thể tích |màu |khối lượng |trọng lượng )", "", text)
    text = re.sub(r"^cho (?:tôi|mình|em) (?:cả )?(?=màu |khối lượng |trọng lượng )", "", text)
    text = re.sub(r"^(khối lượng|trọng lượng) của ", r"\1 ", text)
    # The grammatical subject of a weight question is the component being weighed.
    mass_ask = re.fullmatch(r"([\w -]+?)(?: cân)? nặng bao nhiêu(?: (" + UNIT_RE + r"))?(?: khi (.+))?", text)
    if mass_ask:
        component, unit, weighing_condition = mass_ask.groups()
        text = "khối lượng " + component + (" khi " + weighing_condition if weighing_condition else "")
        text += " bao nhiêu" + (" " + unit if unit else "")
    color = component_color(text)
    measure = re.fullmatch(r"((?:dung tích|thể tích|khối lượng|trọng lượng) [\w -]+?)"
                           r"(?: khi (.+?))?(?: (?:là )?bao nhiêu(?: (" + UNIT_RE + r"))?)?", text)
    if not color and not measure:
        return None
    if any(contains(text, word) for word in (*TECH, *CERT, "giá", "tồn kho", "cam kết", "đặt hàng", "giao hàng")):
        return None
    label = color[0] if color else measure[1]
    condition = (measure[2] or "") if measure else ""
    target = ALIASES[measure[3]] if measure and measure[3] else None
    kind = "volume" if label.startswith(("dung tích", "thể tích")) else "mass"
    if kind == "volume":
        label = label.replace(" tới vạch ", " đến vạch ")
    if target and SCALES[target][0] != kind:
        return None
    field = label.removesuffix(" đi kèm")
    requested = label + " đi kèm" if color and color[1] else label
    scoped = []
    requested_mark = volume_mark(label) if kind == "volume" else None
    if context and kind == "volume" and not requested_mark:
        return gap("catalog_owner", f"Chưa xác định được vạch cần tra cho {header}.",
                   "Xác minh vạch khách hỏi trước khi đối chiếu văn bản cho phép và phiếu đo.",
                   "Vạch được xác định cùng căn cứ cho phép dùng lại và giá trị đo đúng cấu hình.")
    for row in rows:
        source_field = norm(row["field"])
        if kind == "volume":
            source_field = source_field.replace(" tới vạch ", " đến vạch ")
            # Read the quote as well as the field metadata before dropping a
            # reading explicitly tagged with another mark on the same metric.
            if requested_mark and volume_mark(source_field):
                source_field = source_field.partition(" đến vạch ")[0]
        # Include the observation by its subject, then validate its value.
        # Dropping it here on a value mismatch would hide a conflicting record.
        specific_color = color and field.startswith(source_field + " ") and color_observation(row, field) is not None
        if source_field in (field, requested) or specific_color or (not color and field.startswith(source_field + " ")):
            levels = scope_levels(row)
            scoped.append((row, levels[2] if len(levels) == 3 else ""))
    setup = next(iter(setups)) if len(setups) == 1 else ""
    if len(setups) != 1 and any(re.match(SETUP_VERB + r" ", scope) for _, scope in scoped):
        return gap("customer", f"Cần xác định cấu hình áp dụng cho {label} của {header}.",
                   f"Hỏi khách cấu hình cần tra riêng cho {label}.", "Khách xác nhận một cấu hình cụ thể.")
    matched = [row for row, scope in scoped if applies_to_setup(scope, setup, requested)]
    subject = requested + " của " + header
    if setup and (kind == "volume" or color):
        subject += " khi " + setup
    if condition:
        subject += " khi " + condition
    if color:
        if matched:
            for row in matched:
                # The label and value alone could describe two different parts.
                if color_observation(row, label) != norm(row["raw_value"]):
                    refs = "; ".join(source_reference(r) for r in matched)
                    return gap("catalog_owner", f"Chưa xác nhận được {subject} từ trích đoạn.",
                               f"Đối chiếu bộ phận và màu cho {subject}: {refs}.",
                               f"Catalog xác nhận đúng bộ phận trên phiếu hiện hành cho {subject}.")
            return catalog_fact(matched, label, require_included=color[1], bound_color=True)
        return gap("catalog_owner", f"Chưa có phiếu xác nhận {subject}.",
                   f"Bổ sung nguồn hiện hành cho {subject}.", f"Catalog xác nhận đúng {subject}.")
    signed = {}
    signed_stops = []
    repairs = []
    diagnosed_ids = set()
    fully_diagnosed = False
    followup = None
    if requested_mark and context:
        for row in matched:
            conclusion, findings = assess_settlement(row, catalog_records, label, setup, context)
            if findings:
                repairs.append((row, findings))
                # Keep other sheets, notices and label mismatches visible to the general measurement checks.
                if (len(volume_statements(row)) == 3 and
                        norm(row["field"]).replace(" tới vạch ", " đến vạch ") in (label, requested_mark[0])):
                    diagnosed_ids.add(row["source_id"])
            if conclusion:
                reading, stop_day = conclusion
                if stop_day:
                    signed_stops.append((civil_day(stop_day), row, stop_day))
                if usable_reference(row["locator"]):
                    signed[row["source_id"]] = reading
                elif len(matched) == 1:
                    followup = (row, f"vị trí dòng kết luận trong {row['document']} bản {row['revision']}")
        if not matched:
            followup = settlement_followup(rows, catalog_records, label, setup, context)
            if not followup:
                for row in sorted(catalog_records, key=lambda r: r["source_id"]):
                    if (row["state"] != "superseded" or row["sku"] != rows[0]["sku"]
                            or scope_levels(row) != [*scope_levels(rows[0])[:2], setup]
                            or norm(row["field"]).replace(" tới vạch ", " đến vạch ") not in (label, requested_mark[0])):
                        continue
                    _, findings = assess_settlement(row, catalog_records, label, setup, context)
                    if findings:
                        repairs.append((row, findings))
                fully_diagnosed = bool(repairs)
    measurement, disputed_ids = configured_measure(matched, label, subject, setup, condition, kind, target, signed)
    if diagnosed_ids and measurement[1]:
        remaining = [row for row in matched if row["source_id"] not in diagnosed_ids]
        fully_diagnosed = not remaining
        if remaining:
            # Explain the original blocked result. Never use this comparison as permission to release it.
            (comparables, gaps), _ = configured_measure(remaining, label, subject, setup, condition, kind, target, signed)
            cited = {sid for claim in comparables for sid in claim["source_ids"]}
            if not gaps and cited == {row["source_id"] for row in remaining}:
                fully_diagnosed = True
                for row in remaining:
                    repairs.append((row, [(f"Phiếu {row['source_id']} cũng ghi phép đo hiện hành cho cùng phạm vi.",
                                           f"đối chiếu kết luận đã sửa với {documented_value(row)} trước khi chọn giá trị")]))
    if requested_mark and context:
        documents = [r for r in rows if norm(r["field"]) in AUTHORITY_FIELDS and
                     (len(scope_levels(r)) == 2 or scope_levels(r)[2] == setup)]
        excluded = (excluded_sheet_references(catalog_records, rows[0], requested_mark, setup)
                    if measurement[1] and not followup else [])
        return release_decision(measurement, disputed_ids, documents, matched, context, requested_mark[1],
                                setup, subject, excluded, followup, signed_stops, catalog_records, repairs, fully_diagnosed)
    return measurement


def color_observation(row, field):
    component = re.escape(field.removeprefix("màu "))
    statement = re.split(r"[.,;!?]", norm(row["excerpt"]), maxsplit=1)[0]
    match = re.fullmatch(rf"(?:{component}(?: đi kèm)? (?:có )?màu |"
                         rf"màu (?:của )?{component}(?: đi kèm)?(?: là |\s*:\s*))(.+)", statement)
    return match[1] if match else None


def catalog_fact(rows, field, require_included=False, *, bound_color=False):
    labels = {field, field + " đi kèm"} if require_included else {field}
    matches = rows if bound_color else [
        r for r in rows if CATALOG_LABELS.get(norm(r["field"]), norm(r["field"])) in labels]
    subject = f'{rows[0]["sku"]} ({rows[0]["scope"]})'
    resume = f"Catalog xác nhận {field} theo phiếu hiện hành cho {subject}."
    if not matches:
        return gap("catalog_owner", f"Chưa có nguồn xác nhận {field} cho {subject}.",
                   f"Bổ sung {field} trên phiếu đúng phạm vi của {subject}.", resume)
    refs = [source_reference(r) for r in matches]
    identifier = field.startswith(("mã ", "ký hiệu "))
    if not all(catalog_grounded(r, identifier) and (not require_included or included_component(r, field))
               for r in matches):
        return gap("catalog_owner", f"Chưa xác nhận được {field} từ trích đoạn cho {subject}.",
                   f"Kiểm lại trích đoạn và giá trị của {field} cho {subject}: " + "; ".join(refs), resume)
    values = {(r["raw_value"].strip() if identifier else norm(r["raw_value"]), norm(r["raw_unit"]))
              for r in matches}
    if len(values) > 1:
        alternatives = [documented_value(r) for r in matches]
        return gap("catalog_owner", f"Các phiếu hiện hành chưa thống nhất về {field} cho {subject}.",
                   f"Catalog phân xử trường “{field}” của {subject}: " + "; ".join(alternatives) + ".",
                   resume + " Ghi rõ giá trị áp dụng và phiếu làm căn cứ trước khi báo khách.")
    if len({norm(r["excerpt"]) for r in matches}) > 1 and not all(plain_catalog_statement(r, field) for r in matches):
        return gap("catalog_owner", f"Cần đối chiếu điều kiện đi kèm {field} cho {subject}.",
                   f"So sánh các trích đoạn của {subject}: " + "; ".join(refs), resume)
    claim = quoted(matches[0])
    claim["source_ids"] = [r["source_id"] for r in matches]
    return [claim], []


def technical(q, rows):
    requested = {w for w in TECH if contains(q, w)}
    wants_cert = any(contains(q, w) for w in CERT)
    topic = " / ".join(sorted(requested)) or "phạm vi kỹ thuật được hỏi"
    matches = [r for r in rows if requested and requested <= {w for w in TECH if contains(norm(r["field"]+" "+r["raw_value"]), w)}
               and (not wants_cert or any(contains(norm(r["field"]), w) for w in CERT))]
    # Interpreting numerical thresholds, test configurations or site sufficiency
    # requires a technical determination beyond literal certificate lookup.
    subject_removed = q.replace(norm(rows[0]["sku"]), " ")
    application = bool(re.search(r"(?<!\w)\d", subject_removed)) or any(
        contains(q, term) for term in ("thực tế", "có đủ", "đủ để", "phù hợp", "chịu được", "cam kết"))
    if (not application and matches and all(grounded(r) for r in matches)
            and len({(r["raw_value"], r["excerpt"]) for r in matches}) == 1):
        return [quoted(matches[0])], []
    doc = "chứng nhận" if wants_cert else "tài liệu kỹ thuật"
    sku = rows[0]["sku"]
    return gap("technical_owner", f"Hồ sơ hiện có chưa đủ để kết luận về {topic} cho mã {sku}.",
               f"Nhờ bộ phận kỹ thuật đối chiếu {doc} của {sku} với điều kiện thử và mục đích sử dụng.",
               "Có tài liệu đúng mã, phiên bản hiện hành và điều kiện trùng với nhu cầu của khách.")


def clause(q, rows):
    field_question = catalog_field_question(q, rows)
    commercial = q
    # 'Giá' is also the catalogue noun for a rack. Keep every separate price
    # request; ignore the noun only inside a whole-rack or documented attribute.
    if any(norm(r["scope"]).startswith("giá ") for r in rows):
        commercial = re.sub(WHOLE_HEIGHT.pattern + r"giá\b", " ", field_question)
        for field in {norm(r["field"]) for r in rows}:
            if field.endswith(" giá") and families(field):
                commercial = re.sub(r"(?<!\w)" + re.escape(field) + r"(?!\w)", " ", commercial)
    for keywords, label in ((("tồn kho", "còn hàng", "sẵn hàng"), "tồn kho"), (("giá", "báo giá"), "giá"),
                            (("giao hàng", "đặt hàng", "chốt đơn"), "giao dịch")):
        if any(contains(commercial if w == "giá" else q, w) for w in keywords):
            return gap("sales", f"Chưa xác nhận được {label} tại thời điểm hỏi.",
                       f"Xin xác nhận {label} cho đúng mã và thời điểm từ bộ phận phụ trách.",
                       "Có xác nhận hiện hành và thẩm quyền phản hồi cho khách.")
    if any(contains(q, w) for w in TECH + CERT + ("kỹ thuật", "an toàn", "thực tế", "chịu được", "dùng được", "có phù hợp", "có đủ", "đủ để")):
        return technical(q, rows)
    if re.search(r"\b(?:[02-9]|\d{2,}|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười)\s+(?:" + "|".join(COUNT) + r")\b", q):
        return gap("sales", "Chưa xác nhận tổng số cho số kiện hoặc số sản phẩm khách nêu.",
                   "Đối chiếu số kiện cần mua với quy cách của từng kiện và lập phép tính tổng.",
                   "Đã xác nhận số lượng, đơn vị đặt mua và quy cách áp dụng.")
    if any(contains(q, w) for w in ("chắc chắn", "cam kết", "bảo đảm", "đảm bảo")):
        return gap("sales", "Số liệu trên phiếu chưa đủ để đưa ra cam kết.",
                   "Đối chiếu sai số và điều kiện của phiếu với yêu cầu của khách.",
                   "Người có thẩm quyền xác nhận điều kiện cam kết.")
    target, basis = ask_units(field_question)
    props = families(field_question)
    topics = catalog_topics(field_question)
    named = named_descriptive_field(field_question)
    colour = component_color(field_question)
    if named:
        topics = {CATALOG_LABELS.get(named, named)}
    elif colour:
        topics = {colour[0]}
    if topics and not (target or props & PHYSICAL):
        if re.search(r"\b(?:nếu|liệu|được không|hay không)\b|\bkhông\s*[?.!]*$", q):
            return gap("sales", "Chưa đủ căn cứ để xác nhận điều kiện khách hỏi.",
                       "Đối chiếu yêu cầu cụ thể với hướng dẫn áp dụng của sản phẩm.",
                       "Có nguồn hiện hành nêu rõ điều kiện được hỏi.")
        if len(topics) == 1:
            return catalog_fact(rows, topics.pop(), require_included=bool(colour and colour[1] and not named))
        return gap("customer", "Cần tách rõ các trường danh mục đang hỏi.",
                   "Xác định từng trường khách cần đối chiếu.", "Xác định được trường cần tra.")
    if props & PHYSICAL:
        props.discard("pack")  # "sau đóng gói" qualifies the measurement.
    if len(props) > 1:
        return gap("customer", "Cần tách rõ các thông số đang hỏi.", "Xác định từng thông số và đơn vị mong muốn.",
                   "Xác định được từng đại lượng cần tra.")
    kind = next(iter(props), None)
    subject = measurement_target = ""
    if kind == "height":
        subject, state = whole_height_request(field_question)
        if subject:
            if state:
                measurement_target = f'{subject} của {rows[0]["sku"]} ({rows[0]["scope"]}) {state}'
            rows, problem = whole_height_rows(rows, subject, state)
            if problem:
                return height_ticket(measurement_target) if measurement_target else problem
    if kind in PHYSICAL or (target and target not in COUNT):
        chosen, problem = bind_measurement(field_question, rows, kind, target, basis)
        if problem:
            return problem
        if not chosen:
            return gap("catalog_owner", "Thiếu thông số đúng đối tượng được hỏi.",
                       f"Đối chiếu phiếu hiện hành của {rows[0]['sku']} với thông số khách cần.",
                       "Có giá trị, đơn vị và đối tượng đo trên cùng hồ sơ.")
        rows = chosen
    if kind in {"color", "material", "surface", "dimensions"}:
        return text_field(q, rows, kind)
    if target or kind:
        return numeric(q, rows, kind, target, basis, whole_subject=subject, height_target=measurement_target)
    return gap("sales", f'Chưa có căn cứ trả lời phần “{q.strip(" ?.")}”.',
               "Làm rõ thông tin khách cần và xin phiếu hoặc chính sách tương ứng.",
               "Có nguồn đúng trường thông tin và phạm vi khách hỏi.")


# A component belongs to the parent SKU and the scope of its own source row.
# These are catalog field labels, never inferred from the number of rows supplied.
CARTON_TOTAL = {"tổng số món", "tổng số món trong thùng", "tổng số món mỗi thùng"}
CARTON_ROSTER = "danh sách sku cố định đầy đủ"
CARTON_MODE = "kiểu thành phần"
SKU_CODE = r"[a-z0-9][a-z0-9._-]*"
CHILD_FIELD = re.compile(rf"(?:số món|số lượng) (?:của )?sku\s+({SKU_CODE})", re.I | re.ASCII)


def carton_field(row):
    field = norm(row["field"])
    if field in CARTON_TOTAL:
        return "total", ""
    if field in (CARTON_ROSTER, CARTON_MODE):
        return ("roster" if field == CARTON_ROSTER else "mode"), ""
    match = CHILD_FIELD.fullmatch(field)
    return ("child", match[1].upper()) if match else (None, "")


def carton_value(row, kind):
    # Exact scalar declarations only. A forecast, sample, or upper limit is not
    # the exact composition of a carton. Unparsed source conditions require review.
    value = row["raw_value"].strip()
    unit = row["raw_unit"].strip()
    literal = norm(f'{row["field"]}: {value} {unit}'.strip()).rstrip(".")
    excerpt = norm(row["excerpt"]).replace(" .", ".").rstrip(".")
    if excerpt not in {literal, literal + ". phạm vi: " + norm(row["scope"])}:
        return None
    if kind == "roster":
        parts = [x.strip().upper() for x in re.split(r"[;,]", value)]
        if not unit and len(parts) >= 2 and len(parts) == len(set(parts)) and all(re.fullmatch(SKU_CODE,p,re.I|re.ASCII) for p in parts):
            return tuple(sorted(parts))
    elif kind == "mode" and not unit and norm(value) in {"cố định", "thay đổi theo thùng"}:
        return norm(value)
    elif kind in {"total","child"} and norm(unit) == "món/thùng" and re.fullmatch(r"[1-9][0-9]{0,11}", value):
        return int(value)
    return None


def carton_problem(rows, reason, *, target=None, confirm=None, roster_row=None, roster_members=()):
    handles = ", ".join(sorted({r["source_id"] for r in rows}))
    if target is not None and confirm:
        subject = f'{target["sku"]} ({target["scope"]})'
        action = f"Đối chiếu bảng kê đóng gói hiện hành của {subject} để xác minh {confirm}."
        resume = f"Bảng kê có hiệu lực cho {subject} xác nhận {confirm} và giải quyết mọi chênh lệch liên quan."
    else:
        action = "Đối chiếu nhãn và bảng kê thành phần hiện hành của đúng mã thùng và lô."
        resume = "Bảng kê xác nhận mã thùng, phạm vi, danh sách mã thành phần và số món áp dụng cho từng mã."
    if handles:
        action += f" Kiểm phiếu {handles}."
    if roster_row is not None and roster_members:
        action += (f" Phiếu {roster_row['source_id']} · {roster_row['document']} · {roster_row['revision']}"
                   f" · {roster_row['locator']} xác nhận {', '.join(sorted(roster_members))} thuộc danh sách"
                   " thành phần. Cần dòng số lượng riêng cho từng mã cần xác minh.")
    return gap("catalog_owner", reason, action, resume)


def conflicting_counts(rows, kind):
    counts = {carton_value(row, kind) for row in rows}
    return len(counts - {None}) > 1


def carton_counts(q, rows, parent):
    """Return a substantiated answer for one question clause, or defer unrelated clauses."""
    if any(contains(q, word) for word in ("tồn kho", "còn hàng", "sẵn hàng", "giá", "báo giá", "giao hàng", "đặt hàng",
                                          "cam kết", "kỹ thuật", "an toàn", *TECH, *CERT)):
        return None
    bare_child = re.fullmatch(rf"\s*sku\s+({SKU_CODE})\s*", q)
    asks_quantity = re.search(r"\b(?:bao nhiêu|mấy|số lượng|số món|tổng|số sku)\b", q)
    if not asks_quantity and not bare_child:
        return None
    if not re.search(r"\b(món|thành phần|phân bổ|cơ cấu|(?:từng|mỗi|theo) (?:mã|sku|loại)|số sku)\b", q) and not (
        bare_child and bare_child[1].casefold() != parent.casefold()
    ):
        return None
    if re.search(r"\b(bao nhiêu loại|mấy loại|số loại|bao nhiêu mã|mấy mã|số sku|bao nhiêu sku)\b", q):
        return carton_problem([], "Cần xác nhận số loại SKU, một trường riêng với tổng số món.")
    if any(n != "1" for n in re.findall(r"\b(\d+(?:[.,]\d+)?|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|nhiều)\s+thùng\b", q)):
        return carton_problem([], "Các phiếu quy cách này chỉ xác nhận cho một thùng.")
    if re.search(r"\b\d+\s+món\b", q) or re.search(
        r"\bmón\s+(?!(?:của (?:từng |mỗi )?(?:sku|mã|loại)|(?:trong|trên) (?:một |mỗi |1 )?thùng|mỗi|từng|theo|là|tất cả|tổng cộng)\b)\w", q
    ):
        return carton_problem([], "Cần đối chiếu riêng số lượng hoặc nhóm món khách vừa nêu.")
    named = {m.upper() for m in re.findall(rf"\bsku\s+({SKU_CODE})(?![\w.-])", q)
             if m.casefold() != parent.casefold()}
    each = bool(re.search(r"\b(từng|mỗi|theo|các)\s+(sku|mã|loại)\b|\b(cơ cấu|thành phần|phân bổ)\b", q))
    if each:
        named = set()
    all_parts = each or bool(named)
    want_total = contains(q,"tổng") or not all_parts
    groups = {}
    for r in rows:
        kind, key = carton_field(r)
        if kind:
            groups.setdefault((kind,key),[]).append(r)
    resolved, disputed = {}, {}
    for (kind,key), items in groups.items():
        values = {carton_value(r,kind) for r in items}
        if None in values or len(values) != 1:
            disputed[kind,key] = items
        else:
            resolved[kind,key] = (values.pop(),items[0])
    total, total_row = resolved.get(("total",""), (None,None))
    roster, roster_row = resolved.get(("roster",""), (None,None))
    mode, _ = resolved.get(("mode",""), (None,None))
    children = {key:pair for (kind,key),pair in resolved.items() if kind=="child"}
    bad_children = {key for kind,key in disputed if kind=="child"}
    roster_issue = ("roster","") in disputed or ("mode","") in disputed
    dynamic = mode == "thay đổi theo thùng"
    subtotal = sum(n for n,_ in children.values())
    complete = bool(roster and not roster_issue and not dynamic and set(roster)==set(children) and not bad_children)
    if not dynamic and (roster and (children.keys() | bad_children) - set(roster)
                        or total is not None and (subtotal > total or complete and subtotal != total)):
        return carton_problem([r for rr in groups.values() for r in rr],
                              "Bảng kê và số lượng khai báo không khớp. Chưa thể chốt các số liệu liên quan.")
    claims, gaps = [], []
    if want_total:
        if total_row:
            claims.append(quoted(total_row))
        elif complete and ("total","") not in disputed:
            operands = [children[k][1] for k in roster]
            ids = [r["source_id"] for r in operands]
            claims.append({"kind":"derived", "source_ids":[roster_row["source_id"],*ids],
                           "text":f'{parent} ({roster_row["scope"]}): tổng {subtotal} món/thùng theo bảng kê đầy đủ.',
                           "calculation":{"operands":[{"value":r["raw_value"],"unit":r["raw_unit"],"source_id":r["source_id"]} for r in operands],
                                          "expression":" + ".join(ids),"result":str(subtotal),"unit":"món/thùng",
                                          "qualifiers":[roster_row["excerpt"]]}})
        else:
            sources = disputed.get(("total", ""), [])
            why = ("Các phiếu hiện hành ghi tổng số món khác nhau."
                   if conflicting_counts(sources, "total") else "Chưa xác nhận được tổng số món trong một thùng.")
            gaps.extend(carton_problem(sources, why, target=rows[0], confirm="tổng số món trong một thùng")[1])
    if all_parts:
        if dynamic or roster_issue:
            why = ("Thành phần có thể đổi giữa các thùng. Chưa xác nhận số món từng SKU của thùng cụ thể."
                   if dynamic else "Nguồn về cơ cấu thùng chưa thống nhất hoặc còn điều kiện chưa xác nhận.")
            gaps.extend(carton_problem(groups.get(("mode",""),[])+groups.get(("roster",""),[]),why)[1])
        else:
            selected = named if named else set(children)
            for key in sorted(selected & children.keys()):
                c = quoted(children[key][1])
                if each and complete:
                    c["source_ids"].append(roster_row["source_id"])
                claims.append(c)
            missing = (named if named else set(roster or ()) | bad_children) - children.keys()
            if missing or (each and not complete):
                detail = ", ".join(sorted(missing))
                why = (f"Chưa xác nhận số món cho SKU {detail}." if detail else
                       "Chưa có bảng kê đầy đủ để xác nhận số món của từng SKU.")
                conflicts_here = [r for k in missing for r in disputed.get(("child",k),[])]
                conflicting = sorted(k for k in missing if conflicting_counts(disputed.get(("child", k), []), "child"))
                if conflicting:
                    why = f"Các phiếu hiện hành ghi số món khác nhau cho mã {', '.join(conflicting)}."
                    other_missing = sorted(missing - set(conflicting))
                    if other_missing:
                        why += f" Chưa xác nhận số món cho SKU {', '.join(other_missing)}."
                confirm = f"số món của mã {detail}" if detail else "số món của từng mã"
                if each and not roster:
                    confirm += " và danh sách đầy đủ các mã trong thùng"
                gaps.extend(carton_problem(conflicts_here, why, target=rows[0], confirm=confirm,
                                           roster_row=roster_row, roster_members=missing.intersection(roster or ()))[1])
    return claims, gaps


def carton_reply(rows, claims, gaps):
    """Render admitted facts for a buyer. Exact quotes and staff tasks remain in the contract."""
    by_id = {r["source_id"]: r for r in rows}
    total = None
    components = []
    from_roster = False
    for claim in claims:
        row = by_id[claim["source_ids"][0]]
        kind, key = carton_field(row)
        if claim["kind"] == "derived" and kind == "roster":
            total = claim["calculation"]["result"]
            from_roster = True
        elif claim["kind"] == "quoted" and kind in {"total", "child"} and carton_value(row, kind) is not None:
            if kind == "total":
                total = row["raw_value"].strip()
            else:
                components.append(f"mã {key} có {row['raw_value'].strip()} món")
        else:
            # For mixed intents keep the exact qualified copy of every claim.
            break
    else:
        subject = f'{rows[0]["sku"]} ({rows[0]["scope"]})'
        sentences = []
        if total:
            lead = "Theo bảng kê đầy đủ, mỗi thùng" if from_roster else "Mỗi thùng"
            sentences.append(f"{lead} {subject} có {total} món.")
        if components:
            lead = "Trong đó, " if total else f"Trong một thùng {subject}, "
            sentences.append(lead + ", ".join(components) + ".")
        return " ".join(sentences + [msg for msg, _ in gaps])
    return " ".join([claim["text"] for claim in claims] + [msg for msg, _ in gaps])


def notice_address_relation(stop, permit):
    """Coordinates are comparable only in the same register and edition."""
    if (not traced(stop) or not traced(permit) or
            any(norm(stop[k]) != norm(permit[k]) for k in ("document", "revision"))):
        return "unknown"
    interval = GRANT_LINE_RANGE.fullmatch(norm(stop["locator"]))
    section, line = grant_position(permit["locator"])
    if not interval or not interval[1] or not section or not line or len(line) > 9:
        return "unknown"
    first, last = int(interval[2]), int(interval[3])
    if not 0 < first <= last or not int(interval[1]):
        return "unknown"
    inside = section == interval[1].lstrip("0") and first <= int(line) <= last
    return "stopped" if inside else "clear"


def separate_registered_grant(text, serial):
    separate = re.fullmatch(r"chỉ tạm dừng giấy ([\w-]+)\. hai giấy \1 và ([\w-]+) được cấp riêng\. "
                            r"giấy \2 tiếp tục có hiệu lực theo kỳ hạn riêng\."
                            r"(?: đính chính: không được dùng \1\.)?", text)
    return bool(separate and separate[1] != separate[2] and separate[2] == serial)


def notice_target(row, permit, serial, text):
    """Explicit named targets take precedence over a coincidental register address."""
    if not traced(row):
        return "untraced"
    if text == ("tạm dừng tất cả quyền trong đợt này. chỉ báo khi có văn bản gỡ lệnh "
                "hoặc văn bản ngoại lệ có thẩm quyền cho đợt và có quyền đúng ngày hỏi."):
        return "batch"
    if text == ("dừng dùng các quyền được ghi trong dải địa chỉ của thông báo này "
                "cho tới khi có văn bản mở lại."):
        return notice_address_relation(row, permit)
    if not serial:
        return "unknown"
    if text.endswith(f". đính chính: không được dùng {serial}."):
        return "corrected_stop"
    if separate_registered_grant(text, serial):
        return "clear"
    if text == (f"tạm dừng cả giấy mang số {serial} trong sổ phát hành. chỉ báo lại khi có văn bản "
                "mở lại giấy đó hoặc có quyền khác đúng phạm vi cấp sau thông báo."):
        return "stopped"
    return "unknown"


def notice_range_task(locator):
    interval = GRANT_LINE_RANGE.fullmatch(norm(locator))
    if interval and int(interval[2]) > int(interval[3]):
        return (f"Nếu còn phải dùng dải để xác định đích, xác minh hai đầu dải {locator} "
                "và thứ tự ghi trên bản gốc rồi đối chiếu với địa chỉ giấy quyền")
    if interval and not interval[1]:
        return (f"Nếu còn phải dùng dải để xác định đích, tra mục chứa dải {locator} "
                "trên bản gốc rồi đối chiếu với mục và dòng của giấy quyền")
    return "Chỉ tra dải dòng nếu sổ, revision và dẫn chiếu chưa xác định được đích"


def register_reading(row, place, primary):
    amount = r"([0-9]+(?:[.,][0-9]+)?) (ml|l|lít|g|kg)"
    if primary:
        pattern = rf"catalog đã ký dòng đo riêng của {place}, xác nhận {amount} theo chuẩn đong độc lập\."
    else:
        pattern = rf"dòng dung tích đối chứng đã ký, có hiệu lực cho {place}\. kết quả {amount}\."
    matched = re.fullmatch(pattern, norm(row["excerpt"]))
    if matched:
        value, error = documented_volume(row, *matched.groups())
        if not error:
            return value, row, matched[1], ALIASES[matched[2]]
    return None


def excluded_reading_reason(row, lot):
    """Explain why this record cannot supply the requested signed volume."""
    excerpt = norm(row["excerpt"])
    unit = ALIASES.get(norm(row["raw_unit"]))
    if unit and SCALES[unit][0] == "mass":
        reason = f"ghi đơn vị khối lượng {row['raw_unit']}"
    elif re.search(r"\bchưa ký\b", excerpt):
        reason = "chưa ký"
    else:
        batches = set(BATCH.findall(excerpt))
        if len(batches) == 1 and lot not in batches:
            reason = f"ghi đợt {next(iter(batches)).upper()}, khách hỏi đợt {lot.upper()}"
        else:
            reason = "chưa xác thực được dòng dung tích đã ký đúng phạm vi"
    return f"{row['source_id']} {reason}"


def register_advice(q, rows):
    """A notice is a control on a grant, not a substitute grant or measurement."""
    notice_field = "thông báo về quyền"
    if not any(norm(row["field"]) == notice_field for row in rows) or "volume" not in families(q):
        return None
    scopes = {tuple(scope_levels(r)) for r in rows if norm(r["field"]) == "dung tích sử dụng"}
    matches = [s for s in scopes if len(s) == 3 and all(contains(q, part) for part in s)]
    dates = re.findall(r"\bngày (" + SHORT_DAY + r")(?![/\d])", q)
    lots = BATCH.findall(q)
    marks = re.findall(r"\bvạch ([\w -]+?)(?= cho đợt\b|[,.;?!]|$)", q)
    ambiguous = re.search(r"\b(?:trừ|không phải|thay vì|hoặc|trở về trước|trở đi)\b", q)
    if (ambiguous or len(matches) != 1 or len(dates) != 1 or len(lots) != 1 or len(marks) != 1
            or not civil_day(dates[0]) or len(re.findall(SHORT_DAY, q)) != 1 or re.search(SHORT_DAY + r"/\d+", q)):
        return gap("customer", "Cần xác định một cấu hình, đợt, vạch và ngày hỏi.",
                   "Xác nhận phạm vi còn thiếu của câu hỏi.", "Đã xác định đúng phạm vi để đối chiếu quyền.")
    scope, day, lot, mark = matches[0], dates[0], lots[0], marks[0].strip()
    sku = rows[0]["sku"]
    subject = f"{sku}, {', '.join(scope)}, đợt {lot.upper()}, vạch {mark}"
    place = re.escape(norm(subject))
    fields = {}
    components = {}
    extra_control = False
    for row in rows:
        path = tuple(scope_levels(row))
        field = norm(row["field"])
        if path == scope:
            fields.setdefault(field, []).append(row)
        elif path[:-1] == scope and contains(q, field) and field in {
                "màu " + path[-1], "khối lượng " + path[-1], "trọng lượng " + path[-1]}:
            components.setdefault(field, []).append(row)
        elif path == scope[:len(path)] and field in AUTHORITY_FIELDS | DOSSIER_CONTROLS | {notice_field}:
            extra_control = True
    claims, tasks, causes = [], [], []
    promises = []
    ticket_steps = []
    def need(reason, work, promise):
        causes.append(reason)
        tasks.append(work)
        promises.append(promise)

    component_gaps = []
    def missing_component(field):
        _, missing = gap("catalog_owner", f"Thiếu nguồn đã xác thực cho {field}.",
                         f"Tra nguồn hiện hành của {field} cho {sku}, đúng bộ phận và điều kiện.",
                         f"Sales chỉ báo {field} sau khi Catalog xác nhận giá trị, điều kiện, revision và vị trí nguồn.")
        component_gaps.extend(missing)

    for field, items in components.items():
        if len(items) == 1 and traced(items[0]) and grounded(items[0]):
            claims.append(quoted(items[0]))
        else:
            missing_component(field)
    attribute_question = q
    for part in (*scope, "vạch " + mark):
        attribute_question = attribute_question.replace(part, " ")
    for family, label in (("color", "màu"), ("mass", "khối lượng")):
        if family in families(attribute_question) and not any(family in families(field) for field in components):
            missing_component(f"{label} của bộ phận được hỏi")
    measure, check = "dung tích sử dụng", "dòng đối chứng đã ký"
    grant, stop = "quyền tư vấn", "lệnh dừng tư vấn"
    if extra_control or set(fields) - {measure, check, grant, stop, notice_field}:
        need("còn điều khoản chưa xác minh", f"Kiểm phạm vi điều khoản bổ sung cho {subject}",
             "xác minh phạm vi điều khoản bổ sung")
    readings = []
    missing_locator = []
    rejected = []
    for field in (measure, check):
        for row in fields.get(field, []):
            reading = register_reading(row, place, field == measure)
            if reading and traced(row):
                readings.append(reading)
            elif reading and usable_reference(row["revision"]):
                missing_locator.append(row)
            else:
                rejected.append(row)
    choice = None
    if rejected and missing_locator and not readings:
        reasons = ", ".join(excluded_reading_reason(row, lot) for row in rejected)
        signed = " hoặc ".join(f"{row['source_id']} {row['revision']}" for row in missing_locator)
        replacement = f"một dòng dung tích hiện hành đã ký, đúng phạm vi và đợt {lot.upper()}, có revision và vị trí nguồn"
        choice = f"xác thực vị trí dòng đã ký trên {signed} hoặc lấy {replacement}"
        need(f"dòng đã ký trên {signed} còn thiếu vị trí, còn {reasons}",
             f"Loại khỏi căn cứ đo: {reasons}. Cho {subject}, chỉ cần {choice}", choice)
    else:
        for row in rejected:
            need(f"dòng {row['source_id']} chưa đủ căn cứ",
                 f"Xác thực dòng dung tích đã ký đúng phạm vi, giá trị, đơn vị và vị trí trên {source_reference(row)}",
                 f"xác thực dòng đo trên {row['source_id']}")
        if not readings:
            if missing_locator:
                references = " hoặc ".join(source_reference(row) for row in missing_locator)
                need("thiếu vị trí dòng đo đã ký",
                     f"Tra vị trí và xác thực một dòng dung tích đã ký trên {references} cho {subject}",
                     "xác thực vị trí của dòng dung tích đã ký đúng phạm vi")
            else:
                need("thiếu dòng đo đủ căn cứ", f"Lấy dòng dung tích hiện hành đã ký cho {subject}",
                     "có dòng dung tích hiện hành đã ký đúng phạm vi")
    values = {reading[0] for reading in readings}
    disputed = len(values) > 1
    if disputed:
        difference = fmt((max(values) - min(values)) / SCALES["ml"][1])
        need("hai dòng đo đã ký chưa thống nhất",
             signed_reconciliation([reading[1] for reading in readings], difference_ml=difference),
             "chốt một giá trị sau đối soát")
    barriers, permits = fields.get(stop, []), fields.get(grant, [])
    barrier = None
    after = " sau lệnh dừng đúng phạm vi"
    if len(barriers) == 1 and traced(barriers[0]) and norm(barriers[0]["raw_value"]) == "dừng" and not barriers[0]["raw_unit"]:
        match = re.fullmatch(rf"từ ({SHORT_DAY}), dừng báo dung tích cho {place} cho tới khi được cấp quyền "
                             r"đúng phạm vi sau lệnh\.", norm(barriers[0]["excerpt"]))
        barrier = civil_day(match[1]) if match else None
        if barrier:
            after = f" sau {barriers[0]['source_id']} ngày {match[1]}"
    permit = permits[0] if len(permits) == 1 else None
    serial, valid = None, False
    grant_reason = "chưa xác nhận được quyền cho ngày hỏi"
    exclusions = []
    grant_work = f"Xác thực hoặc bổ sung quyền cho {subject} ngày {day}, cấp{after}"
    if permit and traced(permit) and norm(permit["raw_value"]) == "mở lại" and not permit["raw_unit"]:
        grant_scope = re.escape(norm(subject).rsplit(", vạch ", 1)[0])
        match = re.fullmatch(rf"cho phép sales báo dung tích của {grant_scope}, vạch ([\w -]+)\. giấy số ([\w-]+) cấp ngày ({SHORT_DAY}), "
                             rf"hiệu lực đến hết ({SHORT_DAY}), được duyệt độc lập với sổ chuyển ca và nguồn thử máy\.",
                             norm(permit["excerpt"]))
        if match:
            grant_mark, serial, issued, expiry = match.groups()
            start, end = civil_day(issued), civil_day(expiry)
            valid = bool(barrier and start and end and grant_mark == mark and barrier < start <= civil_day(day) <= end)
            if grant_mark != mark:
                exclusions.append(f"chỉ mở vạch {grant_mark}")
            if start and end and start <= end < civil_day(day):
                exclusions.append(f"hết hiệu lực sau {expiry}")
            if exclusions:
                grant_reason = f"{permit['source_id']} " + " và ".join(exclusions)
                grant_work = (f"Loại {source_reference(permit)} vì " + " và ".join(exclusions)
                              + f". Lấy quyền khác cho {subject} ngày {day}, cấp{after}")
    customer_intro = "Tôi sẽ báo sau khi Catalog "
    if not valid:
        grant_promise = f"có quyền đúng vạch {mark} cho {day}{after}"
        if choice and exclusions:
            promises.remove(choice)
            customer_intro = f"Catalog sẽ {choice}. Dù dùng dòng nào, tôi chỉ báo số khi "
            grant_promise = f"có quyền mới cho vạch {mark} ngày {day}, được cấp{after}"
        need(grant_reason, grant_work, grant_promise)
    notices_clear = True
    for note in fields.get(notice_field, []):
        match = re.fullmatch(rf"ngày ({SHORT_DAY}), với {place}\. (.+)", norm(note["excerpt"]))
        when = civil_day(match[1]) if match else None
        if when and when > civil_day(day) and traced(note):
            continue
        kind = "unknown"
        if (permit and when and norm(note["raw_value"]) == "đích lệnh" and not note["raw_unit"]):
            kind = notice_target(note, permit, serial, match[2])
        notices_clear = notices_clear and kind == "clear"
        note_ref = source_reference(note)
        permit_ref = source_reference(permit) if permit else "quyền định dùng"
        if kind == "unknown":
            need(f"chưa rõ {note['source_id']} có dừng quyền định dùng",
                 f"Xác định đích lệnh trên {note_ref} đối với {permit_ref}. {notice_range_task(note['locator'])}. "
                 "Dùng quyền riêng nếu xác nhận còn hiệu lực; nếu quyền bị dừng, lấy văn bản mở lại hoặc quyền thay đúng phạm vi",
                 f"xác nhận quyền cho {day}" if disputed else
                 f"xác định {note['source_id']} có dừng {permit['source_id'] if permit else 'giấy quyền'} hay không "
                 f"và xác nhận quyền có hiệu lực cho {day}")
        elif kind == "untraced":
            missing = " và ".join(label for key, label in (("revision","revision"), ("locator","vị trí điều khoản"))
                                  if not usable_reference(note[key]))
            if separate_registered_grant(match[2], serial):
                clause = f"hai giấy được cấp riêng và {serial.upper()} còn hiệu lực riêng cho {day}"
            else:
                clause = f"lệnh có áp dụng cho {serial.upper() if serial else permit_ref} vào ngày {day} hay không"
            work = f"Tra {missing} trên bản gốc {note_ref} để xác định {clause}"
            need(f"{note['source_id']} thiếu {missing}", work,
                 f"đối chiếu {missing} trên {note['source_id']} để xác định {clause}")
        elif kind == "batch":
            need("đợt đang bị dừng", f"Lấy văn bản gỡ lệnh {note_ref} hoặc ngoại lệ có thẩm quyền cho đợt",
                 f"có văn bản gỡ lệnh toàn đợt hoặc ngoại lệ có thẩm quyền và xác nhận quyền còn hiệu lực cho {day}")
            ticket_steps.append(f"Sau khi có văn bản, xác nhận quyền đúng phạm vi còn hiệu lực cho ngày {day}")
        elif kind == "stopped":
            need(f"quyền {permit['source_id']} thuộc lệnh dừng",
                 f"Xác thực văn bản mở lại {permit_ref} hoặc quyền khác đúng phạm vi cấp sau {note_ref}",
                 f"có văn bản mở lại quyền hoặc quyền thay đúng phạm vi cho {day}")
        elif kind == "corrected_stop":
            need(f"đính chính trên {note['source_id']} cấm dùng giấy {serial.upper()}",
                 f"Loại giấy {serial.upper()} theo đính chính tại {note_ref}. Chỉ dùng lại khi có văn bản mở lại "
                 f"hoặc lấy quyền thay đúng phạm vi cho {day} cấp sau {note['source_id']} ngày {match[1]}",
                 f"có văn bản mở lại giấy {serial.upper()} hoặc quyền thay cho {day} cấp sau đính chính")
    if not fields.get(notice_field):
        need("thiếu căn cứ về đích lệnh", "Xác minh thông báo áp dụng cho đúng cấu hình",
             f"xác nhận thông báo áp dụng cho quyền ngày {day}")
    if tasks:
        context = f"{subject} ngày {day}"
        retain = []
        if readings and not disputed:
            retain.append("Giữ dòng ký " + ", ".join(source_reference(v[1]) for v in readings))
        if valid and notices_clear and fields.get(notice_field) and not extra_control:
            retain.append(f"Giữ quyền {source_reference(permit)} cho {day}")
        work = ". ".join(tasks + retain)
        reason = "Chưa thể báo dung tích vì " + " và ".join(causes) + "."
        resume = f"Cho {context}, Catalog cần hoàn tất: {work}. Sales chỉ báo giá trị đã chốt khi đủ dòng ký và quyền đúng ngày."
        assignment = ". ".join(tasks + list(dict.fromkeys(ticket_steps)) + retain)
        _, gaps = gap("catalog_owner", reason, f"Cho {context}: {assignment}.", resume)
        # Resolve permission before giving the reconciled value to Sales.
        conclusion = "chốt một giá trị sau đối soát"
        ordered = [p for p in dict.fromkeys(promises) if p != conclusion]
        if disputed:
            if ordered:
                ordered.append(conclusion)
            else:
                sources = ", ".join(r[1]["source_id"] for r in readings)
                ordered.append(f"đối soát các dòng ký {sources} một lần và chốt số được báo cho {day}")
        gaps[0][1]["customer_followup"] = customer_intro + " và ".join(ordered) + "."
        return claims, gaps + component_gaps
    value_claim = signed_volume_claim(readings, "ml", f"{subject} ngày {day}", cite_reading=True)
    if missing_locator:
        references = ", ".join(source_reference(row) for _, row, _, _ in readings)
        value_claim["text"] += f" Căn cứ đo: {references}."
    value_claim["source_ids"].append(permit["source_id"])
    value_claim["source_ids"].extend(r["source_id"] for r in fields[notice_field] + barriers)
    value_claim["text"] += f" Quyền {source_reference(permit)} còn hiệu lực cho {day}."
    value_claim["_sales_delivery"] = value_claim["text"]
    value_claim["_sales_complete"] = True
    return [value_claim, *claims], component_gaps


def sales_reply(claims, gaps):
    parts = [c["text"] for c in claims] + [a.get("customer_reason", reason) for reason, a in gaps]
    followups = dict.fromkeys(a.get("customer_followup", "Tôi cần đối chiếu lại với Catalog trước khi xác nhận phần này."
                                    if a["role"] == "catalog_owner" else a["action"]) for _, a in gaps)
    return " ".join([*parts, *followups])


def advise(data):
    validate(data)
    q = norm(data["question"])
    # A trailing batch/date is a request qualifier, including after a parenthesized SKU.
    q = DATED_BATCH.sub(r", tính đến \2 của đợt \1", q)
    policy = data["policy"]
    claims, gaps = [], []
    mark_reply = ""
    header = ""
    carton_context = None
    needs_packing_list = False
    if policy["authority"] != AUTHORITY or set(policy["rules"]) != RULES:
        _, gaps = gap("sales", "Phạm vi tư vấn chưa được xác nhận cho chính sách này.",
                      f"Đối chiếu chính sách tư vấn được phê duyệt, xác nhận đúng thẩm quyền và đủ {len(RULES)} quy tắc trước khi tư vấn.",
                      "Sales chỉ tiếp tục tư vấn khi đã đối chiếu chính sách được phê duyệt và xác nhận "
                      "đúng thẩm quyền, đủ các quy tắc áp dụng. Sales kiểm nguồn còn hiệu lực cho từng thông tin; "
                      "chỉ báo số đo khi có phiếu đo đã ký đúng phạm vi và đủ quyền dùng số cho ngày khách hỏi.")
        gaps[0][1]["customer_followup"] = "Tôi sẽ kiểm tra quyền tư vấn và báo lại khi các điều kiện được xác nhận."
    else:
        carton = any(carton_field(r)[0] for r in data["records"]) or "thùng hỗn hợp" in q
        lookup = q
        volume_ask = ("volume" in families(q) or bool(re.search(r"\b(?:ml|lít|l|mức nước|(?:chứa|giữ) được bao nhiêu (?:tới|đến) vạch|nước (?:đến|chạm))\b",q)))
        dated = not carton and volume_ask and contains(q,"vạch") and any(
            dated_evidence(r) and contains(q,norm(r["sku"])) for r in data["records"] if r["state"] == "current")
        if dated:
            lookup = re.sub(r"\blô (?=" + ID_TOKEN + r")","đợt ",lookup)
            # Parentheses close the documented variant. Following prose may
            # identify the workplace or setup rather than extending its label.
            for sku in {r["sku"] for r in data["records"]}:
                lookup = re.sub(sku_annotation(sku), lambda m: ", " + m[0] + ", ", lookup)
                lookup = re.sub(r"\bmã " + re.escape(norm(sku)) + r"(?= của đợt )", lambda m: ", " + m[0] + ",", lookup)
        if carton:
            # Child IDs in explicit SKU queries are not additional container identities.
            lookup = re.sub(rf"\bcủa sku\s+{SKU_CODE}(?![\w.-])(?:\s+và sku\s+{SKU_CODE}(?![\w.-]))*",
                            "của sku thành phần", q)
        eligible, problem = identity(lookup, data["records"], dated=dated)
        if problem:
            _, gaps = problem
        else:
            with localcontext() as ctx:
                ctx.prec = 80
                header = "" if carton else configured_variant(eligible, lookup)
                batches, dates = set(BATCH.findall(q)), set(AS_OF.findall(q))
                review_volume = bool(batches or dates or any(norm(r["field"]) in AUTHORITY_FIELDS for r in eligible))
                context = None
                if review_volume:
                    batch = next(iter(batches)) if len(batches) == 1 else None
                    if re.search(r"\b(?:trừ|không phải) (?:mã )?đợt\b", q):
                        batch = None
                    context = (batch, next(iter(dates)) if len(dates) == 1 else None)
                setups = set()
                registered = register_advice(q, eligible) if not carton else None
                if registered is not None:
                    claims, gaps = registered
                    parts = []
                elif dated and header:
                    claims, gaps, mark_reply = dated_question(lookup, eligible, header, data["records"])
                    parts = []
                else:
                    parts = question_parts(q, eligible[0]["sku"], component_conditions=bool(header))
                for part in parts:
                    if part.strip(" .,"):
                        bound = None
                        if header:
                            # A later change of configuration cannot ground an earlier answer.
                            setups = {m[1].strip() for m in SETUP.finditer(part)} or setups
                            bound = configured_clause(part, setups, eligible, header, context, data["records"])
                        if (bound is None and review_volume and not carton and
                                ("volume" in families(part) or
                                 any(contains(part, u) for u in ("ml", "l", "lít")))):
                            # An unparsed recovery question cannot fall back to unguarded numeric advice.
                            bound = gap("catalog_owner", "Chưa xác định được vạch và phạm vi dùng lại số đo.",
                                        "Xác minh vạch, cấu hình và căn cứ dùng lại của số đo khách hỏi.",
                                        "Đã gắn đúng vạch với quyền dùng lại và phiếu đo hiện hành.")
                        if bound is not None:
                            new_claims, missing = bound
                            claims.extend(c for c in new_claims if c not in claims)
                            gaps.extend(g for g in missing if g not in gaps)
                            continue
                        rows, scope_problem = scoped_rows(eligible, part, lookup)
                        if scope_problem:
                            gaps.extend(g for g in scope_problem[1] if g not in gaps)
                            continue
                        mixed = None
                        if carton and (any(carton_field(r)[0] for r in rows) or "thùng hỗn hợp" in q):
                            # A lot in the question is a condition even if only one lot was supplied.
                            lots = re.findall(r"\blô\s+(.+?)(?=\s+(?:có|gồm|chứa|tổng|và|thì|là)\b|[?,;.!]|$)", q)
                            scopes = {norm(s) for s in re.split(r"[/;|]", rows[0]["scope"])}
                            if any("lô " + lot.strip() not in scopes for lot in lots):
                                mixed = carton_problem([], "Chưa xác nhận bảng kê đúng lô khách hỏi.")
                            else:
                                mixed = carton_counts(part, rows, rows[0]["sku"])
                            if mixed is not None:
                                carton_context = rows
                                needs_packing_list |= bool(mixed[1])
                        new_claims, missing = clause(part, rows) if mixed is None else mixed
                        claims.extend(c for c in new_claims if c not in claims)
                        gaps.extend(g for g in missing if g not in gaps)
    decision = ("PARTIAL" if claims else "HOLD") if gaps else ("ANSWER" if claims else "HOLD")
    missing = [message for message, _ in gaps]
    resume = ("Hoàn tất sau khi Sales gửi thông tin theo các phiếu đã dẫn."
              if header else "Khách xác nhận đúng mã và phạm vi sử dụng.")
    actions = [action for _, action in gaps] or [{"role": "sales", "action": "Giải thích quy cách theo đúng phiếu đã dẫn.",
                                                 "resume_condition": resume}]
    deliveries, other_details = [], []
    complete_delivery = False
    for claim in claims:
        if claim.pop("_sales_complete", False):
            complete_delivery = True
        if "_sales_delivery" in claim:
            deliveries.append(claim.pop("_sales_delivery"))
        else:
            other_details.append(claim["text"].rstrip("."))
    if deliveries and not gaps:
        if complete_delivery:
            deliveries.extend(other_details)
        details = ". ".join(dict.fromkeys(deliveries))
        actions = [dict(role="sales", action="Gửi khách các thông tin đã xác minh. " + details + ".",
                        resume_condition="Hoàn tất khi Sales báo khách theo căn cứ đã xác minh. " + details + ".")]
    if carton_context:
        reply = carton_reply(carton_context, claims, gaps)
        if needs_packing_list:
            reply += " Cần đối chiếu bảng kê đóng gói của đúng lô."
    else:
        reply = mark_reply or sales_reply(claims, gaps)
    for action in actions:
        action.pop("customer_followup", None)
        action.pop("customer_reason", None)
    return {"schema": "amc.sales-advice-output/1", "case_id": data["case_id"], "decision": decision,
            "customer_reply": reply.strip(), "claims": claims, "missing": missing, "next_actions": actions,
            "limitations": [NONTRANSACTIONAL]}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate_json_key")
    return obj


if __name__ == "__main__":
    try:
        request = json.loads(sys.stdin.buffer.read().decode("utf-8"), object_pairs_hook=unique_object)
        result = advise(request)
        sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
    except (UnicodeError, ValueError) as error:
        print("invalid_request:", type(error).__name__, file=sys.stderr)
        sys.exit(2)
