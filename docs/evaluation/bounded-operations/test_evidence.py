"""Read-only verification of the stopped lab packet; no dispatcher, database or inference."""

import hashlib
import json
import subprocess
from pathlib import Path

PACKET = Path(__file__).resolve().parent
ROOT = PACKET.parents[2]
SALES = "docs/evaluation/sales-reliability"


def git(*arguments):
    return subprocess.check_output(["git", "-c", f"safe.directory={ROOT.as_posix()}", *arguments], cwd=ROOT)


def record(name):
    return json.loads((PACKET / name).read_bytes())


def test_reviewed_tree_and_manifest():
    cert = record("merge-72.json")
    merge = cert["merge"]
    assert git("show", "-s", "--format=%P", merge).decode().split() == cert["parents"] == cert["trial_parents"]
    assert cert["parents"][1] == cert["review_head"]
    assert git("rev-parse", merge + "^{tree}").decode().strip() == cert["merge_tree"] == cert["trial_tree"] == cert["head_tree"]
    raw = git("show", f"{merge}:{SALES}/MANIFEST.json")
    assert hashlib.sha256(raw).hexdigest() == cert["manifest_sha256"]
    files = json.loads(raw)["files"]
    assert len(files) == cert["blobs_read_back"] == 27
    for entry in files:
        blob = git("show", f"{merge}:{entry['path']}")
        assert len(blob) == entry["bytes"] and hashlib.sha256(blob).hexdigest() == entry["sha256"]


def test_preflight_stopped_before_allocation():
    gate = record("preflight.json")
    assert gate["baseline"] == record("merge-72.json")["merge"]
    assert gate["initial"]["memory_available_mib"] < 2048
    assert gate["initial"]["disk_free_bytes"] >= 20 * 1024**3
    assert all(s["available_mib"] < 2048 for s in gate["samples"])
    assert len(gate["samples"]) == 3
    assert all(gate[name] == 0 for name in (
        "target_attempts", "control_attempts", "fixture_setups", "render_batches", "render_requests", "restore_databases",
    ))


def test_historical_restart_scope():
    merge = record("merge-72.json")["merge"]
    old = json.loads(git("show", f"{merge}:{SALES}/mailbox-restart.json"))
    assert old["interrupted_before_commit"]["backend"] != old["resumed_before_commit"]["backend"]
    assert old["interrupted_before_commit"]["process"] != old["resumed_before_commit"]["process"]
    assert old["after_crash"]["raw_present"] and old["after_crash"]["ledger_events"] == ["hold"]
    closed = old["after_restart"]
    assert closed["result"] is None and closed["body"] == {} and closed["lease"] is None
    assert closed["guides"] == closed["content_checkpoints"] == 0
    assert (closed["input_tokens"], closed["output_tokens"]) == (110, 12)
    assert closed["ledger"] == [["hold", 0, 0], ["usage", 0, 0]]
