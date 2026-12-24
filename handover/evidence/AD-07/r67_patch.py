"""Run 67: the statement-of-work page (module AGY-03) joins the workspace the way the support desk page does. Five existing static
files each get their lines at one anchor (their line endings are kept); three new files are written from the drafts. Every anchor
must be found exactly once; nothing is written when one is not.
Usage: r67_patch.py <repo> <draft dir> [--dry]"""
import sys
from pathlib import Path

repo, drafts = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
STATIC = repo / "app" / "static"


def plan(path, change):
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    rows = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    change(rows)
    return path, eol.join(rows).encode("utf-8"), eol


def after(rows, anchor, lines):
    hits = [n for n, line in enumerate(rows) if line == anchor]
    assert len(hits) == 1, (anchor[:60], hits)
    rows[hits[0] + 1:hits[0] + 1] = lines


def swap(rows, old, new):
    hits = [n for n, line in enumerate(rows) if old in line]
    assert len(hits) == 1 and rows[hits[0]].count(old) == 1, (old[:60], hits)
    rows[hits[0]] = rows[hits[0]].replace(old, new)


def untouched(rows, *needles):
    assert not any(needle in line for line in rows for needle in needles), "the page is already wired"


def app_js(rows):
    untouched(rows, "createCommercialDesk", "commercialDesk")
    after(rows, "  const supportDesk = createSupportDesk(api);", ["  const commercialDesk = createCommercialDesk(api);"])
    after(rows, "    supportDesk.scope(state.tenantId,state.role,state.readOnly ? [] : state.clients,state.userId);",
          ["    commercialDesk.scope(state.tenantId,state.role,state.readOnly ? [] : state.clients,state.userId);"])


def nav_css(rows):
    untouched(rows, "commercial-nav")
    swap(rows, ".staff-nav,.workforce-nav,.review-nav,.settings-nav,.account-nav,.support-nav{display:none}",
         ".staff-nav,.workforce-nav,.review-nav,.settings-nav,.account-nav,.support-nav,.commercial-nav{display:none}")
    swap(rows, "body[data-access=staff] :is(.staff-nav,.workforce-nav,.review-nav,.settings-nav,.account-nav,.support-nav),",
         "body[data-access=staff] :is(.staff-nav,.workforce-nav,.review-nav,.settings-nav,.account-nav,.support-nav,.commercial-nav),")
    swap(rows, "body[data-access=portal] :is(.review-nav,.account-nav,.support-nav),body[data-access=account] .account-nav{display:flex}",
         "body[data-access=portal] :is(.review-nav,.account-nav,.support-nav,.commercial-nav),body[data-access=account] .account-nav{display:flex}")


NAV = ('        <a href="#/commercial" data-route="commercial" class="nav commercial-nav" aria-label="Hợp đồng phạm vi công việc" title="Hợp đồng phạm vi công việc">'
       '<svg class="icon" aria-hidden="true" focusable="false"><use href="/static/interface-icons.svg#contract"/></svg><span>Hợp đồng phạm vi công việc</span></a>')
SECTION = [
    '        <section id="commercial-desk" data-screen="commercial" class="panel" aria-labelledby="commercial-title" hidden>',
    '          <h2 id="commercial-title">Hợp đồng phạm vi công việc</h2>',
    "          <p>Mỗi hợp đồng có các bản đánh số. Khách ký đúng bản đã đọc; agency đổi giá hoặc phạm vi thì lập bản mới và bản cũ hết hiệu lực.</p>",
    '          <details id="commercial-new">',
    "            <summary>Lập hợp đồng mới</summary>",
    '            <form id="commercial-form"></form>',
    "          </details>",
    '          <p id="commercial-notice" role="status" aria-live="polite"></p>',
    '          <div id="commercial-list"></div>',
    "        </section>",
]


def index_html(rows):
    untouched(rows, "commercial-desk", "commercial-desk.js")
    after(rows, '  <script src="/static/support-desk.js" defer></script>',
          ['  <link rel="stylesheet" href="/static/commercial-desk.css">', '  <script src="/static/commercial-desk.js" defer></script>'])
    support_nav = [line for line in rows if line.startswith('        <a href="#/support" data-route="support"')]
    assert len(support_nav) == 1, support_nav
    after(rows, support_nav[0], [NAV])
    listing = '          <div id="support-list"></div>'
    hits = [n for n, line in enumerate(rows) if line == listing]
    assert len(hits) == 1 and rows[hits[0] + 1] == "        </section>", hits
    rows[hits[0] + 2:hits[0] + 2] = SECTION


def icons(rows):
    untouched(rows, 'id="contract"')
    support = [line for line in rows if line.startswith('<symbol id="support"')]
    assert len(support) == 1, support
    after(rows, support[0], ['<symbol id="contract" viewBox="0 0 24 24"><path d="M6 3h9l4 4v14H6zM15 3v4h4M9 12h7M9 15h4M8.5 19c1.5-2.5 2.5 1.5 4.5-1.5 1-1.5 2-1 3 .5"/></symbol>'])


def screens_js(rows):
    swap(rows, "return ['reviews','workforce','account','support'].includes(view);", "return ['reviews','workforce','account','support','commercial'].includes(view);")


plans = [plan(STATIC / "app.js", app_js), plan(STATIC / "design-system.css", nav_css), plan(STATIC / "index.html", index_html),
         plan(STATIC / "interface-icons.svg", icons), plan(STATIC / "screens.js", screens_js)]
NEW = {"commercial-desk.js": drafts / "commercial-desk.js", "commercial-desk.css": drafts / "commercial-desk.css"}
for name in NEW:
    assert not (STATIC / name).exists(), name
JOURNEY = repo / "tests" / "browser_commercial.py"
assert not JOURNEY.exists()
if DRY:
    for path, data, eol in plans:
        print("dry |", path.name, "| eol", repr(eol), "|", len(path.read_bytes()), "->", len(data), "bytes")
    print("dry | new:", sorted(NEW), "and tests/browser_commercial.py")
else:
    for path, data, _ in plans:
        path.write_bytes(data)
    for name, source in NEW.items():
        assert b"\r" not in source.read_bytes(), name
        (STATIC / name).write_bytes(source.read_bytes())
    assert b"\r" not in (drafts / "browser_commercial.py").read_bytes()
    JOURNEY.write_bytes((drafts / "browser_commercial.py").read_bytes())
    print("written:", sorted(p.name for p, _, _ in plans) + sorted(NEW) + ["browser_commercial.py"])
