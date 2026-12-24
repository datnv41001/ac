"""Run 93: cross-check what sheet field 10 and field 11 claim about part one against the test file and the logs of the run.
Usage: r93_crosscheck.py <repo> <W>"""
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
test = (repo / "tests" / "test_influence_execution.py").read_text(encoding="utf-8")
files = {name: (repo / name).read_text(encoding="utf-8") for name in ("app/influence_execution.py", "app/influence_execution_models.py", "migrations/influence/002_execution.sql")}
log = lambda name: (W / "logs" / f"AD-60b-{name}.log").read_text(encoding="utf-8", errors="replace")
CHECKS = [
    ("closing journey on both arms", "def test_the_client_decides_on_the_shortlist_and_staff_record_what_happened" in test and "18 passed" in log("lab-4") and "8 passed, 10 skipped" in log("sqlite-5")),
    ("red on the old code before the change", "5 failed, 6 skipped" in log("red")),
    ("a draft brief takes no prospect: 409", '409, "draft"' in test),
    ("outcome order and final outcome: 409", '409, "contact"' in test and '409, "ended"' in test),
    ("another tenant and another client, twice, with a control", test.count("for _ in range(2):") >= 3 and "ElsewhereProspects" in test and 'bob["headers"]' in test and "stranger['tenant']" in test),
    ("raw SQL with the transition nobody may make (42501)", test.count('== "42501"') >= 6 and test.count("raw_sqlstate(") >= 12 and "outcome='contacted', outcome_at=clock_timestamp(), outcome_by=:u\"), {\"id\": final" in test),
    ("one audit event per staff write, none for a decision", "def test_every_staff_write_leaves_one_audit_event_and_a_client_decision_leaves_none" in test and "influence.prospect_outcome" in test),
    ("a rival write per except branch on the lab (five), a failure injected on SQLite for four branches, five mutations killed",
     test.count("run_with_rival(rival(") == 5 and test.count("refused_by(lambda:") == 3 and test.count("run_with_flush_error(lambda: IntegrityError(") == 1 and "RESULT: 5 of 5 mutations killed" in log("mutate")),
    ("whitespace-only content: 422", 'prospect(name="   ")' in test and '.status_code == 422' in test),
    ("startup gate at version 2 in both files", "test_startup_refuses_a_partial_influence_line_at_version_2" in test and 'DELETE FROM amc_acl.influence_versions WHERE version = 2' in test),
    ("five refusal branches in the module", files["app/influence_execution.py"].count("    except IntegrityError:") == 1 and files["app/influence_execution.py"].count("    except DBAPIError:") == 4),
    ("no parent row lock on any path", "lock=True" not in files["app/influence_execution.py"] and ".with_for_update(" not in files["app/influence_execution.py"]),
    ("the trigger names nobody, the guards count twelve, the check constraint carries coalesce", "ELSE 'nobody' END" in files["migrations/influence/002_execution.sql"] and files["app/influence_execution_models.py"].count("CREATE TRIGGER IF NOT EXISTS influence_") == 12 and "coalesce(length(trim(reason)), 0) > 0" in files["migrations/influence/002_execution.sql"]),
    ("widths, inventory, ruff, fingerprint before each migrate", "BAD widths: 0" in log("widths") and "1 passed" in log("inventory") and "All checks passed!" in log("ruff") and log("fingerprint-append").count("RESULT: APPROVED") == 1 and log("fingerprint-append-2").count("RESULT: APPROVED") == 1),
]
bad = 0
for label, ok in CHECKS:
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} | {label}")
print(f"RESULT: {len(CHECKS) - bad} of {len(CHECKS)} checks ok")
sys.exit(1 if bad else 0)
