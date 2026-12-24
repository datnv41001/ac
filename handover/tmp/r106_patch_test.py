"""Run 106: add the journey of page part five (measured outcomes) to tests/browser_influence_execution.py and name the fifth block in the
four journeys already there. Counted substitutions; the line ending of the file is kept. Refuses to write when an anchor is not found
exactly as often as expected.
Usage: r106_patch_test.py <tests/browser_influence_execution.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
raw = path.read_bytes()
EOL = b"\r\n" if b"\r\n" in raw else b"\n"
text = raw.decode("utf-8").replace("\r\n", "\n")
for name in ("GAIN_BRIEF", "POST_ADDRESS", "RECEIPT_FILE", "RECEIPT_SHA", "GAIN_FIGURES", "OTHER_GAIN", "test_staff_declare_outcomes"):
    assert name not in text, name
SWAPS = [
    ("import json\n", "import hashlib\nimport json\n", 1),
    ('"Việc của sự kiện"])', '"Việc của sự kiện", "Đo lường kết quả"])', 4),
]
for old, new, count in SWAPS:
    assert text.count(old) == count, (old[:50], text.count(old), count)
    text = text.replace(old, new)
assert text.endswith('encoding="utf-8", newline="\\n")\n'), repr(text[-80:])
text += '''
# --- Part five of the page: measured outcomes ------------------------------------------------------------------------------------------
GAIN_BRIEF = "Autumn serum launch, measured outcomes"
POST_ADDRESS = "https://example.test/lananh/serum-launch"
RECEIPT_FILE = b"synthetic receipt: analytics export of the first post, 12 November 2026\\n"
RECEIPT_SHA = hashlib.sha256(RECEIPT_FILE).hexdigest()
GAIN_FIGURES = {"Tiếp cận": "12500", "Lượt xem": "30400", "Tương tác": "1800", "Chia sẻ lại": "240"}
OTHER_GAIN = {"Tiếp cận": "8000", "Lượt xem": "15000", "Tương tác": "900", "Chia sẻ lại": "75"}


@pytest.mark.parametrize("api", ["sqlite"])
def test_staff_declare_outcomes_and_reconcile_one_with_a_receipt_from_the_page(api, agency, tmp_path):
    """A staff member declares what two posts reached, about two prospects, with the source of the figures and its date; the totals
    are the server's. A receipt file chosen on the page gives the digest that reconciles one outcome once; a second page that still
    shows the declared outcome is refused and reads it again. The contact of the client reads the figures and the digest of the
    receipt after a reload, and is offered no form and no button."""
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    # A brief handed over before the page opens, with two prospects the staff researched.
    brief = create(api, base + PATH, owner, {"request_key": uuid4().hex, "client_id": next(iter(a["clients"])), "title": GAIN_BRIEF})
    place = base + PATH + "/" + brief["id"]
    create(api, place + "/items", owner, {"kind": "claim", "content": ITEM})
    item = api.get(place, headers=owner["headers"]).json()["items"][0]
    current = next(r for r in item["revisions"] if r["state"] == "current")
    create(api, place + "/items/" + item["id"] + "/approvals", alice, {"revision": current["revision"], "digest": current["digest"]})
    assert api.post(place + "/handover", headers=owner["headers"]).status_code == 200
    lan_anh = create(api, place + "/prospects", editor, PROSPECT | {"request_key": uuid4().hex})
    minh_quan = create(api, place + "/prospects", editor, OTHER | {"request_key": uuid4().hex})
    out = Path(os.getenv("AMC_INFLUENCE_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [[1440, 900], [820, 1000], [390, 844]], "themes": ["light", "dark"], "steps": {}}
    readings = []
    problems = []  # every uncaught error of a page of the journey; none is allowed
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            journey = tools(browser, origin, problems, out, readings, GAIN_BRIEF, owner["tenant"])
            open_desk, audit = journey.open_desk, journey.audit

            def held(page):
                return journey.card_of(page).locator(".influence-outcome")

            def named(page, about):
                return held(page).filter(has_text=about)

            def declare(form, about, figures):
                form.get_by_label("Về").select_option(value=about)
                form.get_by_label("Địa chỉ bài đăng").fill(POST_ADDRESS)
                form.get_by_label("Ngày đăng").fill("2026-11-05")
                for label, value in figures.items():
                    form.get_by_label(label, exact=True).fill(value)
                form.get_by_label("Nguồn số liệu").fill("Báo cáo phân tích của kênh")
                form.get_by_label("Ngày của nguồn").fill("2026-11-12")

            def open_proof(block):
                """Open the reconcile part of a block from the keyboard; one that is already open stays open."""
                if not block.locator(".influence-outcome-reconcile").evaluate("el => el.open"):
                    block.locator(".influence-outcome-reconcile summary").focus()
                    block.locator(".influence-outcome-reconcile summary").press("Enter")
                expect(block.locator(".influence-outcome-reconcile")).to_have_attribute("open", "")

            def prove(block):
                """A receipt file chosen on the block: the page writes the digest of the file into the field of the digest."""
                block.locator("form.influence-reconcile input[type=file]").set_input_files({"name": "receipt.txt", "mimeType": "text/plain", "buffer": RECEIPT_FILE})
                expect(block.get_by_label("Mã biên lai")).to_have_value(RECEIPT_SHA)

            # 1. A staff member declares what a post reached, about a prospect, with the source of the figures and its date.
            worker = open_desk(editor)
            journey.open_panel(worker)
            expect(held(worker)).to_have_count(0)
            expect(journey.card_of(worker).locator(".influence-outcomes")).to_contain_text("Chưa có kết quả đo nào.")
            expect(journey.card_of(worker).locator(".influence-outcome-totals")).to_contain_text("Đã đối soát: 0 kết quả")
            expect(journey.card_of(worker).locator(".influence-outcome-totals")).to_contain_text("Đã khai, chưa đối soát: 0 kết quả")
            expect(journey.card_of(worker).locator(".influence-part > h3")).to_have_text(["Ứng viên", "Bản thảo", "Hồ sơ thỏa thuận", "Việc của sự kiện", "Đo lường kết quả"])
            form = journey.card_of(worker).locator("form.influence-outcome-add")
            declare(form, lan_anh["id"], GAIN_FIGURES)
            started = monotonic()
            form.get_by_role("button", name="Ghi kết quả đo").press("Enter")
            lan = named(worker, "Ứng viên: " + NAME)
            expect(held(worker)).to_have_count(1)
            timing["steps"]["add_outcome_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(lan.locator("h5")).to_have_text("Ứng viên: " + NAME + " · Đã khai, chưa đối soát")
            # The figures read with the grouping of the language of the page; a date reads day, month, year.
            expect(lan).to_contain_text("Tiếp cận: 12.500 · Lượt xem: 30.400 · Tương tác: 1.800 · Chia sẻ lại: 240")
            expect(lan).to_contain_text("Bài đăng: " + POST_ADDRESS + " · Ngày đăng: 05/11/2026")
            expect(lan).to_contain_text("Nguồn số liệu: Báo cáo phân tích của kênh · Ngày của nguồn: 12/11/2026")
            expect(lan).to_contain_text("Phiên bản: 1 ·")
            expect(worker.locator("#influence-notice")).to_have_text("Đã ghi kết quả đo: Ứng viên: " + NAME)
            expect(form.get_by_role("button", name="Ghi kết quả đo")).to_be_focused()
            audit(worker, lan, "outcome-declared")

            # 2. A second outcome about the other prospect: the totals are the server's, added when they are read.
            declare(form, minh_quan["id"], OTHER_GAIN)
            form.get_by_role("button", name="Ghi kết quả đo").press("Enter")
            quan = named(worker, "Ứng viên: " + SECOND)
            expect(quan.locator("h5")).to_have_text("Ứng viên: " + SECOND + " · Đã khai, chưa đối soát")
            expect(held(worker)).to_have_count(2)
            expect(journey.card_of(worker).locator(".influence-outcome-totals")).to_contain_text(
                "Đã khai, chưa đối soát: 2 kết quả · tiếp cận 20.500, lượt xem 45.400, tương tác 2.700, chia sẻ lại 315")

            # 3. A second page of the same staff member still shows the first outcome as declared.
            other = open_desk(editor)
            journey.open_panel(other)
            stale = named(other, "Ứng viên: " + NAME)
            expect(stale).to_contain_text("Phiên bản: 1 ·")

            # 4. The receipt file chosen on the first page gives its digest; the outcome is reconciled once from the version read.
            open_proof(lan)
            prove(lan)
            started = monotonic()
            lan.get_by_role("button", name="Ghi đã đối soát").press("Enter")
            expect(lan.locator("h5")).to_have_text("Ứng viên: " + NAME + " · Đã đối soát")
            timing["steps"]["reconcile_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(lan).to_contain_text("Mã biên lai: " + RECEIPT_SHA)
            expect(lan).to_contain_text("Phiên bản: 2 ·")
            expect(lan.get_by_role("button")).to_have_count(0)
            expect(worker.locator("#influence-notice")).to_have_text("Đã đối soát kết quả đo: Ứng viên: " + NAME)
            expect(lan.locator("h5")).to_be_focused()

            # 5. The second page still offers the reconcile of the first version: it is refused and the outcome is read again.
            open_proof(stale)
            prove(stale)
            started = monotonic()
            stale.get_by_role("button", name="Ghi đã đối soát").press("Enter")
            expect(other.locator("#influence-notice")).to_contain_text("already reconciled")
            expect(stale.locator("h5")).to_have_text("Ứng viên: " + NAME + " · Đã đối soát")
            timing["steps"]["stale_reconcile_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(stale).to_contain_text("Phiên bản: 2 ·")
            expect(stale.get_by_role("button")).to_have_count(0)
            expect(stale.locator("h5")).to_be_focused()

            # 6. The totals follow: one outcome reconciled, one still declared.
            expect(journey.card_of(worker).locator(".influence-outcome-totals")).to_contain_text(
                "Đã đối soát: 1 kết quả · tiếp cận 12.500, lượt xem 30.400, tương tác 1.800, chia sẻ lại 240")
            expect(journey.card_of(worker).locator(".influence-outcome-totals")).to_contain_text(
                "Đã khai, chưa đối soát: 1 kết quả · tiếp cận 8.000, lượt xem 15.000, tương tác 900, chia sẻ lại 75")
            audit(worker, lan, "outcome-reconciled")
            worker.close()
            other.close()

            # 7. The contact of the client reads the figures, the totals and the digest of the receipt after a reload, and is
            #    offered neither a form nor a button.
            reader = open_desk(alice)
            journey.open_panel(reader)
            expect(held(reader)).to_have_count(2)
            seen = named(reader, "Ứng viên: " + NAME)
            expect(seen.locator("h5")).to_have_text("Ứng viên: " + NAME + " · Đã đối soát")
            expect(seen).to_contain_text("Mã biên lai: " + RECEIPT_SHA)
            expect(journey.card_of(reader).locator(".influence-outcome-totals")).to_contain_text("Đã đối soát: 1 kết quả")
            expect(journey.card_of(reader).locator(".influence-outcomes form")).to_have_count(0)
            expect(journey.card_of(reader).locator(".influence-outcomes button")).to_have_count(0)
            reader.close()

            # 8. The contact of the other client reads neither the brief nor its outcomes.
            stranger = open_desk(bob)
            expect(stranger.locator("#influence-list article")).to_have_count(0)
            expect(stranger.locator("#influence-list")).not_to_contain_text(GAIN_BRIEF)
            timing["browser"] = browser.version
            stranger.close()
            assert not problems, problems
        finally:
            browser.close()
    listed = api.get(place + "/outcomes", headers=owner["headers"])
    assert listed.status_code == 200
    assert sorted(o["prospect_id"] for o in listed.json()) == sorted([lan_anh["id"], minh_quan["id"]])
    assert {(o["status"], o["version"], o["reach"], o["receipt_digest"]) for o in listed.json()} == {("reconciled", 2, 12500, RECEIPT_SHA), ("declared", 1, 8000, None)}
    summary = api.get(place + "/outcomes/summary", headers=owner["headers"]).json()
    assert (summary["reconciled"]["count"], summary["reconciled"]["reach"], summary["declared"]["count"], summary["declared"]["reach"]) == (1, 12500, 1, 8000)
    (out / "browser-observations-outcomes.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8", newline="\\n")
'''
path.write_bytes(text.replace("\n", EOL.decode()).encode("utf-8"))
compile(text, str(path), "exec")
print("test patched: 2 substitutions, journey appended; EOL", "CRLF" if EOL == b"\r\n" else "LF")
