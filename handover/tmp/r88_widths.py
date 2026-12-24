"""Run 88: verify every varchar(N) column in migrations/support_desk/002_help_tickets.sql matches app/support_ops_models.py
and accommodates the longest value the API can write."""
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
sql_text = (repo / "migrations" / "support_desk" / "002_help_tickets.sql").read_text(encoding="utf-8")

MAX_VALUES = {
    ("support_articles", "id"): 36,
    ("support_articles", "tenant_id"): 36,
    ("support_articles", "slug"): 80,
    ("support_articles", "category"): 40,
    ("support_articles", "title"): 160,
    ("support_articles", "audience"): max(len(x) for x in ("staff_only", "client_visible")),
    ("support_articles", "state"): max(len(x) for x in ("draft", "published", "archived")),
    ("support_articles", "author_id"): 36,
    ("support_articles", "updated_by"): 36,
    ("support_tickets", "id"): 36,
    ("support_tickets", "tenant_id"): 36,
    ("support_tickets", "client_id"): 36,
    ("support_tickets", "reporter_id"): 36,
    ("support_tickets", "assignee_id"): 36,
    ("support_tickets", "escalated_incident_id"): 36,
    ("support_tickets", "request_key"): 96,
    ("support_tickets", "request_digest"): 64,
    ("support_tickets", "priority"): max(len(x) for x in ("low", "normal", "high")),
    ("support_tickets", "status"): max(len(x) for x in ("open", "in_progress", "resolved", "closed")),
    ("support_tickets", "title"): 160,
    ("support_ticket_replies", "id"): 36,
    ("support_ticket_replies", "tenant_id"): 36,
    ("support_ticket_replies", "ticket_id"): 36,
    ("support_ticket_replies", "author_id"): 36,
    ("support_ticket_replies", "visibility"): max(len(x) for x in ("public", "staff_only")),
    ("support_ticket_replies", "request_key"): 96,
    ("support_ticket_replies", "request_digest"): 64,
}

table = None
found = {}
for line in sql_text.splitlines():
    m = re.match(r"CREATE TABLE public\.([a-z_]+)\s*\(", line.strip())
    if m:
        table = m.group(1)
        continue
    if table and line.strip().startswith(");"):
        table = None
        continue
    if table:
        cm = re.match(r"([a-z_]+)\s+varchar\((\d+)\)", line.strip())
        if cm:
            found[(table, cm.group(1))] = int(cm.group(2))

assert set(found) == set(MAX_VALUES), ("mismatch", set(found) ^ set(MAX_VALUES))
bad = []
for key, width in sorted(found.items()):
    needed = MAX_VALUES[key]
    status = "ok" if width >= needed else "TOO_NARROW"
    if status != "ok":
        bad.append((key, width, needed))
    print(f"{status:10s} | {key[0]}.{key[1]:22s} | varchar({width}) >= {needed}")

# Also cross-check ORM String(N) columns in SupportArticle, SupportTicket, SupportTicketReply
sys.path.insert(0, str(repo))
from app.support_ops_models import SupportArticle, SupportTicket, SupportTicketReply  # noqa: E402

orm_found = {}
for model in (SupportArticle, SupportTicket, SupportTicketReply):
    for col in model.__table__.columns:
        if getattr(col.type, "length", None) is not None:
            orm_found[(model.__tablename__, col.name)] = col.type.length
assert orm_found == found, ("ORM vs SQL width mismatch", {k: (orm_found.get(k), found.get(k)) for k in set(orm_found) | set(found) if orm_found.get(k) != found.get(k)})
print(f"VERIFIED {len(found)} varchar columns: SQL == ORM and all >= max code length; bad={len(bad)}")
sys.exit(1 if bad else 0)
