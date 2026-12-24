# r122m_patch_records2.py — run 122 (main session), second wording and robustness patch of the records tools.
# Found by reading the finished-mode preview (12:36) and the ledger's rule for runs without a lock (line 37):
#  - «Lịch»: the streak phrase «liên tiếp báo hoạt động trở lại» is wrong while the app reports `paused` («tạm dừng»);
#  - field 11 and two rows attribute 38/43/81 to the new file alone (16 passed, 19 skipped on SQLite by command);
#    they are the numbers of the five-file target;
#  - a run that ends without a lock adds a tally line (ledger line 37): the closing must count the unfolded lines
#    and add them to the «không có khóa» counter (the way r112.py folded four lines); with no unfolded line nothing changes;
#    such a run consumes no run number, so the targets of the next review and of the next rà 32 stay where they are
#  - each run without a lock leaves a note for its tally line in tmp/r122-lockless.json of the workspace; the closing quotes it;
#  - the spot check's schedule-shape check was vacuous on the «state same» side (a bare string is always true).
# The originals of the agent stay in tmp/r122-agent-original/; the state before THIS patch is kept in
# tmp/r122m-original-before-patch2/. Every replacement must match the number of times given (asserted).
# Applied once: a second call prints «already applied» and changes nothing. Usage: r122m_patch_records2.py
import pathlib
import shutil

T = pathlib.Path(__file__).resolve().parent
AGENT = T / "r122-agent-original"
BEFORE = T / "r122m-original-before-patch2"
BEFORE.mkdir(exist_ok=True)


def patch(name, marker, replacements):
    path = T / name
    text = path.read_text(encoding="utf-8")
    if marker in text:
        print(f"{name}: already applied")
        return
    if not (BEFORE / name).exists():
        shutil.copyfile(path, BEFORE / name)
    for old, new, times in replacements:
        count = text.count(old)
        assert count == times, f"{name}: «{old[:60]}» found {count}, expected {times}"
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"patched {name}: {len(replacements)} replacements applied")


TALLY_BLOCK = r'''tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
NEW_TALLY = tally_lines[folded_before:]  # the runs without a lock since the last closing: each adds one line before it ends (ledger, the line under the counters)
assert TALLY_DELTA >= 0 and values[3] == folded_before and all(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d (BUSY|BLOCKED) AD-59$", line) for line in NEW_TALLY), (len(tally_lines), folded_before, NEW_TALLY)
# each run without a lock leaves a note for its own tally line (tmp/r122-lockless.json of this workspace: a list of {tally, at, kind, cause}); the closing quotes it
NOTES_PATH = W / "tmp" / "r122-lockless.json"
NOTES = json.loads(NOTES_PATH.read_text(encoding="utf-8")) if NOTES_PATH.exists() else []
assert all(sum(1 for note in NOTES if note["tally"] == line) == 1 for line in NEW_TALLY), (NEW_TALLY, NOTES)
LOCKLESS_LIST = "; ".join(f"{note['at']} ({note['kind']}): {note['cause']}" for line in NEW_TALLY for note in NOTES if note["tally"] == line)
LOCKLESS_NOTE = f"Giữa lượt {values[0]} và lượt này có {words(TALLY_DELTA)} lượt không có khóa ({LOCKLESS_LIST}). " if TALLY_DELTA else ""
'''

patch("r122.py", "STREAK_OF = ", [
    # --- the tally of the runs without a lock: computed before the counters (it moves the fourth one)
    ('NEXT = c.fact(next_run=RUN + 1, prev_run=values[0])["next_run"]\nassert NEXT == 123, NEXT\n',
     'NEXT = c.fact(next_run=RUN + 1, prev_run=values[0])["next_run"]\nassert NEXT == 123, NEXT\n' + TALLY_BLOCK, 1),
    ("NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]\nassert NEW_COUNTERS == [122, 120, 2, 27, 7, 23], NEW_COUNTERS\n",
     "NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]\nassert NEW_COUNTERS == [122, 120, 2, 27 + TALLY_DELTA, 7, 23], NEW_COUNTERS\n", 1),
    ('tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]\n'
     'folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())\n'
     'TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before)["tally_delta"]\n'
     'assert TALLY_DELTA == 0 and values[3] == folded_before, (len(tally_lines), folded_before)\n',
     "NEXT_REVIEW_RUN, NEXT_R32 = int(sched.group(5)), int(ra32.group(4))  # a run without a lock consumes no run number: the targets of the review and of rà 32 stay (the closing library derives the review target from the counters; the first rehearsal of this patch moved them to 124 and 132 and the library refused)\n"
     "c.fact(next_review_run=NEXT_REVIEW_RUN, next_r32=NEXT_R32)\n", 1),
    # --- the streak of the schedule state says what the app reports: active again, or paused
    ("SAME = (PREV_STATUS == STATUS and EN_STATE == EN)  # the state itself must be the same, with its own enabled flag\n",
     "SAME = (PREV_STATUS == STATUS and EN_STATE == EN)  # the state itself must be the same, with its own enabled flag\n"
     "STREAK_OF = {\"active\": \"hoạt động trở lại\", \"paused\": \"tạm dừng\"}  # what a streak of runs reports: active again, or paused\n"
     "assert STATUS in STREAK_OF and PREV_STATUS in STREAK_OF, (STATUS, PREV_STATUS)\n", 1),
    (r'lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại", lich)', r'lượt thứ ([\w ]+?) liên tiếp báo (?:hoạt động trở lại|tạm dừng)", lich)', 1),
    (r'sau ([\w ]+?) lượt liên tiếp báo hoạt động trở lại", lich)', r'sau ([\w ]+?) lượt liên tiếp báo (?:hoạt động trở lại|tạm dừng)", lich)', 1),
    ('lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại" if SAME else', 'lượt thứ {words(ORD_AFTER)} liên tiếp báo {STREAK_OF[STATUS]}" if SAME else', 1),
    ('sau {words(ORD_BEFORE)} lượt liên tiếp báo hoạt động trở lại")', 'sau {words(ORD_BEFORE)} lượt liên tiếp báo {STREAK_OF[PREV_STATUS]}")', 1),
    # --- «Lịch»: the lockless count moves only when a line is unfolded (the targets of the review and of rà 32 stay)
    ('assert f"{words(RUN).capitalize()} lượt định kỳ" in NEW_LICH and LICHSTREAK in NEW_LICH, NEW_LICH[:400]\n',
     'assert f"{words(RUN).capitalize()} lượt định kỳ" in NEW_LICH and LICHSTREAK in NEW_LICH, NEW_LICH[:400]\n'
     'if TALLY_DELTA:  # the runs without a lock since the last closing are counted here; they consume no run number, so the targets of the review and of rà 32 stay\n'
     '    assert NEW_LICH.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])\n'
     '    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")\n', 1),
    # --- the checkpoint: the sentence on the next review and the next rà 32 names the same targets as the facts
    ('assert f"Lần review 8 kế (lần thứ 15) ở đầu lượt 123" in CPNEW', 'assert f"Lần review 8 kế (lần thứ 15) ở đầu lượt {NEXT_REVIEW_RUN}" in CPNEW', 1),
    ('assert "lần rà 32 kế (lần thứ tư) ở đầu lượt 131" in CPNEW', 'assert f"lần rà 32 kế (lần thứ tư) ở đầu lượt {NEXT_R32}" in CPNEW', 1),
    # --- the sentence on the runs without a lock: the journal row and «Lượt trước»
    ('trong tệp khóa); {MIGRATED}. "\n    + (f"Bộ mặc định trên cây sạch', 'trong tệp khóa); {MIGRATED}. "\n    + LOCKLESS_NOTE\n    + (f"Bộ mặc định trên cây sạch', 1),
    ('rồi lệnh migrate lab: {MIGRATED}. "\n    + READNOTE\n', 'rồi lệnh migrate lab: {MIGRATED}. "\n    + LOCKLESS_NOTE\n    + READNOTE\n', 1),
    ('"next_run": NEXT, "next_review_run": int(sched.group(5)), "next_r32": int(ra32.group(4)),',
     '"next_run": NEXT, "next_review_run": NEXT_REVIEW_RUN, "next_r32": NEXT_R32, "tally_delta": TALLY_DELTA, "tally_lines": NEW_TALLY, "lockless_note": LOCKLESS_NOTE,', 1),
    # --- the fold is written after the ledger (a failed write leaves the lines to count)
    ('    print("closing-facts written")\nprint(c.write())\n',
     '    print("closing-facts written")\nprint(c.write())\n'
     'if not DRY and TALLY_DELTA:  # the tally lines counted above are folded: the next closing starts after them (ledger, the line under the counters)\n'
     '    (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\\n", encoding="utf-8")\n'
     '    print("tally folded:", len(tally_lines))\n', 1),
    # --- wording: the numbers belong to the five-file target
    ("`tests/test_billing_payments.py` mới: SQLite", "`tests/test_billing_payments.py` mới chạy kèm bốn tệp đã có: SQLite", 2),
    ("và `unpaid`; SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt, ruff đạt); ",
     "và `unpaid`; cả nhóm tệp phép thử: SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt, ruff đạt); ", 1),
    ('       f"(SQLite {SV[\'passed\']} đạt {SV[\'skipped\']} bỏ qua, PostgreSQL lab {LV[\'passed\']} đạt), ruff đạt, fingerprint `{FP}`"',
     '       f"(cả nhóm tệp phép thử: SQLite {SV[\'passed\']} đạt {SV[\'skipped\']} bỏ qua, PostgreSQL lab {LV[\'passed\']} đạt), ruff đạt, fingerprint `{FP}`"', 1),
])

patch("r122_spotcheck.py", "facts[\"tally_delta\"]", [
    ('check(f"counters {counters}", counters == [122, 120, 2, 27, 7, 23])', 'check(f"counters {counters}", counters == [122, 120, 2, 27 + facts["tally_delta"], 7, 23])', 1),
    ("next review 123, next rà 32 at 131\",", "next review and next rà 32 as the facts say\",", 1),
    ('      (f"trạng thái `{app_now[\'status\']}` ở đầu lượt 121 và lượt 122 (" if app_before["state_same"] else',
     '      ((f"trạng thái `{app_now[\'status\']}` ở đầu lượt 121 và lượt 122 (" in lich) if app_before["state_same"] else', 1),
    ('       f"trạng thái `{app_now[\'status\']}` ở đầu lượt 122 (lượt 122 mở lúc " in lich and f"trước đó `enabled` {app_before[\'enabled\']}, trạng thái `{app_before[\'status\']}`" in lich)\n      and all(',
     '       (f"trạng thái `{app_now[\'status\']}` ở đầu lượt 122 (lượt 122 mở lúc " in lich and f"trước đó `enabled` {app_before[\'enabled\']}, trạng thái `{app_before[\'status\']}`" in lich))\n      and all(', 1),
    ('"lần thứ 15 mở ở đầu lượt 123", "lần kế ở đầu lượt 131 ", f"nhả khóa lúc',
     'f"lần thứ 15 mở ở đầu lượt {facts[\'next_review_run\']}", f"lần kế ở đầu lượt {facts[\'next_r32\']} ", f"nhả khóa lúc', 1),
])

patch("r122_c.sh", "TL=\"$(grep -c .", [
    ("# 25 DONE. The dry run runs", "# 25 DONE, the fourth plus the tally lines not folded yet (read from the workspace before the write). The dry run runs", 1),
    ('"$PY" -X utf8 "$T/r122.py" "$RM" "$WM" $MODEARG > "$L/$LB-write.out"',
     '# the runs without a lock since the last closing are counted by r122.py and folded by the REAL write: read the count BEFORE the write\n'
     '# (the first rehearsal of the lockless variant read it after the write: the count was back to 0 and the guard refused)\n'
     'TL="$(grep -c . "$L/run-tally.log" 2>/dev/null || echo 0)"; TF="$(tr -d \'[:space:]\' < "$L/run-tally.folded" 2>/dev/null || echo 0)"\n'
     'TD=$(( ${TL:-0} - ${TF:-0} )); echo "tally lines not folded before this closing: $TD"\n'
     '"$PY" -X utf8 "$T/r122.py" "$RM" "$WM" $MODEARG > "$L/$LB-write.out"', 1),
    ('"$PY" -X utf8 "$T/r72_guard.py" "$RM" "$WS/lab/RUN.lock" 122 120 2 27 7 23 62 25 > "$E/guard-$RUN.log" 2>&1; GD=$?',
     '"$PY" -X utf8 "$T/r72_guard.py" "$RM" "$WS/lab/RUN.lock" 122 120 2 $((27 + TD)) 7 23 62 25 > "$E/guard-$RUN.log" 2>&1; GD=$?', 1),
])
# the post-release tools that compare the counters with the facts file follow the fourth counter the same way
patch("r122_messages.py", 'F["tally_delta"]', [("assert C == [122, 120, 2, 27, 7, 23] and", 'assert C == [122, 120, 2, 27 + F["tally_delta"], 7, 23] and', 1)])
patch("r122_evidence.py", 'facts["tally_delta"]', [("assert facts[\"counters_after\"] == [122, 120, 2, 27, 7, 23] and", 'assert facts["counters_after"] == [122, 120, 2, 27 + facts["tally_delta"], 7, 23] and', 1)])
patch("r122_title.py", 'F["tally_delta"]', [('F["counters_after"] == [122, 120, 2, 27, 7, 23]', 'F["counters_after"] == [122, 120, 2, 27 + F["tally_delta"], 7, 23]', 1)])

assert (AGENT / "r122.py").exists() and (BEFORE / "r122_spotcheck.py").exists(), "the originals are kept"
print("agent originals kept:", sorted(p.name for p in AGENT.iterdir()), "| before this patch:", sorted(p.name for p in BEFORE.iterdir()))
