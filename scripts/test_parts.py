"""Divide the whole suite over parallel CI jobs: pytest collects everything and keeps one part of the files.

  AMC_TEST_PART=kept python -m pytest -p scripts.test_parts     the files whose rows or evidence later steps of `api-tests` read
  AMC_TEST_PART=1/3  python -m pytest -p scripts.test_parts     one of three parts of all the other files

Nothing is divided without AMC_TEST_PART. A file is never split, and a new file lands in a part without anybody listing it."""
from fnmatch import fnmatchcase
import os
from pathlib import Path
import re

KEPT = (
    # They write the evidence that api-tests uploads.
    "test_storyboard_*.py", "test_rfq_evidence.py", "test_strategy_study.py", "test_strategy_runtime_handoff.py",
    "test_research_instruction.py", "test_product_guide*.py", "test_rfq_desk_authority.py", "test_production_studios.py", "test_wf03_budget.py",
    # They fill the tables that rehearse_archive demands: company records, knowledge, objectives in every state, internal briefs,
    # used refresh grants.
    "test_company_*.py", "test_business_*.py", "test_knowledge_*.py", "test_claim_*.py", "test_c3_task_intent.py", "test_c3_internal_worker.py",
    "test_recipients.py", "test_delivery.py", "test_dynamic_execution.py", "test_device_sessions.py",
)


def divide(files, part):
    """The files of one part, in the order of the names so that every job divides them alike."""
    kept = {file for file in files if any(fnmatchcase(Path(file).name, pattern) for pattern in KEPT)}
    if part == "kept":
        return kept
    found = re.fullmatch(r"([1-9])/([1-9])", part)
    if not found or int(found[1]) > int(found[2]):
        raise ValueError(f"AMC_TEST_PART is 'kept' or a part such as 1/3, not {part!r}")
    return set(sorted(set(files) - kept)[int(found[1]) - 1::int(found[2])])


def pytest_collection_modifyitems(config, items):
    part = os.environ.get("AMC_TEST_PART")
    if part:
        mine = divide({item.location[0].replace("\\", "/") for item in items}, part)
        away = [item for item in items if item.location[0].replace("\\", "/") not in mine]
        config.hook.pytest_deselected(items=away)
        items[:] = [item for item in items if item.location[0].replace("\\", "/") in mine]
        print(f"\npart {part}: {len(mine)} files, {len(items)} tests here, {len(away)} in the other parts")
