"""The call to action of one rendered landing page on a phone (MKT-12), read from the stored file before the page is approved.
No browser runs: only the CSS subset of the product's own pages is evaluated, and what cannot be read is never a pass."""
from base64 import b64decode
from hashlib import sha256
from html.parser import HTMLParser
import re

from fastapi import APIRouter

from . import production_studios as studio
from .knowledge_store import missing

router = APIRouter(prefix="/api/tenants/{tenant_id}/deliverables/{did}/studio/production", tags=["Landing on a phone"])
WIDTH, TARGET, READABLE, INSET = 390, 44, 12, 96  # CSS pixels
CHECKS = ("viewport", "present", "shown", "first", "target", "label", "destination")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
# These properties cannot hide, move or cover an element; FIXED names the values of some that are known to be harmless; harmless() has the rest.
SAFE = re.compile(r"--[\w-]+|color-scheme|background|font[\w-]*|line-height|gap|cursor|align-items"
                  r"|justify-content|flex-wrap|overflow-wrap|white-space|box-sizing|(?:max-)?width|min-height")
FIXED = {"display": r"none|block|inline|flex|grid|inline-block|inline-flex", "color": r"inherit|#(?:[\da-fA-F]{3}){1,2}", "grid-row": r"auto|span \d",
         "grid-column": r"auto|1\s*/\s*-1|span \d", "grid-template-columns": r"1fr|minmax\(0,\s*1fr\)"}
TOKEN = re.compile(r"(\*|[a-zA-Z][\w-]*)|\.([\w-]+)|#([\w-]+)|\[([\w-]+)(?:=[\"']?([\w-]+)[\"']?)?\]|:(root)"
                   r"|:(where|not)\(([^()\s,]+)\)|:(focus-visible|focus|hover|active|disabled)(?![\w-])")


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.text = tag, attrs, ""
        self.chain = [self, *(parent.chain if parent else [])]


class Tree(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.nodes, self.open = [], []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.nodes.append(Node(tag, {k: v or "" for k, v in attrs}, self.open[-1] if self.open else None))
        if tag not in VOID:
            self.open.append(self.nodes[-1])

    def handle_endtag(self, tag):
        at = [n for n, node in enumerate(self.open) if node.tag == tag]
        del self.open[at[-1] if at else len(self.open):]

    def handle_data(self, data):
        for node in self.open:
            node.text += data


def pixels(value, em=16.0):
    if call := re.fullmatch(r"(clamp|min|max)\(([^()]*)\)", value):
        parts = [pixels(part.strip(), em) for part in call[2].split(",")]
        if None in parts or call[1] == "clamp" and len(parts) != 3:
            return None
        return max(parts[0], min(parts[1:])) if call[1] == "clamp" else (min if call[1] == "min" else max)(parts)
    plain = re.fullmatch(r"(-?(?:\d+\.?\d*|\.\d+))(px|rem|em|vw|%)?", value)
    if not plain or not plain[2] and float(plain[1]):
        return None
    return float(plain[1]) * {None: 1, "px": 1, "rem": 16, "em": em, "vw": WIDTH / 100, "%": WIDTH / 100}[plain[2]]


def compound(text, node):
    """The specificity of one compound selector on this element or None; a selector that cannot be read raises ValueError."""
    at, weight, match = 0, [0, 0, 0], True
    while at < len(text):
        if not (token := TOKEN.match(text, at)):
            raise ValueError(text)
        at = token.end()
        tag, name, ident, attr, value, root, function, inner, state = token.groups()
        if function == "not" and inner[0] not in ".[":
            raise ValueError(text)
        weight[2 if tag else 0 if ident else 1] += tag != "*" and function != "where"
        match &= (tag.lower() in ("*", node.tag) if tag else name in node.attrs.get("class", "").split() if name else ident == node.attrs.get("id") if ident
                  else attr.lower() in node.attrs and value in (None, node.attrs[attr.lower()]) if attr else node.tag == "html" if root
                  else (compound(inner, node) is None) == (function == "not") if function else False)
    return tuple(weight) if match else None


def matches(selector, node):
    *outer, last = selector.split()
    found = [compound(last, node)]
    chain = node.chain[1:]
    for part in reversed(outer):
        weights = [compound(part, parent) for parent in chain]
        at = next((n for n, weight in enumerate(weights) if weight), None)
        found.append(None if at is None else weights[at])
        chain = [] if at is None else chain[at + 1:]
    return None if None in found else tuple(map(sum, zip(*found)))


def in_force(condition, scheme):
    """Whether a media condition holds on the phone; None when it cannot be read."""
    def part(text):
        if size := re.fullmatch(r"\(\s*(max|min)-width\s*:\s*(\d+(?:\.\d+)?(?:px|r?em))\s*\)", text):
            return WIDTH <= pixels(size[2]) if size[1] == "max" else WIDTH >= pixels(size[2])
        if theme := re.fullmatch(r"\(\s*prefers-color-scheme\s*:\s*(dark|light)\s*\)", text):
            return theme[1] == scheme
        return {"screen": True, "all": True, "only screen": True, "print": False}.get(text)
    queries = [[part(text.strip()) for text in re.split(r"\band\b", query)] for query in condition.split(",")]
    held = [False if False in query else None if None in query else True for query in queries]
    return True if True in held else None if None in held else False


def declarations(body):
    pairs = [item.split(":", 1) for item in body.split(";") if ":" in item]
    return [(name.strip().lower(), re.sub(r"\s*!\s*important$", "", value.strip()), "!" in value) for name, value in pairs]


def rules(css, scheme, unread):
    """The rules in force as (selectors, declarations); every head that cannot be judged lands in unread."""
    found, at = [], 0
    while (start := css.find("{", at)) >= 0:
        depth, end = 1, start + 1
        while depth and end < len(css):
            depth += {"{": 1, "}": -1}.get(css[end], 0)
            end += 1
        head, body, at = css[at:start].strip(), css[start + 1:end - 1], end
        media = head.lower().startswith("@media")
        held = in_force(head[6:].lower(), scheme) if media else None if head[:1] == "@" or "{" in body else True
        if held is None or depth:
            unread.append(head)
        elif held:
            found += rules(body, scheme, unread) if media else [(re.split(r",(?![^(]*\))", head), declarations(body))]
    if css[at:].strip():
        unread.append(css[at:].strip()[:80])
    return found


def harmless(name, value, around_action):
    """Whether one declaration leaves the action visible and in the order of the markup; an unknown one does not count as harmless."""
    sizes = [pixels(token) for token in re.findall(r"[\w-]+\([^()]*\)|\S+", value) if token != "auto"]
    if name.startswith(("margin", "padding")):
        return all(size is not None and 0 <= size <= INSET for size in sizes)
    if name.startswith(("border", "outline")):
        return all(size is None or size <= INSET for size in sizes)
    if name in ("width", "max-width") and around_action:
        return all(size is not None and TARGET <= size and (name == "max-width" or size <= WIDTH) for size in sizes)
    if name in ("height", "vertical-align", "letter-spacing"):
        return not around_action
    return bool(re.fullmatch(FIXED[name], value) if name in FIXED else SAFE.fullmatch(name))


class Page:
    """One page in one color scheme: the declarations that win on every element, and what follows from them."""

    def __init__(self, nodes, scheme):
        self.nodes, unread = nodes, [f"<{node.tag}> with conditions" for node in nodes if node.tag in ("link", "style") and node.attrs]
        self.actions = [node for node in nodes if node.tag == "button" or node.tag == "a" and "href" in node.attrs or node.attrs.get("role") == "button"
                        or node.tag == "input" and node.attrs.get("type") in ("submit", "button", "image", "reset")]
        css = re.sub(r"/\*.*?\*/", " ", "\n".join(node.text for node in nodes if node.tag == "style"), flags=re.S)
        sheet, self.style = rules(css, scheme, unread), {}
        for node in nodes:
            self.style[node] = self._style(node, sheet, unread)
        around = {part for action in self.actions for part in action.chain}
        self.doubts = [f"cannot read: {text}" for text in dict.fromkeys(unread)] + [
            f"{node.tag} {{ {name}: {value} }}" for node in nodes for name, value in self.style[node].items()
            if not harmless(name, value, node in around) or name.startswith("--") and node is not nodes[0]] + [  # variables are read from the root only
            f"<{node.tag}> inside an action" for node in nodes if any(part in self.actions for part in node.chain[1:])]

    def _style(self, node, sheet, unread):
        found = [((9, 0, 0), item) for item in declarations(node.attrs.get("style", ""))]
        for selectors, items in sheet:
            try:
                weights = [weight for selector in selectors if (weight := matches(selector, node))]
            except ValueError as unknown:
                unread.append(str(unknown))
                continue
            found += [(max(weights), item) for item in items] if weights else []
        style, root = {}, self.style.get(self.nodes[0], {})
        for _, (name, value, _) in sorted(found, key=lambda row: (row[1][2], row[0])):
            style.pop(name, None)  # the winner goes last, so a later shorthand is seen after an earlier longhand
            style[name] = re.sub(r"var\((--[\w-]+)\)", lambda m: root.get(m[1], m[0]), value)
        return style

    def hidden_by(self, node):
        for part in node.chain:
            if self.style[part].get("display") == "none":
                return f"{part.tag} {{ display: none }}"
            if {"hidden", "inert", "popover"} & set(part.attrs) or part.attrs.get("aria-hidden") == "true" or part.tag in ("template", "noscript", "dialog", "details"):
                return f"<{part.tag}> is not offered to the reader"
        return None

    def font(self, node):
        size = 16.0 if len(node.chain) == 1 else self.font(node.chain[1])
        value = next((v for k, v in reversed(self.style[node].items()) if k in ("font", "font-size")), None)
        if value is None:
            return 13.33 if node.tag in ("button", "input") else size
        token = re.search(r"(?:^|\s)((?:clamp|min|max)\([^()]*\)|[\d.]+(?:px|r?em))(?=[/\s]|$)", value)
        return size if value == "inherit" else pixels(token[1], size) if token else 0.0

    def box(self, node):
        """The width and height this action cannot fall below: its padding and narrow letters, and the declared minimum height."""
        style, font = self.style[node], self.font(node)
        if style.get("display", "inline" if node.tag == "a" else "inline-block") == "inline":
            return 0, 0  # a minimum height does not apply to an inline box
        sides = [] if any(name.startswith("padding-") for name in style) else [pixels(token, font) or 0 for token in style.get("padding", "0").split()]
        around = 2 * min(sides[1:] or sides or [0])
        height = style.get("min-height", "0")  # a share of the parent's height is no sure height
        limits = [size for name in ("width", "max-width") if (size := pixels(style.get(name, ""), font)) is not None]
        return int(min(around + len(words(node.text)) * font / 4, *limits, WIDTH)), int("%" not in height and pixels(height, font) or 0)


def words(text):
    return " ".join(text.split())


def read(page, label):
    """The findings of one color scheme as (check, status, evidence), the action a reader meets first and what precedes it."""
    found = [("shown", "review", text) for text in page.doubts]
    viewports = [node.attrs.get("content", "") for node in page.nodes if node.tag == "meta" and node.attrs.get("name", "").lower() == "viewport"]
    found += [("viewport", "fail", f"viewport is '{text}'") for text in viewports or [""] if "width=device-width" not in re.split(r"[\s,;]+", text)]
    offered = [node for node in page.actions if not page.hidden_by(node)]
    calls = [node for node in page.actions if words(node.text) == words(label)]
    if not calls:
        return [*found, *((check, "fail", f"no link or button reads '{label}'") for check in CHECKS[1:])], None, None
    found += [("shown", "fail", reason) for node in calls if (reason := page.hidden_by(node))]
    call = next((node for node in calls if node in offered), calls[0])
    before = [node.tag for node in page.nodes[:page.nodes.index(call)] if not page.hidden_by(node)]
    passed = {"sections": before.count("section"), "fields": before.count("input") + before.count("select")}
    if offered and offered[0] is not call:
        found.append(("first", "fail", f"'{words(offered[0].text)}' is read before the action"))
    elif passed["sections"]:
        found.append(("first", "review", f"{passed['sections']} sections are read before the action"))
    for node in offered:
        name, (width, height) = words(node.attrs.get("aria-label", node.text)), page.box(node)
        if min(width, height) < TARGET:
            found.append(("target", "fail", f"'{name}' is only sure to be {width} x {height} px"))
        if not name or name != words(node.text) or "aria-labelledby" in node.attrs:
            found.append(("label", "fail", f"'{words(node.text)}' is spoken as '{name}'"))
        if page.font(node) < READABLE:
            found.append(("label", "fail", f"'{name}' is written at {page.font(node):.0f} px"))
    for node in calls:
        link = node.tag == "a"
        place = next((n for n in page.nodes if n.attrs.get("id") and node.attrs.get("href") == "#" + n.attrs["id"]), None) if link else node
        form = next((n for n in place.chain if n.tag == "form"), None) if place else None
        sends = [n for n in offered if form in n.chain and n.tag == "button" and n.attrs.get("type", "submit") == "submit" and not any("disabled" in part.attrs for part in n.chain)]
        if not sends or not link and node not in sends:
            found.append(("destination", "fail", f"'{words(node.text)}' does not lead to a form that can be sent"))
    width, height = page.box(call)
    return found, {"label": words(call.text), "element": call.tag, "target": call.attrs.get("href"), "width_px": width, "height_px": height}, passed


def inspect(html, label):
    """The check of one page as a pure function: the worst finding of the light and of the dark page counts."""
    nodes = Tree(html.decode("utf-8")).nodes
    (light, action, before), (dark, _, _) = (read(Page(nodes, scheme), label) for scheme in ("light", "dark"))
    found = list(dict.fromkeys(light + dark))

    def worst(*names):
        return max((status for check, status, _ in found if check in names), key=("pass", "review", "fail").index, default="pass")

    checks = [{"id": name, "status": worst(name), "evidence": [text for check, _, text in found if check == name]} for name in CHECKS]
    return {"width_px": WIDTH, "target_px": TARGET, "basis": "stored HTML and CSS, no browser",
            "not_checked": ["color contrast", "page scripts", "position on the first screen"], "result": worst(*CHECKS), "action": action,
            "before_action": before, "checks": checks}


@router.get("/{pid}/mobile-check")
def mobile_check(tenant_id: str, did: str, pid: str, user: studio.Actor, db: studio.DB):
    doc, _, store = studio.scope(db, user, tenant_id, did, False)
    row = studio.get_package(store, doc, pid)
    if row.result["kind"] != "landing":
        missing()
    page = b64decode(row.result["payloads"]["landing.html"])
    return {"package_id": row.id, "package_digest": row.result["digest"], "studio_revision": row.result["studio_revision"],
            "file_digest": sha256(page).hexdigest(), **inspect(page, row.result["master"]["sections"]["call_to_action"])}
