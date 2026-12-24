"""Run 117: add the lessons of the run to four feedback notes (one clause each, appended) and update their hooks and the hook of
the project note in MEMORY.md. Every index anchor must be found once. Backups: $W/logs/memory-before-r117/.
Usage: r117_feedback.py <memory dir>"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])


def eol_of(raw):
    return "\r\n" if b"\r\n" in raw else "\n"


CLAUSES = {
    "amc-read-the-preview-not-only-the-lint.md": (
        "\n\n**Run 117.** The records agent rehearsed five passes and read its own preview: `problems 0`. My own reading of its rehearsal preview (word-level spans, then `$W/tmp/r117_dupecheck.py` counting phrases parent -> commit on the rehearsal clone) found a DOUBLED passage in the checkpoint "
        "(the replacement of «Việc ưu tiên» ended with the very sentence that followed the matched span, so «; bảng điều khiển … `AD-60` đóng … lưu trữ phần E).» stood twice), a sentence naming a code agent as the author of a page the main session had written, "
        "and a count «7 lần đỏ vì lỗi phía phép thử» where the logs show four test-side and three page-side runs. **How to apply:** after an agent's rehearsal read its preview yourself, count the phrases of every rewritten long passage parent -> commit (a doubled passage shows as +1), and split a count by cause from the logs before it is written.\n"),
    "amc-rehearse-before-lock.md": (
        "\n\n**Run 117 (a page run; lock held 12 minutes 23 seconds).** Page and journey were written by the main session on a clone (the journey red on the old page in a second clone holding only the new test file; the default suite rehearsed on a copy with the fingerprint recorded in the copy: about 7.5 minutes, and it gave the exact numbers); "
        "the closing script and the lock-phase scripts were written by an agent and rehearsed by it in both modes. Four faults still appeared only under the lock: (1) `r117_journey.sh` used `$T` without defining it (`set -u`: «T: unbound variable») — the one script the agent could not rehearse; "
        "(2) the first dry ran before the after-measure of the model calls (again); (3) the parser of the observation file had only seen the agent's placeholder (a dict) while the real file is a list; (4) the records named the WRITE time as the time of the sheet amendment. "
        "**How to apply:** before the lock run `bash -n` on every shell script and invoke each one at least up to its first real line; put a REAL observation file from the clone rehearsal into the rehearsal workspace; take the after-measure before the first dry run; read the times of earlier commits from Git. "
        "Run the journey before the default suite (it is timing-sensitive). `$W/tmp/r117_evidence.py` refuses a second run once files were added after its first: add every extra copy before its first run, or move its three lists away and rerun it.\n"),
    "amc-browser-journey-import-file-client-fixture.md": (
        "\n\n**Run 117 (the «Hóa đơn» section of `#/billing`, a second journey in `tests/browser_billing.py`).** (a) A module that imports a function under its own name (`from .billing import clock` in `app/billing_invoicing.py`) does not follow `monkeypatch.setattr(app.billing, \"clock\", fake)`: patch every module that reads it, or the page shows the real date beside the fake one (found by reading the code before the first run). "
        "(b) Compute a test's expected amounts from the same formula as the page: 199000 minor units is «1.990,00», and a typed «199.000,00» cost a red run. (c) `get_by_label(\"Tỷ lệ (phần nghìn)\")` found nothing because the label read «Tỷ lệ (phần nghìn, 0 đến 1000)»: partial text must be a true substring of the label (rename the label rather than widen the lookup). "
        "(d) `toLocaleString('vi-VN', {dateStyle:'short', timeStyle:'short'})` prints «00:00 1/1/26» and `toLocaleDateString('vi-VN')` prints «1/1/2026»: write a date with padded parts by hand when a test asserts it. (e) The server orders a list (`effective_from desc`): assert the server's order, not the order in which the values were typed. "
        "(f) `browser.new_page(..., timezone_id=\"UTC\")` makes a `datetime-local` value typed on the page and an ISO instant read from the API the same instant whatever the zone of the machine is. (g) A second journey in a file writes its own observation file (`browser-observations-invoices.json`) and its own picture prefix (`invoices-<stage>-…`); the shared `clock` fixture gained a second `setattr` without touching the first journey. "
        "Seven red runs with the new page came before the green one (four on the test side, three on the page side); all are kept in `evidence/AD-59/journey-clone-runs-117.log`.\n"),
    "amc-closing-library-gotchas.md": (
        "\n\n**Run 117.** A closing script that rewrites a sentence with `old = re.search(«Việc ưu tiên: … tới đây»), c.swap(CP, old, new)` doubles text when `new` ends with the words that FOLLOW the matched span (the readdelta reading shows it as an insert of the same passage; `problems 0` says nothing): end `new` where the match ends. "
        "The records rows named the records write time (`AT`) as the time of the sheet amendment; the sheet commit is earlier (read `%ci` of the sheet commit from Git). A spot check that counts a repaired phrase in the WHOLE ledger turns red when another row quotes the phrase (the «Lượt trước» row names the repairs): count inside the repaired row. "
        "`r117_dupecheck.py <repo> <commit>` compares phrase counts of a commit with its parent; a remark that QUOTES a repaired phrase makes that count +1 too, so read the occurrences before calling it a doubling.\n"),
}
for name, clause in CLAUSES.items():
    path = MEM / "feedback" / name
    raw = path.read_bytes()
    eol = eol_of(raw)
    text = raw.decode("utf-8")
    assert "Run 117" not in text, f"{name} already has a run 117 clause"
    path.write_bytes((text.rstrip("\r\n") + eol + clause.replace("\n", eol)).encode("utf-8"))
    print(f"{name}: clause of {len(clause)} characters appended")

index = MEM / "MEMORY.md"
raw = index.read_bytes()
eol = eol_of(raw)
text = raw.decode("utf-8")
HOOKS = [
    ("state after run 116: HEAD `a41a73b`, AD-59 part one has its code (floor 1253/769/484/43), its page is next;",
     "state after run 117: HEAD `3e48298`, AD-59 part one has its code and its page (floor 1253/769/484/43), the except-branch mutations and the fixed acceptance journey are next;"),
    ("and the real preview compared with the rehearsal's after masking values. (per-run detail: 16 further clauses",
     "and the real preview compared with the rehearsal's after masking values; run 117: an agent's own clean preview hid a doubled passage and a wrong-author sentence — read it yourself and count phrases parent -> commit. (per-run detail: 17 further clauses"),
    ("(about 8 minutes when idle), 17 minutes held",
     "(about 8 minutes when idle), 17 minutes held; run 117: `bash -n` and a real output file for every lock-phase script, 12 minutes held"),
    ("so fixture `api` gets the file database. (per-run detail: 8 further clauses live in the topic file; 8 of them moved from the index on 2026-12-15).",
     "so fixture `api` gets the file database; run 117: patch the clock in every module that imported it by name, compute a test's expected amounts by the page's formula, `get_by_label` partial text must be a substring of the label. (per-run detail: 9 further clauses live in the topic file; 8 of them moved from the index on 2026-12-15)."),
    ("the gap to the previous release is measured between dates. (per-run detail: 41 further clauses",
     "the gap to the previous release is measured between dates; run 117: a `c.swap` whose new text ends with the words after the match doubles a passage, and the sheet time is read from Git. (per-run detail: 42 further clauses"),
]
for a, b in HOOKS:
    assert text.count(a) == 1, (a[:60], text.count(a))
    text = text.replace(a, b)
index.write_bytes(text.encode("utf-8"))
print(f"MEMORY.md: {len(HOOKS)} hooks updated, {len(raw)} -> {len(text.encode('utf-8'))} bytes")
