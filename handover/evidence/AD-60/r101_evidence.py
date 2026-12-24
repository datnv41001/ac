"""Run 101: copy evidence into $W/evidence/AD-60/ and write summary-lines-101.txt.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
The spot check of this run ends with one failed line on purpose: the «Trước đó» link of the floor row lost its time and tree.
Usage: r101_evidence.py <repo> <W> <agent folder>"""
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, agent = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
LABEL, RUN = "AD-60j", 101
F = json.loads((E / "closing-facts-101.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-101.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
begin = (W / "logs" / f"{LABEL}-run-begin.out").read_text(encoding="utf-8", errors="replace")
secret = re.search(r"token=(\S+)", begin).group(1)
assert len(secret) >= 12
N, FL, T, J, D, CA, CB, G, S = F["review"], F["floor"], F["facts"], F["journey"], F["default"], F["counters_after"], F["counters_before"], F["grown"], F["steps"]
SECS = D["seconds"].replace(".", ",")
CODE, PAGE1 = F["code"], F["page1"]


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def read(path):
    return path.read_bytes()


dry = sorted((W / "logs").glob("AD-60j-r101-dry*.log"))
complete = [p for p in dry if "problems 0" in p.read_text(encoding="utf-8")]
stopped = [p for p in dry if p not in complete]
suite_end = (W / "logs" / f"{LABEL}-default.log").stat().st_mtime  # the last line of the log is the echo written after pytest
provisional = [p for p in complete if p.stat().st_mtime < suite_end]
real = [p for p in complete if p.stat().st_mtime > suite_end]
assert len(dry) == 5 and len(stopped) == 2 and len(provisional) == 2 and len(real) == 1, ([p.name for p in dry], len(stopped), len(provisional), len(real))
drylog = b""
for path in dry:
    tail = [line for line in path.read_bytes().decode("utf-8", errors="replace").split("\n") if line.strip()]
    when = datetime.datetime.fromtimestamp(path.stat().st_mtime).strftime("%H:%M:%S")
    kind = ("stopped on a reader of the script itself" if path in stopped else "provisional: read a placeholder of the default-suite log while the suite was still running" if path in provisional else "against the real default-suite log")
    drylog += f"--- {path.name} (written {when}; {kind}; last line): {tail[-1][:160] if tail else ''}\n".encode("utf-8")
printed = b""
for name in ("r101-regions.out", "r101-archive.out", "r101-preview-diff.out", "r101-floor-head.out"):
    printed += f"===== {name} =====\n".encode("utf-8") + (W / "tmp" / name).read_bytes() + b"\n"
journey = [W / "logs" / name for name in ["AD-60j-journey-red0-refactor.log", "AD-60j-journey-red.log", *[f"AD-60j-journey-{n}.log" for n in range(1, 5)], "AD-60j-journey-old.log"]]
assert all(p.exists() for p in journey)
copies = {
    "preview-101.txt": read(W / "tmp" / "r101_preview.txt"), "lock-101.txt": read(W / "logs" / f"{LABEL}-lock.txt"),
    "prelock-101.log": read(W / "logs" / f"{LABEL}-prelock.log"), "prewrite-101.log": read(W / "logs" / f"{LABEL}-prewrite.log"),
    "release-101.txt": read(W / "tmp" / "r101-release.txt"), "shape-records-101.log": read(W / "logs" / f"{LABEL}-shape.log"),
    "model-before-101.txt": read(W / "logs" / f"{LABEL}-model-before.txt"), "model-after-101.txt": read(W / "logs" / f"{LABEL}-model-after.txt"),
    "r101-write-101.log": read(W / "logs" / f"{LABEL}-r101-write.log"), "backup-101.log": read(W / "logs" / f"{LABEL}-backup.log"),
    "dry-runs-101.log": drylog, "rows-printed-101.txt": printed, "guard-args-101.txt": b"r72_guard.py <repo> <lab/RUN.lock> 101 99 2 27 2 2 62 23\n",
    "default-101.log": read(W / "logs" / f"{LABEL}-default.log"), "ruff-101.log": read(W / "logs" / f"{LABEL}-ruff-1.log"),
    "ruff-repository-101.log": read(W / "logs" / f"{LABEL}-ruff-repo.log"), "fp-check-101.log": read(W / "logs" / f"{LABEL}-fp-check-pre.log"),
}
for path in journey:
    copies["journey-" + path.name.split("journey-")[1]] = read(path)
meta = json.loads((agent / "metadata.json").read_text(encoding="utf-8"))
report = (agent / "output.txt").read_bytes()
assert str(N["lines"]) in report.decode("utf-8", errors="replace") and meta["totalTokens"] == N["agent_tokens"] and meta["totalToolUseCount"] == N["agent_tool_uses"], (meta["totalTokens"], N["agent_tokens"])
copies["ledger-read-report-101.txt"] = report
copied = 0
for name, data in copies.items():
    if name == "prelock-101.log":
        data = re.sub(rb"keys: [A-Z_ ]+", b"keys: <names withheld>", data)
    if name == "preview-101.txt":
        assert f"ghi lúc {LABELS['AT']} ngày".encode("utf-8") in data and b"problems 0" in data, name
    assert secret.encode() not in data and not re.search(rb"token[=:\s\"']+[0-9a-f]{16,}", data), name
    assert not re.search(rb"(?i)bearer |password|postgres(ql)?://", data), name
    (E / name).write_bytes(data)
    copied += 1
TOOLS = []
for path in sorted((W / "tmp").iterdir()):
    if re.match(r"^r10[12][a-z0-9_]*\.(py|txt)$", path.name):
        data = path.read_bytes()
        assert secret.encode() not in data, path.name
        (E / path.name).write_bytes(data)
        TOOLS.append(path.name)
        copied += 1
assert {"r101.py", "r101_spotcheck.py", "r101_hash_flow.py", "r101_evidence.py", "r101_prewrite.py", "r101_patch_test.py", "r101_patch_js.py", "r101_patch3.py"} <= set(TOOLS), sorted(set(TOOLS))[:20]
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
item = git("log", "-1", "--format=%h %ad", "--date=format:%Y-%m-%d %H:%M:%S", "HEAD~1")
numstat = git("show", "--numstat", "--format=", "HEAD").split("\n")
itemstat = git("show", "--stat", "--format=", "HEAD~1")
SPOT = (E / "spotcheck-101.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT == "RESULT: 49 ok, 1 failed | ['«Sàn test»: the new head carries the measured floor and seconds, the earlier head kept as «Trước đó», the rest identical']", SPOT[:80]
held = int(re.search(r"age=([0-9]+) minutes", (W / "logs" / f"{LABEL}-release.log").read_text(encoding="utf-8")).group(1))
scan = (E / "token-scan-101.txt").read_text(encoding="utf-8")
scanned = int(re.search(r"files scanned (\d+)", scan).group(1))
agent_start = datetime.datetime.fromisoformat(meta["createdAt"].replace("Z", "+00:00")).astimezone()
agent_back = datetime.datetime.fromisoformat(meta["completedAt"].replace("Z", "+00:00")).astimezone()
lock_start = datetime.datetime.strptime(F["day"] + " " + F["lock"], "%d/%m/%Y %H:%M:%S").astimezone()
age_back = int((agent_back - lock_start).total_seconds())
NS = {line.split("\t")[2].split("/")[-1]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in numstat if line.strip()}
LESSON = int(re.findall(r"(?m)^(\d+)\. ", (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8"))[-1])
assert LESSON == 149 and NS == {"AMC-AUTO-DEV-LEDGER.md": (17, 17), "AMC-AUTO-DEV-ARCHIVE.md": (5, 0), "AMC-AUTO-DEV-LESSONS.md": (1, 0)}, (LESSON, NS)
floor = next(r for r in (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n") if r.startswith("| Sàn test |"))
LOST = "Trước đó, lượt giao diện phần một của AD-60: `app/static/influence-desk.js`"
assert floor.count(LOST) == 1
out = [
    f"RUN {RUN} ({LABEL}, item {F['item']} IN_PROGRESS): page part two of AD-60 on `#/influence` (the drafts block of the execution panel of a handed-over brief) with its Chromium journey; item commit {item} (three files); "
    f"took the lock {F['lock']} and released {LABELS['RELEASE']} ({held} minutes measured by the release tool); no Python change, no fingerprint appended, {F['calls']['calls']['after']} model calls. Records `{head}`.",
    "what the drafts block lets its users do: staff (from the editor role) add a draft (kind, title, wording), make a new revision from the revision number and digest the page shows, run the rule-based scope check, and mark «đã kiểm» only when the current revision is within scope; "
    "a card shows the wording as written, the version and digest, the history of revisions and of checks (newest first), the check that counts for the current revision, each quote and figure the approved wording does not hold, and whether the mark counts; "
    "the client's contact reads all of that and gets no form and no button; a new revision makes the earlier check and the earlier mark stop counting.",
    "journey: red on the committed page (the panel held the prospects block only); on the new page " + str(T["journey_runs"]) + " runs: runs 1 and 3 red (" + str(T["page_defects"]) + " defects of the page, "
    + str(T["test_faults"]) + " faults of the test: text of a closed `<details>` read with `inner_text`, an assertion placed before the panel was opened); run 2 the drafts journey passed (" + str(J["first"][4]) + " s); "
    + "run 4 both journeys passed (" + str(J["both"][1]) + " passed, " + str(J["both"][4]) + " s): "
    f"{F['shots']} pictures at 1440, 820 and 390 px, light and dark, keyboard; {F['readings_all']} contrast readings; time from click to the changed card (ms, synthetic data): add draft {S['add_draft_to_card_ms']}, scope check {S['scope_check_to_card_ms']}, stale revision to re-read {S['stale_revise_to_card_ms']}. "
    f"One run before the red one stopped on the test file itself (a helper of the refactor read a variable of the `with` block; not evidence about the page). The existing journey `tests/browser_influence.py` run again: {J['old'][1]} passed ({J['old'][4]} s).",
    f"default suite (SQLite, AMC_TEST_PG unset) on the clean tree `{CODE}`: {FL[0]} collected, {FL[1]} passed, {FL[2]} skipped, {D['subtests']} subtests, exit {D['exit']} ({SECS} s); the floor did not move; ruff clean on the changed file (ruff on the whole tree: {T['ruff_repo']} findings, all in `engineering/ops-cloud` and `research/sales_advice`, files this run did not touch).",
    f"decision (archive part B): one block a part inside the execution panel; the check that counts is the newest one for the current revision; findings verbatim by the kind the server names; the mark offered only for a current revision within scope; the two lists read one after the other (no parallel pair added to a page on a file database). "
    "Carried design question (run 94, still open for the owner or the next ra 32): dates, addresses and phone numbers of a letter count as figures of the scope check and appear under the label «Số liệu».",
    f"counters {CA} (before {CB}): review 8 no. {N['review_no'] + 1} opens at the head of run {N['next_review_run']}, ra 32 no. 4 at the head of run {N['next_r32']} (each failed or lockless run moves them by one run).",
    f"records: ledger {NS['AMC-AUTO-DEV-LEDGER.md'][0]} rows changed, archive {NS['AMC-AUTO-DEV-ARCHIVE.md'][0]} lines (1 journal row, 1 decision row, 3 measure rows), lesson {LESSON}; sheet fields 10 and 11 grew by {G['10']} and {G['11']} characters (caps {T['cap10']} and {T['cap11']}); guard arguments 101 99 2 27 2 2 {F['items']['total']} {F['items']['done']}.",
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    "item commit: " + item + " | " + " | ".join(line.strip() for line in itemstat.split("\n") if "|" in line or "changed" in line),
    "DEFECT OF THIS RECORD (found by the spot check after the records commit; the lock was already released, so it stays for the next run to fix by an asserted swap): in the row «Sàn test» the closing script replaced the whole earlier head where it meant to replace its opening only, "
    "so the «Trước đó» link of the floor of run 100 lost its time and tree: it reads «" + LOST + "» instead of «Trước đó, lượt 22:52 ngày 14/12/2026 trên cây sạch `" + PAGE1 + "` (giao diện phần một của AD-60: `app/static/influence-desk.js`». "
    "The dry-run reading did not catch it because the region printout skips the floor row (it is compared as a whole string only in the spot check, which runs after the commit). A second slip of the record: the decision row of this run carries an ISO date where the decision rows before it carry dd/mm/yyyy (archive part B mixes both; not edited, the archive only gains lines).",
    f"checks: spot check {SPOT[len('RESULT: '):].split(' | ')[0]} (the one failed line is the floor link above; the check's own first three runs stopped on its own readers: an ISO date expected as dd/mm/yyyy, the previous journal row looked up by its write time instead of its start, a verdict line with two counts); "
    f"guard clean; shape ok; token scan clean ({scanned} files); dry runs: {len(dry)} before the real write ({len(stopped)} stopped on readers of the script itself, {len(provisional)} complete against a placeholder of the suite log while the suite was running, {len(real)} against the real log); "
    "the real preview differed from the provisional one only in the write time and the seconds of the suite (printed by script: rows-printed-101.txt). NOT run in this run: the PostgreSQL lab suite and mutations (no Python changed; the full suite was last run at run " + str(N["pg_run"]) + ").",
    f"ledger read: the whole ledger ({N['lines']} wrapped lines) was read by one read-only agent (report copied as ledger-read-report-101.txt; started {agent_start.strftime('%H:%M:%S')}, back {round(meta['totalDurationMs'] / 1000)} s later when the lock was {age_back // 60} minutes {age_back % 60} seconds old; {N['agent_tokens']} tokens, {N['agent_tool_uses']} tool uses); "
    "the main session did not read the whole ledger itself: it proved identity by delta and read every row it changed; `date` was read at every step; no scheduled activation was tallied while the lock was held.",
    f"left for the next runs: FIX the «Trước đó» link of the floor row (strings above) in the records write of run {N['next_run']}; then page part three (agreements), four and five (model `$W/tmp/r101.py`: helpers of the journeys in one function `tools`), `docs/INFLUENCE-OPERATIONS.md`, closing AD-60 at L3 in lab with all journeys and the full PostgreSQL suite.",
]
assert not any(secret in line for line in out)
(E / "summary-lines-101.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines;", copied, "files copied;", len(TOOLS), "tools; agent:", agent.name, round(meta["totalDurationMs"] / 1000), "s")
