"""Run 81: every character column of the four new tables next to the longest value the code can write into it. SQLite ignores the
width, the lab does not. Read-only.
Usage: r81_widths.py <repo>"""
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from sqlalchemy import String  # noqa: E402

from app import quotes  # noqa: E402
from app.quote_models import Order, Quote, QuoteLine, ServiceItem  # noqa: E402

limits = {}
for model in (quotes.Service, quotes.NewService, quotes.LineIn, quotes.Terms, quotes.NewQuote, quotes.OrderIn):
    for name, field in model.model_fields.items():
        rules = [type(item).__name__ + "=" + str(getattr(item, "max_length", getattr(item, "pattern", None))) for item in field.metadata
                 if type(item).__name__ in ("MaxLen", "Pattern")]
        limits[f"{model.__name__}.{name}"] = ", ".join(rules) or "-"
written = {"service_items": {"name": "Service.name", "description": "Service.description", "unit": "Service.unit", "currency": "Service.currency",
                             "request_key": "NewService.request_key", "request_digest": "sha256 hex", "id": "new_id()", "tenant_id": "path", "author_id": "user id"},
           "quotes": {"title": "Terms.title", "cover_note": "Terms.cover_note", "currency": "Terms.currency", "state": "longest value: withdrawn (9)",
                      "digest": "sha256 hex", "request_key": "NewQuote.request_key", "request_digest": "sha256 hex", "id": "new_id()", "client_id": "Client.id", "author_id": "user id"},
           "quote_lines": {"name": "ServiceItem.name", "unit": "ServiceItem.unit", "service_item_id": "ServiceItem.id", "id": "new_id()"},
           "orders": {"digest": "sha256 hex", "po_reference": "OrderIn.po_reference", "currency": "quotes.currency", "id": "new_id()", "ordered_by": "user id"}}
bad = 0
for model in (ServiceItem, Quote, QuoteLine, Order):
    for column in model.__table__.columns:
        if isinstance(column.type, String):
            source = written[model.__tablename__].get(column.name, "?")
            rule = limits.get(source, "fixed by the database or the path")
            print(f"{model.__tablename__}.{column.name:16} varchar({column.type.length}) <- {source} {rule}")
            named = source.split(".")[-1]
            for key, value in limits.items():
                if key.endswith("." + named) and value != "-" and "MaxLen" in value:
                    width = int(value.split("MaxLen=")[1].split(",")[0])
                    if width > column.type.length:
                        bad += 1
                        print(f"   TOO NARROW: {key} allows {width}, the column takes {column.type.length}")
print("columns too narrow:", bad)
