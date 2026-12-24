"""Run 124 (main session), after the release: the memory of the session. (1) the index line of the in-progress note becomes the
line of amc-run-124-closed.md; the in-progress file is deleted by the caller after this script; (2) the index line of the
project-location memory is rewritten short and its topic file gets the «Current state after run 124» bullet (the bullet of
run 123 demoted); (3) feedback topic files gain the run-124 clauses; (4) every index line longer than 420 chars keeps its first
clause only — every later clause that is not already in its topic file is appended there first (nothing is lost).
Usage: r124m_memory_patch.py <memory dir>"""
import re
import sys
from pathlib import Path

M = Path(sys.argv[1])
IDX = M / "MEMORY.md"
raw = IDX.read_bytes().decode("utf-8")
eol = "\r\n" if "\r\n" in raw else "\n"
lines = raw.replace("\r\n", "\n").split("\n")

NEW124 = ("- [AMC run 124 closed](amc-run-124-closed.md) — run 124 (AD-59j) CLOSED 17/12/2026 20:47 (lock 943 s): the note of a refund "
          "decision kept on the row (migration 005, billing line [1..5], fingerprint `2d202fae656d` no. 222); commits `f338289` / "
          "`2fb45c4` / `3ac49c4`; counters 124/122/2/45/1/25; floor 1313/795/518/43; next run 125 = the `except` mutations of part "
          "three on the changed route; detail in the file")
LOC = ("- [AMC project location & env caveats](amc-project-location-and-env-caveats.md) — work only on local `main` in "
      "`Documents\\Codex\\2026-11-23\\o\\outputs\\AMC-STRATEGY-PROVENANCE-01\\main` (`AMC-MAIN-INTEGRATION` is read-only; no push until "
      "the user asks); a 15-minute automation sends each run as the next prompt; READ the note's «Current state after run» bullet "
      "FIRST, then `docs/AMC-AUTO-DEV-LEDGER.md`; user writes Vietnamese; state after run 124 is in the file")
STATE = ("- Current state after run 124 (17/12/2026 20:47): HEAD `3ac49c4`, tree clean; run 124 (AD-59j) is closed — commits `f338289` "
         "(sheet), `2fb45c4` (code of the refund decision note: migration `005_refund_note.sql`, billing line `[1, 2, 3, 4, 5]`), "
         "`3ac49c4` (records); counters 124/122/2/45/1/25/62/25; review 8 #16 and rà 32 #4 both at the head of run 131; floor "
         "1313/795/518/43 on `2fb45c4`; fingerprint `2d202fae656d` no. 222; lab at billing [1, 2, 3, 4, 5] (the migrate of run 124 "
         "applied 005), `amc-auto-model` absent, full PostgreSQL suite NOT re-run on the rebuilt lab; AD-59 IN_PROGRESS: run 125 = "
         "the `except` mutations of the routes of part three on the changed `decide_refund` route, then the fixed acceptance "
         "journeys of parts two and three, `docs/BILLING-OPERATIONS.md`, a later page run shows the note; the state, hazards, "
         "closing models and per-run history are in the note (the run-123 and run-122 bullets are kept below as superseded); "
         "details of run 124 in [[amc-run-124-closed]].")

i124 = [i for i, l in enumerate(lines) if l.startswith("- [AMC run 124 in progress](amc-run-124-in-progress.md)")]
assert len(i124) == 1, i124
lines[i124[0]] = NEW124
iloc = [i for i, l in enumerate(lines) if l.startswith("- [AMC project location & env caveats](amc-project-location-and-env-caveats.md) —")]
assert len(iloc) == 1, iloc
lines[iloc[0]] = LOC

# (2) the topic file of the project location: the state bullet of run 124 on top, run 123 demoted
loc = M / "amc-project-location-and-env-caveats.md"
t = loc.read_bytes().decode("utf-8")
leol = "\r\n" if "\r\n" in t else "\n"
tl = t.replace("\r\n", "\n").split("\n")
if any(l.startswith("- Current state after run 124") for l in tl):
    print("project location: the state bullet of run 124 already stands (the first run of this script stopped after step 2)")
else:
    old = [i for i, l in enumerate(tl) if l.startswith("- Current state after run 123")]
    assert len(old) == 1, old
    tl[old[0]] = tl[old[0]].replace("- Current state after run 123", "- Superseded state bullet after run 123", 1)
    tl.insert(old[0], STATE)
    loc.write_bytes(leol.join(tl).encode("utf-8"))
    print("project location: state bullet of run 124 inserted at line", old[0] + 1)

# (3) the feedback topic files gain the clauses of run 124 (appended at the end)
CLAUSES = {
    "feedback/amc-read-the-preview-not-only-the-lint.md": [
        "Run 124 (2026-12-17): the records agent wrote its texts BEFORE the second ledger reader had finished, so the journal row and «Lượt trước» said «the full ledger read of this run is not done» while it was done — when two agents are launched together after a usage reset, fold the reader's result into the closing by a patch (its coverage read from the report file as a fact). Behind `problems 0` of a green rehearsal: «Lịch» lost the word `enabled` (a swap anchored on `enabled` 0), «Lượt trước» ended mid-sentence exactly like the row it replaced, the «Lab» row gave the story of 005 to `004_payments.sql`, the checkpoint lost the page description of part three (the swap ate «Thanh toán giả định» … «nằm ngoài fingerprint)»), «Bắt đầu bằng» lost `app/static/` and `tests/browser_billing.py` (the next page run needs them), the evidence summary said «Bốn dòng» for six archive rows, an English word stood in a Vietnamese decision cell. Found by reading every changed passage of the token diff; patched, then three more rehearsals (2: a decimal-comma number not a fact; 3: the new check's own anchor forgot the closing parenthesis)."],
    "feedback/amc-run-preparation-pitfalls.md": [
        "Run 124 (2026-12-17): both agents of the first preparation died on the 5-hour usage limit at 19:11 (reset 19:43:33) — the main session wrote the code itself (tests first, red then green) and relaunched a reader and a records agent at 19:44; keep working in the foreground with poll loops of short sleeps while background agents run (the completion notification does not wake an idle turn). A `git clone --shared` cannot pass the default suite: 29 adapter tests fail («Reviewed adapter is unavailable on this checkout») until `auto_runtime_lock.py check` → `append` records the clone's fingerprint in the CLONE's lock record (`tmp/r124m_fp_clone.sh`); the ignored `models/` is not in a clone. Scratch copies of the lab database (`tmp/r124m_scratch.py create|publish|facts|control|arm|drop`, names `amc_test_r124_*`): the publisher path is rehearsed with `migrations/apply.py` OF THE CLONE against the copy, and a control copy without the new trigger line shows which write the new test really catches."],
    "feedback/amc-new-table-sqlite-vs-postgres.md": [
        "Run 124 (2026-12-17): a migration built from the text of the migration before must keep the whole function header — the generator replaced «CREATE FUNCTION amc_acl.billing_refund_step() RETURNS trigger» by a CREATE OR REPLACE without the result type («function result type must be specified», caught only by running the real publisher on a scratch copy: cut from «CREATE FUNCTION» to «END $$;» and change the head by one word, never by a replacement of the head). A new line of a PostgreSQL trigger needs its mirror in the SQLite `GUARDS` (sheet field 9): write the SQLite raw-write test first (the record step with a change of the new column must abort with the trigger's message), then add the line. The code of version N+1 does not start on a lab at version N («Run the migration publisher to install the billing module»): migrate and code go together."],
    "derive-counters-and-silent-checks.md": [
        "Run 124: the post-release driver copied the nine-seed loop of run 123 while the spot check of the run carried six seeds — seed 7 was refused after an 18-minute token scan and the labels and evidence did not run; take the seed count from the tool (a `--seeds` line or a count in its header) and let the driver accept «after-scan» so a repaired driver does not repeat the scan. A number with a decimal comma written into a record must be registered as a fact in that form (`c.fact(seconds=value.replace('.', ','))`)."],
}
for name, clauses in CLAUSES.items():
    p = M / name
    t = p.read_bytes().decode("utf-8")
    ceol = "\r\n" if "\r\n" in t else "\n"
    body = t.rstrip("\r\n")
    for clause in clauses:
        if clause[:40] in t:  # a second run of this script: the clause already stands
            continue
        body += ceol + ceol + clause
    p.write_bytes((body + ceol).encode("utf-8"))
    print("clauses appended:", name, len(clauses))

# (4) the long index lines keep their first clause; the others go into their topic files when not there yet
moved = kept = 0
for i, l in enumerate(lines):
    if not l.startswith("- [") or len(l) < 420 or i in (i124[0], iloc[0]):
        continue
    m = re.match(r"^- \[([^\]]+)\]\(([^)]+)\) — (.*)$", l)
    if not m:
        continue
    title, rel, detail = m.group(1), m.group(2), m.group(3)
    parts = detail.split("; ")
    topic = M / rel
    if not topic.exists():
        continue
    t = topic.read_bytes().decode("utf-8")
    ceol = "\r\n" if "\r\n" in t else "\n"
    extra = []
    for part in parts[1:]:
        if part.strip() and part not in t:
            extra.append(part)
    if extra:
        topic.write_bytes((t.rstrip("\r\n") + ceol + ceol + "Clauses moved from the index line on 2026-12-17:" + ceol + "".join("- " + x + ceol for x in extra)).encode("utf-8"))
        moved += len(extra)
    first = re.sub(r"\s*\(per-run detail:.*$", "", parts[0]).rstrip()
    lines[i] = f"- [{title}]({rel}) — {first} (per-run detail in the topic file)"
    kept += 1
IDX.write_bytes(eol.join(lines).encode("utf-8"))
print("index lines shortened:", kept, "| clauses moved into topic files:", moved, "| MEMORY.md now", IDX.stat().st_size, "bytes")
print("longest index line now:", max(len(l) for l in lines), "chars")
