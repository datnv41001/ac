"""PLACEHOLDER of the records rehearsal of run 119: the pure proration arithmetic with the hand numbers of the design
brief of part two of AD-59 (starter 199000, team 799000, scale 2990000; 30-day periods). The real test file of part two
is written by the code agent; this file only proves the arithmetic the ledger describes."""

from datetime import timedelta

from app.billing_balance import prorated

MONTH = timedelta(days=30)


def test_a_positive_difference_scales_the_remaining_fraction():
    assert prorated(199000, 799000, timedelta(days=10), MONTH) == 200000
    assert prorated(199000, 799000, timedelta(days=7), MONTH) == 140000


def test_a_whole_period_left_scales_to_the_full_difference():
    assert prorated(199000, 799000, MONTH, MONTH) == 600000


def test_nothing_left_scales_to_zero():
    assert prorated(199000, 799000, timedelta(0), MONTH) == 0


def test_a_negative_difference_is_taken_back_with_its_own_sign():
    assert prorated(799000, 199000, timedelta(days=10), MONTH) == -200000


def test_a_half_line_rounds_up_away_from_the_tenant():
    assert prorated(0, 100, timedelta(days=1), timedelta(days=8)) == 13


def test_a_negative_half_line_rounds_away_from_zero():
    assert prorated(100, 0, timedelta(days=1), timedelta(days=8)) == -13


def test_remaining_time_is_clamped_into_the_period():
    assert prorated(199000, 799000, timedelta(days=90), MONTH) == 600000
    assert prorated(799000, 199000, timedelta(days=-5), MONTH) == 0
