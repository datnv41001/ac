"""Temporary pytest plugin that records every skipped and xfail report with its reason.

Run with: PYTHONPATH=<this folder> AMC_SKIP_INVENTORY_OUT=<json> python -m pytest -p skip_inventory_plugin ...
"""

import json
import os

_records = []


def pytest_runtest_logreport(report):
    wasxfail = getattr(report, "wasxfail", None)
    if report.outcome != "skipped" and wasxfail is None:
        return
    longrepr = report.longrepr
    reason = wasxfail
    if reason is None and isinstance(longrepr, tuple) and len(longrepr) == 3:
        reason = longrepr[2]
    location = report.location
    _records.append({
        "nodeid": report.nodeid,
        "file": location[0].replace("\\", "/"),
        "line": int(location[1]) if location[1] >= 0 else None,
        "when": report.when,
        "outcome": report.outcome,
        "xfail": wasxfail is not None,
        "reason": str(reason),
    })


def pytest_sessionfinish(session, exitstatus):
    target = os.environ.get("AMC_SKIP_INVENTORY_OUT")
    if target:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="\n") as out:
            json.dump(_records, out, ensure_ascii=False, indent=1)
            out.write("\n")
        print(f"\nskip inventory: {len(_records)} reports written to {target}")
