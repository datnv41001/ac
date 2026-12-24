from datetime import datetime, timedelta, timezone
MICRO = timedelta(microseconds=1)
def prorated(price_from, price_to, remaining, length):
    span = length // MICRO
    rem = max(0, min(remaining // MICRO, span))
    diff = price_to - price_from
    whole = (abs(diff) * rem * 2 + span) // (2 * span)
    return whole if diff >= 0 else -whole
def money(minor):
    d = str(minor).rjust(3, "0")
    head = d[:-2]
    out = ""
    while len(head) > 3:
        out = "." + head[-3:] + out
        head = head[:-3]
    return head + out + "," + d[-2:]
team, scale, starter = 799000, 2990000, 199000
start = datetime(2026, 1, 5, 9, tzinfo=timezone.utc)
trial_end = start + timedelta(days=7)
now = start + timedelta(days=8)
p2_end = trial_end + timedelta(days=30)
r = prorated(team, scale, p2_end - now, p2_end - trial_end)
print("trial_end", trial_end.isoformat(), "| period 2 ends", p2_end.isoformat())
print("remaining days", (p2_end - now).days, "| scale: remaining", r, money(r), "| next", scale - team, money(scale - team), "| total", r + scale - team, money(r + scale - team))
s = prorated(team, starter, p2_end - now, p2_end - trial_end)
print("starter: remaining", s, money(s), "| next", starter - team, money(starter - team), "| total", s + starter - team, money(s + starter - team))
bal = 1000000 - 600000 - 199000 - 50000
print("balance", bal, money(bal), "| expired 50000", money(50000), "| trial preview total", scale - team, money(scale - team))
