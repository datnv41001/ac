"""Proposal G-17: the labelled sentences keep their text, and the recorded result of the held-out part is the one the tool gives."""
import hashlib
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ad_claim_check", ROOT / "scripts" / "ad_claim_check.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

# The labels as committed in 5c846fbb, before the candidate rule (ddaf4411). Line ends do not count.
DIGESTS = {"tuning": "57dae3534e0ef74189edda47aff7c2a9cd6bbafaa75a9f45ce6da84ab8d4b35a",
           "holdout": "dbb9ad920a07cb732642550708bbe1dcd9d867c3459bb2a3f0e530912d267775"}


def counts(split, rule):
    row = tool.measure(tool.load(split), rule)
    return row["missed"], row["needs_proof"], row["stopped"], row["harmless"]


def test_the_sentences_and_labels_are_the_ones_committed_before_the_candidate():
    for split, digest in DIGESTS.items():
        text = (tool.CASES / f"{split}-v1.json").read_text(encoding="utf-8")
        assert hashlib.sha256(text.encode()).hexdigest() == digest, split


def test_the_first_held_out_result_is_kept_as_it_came_out():
    """A changed candidate needs new held-out sentences: these have been seen."""
    assert counts("holdout", tool.current) == (28, 30, 4, 34)
    assert counts("holdout", tool.candidate) == (13, 30, 11, 34)


def test_the_candidate_is_not_used_by_the_product():
    assert not [path for path in (ROOT / "app").rglob("*.py") if "ad_claim_check" in path.read_text(encoding="utf-8")]
