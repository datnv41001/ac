"""Run 75, read-only: the docstring and the first assertions of the tests the matrix section will cite, so that the «Điều được kiểm»
cell of each row says what the test really checks.
Usage: r75_docstrings.py <repo>"""
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
WANTED = {
    "test_support_desk.py": ["test_only_this_tenant_and_this_client_see_or_change_an_incident", "test_every_staff_write_leaves_one_audit_event_and_a_client_write_leaves_none"],
    "test_commercial.py": ["test_only_this_tenant_and_this_client_see_change_or_sign_a_statement_of_work", "test_a_client_of_another_tenant_named_in_the_body_cannot_receive_a_statement_of_work",
                           "test_a_price_or_scope_change_forces_a_new_signoff_of_the_current_revision", "test_every_staff_write_leaves_one_audit_event_and_a_client_signoff_leaves_none"],
    "test_billing.py": ["test_only_staff_of_this_tenant_read_change_cancel_or_grant_work", "test_every_staff_write_leaves_one_audit_event_and_a_replay_leaves_none",
                        "test_a_plan_change_and_a_cancellation_reconcile_the_entitlement_before_work_is_granted"],
    "test_influence.py": ["test_only_staff_write_and_only_the_contact_of_this_client_reads_and_approves", "test_the_client_approves_rights_claims_and_statements_before_the_brief_is_handed_over",
                          "test_every_staff_write_leaves_one_audit_event_and_a_client_approval_leaves_none"],
}
for file, names in WANTED.items():
    source = (repo / "tests" / file).read_text(encoding="utf-8")
    lines = source.split("\n")
    for name in names:
        start = next(n for n, line in enumerate(lines) if re.match(rf"^(async )?def {name}\(", line))
        end = next((n for n in range(start + 1, len(lines)) if re.match(r"^(?:async )?def |^@pytest", lines[n])), len(lines))
        body = lines[start:end]
        print(f"===== {file}::{name} | lines {start + 1}-{end} | {len(body)} lines")
        quoted = [line for line in body if line.strip().startswith(('"""', "'''"))]
        if quoted:
            first = next(n for n, line in enumerate(body) if line.strip().startswith(('"""', "'''")))
            print("DOC: " + " ".join(line.strip() for line in body[first:first + 10])[:1500])
        asserts = [line.strip()[:170] for line in body if re.search(r"\bassert |pytest\.raises\(", line)]
        for line in asserts[:26]:
            print("   " + line)
