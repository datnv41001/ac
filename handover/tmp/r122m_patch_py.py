# r122m_patch_py.py — run 122 (main session): corrections of the Python layer on the code clone after the review of the
# code the two agents wrote (both agents have finished). Every replacement must match exactly once (asserted).
# 1. The writers of part three use the helper every other admin-only route of the line uses, and its refusal.
# 2. A schedule that opens again on the same invoice is numbered after its last attempt (the SQL does the same), and the
#    rule of the attempt number is no longer 1 to 3.
# 3. The request key and the digest of a refund are never NULL (the table of 004 says NOT NULL).
# 4. The SQLite guard of a grant refuses an unpaid subscription, as the replaced policy and trigger of 004 do.
# Usage: r122m_patch_py.py <clone>
import sys
from pathlib import Path

clone = Path(sys.argv[1])


def patch(relative, replacements):
    path = clone / relative
    text = path.read_text(encoding="utf-8")
    for old, new in replacements:
        count = text.count(old)
        assert count == 1, f"{relative}: expected exactly one match, found {count}: {old[:70]!r}"
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8", newline="\n")
    print("patched", relative, "|", len(replacements), "replacements")


patch("app/billing_payments.py", [
    ('def admin(db, user, tenant_id):\n'
     '    """The membership of a writer of the tenant: an administrator or the owner decides everything of part three. A staff\n'
     '    member below the role is refused here; a client contact and a stranger stay refused as for an id that exists nowhere."""\n'
     '    membership = staff(db, user, tenant_id)\n'
     '    if membership.role not in ("admin", "owner"):\n'
     '        raise HTTPException(403, "Only an administrator or the owner of the tenant decides this")\n'
     '    return membership\n',
     'def admin(db, user, tenant_id):\n'
     '    """The membership of a writer of the tenant: an administrator or the owner decides everything of part three, through the\n'
     '    same gate as the other writes of the line that need the role; a client contact and a stranger stay refused as for an id\n'
     '    that exists nowhere."""\n'
     '    return staff(db, user, tenant_id, "admin")\n'),
    ('    for no, days in enumerate(retry_days(db, tenant_id), start=1):\n',
     '    # A schedule that opens again on the same invoice is numbered after the last attempt it carries.\n'
     '    base = db.scalar(select(func.max(BillingDunningAttempt.attempt_no)).where(BillingDunningAttempt.tenant_id == tenant_id,\n'
     '                                                                           BillingDunningAttempt.invoice_id == invoice.id)) or 0\n'
     '    for no, days in enumerate(retry_days(db, tenant_id), start=base + 1):\n'),
])

patch("app/billing_models.py", [
    ('        CheckConstraint("attempt_no BETWEEN 1 AND 3", name="billing_dunning_attempts_no"),\n',
     '        CheckConstraint("attempt_no > 0", name="billing_dunning_attempts_no"),\n'),
    ('    request_key: Mapped[str | None] = mapped_column(String(96), nullable=True)\n'
     '    request_digest: Mapped[str | None] = mapped_column(String(64), nullable=True)\n',
     '    request_key: Mapped[str] = mapped_column(String(96))\n'
     '    request_digest: Mapped[str] = mapped_column(String(64))\n'),
    ("                          AND p.closed_at IS NULL AND s.status<>'ended' AND s.plan_code=p.plan_code)\n"
     "       BEGIN SELECT RAISE(ABORT,'Work is granted in the open period of a subscription that has not ended'); END\"\"\",\n",
     "                          AND p.closed_at IS NULL AND s.status NOT IN ('ended','unpaid') AND s.plan_code=p.plan_code)\n"
     "       BEGIN SELECT RAISE(ABORT,'Work is granted in the open period of a subscription that has not ended'); END\"\"\",\n"),
])
