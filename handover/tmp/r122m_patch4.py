# r122m_patch4.py — run 122 (main session): the test of the period rollover asks for a grant first: the ledger of periods is
# brought up to the clock by the writes that need it (a grant, a change, a cancellation), not by a read. The anchor must
# match exactly once (asserted). Usage: r122m_patch4.py <clone>
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "tests" / "test_billing_payments.py"
text = path.read_text(encoding="utf-8")
old = '''    clock.forward(31)
    read = api.get(url, headers=owner["headers"]).json()
    assert (read["status"], read["plan"], read["pending_plan"]) == ("past_due", "sandbox-team", None)
    assert [(period["period"], period["plan"], period["state"]) for period in read["periods"]] == [
        (1, "sandbox-starter", "closed"), (2, "sandbox-team", "open")]
    assert [one["status"] for one in drafts(api, base, owner)] == ["open", "draft"]
    granted = create(api, path + "/grants", owner, {"request_key": key("work"), "work": "A campaign run in the second period"})
    assert (granted["status"], granted["grant"]["period"]) == ("past_due", 2)
'''
new = '''    clock.forward(31)
    # The ledger of periods is brought up to the clock by the writes that need it: the grant comes first.
    granted = create(api, path + "/grants", owner, {"request_key": key("work"), "work": "A campaign run in the second period"})
    assert (granted["status"], granted["grant"]["period"]) == ("past_due", 2)
    read = api.get(url, headers=owner["headers"]).json()
    assert (read["status"], read["plan"], read["pending_plan"]) == ("past_due", "sandbox-team", None)
    assert [(period["period"], period["plan"], period["state"]) for period in read["periods"]] == [
        (1, "sandbox-starter", "closed"), (2, "sandbox-team", "open")]
    assert [one["status"] for one in drafts(api, base, owner)] == ["open", "draft"]
'''
assert text.count(old) == 1, text.count(old)
path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
print("patched the rollover test")
