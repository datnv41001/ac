"""Run 57: two hooks in the landing helper (before the staff group approvals and before the staff package approval), a `hooks` parameter
that hands them over from the connected flow, and two tests: the client reviewer on the Studio approvals (PostgreSQL lab) and on the
quote clarification approval (fixture `api`). Line endings are kept. Usage: r57_apply.py <repo> <snippet A> <snippet B>"""
import sys
from pathlib import Path

repo = Path(sys.argv[1])
snippet_a, snippet_b = (Path(p).read_text(encoding="utf-8").replace("\r\n", "\n") for p in sys.argv[2:4])


def edit(name, replacements, snippet):
    path = repo / name
    raw = path.read_bytes()
    assert raw.count(b"\r\n") == raw.count(b"\n"), name
    text = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in replacements:
        assert text.count(old) == 1, (name, text.count(old), old[:60])
        text = text.replace(old, new)
    assert snippet.startswith("\n\n") and text.endswith("\n") and not text.endswith("\n\n")
    compile(snippet, "snippet", "exec")
    path.write_bytes((text + snippet).replace("\n", "\r\n").encode("utf-8"))
    print(name, "| lines", (text + snippet).count("\n"))


BOARD = "tests/test_storyboard_distribution.py"
edit(BOARD, [
    ("def approved_destination(lab, base, owner, buyer, prep, board_snapshot, qa):",
     "def approved_destination(lab, base, owner, buyer, prep, board_snapshot, qa, *, before_group_approvals=None, before_package_approve=None):"),
    ("    assert not unresolved, unresolved\n    for group in groups:\n",
     "    assert not unresolved, unresolved\n    if before_group_approvals is not None:\n        before_group_approvals(studio, saved, groups)\n    for group in groups:\n"),
    ('    url = root + "/" + landing["id"]\n    accepted(api.post(url + "/approve", headers=qa["headers"], json={\n',
     '    url = root + "/" + landing["id"]\n    if before_package_approve is not None:\n        before_package_approve(url, landing)\n    accepted(api.post(url + "/approve", headers=qa["headers"], json={\n'),
    ("def run_connected_distribution(pool, release, *, inspect_intake=None, evidence_dir=None, handles=None):",
     "def run_connected_distribution(pool, release, *, inspect_intake=None, evidence_dir=None, handles=None, hooks=None):"),
    ("    landing_path, landing, plan = approved_destination(lab, base, owner, buyer, prep, snap, qa)\n",
     "    landing_path, landing, plan = approved_destination(lab, base, owner, buyer, prep, snap, qa, **(hooks or {}))\n"),
    ("from c3_fixtures import capture, withdraw\n", "from agency_fixtures import account\nfrom c3_fixtures import capture, withdraw\n"),
    ("from knowledge_fixtures import accepted\n", "from identity_fixtures import invite_member\nfrom knowledge_fixtures import accepted\n"),
], snippet_b)
edit("tests/test_c3_clarification.py", [
    ("from c3_task_fixtures import internal_workspace\n", "from c3_task_fixtures import internal_workspace\nfrom identity_fixtures import invite_member\n"),
], snippet_a)
