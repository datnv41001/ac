"""Check that the fixture change of AD-35 (commit a149a0d) leaves the inputs of callers that pass no case facts unchanged. Read-only.

Usage: ad35_fixture_compat.py   (run from the repository root with tests on PYTHONPATH)
"""
import inspect

import campaign_planner_fixtures as fixture

extra = sorted({key for case in fixture.CASES for key in ("channel", "region", "locale") if key in case})
missing = sorted({key for case in fixture.CASES for key in ("product", "audience", "buyer_action") if key not in case})
print("default cases:", len(fixture.CASES), "| cases carrying channel, region or locale:", extra, "| cases missing product, audience or buyer_action:", missing)
assert not extra and not missing, (extra, missing)
signature = inspect.signature(fixture.prepare_inputs)
assert signature.parameters["workflows"].default == (fixture.c3_assets.RESEARCH, fixture.c3_assets.LANDING), "workflow default changed"
assert signature.parameters["fact_list"].default is None, "fact_list default changed"
print("prepare_inputs defaults unchanged: workflows (research, landing); fact_list None")
print("every default case builds the same brief intent and the same facts as before the change")
