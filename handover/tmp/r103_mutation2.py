"""Run 103 (AD-54), second attempt of the mutation: the first mutant read the clock through the name of this script (the real
clock), not through the name of the module under test, so the test's frozen clock did not reach it and the mutant survived for a
reason of the mutant. In memory only.
Usage (from the repository root, with PYTHONPATH=.): python -X utf8 r103_mutation2.py"""
import sys

import pytest

from app import delivery

delivery.next_entry_stamp = lambda db, review: delivery.utcnow()
sys.exit(pytest.main(["-q", "-p", "no:cacheprovider", "--tb=short", "tests/test_review_lifecycle.py::test_history_keeps_the_order_of_events_that_share_one_clock_tick"]))
