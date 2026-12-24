"""Run 110: add the withdrawal step to the measurement journey of the influence page (test first: it is red on the page of today).
Each replacement must hit exactly once. Usage: r110_patch_test.py <repo>"""
import py_compile
import subprocess
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "tests" / "browser_influence_execution.py"
raw = path.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
text = raw.decode("utf-8").replace("\r\n", "\n")
EDITS = [
    # constants of the journey
    ('OTHER_GAIN = {"Tiếp cận": "8000", "Lượt xem": "15000", "Tương tác": "900", "Chia sẻ lại": "75"}\n',
     'OTHER_GAIN = {"Tiếp cận": "8000", "Lượt xem": "15000", "Tương tác": "900", "Chia sẻ lại": "75"}\n'
     'AGAIN_GAIN = {"Tiếp cận": "6000", "Lượt xem": "11000", "Tương tác": "700", "Chia sẻ lại": "60"}\n'
     'WITHDRAW_REASON = "Số liệu của bài đăng này gõ nhầm từ báo cáo của tháng khác"\n'),
    # the docstring of the journey
    ('    receipt after a reload, and is offered no form and no button."""\n',
     '    receipt after a reload, and is offered no form and no button. An outcome recorded wrong is withdrawn with a reason from the\n'
     '    keyboard; a second page that still shows it declared is refused and reads it again; the outcome is declared again."""\n'),
    # the helper that opens the withdraw part from the keyboard
    ('                expect(block.get_by_label("Mã biên lai")).to_have_value(RECEIPT_SHA)\n\n',
     '                expect(block.get_by_label("Mã biên lai")).to_have_value(RECEIPT_SHA)\n\n'
     '            def open_undo(block):\n'
     '                """Open the withdraw part of a block from the keyboard; one that is already open stays open."""\n'
     '                if not block.locator(".influence-outcome-withdraw").evaluate("el => el.open"):\n'
     '                    block.locator(".influence-outcome-withdraw summary").focus()\n'
     '                    block.locator(".influence-outcome-withdraw summary").press("Enter")\n'
     '                expect(block.locator(".influence-outcome-withdraw")).to_have_attribute("open", "")\n\n'),
    # steps 7 to 9 (withdraw, stale page, declare again) between the reconcile and the client
    ('            audit(worker, lan, "outcome-reconciled")\n'
     '            worker.close()\n'
     '            other.close()\n\n'
     '            # 7. The contact of the client reads the figures, the totals and the digest of the receipt after a reload, and is\n'
     '            #    offered neither a form nor a button.\n'
     '            reader = open_desk(alice)\n'
     '            journey.open_panel(reader)\n'
     '            expect(held(reader)).to_have_count(2)\n',
     '            audit(worker, lan, "outcome-reconciled")\n'
     '            # The reconciled outcome takes no change: it offers no withdraw part.\n'
     '            expect(lan.locator(".influence-outcome-withdraw")).to_have_count(0)\n\n'
     '            # 7. The second outcome, recorded wrong, is withdrawn with a reason from the keyboard: the card reads «Đã rút lại»\n'
     '            #    with the reason, offers no button, and the declared total falls to nothing.\n'
     '            expect(quan.locator(".influence-outcome-withdraw")).to_have_count(1)\n'
     '            open_undo(quan)\n'
     '            quan.get_by_label("Lý do rút lại").fill(WITHDRAW_REASON)\n'
     '            started = monotonic()\n'
     '            quan.locator("form.influence-withdraw button").press("Enter")\n'
     '            expect(quan.locator("h5")).to_have_text("Ứng viên: " + SECOND + " · Đã rút lại")\n'
     '            timing["steps"]["withdraw_to_card_ms"] = round((monotonic() - started) * 1000)\n'
     '            expect(quan).to_contain_text("Lý do: " + WITHDRAW_REASON)\n'
     '            expect(quan).to_contain_text("bởi " + editor["id"][:8])\n'
     '            expect(quan).to_contain_text("Phiên bản: 2 ·")\n'
     '            expect(quan.get_by_role("button")).to_have_count(0)\n'
     '            expect(worker.locator("#influence-notice")).to_have_text("Đã rút lại kết quả đo: Ứng viên: " + SECOND)\n'
     '            expect(quan.locator("h5")).to_be_focused()\n'
     '            expect(journey.card_of(worker).locator(".influence-outcome-totals")).to_contain_text(\n'
     '                "Đã khai, chưa đối soát: 0 kết quả · tiếp cận 0, lượt xem 0, tương tác 0, chia sẻ lại 0")\n'
     '            audit(worker, quan, "outcome-withdrawn")\n\n'
     '            # 8. The second page still offers the withdrawal of the first version: it is refused and the outcome is read again.\n'
     '            old = named(other, "Ứng viên: " + SECOND)\n'
     '            open_undo(old)\n'
     '            old.get_by_label("Lý do rút lại").fill("Lý do của trang còn giữ phiên bản cũ")\n'
     '            started = monotonic()\n'
     '            old.locator("form.influence-withdraw button").press("Enter")\n'
     '            expect(other.locator("#influence-notice")).to_contain_text("already withdrawn")\n'
     '            expect(old.locator("h5")).to_have_text("Ứng viên: " + SECOND + " · Đã rút lại")\n'
     '            timing["steps"]["stale_withdraw_to_card_ms"] = round((monotonic() - started) * 1000)\n'
     '            expect(old).to_contain_text("Phiên bản: 2 ·")\n'
     '            expect(old.get_by_role("button")).to_have_count(0)\n'
     '            expect(old.locator("h5")).to_be_focused()\n\n'
     '            # 9. The outcome is declared again about the same prospect: three cards — declared, reconciled and withdrawn.\n'
     '            declare(form, minh_quan["id"], AGAIN_GAIN)\n'
     '            form.get_by_role("button", name="Ghi kết quả đo").press("Enter")\n'
     '            expect(held(worker)).to_have_count(3)\n'
     '            again = worker.locator(\'.influence-outcome[data-status="declared"]\')\n'
     '            expect(again).to_have_count(1)\n'
     '            expect(again.locator("h5")).to_have_text("Ứng viên: " + SECOND + " · Đã khai, chưa đối soát")\n'
     '            expect(again).to_contain_text("Phiên bản: 1 ·")\n'
     '            expect(worker.locator("#influence-notice")).to_have_text("Đã ghi kết quả đo: Ứng viên: " + SECOND)\n'
     '            expect(form.get_by_role("button", name="Ghi kết quả đo")).to_be_focused()\n'
     '            expect(journey.card_of(worker).locator(".influence-outcome-totals")).to_contain_text(\n'
     '                "Đã khai, chưa đối soát: 1 kết quả · tiếp cận 6.000, lượt xem 11.000, tương tác 700, chia sẻ lại 60")\n'
     '            worker.close()\n'
     '            other.close()\n\n'
     '            # 10. The contact of the client reads the figures, the totals, the digest of the receipt and the withdrawn card after\n'
     '            #     a reload, and is offered neither a form nor a button.\n'
     '            reader = open_desk(alice)\n'
     '            journey.open_panel(reader)\n'
     '            expect(held(reader)).to_have_count(3)\n'),
    ('            expect(seen).to_contain_text("Mã biên lai: " + RECEIPT_SHA)\n'
     '            expect(journey.card_of(reader).locator(".influence-outcome-totals")).to_contain_text("Đã đối soát: 1 kết quả")\n',
     '            expect(seen).to_contain_text("Mã biên lai: " + RECEIPT_SHA)\n'
     '            pulled = reader.locator(\'.influence-outcome[data-status="withdrawn"]\')\n'
     '            expect(pulled).to_have_count(1)\n'
     '            expect(pulled.locator("h5")).to_have_text("Ứng viên: " + SECOND + " · Đã rút lại")\n'
     '            expect(pulled).to_contain_text("Lý do: " + WITHDRAW_REASON)\n'
     '            expect(journey.card_of(reader).locator(".influence-outcome-totals")).to_contain_text("Đã đối soát: 1 kết quả")\n'
     '            expect(journey.card_of(reader).locator(".influence-outcome-totals")).to_contain_text("Đã khai, chưa đối soát: 1 kết quả")\n'),
    ('            # 8. The contact of the other client reads neither the brief nor its outcomes.\n', '            # 11. The contact of the other client reads neither the brief nor its outcomes.\n'),
    # what the server holds at the end
    ('    assert sorted(o["prospect_id"] for o in listed.json()) == sorted([lan_anh["id"], minh_quan["id"]])\n'
     '    assert {(o["status"], o["version"], o["reach"], o["receipt_digest"]) for o in listed.json()} == {("reconciled", 2, 12500, RECEIPT_SHA), ("declared", 1, 8000, None)}\n'
     '    summary = api.get(place + "/outcomes/summary", headers=owner["headers"]).json()\n'
     '    assert (summary["reconciled"]["count"], summary["reconciled"]["reach"], summary["declared"]["count"], summary["declared"]["reach"]) == (1, 12500, 1, 8000)\n',
     '    assert sorted(o["prospect_id"] for o in listed.json()) == sorted([lan_anh["id"], minh_quan["id"], minh_quan["id"]])\n'
     '    states = {(o["status"], o["version"], o["reach"], o["receipt_digest"]) for o in listed.json()}\n'
     '    assert states == {("reconciled", 2, 12500, RECEIPT_SHA), ("withdrawn", 2, 8000, None), ("declared", 1, 6000, None)}, states\n'
     '    withdrawn = next(o for o in listed.json() if o["status"] == "withdrawn")\n'
     '    assert (withdrawn["withdraw_reason"], withdrawn["withdrawn_by"]) == (WITHDRAW_REASON, editor["id"])\n'
     '    summary = api.get(place + "/outcomes/summary", headers=owner["headers"]).json()\n'
     '    assert (summary["reconciled"]["count"], summary["reconciled"]["reach"], summary["declared"]["count"], summary["declared"]["reach"]) == (1, 12500, 1, 6000)\n'),
]
for old, new in EDITS:
    assert text.count(old) == 1, (text.count(old), old[:80])
    text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.replace("\n", eol).encode("utf-8"))
print("patched", len(EDITS), "places; compiles")
