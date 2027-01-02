"""AD-39: one approved plan to the customer's answer, with the first copy returned, corrected and sent again, then walked back by the checker.

Who acts. The model writes the draft of the run. Everybody else is played by this script: the editor, the independent reviewer, the agency's
approver and the customer. Every step in steps.json says so in `by`. The scripted editor replaces only the fields the product refuses to let
anybody sign and keeps the rest; that shows the chain, it measures neither the effort nor the quality of editing.

Two models, one command:
  AMC_CHAIN_MODEL=fixture (default)   a loopback stand-in, tests/fixture_model.py; the checker must leave the model links `missing`
  AMC_CHAIN_MODEL=pinned              the pinned server at AMC_LOCAL_MODEL_URL, with AMC_EVAL_MODEL_FILE, the name of its container in
                                      AMC_CHAIN_CONTAINER and one stored request with its recorded return in AMC_CHAIN_KNOWN_ANSWER
Evidence goes to AMC_CHAIN_EVIDENCE, outside the repository. Needs PostgreSQL, a pool of workers and Chromium.
"""
import json
import os
import subprocess
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg
import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import account
from app import c3_assets, c3_customer_assets
from app.pool_worker import run_job
from browser_handoff_outcome import looks_right, signed_in
from browser_strategy_model_return import ROOT, PlanLab, model_facts
from browser_strategy_provenance import campaign_with_waiting_document, commission_path, production, save, studio
from browser_workspace_journey import setup_approved_plan
from fixture_model import fixture_model
from knowledge_fixtures import accepted
from migrations.apply import publish_registry
from scripts.model_replay import send, variant
from scripts.provenance_chain import PLAN_FIELDS, evaluate, from_database, from_evidence
from strategy_measurement import drive

STAFF = ("research", "strategy", "measurement")
SIGNABLE = ("verified", "editorial", "reviewed")
MODEL, EDITOR, REVIEWER, APPROVER, CUSTOMER = ("model", "script plays the editor", "script plays the independent reviewer", "script plays the agency's approver",
                                               "script plays the customer")
REASON = "Bản này chưa ghi giá và đơn tối thiểu. Xin bổ sung."
WIDTHS = (1440, 820, 390)


@contextmanager
def chosen_model():
    """The address to ask and what ties that address to the pinned weights; the stand-in has nothing to show."""
    if os.getenv("AMC_CHAIN_MODEL", "fixture") == "fixture":
        with fixture_model() as url:
            yield url, {"provider": "fixture", "model_sha256": None}
        return
    url, facts = model_facts()
    container, known = os.environ["AMC_CHAIN_CONTAINER"], json.loads(Path(os.environ["AMC_CHAIN_KNOWN_ANSWER"]).read_text(encoding="utf-8"))

    def docker(*args):
        return subprocess.run(["docker", *args], capture_output=True, text=True, check=True, timeout=120).stdout.strip()

    # The container must be the one that publishes the address this run asks.
    assert docker("port", container, "8080/tcp").splitlines()[0].rsplit(":", 1)[1] == url.rsplit(":", 1)[1].split("/")[0]
    weights = docker("exec", container, "sha256sum", "/models/workforce.gguf").split()[0]  # reads the whole file, so before any timed call
    returned = send(url, known["payload"])
    yield url, {**facts, "server": {
        "build": facts["build"], "image": docker("inspect", "--format", "{{.Config.Image}}", container).rpartition("@")[2],
        "command": json.loads(docker("inspect", "--format", "{{json .Config.Cmd}}", container)),
        "mounted_weights": weights,
        "known_answer": {"request": known["key"], "recorded": known["variant"], "returned": variant(returned["choices"][0]["message"]["content"])}}}


def refused_fields(view):
    """{group.field: reason} of what nobody can sign: the Studio's own issues and the statements without a source."""
    found = {row["group"] + "." + row["field"]: row["reason"] for row in view["quality_issues"]}
    for row in view["findings"]:
        if row["field"].startswith("studio.") and row["outcome"] not in SIGNABLE:
            found.setdefault(row["field"].removeprefix("studio."), row["outcome"])
    return found


@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_from_the_approved_plan_to_the_customers_answer_and_back(api, tmp_path):
    folder, steps = Path(os.getenv("AMC_CHAIN_EVIDENCE") or tmp_path), []

    def step(by, what, **facts):
        steps.append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "by": by, "step": what, **facts})
        save(folder, "steps.json", steps)  # a run that stops half-way keeps how far it came

    owner, author, recipient = [account(api, name) for name in ("MocStudio", "BienTap", "NguoiGiao")]
    base = "/api/tenants/" + owner["tenant"]
    client, brand = studio(api, base, owner, author, recipient, "Nội thất Mộc")
    campaign, _ = campaign_with_waiting_document(api, base, owner, author, brand, recipient, "Phòng thu Hà Nội")
    release = json.loads((ROOT / "catalog" / "research-strategy-v3.json").read_text(encoding="utf-8"))
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as db:  # the reviewed file of the repository, into this run's own database only
        assert db.info.dbname.startswith("amc_test")
        publish_registry(db, release)
    accepted(api.put(base + "/operations/budget", headers=owner["headers"], json={"capacity": 2, "ceiling": 100_000, "enabled": True}))
    accepted(api.put(base + "/workforce/registry/" + campaign["id"], headers=owner["headers"], json={
        "action": "activate", "workflow": c3_assets.RESEARCH, "skills": release["required"]}))
    plan, _, _ = setup_approved_plan(api, base, owner, recipient, client["id"], brand["id"], campaign)
    step(APPROVER, "approved the plan and its brief", plan={key: plan[key] for key in ("id", "revision", "digest")})

    attempts, lab = [], None
    with chosen_model() as (url, model):
        lab = PlanLab(api, os.environ["AMC_MIGRATION_DSN"], (owner["tenant"], client["id"], brand["id"], campaign["id"], author["id"]))
        try:
            lab.config = replace(lab.config, model=os.getenv("AMC_WORKFORCE_MODEL", "amc-local"), url=url)
            queued = accepted(api.post(commission_path(base, campaign, plan), headers=owner["headers"]))
            step(APPROVER, "queued the run", run=queued["id"])
            lab.runs = [queued["id"]]
            drive(lab, queued["id"], attempts, call=run_job)  # the path of the pool worker itself
        finally:
            lab.close()
            save(folder, "attempts.json", attempts)
    run = next(item for item in production(api, owner, base, campaign, plan)["runs"] if item["id"] == queued["id"])
    step(MODEL, "wrote the draft" if run["deliverable_id"] else "left no usable draft", state=run["state"], calls=len(attempts), last_error=run["last_error"],
         refused_calls=sum("error" in attempt for attempt in attempts))
    assert run["deliverable_id"], (run["state"], run["last_error"])
    path = base + "/deliverables/" + run["deliverable_id"]
    draft = accepted(api.get(path + "/studio", headers=author["headers"]))
    public = draft["customer_edition"]["fields"]
    save(folder, "after-run.json", {
        "model": model, "run": {key: run[key] for key in ("id", "state", "deliverable_id", "checkpoint_count", "last_error")},
        "plan": {key: plan[key] for key in ("id", "revision", "digest", "status", "objective", "target_outcome", "duration_days")},
        "studio": {key: draft[key] for key in ("revision", "groups", "quality_issues", "findings")}, "suggestions": draft["suggestions"], "attempts": attempts})

    def listed():
        row = next(row for row in accepted(api.get(base + "/workforce/runs", headers=author["headers"])) if row["id"] == run["id"])
        return row["state"], row["outcome"]["state"]

    def handoff():
        return accepted(api.get(base + "/workforce/runs/" + run["id"] + "/handoff", headers=owner["headers"]))

    def write(groups, what):
        """Save and submit; then replace what still cannot be signed, until nothing is left. Every replaced field keeps its reason."""
        revision = accepted(api.get(path + "/studio", headers=author["headers"]))["revision"]
        for _ in range(3):
            edited = accepted(api.patch(path + "/studio", headers=author["headers"], json={
                "expected_revision": revision, "groups": groups, "delivery_version": c3_customer_assets.VERSION}))
            accepted(api.post(path + "/submit", headers=author["headers"]))
            view = accepted(api.get(path + "/studio", headers=owner["headers"]))
            refused, revision = refused_fields(view), edited["revision"]
            step(EDITOR, what, revision=revision, refused_before_signing=refused)
            if not refused:
                return view
            for name in refused:
                group, field = name.split(".")
                groups[group] = {**groups[group], field: draft["suggestions"][group][field]}
        raise AssertionError(refused)

    def release_to_customer(view):
        digest = accepted(api.get(path, headers=owner["headers"]))["qa_evidence"]["content_digest"]
        for group in sorted(view["groups"]):
            accepted(api.post(path + "/studio/approvals", headers=owner["headers"], json={
                "group": group, "expected_revision": view["revision"], "expected_asset_digest": view["asset_digests"][group],
                "note": "Đối chiếu từng trường với dữ kiện đã duyệt."}))
        terms = {"expected_qa_revision": view["revision"], "expected_content_digest": digest}
        accepted(api.post(path + "/review", headers=owner["headers"], json=terms | {"decision": "approved", "note": "Đã đối chiếu với dữ kiện đã duyệt."}))
        step(REVIEWER, "signed every group and approved the revision", revision=view["revision"])
        assert listed() == ("awaiting_qa", "qa_approved")
        shared = accepted(api.post(path + "/share", headers=owner["headers"], json=terms | {
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()}))
        step(APPROVER, "sent the customer a version", review=shared["id"], version=shared["version"], revision=view["revision"])
        assert listed() == ("awaiting_qa", "with_customer")
        return shared

    # The editor keeps what can be signed and replaces the rest; the customer's edition is composed by the Studio, never from the model's text.
    wrong, groups = refused_fields(draft), {group: dict(draft["groups"][group]) for group in STAFF}
    for name in wrong:
        group, field = name.split(".")
        groups[group][field] = draft["suggestions"][group][field]
    groups.update({group: dict(draft["suggestions"][group]) for group in public})
    view = write(groups, "corrected the draft and added the customer's edition")
    produced = {group + "." + field: value for group, fields in draft["groups"].items() for field, value in fields.items()}
    written = {value.strip() for attempt in attempts if isinstance(attempt.get("raw_output"), dict) for value in attempt["raw_output"].values() if isinstance(value, str)}
    fields = {name: {"written_by": "model" if value.strip() in written else "studio", "kept": view["groups"][name.split(".")[0]][name.split(".")[1]] == value,
                     "refused_for": wrong.get(name)} for name, value in produced.items()}
    save(folder, "draft-fields.json", fields)
    accepted(api.put(base + "/members/" + recipient["id"] + "/review-rights", headers=owner["headers"], json={"can_comment": True, "can_decide": True}))
    step(APPROVER, "gave the customer's reader the right to decide")
    first = release_to_customer(view)
    origin, tenant = str(api.base_url).rstrip("/"), owner["tenant"]

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)

        def customer_answers(review, button, note, width):
            with signed_in(browser, origin, recipient, tenant, "reviews", width) as page:
                panel = page.locator("#review-panel")
                panel.get_by_role("button", name=review["title"] + " · v" + str(review["version"])).press("Enter")
                expect(panel.locator("[data-review] > pre")).to_have_text(review["preview"])
                if review["version"] > 1:  # the page shows what changed since the version they sent back, with their own reason
                    expect(panel).to_contain_text("Ý kiến lần đó: " + REASON)
                page.get_by_label("Ý kiến của bạn").fill(note)
                page.get_by_role("button", name=button, exact=True).press("Enter")
                expect(panel).to_contain_text(note)
                expect(panel.get_by_role("button", name=button, exact=True)).to_have_count(0)
            step(CUSTOMER, button, review=review["id"], version=review["version"], note=note)

        def agency_reads(stage, chip, answer, next_step, review):
            """The screen of the handoff and both lists of runs, by keyboard, for the result of this very run."""
            for width in WIDTHS:
                with signed_in(browser, origin, owner, tenant, "deliverables", width) as page:
                    row = page.locator("#handoff-desk .handoff-row")
                    expect(row).to_have_count(1)
                    expect(row.locator(".state-chip")).to_have_text(chip)
                    for words in (answer, next_step):
                        expect(row).to_contain_text(words)
                    row.locator("summary", has_text="Nguồn gốc của bản đã gửi").focus()
                    page.keyboard.press("Enter")
                    expect(row).to_contain_text("Kế hoạch đã duyệt: bản 1, duyệt lúc ")
                    expect(row).to_contain_text("Mục tiêu: " + plan["objective"])
                    expect(row).to_contain_text("Giao việc cho đội ngũ AI: ")
                    expect(row).to_contain_text("dấu nội dung " + review["digest"][:12])
                    expect(row).not_to_contain_text("awaiting_qa")
                    looks_right(page, "#handoff-desk")
                    for theme in ("light", "dark"):
                        page.emulate_media(color_scheme=theme)
                        expect(page.locator("html")).to_have_attribute("data-theme", theme)
                        (folder / "screens").mkdir(parents=True, exist_ok=True)
                        row.screenshot(path=str(folder / "screens" / f"{stage}-{width}-{theme}.png"), animations="disabled")
                    page.evaluate("location.hash='/workforce'")
                    expect(page.locator("#handoff-runs .state-chip")).to_have_text(chip)
                    page.locator("#workforce-panel").get_by_text("Điều phối Marketing AI", exact=True).press("Enter")
                    expect(page.locator("#workforce-panel").get_by_role("heading", name="· " + chip)).to_be_visible()

        try:
            customer_answers(first, "Yêu cầu sửa", REASON, 390)
            assert listed() == ("awaiting_qa", "returned_by_customer")
            save(folder / "returned", "shared.json", {"response": first})
            save(folder / "returned", "handoff.json", {"response": handoff()})
            agency_reads("returned", "Khách trả lại để sửa", "Lý do: " + REASON, "sửa theo lý do của khách, gửi QA, rồi gửi khách bản mới", first)

            # The approved price line stands in the staff part of the draft; the customer asked for it, so the editor puts it in their copy.
            price = next(line for line in draft["suggestions"]["research"]["evidence"].splitlines() if line.startswith("Giá tham khảo: "))
            assert price not in first["preview"]
            groups["client_strategy"]["decision"] += "\n" + price
            view = write(groups, "answered the customer's reason in the customer's edition")
            second = release_to_customer(view)
            assert (second["version"], second["digest"] != first["digest"], price in second["preview"]) == (2, True, True)
            customer_answers(second, "Duyệt phiên bản này", "Đã có giá và đơn tối thiểu. Đồng ý dùng bản này.", 1440)
            assert listed() == ("awaiting_qa", "customer_approved")
            agency_reads("approved", "Khách đã duyệt", "Khách đã duyệt phiên bản 2", "dùng đúng bản này", second)
        finally:
            browser.close()

    save(folder, "edited.json", {"edited": {"groups": {group: view["groups"][group] for group in STAFF}}})
    save(folder, "customer-edition.json", {"revision": view["revision"], "groups": {group: view["groups"][group] for group in public}, "preview": view["preview"]})
    save(folder, "shared.json", {"response": second})
    save(folder, "handoff.json", {"response": handoff()})
    planner = base + "/campaigns/" + campaign["id"] + "/engine/planner"
    opened = api.get(base + "/reviews/" + second["id"], headers=recipient["headers"])
    save(folder, "customer-access.json", {
        "opened_plan": {field: opened.json()["plan"][field] for field in PLAN_FIELDS}, "customer_review_http": opened.status_code,
        "customer_plan_http": api.get(planner, headers=recipient["headers"]).status_code, "agency_plan_http": api.get(planner, headers=owner["headers"]).status_code})

    evidence = from_evidence(folder)
    links = evaluate({"evidence": evidence, "database": from_database(os.environ["AMC_MIGRATION_DSN"], evidence)})
    counts = {status: sum(link["status"] == status for link in links) for status in ("verified", "missing", "mismatch", "by_design")}
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    save(folder, "chain-receipt.json", {"level": "L3, lab", "commit": commit, "model": model["provider"], "counts": counts, "links": json.loads(json.dumps(links, default=str))})
    step("checker", "walked the chain back", **counts)
    open_links = {link["id"]: link["status"] for link in links if link["status"] != "verified"}
    print(json.dumps({"counts": counts, "not_verified": open_links, "model_fields": {
        "written": sum(row["written_by"] == "model" for row in fields.values()),
        "kept": sum(row["written_by"] == "model" and row["kept"] for row in fields.values())}}, ensure_ascii=False))
    expected = {"customer_can_open_plan": "by_design"}
    if model["provider"] == "fixture":
        expected.update(run_called_pinned_model="missing", model_server_is_the_pinned_one="missing")
    # Measured, not wished for: whether the customer reads any text of the model is a result of this run.
    traced = open_links.pop("delivered_text_traced_to_model", "verified")
    assert open_links == expected and traced in ("missing", "verified")
