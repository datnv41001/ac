"""Run 124, main session (the code agent died on the usage limit before writing anything): the TESTS of the refund
decision note, written first so that they run RED on the old code. Changes, on the clone tmp/r124-clone only:
  tests/test_billing_payments.py — helper audit_details_of; the reject test asserts the kept note; one test for both arms
                                  (the note is kept with the refund: decision, payments, audit event, empty without a note);
                                  one test for the lab alone (versions [1..5]; the trigger keeps the note fixed outside the
                                  decision step, read through the table owner);
  tests/test_billing.py          — the tamper numbers move to 6 and 7; the untouched line reads [1, 2, 3, 4, 5].
Line endings (CRLF) are kept. Applied once (marker tmp/r124m-tests.marker).
Usage: r124m_tests.py <clone> <W tmp>"""
import sys
from pathlib import Path

C, T = Path(sys.argv[1]), Path(sys.argv[2])
MARK = T / "r124m-tests.marker"
assert not MARK.exists(), "the tests were already written"


def patch(name, pairs):
    p = C / name
    raw = p.read_bytes().decode("utf-8")
    assert "\r\n" in raw, name
    s = raw.replace("\r\n", "\n")
    for old, new in pairs:
        assert s.count(old) == 1, (name, s.count(old), old[:70])
        s = s.replace(old, new)
    p.write_bytes(s.replace("\n", "\r\n").encode("utf-8"))
    print("patched", name, len(pairs))


HELPER_OLD = '''        return sorted((event, actor) for event, actor in db.execute(select(AuditEvent.event, AuditEvent.user_id).where(AuditEvent.subject_id == subject)))
'''
HELPER_NEW = HELPER_OLD + '''

def audit_details_of(subject, event):
    """The details of one audit event about one subject. On PostgreSQL it is read through the migration owner, as audit_of
    does; on SQLite through the database of this test arm."""
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
            assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
            return monitor.execute("SELECT details FROM audit_events WHERE subject_id=%s AND event=%s", (subject, event)).fetchone()[0]
    with Session(bind) as db:
        return db.scalar(select(AuditEvent.details).where(AuditEvent.subject_id == subject, AuditEvent.event == event))
'''
REJECT_OLD = '''    assert (rejected.status_code, rejected.json()["status"]) == (200, "rejected"), rejected.text
'''
REJECT_NEW = REJECT_OLD + '''    assert rejected.json()["decision_note"] == "Không rõ lý do", rejected.text  # the note of the decision is kept (run 124)
'''
BOTH_ARMS = '''

def test_the_note_of_a_refund_decision_is_kept_with_the_refund(api, clock):
    """The note the person who decides writes is kept with the refund: it comes back with the decision and with the
    payments, it rides the audit event of the decision, a decision without a note keeps an empty one, and the note of a
    decided refund is still the same after a second decision is refused."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(api, base, owner)
    paid = create(api, path + f"/invoices/{invoice['id']}/payments", owner,
                  {"amount_minor": 199000, "simulated_outcome": "succeeded", "request_key": key("pay")})
    refund_path = path + f"/payments/{paid['payment']['id']}/refunds"
    with_note = create(api, refund_path, owner, {"amount_minor": 50000, "reason": "Trả lại một phần", "request_key": key("note")})
    blank = create(api, refund_path, owner, {"amount_minor": 20000, "reason": "Trả lại phần khác", "request_key": key("blank")})
    assert (with_note["decision_note"], blank["decision_note"]) == ("", "")  # nothing is decided yet
    decided = api.post(path + f"/refunds/{with_note['id']}/decide", headers=owner["headers"],
                       json={"decision": "approve", "note": "Đúng quy trình hoàn của sandbox", "expected_version": 1})
    assert decided.status_code == 200, decided.text
    assert decided.json()["decision_note"] == "Đúng quy trình hoàn của sandbox", decided.text
    silent = api.post(path + f"/refunds/{blank['id']}/decide", headers=owner["headers"], json={"decision": "reject", "expected_version": 1})
    assert (silent.status_code, silent.json()["decision_note"]) == (200, ""), silent.text

    def refunds():
        return {held["id"]: held for payment in api.get(path + "/payments", headers=owner["headers"]).json()["payments"] for held in payment["refunds"]}

    assert (refunds()[with_note["id"]]["decision_note"], refunds()[blank["id"]]["decision_note"]) == ("Đúng quy trình hoàn của sandbox", "")
    assert audit_details_of(with_note["id"], "billing.refund_decided")["note"] == "Đúng quy trình hoàn của sandbox"
    assert audit_details_of(blank["id"], "billing.refund_decided")["note"] == ""
    refused(api.post(path + f"/refunds/{with_note['id']}/decide", headers=owner["headers"],
                     json={"decision": "reject", "note": "Đổi ý", "expected_version": 2}), 409, "không còn ở trạng thái này")
    assert (refunds()[with_note["id"]]["status"], refunds()[with_note["id"]]["decision_note"]) == ("approved", "Đúng quy trình hoàn của sandbox")
'''
ANCHOR = "\n\ndef test_the_run_spends_the_schedule_and_an_unpaid_subscription_is_frozen(api, clock):"
LAB_ONLY = '''

def test_the_note_of_a_refund_decision_is_kept_by_the_database(lab, clock):
    """The lab alone: the billing line reads [1, 2, 3, 4, 5]; the note is a column of the table that the trigger of the
    refund lets move in the decision step alone. The owner of the table writes where the runtime role may not (42501, read
    in the test above), so the law is read through the owner: the note cannot be set on a request still waiting, cannot
    change once the refund is decided, not even in the step that records an approved refund, while that same step without
    a change of the note passes; nothing of these writes stays committed."""
    owner = account(lab, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(lab, base, owner)
    paid = create(lab, path + f"/invoices/{invoice['id']}/payments", owner,
                  {"amount_minor": 199000, "simulated_outcome": "succeeded", "request_key": key("pay")})
    refund_path = path + f"/payments/{paid['payment']['id']}/refunds"
    waiting = create(lab, refund_path, owner, {"amount_minor": 10000, "reason": "Chờ duyệt", "request_key": key("waiting")})
    approved = create(lab, refund_path, owner, {"amount_minor": 50000, "reason": "Được duyệt", "request_key": key("approved")})
    decided = lab.post(path + f"/refunds/{approved['id']}/decide", headers=owner["headers"],
                       json={"decision": "approve", "note": "Ghi chú của người duyệt", "expected_version": 1})
    assert (decided.status_code, decided.json()["decision_note"]) == (200, "Ghi chú của người duyệt"), decided.text
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
        assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
        assert monitor.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() == [(1,), (2,), (3,), (4,), (5,)]

        def owner_writes(statement, refund):
            """The SQLSTATE of one write of the table owner, or None when the database took it; nothing stays committed."""
            try:
                monitor.execute(statement, (refund,))
                monitor.rollback()
                return None
            except psycopg.errors.Error as error:
                monitor.rollback()
                return error.sqlstate

        def note():
            return monitor.execute("SELECT decision_note FROM public.billing_refunds WHERE id = %s", (approved["id"],)).fetchone()[0]

        record = "UPDATE public.billing_refunds SET status = 'recorded', version = version + 1, record_reference = 'raw', recorded_at = now()"
        assert owner_writes("UPDATE public.billing_refunds SET decision_note = 'Changed' WHERE id = %s", approved["id"]) == "55000"
        assert owner_writes("UPDATE public.billing_refunds SET decision_note = 'Changed', version = version + 1 WHERE id = %s", waiting["id"]) == "55000"
        assert owner_writes(record + ", decision_note = 'Changed' WHERE id = %s", approved["id"]) == "55000"
        assert owner_writes(record + " WHERE id = %s", approved["id"]) is None  # the step itself is a move the owner may make
        assert note() == "Ghi chú của người duyệt"
'''
patch("tests/test_billing_payments.py", [
    (HELPER_OLD, HELPER_NEW),
    (REJECT_OLD, REJECT_NEW),
    (ANCHOR, BOTH_ARMS + ANCHOR),
])
p = C / "tests/test_billing_payments.py"
p.write_bytes(p.read_bytes().rstrip(b"\r\n") + b"\r\n" + LAB_ONLY.replace("\n", "\r\n").encode("utf-8"))
print("lab-only test appended")
patch("tests/test_billing.py", [
    ('''            assert billing_installed(owner)
            for statement in ("DROP TABLE amc_acl.billing_versions", "UPDATE amc_acl.billing_versions SET version = 5 WHERE version = 1",
                              "DELETE FROM amc_acl.billing_versions WHERE version = 2", "INSERT INTO amc_acl.billing_versions VALUES (6)"):
''', '''            assert billing_installed(owner)
            assert owner.scalars(text("SELECT version FROM amc_acl.billing_versions ORDER BY version")).all() == [1, 2, 3, 4, 5]
            for statement in ("DROP TABLE amc_acl.billing_versions", "UPDATE amc_acl.billing_versions SET version = 6 WHERE version = 1",
                              "DELETE FROM amc_acl.billing_versions WHERE version = 2", "INSERT INTO amc_acl.billing_versions VALUES (7)"):
'''),
])
MARK.write_text("tests written\n", encoding="utf-8")
print("tests written")
