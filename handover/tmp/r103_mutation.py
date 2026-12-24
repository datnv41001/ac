"""Run 103 (AD-54): one mutation of the fix, in memory only (the tree is not touched): the new stamp is replaced by the plain
clock, so two events of one clock step tie again. The regression test must go red.
Usage (from the repository root, with PYTHONPATH=.): python -X utf8 r103_mutation.py"""
import sys

import pytest

from app import delivery
from app.models import utcnow

delivery.next_entry_stamp = lambda db, review: utcnow()
sys.exit(pytest.main(["-q", "-p", "no:cacheprovider", "--tb=short", "tests/test_review_lifecycle.py::test_history_keeps_the_order_of_events_that_share_one_clock_tick"]))
