"""Run 100: copy evidence into $W/evidence/AD-60/ and write summary-lines-100.txt.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r100_evidence.py <repo> <W> <agent folder>"""
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, agent = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
LABEL = "AD-60i"
RUN = 100
F = json.loads((E / "closing-facts-100.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-100.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
begin = (W / "logs" / f"{LABEL}-run-begin.out").read_text(encoding="utf-8", errors="replace")
secret = re.search(r"token=(\S+)", begin).group(1)
assert len(secret) >= 12
N, FL, T, J, D, CA, CB, G, S = F["review"], F["floor"], F["facts"], F["journey"], F["default"], F["counters_after"], F["counters_before"], F["grown"], F["steps"]
SECS = D["seconds"].replace(".", ",")
CODE = F["code"]


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def read(path):
    return path.read_bytes()


dry = sorted((W / "logs").glob("AD-60i-r100-dry*.log"), key=lambda p: int(re.search(r"dry(\d+)\.log$", p.name).group(1)))
complete = [p for p in dry if "problems 0" in p.read_text(encoding="utf-8")]
stopped = [p for p in dry if p not in complete]
suite_end = (W / "logs" / f"{LABEL}-default.log").stat().st_mtime  # the last line of the log is the echo written after pytest
provisional = [p for p in complete if p.stat().st_mtime < suite_end]
real = [p for p in complete if p.stat().st_mtime > suite_end]
assert len(dry) == 3 and len(stopped) == 1 and len(provisional) == 1 and len(real) == 1 and dry[-1] in real, ([p.name for p in dry], len(stopped))
drylog = b""
for path in dry:
    tail = [line for line in path.read_bytes().decode("utf-8", errors="replace").split("\n") if line.strip()]
    when = datetime.datetime.fromtimestamp(path.stat().st_mtime).strftime("%H:%M:%S")
    kind = ("stopped on a check of the script itself (lint: numbers already in a sheet row must be trusted before a sentence is appended)" if path in stopped
            else "provisional: read a placeholder of the default-suite log while the suite was still running" if path in provisional else "against the real default-suite log")
    drylog += f"--- {path.name} (written {when}; {kind}; last line): {tail[-1][:160] if tail else ''}\n".encode("utf-8")
printed = b""
for name in ("r100-routes.txt", "r100-rows-list.out", "r100-check-rows3.out", "r100-regions.out", "r100-real-archive.out"):
    printed += f"===== {name} =====\n".encode("utf-8") + (W / "tmp" / name).read_bytes() + b"\n"
journey = [W / "logs" / name for name in ["AD-60i-journey-red.log", *[f"AD-60i-journey-{n}.log" for n in range(1, 10)], "AD-60i-journey-old.log"]]
assert all(p.exists() for p in journey)
copies = {
    "preview-100.txt": read(W / "tmp" / "r100_preview.txt"), "lock-100.txt": read(W / "logs" / f"{LABEL}-lock.txt"),
    "prelock-100.log": read(W / "logs" / f"{LABEL}-prelock.log"), "prewrite-100.log": read(W / "logs" / f"{LABEL}-prewrite.log"),
    "release-100.txt": read(W / "tmp" / "r100-release.txt"), "shape-records-100.log": read(W / "logs" / f"{LABEL}-shape.log"),
    "model-before-100.txt": read(W / "logs" / f"{LABEL}-model-before.txt"), "model-after-100.txt": read(W / "logs" / f"{LABEL}-model-after.txt"),
    "r100-write-100.log": read(W / "logs" / f"{LABEL}-r100-write.log"), "backup-100.log": read(W / "logs" / f"{LABEL}-backup.log"),
    "dry-runs-100.log": drylog, "rows-printed-100.txt": printed, "guard-args-100.txt": b"r72_guard.py <repo> <lab/RUN.lock> 100 98 2 27 1 1 62 23\n",
    "default-100.log": read(W / "logs" / f"{LABEL}-default.log"), "ruff-100.log": read(W / "logs" / f"{LABEL}-ruff-1.log"),
    "fp-check-100.log": read(W / "logs" / f"{LABEL}-fp-check-pre.log"),
}
for path in journey:
    copies["journey-" + path.name.split("journey-")[1]] = read(path)
meta = json.loads((agent / "metadata.json").read_text(encoding="utf-8"))
report = (agent / "output.txt").read_bytes()
assert str(N["lines"]) in report.decode("utf-8", errors="replace") and meta["totalTokens"] == N["agent_tokens"] and meta["totalToolUseCount"] == N["agent_tool_uses"], (meta["totalTokens"], N["agent_tokens"])
copies["ledger-read-report-100.txt"] = report
copied = 0
for name, data in copies.items():
    if name == "prelock-100.log":
        data = re.sub(rb"keys: [A-Z_ ]+", b"keys: <names withheld>", data)
    if name == "preview-100.txt":
        assert f"ghi lúc {LABELS['AT']} ngày".encode("utf-8") in data and b"problems 0" in data, name
    assert secret.encode() not in data and not re.search(rb"token[=:\s\"']+[0-9a-f]{16,}", data), name
    assert not re.search(rb"(?i)bearer |password|postgres(ql)?://", data), name
    (E / name).write_bytes(data)
    copied += 1
TOOLS = []
for path in sorted((W / "tmp").iterdir()):
    if re.match(r"^r100[a-z0-9_]*\.(py|txt)$", path.name):
        data = path.read_bytes()
        assert secret.encode() not in data, path.name
        (E / path.name).write_bytes(data)
        TOOLS.append(path.name)
        copied += 1
assert {"r100.py", "r100_spotcheck.py", "r100_hash_flow.py", "r100_evidence.py", "r100_prewrite.py", "r100_routes.py", "r100_check_rows2.py", "r100_regions.py"} <= set(TOOLS), sorted(set(TOOLS))[:20]
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
item = git("log", "-1", "--format=%h %ad", "--date=format:%Y-%m-%d %H:%M:%S", "HEAD~1")
numstat = git("show", "--numstat", "--format=", "HEAD").split("\n")
itemstat = git("show", "--stat", "--format=", "HEAD~1")
SPOT = (E / "spotcheck-100.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(" 0 failed"), SPOT
held = int(re.search(r"age=([0-9]+) minutes", (W / "logs" / f"{LABEL}-release.log").read_text(encoding="utf-8")).group(1))
scan = (E / "token-scan-100.txt").read_text(encoding="utf-8")
scanned = int(re.search(r"files scanned (\d+)", scan).group(1))
agent_seconds = round(meta["totalDurationMs"] / 1000)
NS = {line.split("\t")[2].split("/")[-1]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in numstat if line.strip()}
LESSON = int(re.findall(r"(?m)^(\d+)\. ", (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8"))[-1])
ROWS = sum(1 for line in (W / "tmp" / "r100-check-rows3.out").read_text(encoding="utf-8").split("\n") if line.startswith("ok |"))
assert ROWS == 12 and LESSON == 148 and NS == {"AMC-AUTO-DEV-LEDGER.md": (18, 18), "AMC-AUTO-DEV-ARCHIVE.md": (5, 0), "AMC-AUTO-DEV-LESSONS.md": (1, 0)}, (ROWS, LESSON, NS)
agent_start = datetime.datetime.fromisoformat(meta["createdAt"].replace("Z", "+00:00")).astimezone()
agent_back = datetime.datetime.fromisoformat(meta["completedAt"].replace("Z", "+00:00")).astimezone()
lock_start = datetime.datetime.strptime(F["day"] + " " + F["lock"], "%d/%m/%Y %H:%M:%S").astimezone()
assert agent_start > lock_start and abs((agent_back - agent_start).total_seconds() - meta["totalDurationMs"] / 1000) < 2, (agent_start, agent_back)
age_back = int((agent_back - lock_start).total_seconds())
out = [
    f"RUN {RUN} ({LABEL}, item {F['item']} IN_PROGRESS): page part one of AD-60 on `#/influence` (the execution panel of a handed-over brief: prospects of the research list and the shortlist) with its Chromium journey; "
    f"item commit {item} (three files: `app/static/influence-desk.js`, `app/static/influence-desk.css`, `tests/browser_influence_execution.py`); took the lock {F['lock']} and released {LABELS['RELEASE']} ({held} minutes measured by the release tool); "
    f"no Python change (files under `app/static` are outside the runtime fingerprint), no fingerprint appended, {F['calls']['calls']['after']} model calls. Records `{head}`.",
    "what the page lets its users do: staff (from the editor role) add a prospect (ten fields), edit its content from the version they read, move it between the research list and the shortlist, record what happened outside the system (contacted, then agreed or declined only on a shortlisted prospect approved at its current content); "
    "the client's contact approves or rejects (with a reason) by the version and the digest shown; a 409 (the content moved on) makes the page read the list again; the reader roles see no form; the history of decisions stays readable.",
    f"journey `tests/browser_influence_execution.py` (outside the default suite): red on the committed page at step one (no «Pha thực thi» in a handed-over card); on the new page {T['journey_runs']} runs, {T['red_runs']} red ({T['page_defects']} defects of the page: the reason field required even for an approval, the focus sent to a button inside a closed `<details>`; {T['test_faults']} faults of the test), "
    f"then {J['last'][1]} passed ({J['last'][4]} s); the evidence run {J['evidence'][1]} passed ({J['evidence'][4]} s): {T['screen'][0]} px, {T['screen'][1]} px and {T['screen'][2]} px, light and dark, keyboard: {F['shots']} pictures, {F['readings']} contrast readings; "
    f"time from click to the changed list (ms, synthetic data): add {S['add_to_list_ms']}, shortlist {S['shortlist_to_list_ms']}, stale decision to re-read {S['stale_decide_to_list_ms']}, decision {S['decide_to_list_ms']}, contacted {S['contacted_to_list_ms']}. "
    f"The existing journey `tests/browser_influence.py` run again: {J['old'][1]} passed ({J['old'][4]} s).",
    f"default suite (SQLite, AMC_TEST_PG unset) on the clean tree `{CODE}`: {FL[0]} collected, {FL[1]} passed, {FL[2]} skipped, {D['subtests']} subtests, exit {D['exit']} ({SECS} s); the floor did not move; ruff clean.",
    f"decision (archive part B): one screen <-> route <-> role table for the {T['routes']} routes of `app/influence_execution.py` read from the server code by script (`$W/tmp/r100_routes.py`): {T['reads']} GET routes for every member who reads the brief, {T['staff']} staff writes from the editor role, {T['client']} decisions of the client's contact only; "
    "the execution panel sits inside the brief card, one block a part, each action shown only to the role the API accepts; built before the page as asked by review 11 point 8 clause f.",
    f"counters {CA} (before {CB}): review 8 no. {N['review_no'] + 1} opens at the head of run {N['next_review_run']}, ra 32 no. 4 at the head of run {N['next_r32']} (each failed or lockless run moves them by one run).",
    f"records: ledger {NS['AMC-AUTO-DEV-LEDGER.md'][0]} rows changed, archive {NS['AMC-AUTO-DEV-ARCHIVE.md'][0]} lines (1 journal row, 1 decision row, 3 measure rows), lesson {LESSON}; sheet fields 10 and 11 grew by {G['10']} and {G['11']} characters (caps {T['cap10']} and {T['cap11']}); guard arguments 100 98 2 27 1 1 {F['items']['total']} {F['items']['done']}.",
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    "item commit: " + item + " | " + " | ".join(line.strip() for line in itemstat.split("\n") if "|" in line or "changed" in line),
    f"checks: spot check {SPOT[len('RESULT: '):]} (its own first run stopped on the check itself: keys of a JSON dict read as integers); the {ROWS} rows that only gain a sentence or swap one passage were compared as whole strings with the committed rows ({ROWS} ok); "
    f"guard clean; shape ok; token scan clean ({scanned} files); dry runs: {len(dry)} before the real write ({len(stopped)} stopped on the lint of the script itself, {len(provisional)} provisional but complete against a placeholder of the suite log while the suite was running, {len(real)} complete against the real log); after reading the provisional preview one sentence was corrected (a parenthetical about review 8 that stayed attached to the wrong phrase). "
    f"NOT run in this run: the PostgreSQL lab suite and mutations (no Python changed; the full suite was last run at run {N['pg_run']}).",
    f"ledger read: the whole ledger ({N['lines']} wrapped lines) was read by one read-only agent (report copied as ledger-read-report-100.txt; started {agent_start.strftime('%H:%M:%S')}, back {agent_seconds} s later when the lock was {age_back // 60} minutes {age_back % 60} seconds old; {N['agent_tokens']} tokens, {N['agent_tool_uses']} tool uses); "
    "the main session did not read the whole ledger itself: it proved identity by delta and read every row it changed (printed by script: rows-printed-100.txt); `date` was read at every step; no scheduled activation was tallied while the lock was held.",
    "slips of this run: the release tool was first given the title text instead of the path of the title file (it stopped before anything was released; rerun with the path); the first row-comparison script assumed the preview holds the whole ledger and two typed counts of rows were wrong (the counts were dropped, the rows are listed); two helper scripts were first typed as argument-less heredocs and failed before being written as files; this evidence script's first run took all three dry runs for complete ones (the first had stopped on the lint).",
    f"left for the next runs: parts two to five of the page (drafts, agreements, tasks, outcomes; model `$W/tmp/r100.py`), `docs/INFLUENCE-OPERATIONS.md`, closing AD-60 at L3 in lab with all journeys and the full PostgreSQL suite; owed design question before the part-five UI (no path to correct a declared figure before reconciliation).",
]
assert not any(secret in line for line in out)
(E / "summary-lines-100.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines;", copied, "files copied;", len(TOOLS), "tools; provisional dry runs:", len(provisional), "| agent:", agent.name, agent_seconds, "s")
