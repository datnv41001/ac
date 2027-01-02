"""Count statements and time the heaviest reads on one synthetic agency. Lab only: no model, no network, nothing leaves the computer.

  python -X utf8 tests/measure_queries.py --out <receipt.json>                         seed a new temporary SQLite file, then measure
  python -X utf8 tests/measure_queries.py --db <file> --code <checkout> --out <...>     measure another checkout on the same records
  python -X utf8 tests/measure_queries.py --compare <before.json> <after.json>         same answers? how many statements less?

The records are written through the API of the checkout in --code, so they pass every check a user passes. --db keeps the file,
which is what makes two measurements comparable. The number of statements does not depend on the computer; the time does.
An existing PostgreSQL database is measured with --url; its name has to start with amc_test. Each answer is hashed after the values that
follow the clock of the request are masked; the names of those fields are in VOLATILE."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import sys
import tempfile
import time
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
# The moment of the request itself. Everything else in an answer has to be equal.
VOLATILE = ("as_of", "as_of_inclusive", "read_at", "generated_at", "checked_at", "observed_at")


def arguments():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", help="write the receipt here")
    parser.add_argument("--code", default=str(ROOT), help="the checkout whose app is measured")
    parser.add_argument("--db", help="SQLite file to keep: seeded when it does not exist, read when it does")
    parser.add_argument("--url", help="a PostgreSQL test database instead of SQLite; its name starts with amc_test")
    parser.add_argument("--rows", type=int, default=60, help="records per list")
    parser.add_argument("--runs", type=int, default=5, help="timed runs per read, after one that is not timed")
    parser.add_argument("--compare", nargs=2, metavar=("BEFORE", "AFTER"))
    return parser.parse_args()


def compare(before, after):
    old, new = (json.loads(Path(name).read_text(encoding="utf-8")) for name in (before, after))
    different = []
    print(f"{'read':34} {'rows':>5} {'statements':>16} {'median ms':>18}  answer")
    for name, was in old["reads"].items():
        now = new["reads"][name]
        same = was["sha256"] == now["sha256"] and was["status"] == now["status"]
        different += [] if same else [name]
        print(f"{name:34} {was['rows']:>5} {was['statements']:>7} -> {now['statements']:<5} {was['ms']:>8} -> {now['ms']:<7}  {'equal' if same else 'DIFFERENT'}")
    print("records:", "the same" if old["seed"] == new["seed"] else "NOT THE SAME DATABASE")
    return 1 if different or old["seed"] != new["seed"] else 0


class Seed:
    """One agency with a customer, its contact who decides, an editor and a second approver."""

    def __init__(self, api, rows):
        from agency_fixtures import account, create, make_client_data
        from identity_fixtures import invite_member
        self.api, self.rows, self.create = api, rows, create
        self.owner, self.contact, stranger = (account(api, name) for name in ("Agency", "Contact", "Stranger"))
        self.base = "/api/tenants/" + self.owner["tenant"]
        self.data, self.other = (make_client_data(api, self.base, self.owner, label) for label in "AB")
        for actor, data in ((self.contact, self.data), (stranger, self.other)):
            invite_member(api, self.base, self.owner["headers"], actor["headers"], email=actor["email"], role="client_viewer", client_id=next(iter(data["clients"])))
        self.agency = self.owner, self.base, ((self.contact, self.data), (stranger, self.other))
        self.client = next(iter(self.data["clients"]))
        self.editor = account(api, "Editor")
        invite_member(api, self.base, self.owner["headers"], self.editor["headers"], email=self.editor["email"], role="editor")

    def send(self, method, path, actor, body=None):
        answer = self.api.request(method, self.base + path, headers=actor["headers"], json=body)
        assert answer.status_code in (200, 201), (path, answer.status_code, answer.text[:300])
        return answer.json()

    def post(self, path, actor, body=None):
        return self.send("POST", path, actor, body)

    def commercial(self):
        from test_commercial import draft
        from test_contracts import annex_body, contract_body
        from test_quotes import catalog, quote_for
        landing, form, _ = catalog(self.api, self.base, self.owner)
        for n in range(self.rows):
            sow = self.post("/commercial/sows", self.editor, draft(client_id=self.client, title=f"Phạm vi {n}"))
            now = sow["revisions"][0]
            if n % 2:
                sow = self.post(f"/commercial/sows/{sow['id']}/revisions", self.editor, {
                    "base_revision": 1, "scope": now["scope"] + f" {n}", "price_amount": "9000000", "currency": "VND", "reason": "Khách thêm hạng mục"})
                now = sow["revisions"][-1]
            if n % 3:
                self.post(f"/commercial/sows/{sow['id']}/signoffs", self.contact, {"revision": now["revision"], "digest": now["digest"]})
                contract = self.post("/commercial/contracts", self.editor, contract_body(sow["id"], title=f"Hợp đồng {n}"))
                sent = self.post(f"/commercial/contracts/{contract['id']}/send", self.editor)
                if n % 3 == 1:
                    self.post(f"/commercial/contracts/{contract['id']}/sign", self.contact, {"digest": sent["digest"]})
                    for _ in range(2):
                        self.post(f"/commercial/contracts/{contract['id']}/annexes", self.editor, annex_body(title=f"Phụ lục {n}"))
            quote = self.post("/commercial/quotes", self.editor, quote_for(self.client, landing, form, title=f"Báo giá {n}"))
            if n % 2:
                quote = self.post(f"/commercial/quotes/{quote['id']}/send", self.editor)
                order = self.post(f"/commercial/quotes/{quote['id']}/orders", self.contact, {"digest": quote["digest"]})
                if n % 4 == 1:
                    self.post(f"/commercial/orders/{order['id']}/statement", self.editor)

    def support(self):
        from test_support_desk import report
        from test_support_flags import flag_body
        from test_support_ops import reply_body, ticket_body
        for n in range(self.rows):
            incident = self.post("/support/incidents", self.contact, report(title=f"Sự cố {n}"))
            if n % 2:
                self.post(f"/support/incidents/{incident['id']}/owner", self.owner, {"owner_id": self.editor["id"]})
                self.post(f"/support/incidents/{incident['id']}/acknowledge", self.editor)
                self.post(f"/support/incidents/{incident['id']}/conditions", self.editor, {"requirement": "Trang hiển thị giá mới"})
            ticket = self.post("/support/tickets", self.contact, ticket_body(title=f"Yêu cầu {n}"))
            for _ in range(n % 3):
                self.post(f"/support/tickets/{ticket['id']}/replies", self.editor, reply_body())
            flag = self.post("/support/feature-flags", self.owner, flag_body())
            if n % 2:
                self.send("PUT", f"/support/feature-flags/{flag['id']}", self.owner, {
                    "description": flag["description"], "enabled": True, "reason": "Turn on for the lab", "expected_version": flag["version"]})

    def influence(self):
        for n in range(self.rows // 2):
            brief = self.post("/influence/briefs", self.editor, {"client_id": self.client, "title": f"Chiến dịch {n}", "request_key": uuid4().hex})
            for kind in ("claim", "image", "statement"):
                view = self.post(f"/influence/briefs/{brief['id']}/items", self.editor, {"kind": kind, "content": f"Nội dung {kind} {n}"})
                item = next(row for row in view["items"] if row["kind"] == kind)
                if n % 2:
                    self.post(f"/influence/briefs/{brief['id']}/items/{item['id']}/approvals", self.contact, {"revision": 1, "digest": item["revisions"][0]["digest"]})

    def billing(self, patch):
        """A subscription of many periods: each period has its invoice, half of them paid with two payments and one refund request."""
        from app import billing, billing_invoicing, billing_payments
        from test_billing import Clock
        held = Clock()
        for module in (billing, billing_invoicing, billing_payments):
            patch.setattr(module, "clock", held)
        root = "/billing"
        self.post(root + "/subscription", self.owner, {"plan_code": "sandbox-starter"})
        for _ in range(self.rows // 2):
            self.post(root + "/grants", self.owner, {"request_key": uuid4().hex, "work": "Một lượt chạy"})  # granting work closes the past period
            held.forward(31)
        invoices = self.api.get(self.base + root + "/invoices", headers=self.owner["headers"]).json()
        for n, invoice in enumerate(invoices):
            if n % 2:
                self.post(f"{root}/invoices/{invoice['id']}/issue", self.owner, {"expected_version": invoice["version"]})
                for _ in range(2):
                    paid = self.post(f"{root}/invoices/{invoice['id']}/payments", self.owner, {
                        "amount_minor": 1000, "simulated_outcome": "succeeded", "request_key": uuid4().hex})["payment"]
                self.post(f"{root}/payments/{paid['id']}/refunds", self.owner, {"amount_minor": 500, "reason": "Trả nhầm", "request_key": uuid4().hex})

    def leads(self, patch):
        from test_lead_desk import TILES, Desk
        desk = Desk.__new__(Desk)
        desk.api, desk.story, desk.owner, desk.editor, desk.contact = self.api, TILES, self.owner, self.editor, self.contact
        desk.tenant, desk.client, desk.brand = self.base, self.client, sorted(self.data["brands"])[0]
        desk.base = f"{self.base}/clients/{self.client}/leads"
        for n in range(self.rows):
            answer = desk.form(0, name=f"Khách {n}", phone=f"09{n:08d}", email=f"khach{n}@example.com")
            assert answer.status_code in (200, 201), answer.text[:300]
        for n, lead in enumerate(desk.leads()):
            if n % 2:
                sow = desk.sow(title=f"Phạm vi khách {n}")
                assert desk.sign(sow).status_code == 201
                answer = desk.act(lead, "scope", {"sow_id": sow["id"]})
                assert answer.status_code in (200, 201), answer.text[:300]

    def documents(self):
        """Shared documents of both customers, a third of them answered by the customer."""
        from datetime import datetime, timedelta, timezone
        campaigns = sorted(self.data["campaigns"])
        self.send("PUT", f"/members/{self.contact['id']}/review-rights", self.owner, {"can_comment": True, "can_decide": True})
        for n in range(self.rows):
            doc = self.post("/deliverables", self.editor, {"campaign_id": campaigns[n % 2], "title": f"Bản {n}", "content": {"client_preview": f"Nội dung giả lập {n}"}})
            path = f"/deliverables/{doc['id']}"
            self.post(path + "/submit", self.editor)
            report = self.send("GET", path, self.owner)["qa_evidence"]
            self.post(path + "/review", self.owner, {"decision": "approved", "expected_content_digest": report["content_digest"], "expected_qa_revision": report["qa_revision"]})
            shared = self.post(path + "/share", self.owner, {"expires_at": (datetime.now(timezone.utc) + timedelta(days=5 + n % 7)).isoformat()})
            if n % 3 == 0:
                self.post(f"/reviews/{shared['id']}/events", self.contact, {
                    "kind": "changes_requested", "note": "Sửa lại câu mở đầu.", "digest": shared["digest"], "request_key": uuid4().hex})

    def campaign(self, patch):
        """One campaign with an approved plan and a journal of requests, orders and actions, in a brand with a catalog."""
        from campaign_planner_fixtures import CASES
        from test_owner_overview import Walk, ago
        walk = Walk(self.api, self.agency, CASES[0], patch)
        walk.plan()
        walk.send("approve_spend_lock", walk.approver, expected_digest=walk.lock(10000)["digest"])
        for n in range(self.rows):
            walk.request(f"rfq-{n}", ago(minutes=self.rows - n))
            if n % 3 == 0:
                walk.serve(f"rfq-{n}", ago(seconds=self.rows - n), 400_000 + n)
        for n in range(6):
            walk.schedule(f"action-{n}", 100)
            walk.run(f"action-{n}")
        for n in range(self.rows // 2):
            self.create(self.api, self.base + "/campaigns", self.owner, {"brand_id": walk.brand, "name": f"Đợt {n}", "brief": "Tóm tắt giả lập", "objective": "Mục tiêu giả lập"})
        from knowledge_fixtures import revision
        knowledge = f"{self.base}/clients/{self.client}/brands/{walk.brand}/knowledge"
        for n in range(self.rows // 2):
            revision(self.api, self.owner, knowledge, f"item-{n}", "product", {"name": f"Mặt hàng {n}", "sku": f"SKU-{n}"})
        for n in range(self.rows // 2):
            self.post(f"/clients/{self.client}/company-objectives", self.owner, {"key": uuid4().hex, "name": f"Mục tiêu {n}", "owner": "Sales", "expected_revision": 0})
        return {"campaign": walk.cid, "brand": walk.brand, "plan": walk.approved["id"]}


def seed(api, rows):
    import pytest
    patch = pytest.MonkeyPatch()
    try:
        made = Seed(api, rows)
        made.commercial()
        made.support()
        made.influence()
        made.documents()
        made.leads(patch)
        found = made.campaign(patch)
        made.billing(patch)
    finally:
        patch.undo()
    people = {name: {k: getattr(made, name)[k] for k in ("email", "password")} for name in ("owner", "editor", "contact")}
    return {"tenant": made.owner["tenant"], "client": made.client, "people": people, "rows": rows, **found}


def reads(known):
    """(name, who, path): the lists and the computed screens a person opens."""
    brand = f"/clients/{known['client']}/brands/{known['brand']}"
    campaign = f"/campaigns/{known['campaign']}"
    return [
        ("owner overview", "owner", "/owner-overview"), ("campaigns", "owner", "/campaigns"), ("documents", "owner", "/deliverables"),
        ("handoffs", "owner", "/handoffs"), ("reviews", "contact", "/reviews?limit=100"), ("change points", "editor", "/change-points"),
        ("revision rounds", "owner", "/revision-rounds"), ("translation queue", "owner", "/translation-queue"), ("workforce briefs", "owner", "/workforce/briefs"), ("workforce runs", "owner", "/workforce/runs"), ("model waits", "owner", "/model-waits"),
        ("lead desk", "owner", f"/clients/{known['client']}/leads?limit=100"),
        ("sandbox", "owner", campaign + "/sandbox"), ("planner", "owner", campaign + "/engine/planner"),
        ("plan tasks", "owner", f"{campaign}/engine/plans/{known['plan']}/tasks"), ("campaign revops", "owner", campaign + "/revops"),
        ("service costs", "owner", campaign + "/revops/service-costs"), ("revops forecast", "owner", campaign + "/revops/forecast"),
        ("period report", "owner", campaign + "/period-report?from_month={month}&to_month={month}"),
        ("business desk access", "owner", campaign + "/business-desk/access"), ("business desk grants", "owner", campaign + "/business-desk/grants"),
        ("ad accounts", "owner", campaign + "/ad-accounts"), ("weekly handovers", "owner", campaign + "/weekly-handovers"),
        ("business workspace", "owner", brand + "/business-workspace"), ("knowledge revisions", "owner", brand + "/knowledge/revisions?kind=product&limit=100"),
        ("knowledge watch", "owner", brand + "/knowledge-watch"), ("claim desk", "owner", brand + "/knowledge/claim-desk"),
        ("catalog items", "owner", brand + "/catalog/items?kind=product&limit=50"), ("customer profiles", "owner", brand + "/icp"),
        ("objectives", "owner", f"/clients/{known['client']}/company-objectives?limit=50"), ("service finance", "owner", f"/clients/{known['client']}/service-finance"),
        ("statements of work", "editor", "/commercial/sows"), ("statements of work, customer", "contact", "/commercial/sows"),
        ("quotes", "editor", "/commercial/quotes"), ("quotes, customer", "contact", "/commercial/quotes"),
        ("contracts", "editor", "/commercial/contracts"), ("contracts, customer", "contact", "/commercial/contracts"),
        ("influence briefs", "editor", "/influence/briefs"), ("influence briefs, customer", "contact", "/influence/briefs"),
        ("incidents", "editor", "/support/incidents"), ("incidents, customer", "contact", "/support/incidents"),
        ("tickets", "editor", "/support/tickets"), ("tickets, customer", "contact", "/support/tickets"), ("feature flags", "owner", "/support/feature-flags"),
        ("invoices", "owner", "/billing/invoices"), ("payments", "owner", "/billing/payments"), ("payment retries", "owner", "/billing/dunning"),
        ("credits", "owner", "/billing/credits"), ("callbacks", "owner", "/billing/callbacks"), ("audit", "owner", "/audit"),
    ]


def rows_of(body):
    """The longest list of the answer, one level down at most."""
    return max((len(v) for v in (body.values() if isinstance(body, dict) else [body]) if isinstance(v, list)), default=1)


def steady(value):
    if isinstance(value, dict):
        return {k: "<moment of the request>" if k in VOLATILE and isinstance(v, str) else steady(v) for k, v in value.items()}
    return [steady(v) for v in value] if isinstance(value, list) else value


def measure(api, engine, known, runs, month):
    from sqlalchemy import event
    tokens = {}
    for name, person in known["people"].items():
        login = api.post("/api/auth/login", json=person)
        assert login.status_code == 200, login.text
        tokens[name] = {"Authorization": "Bearer " + login.json()["access_token"]}
    seen = []

    def count(_conn, _cursor, sql, *_):
        seen.append(re.sub(r"\s+", " ", sql)[:400])
    result = {}
    for name, who, path in reads(known):
        url = f"/api/tenants/{known['tenant']}{path}".replace("{month}", month)
        api.get(url, headers=tokens[who])  # the first read may open a draft or fill a cache
        seen.clear()
        event.listen(engine, "before_cursor_execute", count)
        try:
            answer = api.get(url, headers=tokens[who])
        finally:
            event.remove(engine, "before_cursor_execute", count)
        statements, times = list(seen), []
        for _ in range(runs):
            start = time.perf_counter()
            api.get(url, headers=tokens[who])
            times.append((time.perf_counter() - start) * 1000)
        body = answer.json()
        text = json.dumps(steady(body), ensure_ascii=False, separators=(",", ":"))
        repeated = {}
        for sql in statements:
            repeated[sql] = repeated.get(sql, 0) + 1
        top = max(repeated.items(), key=lambda kv: kv[1], default=("", 0))
        result[name] = {"status": answer.status_code, "rows": rows_of(body), "bytes": len(answer.content), "statements": len(statements),
                        "distinct": len(repeated), "most_repeated": {"times": top[1], "sql": top[0]}, "ms": round(statistics.median(times), 1),
                        "sha256": hashlib.sha256(text.encode()).hexdigest()}
    return result


def main():
    args = arguments()
    if args.compare:
        return compare(*args.compare)
    code = Path(args.code).resolve()
    # The checkout under measure provides the app; this checkout provides the seeding helpers.
    sys.path[:0] = [str(code), str(ROOT / "tests")]
    work = Path(tempfile.mkdtemp(prefix="amc-measure-"))
    try:
        file = Path(args.db).resolve() if args.db else work / "measure.db"
        fresh, sidecar = args.url is not None or not file.exists(), file.with_suffix(".seed.json")
        if args.url and not args.url.rsplit("/", 1)[-1].startswith("amc_test"):
            raise SystemExit("Only a database whose name starts with amc_test may be measured")
        os.environ.update(DATABASE_URL=args.url or "sqlite:///" + file.as_posix(), APP_ENV="local", AMC_DEV_MAILBOX_DIR=str(work / "mail"))
        os.environ.setdefault("JWT_SECRET", uuid4().hex + uuid4().hex)
        os.chdir(work)  # no .env of a checkout is read
        from datetime import datetime, timedelta, timezone
        from fastapi.testclient import TestClient
        from app.database import engine
        from app.main import app
        assert Path(sys.modules["app.main"].__file__).resolve().is_relative_to(code)
        with TestClient(app) as api:
            start = time.perf_counter()
            known = seed(api, args.rows) if fresh else json.loads(sidecar.read_text(encoding="utf-8"))
            if fresh and args.db:
                sidecar.write_text(json.dumps(known, ensure_ascii=False), encoding="utf-8")
            seeded = time.perf_counter() - start
            month = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m")
            found = measure(api, engine, known, args.runs, month)
        receipt = {"seed": hashlib.sha256(known["tenant"].encode()).hexdigest()[:16], "rows": known["rows"], "runs": args.runs, "database": engine.dialect.name,
                   "python": sys.version.split()[0], "seed_seconds": round(seeded, 1), "reads": found}
        engine.dispose()
    finally:
        os.chdir(ROOT)
        shutil.rmtree(work, ignore_errors=True)
    if args.out:
        Path(args.out).write_text(json.dumps(receipt, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    for name, row in sorted(found.items(), key=lambda kv: -kv[1]["statements"]):
        print(f"{name:34} {row['status']} rows {row['rows']:>4} statements {row['statements']:>5} (repeated {row['most_repeated']['times']:>4}) {row['ms']:>8} ms {row['bytes']:>8} bytes")
    print("seed seconds", receipt["seed_seconds"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
