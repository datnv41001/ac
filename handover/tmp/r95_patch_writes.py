"""Run 95: in the isolation test of part three the requests are sent one by one, so that the contact of the client is asked
for a line, a revision and a contract step only (her approval is a write she does make). Usage: r95_patch_writes.py <repo>"""
from pathlib import Path
import sys

repo = Path(sys.argv[1])
test = repo / "tests" / "test_influence_execution.py"
s = test.read_text(encoding="utf-8")
head, tail = s.split("# --- Part three: the agreement file", 1)
old = '''    def writes(headers):
        """A line, a revision, a contract step and an approval, sent with the headers given."""
        return (api.post(lines, headers=headers, json=agreement(listed)),
                api.post(url + "/revisions", headers=headers, json=line_revision(row, fee_amount="15000000")),
                api.put(url + "/contract", headers=headers, json=contract(row, "sent_outside")),
                api.post(url + "/approvals", headers=headers, json=current(row)))
'''
new = '''    def writes(headers, approval=True):
        """A line, a revision, a contract step and, when asked, an approval, sent one after the other with the headers given."""
        requests = [lambda: api.post(lines, headers=headers, json=agreement(listed)),
                    lambda: api.post(url + "/revisions", headers=headers, json=line_revision(row, fee_amount="15000000")),
                    lambda: api.put(url + "/contract", headers=headers, json=contract(row, "sent_outside")),
                    lambda: api.post(url + "/approvals", headers=headers, json=current(row))]
        return [request() for request in requests[:4 if approval else 3]]
'''
assert tail.count(old) == 1, tail.count(old)
tail = tail.replace(old, new)
old = "        for response in (*writes(alice[\"headers\"])[:3], *writes(viewer[\"headers\"])):\n"
assert tail.count(old) == 1, tail.count(old)
tail = tail.replace(old, "        for response in (*writes(alice[\"headers\"], approval=False), *writes(viewer[\"headers\"])):\n")
test.write_text(head + "# --- Part three: the agreement file" + tail, encoding="utf-8", newline="")
print("writes patched")
