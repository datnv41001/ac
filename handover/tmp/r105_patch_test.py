"""Run 105: the journey of page part four (event tasks) is added to tests/browser_influence_execution.py BEFORE the page is drawn, and
the three older journeys name the fourth block among the headings of the execution panel. The file keeps its CRLF line endings.
Every substitution is counted. Usage: r105_patch_test.py <tests/browser_influence_execution.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
raw = path.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"  # the file keeps the line endings it has
text = raw.decode("utf-8").replace("\r\n", "\n")

OLD_HEADS = 'to_have_text(["Ứng viên", "Bản thảo", "Hồ sơ thỏa thuận"])'
NEW_HEADS = 'to_have_text(["Ứng viên", "Bản thảo", "Hồ sơ thỏa thuận", "Việc của sự kiện"])'
assert text.count(OLD_HEADS) == 3, text.count(OLD_HEADS)
text = text.replace(OLD_HEADS, NEW_HEADS)
for name in ("WORK_BRIEF", "WORK_TITLE", "WORK_LATE", "WORK_DUE", "WORK_PAST", "test_staff_plan_event_tasks_and_finish_them_from_the_page"):
    assert name not in text, name
assert text.endswith('encoding="utf-8", newline="\\n")\n'), text[-80:]
NEW = r'''

# --- Part four of the page: event tasks ------------------------------------------------------------------------------------------------
WORK_BRIEF = "Autumn serum launch, event tasks"
WORK_TITLE, WORK_LATE = "Đặt lịch chụp hình sản phẩm", "Xác nhận địa điểm sự kiện"
WORK_DUE, WORK_PAST = "2026-12-20T09:30", "2020-01-01T09:30"  # written in the datetime-local control of the page


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_staff_plan_event_tasks_and_finish_them_from_the_page(api, agency, tmp_path):
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    mate = account(api, "Editor")
    invite_member(api, base, owner["headers"], mate["headers"], email=mate["email"], role="editor")
    # A brief handed over before the page opens.
    brief = create(api, base + PATH, owner, {"request_key": uuid4().hex, "client_id": next(iter(a["clients"])), "title": WORK_BRIEF})
    place = base + PATH + "/" + brief["id"]
    create(api, place + "/items", owner, {"kind": "claim", "content": ITEM})
    item = api.get(place, headers=owner["headers"]).json()["items"][0]
    current = next(r for r in item["revisions"] if r["state"] == "current")
    create(api, place + "/items/" + item["id"] + "/approvals", alice, {"revision": current["revision"], "digest": current["digest"]})
    assert api.post(place + "/handover", headers=owner["headers"]).status_code == 200
    out = Path(os.getenv("AMC_INFLUENCE_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [[1440, 900], [820, 1000], [390, 844]], "themes": ["light", "dark"], "steps": {}}
    readings = []
    problems = []  # every uncaught error of a page of the journey; none is allowed
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            journey = tools(browser, origin, problems, out, readings, WORK_BRIEF, owner["tenant"])
            open_desk, audit = journey.open_desk, journey.audit

            def held(page):
                return journey.card_of(page).locator(".influence-task")

            def named(page, title):
                return held(page).filter(has_text=title)

            def reveal(block, selector):
                """Open a closed part of a block from the keyboard; one that is already open stays open."""
                if not block.locator(selector).evaluate("el => el.open"):
                    block.locator(selector + " summary").focus()
                    block.locator(selector + " summary").press("Enter")
                expect(block.locator(selector)).to_have_attribute("open", "")

            def plan(form, title, due):
                form.get_by_label("Tên việc").fill(title)
                form.get_by_label("Hạn").fill(due)
                form.get_by_label("Người phụ trách").select_option(value=editor["id"])

            # 1. A staff member plans a task from the page: its deadline, the staff member in charge and the version read.
            worker = open_desk(editor)
            journey.open_panel(worker)
            expect(held(worker)).to_have_count(0)
            expect(journey.card_of(worker).locator(".influence-tasks")).to_contain_text("Chưa có việc nào.")
            expect(journey.card_of(worker).locator(".influence-part > h3")).to_have_text(["Ứng viên", "Bản thảo", "Hồ sơ thỏa thuận", "Việc của sự kiện"])
            form = journey.card_of(worker).locator("form.influence-task-add")
            plan(form, WORK_TITLE, WORK_DUE)
            started = monotonic()
            form.get_by_role("button", name="Thêm việc").press("Enter")
            first = named(worker, WORK_TITLE)
            expect(held(worker)).to_have_count(1)
            timing["steps"]["add_task_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(first.locator("h5")).to_have_text(WORK_TITLE + " · Cần làm")
            expect(first).to_contain_text("Người phụ trách: Tôi · Hạn: ")
            assert re.search(r"Hạn: 20/12/2026,? 09:30", first.inner_text()), first.inner_text()
            expect(first).to_contain_text("Phiên bản: 1 ·")
            expect(first.get_by_role("button", name="Ghi đã hoàn thành")).to_be_enabled()
            expect(worker.locator("#influence-notice")).to_have_text("Đã thêm việc: " + WORK_TITLE)
            expect(form.get_by_role("button", name="Thêm việc")).to_be_focused()
            audit(worker, first, "task-todo")

            # 2. A task whose deadline passed reads as overdue at the time of reading and stays a task to do.
            plan(form, WORK_LATE, WORK_PAST)
            form.get_by_role("button", name="Thêm việc").press("Enter")
            late = named(worker, WORK_LATE)
            expect(late.locator("h5")).to_have_text(WORK_LATE + " · Cần làm · quá hạn")
            expect(held(worker)).to_have_count(2)

            # 3. The staff member in charge changes from the version read; the other staff member is named by their code.
            reveal(first, ".influence-task-reassign")
            change = first.locator("form.influence-reassign")
            change.get_by_label("Người phụ trách").select_option("other")
            change.get_by_label("Mã nhân viên").fill(mate["id"])
            change.get_by_role("button", name="Lưu người phụ trách").press("Enter")
            expect(first).to_contain_text("Người phụ trách: mã " + mate["id"][:8])
            expect(first).to_contain_text("Phiên bản: 2 ·")
            expect(worker.locator("#influence-notice")).to_have_text("Đã đổi người phụ trách của việc: " + WORK_TITLE)
            expect(first.locator("h5")).to_be_focused()

            # 4. Another page of the same staff member still shows the second version: its finish is refused and the task is read again.
            second = open_desk(editor)
            journey.open_panel(second)
            stale = named(second, WORK_TITLE)
            expect(stale).to_contain_text("Phiên bản: 2 ·")
            reveal(first, ".influence-task-reassign")
            back = first.locator("form.influence-reassign")
            back.get_by_label("Người phụ trách").select_option(value=editor["id"])
            back.get_by_role("button", name="Lưu người phụ trách").press("Enter")
            expect(first).to_contain_text("Người phụ trách: Tôi")
            expect(first).to_contain_text("Phiên bản: 3 ·")
            started = monotonic()
            stale.get_by_role("button", name="Ghi đã hoàn thành").press("Enter")
            expect(second.locator("#influence-notice")).to_contain_text("changed")
            expect(stale).to_contain_text("Phiên bản: 3 ·")
            timing["steps"]["stale_finish_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(stale.get_by_role("button", name="Ghi đã hoàn thành")).to_be_focused()

            # 5. From what is current the task is finished once: no button and no change of the staff member in charge remain.
            started = monotonic()
            stale.get_by_role("button", name="Ghi đã hoàn thành").press("Enter")
            expect(stale.locator("h5")).to_have_text(WORK_TITLE + " · Đã hoàn thành")
            timing["steps"]["finish_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(stale).to_contain_text("Phiên bản: 4 ·")
            expect(stale.get_by_role("button")).to_have_count(0)
            expect(stale.locator(".influence-task-reassign")).to_have_count(0)
            expect(stale.locator("h5")).to_be_focused()
            audit(second, stale, "task-done")
            worker.close()
            second.close()

            # 6. The contact of the client reads the tasks after a reload and is offered neither a form nor a button.
            reader = open_desk(alice)
            journey.open_panel(reader)
            expect(held(reader)).to_have_count(2)
            seen = named(reader, WORK_TITLE)
            expect(seen.locator("h5")).to_have_text(WORK_TITLE + " · Đã hoàn thành")
            expect(seen).to_contain_text("Người phụ trách: mã " + editor["id"][:8])
            expect(journey.card_of(reader).locator(".influence-tasks")).to_contain_text(WORK_LATE + " · Cần làm · quá hạn")
            expect(journey.card_of(reader).locator(".influence-tasks form")).to_have_count(0)
            expect(journey.card_of(reader).locator(".influence-tasks button")).to_have_count(0)
            reader.close()

            # 7. The contact of the other client reads neither the brief nor its tasks.
            stranger = open_desk(bob)
            expect(stranger.locator("#influence-list article")).to_have_count(0)
            expect(stranger.locator("#influence-list")).not_to_contain_text(WORK_BRIEF)
            timing["browser"] = browser.version
            stranger.close()
            assert not problems, problems
        finally:
            browser.close()
    listed = api.get(place + "/tasks", headers=owner["headers"])
    assert listed.status_code == 200
    # Ordered by deadline: the task that is overdue first, the finished task after it.
    assert [(t["title"], t["status"], t["overdue"], t["version"], t["assignee_id"] == editor["id"], t["done_by"] == editor["id"]) for t in listed.json()] == [
        (WORK_LATE, "todo", True, 1, True, False), (WORK_TITLE, "done", False, 4, True, True)]
    (out / "browser-observations-tasks.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
'''
text = text + NEW
compile(text, str(path), "exec")
path.write_bytes(text.replace("\n", eol).encode("utf-8"))
print("journey of part four added; headings of the three older journeys name the fourth block")
