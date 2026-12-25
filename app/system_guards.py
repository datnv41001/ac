"""Two guards of the whole system: what a model may send back, and what may happen to an audit event.

Model output: the gateway refuses a reply that is not JSON. `receive` also refuses a reply that Python reads but the database or
the digest of a draft cannot take: half a surrogate pair, a NUL character, NaN or Infinity, runaway nesting. Without it such a reply
stops the worker instead of using up one attempt. HTML inside a text field is text and stays as written: the API answers JSON, the
screens set textContent, and the landing page escapes every value.

Before that it refuses an address that is not loopback, see `model_routing`: every reply of the product comes through here.

Audit log: PostgreSQL gives the runtime login SELECT and INSERT on audit_events and nothing else. The triggers give a SQLite file the
same rule. They need no migration: SQLite creates them at every start."""

import json
import re

from sqlalchemy import event

from .database import Base
from .delivery import as_utc
from .models import AuditEvent
from .workforce_gateway import GatewayError, infer

NUL = re.compile(r"(?<!\\)(?:\\\\)*\\u0000")  # the escape itself, not a written backslash followed by "u0000"


def receive(config, body):
    """One reply of the model with its usage, or a GatewayError; the usage of a refused reply is kept."""
    from .model_routing import address_refusal
    if refused := address_refusal(config):
        raise GatewayError(refused)
    usage = None
    try:
        raw, inputs, outputs = infer(config, body)
        usage = (None, inputs, outputs)
        written = json.dumps(raw, ensure_ascii=False, allow_nan=False)
        written.encode("utf-8")
    except (RecursionError, ValueError):  # UnicodeEncodeError is a ValueError
        raise GatewayError("provider_or_format", usage) from None
    if NUL.search(written):
        raise GatewayError("provider_or_format", usage)
    return raw, inputs, outputs


def audit_entry(row: AuditEvent) -> dict:
    """An event as the listing shows it. SQLite drops the offset of a time, so the reader gets UTC with its offset."""
    return {column.key: getattr(row, column.key) for column in AuditEvent.__table__.columns} | {"occurred_at": as_utc(row.occurred_at)}


# INSERT OR REPLACE removes the old row without a DELETE trigger, so an id or a row number that exists is refused before the insert.
GUARDS = tuple(f"""CREATE TRIGGER IF NOT EXISTS audit_event_{name} BEFORE {when}
       BEGIN SELECT RAISE(ABORT,'The audit log is append-only'); END""" for name, when in (
    ("fixed", "UPDATE ON audit_events"),
    ("kept", "DELETE ON audit_events"),
    ("once", "INSERT ON audit_events WHEN EXISTS (SELECT 1 FROM audit_events WHERE id=NEW.id OR rowid=NEW.rowid)"),
))


@event.listens_for(Base.metadata, "after_create")
def install_audit_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS:
            connection.exec_driver_sql(guard)
