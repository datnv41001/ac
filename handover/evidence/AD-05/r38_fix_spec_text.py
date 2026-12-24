"""Run 38: text corrections of the closing spec, each one applied where it is found exactly once.
  * path parameters: no braces (the tool fills with `format_map` and refuses `{word}` in what it writes), angle form
  * order of the next steps: the two small routes first, then the Studio production group, as the checkpoint says
  * the unfinished part of row 8 is named in words (the labels (a), (c) are no longer defined anywhere)
  * no pipe inside a table cell (`ContractSubmit | Submit` would split the row)
  * evidence list: the spec-fixing scripts
Usage: r38_fix_spec_text.py <spec json> [--write]   (without --write it only reports)"""
import json
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
write = "--write" in sys.argv
spec = json.loads(path.read_text(encoding="utf-8"))

WORK = spec["replace"]["| Việc kế |"]
DOING = spec["replace"]["| Hạng mục đang làm |"]
EVIDENCE = spec["brief"]["14. Required evidence"]

EDITS = [
    (WORK, "(1) {X[remaining]} thao tác chưa quét của dòng 3: (a) nhóm sản xuất studio, năm thao tác: `…/studio/production/{{pid}}/visits` và `…/{{pid}}/submissions` "
           "(thân `ContractSubmit | Submit`, qua `production_studios.intake`: `visit_id` phải là lượt mở trang của chính người gọi và của gói landing này, 409); "
           "`…/{{pid}}/storyboard-distributions` (tra tài liệu storyboard trong tenant rồi bắt cùng campaign, khách và nhãn hiệu với landing, 404; lệch "
           "`expected_run_id` thì 412); `…/storyboard-distributions/{{ident}}/visits` và `…/{{ident}}/submissions`; fixture nặng (`pool` của registry PostgreSQL, "
           "`tests/test_storyboard_distribution.py`, `tests/test_production_studios.py`), nên đọc fixture trước và dùng đột biến trong bộ nhớ nếu fixture cần adapter; "
           "(b) `…/business-workspace/marketing/clarifications/propose` (thân `Selection | Proposal`, `workspace_brief_id`; handler `app/c3_clarification.py`, "
           "phép thử có sẵn `tests/test_c3_clarification.py`); (c) `…/campaigns/{{campaign_id}}/business-desk/{{role}}/decisions` (các trường `plan_id`, `request_id`, "
           "`rfq_id`, `appointment_id`, `entity_id`, `assignee_id`; handler `app/campaign_role_desk.py`, phép thử có sẵn `tests/test_business_authority_paths.py`).",
     "(1) {X[remaining]} thao tác chưa quét của dòng 3, hai route nhỏ trước rồi nhóm nặng: (a) `…/business-workspace/marketing/clarifications/propose` "
     "(thân `Selection` và `Proposal`, `workspace_brief_id`; handler `app/c3_clarification.py`, phép thử có sẵn `tests/test_c3_clarification.py`); "
     "(b) `…/campaigns/<campaign_id>/business-desk/<role>/decisions` (thân `Sales`, `Consultation`, `AppointmentDecision`, `Feedback`; các trường `plan_id`, "
     "`request_id`, `rfq_id`, `appointment_id`, `entity_id`, `assignee_id`; handler `app/campaign_role_desk.py`, phép thử có sẵn `tests/test_business_authority_paths.py`); "
     "(c) nhóm sản xuất studio, năm thao tác dưới `…/deliverables/<did>/studio/production/`: `<pid>/visits` và `<pid>/submissions` (thân `Visit`, `ContractSubmit` và "
     "`Submit`; qua `production_studios.intake`: `visit_id` phải là lượt mở trang của chính người gọi và của gói landing này, 409), `<pid>/storyboard-distributions` "
     "(thân `Commission`: `storyboard_document_id` tra trong tenant rồi bắt cùng campaign, khách và nhãn hiệu với landing, 404; lệch `expected_run_id` thì 412), "
     "`<pid>/storyboard-distributions/<ident>/visits` và `<ident>/submissions`; fixture nặng (`pool` của `tests/test_registry.py`, cần `AMC_MIGRATION_DSN` của lab "
     "PostgreSQL; `tests/test_storyboard_distribution.py`, `tests/test_production_studios.py`), nên đọc fixture trước và dùng đột biến trong bộ nhớ nếu fixture cần adapter."),
    (DOING, "Việc dang, làm tiếp theo thứ tự rủi ro: {X[remaining]} thao tác chưa quét của dòng 3 (năm thao tác sản xuất studio, `clarifications/propose`, "
            "`business-desk/{{role}}/decisions`), phần dư của `sandbox/commands` (chín trường mã chưa thử, mã hành động thật của campaign khác); phần dở của dòng 8 (a), (c); nhánh",
     "Việc dang, làm tiếp theo thứ tự rủi ro: {X[remaining]} thao tác chưa quét của dòng 3 (hai route nhỏ `clarifications/propose` và `business-desk/<role>/decisions` "
     "trước, rồi năm thao tác sản xuất studio), phần dư của `sandbox/commands` (chín trường mã chưa thử, mã hành động thật của campaign khác); phần dở của dòng 8 "
     "(các router ngoài `app/main.py`, phản hồi 422 của route ngoài xác thực); nhánh"),
    (EVIDENCE, "bản sao của `r38_inventory.py`, `r38_make_test.py`, `r38_diag_inventory.py` và `r38.json`.",
     "bản sao của `r38_inventory.py`, `r38_make_test.py`, `r38_diag_inventory.py`, `r38_fix_spec_braces.py`, `r38_fix_spec_text.py` và `r38.json`."),
]


def texts(node):
    if isinstance(node, dict):
        for value in node.values():
            yield from texts(value)
    elif isinstance(node, list):
        for value in node:
            yield from texts(value)
    elif isinstance(node, str):
        yield node


def fix(node):
    """Every listed edit (applied to the strings that hold it) and the angle form of the remaining path parameters."""
    if isinstance(node, dict):
        return {key: fix(value) for key, value in node.items()}
    if isinstance(node, list):
        return [fix(value) for value in node]
    if not isinstance(node, str):
        return node
    for holder, old, new in EDITS:
        if old in node:
            assert node.count(old) == 1, ("edit found more than once in one string", old[:60])
            node = node.replace(old, new)
    return re.sub(r"\{\{([a-z_]+)\}\}", lambda match: "<" + match.group(1) + ">", node)


before = {text: 1 for text in texts(spec)}
for holder, old, new in EDITS:
    found = sum(text.count(old) for text in before)
    assert found == 1, ("edit must be found exactly once in the spec", found, old[:70])
fixed = fix(spec)
flat = list(texts(fixed))
print("edits applied:", len(EDITS))
print("braces left:", [m.group(0) for text in flat for m in re.finditer(r"\{\{?[A-Za-z_0-9\[\]]+\}\}?", text) if not re.match(r"\{(X|T|C|D|L|OLD|S|P)\[", m.group(0))][:9])
pipes = [(m.group(0)) for text in flat for m in re.finditer(r"`[^`]*\|[^`]*`", text)]
print("pipes inside code spans:", pipes)
if write:
    path.write_text(json.dumps(fixed, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
    print("written")
else:
    print("nothing written")
