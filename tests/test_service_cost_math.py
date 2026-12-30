"""V2-M06. Service months are fixed before approval and independent of sales."""
from copy import deepcopy

from app.revops_costs import summary


END = "2026-12-31T16:59:59.999999Z"
NEXT = "2026-12-31T17:00:00Z"


def test_no_cost_evidence_differs_from_an_approved_zero():
    assert summary([], "2026-12") == dict(resolved_orders=0, approved_orders=0, pending_orders=0,
                                          missing_orders=0, approved_vnd=None, late_approvals=0, complete=False)
    unapproved = [dict(status="missing", amount_vnd=None, approved_at=None),
                  dict(status="pending", amount_vnd=70, approved_at=None),
                  dict(status="rejected", amount_vnd=90, approved_at=None)]
    assert summary(unapproved, "2026-12") == dict(resolved_orders=3, approved_orders=0, pending_orders=1,
                                                  missing_orders=2, approved_vnd=None, late_approvals=0, complete=False)
    free = dict(status="approved", amount_vnd=0, approved_at=END)
    assert summary([free], "2026-12") == dict(resolved_orders=1, approved_orders=1, pending_orders=0,
                                              missing_orders=0, approved_vnd=0, late_approvals=0, complete=True)
    assert summary([free, *unapproved], "2026-12") == dict(resolved_orders=4, approved_orders=1, pending_orders=1,
                                                           missing_orders=2, approved_vnd=0, late_approvals=0,
                                                           complete=False)


def test_late_approval_uses_vietnam_midnight_and_never_offsets_order_revenue():
    rows = [
        dict(status="approved", amount_vnd=35, approved_at=END, net_vnd=-500),
        dict(status="approved", amount_vnd=90, approved_at=NEXT, net_vnd=None),
        dict(status="approved", amount_vnd=0, approved_at="2027-01-01T00:01:00+07:00", net_vnd=0),
        dict(status="approved", amount_vnd=15, approved_at="2027-01-01T00:59:59+08:00", net_vnd=1000),
    ]
    before = deepcopy(rows)
    expected = dict(resolved_orders=4, approved_orders=4, pending_orders=0, missing_orders=0,
                    approved_vnd=140, late_approvals=2, complete=True)
    assert summary(rows, "2026-12") == expected
    assert rows == before
    assert summary([dict(row, net_vnd=0) for row in reversed(rows)], "2026-12") == expected
    pending = dict(status="pending", amount_vnd=1000, approved_at=None)
    assert summary(rows + [pending], "2026-12") == dict(expected, resolved_orders=5, pending_orders=1, complete=False)
