"""AD-37: what each group of tests protects, which of them SQLite skips, and which CI job runs them.

  python scripts/test_risk.py import <junit.xml…>   counts the skipped tests of a run on SQLite into docs/AMC-TEST-SKIPS.json
  python scripts/test_risk.py --write               writes docs/AMC-TEST-RISK.md from those counts, the tracked files and ci.yml
  python scripts/test_risk.py --check               fails when the document is out of date or a test file has neither a job nor a reason"""
import argparse
import collections
from datetime import date
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import skip_inventory, test_discovery_inventory as discovery  # noqa: E402

REPORT = ROOT / "docs/AMC-TEST-RISK.md"
COUNTS = ROOT / "docs/AMC-TEST-SKIPS.json"
# The first pattern found in the file name decides; the last group takes the rest. Most dangerous first.
GROUPS = (
    ("Q", "Quyền trên nguồn tri thức, registry, phê duyệt", r"knowledge|permission|authority|registry|claim|tool_broker|projection|fingerprint|audit|role_qa|evaluation_desk|rs02",
     "Người không có quyền đọc, duyệt hoặc dùng nguồn đã rút",
     "Mỗi lần đẩy: các phép cốt lõi. Lượt đầy đủ: tất cả", "Chỉ grant và row policy của PostgreSQL chứng minh được"),
    ("T", "Tiền: hóa đơn, thu, chi, báo giá, dự báo", r"billing|revops|quote|payment|forecast|order_(?:trace|reductions|math)|ad_accounts|effect_preview|spend|price|budget|sales_|commercial|contracts|revision_rounds|service_cost|service_finance",
     "Sai số tiền, thu hai lần, chi vượt khóa",
     "Mỗi lần đẩy: các phép cốt lõi. Lượt đầy đủ: tất cả", "Khóa dòng và giao dịch đồng thời khác với SQLite"),
    ("C", "Cô lập tenant, khách hàng, danh tính, phiên", r"isolation|identity|identifier|session|recipient|invitation|account_owner|staff_directory|staff_names|my_work|cross_tenant|_scope|client_|reviewer|manifest_access|edge_guard|"
     r"review_lifecycle|onboarding|workspace_switch|delivery",
     "Dữ liệu của tenant này lộ sang tenant khác",
     "Mỗi lần đẩy: các phép cốt lõi. Lượt đầy đủ: tất cả", "Row policy chỉ có trên PostgreSQL"),
    ("K", "Khóa, hàng đợi, worker, phục hồi dữ liệu", r"pool|lease|dispatch|node|diamond|workforce|races|rollout|wait_|dynamic|restart|archive|restore|appointment|sandbox|rollback|company_operations",
     "Một việc chạy hai lần, mất kết quả, giữ chỗ không trả",
     "Mỗi lần đẩy: pool, lease, tranh chấp. Lượt đầy đủ: tất cả", "Cần giao dịch và khóa thật; nhóm này chạy lâu"),
    ("D", "Dữ liệu khách gửi, lỗi trả về, chữ đang gõ", r"lead_|rfq|support|webhook|redaction|error|hygiene|unsaved|community|contact|handoff|http_limits|input_rules|text_",
     "Mất yêu cầu của khách, lộ dữ liệu trong lỗi, mất chữ đã nhập",
     "Mỗi lần đẩy: RFQ, webhook, lỗi. Lượt đầy đủ: tất cả", "RFQ đã có ở việc quick; phần lớn phép còn lại có nhánh SQLite"),
    ("N", "Nội dung, chiến dịch, nghiên cứu, màn hình khác", "",
     "Kết quả sai hoặc không dùng được, sửa lại được",
     "Lượt đầy đủ", "Phần lớn có nhánh SQLite chạy trong bộ mặc định; sai sót sửa lại được"),
)
# Replace this sentence by measured times, with the number of the run on GitHub, and never by an estimate.
PUSH_TIME = ("Trước thay đổi, lượt đẩy 53233754443 ngày 02/01/2027 mất 14 phút 41 giây, job lâu nhất là `quick`. "
             "`isolation` và `browser-screens` chạy song song với `quick`. Sau thay đổi, lượt 521 (53272874137, commit 77e35eed) mất 15 phút 10 giây; `quick` vẫn lâu nhất, 15 phút 8 giây. "
             "`isolation` 10 phút 30 giây, `browser-screens` 7 phút 38 giây, `navigation-history` 6 phút 18 giây. "
             "Lượt đầy đủ 522 (53272897521) mất 27 phút 53 giây.")
# A test file that no job calls needs a reason here. Anything else without a job makes --check fail.
ON_DEMAND = {
    "tests/browser_strategy_benchmark.py": "Gọi mô hình cục bộ nhiều lần; cần duyệt tài nguyên",
    "tests/browser_strategy_model_return.py": "Gọi mô hình cục bộ; cần tệp mô hình đã ghim",
    "tests/browser_strategy_qa_share.py": "Gọi mô hình cục bộ trước khi QA ký",
    "tests/browser_strategy_stability.py": "Gọi mô hình cục bộ nhiều lần; cần duyệt tài nguyên",
    "tests/mailbox_retention_lab.py": "Đo theo đồng hồ thật khoảng 12 phút, cần vào container của PostgreSQL thử; luật đã có phép thử ở tests/test_mailbox_retention.py",
}


def group_of(name):
    return next(code for code, _, pattern, *_ in GROUPS if re.search(pattern, Path(name).name))


def gates(root=ROOT):
    """{test file: {"push", "full"}} from the jobs of ci.yml that name the file, plus the jobs that run the whole suite."""
    text = (root / ".github/workflows/ci.yml").read_text(encoding="utf-8").replace("\\\n", " ")
    found = collections.defaultdict(set)
    for job in re.split(r"(?m)^  (?=[\w-]+:\n)", text.split("\njobs:\n", 1)[1]):
        head, *steps = re.split(r"(?m)^      - ", job)
        for step in steps:
            full = "*full_run" in head or "&full_run" in head or "github.event_name != 'push'" in step
            when = {"full"} if full else {"push"} if "github.event_name == 'push'" in head else {"push", "full"}
            for name in re.findall(r"(?<![\w./-])tests/[\w./-]+\.py", step):
                found[name] |= when
    return found


def counted(paths):
    """Skipped tests per file and family of reasons. Parts of one run may be given together; a test counts once."""
    seen, tests = {}, set()
    for path in paths:
        for case in ElementTree.parse(path).getroot().iter("testcase"):
            name = case.get("classname").replace(".", "/") + ".py"
            tests.add((name, case.get("name")))
            skipped = case.find("skipped")
            if skipped is not None and skipped.get("type") != "pytest.xfail":
                seen[name, case.get("name")] = skip_inventory.family_of(skipped.get("message") or "")
    files, alone = collections.defaultdict(collections.Counter), collections.Counter()
    for (name, test), family in seen.items():
        files[name][family] += 1
        twin = (name, test.replace("postgres", "sqlite"))
        alone[name] += twin == (name, test) or twin not in tests or twin in seen
    return {"tests": len(tests), "skipped": len(seen), "files": {name: dict(sorted(files[name].items())) for name in sorted(files)},
            "without_sqlite_arm": {name: count for name, count in sorted(alone.items()) if count}}


def rows(root=ROOT):
    return [row for row in discovery.inventory(root) if row[1]]


def unexplained(listed, called):
    return sorted(name for name, _, status, _ in listed if status == "Chưa thấy" and name not in called and name not in ON_DEMAND)


def render(skips, listed, called):
    files, alone = skips["files"], skips["without_sqlite_arm"]
    lines = [
        "# AMC · Phép thử bị bỏ qua và phép thử chưa có cổng, xếp theo rủi ro", "",
        "Hai chuyện khác nhau. Phần 1 là phép thử bộ mặc định bỏ qua vì SQLite không có thứ cần kiểm. "
        "Phần 2 là tệp pytest không tự tìm thấy, chỉ chạy khi CI gọi tên.", "",
        "Nhóm xếp theo tên tệp, chưa được người có chuyên môn nghiệp vụ xét. Đạt phép thử trong lab không thay nghiệm thu.", "",
        "## 1. Bộ mặc định bỏ qua trên SQLite", "",
        f"Đo ngày {skips['measured']} trên `{skips['commit'][:8]}`: {skips['tests']} phép thử, bỏ qua {skips['skipped']}. "
        "Điều kiện chạy chung: `AMC_TEST_PG=1` và PostgreSQL thử đã migration.", "",
        "| Nhóm | Bảo vệ điều gì | Bỏ qua | Không có nhánh SQLite | Tệp | Tệp chạy mỗi lần đẩy | Quyết định | Lý do |",
        "|---|---|---:|---:|---:|---:|---|---|",
    ]
    for code, label, _, protects, decision, why in GROUPS:
        mine = [name for name in files if group_of(name) == code]
        pushed = [name for name in mine if "push" in called.get(name, ())]
        lines.append(f"| {code} · {label} | {protects} | {sum(sum(files[name].values()) for name in mine)} | {sum(alone.get(name, 0) for name in mine)} | {len(mine)} | {len(pushed)} | {decision} | {why} |")
    families = collections.Counter()
    for counts in files.values():
        families.update(counts)
    labels = {code: label for code, label, _ in skip_inventory.FAMILIES}
    lines += ["", "«Không có nhánh SQLite» là phép thử không chạy cùng tên trên SQLite; với chúng, bộ mặc định xanh không nói gì.",
              "", "«Chạy mỗi lần đẩy» đếm tệp được một việc của lần đẩy gọi tên; tệp có thể chỉ được gọi một phần hoặc chỉ ở nhánh SQLite.",
              "", "| Điều kiện ghi trong phép thử | Bỏ qua |", "|---|---:|"]
    lines += [f"| {labels.get(code, 'Lý do khác, xem tệp')} | {count} |" for code, count in sorted(families.items(), key=lambda item: -item[1])]
    lines += ["", "Không nhóm nào vào bộ mặc định: bộ này chạy trên SQLite và không thể chứng minh chúng. "
              "Lượt đầy đủ chạy mọi tệp `test_*.py` trên cả hai cơ sở dữ liệu, chia thành một phần giữ bằng chứng và ba phần song song (`scripts/test_parts.py`).",
              "", "## 2. Tệp ngoài mẫu tên của pytest", "",
              "| Nhóm | Tệp | Hàm | Mỗi lần đẩy | Chỉ lượt đầy đủ | Theo yêu cầu |", "|---|---:|---:|---:|---:|---:|"]

    def gate(name, status):
        when = called.get(name, set())
        return "push" if "push" in when else "full" if when or status != "Chưa thấy" else "demand"
    for code, label, *_ in GROUPS:
        mine = [(count, gate(name, status)) for name, count, status, _ in listed if group_of(name) == code]
        split = collections.Counter(where for _, where in mine)
        lines.append(f"| {code} · {label} | {len(mine)} | {sum(count for count, _ in mine)} | {split['push']} | {split['full']} | {split['demand']} |")
    lines += ["", "Tệp chỉ chạy theo yêu cầu:", "", "| Tệp | Lý do |", "|---|---|"]
    lines += [f"| `{name}` | {reason} |" for name, reason in sorted(ON_DEMAND.items())]
    lines += ["", "Danh sách từng tệp và lệnh chạy: [AMC-TEST-DISCOVERY.md](AMC-TEST-DISCOVERY.md).", "", "## Thời gian của một lần đẩy", "", PUSH_TIME, "", "## Giữ cho bảng đúng", "",
              "- `tests/test_test_risk.py` đỏ khi có tệp kiểm thử mới không được việc CI nào gọi và không có lý do, hoặc khi bảng lệch với `ci.yml`.",
              "- Sửa xong `ci.yml` thì chạy `python scripts/test_risk.py --write` và `python scripts/test_discovery_inventory.py --write`.",
              "- Số bỏ qua là số của ngày đo. Đo lại: chạy bộ mặc định với `--junitxml`, rồi `python scripts/test_risk.py import <tệp.xml>` và `--write`."]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", choices=["import"])
    parser.add_argument("junit", nargs="*")
    parser.add_argument("--commit", help="the revision the run tested, when it is not the current one")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.command:
        commit = args.commit or subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        found = {"measured": date.today().strftime("%d/%m/%Y"), "commit": commit, **counted(args.junit)}
        COUNTS.write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"{found['tests']} tests, {found['skipped']} skipped in {len(found['files'])} files")
        return 0
    listed, called = rows(), gates()
    if missing := unexplained(listed, called):
        print("No CI job and no reason in ON_DEMAND: " + ", ".join(missing), file=sys.stderr)
        return 1
    report = render(json.loads(COUNTS.read_text(encoding="utf-8")), listed, called)
    if args.check and REPORT.read_text(encoding="utf-8") != report:
        print("Run python scripts/test_risk.py --write", file=sys.stderr)
        return 1
    if args.write:
        REPORT.write_text(report, encoding="utf-8", newline="\n")
    elif not args.check:
        sys.stdout.buffer.write(report.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
