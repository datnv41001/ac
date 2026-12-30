"""V2-M06. Independent approval, resilient drafts and a separately reconciled opening forecast."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from test_channel_editions import workforce as workforce_fixture
from test_rfq_quotes import OWNER, ROUTE, sqlite_quotes
from test_claim_desk import reader
from test_revops import advance_month
from test_rfq_aftercare import settle, win

workforce = workforce_fixture


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_opening_forecast_approval_and_next_month_actuals(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "forecast"
    out.mkdir(parents=True, exist_ok=True)
    views, timings, errors = [], {}, []

    def capture(page, stage, selector):
        section = page.locator(selector)
        for width, height in ((1440, 900), (820, 1180), (390, 844), (320, 740)):
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                section.evaluate("e => e.scrollIntoView({block:'center'})")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                assert section.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                for control in section.locator("summary,button:visible,input:visible,select:visible").all():
                    assert control.bounding_box()["height"] >= 44
                label = f"{stage}-{width}-{theme}"
                audit = contrast(page, selector, label)
                assert not audit["failed"] and not audit["unresolved"], audit
                assert not no_motion(page)
                views.append(dict(stage=stage, width=width, height=height, theme=theme,
                                  checked=audit["checked"], minimum_ratio=audit["minimum_ratio"]))
                # Fit tall panels only after measuring the real viewport, so fixed navigation cannot obscure a card.
                height_needed = max(height, section.evaluate("e => e.offsetHeight + 40"))
                page.set_viewport_size({"width": width, "height": height_needed})
                section.screenshot(path=out / f"{label}.png", animations="disabled")
                page.set_viewport_size({"width": width, "height": height})

    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        root = base + "/campaigns/" + plan["campaign_id"]
        desk, report, path = root + "/business-desk", root + "/revops", root + "/revops/forecast"
        admin = reader(api, owner, "admin")
        admin2 = reader(api, owner, "admin")
        win(api, owner, sales, base, plan, first)
        target = "#desk-forecast"

        def enter(page, actor, role):
            form = page.locator("#login-form")
            form.get_by_label("Email").fill(actor["email"])
            form.get_by_label("Mật khẩu").fill(actor["password"])
            form.get_by_label("Mật khẩu").press("Enter")
            panel = page.locator("#campaign-role-desk")
            if role is None:
                panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
                expect(panel.locator("#desk-notice")).to_contain_text("chưa được giao vai trò")
                return
            with page.expect_response(lambda r: r.url.endswith(desk + "/" + role + "/inbox")):
                panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
            expect(panel.get_by_label("Vai trò đang làm việc")).to_have_value(role)

        with monkeypatch.context() as clock, local_api() as origin, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                def workspace(actor, role):
                    page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
                    if actor is operator:
                        page.on("request", lambda req: errors.append("team requested finance") if report in req.url else None)
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                    enter(page, actor, role)
                    return page

                def read(page, state, revision, *, refresh=False):
                    box = page.locator(target)
                    started = monotonic()
                    with page.expect_response(lambda r: r.url.endswith(path) and r.request.method == "GET") as received:
                        if refresh:
                            box.get_by_role("button", name="Đọc lại dự báo").press("Enter")
                        else:
                            box.locator(":scope > summary").press("Enter")
                    response = received.value
                    assert response.ok and response.json()["revision"] == revision
                    expect(box).to_have_attribute("data-revision", str(revision))
                    expect(box).to_have_attribute("data-state", state)
                    expect(box.locator("[aria-current=step]")).to_have_count(1)
                    timings[f"read_{len(timings)}_ms"] = round((monotonic() - started) * 1000)
                    return box

                def send(page, label, step, old, state, stage, *, stale=False):
                    box = page.locator(target)
                    action = box.get_by_role("button", name=label, exact=True)
                    started = monotonic()
                    with page.expect_response(lambda r: r.url.endswith(path) and r.request.method == "POST") as posted:
                        if step == "propose":
                            action.press("Enter")
                        else:
                            action.tap()
                    response = posted.value
                    sent = response.request.post_data_json
                    fields = {"amount_vnd", "basis"} if step == "propose" else {"proposal_id"}
                    assert set(sent) == fields | {"key", "step", "expected_revision", "month"}
                    assert sent["month"] == month and sent["step"] == step and sent["expected_revision"] == old
                    if stale:
                        assert response.status == 409
                        expect(box.get_by_role("status")).to_contain_text("đã thay đổi")
                    else:
                        assert response.ok and response.json()["revision"] == old + 1
                        expect(box).to_have_attribute("data-revision", str(old + 1))
                        expect(box.get_by_role("status")).to_contain_text("Đã ghi nhận")
                    expect(box).to_have_attribute("data-state", state)
                    timings[stage + "_ms"] = round((monotonic() - started) * 1000)
                    return sent, None if stale else response.json()["proposal_id"]

                viewer = workspace(operator, ROUTE)
                expect(viewer.locator("#desk-revops,#desk-forecast")).to_have_count(0)
                team = viewer.locator("#desk-outcomes")
                with viewer.expect_response(lambda r: r.url.endswith(desk + "/" + ROUTE + "/revops")) as team_read:
                    team.locator(":scope > summary").press("Enter")
                assert "opening_forecast" not in team_read.value.json()
                expect(team).to_have_attribute("data-state", "ready")
                expect(team).not_to_contain_text("VND")
                viewer.close()

                author = workspace(owner, OWNER)
                container = author.locator(target)
                expect(container.locator("form")).to_have_count(0)
                author.context.set_offline(True)
                container.locator(":scope > summary").press("Enter")
                expect(container).to_have_attribute("data-state", "error")
                expect(container.get_by_role("status")).to_contain_text("Kiểm tra kết nối")
                author.context.set_offline(False)
                panel = read(author, "empty", 0, refresh=True)
                month = panel.get_attribute("data-month")
                expect(panel).to_contain_text("giờ Việt Nam")
                expect(panel.locator("[aria-current=step]")).to_have_text("Đề xuất")
                propose, approve, reject = "Gửi đề xuất dự báo", "Duyệt dự báo", "Từ chối đề xuất"
                amount = panel.get_by_label("Doanh thu dự báo (VND)")
                basis = panel.get_by_label("Căn cứ dự báo")
                submit = panel.get_by_role("button", name=propose, exact=True)
                panel.locator(":scope > summary").focus()
                author.keyboard.press("Tab")
                expect(amount).to_be_focused()
                assert amount.evaluate("e => parseFloat(getComputedStyle(e).outlineWidth) >= 2")
                author.keyboard.press("Tab")
                expect(basis).to_be_focused()
                author.keyboard.press("Tab")
                expect(submit).to_be_focused()
                author.keyboard.press("Enter")
                expect(amount).to_be_focused()
                expect(amount).to_have_attribute("aria-invalid", "true")
                expect(basis).to_have_attribute("aria-invalid", "true")
                expect(panel.locator("#forecast-amount-error")).to_contain_text("số nguyên")
                for value in ("1.5", "-1", "9000000000001", "5e3"):
                    amount.fill(value)
                    submit.press("Enter")
                    expect(amount).to_have_attribute("aria-invalid", "true")
                amount.fill("9000000000000")
                submit.press("Enter")
                expect(basis).to_be_focused()
                basis.select_option("pipeline")
                expect(panel.locator("#forecast-basis-detail")).to_contain_text("Cơ hội đang theo đuổi")
                panel.locator(":scope > summary").press("Enter")
                author.locator(".unsaved-dialog").get_by_role("button", name="Ở lại").click()
                expect(amount).to_have_value("9000000000000")
                capture(author, "proposal", target)
                author.set_viewport_size({"width": 820, "height": 1180})
                # Pinch zoom and larger text exercise separate browser behaviours.
                cdp = author.context.new_cdp_session(author)
                cdp.send("Emulation.setPageScaleFactor", {"pageScaleFactor": 2})
                zoom = author.evaluate("visualViewport.scale")
                assert zoom >= 1.99
                expect(amount).to_have_value("9000000000000")
                cdp.send("Emulation.setPageScaleFactor", {"pageScaleFactor": 1})
                cdp.detach()
                original = author.evaluate("parseFloat(getComputedStyle(document.documentElement).fontSize)")
                author.evaluate("px => document.documentElement.style.fontSize = px + 'px'", original * 2)
                assert author.evaluate("parseFloat(getComputedStyle(document.documentElement).fontSize)") >= original * 2
                assert panel.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                expect(submit).to_be_visible()
                author.evaluate("document.documentElement.style.removeProperty('font-size')")

                # Keep the receipt from the real server while simulating loss on the return path.
                dropped = []

                def lose_reply(route):
                    committed = route.fetch()
                    dropped.append((route.request.post_data_json, committed.json()))
                    route.abort()

                amount.fill("0")
                author.route("**" + path, lose_reply, times=1)
                submit.press("Enter")
                expect(panel.get_by_role("status")).to_contain_text("Chưa rõ kết quả")
                expect(amount).to_have_value("0")
                payload, original_id = send(author, propose, "propose", 0, "pending", "propose")
                assert payload == dropped[0][0] and original_id == dropped[0][1]["proposal_id"]
                assert payload["amount_vnd"] == 0 and payload["basis"] == "pipeline"
                expect(panel).to_contain_text("0 VND")
                expect(panel.locator("form")).to_have_count(0)

                reviewer = workspace(admin, None)
                review = read(reviewer, "pending", 1)
                other = workspace(admin2, None)
                pending = read(other, "pending", 1)
                refused, _ = send(reviewer, reject, "reject", 1, "rejected", "reject")
                assert refused["proposal_id"] == original_id
                expect(review).to_contain_text("bị từ chối")
                read(author, "rejected", 2, refresh=True)
                amount.fill("2300000")
                basis.select_option("contracts")
                _, revised = send(author, propose, "propose", 2, "pending", "resubmit")
                assert revised != original_id
                stale, _ = send(other, approve, "approve", 1, "pending", "stale", stale=True)
                assert stale["proposal_id"] == original_id
                expect(pending).to_have_attribute("data-revision", "3")
                expect(pending).to_contain_text("2.300.000 VND")
                expect(pending).to_contain_text("Hợp đồng")
                expect(pending.locator("[aria-current=step]")).to_have_text("Xét duyệt")
                read(other, "pending", 3, refresh=True)
                capture(other, "review", target)
                accepted, _ = send(other, approve, "approve", 3, "approved", "approve")
                assert accepted["proposal_id"] == revised
                expect(pending.locator("form")).to_have_count(0)
                expect(pending.locator("[aria-current=step]")).to_have_text("Đã chốt")
                capture(other, "approved", target)
                read(author, "approved", 4, refresh=True)

                # Only the journal clock moves. A real confirmation produces a negative variance.
                later = advance_month(clock, datetime.now(timezone.utc))
                assert later.strftime("%Y-%m") == month
                settle(api, owner, base, plan, first, "confirm", 6, amount_vnd=2_150_000, occurred_at=later.isoformat())
                read(author, "empty", 0, refresh=True)
                expect(panel).not_to_contain_text("2.300.000 VND")
                history = author.locator("#desk-revops")
                with author.expect_response(lambda r: r.url.endswith(report)) as actual:
                    history.locator(":scope > summary").press("Enter")
                approved = actual.value.json()["opening_forecast"]
                assert approved["amount_vnd"] == 2_300_000 and approved["variance_vnd"] == -150_000
                expect(history).to_have_attribute("data-month", month)
                amount_row = history.locator('[data-metric="opening_vnd"]')
                expect(amount_row).to_be_hidden()
                expect(history.locator('[data-metric="opening_variance_vnd"]')).to_be_visible()
                history.get_by_text("Giao dịch, dự báo và mốc tham chiếu", exact=True).press("Enter")
                expect(amount_row).to_be_visible()
                expect(amount_row).to_contain_text("2.300.000 VND")
                expect(history.locator('[data-metric="opening_variance_vnd"]')).to_contain_text("-150.000 VND")
                expect(history.locator('[data-metric="forecast_vnd"] dd span')).to_have_text("—")
                expect(history).to_contain_text("Mốc tham chiếu")
                # Lost receipt in a second period. An exact retry must identify the old month.
                amount.fill("1000")
                basis.select_option("trend")
                author.route("**" + path, lose_reply, times=1)
                submit.press("Enter")
                expect(panel.get_by_role("status")).to_contain_text("Chưa rõ kết quả")
                advance_month(clock, later)
                submit.press("Enter")
                old = "/".join(reversed(dropped[-1][0]["month"].split("-")))
                expect(panel.get_by_role("status")).to_contain_text("Đã ghi nhận lệnh cho tháng " + old)
                expect(panel).to_have_attribute("data-state", "empty")
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "timings": timings, "views": views, "pinch_scale": zoom, "font_scale": 2,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)
