"""One core journey walked by four invented companies of four trades (`trade_fixtures`), through the API their people would call.

Goal in plain words → questions answered → quarter strategy → campaign plan → copy → approval → the customer decides → the request reaches
Sales (or the clinic's desk, or the shop's order file) → the result is read. Each step asserts the words and units of that trade, so an
assumption that belongs to one trade (boxes, delivery dates, whole numbers up to 100) fails here for another.
"""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from agency_fixtures import account, create
from app import c3_assets
from campaign_planner_fixtures import prepare_inputs
from identity_fixtures import invite_member
from knowledge_fixtures import accepted
from test_claim_desk import reader
from test_discovery_brief import ahead
from test_figure_snapshots import bring, day, week
from test_quarter_strategy import END, QUARTER
from trade_fixtures import CLINIC, FASHION, FOOD, SOFTWARE, TRADES

# A course is bought by the seat and asked for by a quote, like software, but it happens on a day at a place.
# The unit says "person", which a software seat also is, so the form uses words true of both.
COURSE = SOFTWARE | {"id": "course", "product": "Khóa xếp ca cho quản lý", "sku": "NC-KHOA", "unit": "participant", "moq": "1", "cta": "Gửi yêu cầu báo giá theo người."}
# A pump is serviced by the machine; another company could sell machines by the same unit.
PUMPS = FOOD | {"id": "pumps", "product": "Gói bảo trì máy bơm", "sku": "BT-BOM", "unit": "machine", "moq": "1", "cta": "Gửi yêu cầu báo giá theo máy."}
WORK_DONE = "Yêu cầu báo giá và ghi số lượng, nơi thực hiện, thời điểm thực hiện."
UNIT_WORDS = {"visit": "lượt", "piece": "chiếc", "subscription_month": "tháng thuê bao", "kg": "kg"}
# Words of other trades that must not reach a text about this one.
FOREIGN = {"clinic": ("hộp", "giao hàng", "cần hàng", "quy cách"), "fashion": ("hộp", "báo giá", "cần hàng"),
           "software": ("hộp", "giao hàng", "cần hàng", "nhận hàng"), "food": ("hộp", "tháng thuê bao", "khảo sát")}


def now():
    return datetime.now(timezone.utc).isoformat()


class Company:
    """An agency, one customer company of a trade with its brand and campaign, and the people who do the work."""

    def __init__(self, api, trade):
        self.api, self.trade = api, trade
        self.owner, self.contact = account(api, "Agency"), account(api, "Contact")
        self.base = "/api/tenants/" + self.owner["tenant"]
        self.client = create(api, self.base + "/clients", self.owner, {"name": trade["company"], "sector": trade["sector"]})["id"]
        self.brand = create(api, self.base + "/brands", self.owner, {"client_id": self.client, "name": trade["brand"]})["id"]
        self.campaign = create(api, self.base + "/campaigns", self.owner, {
            "brand_id": self.brand, "name": trade["objective"], "brief": trade["discovery"]["problem"], "objective": trade["objective"]})["id"]
        invite_member(api, self.base, self.owner["headers"], self.contact["headers"], email=self.contact["email"], role="client_viewer", client_id=self.client)
        self.root = self.base + "/campaigns/" + self.campaign
        self.writer, self.approver = reader(api, self.owner, "editor"), reader(api, self.owner, "admin")

    def post(self, actor, path, code=None, **body):
        answer = self.api.post(path, headers=actor["headers"], json=body)
        assert answer.status_code in ((code,) if code else (200, 201)), (path, answer.status_code, answer.text[:500])
        return answer.json()

    def get(self, actor, path):
        return accepted(self.api.get(path, headers=actor["headers"]))

    def strategy(self):
        t, path = self.trade, f"{self.base}/clients/{self.client}/brands/{self.brand}/quarter-strategies"
        draft = self.post(self.writer, path, key=uuid4().hex, expected_revision=0, quarter=QUARTER, goal=t["objective"],
                          chosen={"name": "Nói rõ điều kiện trước khi khách hỏi", "reason": t["discovery"]["problem"]},
                          rejected=[{"name": "Giảm giá đồng loạt", "why_not": "Không gỡ được lo ngại của khách."}],
                          budget={k: {"amount_vnd": n, "buys": b} for k, n, b in (("low", 0, "Bài tự đăng"), ("base", 3_000_000, "Một nhóm quảng cáo"),
                                                                                  ("high", 6_000_000, "Hai nhóm quảng cáo"))},
                          primary_kpi={"name": t["kpi"], "unit": t["kpi_unit"], "formula": "Đếm theo mã, mỗi mã một lần", "baseline": t["kpi_baseline"],
                                       "baseline_source": t["discovery"]["proof"], "target": t["kpi_target"], "due": END.isoformat()})
        terms = {"key": uuid4().hex, "expected_revision": 1, "expected_digest": draft["digest"]}
        assert self.api.post(f"{path}/{draft['id']}/approval", headers=self.writer["headers"], json=terms).status_code in (403, 404)
        self.post(self.approver, f"{path}/{draft['id']}/approval", **terms)
        return {"id": draft["id"], "digest": draft["digest"]}

    def propose(self, code=None, **more):
        from sales_order_fixtures import quote_facts
        facts = quote_facts(self.trade) if self.trade["buyer_action"] == "rfq" else None
        snaps, _ = prepare_inputs(self.api, self.owner, self.contact, self.client, self.brand, self.campaign, self.trade,
                                  workflows=(c3_assets.LANDING,), fact_list=facts)
        return self.post(self.owner, self.root + "/engine/plans", code, key=uuid4().hex, expected_revision=0, manifest_ids=[s["id"] for s in snaps],
                         duration_days=14, budget_vnd=300_000, **more)

    def sign(self, plan, code=None):
        return self.post(self.approver, f"{self.root}/engine/plans/{plan['id']}/approve", code, key=uuid4().hex, expected_digest=plan["digest"])

    def pack(self, plan):
        return self.get(self.owner, f"{self.root}/engine/plans/{plan['id']}/content-pack")

    def send(self, plan, kind, code=None, actor=None, **fields):
        return self.post(actor or self.owner, self.root + "/sandbox/commands", code, kind=kind, request_id=uuid4().hex, plan_id=plan["id"], **{"occurred_at": now()} | fields)


def answer_the_questions(company):
    """Missing data first: the sheet is returned with the missing fact by name, and no plan is approved until somebody confirms it."""
    path, known = company.root + "/discovery", company.trade["discovery"]
    returned = company.post(company.writer, path, key=uuid4().hex, expected_revision=0, answers={k: known[k] for k in ("problem", "user")})
    assert (returned["state"], [m["fact"] for m in returned["missing"]]) == ("returned", ["usage_date", "proof"])
    ready = company.post(company.writer, path, key=uuid4().hex, expected_revision=1, answers=known | {"usage_date": ahead(40)})
    assert ready["state"] == "ready"
    return lambda: company.post(company.approver, path + "/decision", key=uuid4().hex, expected_revision=2, expected_digest=ready["digest"], decision="confirm")


def the_customer_decides(company, pack):
    """The copy becomes one document: written by one person, approved by another, read and decided by the customer's contact only."""
    api, site = company.api, pack["website"]
    text = "\n\n".join(site[k] for k in ("body", "commercial_terms", "cta"))
    made = create(api, company.base + "/deliverables", company.writer, {"campaign_id": company.campaign, "title": site["headline"], "content": {"client_preview": text}})
    path = company.base + "/deliverables/" + made["id"]
    assert company.api.get(path, headers=company.contact["headers"]).status_code == 404
    evidence = company.post(company.writer, path + "/submit")["qa_evidence"]
    decision = {"decision": "approved", "note": "Đã đối chiếu", "expected_qa_revision": evidence["qa_revision"], "expected_content_digest": evidence["content_digest"]}
    assert api.post(path + "/review", headers=company.writer["headers"], json=decision).status_code in (403, 404)
    company.post(company.approver, path + "/review", **decision)
    shared = company.post(company.owner, path + "/share", expires_at=(datetime.now(timezone.utc) + timedelta(days=5)).isoformat())
    accepted(api.put(f"{company.base}/members/{company.contact['id']}/review-rights", headers=company.owner["headers"], json={"can_comment": True, "can_decide": True}))
    url = company.base + "/reviews/" + shared["id"]
    assert company.get(company.contact, url)["preview"] == text
    done = company.post(company.contact, url + "/events", digest=shared["digest"], kind="approved", note="", request_key=uuid4().hex)
    assert done["status"] == "approved"
    return url


def a_request_becomes_money(company, plan):
    t, name = company.trade, "first-request"
    ask = {"rfq_id": name, "product_id": plan["product_id"], "unit": t["unit"], "quantity": t["quantity"], "location": t["region"],
           "required_date": ahead(20), "contact_purpose": "quote_request", "details": t["details"]}
    company.send(plan, "rfq", 409, **ask | {"unit": "box"})
    company.send(plan, "rfq", **ask)
    seller = company.approver
    from sales_order_fixtures import ApprovedOrders
    company.send(plan, "sales", actor=seller, rfq_id=name, expected_revision=1, step="assign", assignee_id=seller["id"])
    company.send(plan, "sales", actor=seller, rfq_id=name, expected_revision=2, step="accept", reason="Đủ thông tin để báo giá")
    ApprovedOrders(company.api, company.root, company.owner, plan, seller=seller).win(name, t["money"], now())
    company.send(plan, "sales", actor=seller, rfq_id=name, expected_revision=6, step="confirm", amount_vnd=t["money"])
    view = company.get(company.owner, company.root + "/sandbox")
    assert (view["report"]["rfqs"], view["report"]["confirmed_revenue_vnd"]) == (1, t["money"])


def a_visit_is_confirmed_and_done(company, plan):
    at = now()  # one moment for the request and the visit: a visit earlier than its request is refused
    company.send(plan, "appointment", contract="service-appointment/1", appointment_id="first-visit", occurred_at=at, requested_for=at, service_scope=company.trade["product"],
                 contact_purpose="appointment_request", product_id=plan["product_id"], unit="visit", quantity="1", location=company.trade["region"])
    at = now()
    for revision, (step, extra) in enumerate((("confirm", {"occurred_at": at, "confirmed_for": at}), ("assign", {"assignee_id": company.approver["id"]}),
                                              ("complete", {"feedback": "Đã khám và hẹn tái khám"})), start=1):
        if step == "complete":  # the work is confirmed by the person who did it, not by whoever gave it out
            company.send(plan, "appointment_decision", 409, appointment_id="first-visit", expected_revision=revision, step=step, **extra)
        company.send(plan, "appointment_decision", actor=company.approver, appointment_id="first-visit", expected_revision=revision, step=step, **extra)
    visit, = company.get(company.owner, company.root + "/sandbox")["appointments"]
    assert (visit["state"], visit["assignee_id"]) == ("completed", company.approver["id"])


def orders_are_read_from_the_shop_file(company, plan):
    """AMC records no order for a plan whose buyers pay at once; the shop's own file is the only source of that number."""
    company.send(plan, "rfq", 409, rfq_id="no-quote", product_id=plan["product_id"], unit="piece", quantity="2", contact_purpose="quote_request")
    path = f"{company.base}/clients/{company.client}/brands/{company.brand}/knowledge"
    text = f"Ngày,Chiến dịch,Lượt nhấp,Chuyển đổi,Doanh thu\n{day(8).isoformat()},Áo lanh,90,3,1260000\n{day(7).isoformat()},Áo lanh,70,2,840000\n"
    accepted(bring(company.api, company.writer, path, text))
    totals = week(company.api, company.writer, path)["entries"][0]["totals"]
    assert (totals["clicks"], totals["revenue"]) == (160, 2_100_000)


RESULT = {"rfq": a_request_becomes_money, "appointment": a_visit_is_confirmed_and_done, "purchase": orders_are_read_from_the_shop_file}


@pytest.mark.parametrize("trade", TRADES, ids=lambda t: t["id"])
def test_a_company_of_any_trade_goes_from_its_goal_to_a_result_in_its_own_words(api, trade):
    company = Company(api, trade)
    confirm = answer_the_questions(company)
    plan = company.propose(quarter_strategy=company.strategy())
    assert (plan["selling_unit"], plan["channels"], plan["locale"]) == (trade["unit"], [trade["channel"]], "vi-VN")
    company.sign(plan, 409)  # the answers wait for a confirmation
    confirm()
    company.sign(plan)
    pack = company.pack(plan)
    texts = [post["copy"] for post in pack["social"]] + ["\n".join(pack["website"].values()), pack["organic_search"]["answer"]] + pack["advertising"]["descriptions"]
    made = company.get(company.owner, f"{company.root}/engine/plans/{plan['id']}/production")["assets"]
    texts += [a["body"] for a in made if a["kind"] in ("social", "ad")]
    for word in FOREIGN[trade["id"]]:
        assert not [text for text in texts if word in text.casefold()], word
    assert UNIT_WORDS[trade["unit"]] in pack["website"]["commercial_terms"] and trade["qualifier"] in pack["website"]["commercial_terms"]
    assert trade["product"] in pack["website"]["headline"] and not pack["advertising"]["format_issues"]
    url = the_customer_decides(company, pack)
    RESULT[trade["buyer_action"]](company, plan)
    # the next company of the same agency, and another agency, reach none of it
    stranger, other = account(api, "Stranger"), account(api, "OtherContact")
    elsewhere = create(api, company.base + "/clients", company.owner, {"name": "Khách khác", "sector": ""})["id"]
    invite_member(api, company.base, company.owner["headers"], other["headers"], email=other["email"], role="client_viewer", client_id=elsewhere)
    for actor in (stranger, other):
        for path in (url, company.root + "/sandbox", company.root + "/discovery", company.root + "/engine/planner"):
            assert api.get(path, headers=actor["headers"]).status_code in (403, 404), path


@pytest.mark.parametrize("trade,asked", [
    (SOFTWARE, ["số lượng", "nơi sử dụng", "thời điểm bắt đầu sử dụng"]), (FOOD, ["số lượng", "địa bàn", "thời điểm cần hàng"]),
    (COURSE, ["số lượng", "nơi nhận hoặc thực hiện", "ngày cần"]), (PUMPS, ["số lượng", "nơi nhận hoặc thực hiện", "ngày cần"]),
    (PUMPS | {"cta": WORK_DONE}, ["số lượng", "nơi thực hiện", "thời điểm thực hiện"]), (CLINIC, ["số lượng", "địa điểm", "khung giờ mong muốn"])], ids=["software", "food", "course", "pumps", "pumps-brief", "clinic"])
def test_the_request_form_asks_in_the_words_of_what_is_sold(api, trade, asked):
    plan = Company(api, trade).propose()
    assert [f["label"] for f in plan["intake_contract"]["fields"]] == asked


def test_a_brief_that_names_the_start_date_of_a_subscription_gets_that_question(api):
    cta = "Yêu cầu báo giá và ghi số lượng, nơi sử dụng, thời điểm bắt đầu sử dụng."
    contract = Company(api, SOFTWARE | {"cta": cta}).propose()["intake_contract"]
    assert (contract["selection"], [f["id"] for f in contract["fields"]]) == ("brief", ["quantity", "destination", "need_date"])


def test_a_brief_about_work_is_refused_for_goods(api):
    assert "unsupported intake field" in Company(api, FOOD | {"cta": WORK_DONE}).propose(409)["detail"]


def test_copy_without_a_form_keeps_the_words_of_the_brief(api):
    course = Company(api, COURSE | {"buyer_action": "registration", "cta": "Đăng ký và ghi nơi thực hiện."})
    plan = course.propose()
    assert not plan.get("intake_contract")
    course.sign(plan)
    pack = course.pack(plan)
    assert "Gửi kèm nơi thực hiện." in str(pack) and pack["buyer_fields"] == ["destination"]


@pytest.mark.parametrize("moq,largest", [("1", 100), ("20", 2000), ("250", 25000), ("20000000", 999_999_999)])
def test_the_form_lets_a_buyer_reach_the_smallest_order(api, moq, largest):
    contract = Company(api, FOOD | {"moq": moq}).propose()["intake_contract"]
    assert contract["qualification"]["minimum_order_quantities"] == [moq]
    assert next(f for f in contract["fields"] if f["id"] == "quantity")["maximum"] == largest


def test_a_shop_that_sells_at_once_is_not_told_to_send_a_request(api):
    company = Company(api, FASHION)
    plan = company.propose()
    company.sign(plan)
    pack = company.pack(plan)
    assert "gửi yêu cầu" not in str([pack["social"], pack["website"]]).casefold()
    social = next(a for a in company.get(company.owner, f"{company.root}/engine/plans/{plan['id']}/production")["assets"] if a["kind"] == "social")
    assert "Mua hàng để trao đổi" not in social["body"]
