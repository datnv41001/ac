"""The statements of a read do not follow its rows: an agency with few records and one with many get the same count.

`measure_queries` holds the records and the reads; started by hand it also gives the times and compares the answers of two checkouts."""
from datetime import datetime, timedelta, timezone

from sqlalchemy.engine import Engine

import measure_queries as m

FEW, MANY = 4, 12
# Still one or two statements per row, on pages that end at 100, 50 and 50 rows: the summary of a knowledge revision lives in a frozen
# module, and an objective looks up its newest decision and its approved successor. The number per row may not rise.
PER_ROW = {"knowledge revisions": 1, "catalog items": 1, "objectives": 2}

# The reads that once followed their rows. The callbacks read every invoice and payment of the agency, so they grow with those.
BATCHED = {"lead desk", "service finance", "statements of work", "statements of work, customer", "quotes", "quotes, customer", "contracts", "contracts, customer",
           "influence briefs", "influence briefs, customer", "incidents", "incidents, customer", "tickets", "tickets, customer", "feature flags",
           "invoices", "payments", "credits"}


def test_the_statements_of_a_read_do_not_follow_its_rows(api):
    month = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m")
    few, many = (m.measure(api, Engine, m.seed(api, rows), 1, month) for rows in (FEW, MANY))
    grown = {name for name in few if many[name]["rows"] > few[name]["rows"]}
    assert BATCHED | set(PER_ROW) <= grown, sorted((BATCHED | set(PER_ROW)) - grown)  # the two agencies really differ
    worse = {}
    for name, small in few.items():
        large = many[name]
        assert small["status"] == large["status"] == 200, (name, small["status"], large["status"])
        allowed = small["statements"] + PER_ROW.get(name, 0) * (large["rows"] - small["rows"])
        if large["statements"] > allowed:
            worse[name] = (small["statements"], large["statements"], large["most_repeated"])
    assert not worse, worse
