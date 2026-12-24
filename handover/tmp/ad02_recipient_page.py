"""Say which staff group values appear in the customer's page text, and list the screenshots.

Usage: ad02_recipient_page.py <evidence folder>
"""

import json
import sys
from pathlib import Path

folder = Path(sys.argv[1])
page = json.loads((folder / "recipient-page.json").read_text(encoding="utf-8"))
edition = json.loads((folder / "customer-edition.json").read_text(encoding="utf-8"))
# The saved edition record has no groups; the staff values come from the edited record.
edited = json.loads((folder / "edited.json").read_text(encoding="utf-8"))["edited"]["groups"]
read = page["reads"]["reloaded"]
print("page keys:", sorted(page), "| stages:", sorted(page["reads"]), "| page errors:", page["page_errors"])
print("read chars:", len(read))
for group, fields in edited.items():
    for field, value in fields.items():
        text = " ".join(str(value).split())
        if text in read:
            print("STAFF VALUE ON PAGE:", group, field, "|", text[:110])
print("--- page text")
print(read[:1500])
shots = sorted(p.name for p in (folder / "recipient").glob("*.png")) if (folder / "recipient").exists() else []
print("--- screenshots:", shots)
