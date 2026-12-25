"""Vietnamese search through the real routes: accents, case, typing form, literal wildcards and scope."""

import unicodedata
from uuid import uuid4

import pytest

from agency_fixtures import account, create
from identity_fixtures import invite_member
from knowledge_fixtures import accepted
from test_business_workspace import workspace

RAIN = ["Áo Mưa Trẻ Em", "Ủng cao su"]
LAMPS = ["đèn bàn học", "Đen tuyền 40W", "Quạt trần"]
MEALS = ["Phở bò tái", "Phổ tai khô", "Bún chả"]


def nfd(value):
    return unicodedata.normalize("NFD", value)


# route, stored texts of one scope, query, texts that must come back exactly as they were typed
CASES = [
    # No accents typed: accented and unaccented text are both found.
    ("catalog", RAIN, "ao mua", RAIN[:1]),
    ("catalog", RAIN, "AO MUA", RAIN[:1]),
    ("catalog", ["Mua sắm trọn gói", "Áo mưa", "Kho lạnh"], "mua", ["Mua sắm trọn gói", "Áo mưa"]),
    ("catalog", RAIN, "ung", RAIN[1:]),
    ("brief", RAIN, "ao mua tre em", RAIN[:1]),
    ("brief", ["Gói khám răng", "Goi kham mat"], "goi kham", ["Gói khám răng", "Goi kham mat"]),
    ("objectives", ["Tăng lượt đặt bàn", "Giảm hủy đơn"], "dat ban", ["Tăng lượt đặt bàn"]),
    ("objectives", ["Tăng lượt đặt bàn", "Giảm hủy đơn"], "don", ["Giảm hủy đơn"]),
    ("support", ["Đổi mật khẩu", "Xuất hoá đơn"], "doi mat khau", ["Đổi mật khẩu"]),
    # Upper case with accents, which neither SQLite nor a C locale folds.
    ("catalog", LAMPS, "ĐÈN", ["đèn bàn học"]),
    ("catalog", RAIN, "áo mưa", RAIN[:1]),
    ("brief", LAMPS, "ĐÈN BÀN", ["đèn bàn học"]),
    ("objectives", ["mở rộng thị trường"], "MỞ RỘNG", ["mở rộng thị trường"]),
    ("support", ["Hướng dẫn đăng nhập"], "HƯỚNG DẪN", ["Hướng dẫn đăng nhập"]),
    # The letter đ alone is an accent too.
    ("catalog", LAMPS, "đen", ["Đen tuyền 40W"]),
    ("catalog", LAMPS, "den", ["đèn bàn học", "Đen tuyền 40W"]),
    # Decomposed input and decomposed stored text.
    ("catalog", RAIN, nfd("áo mưa"), RAIN[:1]),
    ("catalog", [nfd("Gạch lát nền"), "Keo"], "gạch lát", [nfd("Gạch lát nền")]),
    ("brief", LAMPS, nfd("Đèn"), ["đèn bàn học"]),
    ("objectives", [nfd("Tăng doanh thu")], "tang doanh", [nfd("Tăng doanh thu")]),
    ("support", ["Đổi mật khẩu"], nfd("mật khẩu"), ["Đổi mật khẩu"]),
    # The same accents win; the plain form is used only when nothing has them.
    ("catalog", ["Dịch vụ mua hộ", "Áo mưa"], "mưa", ["Áo mưa"]),
    ("catalog", ["Dịch vụ mua hộ", "Kho lạnh"], "mưa", ["Dịch vụ mua hộ"]),
    ("catalog", MEALS, "phở", ["Phở bò tái"]),
    ("brief", ["Tô sứ", "Tố chất"], "tô", ["Tô sứ"]),
    ("objectives", ["Mua lại", "Quảng bá mùa mưa"], "MƯA", ["Quảng bá mùa mưa"]),
    ("support", ["Mua thêm tài khoản", "Mưa lớn làm mất mạng"], "mưa", ["Mưa lớn làm mất mạng"]),
    ("catalog", ["Tinh dầu hoà bình"], "hòa bình", ["Tinh dầu hoà bình"]),
    ("support", ["Xuất hoá đơn"], "hóa đơn", ["Xuất hoá đơn"]),
    # SKU and spacing.
    ("catalog", [("Tủ thuốc", "MED.01-A"), ("Băng gạc", "MED.02")], "med.01", ["Tủ thuốc"]),
    ("catalog", [("Tủ thuốc", "MED.01-A"), ("Băng gạc", "MED.02")], "MED", ["Tủ thuốc", "Băng gạc"]),
    ("catalog", ["Ghế  xoay\u00a0lưới"], " ghe   xoay luoi ", ["Ghế  xoay\u00a0lưới"]),
    # Wildcards and the escape character are ordinary characters.
    ("catalog", ["Giảm 50% học phí", "Khóa 50 buổi"], "50%", ["Giảm 50% học phí"]),
    ("catalog", ["Bản_in A4", "Bản in A4"], "ban_in", ["Bản_in A4"]),
    ("brief", ["Cà phê 100%", "Cà phê sữa"], "%", ["Cà phê 100%"]),
    ("objectives", ["Đạt 10% thị phần", "Đạt 100 đơn"], "đạt 10%", ["Đạt 10% thị phần"]),
    ("support", ["Hoàn 100% phí", "Hoàn 100 nghìn"], "100%", ["Hoàn 100% phí"]),
    ("support", ["Tệp bao_cao", "Tệp báo cáo"], "o_c", ["Tệp bao_cao"]),
    ("support", ["Ổ đĩa C:\\amc", "Ổ đĩa mạng"], "c:\\", ["Ổ đĩa C:\\amc"]),
    # Nothing to find.
    ("catalog", RAIN, "xe đạp", []),
    ("brief", RAIN, "xe dap", []),
    ("objectives", ["Tăng lượt đặt bàn"], "\u0301", []),
    ("support", ["Đổi mật khẩu"], "hoa don", []),
]


class Area:
    """One brand with the four searches; `put` and `find` go through the public routes."""

    def __init__(self, api, owner, label):
        self.api, self.owner = api, owner
        _, (self.space,) = workspace(api, owner, label, 1)
        self.brand = self.space.rsplit("/", 1)[0]
        self.client = self.brand.rsplit("/brands/", 1)[0]
        self.tenant = "/api/tenants/" + owner["tenant"]

    def put(self, route, text, code=None, **opts):
        key = uuid4().hex
        if route in ("catalog", "brief"):
            body = dict(key=key, expected_revision=0, visibility="internal", kind="product", code=code or "P" + key[:12].upper(), data={"name": text})
            return create(self.api, self.brand + "/catalog/items", self.owner, body | opts)
        if route == "objectives":
            return create(self.api, self.client + "/company-objectives", self.owner, dict(key=key, name=text, owner="Sales", expected_revision=0) | opts)
        body = dict(slug="a-" + key[:12], category="help", title=text, body="...", audience="client_visible")
        return create(self.api, self.tenant + "/support/articles", self.owner, body | opts)

    def ask(self, route, query, actor=None, status=200, **params):
        path, extra = {
            "catalog": (self.brand + "/catalog/items", {"kind": "product"}),
            "brief": (self.space + "/brief-options", {"slot": "product"}),
            "objectives": (self.client + "/company-objectives", {}),
            "support": (self.tenant + "/support/articles", {}),
        }[route]
        answer = self.api.get(path, headers=(actor or self.owner)["headers"], params=extra | {"q": query} | params)
        assert answer.status_code == status, answer.text
        return answer.json()

    def find(self, route, query, actor=None, **params):
        found = self.ask(route, query, actor, **params)
        rows = found if route == "support" else found["items"]
        return [row[{"brief": "name", "support": "title"}.get(route, "label")] for row in rows]


@pytest.mark.parametrize("route,stored,query,expected", CASES, ids=[f"{i:02}-{case[0]}" for i, case in enumerate(CASES, 1)])
def test_fixed_query_list(api, route, stored, query, expected):
    area = Area(api, account(api, "SearchList"), "Search")
    for item in stored:
        area.put(route, *([item] if isinstance(item, str) else item))
    assert sorted(area.find(route, query)) == sorted(expected)


@pytest.mark.parametrize("route", ["catalog", "brief", "objectives", "support"])
def test_each_search_box_keeps_the_whole_promise(api, route):
    owner, stranger = account(api, "SearchPromise"), account(api, "SearchOther")
    mine, sibling, foreign = Area(api, owner, "Shop"), Area(api, owner, "Neighbour"), Area(api, stranger, "Competitor")
    for text in ("Áo Mưa Trẻ Em", "đèn ngủ", "Mua chung", "Giảm 50% phí", "Giảm 50 nghìn"):
        mine.put(route, text)
    for elsewhere in [foreign] if route == "support" else [foreign, sibling]:
        elsewhere.put(route, "Áo Mưa 100% đèn xe")
    assert mine.find(route, "ao mua") == ["Áo Mưa Trẻ Em"]
    assert mine.find(route, "ĐÈN") == mine.find(route, nfd("đèn")) == ["đèn ngủ"]
    assert mine.find(route, "mưa") == mine.find(route, nfd("MƯA")) == ["Áo Mưa Trẻ Em"]
    assert sorted(mine.find(route, "mua")) == ["Mua chung", "Áo Mưa Trẻ Em"]
    assert mine.find(route, "%") == mine.find(route, "50%") == ["Giảm 50% phí"]
    # Another company's member gets the same answer as for an address that does not exist.
    assert mine.ask(route, "ao mua", stranger, status=404) == mine.ask(route, "không có", stranger, status=404)


@pytest.mark.parametrize("route", ["catalog", "objectives"])
def test_every_page_of_one_search_follows_the_same_rule(api, route):
    area = Area(api, account(api, "SearchPages"), "Pages")
    # The last three sort after every exact match, so a rule chosen per page would add them to the last page.
    names = [f"Mưa rào {n}" for n in range(4)] + [f"Mua chung {n}" for n in range(3)]
    if route == "catalog":
        for n, name in enumerate(names):
            area.put(route, name, code=f"B{n}")
    else:  # these pages follow a random id, so each name is given once the order is known
        for subject, name in zip(sorted(area.put(route, "Chưa đặt tên")["subject"] for _ in names), names):
            area.put(route, name, subject=subject, expected_revision=1)

    def walk(query):
        seen, after, pages = [], "", 0
        while after is not None:
            page = area.ask(route, query, limit=2, after=after)
            assert len(page["items"]) <= 2
            seen += [row["label"] for row in page["items"]]
            after, pages = page["next"], pages + 1
        return seen, pages

    seen, pages = walk("MƯA")
    assert sorted(seen) == [f"Mưa rào {n}" for n in range(4)] and pages == 2
    # A page after the last match stays empty instead of starting a looser search.
    last = area.ask(route, "mưa", limit=50)["items"][-1]["subject"]
    assert area.ask(route, "mưa", after=last)["items"] == []
    seen, pages = walk("mua")
    assert len(seen) == len(set(seen)) == 7 and pages == 4


def test_a_renamed_item_leaves_its_old_name(api):
    area = Area(api, account(api, "SearchRename"), "Rename")
    area.put("catalog", "Nệm cao su", code="BED.1")
    area.put("catalog", "Nệm bông ép", code="BED.1", expected_revision=1)
    goal = area.put("objectives", "Mở phòng khám mới")
    area.put("objectives", "Giữ khách cũ", subject=goal["subject"], expected_revision=1)
    for route in ("catalog", "brief"):
        assert area.find(route, "cao su") == [] and area.find(route, "nem bong") == ["Nệm bông ép"]
    assert area.find("objectives", "phong kham") == [] and area.find("objectives", "giu khach") == ["Giữ khách cũ"]


def test_other_scopes_and_hidden_rows_never_appear_nor_change_the_answer(api):
    owner, stranger = account(api, "SearchScope"), account(api, "SearchStranger")
    mine, sibling, foreign = Area(api, owner, "Mine"), Area(api, owner, "Sibling"), Area(api, stranger, "Foreign")
    editor, contact = account(api, "SearchEditor"), account(api, "SearchContact")
    invite_member(api, mine.tenant, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    invite_member(api, mine.tenant, owner["headers"], contact["headers"], email=contact["email"], role="client_viewer", client_id=mine.client.rsplit("/", 1)[1])
    brand = create(api, mine.tenant + "/brands", owner, {"client_id": mine.client.rsplit("/", 1)[1], "name": "Second brand"})
    second = Area.__new__(Area)
    second.__dict__ = mine.__dict__ | {"brand": mine.brand.rsplit("/", 1)[0] + "/" + brand["id"]}
    second.space = second.brand + "/business-workspace"
    for route in ("catalog", "objectives", "support"):
        mine.put(route, "Mua theo nhóm")
        foreign.put(route, "Áo mưa của công ty khác")
    sibling.put("catalog", "Áo mưa của khách khác")
    sibling.put("objectives", "Áo mưa của khách khác")
    second.put("catalog", "Áo mưa của nhãn khác")
    # An exact match elsewhere must not switch off the plain fallback here: that would reveal that it exists.
    for route in ("catalog", "brief", "objectives", "support"):
        assert mine.find(route, "mưa") == mine.find(route, "mua") == ["Mua theo nhóm"]
    mine.put("catalog", "Áo mưa mật", visibility="restricted")
    assert mine.find("catalog", "mưa") == ["Áo mưa mật"]
    assert mine.find("catalog", "mưa", editor) == ["Mua theo nhóm"]
    assert mine.find("brief", "mưa") == mine.find("brief", "mưa", editor) == ["Mua theo nhóm"]
    # A customer contact reads published articles only; the draft with the exact accents stays unknown.
    for title in ("Mua thêm tài khoản", "Mùa mưa: bản nháp"):
        article = mine.put("support", title)
        if "nháp" not in title:
            accepted(api.post(mine.tenant + "/support/articles/" + article["id"] + "/publish", headers=owner["headers"]))
    assert mine.find("support", "mưa", contact) == ["Mua thêm tài khoản"]
    assert mine.find("support", "mưa") == ["Mùa mưa: bản nháp"]


def test_support_search_reads_body_and_slug_and_keeps_its_filters(api):
    area = Area(api, account(api, "SearchHelp"), "Help")
    area.put("support", "Bảo hành máy lọc nước", body="Gọi Kỹ Thuật Viên trong giờ làm việc", slug="bao-hanh")
    area.put("support", "Kỹ thuật lắp đặt", category="install")
    assert area.find("support", "ky thuat vien") == area.find("support", "BAO-HANH") == ["Bảo hành máy lọc nước"]
    assert area.find("support", "ky thuat", category="install") == ["Kỹ thuật lắp đặt"]
    assert area.find("support", "ky thuat", state="published") == []


def test_approved_only_objectives_use_the_approved_text(api):
    area = Area(api, account(api, "SearchApproved"), "Approved")
    path = area.client + "/company-objectives"
    first = area.put("objectives", "Mua hàng tập trung")
    body = dict(key=uuid4().hex, expected_sequence=0, expected_digest=first["digest"], state="approved", reason="Synthetic decision")
    accepted(api.post(path + "/" + first["id"] + "/events", headers=area.owner["headers"], json=body))
    area.put("objectives", "Bán đồ đi mưa")
    assert area.find("objectives", "mưa") == ["Bán đồ đi mưa"]
    assert area.find("objectives", "mưa", approved_only=True) == ["Mua hàng tập trung"]


def test_python_and_database_apply_one_rule(api):
    from sqlalchemy import create_engine, literal, select

    from app import database, text_search
    from app.main import app

    words = ["Áo Mưa Trẻ Em", "ĐÈN đường", nfd("Nguyễn Huệ"), "hoà / hòa", "a  \t b\u00a0c", "50%_\\", "Crème brûlée", "한국", ""]
    # The fixture replaces get_db on its SQLite arm only.
    bind = create_engine("sqlite://") if database.get_db in app.dependency_overrides else database.engine
    with bind.connect() as conn:
        for word in words:
            row = conn.execute(select(text_search.sql_plain(literal(word)), text_search.sql_exact(literal(word)))).one()
            assert tuple(row) == (text_search.plain(word), text_search.exact(word))
        assert conn.scalar(select(text_search.sql_plain(literal(None)))) is None
    assert text_search.plain("Áo Mưa  Trẻ Em ĐÈN") == "ao mua tre em den"
    assert text_search.exact(nfd("ĐÈN")) == "đèn"
