"""Run 121 (main session): two repairs of the lab-only tests the tests agent appended to tests/test_billing_balance.py on the
code clone (found by the pre-lock lab rehearsal, 44 passed and 2 failed):
  1 the race test sends the rival's INSERT through a raw psycopg connection, so its parameters must be %s, not the :name of
    SQLAlchemy (the server answered 500 «syntax error at or near ":"»);
  2 the other-kind failure test reads the id of the credit from a Response: it must take the JSON body.
Byte edit inside the appended part only: the committed prefix (31866 bytes with CRLF) must stay identical, every line CRLF.
Refuses to run twice. Usage: r121m_fixtests.py <code clone>"""
import subprocess
import sys
from pathlib import Path

clone = Path(sys.argv[1])
path = clone / "tests" / "test_billing_balance.py"
raw = path.read_bytes()
blob = subprocess.run(["git", "-C", str(clone), "show", "HEAD:tests/test_billing_balance.py"], capture_output=True, check=True).stdout
prefix = blob.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
assert raw[:len(prefix)] == prefix, "the committed prefix changed"
head, tail = raw[:len(prefix)], raw[len(prefix):]
EDITS = [
    ("VALUES (:id, :tenant, 'grant', 50000, NULL, NULL, 'Written outside the API', NULL, :key, :digest, :actor, CURRENT_TIMESTAMP)".encode("utf-8"),
     "VALUES (%s, %s, 'grant', 50000, NULL, NULL, 'Written outside the API', NULL, %s, %s, %s, CURRENT_TIMESTAMP)".encode("utf-8")),
    ('monitor.execute(RIVAL_CREDIT, {"id": str(uuid4()), "tenant": tenant, "key": body["request_key"], "digest": digest, "actor": owner["id"]})'.encode("utf-8"),
     'monitor.execute(RIVAL_CREDIT, (str(uuid4()), tenant, body["request_key"], digest, owner["id"]))  # a raw psycopg connection takes %s'.encode("utf-8")),
    (b'    done = lab.post(path + "/credits", headers=owner["headers"], json=body)\r\n    assert done.status_code == 201, done.text\r\n    assert audit_of(done["id"]) == [("billing.credit_recorded", owner["id"])]\r\n',  # the race test uses create(): a dict
     b'    done = lab.post(path + "/credits", headers=owner["headers"], json=body)\r\n    assert done.status_code == 201, done.text\r\n    assert audit_of(done.json()["id"]) == [("billing.credit_recorded", owner["id"])]\r\n'),
]
for old, new in EDITS:
    assert tail.count(old) == 1, (old[:60], tail.count(old))
    tail = tail.replace(old, new)
new = head + tail
assert new.count(b"\n") == new.count(b"\r\n") and new.count(b"\r\n") == raw.count(b"\r\n")
path.write_bytes(new)
print(f"repaired {len(EDITS)} places in the appended tests: {len(raw)} -> {len(new)} bytes, {new.count(bytes([13, 10]))} lines, CRLF only, prefix kept")
