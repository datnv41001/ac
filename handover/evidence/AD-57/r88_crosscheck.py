"""Run 88: cross-check AD-57 sheet fields 10 & 11 against tests/test_support_ops.py and tests/test_support_desk.py by script
(review-10 rule: verify every claimed criterion against test code before writing 'Chưa làm')."""
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
ops = (repo / "tests" / "test_support_ops.py").read_text(encoding="utf-8")
desk = (repo / "tests" / "test_support_desk.py").read_text(encoding="utf-8")
preview = Path(sys.argv[2]).read_text(encoding="utf-8")
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8")

CHECKS = [
    ("help center draft/publish/archive + client visibility", "def test_help_center_draft_publish_archive_and_client_visibility(", ops),
    ("never-published archived draft hidden", "never-published", ops),
    ("support ticket lifecycle + staff_only + reopen + close + escalate", "def test_support_ticket_lifecycle_internal_notes_reopen_close_and_escalation(", ops),
    ("cross-tenant & cross-client 2x + raw SQL RLS & wanted=nobody", "def test_cross_tenant_and_cross_client_isolation_and_raw_sql_rls_and_triggers(", ops),
    ("raw SQL 42501 on wanted=nobody", "== \"42501\"", ops),
    ("audit trail 1 staff / 0 client", "def test_audit_trail_leaves_one_event_per_staff_write_and_none_for_client_writes(", ops),
    ("rival insertions & SQLite guards on every except branch", "def test_rival_insertions_and_sqlite_guards_on_every_except_branch(", ops),
    ("whitespace-only 422", "== 422", ops),
    ("startup gate support_versions v2 (ops)", "def test_startup_refuses_a_partial_support_desk_v2_line(", ops),
    ("startup gate support_versions v2 (desk)", "DELETE FROM amc_acl.support_versions WHERE version = 2", desk),
]
for label, needle, src in CHECKS:
    assert needle in src, label
    print(f"ok | {label}")

# Measure exact field 10 and field 11 growth in preview vs current ledger
old10 = next(line for line in ledger.splitlines() if line.startswith("| 10. Acceptance criteria |") and "support_versions" in line)
old11 = next(line for line in ledger.splitlines() if line.startswith("| 11. Test requirements |") and "test_support_ops.py" in line)
new10 = next(line for line in preview.splitlines() if line.startswith("| 10. Acceptance criteria |"))
new11 = next(line for line in preview.splitlines() if line.startswith("| 11. Test requirements |"))
g10, g11 = len(new10) - len(old10), len(new11) - len(old11)
print(f"growth | field 10: +{g10} chars (cap <= 700) | field 11: +{g11} chars (cap <= 500)")
assert 0 < g10 <= 700 and 0 < g11 <= 500, (g10, g11)
print("CROSSCHECK OK")
