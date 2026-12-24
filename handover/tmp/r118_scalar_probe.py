import sqlalchemy
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
seen = []
orig = Session.execute


def execute(self, statement, *a, **k):
    seen.append(type(statement).__name__)
    return orig(self, statement, *a, **k)


Session.execute = execute
with Session(create_engine("sqlite://")) as s:
    print("scalar ->", s.scalar(text("select 1")))
print("sqlalchemy", sqlalchemy.__version__, "| statements seen by the patched Session.execute during scalar():", seen)
