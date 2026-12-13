"""AD-19: the threat model of the four sandbox modules of stage 3 stays tied to the code it describes.

The document is read, never imported. Every API operation of the four modules (read from their routers) is named in the document
with the roles that may call it and at least one proving test; every test the document cites exists in the repository as a file
and a function; every audit event, row policy and trigger function of the four modules is named; each of the eight mandatory
negative tests is mapped to a test or to an open gap; every gap names an item or the risk table; the document carries no secret
and says that it was written by one model and one session, without an independent review."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = ROOT / "docs" / "AMC-THREAT-MODEL-STAGE3.md"
MODULES = {"support_desk": "app/support_desk.py", "commercial": "app/commercial.py", "billing": "app/billing.py", "influence": "app/influence.py"}
MIGRATIONS = {"support_desk": "migrations/support_desk/001_incidents.sql", "commercial": "migrations/commercial/001_sow.sql",
              "billing": "migrations/billing/001_subscription.sql", "influence": "migrations/influence/001_briefs.sql"}
CITATION = re.compile(r"`(tests/[\w/]+\.py)::(test_\w+)`")
OPERATION = re.compile(r'@router\.(get|post|put|patch|delete)\("([^"]*)"')
MANDATORY = 8


def operations():
    """Every operation of the four routers as `METHOD /full/path`, in the order the modules are listed above."""
    found = []
    for name, path in MODULES.items():
        source = (ROOT / path).read_text(encoding="utf-8")
        prefix = re.search(r'APIRouter\(prefix="([^"]+)"', source).group(1)
        found += [f"{method.upper()} {prefix}{tail}" for method, tail in OPERATION.findall(source)]
    return found


def cited(document):
    """Every citation of the document as (file, function), in the order of the text."""
    names = []
    for file, function in CITATION.findall(document):
        names.append((file, function))
    return names


def test_threat_model_names_every_operation_layer_test_and_gap_of_the_four_sandbox_modules():
    document = DOCUMENT.read_text(encoding="utf-8")
    lines = document.replace("\r\n", "\n").split("\n")
    rows = [line for line in lines if line.startswith("|")]
    assert "chưa có đánh giá độc lập" in document and "một mô hình, một phiên" in document and "L3" in document, "the document must state who wrote it and at what level"
    assert not re.search(r"postgres(ql)?://\S+@\S+|token=[A-Za-z0-9_\-]{16,}|password\s*[:=]\s*\S+|Bearer [A-Za-z0-9_.\-]{16,}", document), "no secret, no DSN, no token in the document"

    # (d) every operation, with the roles that may call it and a proving test on its row
    expected = operations()
    assert len(expected) == 26, expected
    unnamed = []
    for operation in expected:
        own = [row for row in rows if f"`{operation}`" in row]
        if len(own) != 1 or own[0].count(" | ") < 5 or not CITATION.search(own[0]):
            unnamed.append(operation)
    assert not unnamed, f"operations without a row that names the roles, the two layers and a proving test: {unnamed}"

    # every cited test exists as a file and as a function
    missing = [(file, function) for file, function in set(cited(document))
               if not (ROOT / file).exists() or not re.search(rf"^(async )?def {function}\(", (ROOT / file).read_text(encoding="utf-8"), re.M)]
    assert not missing, f"cited tests that do not exist: {missing}"
    assert len(set(cited(document))) >= 20, "the document cites the negative tests of the four modules, not one token test"

    # every audit event, row policy and trigger function of the four modules is named
    for name, path in MODULES.items():
        events = set(re.findall(r'"((?:support|commercial|billing|influence)\.[a-z_]+)"', (ROOT / path).read_text(encoding="utf-8")))
        assert events and all(f"`{event}`" in document for event in events), (name, [event for event in events if f"`{event}`" not in document])
    for name, path in MIGRATIONS.items():
        sql = (ROOT / path).read_text(encoding="utf-8")
        objects = set(re.findall(r"CREATE POLICY (\w+) ", sql)) | set(re.findall(r"EXECUTE FUNCTION (amc_acl\.\w+)\(\)", sql))
        assert objects and all(obj in document for obj in objects), (name, [obj for obj in objects if obj not in document])

    # (e) each mandatory negative test is mapped to a test or to an open gap
    for number in range(1, MANDATORY + 1):
        own = [row for row in rows if row.startswith(f"| {number} | ")]
        assert len(own) == 1 and (CITATION.search(own[0]) or re.search(r"\bAD-\d+", own[0])), f"mandatory row {number} is not mapped to a test or to an open item"

    # (f) every gap names an item of the backlog or the risk table, with a level
    gap_rows = [row for row in rows if re.search(r"\|[^|]*\b(cao|trung bình|thấp)\s*\|\s*$", row)]
    assert gap_rows and all(re.search(r"\bAD-\d+|[Mm]ục 11", row) for row in gap_rows), [row[:120] for row in gap_rows if not re.search(r"\bAD-\d+|[Mm]ục 11", row)]


MATRIX = ROOT / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
MATRIX_HEADER = "| Lượt ghi dòng | Commit của phép thử | Dòng yêu cầu | Phép thử | SQLite | PostgreSQL lab | Điều được kiểm |"
MODULE_TESTS = {"tests/test_support_desk.py", "tests/test_commercial.py", "tests/test_billing.py", "tests/test_influence.py"}


def test_the_matrix_leads_the_mandatory_rows_to_tests_of_the_four_sandbox_modules():
    """AD-19: the section the item adds to the negative-test matrix leads mandatory rows 1 and 2, row 3, the «resend» part of row 5 and row 6 to tests
    that exist in the files of the four modules, each with its result on SQLite and on the lab; the section is added after the part written by AD-05 and
    keeps the CRLF line endings of the file."""
    raw = MATRIX.read_bytes()
    assert raw.count(b"\r\n") == raw.count(b"\n"), "the matrix keeps its CRLF line endings"
    lines = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    start, end = lines.index("## Dòng thêm bởi AD-19"), lines.index("## Kiểm lại")
    assert lines[start - 1] == "" and any(line.startswith("Trạng thái sau AD-05") for line in lines[:start]), "the section is added after the part of AD-05"
    section = lines[start + 1:end]
    assert section.count(MATRIX_HEADER) == 1 and section[section.index(MATRIX_HEADER) + 1] == "|---|---|---|---|---|---|---|"
    rows = [line for line in section if line.startswith("| ") and line != MATRIX_HEADER]
    assert rows and all(row.endswith(" |") for row in rows)
    named, mandatory = set(), set()
    for row in rows:
        cells = [cell.strip() for cell in row[1:-1].split(" | ")]
        assert len(cells) == 7, (len(cells), row[:80])
        run, commits, line_no, tests, sqlite, lab, checked = cells
        assert run.isdigit() and re.fullmatch(r"`[0-9a-f]{7}`", commits) and checked, cells[:2]
        assert sqlite in {"đạt", "bỏ qua"} and lab == "đạt", (sqlite, lab)
        found = CITATION.findall(tests)
        assert len(found) == 1 and tests == f"`{found[0][0]}::{found[0][1]}`", tests[:80]
        file, function = found[0]
        assert file in MODULE_TESTS and (ROOT / file).exists(), file
        assert re.search(rf"^(async )?def {function}\(", (ROOT / file).read_text(encoding="utf-8"), re.M), (file, function)
        named.add(file)
        mandatory.add(line_no)
    assert named == MODULE_TESTS, named ^ MODULE_TESTS
    assert {"1 và 2", "3", "5 (phần gửi lại)", "6"} <= mandatory, mandatory
