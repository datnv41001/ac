"""Run 69: the subscription page (module SAA-05) joins the workspace for staff only, the way the statement-of-work page does. Four
existing static files each get their lines at one anchor (their line endings are kept); two new static files and the journey are
written from the drafts. `screens.js` is not touched: a staff member may open any route that has a navigation link, and the list of
routes a client contact may open does not get this one. Every anchor must be found exactly once; nothing is written when one is not.
Usage: r69_patch.py <repo> <draft dir> [--dry]"""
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
    untouched(rows, "createBillingDesk", "billingDesk")
    after(rows, "  const commercialDesk = createCommercialDesk(api);", ["  const billingDesk = createBillingDesk(api);"])
    after(rows, "    commercialDesk.scope(state.tenantId,state.role,state.readOnly ? [] : state.clients,state.userId);",
          ["    billingDesk.scope(state.tenantId,state.role,state.userId);"])


def nav_css(rows):
    untouched(rows, "billing-nav")
    swap(rows, ".staff-nav,.workforce-nav,.review-nav,.settings-nav,.account-nav,.support-nav,.commercial-nav{display:none}",
         ".staff-nav,.workforce-nav,.review-nav,.settings-nav,.account-nav,.support-nav,.commercial-nav,.billing-nav{display:none}")
    swap(rows, "body[data-access=staff] :is(.staff-nav,.workforce-nav,.review-nav,.settings-nav,.account-nav,.support-nav,.commercial-nav),",
         "body[data-access=staff] :is(.staff-nav,.workforce-nav,.review-nav,.settings-nav,.account-nav,.support-nav,.commercial-nav,.billing-nav),")
    # The portal list stays as it is: a client contact has no link to the subscription of the agency.
    portal = [line for line in rows if line.startswith("body[data-access=portal] :is(")]
    assert len(portal) == 1 and "commercial-nav),body[data-access=account]" in portal[0] and "billing-nav" not in portal[0], portal


NAV = ('        <a href="#/billing" data-route="billing" class="nav billing-nav" aria-label="Thuê bao và mức dùng" title="Thuê bao và mức dùng">'
       '<svg class="icon" aria-hidden="true" focusable="false"><use href="/static/interface-icons.svg#billing"/></svg><span>Thuê bao và mức dùng</span></a>')
SECTION = [
    '        <section id="billing-desk" data-screen="billing" class="panel" aria-labelledby="billing-title" hidden>',
    '          <h2 id="billing-title">Thuê bao và mức dùng</h2>',
    "          <p>Mỗi agency có một thuê bao chia thành các kỳ đánh số. Đổi gói có hiệu lực từ kỳ kế; hủy giữ quyền dùng đến hết kỳ hiện tại. Trước khi cấp việc, các kỳ được đối chiếu với đồng hồ.</p>",
    '          <p id="billing-notice" role="status" aria-live="polite"></p>',
    '          <div id="billing-plans"></div>',
    '          <div id="billing-subscription"></div>',
    "        </section>",
]


def index_html(rows):
    untouched(rows, "billing-desk", "billing-desk.js")
    after(rows, '  <script src="/static/commercial-desk.js" defer></script>',
          ['  <link rel="stylesheet" href="/static/billing-desk.css">', '  <script src="/static/billing-desk.js" defer></script>'])
    commercial_nav = [line for line in rows if line.startswith('        <a href="#/commercial" data-route="commercial"')]
    assert len(commercial_nav) == 1, commercial_nav
    after(rows, commercial_nav[0], [NAV])
    listing = '          <div id="commercial-list"></div>'
    hits = [n for n, line in enumerate(rows) if line == listing]
    assert len(hits) == 1 and rows[hits[0] + 1] == "        </section>", hits
    rows[hits[0] + 2:hits[0] + 2] = SECTION


def icons(rows):
    untouched(rows, 'id="billing"')
    contract = [line for line in rows if line.startswith('<symbol id="contract"')]
    assert len(contract) == 1, contract
    after(rows, contract[0], ['<symbol id="billing" viewBox="0 0 24 24"><path d="M5 3h14v18l-2.3-1.5L14.4 21l-2.4-1.5L9.6 21l-2.3-1.5L5 21zM9 8h6M9 12h6"/></symbol>'])


plans = [plan(STATIC / "app.js", app_js), plan(STATIC / "design-system.css", nav_css), plan(STATIC / "index.html", index_html),
         plan(STATIC / "interface-icons.svg", icons)]
NEW = {"billing-desk.js": drafts / "billing-desk.js", "billing-desk.css": drafts / "billing-desk.css"}
for name in NEW:
    assert not (STATIC / name).exists(), name
JOURNEY = repo / "tests" / "browser_billing.py"
assert not JOURNEY.exists()
screens = (STATIC / "screens.js").read_text(encoding="utf-8")
assert "['reviews','workforce','account','support','commercial'].includes(view)" in screens and "billing" not in screens
if DRY:
    for path, data, eol in plans:
        print("dry |", path.name, "| eol", repr(eol), "|", len(path.read_bytes()), "->", len(data), "bytes")
    print("dry | new:", sorted(NEW), "and tests/browser_billing.py")
else:
    for path, data, _ in plans:
        path.write_bytes(data)
    for name, source in NEW.items():
        assert b"\r" not in source.read_bytes(), name
        (STATIC / name).write_bytes(source.read_bytes())
    assert b"\r" not in (drafts / "browser_billing.py").read_bytes()
    JOURNEY.write_bytes((drafts / "browser_billing.py").read_bytes())
    print("written:", sorted(p.name for p, _, _ in plans) + sorted(NEW) + ["browser_billing.py"])
