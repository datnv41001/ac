import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
text = (repo / "migrations/billing/002_invoicing.sql").read_bytes().decode("utf-8").replace("\r\n", "\n")
line = [l for l in text.split("\n") if "billing_tax_rate_add(" in l][0]
print(repr(line[:70]))
pat = re.compile(r"CREATE (?:OR REPLACE )FUNCTION amc_acl\.billing_tax_rate_add\(")
print("match on the line:", bool(pat.search(line)), "| match on the text:", bool(pat.search(text)))
pat2 = re.compile(rf"CREATE (?:OR REPLACE )FUNCTION amc_acl\.{'billing_tax_rate_add'}\(")
print("f-string pattern:", pat2.pattern, bool(pat2.search(text)))
print("count CREATE FUNCTION in 002:", len(re.findall(r"CREATE (?:OR REPLACE )FUNCTION ", text)))
