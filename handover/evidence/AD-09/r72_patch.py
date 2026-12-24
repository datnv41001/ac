"""Run 72: the communication-brief page (module MKT-14) joins the workspace for staff and for the client contact who approves its
items, the way the statement-of-work page does. Five existing static files each get their lines at one anchor (their line endings
are kept); two new static files and the journey are written from the drafts. `screens.js` gets the route in the list of the
routes a client contact may open. Every anchor must be found exactly once; nothing is written when one is not.
Usage: r72_patch.py <repo> <draft dir> [--dry]"""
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
    untouched(rows, "createInfluenceDesk", "influenceDesk")
    after(rows, "  const billingDesk = createBillingDesk(api);", ["  const influenceDesk = createInfluenceDesk(api);"])
    after(rows, "    billingDesk.scope(state.tenantId,state.role,state.userId);",
          ["    influenceDesk.scope(state.tenantId,state.role,state.readOnly ? [] : state.clients,state.userId,state.readOnly ? [] : state.brands);"])


def nav_css(rows):
    untouched(rows, "influence-nav")
    swap(rows, ".commercial-nav,.billing-nav{display:none}", ".commercial-nav,.billing-nav,.influence-nav{display:none}")
    swap(rows, "body[data-access=staff] :is(.staff-nav,.workforce-nav,.review-nav,.settings-nav,.account-nav,.support-nav,.commercial-nav,.billing-nav),",
         "body[data-access=staff] :is(.staff-nav,.workforce-nav,.review-nav,.settings-nav,.account-nav,.support-nav,.commercial-nav,.billing-nav,.influence-nav),")
    # The portal list gets the page: the client contact approves the items of the brief from it.
    swap(rows, "body[data-access=portal] :is(.review-nav,.account-nav,.support-nav,.commercial-nav),body[data-access=account] .account-nav{display:flex}",
         "body[data-access=portal] :is(.review-nav,.account-nav,.support-nav,.commercial-nav,.influence-nav),body[data-access=account] .account-nav{display:flex}")


def screens_js(rows):
    untouched(rows, "influence")
    swap(rows, "if (role === 'client_viewer') return ['reviews','workforce','account','support','commercial'].includes(view);",
         "if (role === 'client_viewer') return ['reviews','workforce','account','support','commercial','influence'].includes(view);")


NAV = ('        <a href="#/influence" data-route="influence" class="nav influence-nav" aria-label="Brief truyền thông và quyền duyệt" title="Brief truyền thông và quyền duyệt">'
       '<svg class="icon" aria-hidden="true" focusable="false"><use href="/static/interface-icons.svg#influence"/></svg><span>Brief truyền thông và quyền duyệt</span></a>')
SECTION = [
    '        <section id="influence-desk" data-screen="influence" class="panel" aria-labelledby="influence-title" hidden>',
    '          <h2 id="influence-title">Brief truyền thông và quyền duyệt</h2>',
    "          <p>Mỗi brief có các mục: claim, quyền hình ảnh và phát ngôn, mỗi mục có các bản đánh số. Sửa một mục thì lập bản mới; khách duyệt đúng bản đã đọc. Bàn giao khi mọi mục đều được duyệt ở bản hiện tại.</p>",
    '          <details id="influence-new">',
    "            <summary>Lập brief mới</summary>",
    '            <form id="influence-form"></form>',
    "          </details>",
    '          <p id="influence-notice" role="status" aria-live="polite"></p>',
    '          <div id="influence-list"></div>',
    "        </section>",
]


def index_html(rows):
    untouched(rows, "influence-desk", "influence-desk.js")
    after(rows, '  <script src="/static/billing-desk.js" defer></script>',
          ['  <link rel="stylesheet" href="/static/influence-desk.css">', '  <script src="/static/influence-desk.js" defer></script>'])
    billing_nav = [line for line in rows if line.startswith('        <a href="#/billing" data-route="billing"')]
    assert len(billing_nav) == 1, billing_nav
    after(rows, billing_nav[0], [NAV])
    listing = '          <div id="billing-subscription"></div>'
    hits = [n for n, line in enumerate(rows) if line == listing]
    assert len(hits) == 1 and rows[hits[0] + 1] == "        </section>", hits
    rows[hits[0] + 2:hits[0] + 2] = SECTION


def icons(rows):
    untouched(rows, 'id="influence"')
    billing = [line for line in rows if line.startswith('<symbol id="billing"')]
    assert len(billing) == 1, billing
    after(rows, billing[0], ['<symbol id="influence" viewBox="0 0 24 24"><path d="M3 10v4l4 1 12 5V4L7 9l-4 1zM19 9a4 4 0 0 1 0 6M8 15l1 6h3l-1-5"/></symbol>'])


plans = [plan(STATIC / "app.js", app_js), plan(STATIC / "design-system.css", nav_css), plan(STATIC / "screens.js", screens_js),
         plan(STATIC / "index.html", index_html), plan(STATIC / "interface-icons.svg", icons)]
NEW = {"influence-desk.js": drafts / "influence-desk.js", "influence-desk.css": drafts / "influence-desk.css"}
for name in NEW:
    assert not (STATIC / name).exists(), name
JOURNEY = repo / "tests" / "browser_influence.py"
assert not JOURNEY.exists()
if DRY:
    for path, data, eol in plans:
        print("dry |", path.name, "| eol", repr(eol), "|", len(path.read_bytes()), "->", len(data), "bytes")
    print("dry | new:", sorted(NEW), "and tests/browser_influence.py")
else:
    for path, data, _ in plans:
        path.write_bytes(data)
    for name, source in NEW.items():
        assert b"\r" not in source.read_bytes(), name
        (STATIC / name).write_bytes(source.read_bytes())
    assert b"\r" not in (drafts / "browser_influence.py").read_bytes()
    JOURNEY.write_bytes((drafts / "browser_influence.py").read_bytes())
    print("written:", sorted(p.name for p, _, _ in plans) + sorted(NEW) + ["browser_influence.py"])
