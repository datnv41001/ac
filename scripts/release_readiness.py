"""AMC · Báo cáo sẵn sàng phát hành V1: 49 module, 37 vai trò, 24 workflow × mức L × bằng chứng × cổng còn mở. Hạng mục `AD-24`.

Sinh hai khối có dấu của `docs/AMC-RELEASE-READINESS.md`. Nguồn: liên kết «đã đọc» của `scripts/acceptance_matrix.py` và
`scripts/workflow_matrix.py`, catalog, bảng gắn vai trò của `app/registry_adapters.py` và biên nhận chạy phép thử `RECEIPTS`.

Mức không ghi tay. Nó suy ra từ biên nhận của các lần chạy thật, theo thang ở mục 4 của sổ điều hành:
  L0  đặc tả: không có mã chạy (vai trò chưa gắn bộ nối)
  L1  có mã: phép thử chưa đi hết tín hiệu, hoặc có phép thử đỏ, hoặc chưa chạy
  L2  kiểm kỹ thuật: mọi phép thử liên kết đều đạt
  L3  tích hợp đã xác minh: như L2, mọi phép thử liên kết đạt trong lần chạy PostgreSQL và ít nhất một ca thật sự dùng PostgreSQL
      (ca đó bị bỏ qua khi không có PostgreSQL, hoặc mang tên hay điều kiện chạy của PostgreSQL, và đạt khi có)
L4 đến L6 cần bằng chứng bên ngoài (người có thẩm quyền, quyết định phát hành, kết quả kinh doanh). Script không thể ghi các mức đó.

Dùng (từ gốc của repo):
  python scripts/release_readiness.py --check | --write
  python scripts/release_readiness.py --receipt --pg full.xml --pg-commit SHA --pg-run "GitHub run …" [--sqlite a.xml b.xml --sqlite-commit SHA]
      đọc junit XML của pytest, ghi kết quả từng hàm phép thử vào RECEIPTS, rồi chạy --write. Tệp phép thử đã đổi sau commit
      của lần chạy thì kết quả của lần đó không được tính cho tệp ấy.
"""
import argparse
import ast
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ElementTree
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import acceptance_matrix as modules_matrix  # noqa: E402
from scripts import workflow_matrix as workflows_matrix  # noqa: E402
from scripts.acceptance_matrix import cell, text_of  # noqa: E402

DOCUMENT = "docs/AMC-RELEASE-READINESS.md"
RECEIPTS = "docs/evaluation/release-readiness/receipts.json"
MARKS = {name: (f"<!-- BEGIN AMC GENERATED READINESS {name} -->", f"<!-- END AMC GENERATED READINESS {name} -->") for name in ("SUMMARY", "TABLES")}
LEVELS = ("L0", "L1", "L2", "L3")  # the whole range a lab run can show; nothing above may be added here
EXPECTED = {"module": 49, "vai trò": 37, "workflow": 24}

# Gates of the release. A row names the ones that stand between it and real use; G-NT (acceptance by a real person) holds for every row.
GATES = {
    "G-NT": ("Nghiệm thu bởi người dùng thật", "Chưa có người dùng thật nào nhận việc. Số đơn vị công việc được nghiệp vụ chấp nhận: 0.",
             "AMC-DECISION-PACKAGES.md#xd-03--pilot-nghiệp-vụ-wf-06-tại-quầy", "Chủ dự án · XD-03"),
    "G-MH": ("Mô hình AI đủ dùng", "Mô hình đang ghim chỉ để trình diễn. Hai bộ chấm trong repo: 0/8 và 0/10 bản dùng được ngay. Người chấm là agent AI.",
             "AMC-DECISION-PACKAGES.md#xd-02--model-mạnh-hơn-và-phần-cứng", "Chủ dự án · XD-02"),
    "G-KN": ("Kết nối nền tảng thật", "Đăng bài, quảng cáo, gửi thư, CRM và sàn đều chạy trong sandbox. Chưa có quyền tài khoản thật.",
             "SECURITY_AND_GA_BLOCKERS.md", "Chủ dự án · XD-04, chưa lập gói"),
    "G-TT": ("Thanh toán, hóa đơn, thuế thật", "Chỉ có cổng thanh toán giả định và giá giả định.", "BILLING-OPERATIONS.md", "Chủ dự án · XD-04, chưa lập gói"),
    "G-PL": ("Pháp lý và dữ liệu cá nhân", "Chưa có thỏa thuận xử lý dữ liệu, thời hạn lưu, quy trình xóa và xuất, quyền nội dung, chữ ký có giá trị pháp lý.",
             "SECURITY_AND_GA_BLOCKERS.md", "Chủ dự án và pháp lý"),
    "G-DN": ("Đăng nhập cho khách thật", "Chưa có thư xác minh thật, khôi phục mật khẩu, MFA hoặc SSO.", "IDENTITY-SESSION-RECOVERY.md", "Chủ dự án · XD-05, chưa lập gói"),
    "G-HT": ("Hạ tầng vận hành", "Chưa có môi trường production, kho khóa, TLS, giám sát, trực sự cố. Nâng lược đồ 26 lên 27 đã thử trong lab, chưa thử bằng Docker Compose trên máy đích.",
             "SECURITY_AND_GA_BLOCKERS.md", "Chủ dự án · XD-05, chưa lập gói"),
    "G-PH": ("Phục hồi dữ liệu thật (R71-01)", "Phục hồi bị khóa. Diễn tập mới dùng dữ liệu tổng hợp.", "evaluation/bounded-operations/RESTORE.md", "Chủ Knowledge, DBA, chủ dự án"),
    "G-TAI": ("Chịu tải và kết xuất (R60-03)", "Mới đạt mức đồng thời 1 và 2 trên dữ liệu tổng hợp. Mức 4 và 8, tiêm lỗi, SLO chưa đo.",
              "evaluation/bounded-operations/cloud-lab/renderer-phase-1/CERTIFICATE.md", "Hạ tầng"),
    "G-BM": ("Đánh giá bảo mật độc lập", "Mọi kiểm tra hiện có do cùng vòng phát triển làm.", "AMC-THREAT-MODEL-STAGE3.md", "Chủ dự án · XD-05, chưa lập gói"),
    "G-VA": ("Bản vá bảo mật của thư viện", "PostgreSQL, Starlette, SQLAlchemy và Pillow còn ở bản có cảnh báo.",
             "AMC-DECISION-PACKAGES.md#xd-06--nâng-bản-ghim-có-bản-vá-bảo-mật-và-khóa-gói-bằng-mã-băm", "Chủ dự án · XD-06"),
    "G-KH": ("Khóa của lab trong kho mã", "Ngày 25/12/2026 kho mở công khai và có khóa của lab. Chưa xác minh lại sau ngày đó.",
             "AMC-DECISION-PACKAGES.md#xd-07--kho-github-đang-công-khai-có-khóa-của-lab", "Chủ dự án · XD-07"),
    "G-TN": ("Tạm ngưng một doanh nghiệp", "Chưa đạt cho phát hành ra ngoài. Đã quyết ngày 02/01/2027: chưa áp dụng khi dùng nội bộ; phải có trạng thái này và phép thử trước khi nhận tổ chức bên ngoài đầu tiên.",
             "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md", "Chủ dự án giao việc, đội phát triển làm · XD-09, đã quyết"),
    "G-KT": ("Việc kỹ thuật còn dở", "Còn việc về che dữ liệu cá nhân trong nhật ký, quyền sau phục hồi, phép thử quyền và nâng cấp. Trạng thái từng việc ở mục 7 của sổ.",
             "AMC-AUTO-DEV-LEDGER.md", "Đội phát triển"),
}
EVERY_RELEASE = ("G-NT", "G-HT", "G-BM", "G-VA", "G-KH", "G-PL", "G-TN", "G-PH", "G-TAI", "G-KT")  # block the release as a whole, whatever the row

# What one row still lacks. `api`: path segments that exist in the API and in no screen; the test turns red when a screen appears.
ROWS = {
    "SAA-01": ("G-DN G-TT", "Mua gói trên website.", ""),
    "SAA-02": ("G-DN", "Khôi phục mật khẩu, MFA, SSO.", ""),
    "SAA-03": ("G-TN", "Tạm ngưng, xóa và xuất dữ liệu của một doanh nghiệp.", ""),
    "SAA-04": ("G-MH", "Tuyển đội AI theo nhu cầu. Phần lớn vai trò chưa có bộ nối.", ""),
    "SAA-05": ("G-TT", "Nối cổng cấp việc vào đường điều phối thật.", ""),
    "SAA-06": ("G-HT", "Chi phí hạ tầng thật.", ""),
    "SAA-07": ("", "Chưa gồm gói storyboard và hướng dẫn sản phẩm.", "skill-packages"),
    "SAA-08": ("G-DN", "Quản trị nhóm đầy đủ.", ""),
    "SAA-09": ("G-HT", "Hạn xử lý là giả định, chưa có người trực.", ""),
    "AGY-01": ("G-KN G-PL", "Xác minh chủ số và email. CRM của doanh nghiệp.", ""),
    "AGY-02": ("", "Nghĩa của dữ kiện ưu tiên 1 chờ chủ dự án xác nhận.", "discovery"),
    "AGY-03": ("G-PL", "Chữ ký trong sandbox không có giá trị pháp lý.", ""),
    "AGY-04": ("G-DN", "Khách mời thật.", ""),
    "AGY-05": ("", "Điều phối nhiều dự án cùng lúc.", ""),
    "AGY-06": ("", "Sức khỏe tài khoản và gia hạn.", "account-owner"),
    "AGY-07": ("G-TT", "Đối chiếu kế toán và biên lợi nhuận thật.", "service-finance"),
    "AGY-08": ("", "Tính phí của lần sửa chưa nối vào hợp đồng.", ""),
    "MKT-01": ("G-MH", "Tự lấy nguồn từ web.", ""),
    "MKT-02": ("G-MH", "Phỏng vấn khách hàng thật.", ""),
    "MKT-03": ("G-PL", "Chủ thương hiệu xác nhận quyền sử dụng.", ""),
    "MKT-04": ("G-MH", "Người bán hàng dùng thử tài liệu so sánh.", ""),
    "MKT-05": ("G-MH", "Chuyên viên chấp nhận chiến lược.", ""),
    "MKT-06": ("", "Lịch của nhiều chiến dịch.", ""),
    "MKT-07": ("G-MH", "Biên tập viên chấp nhận bài.", "claim-sheets"),
    "MKT-08": ("G-TAI G-PL", "Ảnh và video quay thật, quyền tài sản.", ""),
    "MKT-09": ("G-KN", "Đọc bình luận và đăng bài thật.", "community"),
    "MKT-10": ("G-KN", "Chi tiền quảng cáo thật.", ""),
    "MKT-11": ("G-KN", "Đọc website thật và số liệu tìm kiếm.", "page-check page-proposals"),
    "MKT-12": ("G-KN", "Trang công khai và thử nghiệm A/B.", ""),
    "MKT-13": ("G-KN G-PL", "Gửi tin chăm sóc thật.", "contact-sequences"),
    "MKT-14": ("G-PL", "Liên hệ KOL và ký hợp đồng diễn ra ngoài hệ thống.", ""),
    "MKT-15": ("G-KN", "Tồn kho và đơn hàng từ sàn.", "case-splits"),
    "MKT-16": ("G-KN", "Lấy số liệu tự động. Hiện nhập bằng tệp CSV.", ""),
    "MKT-17": ("G-KN", "Số liệu thật từ nền tảng.", ""),
    "MKT-18": ("G-KN", "Đối chiếu ERP. Cách cộng hoàn tiền của đơn đã hủy chờ chủ dự án.", "period-report"),
    "MKT-19": ("G-KN", "Chi thật. Ngân sách hiện là mô phỏng.", ""),
    "MKT-20": ("G-MH", "Chỉ hai ngôn ngữ vi-VN và en-US.", ""),
    "AIO-01": ("G-MH", "Chưa tự chặn việc đã chạm điều kiện dừng.", ""),
    "AIO-02": ("G-TAI", "Chạy hàng đợi ở tải thật.", ""),
    "AIO-03": ("", "Kích hoạt bản đầu và gỡ thu hồi chưa cần người thứ hai. Chờ chủ dự án.", ""),
    "AIO-04": ("G-MH", "Mô hình trả phí chưa được phép gọi.", ""),
    "AIO-05": ("G-KN", "Quyền OAuth và biên nhận của nền tảng thật.", ""),
    "AIO-06": ("G-PL G-PH", "Thời hạn lưu dữ liệu.", ""),
    "AIO-07": ("", "Nghiệm thu với mọi loại tài sản.", ""),
    "AIO-08": ("", "Chưa thu hồi được bản khách đã tải về.", ""),
    "AIO-09": ("G-MH", "Người làm nghề chấm thật.", "evaluations"),
    "AIO-10": ("G-BM", "Sự kiện sau lần niêm phong cuối chưa được bảo vệ.", "event-seals"),
    "AIO-11": ("G-PH G-HT", "Trực sự cố và phục hồi thật.", ""),
    "AIO-12": ("G-HT", "Giá thành của việc đã được khách nhận.", ""),
    "WF-01": ("G-PL", "", ""), "WF-02": ("G-PL", "", ""), "WF-03": ("G-MH", "", ""), "WF-04": ("G-MH", "", ""),
    "WF-05": ("G-KN", "", ""), "WF-06": ("G-MH G-KN", "", ""), "WF-07": ("G-MH G-KN", "", ""), "WF-08": ("G-TAI G-PL", "", ""),
    "WF-09": ("G-KN", "", ""), "WF-10": ("G-KN", "", "community"), "WF-11": ("G-KN", "", "page-check page-proposals"), "WF-12": ("G-KN", "", ""),
    "WF-13": ("G-KN", "", ""), "WF-14": ("G-KN G-PL", "", "contact-sequences"), "WF-15": ("G-PL", "", ""), "WF-16": ("G-KN", "", "case-splits"),
    "WF-17": ("G-KN", "", ""), "WF-18": ("G-KN", "", ""), "WF-19": ("G-KN", "", ""), "WF-20": ("G-KN G-PL", "", ""),
    "WF-21": ("", "", ""), "WF-22": ("G-PH G-HT", "", ""), "WF-23": ("", "", "weekly-handovers"), "WF-24": ("G-TT", "", ""),
}

# Tests that walk the one piece of work each bound role really receives. The replies in them are fixed by the test, not written by a model.
ROLE_TESTS = {
    "ai-managing-director": ("Chia việc trong WF-03, WF-13, WF-08 và bản hướng dẫn sản phẩm", (
        "tests/test_research_strategy.py::test_research_scope_provenance_and_strategy_snapshot",
        "tests/test_product_guide_runtime.py::test_director_routes_to_one_bound_specialist_without_inference")),
    "ai-market-researcher": ("Tóm tắt nguồn đã ghim trong WF-03", (
        "tests/test_research_strategy.py::test_research_scope_provenance_and_strategy_snapshot",
        "tests/test_research_strategy.py::test_revocation_between_research_and_strategy")),
    "ai-marketing-strategist": ("Soạn đề xuất chiến lược trong WF-03", (
        "tests/test_research_strategy.py::test_research_scope_provenance_and_strategy_snapshot",
        "tests/test_research_strategy.py::test_witness_and_terminal_contract")),
    "ai-copywriter-content-strategist": ("Viết nội dung trang đích trong WF-13 và bản hướng dẫn sản phẩm", (
        "tests/test_registry.py::test_node_budget_receipt_refund_and_trace",
        "tests/test_role_qa.py::test_labelled_role_findings")),
    "ai-seo-geo-specialist": ("Viết tiêu đề và mô tả tìm kiếm trong WF-13", (
        "tests/test_registry.py::test_activation_scope_disable_revoke_and_legacy_trace",
        "tests/test_role_qa.py::test_labelled_role_findings",
        "tests/test_role_qa.py::test_seo_length_is_pinned_configuration")),
    "ai-video-storyboard": ("Dựng storyboard trong WF-08 bằng quy tắc cố định, không gọi mô hình", (
        "tests/test_video_storyboard.py::test_queued_storyboard_and_revised_qa",)),
}


def bound_roles():
    """The catalog roles that app/registry_adapters.py binds to an adapter, read from its text (the application is not imported)."""
    tree = ast.parse(text_of("app/registry_adapters.py"))
    table = next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "ROLES")
    out = set()
    for value in table.values:
        if isinstance(value, ast.Constant):
            out.add(value.value)
        else:  # video_storyboard.ROLE
            out.add(re.search(rf'^{value.attr} = "([^"]+)"', text_of(f"app/{value.value.id}.py"), re.M)[1])
    return out


def rows():
    """Every row of the three tables: kind, id, name, tests, whether the tests cover the whole signal, and what lies beyond them."""
    out = []
    for module in modules_matrix.modules():
        link = modules_matrix.READ_LINKS.get(module["id"], {"tests": [], "level": "chưa có"})
        out.append({"kind": "module", "id": module["id"], "name": module["name"], "tests": link["tests"], "whole": link["level"] == "có", "beyond": ROWS[module["id"]][1]})
    bound = bound_roles()
    for role in json.loads(text_of("catalog/agent_roles.json")):
        work, tests = ROLE_TESTS.get(role["id"], ("", ()))
        out.append({"kind": "vai trò", "id": role["id"], "name": role["group"], "tests": list(tests), "whole": True, "bound": role["id"] in bound, "work": work, "beyond": ""})
    for flow in workflows_matrix.workflows():
        link = workflows_matrix.READ_LINKS[flow["id"]]
        out.append({"kind": "workflow", "id": flow["id"], "name": flow["name"], "tests": list(dict.fromkeys(link["output"] + link["check"])),
                    "whole": workflows_matrix.level_of(link) == "có", "beyond": link["beyond"]})
    return out


def level_of(row, outcomes):
    """The level one row has earned. An absent, skipped, changed or failed test never counts as passed."""
    if row["kind"] == "vai trò" and not row["bound"]:
        return "L0"
    results = [outcomes.get(node, {}) for node in row["tests"]]
    if not results or not row["whole"] or any("failed" in (r.get("sqlite"), r.get("pg")) for r in results):
        return "L1"
    if not all("passed" in (r.get("sqlite"), r.get("pg")) for r in results):
        return "L1"
    if all(r.get("pg") == "passed" for r in results) and any(r.get("pg_cases", 0) for r in results):
        return "L3"
    return "L2"


def receipts():
    return json.loads(text_of(RECEIPTS))


def check():
    """The contents hold: the three counts, every test and evidence link exists, every gate named exists, every role link is a bound role."""
    table, problems = rows(), []
    counts = Counter(r["kind"] for r in table)
    if dict(counts) != EXPECTED:
        problems.append(f"counts {dict(counts)}, expected {EXPECTED}")
    defined = workflows_matrix.defined(modules_matrix.collected_tests())
    for row in table:
        for node in row["tests"]:
            path, _, name = node.partition("::")
            if node not in defined and not re.search(rf"^\s*def {re.escape(name)}\(", text_of(path) if (ROOT / path).is_file() else "", re.M):
                problems.append(f"{row['id']}: {node} does not exist")
    ids = {r["id"] for r in table if r["kind"] != "vai trò"}
    if set(ROWS) != ids:
        problems.append(f"rows without gates, or gates without a row: {sorted(set(ROWS) ^ ids)}")
    for name, (gates, _, _) in ROWS.items():
        problems += [f"{name}: unknown gate {gate}" for gate in gates.split() if gate not in GATES]
    for gate, (_, _, link, _) in GATES.items():
        if not (ROOT / "docs" / link.partition("#")[0]).is_file():
            problems.append(f"{gate}: {link} does not exist")
    if set(ROLE_TESTS) != bound_roles():
        problems.append(f"roles with an adapter and roles with tests differ: {sorted(set(ROLE_TESTS) ^ bound_roles())}")
    if problems:
        raise ValueError("release readiness:\n  " + "\n  ".join(problems))
    return table


def linked_files(nodes):
    """Links to the test files of a row, with the count of functions, so the reader opens the evidence in one click."""
    counted = Counter(node.partition("::")[0] for node in nodes)
    return "<br>".join(f"[{path.rsplit('/', 1)[-1]}](../{path}) · {n}" for path, n in counted.items()) or "—"


def measured(row, outcomes):
    results = [outcomes.get(node, {}) for node in row["tests"]]
    with_pg = sum(1 for r in results if r.get("pg") == "passed" and r.get("pg_cases", 0))
    unproved = sum(1 for r in results if "passed" not in (r.get("sqlite"), r.get("pg")))
    return (f"{len(results)} hàm, {with_pg} dùng PostgreSQL" + (f", {unproved} chưa có kết quả đạt" if unproved else "")) if results else "—"


def render_summary(data):
    table = check()
    levels = {kind: Counter(level_of(r, data["outcomes"]) for r in table if r["kind"] == kind) for kind in EXPECTED}
    out = ["| Nhóm | Tổng | " + " | ".join(LEVELS) + " | L4 trở lên |", "|---|---|" + "---|" * (len(LEVELS) + 1)]
    for kind, total in EXPECTED.items():
        out.append(f"| {kind.capitalize()} | {total} | " + " | ".join(str(levels[kind][level]) for level in LEVELS) + " | 0 |")
    no_screen = [r["id"] for r in table if r["kind"] == "module" and ROWS[r["id"]][2]]
    nodes = {node for r in table for node in r["tests"]}
    out += ["", f"Có {len(no_screen)} module mà một phần chỉ dùng được qua API, chưa có màn hình: {', '.join(no_screen)}.", "",
            f"Căn cứ: {len(nodes)} hàm phép thử. " + " ".join(f"{run['label']}: {run['text']}." for run in data["runs"])]
    return out


def gate_text(row):
    gates, _, api = ROWS[row["id"]]
    parts = [cell(row["beyond"])] if row["beyond"] else []
    if api:
        parts.append("Chưa có màn hình cho " + ", ".join(f"`{segment}`" for segment in api.split()) + ".")
    return "<br>".join(parts + [", ".join(gates.split() + ["G-NT"])])


def render_tables(data):
    table, outcomes = check(), data["outcomes"]
    out = ["### Cổng còn mở", "", "Các cổng " + ", ".join(EVERY_RELEASE) + " chặn việc phát hành của cả sản phẩm. Các cổng khác chặn đúng những dòng có ghi mã.", "",
           "| Mã | Điều kiện | Hiện trạng | Người quyết |", "|---|---|---|---|"]
    out += [f"| {gate} | {name} | {state} [Căn cứ]({link}) | {owner} |" for gate, (name, state, link, owner) in GATES.items()]
    for kind, title in (("module", "49 module"), ("workflow", "24 workflow")):
        out += ["", f"### {title}", "", "| Mã | Tên | Mức | Bằng chứng | Đã chạy | Còn thiếu và cổng |", "|---|---|---|---|---|---|"]
        out += [f"| {r['id']} | {cell(r['name'])} | {level_of(r, outcomes)} | {linked_files(r['tests'])} | {measured(r, outcomes)} | {gate_text(r)} |"
                for r in table if r["kind"] == kind]
    out += ["", "### 37 vai trò AI", "",
            "L0 nghĩa là AI của vai trò đó chưa chạy. Người vẫn có thể làm việc này trên các màn hình hiện có. Mức của vai trò đã gắn chỉ nói về "
            "phần việc nêu trong bảng, với câu trả lời do phép thử đặt sẵn. Chất lượng của mô hình nằm ở cổng G-MH.", "",
            "| Mã trong catalog | Phòng | Mức | Phần việc đã gắn | Bằng chứng | Đã chạy | Cổng |", "|---|---|---|---|---|---|---|"]
    for r in (r for r in table if r["kind"] == "vai trò"):
        out.append(f"| {r['id']} | {cell(r['name'])} | {level_of(r, outcomes)} | {r['work'] or 'Chưa có bộ nối'} | {linked_files(r['tests'])} | "
                   f"{measured(r, outcomes)} | {'G-MH, G-NT' if r['bound'] else 'Cần bộ nối riêng. G-MH, G-NT'} |")
    return out


def rendered(document, data):
    """The document with both generated blocks replaced; the hand-written text around them is kept."""
    for name, lines in (("SUMMARY", render_summary(data)), ("TABLES", render_tables(data))):
        begin, end = MARKS[name]
        assert document.count(begin) == 1 and document.count(end) == 1, f"{DOCUMENT} must hold the markers of {name} once"
        head, _, rest = document.partition(begin)
        document = head + begin + "\n" + "\n".join(lines) + "\n" + end + rest.partition(end)[2]
    return document


def read_junit(paths):
    """Outcome of every case: path::function -> [(case name, outcome)]."""
    out = {}
    for path in paths:
        for case in ElementTree.parse(path).getroot().iter("testcase"):
            state = "passed"
            for child in case:
                if child.tag in ("failure", "error"):
                    state = "failed"
                elif child.tag == "skipped" and state == "passed":
                    state = "skipped"
            places = [part for part in case.get("classname").split(".") if not part[:1].isupper()]  # the class of a method is not a folder
            node = "/".join(places) + ".py::" + case.get("name").split("[")[0]
            out.setdefault(node, []).append((case.get("name"), state))
    return out


def outcome(cases):
    states = {state for _, state in cases}
    return "failed" if "failed" in states else "passed" if "passed" in states else "skipped"


def postgres_only():
    """Functions whose own mark, or the mark of their whole file, lets them run only with a PostgreSQL server."""
    defined = workflows_matrix.defined(modules_matrix.collected_tests())
    gate = re.compile(r"^pytestmark = .*(AMC_TEST_PG|\bPG\b)", re.M)
    whole = {path for path in {node.partition("::")[0] for node in defined} if gate.search(text_of(path))}
    return {node for node, marked in defined.items() if marked or node.partition("::")[0] in whole}


def changed_since(commit, *places):
    """Files that differ between the commit of a run and the working tree: a result of that run says nothing about them."""
    done = subprocess.run(["git", "diff", "--name-only", commit, "--", *places], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True)
    return set(done.stdout.split())


def take_receipts(sqlite, pg, sqlite_commit, pg_commit, pg_run):
    """Keep the result of every function of the runs, so a link added later to a matrix finds its result without another run."""
    light, heavy, marked = read_junit(sqlite), read_junit(pg), postgres_only()
    linked = {node for row in rows() for node in row["tests"]}
    nodes = sorted(linked | set(light) | set(heavy))
    stale = {"sqlite": changed_since(sqlite_commit, "tests"), "pg": changed_since(pg_commit, "tests")}
    outcomes = {}
    for node in nodes:
        path, one = node.partition("::")[0], {}
        for key, cases in (("sqlite", light.get(node)), ("pg", heavy.get(node))):
            if cases:
                one[key] = "changed" if path in stale[key] else outcome(cases)
        if one.get("pg") == "passed":
            skipped = {name for name, state in light.get(node, []) if state == "skipped"}
            one["pg_cases"] = sum(1 for name, state in heavy[node] if state == "passed" and (name in skipped or node in marked or "postgres" in name))
        outcomes[node] = one

    def said(key):
        count = Counter(outcomes[node].get(key, "chưa chạy") for node in linked)
        names = {"passed": "đạt", "skipped": "bỏ qua", "failed": "đỏ", "changed": "thuộc tệp đã đổi sau lần chạy"}
        return ", ".join(f"{n} {names.get(state, state)}" for state, n in sorted(count.items()))

    def drift(commit):
        """A level tells of the code of its run, so the reader is told how much of the code has moved on since."""
        count = len(changed_since(commit, "app", "migrations"))
        return f"; {count} tệp mã ứng dụng đã đổi từ đó đến lúc lập báo cáo" if count else ""

    def red(results):
        """Every red test of the whole run, also one that no row links to: the tables alone would hide it."""
        names = sorted(node for node, cases in results.items() if outcome(cases) == "failed")
        return f"; {len(names)} phép thử đỏ trong cả lần chạy: " + ", ".join(f"`{name}`" for name in names) if names else "; không có phép thử đỏ trong cả lần chạy" if results else ""
    runs = [{"label": "Lần chạy không có PostgreSQL", "commit": sqlite_commit, "text": f"commit `{sqlite_commit[:8]}`, {said('sqlite')}{red(light)}{drift(sqlite_commit)}"},
            {"label": "Lần chạy có PostgreSQL", "commit": pg_commit, "text": f"{pg_run}, commit `{pg_commit[:8]}`, {said('pg')}{red(heavy)}{drift(pg_commit)}"}]
    target = ROOT / RECEIPTS
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = ",\n".join(f"{json.dumps(node)}: {json.dumps(one)}" for node, one in outcomes.items())  # one function per line: a readable diff
    target.write_text(f'{{"runs": {json.dumps(runs, ensure_ascii=False)},\n"outcomes": {{\n{lines}\n}}}}\n', encoding="utf-8", newline="\n")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = parser.add_mutually_exclusive_group(required=True)
    for flag in ("--check", "--write", "--receipt"):
        what.add_argument(flag, action="store_true")
    parser.add_argument("--sqlite", nargs="+", default=[])
    parser.add_argument("--pg", nargs="+", default=[])
    parser.add_argument("--sqlite-commit")
    parser.add_argument("--pg-commit")
    parser.add_argument("--pg-run", default="lab")
    args = parser.parse_args(argv)
    if args.receipt:
        if not (args.pg and args.pg_commit):
            parser.error("--receipt needs --pg and --pg-commit")
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        take_receipts(args.sqlite, args.pg, args.sqlite_commit or head, args.pg_commit, args.pg_run)
    document = text_of(DOCUMENT)
    fresh = rendered(document, receipts())
    if args.check:
        print(f"release readiness: {DOCUMENT} " + ("is current" if fresh == document else "DIFFERS from its sources (run --write)"))
        return 0 if fresh == document else 1
    (ROOT / DOCUMENT).write_text(fresh, encoding="utf-8", newline="\n")
    print(f"release readiness: {DOCUMENT} written")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
