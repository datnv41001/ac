"""Record every skipped and xfail report of a pytest run and render the records as tables.

Load as a plugin; nothing is written unless AMC_SKIP_INVENTORY_OUT names a file:
  AMC_SKIP_INVENTORY_OUT=<evidence.json> python -m pytest -q -p scripts.skip_inventory
Render the records into the marked block of the inventory document:
  python scripts/skip_inventory.py render <evidence.json> --source <name> --out docs/AMC-TEST-SKIP-INVENTORY.md
"""

import argparse
import collections
import json
import os
from pathlib import Path
import re
import sys

BEGIN = "<!-- BEGIN AMC GENERATED SKIP INVENTORY -->"
END = "<!-- END AMC GENERATED SKIP INVENTORY -->"
FAMILIES = (
    ("A", "Nghiệm thu PostgreSQL nói chung; cần `AMC_TEST_PG=1`", ("set amc_test_pg=1",)),
    ("B", "Cần registry, role và grant thật trên PostgreSQL", ("postgresql registry", "postgresql roles", "postgresql publisher", "registry and postgresql grants")),
    ("C", "Cần database PostgreSQL dùng một lần", ("requires postgresql", "requires disposable postgresql", "requires a disposable postgresql")),
    ("D", "Cần giao dịch, khóa, phiên và row policy thật", ("separate real worker", "pool lease", "postgresql dispatcher", "row policies")),
)
# Grouped by file name only; the last entry matches everything else so no record is lost.
AREAS = (
    ("Danh tính, phiên thiết bị, quota, cô lập tenant", r"identity|isolation|quota|device_session|recipient|session"),
    ("Phân quyền, nguồn tri thức, registry, grant", r"knowledge|permission|authority|business_|registry|fingerprint|role_qa|claim_desk|rfq_desk"),
    ("Worker, hàng đợi, lease, điều phối", r"pool|lease|dispatch|workforce|node|diamond|wait_diagnostics|adapter_rollout|department_dispatch|c3_races|c3_task|c3_internal|dynamic_execution|guide_dispatcher"),
    ("Nội dung, chiến dịch, nghiệp vụ marketing, tài sản", ""),
)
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


def family_of(reason):
    text = reason.lower()
    for code, _, needles in FAMILIES:
        if any(needle in text for needle in needles):
            return code
    return "?"


def area_of(test_file):
    name = Path(test_file).name
    for label, pattern in AREAS:
        if re.search(pattern, name):
            return label
    return AREAS[-1][0]


def summarise(records):
    ordered = [code for code, _, _ in FAMILIES] + ["?"]
    reasons = collections.Counter((family_of(record["reason"]), record["reason"]) for record in records)
    counts = collections.Counter(family_of(record["reason"]) for record in records)
    areas = collections.Counter(area_of(record["file"]) for record in records)
    files = collections.defaultdict(collections.Counter)
    for record in records:
        files[record["file"]][family_of(record["reason"])] += 1
    return {
        "total": len(records),
        "distinct": len({record["nodeid"] for record in records}),
        "call": sum(record["when"] == "call" for record in records),
        "xfail": sum(record["xfail"] for record in records),
        "families": [
            {"code": code, "count": counts[code], "reasons": sorted((reason, n) for (family, reason), n in reasons.items() if family == code)}
            for code in ordered if counts[code]
        ],
        "areas": [(label, areas[label]) for label, _ in AREAS],
        "files": sorted(
            ((name, sum(counts.values()), " ".join(f"{code} {counts[code]}" for code in ordered if counts[code])) for name, counts in files.items()),
            key=lambda row: (-row[1], row[0]),
        ),
    }


def block(records, source):
    summary = summarise(records)
    labels = {code: label for code, label, _ in FAMILIES}
    lines = [
        f"Nguồn: `{source}`. {summary['total']} báo cáo, {summary['distinct']} phép thử khác nhau; "
        f"bỏ qua ở bước chuẩn bị {summary['total'] - summary['call']}, trong thân bài {summary['call']}; xfail {summary['xfail']}.",
        "",
        "| Nhóm | Số phép | Lý do ghi trong test (số phép) |",
        "|---|---|---|",
    ]
    for family in summary["families"]:
        if family["count"]:
            reasons = "; ".join(f'"{reason.removeprefix("Skipped: ")}" ({count})' for reason, count in family["reasons"])
            lines.append(f"| {family['code']} · {labels.get(family['code'], 'Chưa xếp nhóm')} | {family['count']} | {reasons} |")
    lines += ["", "| Nhóm tệp, phân theo tên tệp | Số phép |", "|---|---|"]
    lines += [f"| {label} | {count} |" for label, count in summary["areas"]]
    lines += ["", "| Tệp | Số phép | Nhóm |", "|---|---|---|"]
    lines += [f"| `{name}` | {count} | {codes} |" for name, count, codes in summary["files"]]
    return "\n".join(lines)


def render(document, records, source):
    text = Path(document).read_text(encoding="utf-8")
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise ValueError("The document needs exactly one marked block")
    head, rest = text.split(BEGIN)
    _, tail = rest.split(END)
    return f"{head}{BEGIN}\n{block(records, source)}\n{END}{tail}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["render"])
    parser.add_argument("records", help="JSON written by the plugin")
    parser.add_argument("--source", required=True, help="name of the evidence file to print in the document")
    parser.add_argument("--out", required=True, help="document that holds the marked block")
    args = parser.parse_args()
    try:
        records = json.loads(Path(args.records).read_text(encoding="utf-8"))
        Path(args.out).write_text(render(args.out, records, args.source), encoding="utf-8", newline="\n")
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"rendered {len(records)} reports into {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
