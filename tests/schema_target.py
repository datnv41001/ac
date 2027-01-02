"""What an upgrade rehearsal expects at its end. Historical milestones stay in the scripts; only the current release is described here."""
TARGET = 27


def after_upgrade(rows):
    """The rows read before an upgrade, as they must read after it: all unchanged, and schema 27's plan column empty on every older review."""
    return {**rows, "client_reviews": [({**row, "plan": None},) for row, in rows["client_reviews"]]}
