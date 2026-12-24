"""Run 94: derive $W/tmp/r94.py (the closing script of run 94) from r93.py in two stages. Stage 1: the facts block."""
from pathlib import Path

W = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/tmp")
p = W / "r94.py"
if not p.exists() or "--again" in __import__("sys").argv:
    p.write_bytes((W / "r93.py").read_bytes())
s = p.read_text(encoding="utf-8")


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep(r'''"""Run 93: AD-60 part one code (research list and shortlist of a handed-over brief: prospects of three kinds, client decisions
bound to the content digest, outcomes in order) committed at 7f27941 (migration influence/002_execution.sql v2,
app/influence_execution_models.py, app/influence_execution.py, SQLite/lab tests, 5/5 mutations killed).''',
    r'''"""Run 94: AD-60 part two code (drafts with numbered revisions, the rule-based scope check and the checked mark on a handed-over
brief) committed at 08940d2 (migration influence/003_drafts.sql v3, draft routes and models, SQLite/lab tests, 6/6 mutations killed).''')
rep('Usage: r93.py <repo> <W> [--dry] [--provisional]"""', 'Usage: r94.py <repo> <W> [--dry] [--provisional]"""')
rep('c = Closing(repo, W, DRY, "r93")', 'c = Closing(repo, W, DRY, "r94")')
rep('PREFIX, PREV, CODE, ITEM = "AD-60b", "d2ec7d8", "7f27941", "AD-60"', 'PREFIX, PREV, CODE, ITEM = "AD-60c", "2270d7a", "08940d2", "AD-60"')
rep('''    "app/influence_execution.py", "app/influence_execution_models.py", "app/main.py",
    "migrations/apply.py", "migrations/influence/002_execution.sql", "migrations/influence_contract.py", "migrations/registry-runtime.lock.json",''',
    '''    "app/influence_execution.py", "app/influence_execution_models.py",
    "migrations/apply.py", "migrations/influence/003_drafts.sql", "migrations/influence_contract.py", "migrations/registry-runtime.lock.json",''')
rep('for number in (27, 208, 206, 207, 1189, 737, 452, 43, 1200, 742, 458, 11, 6, 5, 8, 10, 18, 12, 13, 14):',
    'for number in (209, 208, 1200, 742, 458, 43, 1204, 746, 462, 21, 26, 12, 14, 6, 13, 10, 9, 4, 25, 2, 7):')
rep('assert len(NUMSTAT) == 9 and ADDED == 1180, NUMSTAT', 'assert len(NUMSTAT) == 8 and ADDED == 1134, NUMSTAT')
rep(r'c.log("AD-60a-release.log")).group(1))["prev_release"]', r'c.log("AD-60b-release.log")).group(1))["prev_release"]')
rep('assert 0 <= GAP <= 30, GAP', 'assert 0 <= GAP <= 45, GAP')
rep(r'''if line.startswith("ok ")) == 27, WD[-200:]''', r'''if line.startswith("ok ")) == 21, WD[-200:]''')
rep(r'''assert "influence versions now: [(1,)]" in c.log(f"{PREFIX}-lab-reinstall.log")
''', '')
rep('assert "support [1, 2, 3]" in VERSIONS and "influence [1, 2]" in VERSIONS', 'assert "support [1, 2, 3]" in VERSIONS and "influence [1, 2, 3]" in VERSIONS')
rep('''for name in ("lab-migrate.log", "lab-migrate-2.log"):
    assert "Migrations and releases are current." in c.log(f"{PREFIX}-{name}"), name''', '''for name in ("lab-migrate.log",):
    assert "Migrations and releases are current." in c.log(f"{PREFIX}-{name}"), name''')
rep('''for name in ("fingerprint-append.log", "fingerprint-append-2.log"):
    assert "RESULT: APPROVED" in c.log(f"{PREFIX}-{name}"), name''', '''for name in ("fingerprint-append.log",):
    assert "RESULT: APPROVED" in c.log(f"{PREFIX}-{name}"), name
for name in ("fingerprint-check.log", "fingerprint-check-2.log"):
    assert "RESULT: APPROVABLE" in c.log(f"{PREFIX}-{name}"), name''')
rep(r'''APPEND_AT = c.fact(append_at=datetime.fromtimestamp((W / "logs" / f"{PREFIX}-fingerprint-append-2.log").stat().st_mtime).strftime("%H:%M"))["append_at"]''',
    r'''APPEND_AT = APPEND1''')
rep(r'''assert len(KEYS) == 208 and KEYS[-3].startswith("9e5565ce9e6b") and KEYS[-1] != KEYS[-2], (len(KEYS), KEYS[-3:])''',
    r'''assert len(KEYS) == 209 and KEYS[-2][:12] == "a6e3d0530902" and KEYS[-1] != KEYS[-2], (len(KEYS), KEYS[-3:])''')
rep('assert HEAD and HEAD.group(3) == "9f537d1", san[:260]', 'assert HEAD and HEAD.group(3) == "7f27941", san[:260]')
rep('"line": "742 passed, 458 skipped in 0.00s", "ended": "00:00"})["provisional_default"]', '"line": "746 passed, 462 skipped, 43 subtests passed in 0.00s", "ended": "00:00"})["provisional_default"]')
rep('D = c.fact(provisional_default={"passed": 742, "skipped": 458,', 'D = c.fact(provisional_default={"passed": 746, "skipped": 462,')
rep('assert GROWTH == [5, 6] and D["passed"] + D["skipped"] == 1200 and SUB == 43, (D, OLD)', 'assert GROWTH == [4, 4] and D["passed"] + D["skipped"] == 1204 and SUB == 43, (D, OLD)')
rep('WRAP = (W / "tmp" / "r93-ledger-wrap.txt").read_text(encoding="utf-8")', 'WRAP = (W / "tmp" / "r94-ledger-wrap.txt").read_text(encoding="utf-8")')
rep('assert LINES_READ == 475 and NONEMPTY == 398, (LINES_READ, NONEMPTY)', 'assert LINES_READ == 477 and NONEMPTY == 400, (LINES_READ, NONEMPTY)')
rep('assert values == [92, 91, 1, 17, 2, 26], values', 'assert values == [93, 92, 1, 20, 3, 27], values')
rep('ORDINAL = {"hai": "ba", "ba": "bốn", "bốn": "năm"}', 'ORDINAL = {"hai": "ba", "ba": "bốn", "bốn": "năm", "năm": "sáu"}')
rep('assert "RESULT: 14 of 14 checks ok" in CROSS, CROSS[-300:]', 'assert "RESULT: 16 of 16 checks ok" in CROSS, CROSS[-300:]')
rep('CROSSED = c.fact(crossed=14)["crossed"]', 'CROSSED = c.fact(crossed=16)["crossed"]')
# verdicts and logs of this run: red, sqlite-3 (both files), the lab log of the whole pair after the mutations
rep('RED, SQ, LAB = verdict(f"{PREFIX}-red.log"), verdict(f"{PREFIX}-sqlite-5.log"), verdict(f"{PREFIX}-lab-4.log")',
    'RED, SQ, LAB = verdict(f"{PREFIX}-red.log"), verdict(f"{PREFIX}-sqlite-3.log"), verdict(f"{PREFIX}-lab-final.log")')
rep(r'''assert (RED[0], RED[2]) == ("5", "6") and (SQ[0], SQ[1], SQ[2]) == (None, "8", "10") and (LAB[0], LAB[1]) == (None, "18"), (RED, SQ, LAB)''',
    r'''assert (RED[0], RED[1], RED[2]) == ("4", "5", "10") and (SQ[0], SQ[1], SQ[2]) == (None, "12", "14") and (LAB[0], LAB[1]) == (None, "26"), (RED, SQ, LAB)''')
rep(r'''assert "RESULT: 5 of 5 mutations killed" in MUT and "tree after the mutations: []" in MUT, MUT[-400:]''',
    r'''assert "RESULT: 6 of 6 mutations killed" in MUT and "tree after the mutations: []" in MUT, MUT[-400:]''')
rep('MUTS = c.fact(mutations=5, killed=5, widths=27)["mutations"]', 'MUTS = c.fact(mutations=6, killed=6, widths=21)["mutations"]')
p.write_text(s, encoding="utf-8")
compile(s, "r94.py", "exec")
print("stage 1 ok")
