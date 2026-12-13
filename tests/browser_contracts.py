"""AD-58 (part two): the commercial contracts, numbered annexes and deterministic printable view page (#/contracts),
walked in Chromium by a staff editor, a client contact, a read-only staff viewer, the contact of another client and
the owner of another tenant.

The editor creates a contract from a signed SOW, edits the draft by digest, sends it, and creates/terminates an internal
draft before sending. The client contact has no create form, sees only their own sent contract (never drafts, never
terminated-before-sent drafts, never another client's contracts), signs the contract by digest from the keyboard, then
after staff add two annexes and withdraw the second, signs Annex 1 by digest and opens the deterministic printable
document (which includes Annex 1 and excludes Annex 2). Staff then terminate the active contract. Audited at 1440 px,
820 px and 390 px, light and dark, all from the keyboard."""
import json
import os
from pathlib import Path
from time import monotonic
from uuid import uuid4

import pytest
from playwright.sync_api import Error, expect, sync_playwright

from agency_fixtures import account, create, invite_member
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion

SOWS, CONTRACTS = "/commercial/sows", "/commercial/contracts"
CONTRACT_MAIN = "Hợp đồng khung dịch vụ Q2"
CONTRACT_DRAFT = "Hợp đồng nháp nội bộ"
CONTRACT_TERM_DRAFT = "Hợp đồng chấm dứt khi còn nháp"
CONTRACT_FOREIGN = "Hợp đồng của khách khác"
ANNEX_ONE = "Phụ lục bổ sung chiến dịch tháng 6"
ANNEX_TWO = "Phụ lục rút lại"
VIEWPORTS = ((1440, 900), (820, 1000), (390, 844))


def enter(page, actor):
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(actor["email"])
    password = login.get_by_label("Mật khẩu")
    password.fill(actor["password"])
    password.press("Enter")


def sign_in(page, origin, actor, workspace):
    page.goto(origin + "/?workspace=" + workspace + "#/contracts")
    enter(page, actor)


def settled(page, stage):
    try:
        page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')", timeout=5000)
    except Error:
        left = page.evaluate("""() => document.getAnimations().filter(a => a.playState !== 'finished').map(a => ({name: a.animationName || a.transitionProperty,
            state: a.playState, target: a.effect?.target?.tagName + '#' + a.effect?.target?.id + '.' + a.effect?.target?.className,
            time: String(a.currentTime)}))""")
        raise AssertionError(f"{stage} {page.viewport_size}: animations left in the document: {left}") from None


def sideways(page):
    return page.evaluate("""() => [...document.querySelectorAll('#contract-desk *')]
        .filter(el => el.getBoundingClientRect().right > innerWidth + 1)
        .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right).slice(0, 5)
        .map(el => el.tagName + '.' + el.className + ' right=' + Math.round(el.getBoundingClientRect().right))""")


def audit(page, stage, out, readings):
    desk = page.locator("#contract-desk")
    page.locator("#contract-title").scroll_into_view_if_needed()
    for width, height in VIEWPORTS:
        page.set_viewport_size({"width": width, "height": height})
        for mode in ("light", "dark"):
            page.emulate_media(color_scheme=mode, reduced_motion="reduce")
            expect(page.locator("html")).to_have_attribute("data-theme", mode)
            settled(page, stage)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width, mode, sideways(page))
            assert desk.evaluate("el => el.scrollWidth <= el.clientWidth+1"), (stage, width, mode, sideways(page))
            report = contrast(page, "#contract-desk", f"{stage}-{width}-{mode}")
            assert not report["failed"] and not report["unresolved"], (stage, width, mode, report)
            assert not no_motion(page)
            readings.append({"stage": stage, "viewport": [width, height], "theme": mode, "text_samples": report["checked"],
                             "minimum_ratio": report["minimum_ratio"], "contrast_failures": 0, "unresolved": 0, "running_motion": 0,
                             "reflow": True})
            desk.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")


def seed_signed_sow(api, base, staff_actor, client_actor, client_id, title="SOW Q2", price="12000000.00"):
    sow = create(api, base + SOWS, staff_actor, {
        "request_key": uuid4().hex, "client_id": client_id, "title": title,
        "price_amount": price, "currency": "VND", "scope": "Landing page và nội dung chuyển đổi",
    })
    rev = sow["revisions"][0]
    assert api.post(f"{base}{SOWS}/{sow['id']}/signoffs", headers=client_actor["headers"],
                    json={"revision": rev["revision"], "digest": rev["digest"]}).status_code == 201
    return sow


def contract_card(page, title):
    return page.locator("#contract-list article.contract-card").filter(has_text=title)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_staff_manage_contracts_annexes_and_printable_while_client_signs_from_keyboard(api, agency, tmp_path):
    owner, base, ((alice, a), (bob, b)) = agency
    client_a, client_b = next(iter(a["clients"])), next(iter(b["clients"]))
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    sow_a = seed_signed_sow(api, base, editor, alice, client_a, title="SOW Khách A", price="12000000.00")
    sow_b = seed_signed_sow(api, base, editor, bob, client_b, title="SOW Khách B", price="9000000.00")
    out = Path(os.getenv("AMC_CONTRACT_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [list(size) for size in VIEWPORTS], "themes": ["light", "dark"], "steps": {}}
    readings = []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            # 1. Staff editor opens #/contracts, creates a draft contract from signed SOW A, edits it by digest, sends it,
            #    and seeds a draft, a terminated-before-sent draft, and a sent contract for Client B.
            worker = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(worker, origin, editor, owner["tenant"])
            desk = worker.locator("#contract-desk")
            expect(worker.locator("#contract-title")).to_be_visible(timeout=20000)
            expect(worker.locator('[data-route="contracts"]')).to_have_attribute("aria-current", "page")
            expect(desk.locator("#contract-list")).to_have_text("Chưa có hợp đồng nào.")

            desk.locator("#contract-new summary").focus()
            desk.locator("#contract-new summary").press("Enter")
            cform = desk.locator("#contract-form")
            cform.locator('[data-field="sow"]').select_option(sow_a["id"])
            cform.locator('[data-field="title"]').fill(CONTRACT_MAIN)
            cform.locator('[data-field="effective_from"]').fill("2026-04-01")
            cform.locator('[data-field="effective_until"]').fill("2026-09-30")
            cform.locator('[data-field="terms_body"]').fill("Điều khoản chung sandbox đợt một.")
            started = monotonic()
            cform.get_by_role("button", name="Lập hợp đồng nháp").press("Enter")
            main_card = contract_card(worker, CONTRACT_MAIN)
            expect(main_card).to_have_count(1)
            timing["steps"]["create_contract_ms"] = round((monotonic() - started) * 1000)
            expect(main_card).to_contain_text("Trạng thái: Nháp")
            expect(main_card).to_contain_text("Tổng hiệu lực: 12.000.000,00 VND")

            # Edit draft by digest, then send it.
            main_card.locator(".contract-edit summary").focus()
            main_card.locator(".contract-edit summary").press("Enter")
            main_card.locator('.contract-edit [data-field="terms_body"]').fill("Điều khoản chung sandbox đã rà soát.")
            main_card.locator(".contract-edit").get_by_role("button", name="Lưu thay đổi hợp đồng").press("Enter")
            expect(main_card).to_contain_text("Điều khoản chung sandbox đã rà soát.")

            started = monotonic()
            main_card.get_by_role("button", name="Gửi hợp đồng").press("Enter")
            expect(main_card).to_contain_text("Trạng thái: Đã gửi")
            timing["steps"]["send_contract_ms"] = round((monotonic() - started) * 1000)
            expect(main_card.locator(".contract-edit")).to_have_count(0)

            # Seed internal draft, draft terminated before sending, and Client B's sent contract.
            create(api, base + CONTRACTS, editor, {
                "request_key": uuid4().hex, "sow_id": sow_a["id"], "title": CONTRACT_DRAFT,
                "terms_body": "Bản nháp nội bộ.", "effective_from": "2026-04-01", "effective_until": None,
            })
            td = create(api, base + CONTRACTS, editor, {
                "request_key": uuid4().hex, "sow_id": sow_a["id"], "title": CONTRACT_TERM_DRAFT,
                "terms_body": "Bản nháp hủy nội bộ.", "effective_from": "2026-04-01", "effective_until": None,
            })
            assert api.post(f"{base}{CONTRACTS}/{td['id']}/terminate", headers=editor["headers"]).status_code == 200
            fb = create(api, base + CONTRACTS, editor, {
                "request_key": uuid4().hex, "sow_id": sow_b["id"], "title": CONTRACT_FOREIGN,
                "terms_body": "Điều khoản khách B.", "effective_from": "2026-04-01", "effective_until": None,
            })
            assert api.post(f"{base}{CONTRACTS}/{fb['id']}/send", headers=editor["headers"]).status_code == 200
            desk.get_by_role("button", name="Đọc lại").press("Enter")
            expect(desk.locator("#contract-list article.contract-card")).to_have_count(4)
            audit(worker, "contracts-staff", out, readings)
            worker.close()

            # 2. Client contact Alice sees ONLY CONTRACT_MAIN (never drafts, never terminated-before-sent, never Client B).
            reader = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(reader, origin, alice, owner["tenant"])
            expect(reader.locator("#contract-title")).to_be_visible(timeout=20000)
            expect(reader.locator("#contract-new")).to_be_hidden()
            expect(reader.locator("#contract-list article.contract-card")).to_have_count(1)
            expect(reader.locator("#contract-list")).to_contain_text(CONTRACT_MAIN)
            expect(reader.locator("#contract-list")).not_to_contain_text(CONTRACT_DRAFT)
            expect(reader.locator("#contract-list")).not_to_contain_text(CONTRACT_TERM_DRAFT)
            expect(reader.locator("#contract-list")).not_to_contain_text(CONTRACT_FOREIGN)
            audit(reader, "contracts-client-sent", out, readings)

            # Alice signs CONTRACT_MAIN by digest from keyboard.
            acard = contract_card(reader, CONTRACT_MAIN)
            digest_len = acard.evaluate("el => (el.textContent.match(/[0-9a-f]{64}/) || [''])[0].length")
            assert digest_len == 64, digest_len
            sbox = acard.locator(".contract-sign").get_by_role("checkbox")
            sbox.focus()
            sbox.press("Space")
            started = monotonic()
            acard.locator(".contract-sign").get_by_role("button", name="Ký hợp đồng").press("Enter")
            expect(acard).to_contain_text("Trạng thái: Đang hiệu lực")
            timing["steps"]["client_sign_contract_ms"] = round((monotonic() - started) * 1000)
            expect(acard.locator(".contract-sign")).to_have_count(0)

            # Reload and re-sign-in confirms persistence.
            reader.reload()
            expect(reader.locator("#login-form")).to_be_visible()
            enter(reader, alice)
            expect(reader.locator("#contract-title")).to_be_visible(timeout=20000)
            expect(contract_card(reader, CONTRACT_MAIN)).to_contain_text("Trạng thái: Đang hiệu lực")
            reader.close()

            # 3. Editor adds Annex 1 (+2.000.000 VND) and Annex 2 (+1.000.000 VND), then withdraws Annex 2.
            worker2 = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(worker2, origin, editor, owner["tenant"])
            expect(worker2.locator("#contract-title")).to_be_visible(timeout=20000)
            wcard = contract_card(worker2, CONTRACT_MAIN)
            for title, summary, delta in (
                (ANNEX_ONE, "Thêm 2 bài PR và tối ưu trang đích.", "2000000"),
                (ANNEX_TWO, "Đề xuất thử nghiệm đã hủy.", "1000000"),
            ):
                wcard.locator(".contract-annex-new summary").focus()
                wcard.locator(".contract-annex-new summary").press("Enter")
                aform = wcard.locator(".contract-annex-new form")
                aform.locator('[data-field="title"]').fill(title)
                aform.locator('[data-field="price_delta"]').fill(delta)
                aform.locator('[data-field="change_summary"]').fill(summary)
                aform.get_by_role("button", name="Thêm phụ lục").press("Enter")
                expect(wcard.locator(".contract-annex-item").filter(has_text=title)).to_have_count(1)
            a2 = wcard.locator(".contract-annex-item").filter(has_text=ANNEX_TWO)
            a2.locator(".annex-withdraw summary").focus()
            a2.locator(".annex-withdraw summary").press("Enter")
            wbox = a2.locator(".annex-withdraw").get_by_role("checkbox")
            wbox.focus()
            wbox.press("Space")
            a2.locator(".annex-withdraw").get_by_role("button", name="Xác nhận rút phụ lục").press("Enter")
            expect(wcard.locator(".contract-annex-item").filter(has_text=ANNEX_TWO)).to_contain_text("Đã rút")
            worker2.close()

            # 4. Alice signs Annex 1 by digest, checks updated effective total and deterministic printable view.
            reader2 = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(reader2, origin, alice, owner["tenant"])
            expect(reader2.locator("#contract-title")).to_be_visible(timeout=20000)
            rcard = contract_card(reader2, CONTRACT_MAIN)
            a1 = rcard.locator(".contract-annex-item").filter(has_text=ANNEX_ONE)
            abox = a1.locator(".annex-sign").get_by_role("checkbox")
            abox.focus()
            abox.press("Space")
            started = monotonic()
            a1.locator(".annex-sign").get_by_role("button", name="Ký phụ lục").press("Enter")
            expect(rcard).to_contain_text("Tổng hiệu lực: 14.000.000,00 VND")
            timing["steps"]["client_sign_annex_ms"] = round((monotonic() - started) * 1000)
            expect(rcard.locator(".contract-annex-item").filter(has_text=ANNEX_ONE)).to_contain_text("Đã ký")
            expect(rcard.locator(".contract-annex-item").filter(has_text=ANNEX_TWO).locator(".annex-sign")).to_have_count(0)

            started = monotonic()
            rcard.get_by_role("button", name="Xem bản in").press("Enter")
            printable = rcard.locator("pre.contract-printable")
            expect(printable).to_be_visible()
            timing["steps"]["printable_ms"] = round((monotonic() - started) * 1000)
            expect(printable).to_contain_text(f"CONTRACT: {CONTRACT_MAIN}")
            expect(printable).to_contain_text(f"Annex 1: {ANNEX_ONE}")
            expect(printable).to_contain_text("Effective Total: 14000000.00 VND")
            expect(printable).not_to_contain_text(ANNEX_TWO)
            audit(reader2, "contracts-client-printable", out, readings)
            reader2.close()

            # 5. Editor terminates the active contract; add-annex form disappears.
            worker3 = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(worker3, origin, editor, owner["tenant"])
            expect(worker3.locator("#contract-title")).to_be_visible(timeout=20000)
            tcard = contract_card(worker3, CONTRACT_MAIN)
            tcard.locator(".contract-terminate summary").focus()
            tcard.locator(".contract-terminate summary").press("Enter")
            tbox = tcard.locator(".contract-terminate").get_by_role("checkbox")
            tbox.focus()
            tbox.press("Space")
            tcard.locator(".contract-terminate").get_by_role("button", name="Xác nhận chấm dứt").press("Enter")
            expect(tcard).to_contain_text("Trạng thái: Đã chấm dứt")
            expect(tcard.locator(".contract-annex-new")).to_have_count(0)
            worker3.close()
        finally:
            browser.close()
    timing["readings"] = readings
    (out / "browser-contracts-observations.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_viewer_reads_only_and_other_client_or_tenant_reads_nothing_of_the_first(api, agency):
    owner, base, ((alice, a), (bob, b)) = agency
    client_a, client_b = next(iter(a["clients"])), next(iter(b["clients"]))
    viewer = account(api, "Viewer")
    invite_member(api, base, owner["headers"], viewer["headers"], email=viewer["email"], role="viewer")
    stranger = account(api, "Stranger")
    sow_a = seed_signed_sow(api, base, owner, alice, client_a, title="SOW A")
    sow_b = seed_signed_sow(api, base, owner, bob, client_b, title="SOW B")
    ca = create(api, base + CONTRACTS, owner, {
        "request_key": uuid4().hex, "sow_id": sow_a["id"], "title": CONTRACT_MAIN,
        "terms_body": "Điều khoản A.", "effective_from": "2026-04-01", "effective_until": None,
    })
    assert api.post(f"{base}{CONTRACTS}/{ca['id']}/send", headers=owner["headers"]).status_code == 200
    cb = create(api, base + CONTRACTS, owner, {
        "request_key": uuid4().hex, "sow_id": sow_b["id"], "title": CONTRACT_FOREIGN,
        "terms_body": "Điều khoản B.", "effective_from": "2026-04-01", "effective_until": None,
    })
    assert api.post(f"{base}{CONTRACTS}/{cb['id']}/send", headers=owner["headers"]).status_code == 200
    assert api.post(f"{base}{CONTRACTS}/{ca['id']}/terminate", headers=viewer["headers"]).status_code == 404
    assert api.get(f"{base}{CONTRACTS}/{ca['id']}", headers=stranger["headers"]).status_code == 404

    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            # Viewer reads both contracts and opens printable, sees no write controls.
            vp = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(vp, origin, viewer, owner["tenant"])
            expect(vp.locator("#contract-title")).to_be_visible(timeout=20000)
            expect(vp.locator("#contract-new")).to_be_hidden()
            expect(vp.locator("#contract-list article.contract-card")).to_have_count(2)
            expect(vp.locator("#contract-list .contract-edit")).to_have_count(0)
            expect(vp.locator("#contract-list .contract-terminate")).to_have_count(0)
            contract_card(vp, CONTRACT_MAIN).get_by_role("button", name="Xem bản in").press("Enter")
            expect(contract_card(vp, CONTRACT_MAIN).locator("pre.contract-printable")).to_contain_text(CONTRACT_MAIN)
            vp.close()

            # Client B sees only CONTRACT_FOREIGN.
            bp = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(bp, origin, bob, owner["tenant"])
            expect(bp.locator("#contract-title")).to_be_visible(timeout=20000)
            expect(bp.locator("#contract-list article.contract-card")).to_have_count(1)
            expect(bp.locator("#contract-list")).to_contain_text(CONTRACT_FOREIGN)
            expect(bp.locator("#contract-list")).not_to_contain_text(CONTRACT_MAIN)
            bp.close()

            # Other tenant sees nothing of the first tenant.
            sp = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(sp, origin, stranger, stranger["tenant"])
            expect(sp.locator("#contract-title")).to_be_visible(timeout=20000)
            expect(sp.locator("#contract-list")).to_have_text("Chưa có hợp đồng nào.")
            sp.close()
        finally:
            browser.close()
