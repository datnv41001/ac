"""Run 128 (main session), 04:46, after reading every records tool in full: the fixes of the review, as EXACT replacements with
asserted counts (a replacement that does not match exactly once stops the script before anything is written).
 (1) pytest flags: `-rs` REPLACES the default report chars fE, so the short summary names no FAILED test (run 113's logs hold
     none; verified on the real pytest 9.2.0 with a throwaway test) — both arms now run `-rfs --no-fold-skipped`, and every text
     that quotes the flags follows (the PG log header, field 11, the PG-row head, the journal row, the messages, the spot check,
     the rehearsal setup and its placeholder journeys summary);
 (2) the typed list of the moved evidence folders becomes a recorded fact (an unexpected folder must not stop the closing);
 (3) one typo in the evidence summary and one no-op line of part C.
Usage: r128m_fixflags.py <tmp dir>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])


def fix(name, pairs):
    p = T / name
    raw = p.read_bytes().decode("utf-8")
    eol = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    for old, new, count in pairs:
        assert text.count(old) == count, (name, old[:70], text.count(old), count)
        text = text.replace(old, new)
    p.write_bytes(text.replace("\n", eol).encode("utf-8"))
    print("fixed", name, len(pairs), "replacement(s)")


def header(name, new_comment):
    p = T / name
    raw = p.read_bytes().decode("utf-8")
    eol = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.replace("\r\n", "\n").split("\n")
    assert lines[0] == "#!/usr/bin/env bash" and lines.count("set -uo pipefail") == 1, (name, lines[0], lines.count("set -uo pipefail"))
    body = lines[lines.index("set -uo pipefail"):]
    p.write_bytes(eol.join([lines[0], *new_comment.split("\n"), *body]).encode("utf-8"))
    print("header rewritten", name, len(new_comment.split("\n")), "comment lines")


PG_COMMENT = """# Run 128 (label AD-59n), ARM 1 under the lock, started by the MAIN SESSION right after part A, in the background: the FULL PostgreSQL
# suite on the lab = the default suite with AMC_TEST_PG=1 and the lab environment sourced inside a subshell (the env file is never
# printed; no value of it reaches the log by this script). Flags of run 128: --tb=short -rfs --no-fold-skipped. -rs alone REPLACES
# pytest's default report chars fE, so the short summary names no FAILED test (the journeys log of run 113, run with -rs, holds
# none; verified on the real pytest 9.2.0); -rfs lists every failed and every skipped test; --no-fold-skipped prints one
# «SKIPPED <test id> - Skipped: <reason>» line per skipped test (the folded form points at the place the skip was RAISED — a
# fixture line for two of the six known skips).
# Log: logs/AD-59n-pg-full-1.log — first line «tree <hash> uncommitted=0 | full PostgreSQL suite (AMC_TEST_PG=1, lab env sourced),
# --tb=short -rfs --no-fold-skipped, started HH:MM:SS on YYYY-MM-DD», then pytest's output, last line «pytest exit=N».
# Exit file: logs/AD-59n-pg-full-1.exit («exit N») written the moment pytest ends (arm 2 starts on it). Times:
# logs/AD-59n-pg-full-1.times («start <epoch> | end <epoch> | wall <seconds>»). The PID of the pytest process is written to
# logs/AD-59n-pg-full-1.pid so that the main session can STOP arm 1 by the abort rule of the state note (arm 1 not ended 95 minutes
# after the lock was taken: touch logs/AD-59n-abort.txt first — it keeps arm 2 from starting — then kill that PID; the exit file is
# still written). Refuses to overwrite an existing log."""
JL_COMMENT = """# Run 128 (label AD-59n), ARM 2 under the lock, started by the MAIN SESSION right after arm 1 was started, in the background: it WAITS
# until arm 1 has written its exit file (poll of five seconds; gives up after two hours; refuses to start when logs/AD-59n-abort.txt
# exists), then runs every pytest-able browser journey file (all tests/browser_*.py minus the eight that need a live server:
# tmp/r128-journey-excluded.txt) in ONE sequential process with the lab environment sourced inside a subshell and AMC_TEST_PG=1 —
# the recipe of run 113 (tmp/r113_labjourneys.sh), with the flags of run 128: --tb=short -rfs --no-fold-skipped (-rs alone names no
# FAILED test; --no-fold-skipped gives one «SKIPPED <test id> - Skipped: <reason>» line per skipped test). The env file is never
# printed. No model URL is set, so a journey that needs the local model cannot call it.
# Log: logs/AD-59n-journeys-lab-1.log — first line «tree <hash> uncommitted=0 | browser journeys, lab branch (env sourced,
# AMC_TEST_PG=1), started HH:MM:SS on YYYY-MM-DD, after the PostgreSQL suite exit file: exit N», then «files:<N>», pytest's output,
# «pytest exit=N», «journeys end HH:MM:SS». The journeys write knowledge-browser-evidence/ into the repository root (not ignored):
# the folder is MOVED to logs/AD-59n-knowledge-browser-evidence-lab/ at the end and the tree must be clean again. Refuses to
# overwrite an existing log."""

header("r128_pg.sh", PG_COMMENT)
header("r128_labjourneys.sh", JL_COMMENT)
fix("r128_pg.sh", [
    ("--tb=short -rs, started $(date '+%H:%M:%S')", "--tb=short -rfs --no-fold-skipped, started $(date '+%H:%M:%S')", 1),
    ("--tb=short -rs --no-fold-skipped >> \"$LOG\" 2>&1 &", "--tb=short -rfs --no-fold-skipped >> \"$LOG\" 2>&1 &", 1),
])
fix("r128_labjourneys.sh", [
    ("--tb=short -rs --no-fold-skipped $FILES 2>&1", "--tb=short -rfs --no-fold-skipped $FILES 2>&1", 1),
])
fix("r128.py", [
    ("nạp env lab, `--tb=short -rs --no-fold-skipped`; `$W/logs/{PGNAME}`", "nạp env lab, `--tb=short -rfs --no-fold-skipped`; `$W/logs/{PGNAME}`", 1),
    ("sang danh sách thu thập và đọc lý do ở khối `-rs --no-fold-skipped`: {PG_SKIP_TEXT}", "sang danh sách thu thập và đọc lý do ở khối `-rfs --no-fold-skipped`: {PG_SKIP_TEXT}", 1),
    ("nạp env lab, `--tb=short -rs --no-fold-skipped`): ", "nạp env lab, `--tb=short -rfs --no-fold-skipped`): ", 1),
    ('assert MOVED == ["content-evidence", "marketing-studio", "unit-clarification"], MOVED\n',
     'assert MOVED, "the journeys left no evidence folder in the repository root"\n', 1),
    ("MV = c.fact(moved_folders=len(MOVED), evidence_moved=True)", "MV = c.fact(moved_folders=len(MOVED), moved_names=MOVED, evidence_moved=True)", 1),
])
fix("r128_spotcheck.py", [
    ("sang danh sách thu thập và đọc lý do ở khối `-rs --no-fold-skipped`: (.*?)\\. So với lần trước", "sang danh sách thu thập và đọc lý do ở khối `-rfs --no-fold-skipped`: (.*?)\\. So với lần trước", 1),
    ("(AMC_TEST_PG=1, lab env sourced), --tb=short -rs, started \")", "(AMC_TEST_PG=1, lab env sourced), --tb=short -rfs --no-fold-skipped, started \")", 1),
])
fix("r128_messages.py", [
    ("lab env sourced, `--tb=short -rs --no-fold-skipped`)", "lab env sourced, `--tb=short -rfs --no-fold-skipped`)", 1),
])
fix("r128_rehearse_setup.py", [
    ("lab env sourced), --tb=short -rs, started {NOW.strftime('%H:%M:%S')} on {LOCKDAY} (REHEARSAL placeholder: no suite run)",
     "lab env sourced), --tb=short -rfs --no-fold-skipped, started {NOW.strftime('%H:%M:%S')} on {LOCKDAY} (REHEARSAL placeholder: no suite run)", 1),
    ("    unfolded = [sumhdr] + [f\"SKIPPED {t.replace('/', chr(92))} - Skipped: {skiprs[t]}\" for t in s_ids]\n",
     "    unfolded = [sumhdr] + [f\"SKIPPED {t.replace('/', chr(92))} - Skipped: {skiprs[t]}\" for t in s_ids]\n"
     "    # -rfs: the short summary names every failed test too (the run-113 log used -rs alone and holds no FAILED line)\n"
     "    failed_lines = [f\"FAILED {t.replace('/', chr(92))} - AssertionError: (the first characters of the assertion message)\" for t in f_ids]\n", 1),
    ("        body,\n        *unfolded,\n", "        body,\n        *failed_lines,\n        *unfolded,\n", 1),
])
fix("r128_evidence.py", [
    ("hai logarm chép đủ", "hai log nhánh chép đủ", 1),
])
fix("r128_c.sh", [
    ('grep -q "^tree after arm 2: 0 uncommitted" /dev/null 2>/dev/null || true  # the moved-folder proof is the clean tree below\n', "", 1),
])
print("all fixes written")
