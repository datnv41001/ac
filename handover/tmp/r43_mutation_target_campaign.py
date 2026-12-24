import json, sys
from pathlib import Path
repo, out = Path(sys.argv[1]), Path(sys.argv[2])
file = "app/knowledge_target.py"
after, old, new = "def describe(", "campaign = db.scalar(select(Campaign).filter_by(tenant_id=t, brand_id=b, id=k))", "campaign = db.scalar(select(Campaign).filter_by(id=k))"
source = open(repo / file, encoding="utf-8", newline="").read()
assert source.count(old) == 1 and source.index(old) > source.index(after)
(out / "r43-mutation-target-campaign.json").write_text(json.dumps({"file": file, "after": after, "old": old, "new": new}), encoding="utf-8")
print("spec target-campaign | old occurs once after the anchor")
