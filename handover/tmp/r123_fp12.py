"""Run 123: print the first 12 hex of the NEWEST fingerprint key of the runtime lock record (the keys of the
"fingerprints" object, in file order — not the adapter keys of the entries). Usage: r123_fp12.py <lock record>"""
import json
import sys

doc = json.load(open(sys.argv[1], encoding="utf-8"))
print(list(doc["fingerprints"])[-1][:12])
