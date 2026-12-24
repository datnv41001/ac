import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
pairs = [
    ('"occurred_at": now.isoformat(), "details": {"schema_id": "materials_v1", "application": "Insulation"}}',
     '"occurred_at": now.isoformat(), "details": {"schema_id": "service_v1", "service_scope": "Inspection", "equipment_type": "Industrial pump"}}'),
    ('    recorded = send("rfq", key="received-after-retry", **lead)\n',
     '    recorded = send("rfq", key="received-after-retry", **lead)\n    assert recorded["id"]\n'),
]
for old, new in pairs:
    assert text.count(old) == 1, (text.count(old), old[:40])
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="")
print("test fixed", len(pairs))
