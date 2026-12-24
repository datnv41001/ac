"""Run 95: pin the identifier field of the new POST route in the body identifier inventory, and add its sweep to the isolation
test (a prospect id from another scope in the body answers 404, twice over). Usage: r95_patch_pin.py <repo>"""
from pathlib import Path
import sys

repo = Path(sys.argv[1])

pin = repo / "tests" / "test_body_identifier_inventory.py"
s = pin.read_text(encoding="utf-8")
old = '    "POST /api/tenants/{tenant_id}/influence/briefs": (\n        "brand_id",\n        "client_id",\n    ),\n'
assert s.count(old) == 1, s.count(old)
s = s.replace(old, old + '    "POST /api/tenants/{tenant_id}/influence/briefs/{brief_id}/agreements": (\n        "prospect_id",\n    ),\n')
pin.write_text(s, encoding="utf-8", newline="")

test = repo / "tests" / "test_influence_execution.py"
t = test.read_text(encoding="utf-8")
head, tail = t.split("# --- Part three: the agreement file", 1)
old = ('    # A contact of another client of this tenant: the same, twice over.\n'
       '    for _ in range(2):\n'
       '        for response in (api.get(lines, headers=bob["headers"]), api.get(url, headers=bob["headers"]), *writes(bob["headers"])):\n')
assert tail.count(old) == 1, tail.count(old)
tail = tail.replace(old, '    # A prospect id of another scope in the body of a line: 404, as for an id that exists nowhere, twice over.\n'
                         '    for _ in range(2):\n'
                         '        assert api.post(lines, headers=editor["headers"], json=agreement({"id": str(uuid4())})).status_code == 404\n' + old)
test.write_text(head + "# --- Part three: the agreement file" + tail, encoding="utf-8", newline="")
print("pinned prospect_id; sweep added")
