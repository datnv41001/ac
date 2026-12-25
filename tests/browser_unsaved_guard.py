"""Typed text is not lost on refresh, workspace switch or close, in Chromium against the DEV SQLite API, driven by keyboard."""
from contextlib import closing, contextmanager
import os
from uuid import uuid4

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import account, api, create  # noqa: F401
from app.database import get_db
from app.main import app
from app.models import Membership
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_moc_rfq_to_sales import login
from browser_visual_checks import contrast
from identity_fixtures import invite_member

SECRET = "Đoạn chữ đang gõ dở 7391"
sqlite_only = pytest.mark.parametrize("api", ["sqlite"], indirect=True)


class Desk:
    def __init__(self, page, owner, brand):
        self.page, self.owner, self.brand, self.native = page, owner, brand, []
        self.question = page.locator("dialog.unsaved-dialog")
        self.preview = page.get_by_label("Nội dung khách sẽ xem")

        def native(dialog):
            self.native.append(dialog.type)
            dialog.dismiss()
        page.on("dialog", native)
        self.flying = set()
        page.on("request", lambda r: self.flying.add(r))
        for done in ("requestfinished", "requestfailed"):
            page.on(done, lambda r: self.flying.discard(r))

    def loaded(self):
        """Nothing has been on its way to the server for 300 ms (Playwright's own network idle is over after the first load)."""
        quiet = 0
        for _ in range(200):
            self.page.wait_for_timeout(50)
            quiet = 0 if self.flying else quiet + 1
            if quiet == 6:
                return
        raise AssertionError("still loading")

    def compose(self, text=SECRET):
        box = self.page.locator("#review-panel details", has=self.page.get_by_label("Bản làm việc")).first
        if box.get_attribute("open") is None:
            box.locator("summary").first.press("Enter")
        self.preview.focus()
        self.page.keyboard.type(text)

    def refresh(self):
        self.page.locator("#refresh").focus()
        self.page.keyboard.press("Enter")

    def switch(self):
        self.page.locator("#scope-trigger").focus()
        self.page.keyboard.press("Enter")
        select = self.page.locator("#workspace-select")
        select.focus()
        self.page.keyboard.press("ArrowUp" if select.evaluate("e=>e.selectedIndex") else "ArrowDown")

    def leave(self):
        expect(self.question.get_by_role("button", name="Ở lại")).to_be_focused()
        self.page.keyboard.press("Tab")
        expect(self.question.get_by_role("button", name="Bỏ thay đổi")).to_be_focused()
        self.page.keyboard.press("Enter")
        expect(self.question).to_be_hidden()

    def stay(self):
        expect(self.question.get_by_role("button", name="Ở lại")).to_be_focused()
        self.page.keyboard.press("Enter")
        expect(self.question).to_be_hidden()

    def warns(self):
        """Would the browser ask before this page closes?"""
        return self.page.evaluate("!window.dispatchEvent(new Event('beforeunload',{cancelable:true}))")

    def typed(self):
        """Is the text still in any control of the page, shown or hidden?"""
        return SECRET in self.page.evaluate("[...document.querySelectorAll('input,textarea')].map(e=>e.value).join()")

    def go(self, screen):
        self.page.evaluate("s=>document.querySelector(`a[data-route=${s}]`).click()", screen)
        expect(self.page.locator("body")).to_have_attribute("data-screen", screen)


@contextmanager
def desk(api, width=1440, view="reviews", actor=None, mode="agency"):  # noqa: F811
    owner = account(api, "XuongGomBatTrang")
    second = api.post("/api/me/workspaces", headers=owner["headers"],
                      json={"organization_name": "Trường Anh ngữ Sao Mai", "mode": mode, "request_id": str(uuid4())})
    assert second.is_success, second.text
    if mode == "inhouse":
        owner["tenant"] = second.json()["tenant_id"]
    base = "/api/tenants/" + owner["tenant"]
    customer = create(api, base + "/clients", owner, {"name": "Gốm Bát Tràng", "sector": "Thủ công"})
    brand = create(api, base + "/brands", owner, {"name": "Men Lam", "client_id": customer["id"]})
    create(api, base + "/campaigns", owner, {"brand_id": brand["id"], "name": "Bộ ấm trà mùa xuân",
           "brief": "Giới thiệu bộ ấm trà men lam.", "objective": "Nhận đơn đặt trước từ quán trà."})
    who = owner
    if actor:
        who = account(api, "BienTap")
        invite_member(api, base, owner["headers"], who["headers"], email=who["email"], role=actor)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        page = login(browser, origin, owner["tenant"], who, view, width)
        page.wait_for_load_state("networkidle")
        try:
            yield Desk(page, who, brand)
        finally:
            browser.close()


@sqlite_only
@pytest.mark.parametrize("width", [1440, 390])
def test_review_text_survives_refresh_and_workspace_switch(api, width):  # noqa: F811
    with desk(api, width) as d:
        d.compose()
        asked_server = []
        d.page.on("request", lambda r: asked_server.append(r.url))
        d.refresh()
        expect(d.question).to_contain_text("Bạn còn nội dung chưa lưu ở: Phê duyệt. Bỏ các thay đổi này?")
        assert SECRET not in d.question.inner_text()
        assert d.page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for button in d.question.get_by_role("button").all():
            assert button.bounding_box()["height"] >= 44
        for theme in ["light", "dark"]:
            d.page.emulate_media(color_scheme=theme)
            for _ in range(40):  # the buttons fade to the colours of the theme; what counts is where they end
                audit = contrast(d.page, "dialog.unsaved-dialog", f"{width}-{theme}")
                if not audit["failed"]:
                    break
                d.page.wait_for_timeout(100)
            assert not audit["failed"], audit["failed"]
        d.stay()
        d.loaded()
        assert not [url for url in asked_server if "/api/" in url]  # staying means that nothing was started
        expect(d.preview).to_have_value(SECRET)
        expect(d.preview).to_be_focused()
        d.refresh()
        d.page.keyboard.press("Escape")  # Escape is the safe answer too
        expect(d.question).to_be_hidden()
        expect(d.preview).to_have_value(SECRET)
        d.refresh()
        d.leave()
        expect(d.preview).to_have_value("")
        d.loaded()
        d.refresh()
        d.loaded()
        expect(d.question).to_be_hidden()

        d.compose()
        d.switch()
        d.stay()
        expect(d.page.locator("#workspace-select")).to_have_value(d.owner["tenant"])
        expect(d.preview).to_have_value(SECRET)
        assert d.owner["tenant"] in d.page.url
        d.switch()
        d.leave()
        expect(d.page.locator("#scope-label")).to_have_text("Trường Anh ngữ Sao Mai")
        d.loaded()
        assert not d.typed()
        assert not d.warns() and d.native == []


@sqlite_only
def test_browser_back_to_another_workspace_asks_too(api):  # noqa: F811
    with desk(api) as d:
        d.switch()
        expect(d.page.locator("#scope-label")).to_have_text("Trường Anh ngữ Sao Mai")
        d.loaded()
        d.go("support")
        field = d.page.locator("#support-form textarea").first
        d.page.locator("#support-new > summary").press("Enter")
        field.focus()
        d.page.keyboard.type(SECRET)
        here = d.page.evaluate("new URL(location.href).searchParams.get('workspace')")
        d.page.evaluate("history.go(-2)")
        expect(d.question).to_contain_text("Hỗ trợ và sự cố")
        d.stay()
        expect(field).to_have_value(SECRET)
        expect(field).to_be_focused()
        assert d.page.evaluate("new URL(location.href).searchParams.get('workspace')") == here
        # A refresh may leave this form as it is; whoever lets the text go gets the old value back all the same.
        d.refresh()
        d.leave()
        d.loaded()
        expect(d.page.locator("#support-form textarea").first).to_have_value("")
        assert not d.warns()


@sqlite_only
@pytest.mark.parametrize("width", [1440, 390])
def test_no_question_after_saving_or_using_a_filter(api, width):  # noqa: F811
    with desk(api, width) as d:
        d.page.evaluate("""() => {
            window.listening=0;
            for(const [name,step] of [['addEventListener',1],['removeEventListener',-1]]){
                const real=window[name];
                window[name]=function(kind,...rest){if(kind==='beforeunload')window.listening+=step;return real.call(this,kind,...rest);};
            }
        }""")
        d.page.get_by_label("Bản làm việc").focus()
        assert not d.warns() and d.page.evaluate("listening") == 0
        d.compose("Bài giới thiệu men lam cho quán trà.")
        assert d.page.evaluate("listening") == 1
        d.page.get_by_label("Tiêu đề gửi khách").focus()
        d.page.keyboard.type("Bài giới thiệu men lam")
        assert d.warns()
        d.page.get_by_role("button", name="Tạo bản nháp").press("Enter")
        expect(d.page.get_by_label("Bản làm việc").locator("option")).to_have_count(2)
        d.loaded()
        assert not d.warns() and d.page.evaluate("listening") == 0
        d.refresh()
        d.loaded()
        expect(d.question).to_be_hidden()
        # Text typed and taken back is not a change.
        d.compose("x")
        d.page.keyboard.press("Backspace")
        assert not d.warns()
        # The dirty flag of a studio panel counts while it is up.
        d.page.evaluate("document.querySelector('#review-panel').append(Object.assign(document.createElement('div'),{id:'probe'}))")
        d.page.evaluate("document.querySelector('#probe').dataset.studioDirty='true'")
        assert d.warns()
        d.page.evaluate("document.querySelector('#probe').dataset.studioDirty='false'")
        assert not d.warns()
        # Selectors and filters: which campaign is shown, and the search box of the catalogue.
        d.go("campaigns")
        d.page.locator("#engine-select").select_option(index=1)
        d.loaded()
        d.go("knowledge")
        d.page.locator("#catalog-drawer > summary").press("Enter")
        search = d.page.get_by_label("Tìm danh mục")
        search.focus()
        d.page.keyboard.type("ấm trà")
        assert not d.warns()
        d.page.get_by_label("Loại dữ liệu").select_option(index=1)
        d.loaded()
        assert not d.warns()
        d.refresh()
        d.loaded()
        expect(d.question).to_be_hidden()
        d.switch()
        expect(d.page.locator("#scope-label")).to_have_text("Trường Anh ngữ Sao Mai")
        assert d.native == []


@sqlite_only
@pytest.mark.parametrize("width", [1440, 390])
def test_campaign_form_and_creating_a_client(api, width):  # noqa: F811
    with desk(api, width) as d:
        posts = []
        d.page.on("request", lambda r: posts.append(r.url) if r.method == "POST" and r.url.endswith("/clients") else None)

        def form(name):
            d.go("settings")
            d.page.locator(f".settings-picker [aria-controls={name}-form]").press("Enter")
            return d.page.locator(f"#{name}-form")
        campaign = form("campaign")
        campaign.locator("[name=brand_id]").select_option(d.brand["id"])
        campaign.locator("[name=objective]").focus()
        d.page.keyboard.type(SECRET)
        # A refresh and a new client keep this form as it is, so nobody is asked.
        d.refresh()
        d.loaded()
        customer = form("client")
        customer.locator("[name=name]").focus()
        d.page.keyboard.type("Quán trà Hồ Tây")
        d.page.keyboard.press("Enter")
        expect(d.page.locator("#settings-client-count")).to_have_text("2")
        expect(d.question).to_be_hidden()
        expect(campaign.locator("[name=objective]")).to_have_value(SECRET)
        expect(campaign.locator("[name=brand_id]")).to_have_value(d.brand["id"])
        # A switch resets it: one question, and staying leads back to the field, also from another screen.
        d.go("overview")
        d.switch()
        expect(d.question).to_contain_text("Thiết lập nghiệp vụ · Chiến dịch")
        d.stay()
        expect(campaign.locator("[name=objective]")).to_be_focused()
        expect(campaign.locator("[name=objective]")).to_have_value(SECRET)
        # Text in another panel is lost by the refresh after a new client: the question comes before anything is sent.
        d.go("reviews")
        d.compose()
        customer = form("client")
        customer.locator("[name=name]").focus()
        d.page.keyboard.type("Trà cụ Hội An")
        d.page.keyboard.press("Enter")
        expect(d.question).to_contain_text("ở: Phê duyệt. ")
        d.stay()
        expect(d.preview).to_be_focused()
        expect(d.preview).to_have_value(SECRET)
        assert len(posts) == 1
        form("client")
        expect(customer.locator("[name=name]")).to_have_value("Trà cụ Hội An")
        customer.locator("[name=name]").press("Enter")
        d.leave()
        expect(d.page.locator("#settings-client-count")).to_have_text("3")
        expect(d.preview).to_have_value("")
        assert len(posts) == 2


@sqlite_only
def test_question_comes_before_anything_is_sent(api):  # noqa: F811
    with desk(api) as d:
        sent = []
        d.page.on("request", lambda r: sent.append(r.url) if r.method == "POST" else None)
        d.compose()

        def stays():
            expect(d.question).to_contain_text("Phê duyệt")
            d.stay()
            expect(d.preview).to_have_value(SECRET)
            assert sent == []

        def fill(form, **values):
            for name, text in values.items():
                form.locator(f"[name={name}]").focus()
                d.page.keyboard.type(text)
            d.page.keyboard.press("Enter")
        for name, scope in [("brand", "client_id"), ("campaign", "brand_id")]:
            d.go("settings")
            d.page.locator(f".settings-picker [aria-controls={name}-form]").press("Enter")
            form = d.page.locator(f"#{name}-form")
            form.locator(f"[name={scope}]").select_option(index=1)
            if name == "campaign":
                form.locator("[name=brief]").fill("Giới thiệu ấm trà cho quán mới mở.")
                fill(form, name="Mùa hè", objective="Nhận đơn từ quán trà.")
            else:
                fill(form, name="Men Rạn")
            stays()
        d.go("account")
        d.page.locator("#new-workspace > summary").press("Enter")
        fill(d.page.locator("#workspace-form"), organization_name="Hợp tác xã Chè Tân Cương")
        stays()
        d.go("campaigns")
        plan = d.page.get_by_role("button", name="Phân rã việc")
        plan.press("Enter")
        stays()
        # The step fails after a studio panel was let go: it stays quiet until someone types there again.
        d.page.evaluate("document.querySelector('#review-panel').lastElementChild.dataset.studioDirty='true'")
        d.page.route("**/plan", lambda route: route.fulfill(status=500, json={"detail": "Máy chủ bận."}))
        d.page.locator("#workspace-form").evaluate("form=>form.reset()")
        d.page.locator("#workspace-forms").evaluate("box=>box.querySelectorAll('form').forEach(form=>form.reset())")
        d.go("campaigns")
        plan.press("Enter")
        d.leave()
        expect(d.page.locator("#notice")).to_have_text("Máy chủ bận.")
        assert not d.warns()
        d.go("reviews")
        d.preview.focus()
        d.page.keyboard.type("Viết lại")
        assert d.warns()
        d.page.unroute("**/plan")
        d.go("campaigns")
        plan.press("Enter")
        d.leave()
        d.loaded()
        assert len(sent) == 2 and sent[1].endswith("/plan")
        expect(d.preview).to_have_value("")


@sqlite_only
def test_text_typed_while_the_refresh_is_loading(api):  # noqa: F811
    with desk(api) as d:
        held = []
        d.page.route("**/api/tenants/*/campaigns", lambda route: held.append(route))

        def slow_refresh():
            d.refresh()
            for _ in range(200):
                if held:
                    break
                d.page.wait_for_timeout(50)
            d.preview.focus()
            d.page.keyboard.type(SECRET)
            expect(d.question).to_be_hidden()
            held.pop().continue_()
            expect(d.question).to_contain_text("ở: Phê duyệt. ")
        box = d.page.locator("#review-panel details", has=d.page.get_by_label("Bản làm việc")).first
        box.locator("summary").first.press("Enter")
        slow_refresh()
        d.stay()
        d.loaded()
        expect(d.preview).to_have_value(SECRET)
        expect(d.preview).to_be_focused()
        assert not d.page.evaluate("document.querySelector('#workforce-panel').inert")
        d.page.keyboard.press("Control+a")
        d.page.keyboard.press("Delete")
        assert not d.warns()
        slow_refresh()
        d.leave()
        d.loaded()
        assert not d.typed()
        # One answer covers the edits of a studio panel until it is drawn again: no second question when the lists arrive.
        d.page.unroute("**/api/tenants/*/campaigns")
        d.page.evaluate("document.querySelector('#review-panel').lastElementChild.dataset.studioDirty='true'")
        d.refresh()
        d.leave()
        d.loaded()
        expect(d.question).to_be_hidden()
        assert not d.warns()


@sqlite_only
def test_a_network_fault_during_refresh_keeps_what_was_not_asked_about(api):  # noqa: F811
    with desk(api, view="knowledge") as d:
        goal = d.page.locator("#knowledge-goal")
        goal.focus()
        d.page.keyboard.type(SECRET)
        d.page.route("**/api/me", lambda route: route.abort())
        d.refresh()
        expect(d.page.locator("#notice")).to_have_class("error")
        d.loaded()
        expect(d.question).to_be_hidden()
        expect(goal).to_have_value(SECRET)
        assert d.warns()
        d.page.unroute("**/api/me")
        d.refresh()
        d.loaded()
        expect(goal).to_have_value(SECRET)


@sqlite_only
def test_profile_edit_is_asked_about_once(api):  # noqa: F811
    with desk(api, view="knowledge") as d:
        goal = d.page.locator("#knowledge-goal")
        goal.focus()
        d.page.keyboard.type(SECRET)
        d.refresh()
        d.loaded()
        expect(d.question).to_be_hidden()
        expect(goal).to_have_value(SECRET)
        d.page.locator("#knowledge-content [data-view=brand]").press("Enter")
        assert d.native == ["confirm"]  # the profile asks for its own tabs, the guard stays out of it
        d.native.clear()
        expect(d.question).to_be_hidden()
        expect(goal).to_have_value(SECRET)
        d.switch()
        expect(d.question).to_contain_text("ở: Hồ sơ doanh nghiệp. ")
        d.leave()
        expect(d.page.locator("#scope-label")).to_have_text("Trường Anh ngữ Sao Mai")
        d.loaded()
        assert d.native == []


@sqlite_only
def test_a_saved_task_that_stays_on_screen_is_not_unsaved(api):  # noqa: F811
    with desk(api, view="knowledge", mode="inhouse") as d:
        d.page.locator("#knowledge-client").select_option(label="Gốm Bát Tràng")
        d.page.locator("#knowledge-content [data-view=briefs]").press("Enter")
        d.page.get_by_role("button", name="Tạo brief nháp").press("Enter")
        d.page.locator("#knowledge-marketing-workflow > details > summary").press("Enter")
        box = d.page.locator("#knowledge-marketing-workflow [data-task-entry]")
        box.locator("summary").press("Enter")
        for field in box.locator("input,textarea").all():
            field.focus()
            d.page.keyboard.type("vi-VN" if field.get_attribute("name") == "locale" else "Quán trà nhận lịch giao ấm men lam.")
        for field in box.locator("select").all():
            if not field.input_value():
                field.select_option(index=1)
        assert d.warns()
        box.get_by_role("button", name="Xác nhận yêu cầu công việc").press("Enter")
        expect(box).to_contain_text("Đã ghi nhận yêu cầu")
        assert not d.warns()


@sqlite_only
def test_closing_the_tab_and_switching_the_account(api):  # noqa: F811
    with desk(api) as d:
        d.compose()
        d.page.context.new_cdp_session(d.page).send("Page.close")  # what the close button of a tab does
        for _ in range(50):
            if d.native:
                break
            d.page.wait_for_timeout(50)
        assert d.native == ["beforeunload"]
        expect(d.preview).to_have_value(SECRET)
        assert SECRET not in d.page.evaluate("JSON.stringify([{...localStorage},{...sessionStorage}])")

        def switch_account():
            d.page.locator("#account-trigger").focus()
            d.page.keyboard.press("Enter")
            d.page.locator("#switch-account").focus()
            d.page.keyboard.press("Enter")
        switch_account()
        d.stay()
        expect(d.preview).to_have_value(SECRET)
        # A studio panel keeps its flag until it is drawn again: the browser must not ask a second time on the way out.
        d.page.evaluate("document.querySelector('#review-panel').lastElementChild.dataset.studioDirty='true'")
        switch_account()
        d.leave()
        expect(d.page.locator("#login-form")).to_be_visible()
        assert d.native == ["beforeunload"]
        d.page.locator("#login-form [name=email]").focus()
        d.page.keyboard.type("nguoi.khac@example.com")
        assert not d.warns()


@sqlite_only
@pytest.mark.parametrize("question_open", [False, True])
def test_revoked_session_clears_at_once(api, question_open):  # noqa: F811
    with desk(api) as d:
        sent = []
        d.page.on("request", lambda r: sent.append(r.headers.get("authorization")))
        d.refresh()
        d.loaded()
        d.go("settings")
        d.page.locator("#client-form [name=name]").focus()
        d.page.keyboard.type(SECRET)
        d.go("reviews")
        d.compose()
        if question_open:
            d.refresh()
            expect(d.question).to_be_visible()
        token = [t for t in sent if t][-1]
        assert api.post("/api/auth/logout", headers={"Authorization": token}).is_success
        d.page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(d.page.locator("#login-form")).to_be_visible()
        expect(d.page.locator("#workspace")).to_be_hidden()
        expect(d.question).to_be_hidden()
        expect(d.preview).to_have_count(0)
        assert not d.typed()  # the hidden forms too: the next person may sign in on this page
        assert not d.warns() and d.native == []


@sqlite_only
@pytest.mark.parametrize("role,question_open", [("viewer", False), ("viewer", True), (None, True)])
def test_lost_rights_clear_at_once(api, role, question_open):  # noqa: F811
    with desk(api, actor="editor") as d:
        d.compose()
        assert d.warns()
        if question_open:
            d.refresh()
            expect(d.question).to_be_visible()
        with closing(app.dependency_overrides[get_db]()) as connection:
            session = next(connection)
            row = session.query(Membership).filter_by(user_id=d.owner["id"]).filter(Membership.role == "editor").one()
            if role:
                row.role = role
            else:
                session.delete(row)
            session.commit()
        d.page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        if role:
            expect(d.page.locator("body")).to_have_attribute("data-role", role)
        else:
            expect(d.page.locator("#scope-label")).not_to_have_text("XuongGomBatTrang")
        expect(d.question).to_be_hidden()
        d.loaded()
        assert not d.typed()
        assert not d.warns() and d.native == []


@sqlite_only
def test_which_controls_count(api):  # noqa: F811
    with desk(api) as d:
        # A second guard on the same page: its list is what the question is made of.
        found = d.page.evaluate("""() => {
            const guard=createUnsavedGuard({open(){}}), form=document.createElement('form'), result={};
            form.append(document.createElement('textarea'));
            document.querySelector('#review-panel').append(form);
            const names=()=>guard.unsaved().map(u=>u.panel+' / '+u.control);
            function probe(title,kind,setup=()=>{}) {
                const wrap=document.createElement('label'), el=document.createElement(['select','textarea'].includes(kind)?kind:'input');
                wrap.textContent=title;
                if(kind==='select')el.append(new Option('Một','1'),new Option('Hai','2')); else if(kind!=='textarea')el.type=kind;
                setup(el);wrap.append(el);form.append(wrap);
                if(kind==='checkbox')el.checked=true;
                else if(kind!=='file')el.value={select:'2',number:'7',date:'2027-02-03','datetime-local':'2027-02-03T10:00',month:'2027-02',color:'#123456'}[kind]||'chữ mới';
                el.dispatchEvent(new Event('change',{bubbles:true}));
                result[title+' '+kind]=names();
                wrap.remove();
            }
            for(const kind of ['textarea','text','number','date','datetime-local','select','checkbox'])probe('Ghi chú',kind);
            for(const kind of ['password','file','search','month','color'])probe('Khác',kind);
            probe('Tìm tên sản phẩm','text');probe('Lọc danh mục','select');
            for(const title of ['Không gian làm việc','Khách hàng','Thương hiệu (không bắt buộc)','Chiến dịch nhận brief','Tháng','Trang'])probe(title,'select');
            probe('Tự khai','text',el=>el.dataset.unsaved='never');probe('Chỉ đọc','text',el=>el.readOnly=true);
            const text=form.querySelector('textarea');
            text.value='chữ mới';text.dispatchEvent(new Event('input'));
            result.before_reset=names().length;
            form.reset();
            return Promise.resolve().then(()=>{result.after_reset=names().length;return result;});
        }""")
        assert (found.pop("before_reset"), found.pop("after_reset")) == (1, 0)
        assert {k for k, v in found.items() if v} == {"Ghi chú " + kind for kind in
                ["textarea", "text", "number", "date", "datetime-local", "select", "checkbox"]}
        assert found["Ghi chú text"] == ["Phê duyệt / Ghi chú"]  # names, never the typed value
        assert len(found) == 22


@sqlite_only
def test_a_rate_limit_during_refresh_keeps_the_text(api):  # noqa: F811
    """A refusal for pace says nothing about rights either: the user waits, and the text stays."""
    with desk(api, view="knowledge") as d:
        goal = d.page.locator("#knowledge-goal")
        goal.focus()
        d.page.keyboard.type(SECRET)
        d.page.route("**/api/me", lambda route: route.fulfill(status=429, headers={"Retry-After": "7"}, json={"detail": "Too many requests"}))
        d.refresh()
        expect(d.page.locator("#notice")).to_contain_text("thử lại sau 7 giây")
        d.loaded()
        expect(goal).to_have_value(SECRET)
        assert d.warns()
        d.page.unroute("**/api/me")
