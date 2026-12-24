import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
text = (repo / "migrations/billing/001_subscription.sql").read_bytes().decode("utf-8").replace("\r\n", "\n")
start = text.index("CREATE TABLE public.subscriptions")
end = text.index(");", start)
print(repr(text[start:start + 60]))
print("tail:", repr(text[end - 80:end + 2]))
print("first rule:", bool(re.search(r"CREATE TABLE (?:IF NOT EXISTS )?(?:public |amc_acl\.)?subscriptions\s*\((.*?)\n\);", text, re.S)))
print("second rule:", bool(re.search(r"CREATE TABLE (?:IF NOT EXISTS )?(?:public |amc_acl\.)?subscriptions\s*\((.*?)\);", text, re.S)))
print("table in set:", "subscriptions" in {t.split(".")[1] for t in re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?(\w+\.\w+)", text)})
