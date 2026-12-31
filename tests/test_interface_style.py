"""«Trời quang» stays one look while several people add screens: docs/AMC-STYLE-GUIDE.md is the rule, this file reads the source and names what broke it."""
from html.parser import HTMLParser
from pathlib import Path
import re

import pytest

STATIC = Path(__file__).parents[1] / "app" / "static"
GUIDE = "Xem docs/AMC-STYLE-GUIDE.md."
CORE = {"design-system.css", "amc-brand.css"}
# Read into other documents, or printed on white paper: these are not screens of the application.
APART = {"landing-layouts.css", "weekly-report.css"}
# What was already there on 31/12/2026. A number may go down and never up; a new file starts at zero.
COLOURS = {"catalog.css": 3, "change-points.css": 2, "knowledge.css": 21, "marketing-studio.css": 1, "style.css": 59, "unsaved-guard.css": 1, "workspace-focus.css": 28}
CORNERS = {"campaign-engine.css": 3, "influence-desk.css": 5, "knowledge.css": 1, "marketing-studio.css": 3, "product-guide.css": 2, "storyboard-editor.css": 1, "style.css": 13, "workspace-focus.css": 14}
FONTS = {"contract-desk.css": 2, "quote-desk.css": 1, "style.css": 1, "webhook-desk.css": 1, "workspace-focus.css": 2}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


def text(name):
    return re.sub(r"/\*.*?\*/", "", (STATIC / name).read_text("utf-8"), flags=re.S)


def themes():
    source = text("design-system.css")
    found = []
    for head in (r":root\s*\{", r":root\[data-theme=dark\]\s*\{"):
        body = re.search(head + r"(.*?)\n\}", source, re.S).group(1)
        found.append(dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", body)))
    light, dark = found
    return {"light": light, "dark": {**light, **dark}}


def light_of(value, tokens):
    value = value.strip()
    while value.startswith("var("):
        value = tokens[value[4:-1]].strip()
    digits = value.lstrip("#")
    digits = "".join(c * 2 for c in digits) if len(digits) == 3 else digits
    assert re.fullmatch(r"[0-9a-fA-F]{6}", digits), value
    parts = [int(digits[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in parts]
    return .2126 * r + .7152 * g + .0722 * b


def ratio(ink, ground, tokens):
    a, b = sorted((light_of(tokens[ink], tokens), light_of(tokens[ground], tokens)), reverse=True)
    return (a + .05) / (b + .05)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.sheets, self.sections, self.links, self.inline = [], [], [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and a.get("rel") == "stylesheet":
            self.sheets.append(a["href"].rsplit("/", 1)[1])
        if "style" in a:
            self.inline.append((tag, a.get("id")))
        if tag == "section" and "data-screen" in a:
            self.sections.append((a, self.stack[-1] if self.stack else None))
        if tag == "a" and "data-route" in a:
            self.links.append({"route": a["data-route"], "label": a.get("aria-label"), "class": a.get("class", ""), "icon": False, "name": False})
        if self.links and any(s[0] == "a" for s in self.stack):
            self.links[-1]["icon"] |= tag == "use" and "interface-icons.svg#" in a.get("href", "")
            self.links[-1]["name"] |= tag == "span"
        if tag not in VOID:
            self.stack.append((tag, a.get("id")))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        while self.stack and self.stack.pop()[0] != tag:
            pass


@pytest.fixture(scope="module")
def page():
    parsed = Page()
    parsed.feed((STATIC / "index.html").read_text("utf-8"))
    return parsed


def modules():
    return [p.name for p in sorted(STATIC.glob("*.css")) if p.name not in CORE | APART]


def over(pattern, allowed):
    counts = {name: len(re.findall(pattern, text(name))) for name in modules()}
    return {name: (n, allowed.get(name, 0)) for name, n in counts.items() if n > allowed.get(name, 0)}


def test_module_styles_take_their_colours_from_the_shared_palette():
    found = over(r"#[0-9a-fA-F]{3,8}\b(?=[\s;,)}!])|\b(?:rgb|hsl|oklch|lab|lch)a?\(", COLOURS)
    assert not found, f"Mã màu viết thẳng (đang có, được phép): {found}. Dùng var(--sky-soft), var(--ink)… {GUIDE}"


def test_module_styles_take_corners_and_letters_from_the_shared_shapes():
    corners = over(r"border-radius\s*:\s*[\d.]", CORNERS)
    assert not corners, f"Bo góc viết thẳng: {corners}. Dùng var(--petal), var(--amc-radius) hoặc var(--amc-radius-inner). {GUIDE}"
    fonts = over(r"font-family\s*:", FONTS)
    assert not fonts, f"Kiểu chữ riêng: {fonts}. Chữ đi theo var(--font). {GUIDE}"



def rules():
    return [(name, head.strip(), body) for name in modules() for head, body in re.findall(r"([^{}]+)\{([^{}]*)\}", text(name))]


def test_a_warning_box_is_as_soft_as_the_cards_around_it():
    square = [(name, head) for name, head, body in rules() if re.search(r"background(-color)?\s*:\s*var\(--(warn|danger)-bg\)", body)
              and "padding" in body and "border-radius" not in body]
    assert not square, f"Hộp báo có góc vuông: {square}. Thêm border-radius:var(--amc-radius-inner). {GUIDE}"


def test_an_outline_only_ever_means_keyboard_focus():
    found = [(name, head) for name, head, body in rules() if re.search(r"outline\s*:\s*(?!none|0)", body) and "focus" not in head and ":active" not in head]
    assert not found, f"Viền outline ngoài trạng thái focus: {found}. Mục đang chọn dùng nền var(--sky-soft). {GUIDE}"


def test_scripts_leave_looks_to_the_styles():
    looks = re.compile(r"\.style\.(?:color|background\w*|border\w*|boxShadow|font\w*|outline\w*|fill|stroke)\b"
                       r"|setAttribute\(\s*['\"](?:style|fill|stroke|color|bgcolor)['\"]")
    found = {p.name: looks.findall(p.read_text("utf-8")) for p in STATIC.glob("*.js")}
    found = {name: hits for name, hits in found.items() if hits}
    assert not found, f"Kiểu viết trong mã JS: {found}. Đặt lớp hoặc data-…, viết kiểu trong tệp CSS. {GUIDE}"


def test_the_brand_layer_is_last_and_every_module_style_is_linked(page):
    assert page.sheets[-1] == "amc-brand.css", f"amc-brand.css phải là tệp kiểu cuối cùng. {GUIDE}"
    assert len(page.sheets) == len(set(page.sheets))
    missing = [name for name in modules() if name not in page.sheets]
    assert not missing, f"Tệp kiểu chưa nối trong index.html: {missing}. {GUIDE}"


def test_every_section_of_a_screen_sits_in_the_shared_frame(page):
    assert len(page.sections) > 20
    for attrs, parent in page.sections:
        if attrs.get("id") == "onboarding":  # also shown before anyone has a workspace
            continue
        assert parent and parent[1] == "workspace", f"{attrs.get('id')}: đặt khối ngay trong #workspace để nhận khung chung. {GUIDE}"
        assert attrs.get("aria-labelledby") or attrs.get("aria-label") or attrs.get("id") == "review-panel", f"{attrs.get('id')}: thiếu tên khối. {GUIDE}"
    assert not page.inline, f"Kiểu viết trong thẻ bị chính sách bảo mật chặn: {page.inline}. {GUIDE}"


def test_every_destination_has_an_icon_and_a_name(page):
    assert len(page.links) > 15
    for link in page.links:
        assert link["icon"] and link["name"] and link["label"] and "nav" in link["class"].split(), f"Mục {link['route']}: chép đủ biểu tượng, tên và aria-label từ mục có sẵn. {GUIDE}"


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_words_stay_readable_on_every_shared_surface(theme):
    tokens = themes()[theme]
    pairs = [(ink, ground) for ink in ("--ink", "--muted", "--accent", "--danger") for ground in ("--canvas", "--paper", "--layer")]
    pairs += [("--sky-deep", "--sky-soft"), ("--accent", "--sky-soft"), ("--ink", "--sky-soft"), ("--muted", "--sky-soft"),
              ("--sun-deep", "--sun-soft"), ("--ink", "--sun-soft"), ("--warn", "--warn-bg"), ("--warn", "--canvas"), ("--danger", "--danger-bg"),
              ("--on-accent", "--accent"), ("--on-accent", "--accent-hover"), ("--action-ink", "--action-surface"),
              ("--signal-ink", "--signal"), ("--signal-ink", "--signal-hover"), ("--signal-ink", "--action-ink"), ("--hero-ink", "--hero-chip")]
    # The sky is a blend, so words must hold on each colour it passes through.
    pairs += [(ink, stop) for ink in ("--hero-ink", "--hero-muted") for stop in ("--hero", "--hero-from", "--hero-via", "--hero-to", "--hero-petal")]
    low = {f"{a} trên {b}": round(ratio(a, b, tokens), 2) for a, b in pairs if ratio(a, b, tokens) < 4.5}
    assert not low, f"{theme}: chữ khó đọc {low}. {GUIDE}"
    edges = {ground: round(ratio("--input-border", ground, tokens), 2) for ground in ("--paper", "--canvas", "--layer") if ratio("--input-border", ground, tokens) < 3}
    assert not edges, f"{theme}: viền ô nhập quá nhạt {edges}. {GUIDE}"


def test_the_guide_names_only_what_exists():
    guide = (Path(__file__).parents[1] / "docs" / "AMC-STYLE-GUIDE.md").read_text("utf-8")
    known = set(re.findall(r"(--[a-z0-9-]+)\s*:", "".join(text(n) for n in ("design-system.css", "amc-brand.css", "workspace-focus.css"))))
    assert not set(re.findall(r"`(--[a-z0-9-]+)`", guide)) - known
    for name in ("amc-petals.svg", "amc-brand.css", "interface-icons.svg"):
        assert name in guide and (STATIC / name).is_file()
