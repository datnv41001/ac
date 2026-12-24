"""Run 129 documents agent: pre-flight verification by command before the two tools are written.
Asserts the facts of run 128 and run 113, the CRLF endings, the eight anchors (exactly once, new text absent),
surveys the stale needles in the three documents, and checks the facts the doccheck will stand on.
Usage: r129-doc-verify.py <repo> <W>"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
F128 = json.loads((W / "evidence" / "AD-59" / "closing-facts-128.json").read_text(encoding="utf-8"))
F113 = json.loads((W / "evidence" / "AD-60" / "closing-facts-113.json").read_text(encoding="utf-8"))
PG, J = F128["pg"], F128["journeys"]

def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout

def show(name):
    return git("show", f"HEAD:{name}").replace("\r\n", "\n")

print("== facts of run 128 (asserted)")
assert F128["run"] == 128 and F128["day"] == "18/12/2026" and F128["head"] == "b17a914", (F128["run"], F128["day"], F128["head"])
assert F128.get("next_run") == 129, F128.get("next_run")
assert (PG["collected"], PG["passed"], PG["failed"], PG["skipped"], PG["subtests"]) == (1319, 1310, 3, 6, 43), PG
assert PG["new_failed"] == [] and len(PG["known_failed"]) == 3 and PG["failed_ids"] == PG["known_failed"], PG
assert (J["files"], J["collected"], J["passed"], J["failed"], J["skipped"]) == (37, 60, 54, 2, 4), J
FAILED_IDS = ["tests/browser_product_guide.py::test_guide_in_live_studio", "tests/browser_storyboard_workforce.py::test_staff_read_checked_content_handoff"]
assert J["failed_ids"] == FAILED_IDS, J["failed_ids"]
assert len(J["skipped_ids"]) == 4 and all(s.startswith("tests/browser_strategy_") for s in J["skipped_ids"]), J["skipped_ids"]
assert J["audit_red"] == 2 and F128["floor_tree"] == "b850d68" and F128["floor"] == [1319, 798, 521, 43], (J["audit_red"], F128["floor_tree"], F128["floor"])
print("ok   run 128: head b17a914, day 18/12/2026, pg 1319/1310/3/6/43 new_failed [], journeys 37/60/54/2/4, failed_ids two, skipped four strategy, audit_red 2, floor_tree b850d68, floor [1319, 798, 521, 43]")
JL113 = F113["lab_journeys"]["failed"]
assert JL113 == ["tests/browser_storyboard_workforce.py::test_staff_read_checked_content_handoff", "tests/browser_strategy_handoff.py::test_content_handoff_in_staff_studio", "tests/browser_workspace_focus.py::test_campaign_focus_and_navigation[sqlite]"], JL113
assert F113["run"] == 113 and F113["day"] == "15/12/2026", (F113["run"], F113["day"])
print("ok   run 113 lab_journeys.failed: three ids; product-guide absent, storyboard present, strategy_handoff present, workspace_focus present")
print(f"ok   clock day now: {datetime.now():%d/%m/%Y} (the real patch takes the day from this clock)")

print("== git state")
head = git("rev-parse", "--short", "HEAD").strip()
assert head == "253e07b", head
non_docs = subprocess.run(["git", "-C", str(repo), "diff", "--name-only", "b17a914", "HEAD", "--", ".", ":!docs"], capture_output=True, encoding="utf-8")
assert non_docs.returncode == 0 and non_docs.stdout.strip() == "", (non_docs.returncode, non_docs.stdout)
print(f"ok   HEAD {head}; git diff --name-only b17a914 HEAD -- . ':!docs' is empty (code tree equals the measured tree)")

print("== line endings of the three documents: blob at HEAD vs working tree")
DOCS = ["docs/BILLING-OPERATIONS.md", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"]
autocrlf = subprocess.run(["git", "-C", str(repo), "config", "core.autocrlf"], capture_output=True, encoding="utf-8").stdout.strip()
eol_attr = subprocess.run(["git", "-C", str(repo), "ls-files", "--eol", "--", *DOCS], capture_output=True, encoding="utf-8", check=True).stdout
print(eol_attr, end="")
assert autocrlf == "true", autocrlf
texts = {}
for name in DOCS:
    raw = subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{name}"], capture_output=True, check=True).stdout
    work = (repo / name).read_bytes()
    assert raw.count(b"\r") == 0, (name, "blob has CR")
    assert work.count(b"\r\n") == work.count(b"\n") and work.count(b"\r") == work.count(b"\n"), (name, "worktree not pure CRLF")
    texts[name] = raw.decode("utf-8").replace("\r\n", "\n")
    print(f"ok   {name}: blob at HEAD LF ({raw.count(b'\n')} lines, 0 CR), working tree CRLF ({work.count(b'\n')} lines, {work.count(b'\r')} CR)")
impl_lines = [i for i, line in enumerate(texts["docs/IMPLEMENTATION_STATUS.md"].split("\n"), 1) if "AD-59" in line]
pr9_lines = [i for i, line in enumerate(texts["docs/PR9-TRACEABILITY.md"].split("\n"), 1) if "AD-59" in line]
assert impl_lines == [7, 85] and pr9_lines == [33], (impl_lines, pr9_lines)
print("ok   the lines naming AD-59: IMPLEMENTATION_STATUS 7 and 85, PR9-TRACEABILITY 33")

print("== the eight anchors: exactly once, new text absent")
D1_OLD = "`AD-59` đang làm, chưa đóng ở mức L3 trong lab: ba phần sandbox có mã, phép thử trên SQLite và trên PostgreSQL lab, giao diện kiểm ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím; đột biến nhánh `except` và nhánh từ chối đo trên lab: phần một 10 trên 10, phần hai 17 trên 17, phần ba 36 trên 36 bị bắt, mỗi lần ba phép đối chứng không đổi gì thì xanh; hành trình nghiệm thu cố định của ba phần ghi ở lưu trữ phần B của `docs/AMC-AUTO-DEV-ARCHIVE.md`. Chưa có nghiệm thu L4, chưa bật production."
D2_OLD = "Bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại ngày 17/12/2026 (dòng «Bộ đầy đủ có PostgreSQL» của sổ điều hành)."
D3_OLD = "Việc còn lại của `AD-59` trước khi đóng ở mức L3 trong lab: chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ trên nhánh lab ở lượt đóng, đối chiếu từng tiêu chí của phiếu bằng lệnh."
D4_OLD = "mục `AD-08` đóng ở mức L3 trong lab, mục `AD-59` đang làm, chưa đóng.**"
D5_OLD = "Phần sandbox của mục `AD-59` (đang làm, chưa đóng ở mức L3 trong lab):"
D6_OLD = "Chưa làm: lần chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ cho lần đóng."
D7_OLD = "của SAA-05 ở mục `AD-59` (đang làm, chưa đóng), sự cố"
D8_OLD = "phần sandbox còn lại ở mục `AD-59` (đang làm, chưa đóng): giá giả định và hóa đơn với tỷ lệ thuế của tenant, xem trước tính tiền theo tỷ lệ, dùng thử, tín dụng, cổng thanh toán giả định với hoàn tiền và nhắc nợ (phép thử trên SQLite và PostgreSQL lab, năm hành trình Chromium);"
ANCHORS = [("docs/BILLING-OPERATIONS.md", "D1", 7, D1_OLD), ("docs/BILLING-OPERATIONS.md", "D2", 52, D2_OLD), ("docs/BILLING-OPERATIONS.md", "D3", 107, D3_OLD),
           ("docs/IMPLEMENTATION_STATUS.md", "D4", 7, D4_OLD), ("docs/IMPLEMENTATION_STATUS.md", "D5", 7, D5_OLD), ("docs/IMPLEMENTATION_STATUS.md", "D6", 7, D6_OLD),
           ("docs/IMPLEMENTATION_STATUS.md", "D7", 85, D7_OLD), ("docs/PR9-TRACEABILITY.md", "D8", 33, D8_OLD)]
for name, label, number, old in ANCHORS:
    doc = texts[name]
    count = doc.count(old)
    line = doc.split("\n")[number - 1]
    assert count == 1 and old in line, (name, label, count, number)
    print(f"ok   {label} {name} L{number}: anchor once ({len(old)} chars)")

print("== stale-phrase coverage at HEAD (the four phrases the patch asserts gone)")
for phrase in ("`AD-59` đang làm", "(đang làm, chưa đóng", "Chưa làm:", "trước khi đóng ở mức L3"):
    for name in DOCS:
        doc = texts[name]
        n = doc.count(phrase)
        lines = [i for i, line in enumerate(doc.split("\n"), 1) if phrase in line]
        print(f"{'ok  ' if n else 'none'}   {phrase!r} in {name}: {n} occurrence(s), lines {lines}")

print("== survey of the stale needles in the three documents at HEAD")
NEEDLES = ["chưa đóng", "đang làm", "đang đóng", "lượt đóng", "chưa chạy lại", "trước khi đóng", "sẽ chạy lại", "IN_PROGRESS", "chưa đo", "lượt 129", "lượt 128"]
COVERED = [D1_OLD, D2_OLD, D3_OLD, D4_OLD, D5_OLD, D6_OLD, D7_OLD, D8_OLD]
for name in DOCS:
    for i, line in enumerate(texts[name].split("\n"), 1):
        for needle in NEEDLES:
            start = 0
            while True:
                at = line.find(needle, start)
                if at < 0:
                    break
                in_covered = any(old in line or line in old for old in COVERED if needle in old)
                ctx = line[max(0, at - 90):at + len(needle) + 90]
                print(f"hit  {name} L{i} [{needle}]{' (line covered by an edit)' if in_covered else ' *** NOT ON A COVERED LINE ***'} | …{ctx}…")
                start = at + 1

print("== facts the doccheck stands on, by command")
collect = (W / "tmp" / "r128-journey-collected.txt").read_text(encoding="utf-8").split("\n")
billing_ids = [line.strip() for line in collect if line.strip().startswith("tests/browser_billing.py::")]
journey_src = subprocess.run(["git", "-C", str(repo), "show", "HEAD:tests/browser_billing.py"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")
funcs = re.findall(r"^def (test_\w+)\(", journey_src, re.M)
built = [f"tests/browser_billing.py::{f}[sqlite]" for f in funcs]
assert sorted(billing_ids) == sorted(built), (billing_ids, built)
assert not any(i in J["failed_ids"] or i in J["skipped_ids"] for i in built), "a billing journey red or skipped"
print(f"ok   tests/browser_billing.py: {len(funcs)} functions; the five ids of r128-journey-collected.txt match; none in failed_ids or skipped_ids")
LED = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
ARC = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
STATIC = subprocess.run(["git", "-C", str(repo), "show", "HEAD:app/static/billing-desk.js"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")
for phrase in ("từ chối phải có ghi chú", "đóng ở mức L3 trong lab", "Bộ đầy đủ có PostgreSQL"):
    where = [where for where, text in (("static", STATIC), ("ledger", LED), ("archive", ARC)) if phrase in text]
    assert where, phrase
    print(f"ok   «{phrase}» found in {where} at HEAD (resolves as a phrase name)")
print("ALL PRE-FLIGHT CHECKS PASSED")
