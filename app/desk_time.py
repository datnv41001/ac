"""The time of the commercial, billing, support, influence and webhook desks: one clock and one way to write a moment down."""
from sqlalchemy import text

from .knowledge_store import aware
from .models import utcnow


def clock(db):
    return db.scalar(text("SELECT clock_timestamp()")) if db.get_bind().dialect.name == "postgresql" else utcnow()


def stamp(value):
    """A time of a column in UTC, or None. SQLite hands column times back without their zone."""
    return None if value is None else aware(value).isoformat()
