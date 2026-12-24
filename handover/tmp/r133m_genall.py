"""Run 133 (main session): generates the per-run tool set of run 133 from the tools of run 132 by name substitution
(tmp/r133m_gen.py, one file per call). Every generated copy still carries the ANCHORS of run 132 and is re-anchored afterwards by
exact-match patches; nothing generated is used before the patches and the rehearsals. Files written fresh for run 133 and
therefore NOT generated: r133_default.sh, q133_mutate.py, r133mut.py, r133m_usage_agents.py, r133m_gen.py, this driver,
r133m_patch_tests.py, the probes r133m_probe_*.py.
Usage: r133m_genall.py"""
import subprocess
import sys
from pathlib import Path

T = Path(__file__).resolve().parent
PY = sys.executable
MAIN = """r132m_lock.sh r132m_wait.sh r132m_release.sh r132m_post.py r132m_usage.sh r132m_usage_evidence.py r132m_evidence_agents.py
r132m_scan.sh r132m_token_rescan.py r132m_locktest.sh r132m_marker.sh r132m_tools_list.py r132m_post_rehearse.sh r132m_readpreview.py
r132m_save_report.py r132m_memory.py r132m_state_close.py r132m_prepcmp.py r132m_spot_rehearse.sh r132m_ev_rehearse.sh r132m_gencmp.py""".split()
RECORDS = """r132.py r132_c.sh r132_a.sh r132_item.sh r132_lab.sh r132_mutate.sh r132_messages.py r132_matrix.py r132_item_message.py
r132_spotcheck.py r132_evidence.py r132_previewdiff.py r132_rehearse_setup.py r132_rehearse.sh r132_red.sh""".split()
TARGET = {"r132m_lock.sh": "r133m_lock.sh", "r132m_wait.sh": "r133m_wait.sh", "r132m_release.sh": "r133m_release.sh", "r132m_post.py": "r133m_post.py",
          "r132m_usage.sh": "r133m_usage.sh", "r132m_usage_evidence.py": "r133m_usage_evidence.py", "r132m_evidence_agents.py": "r133m_evidence_agents.py",
          "r132m_scan.sh": "r133m_scan.sh", "r132m_token_rescan.py": "r133m_token_rescan.py", "r132m_locktest.sh": "r133m_locktest.sh",
          "r132m_marker.sh": "r133m_marker.sh", "r132m_tools_list.py": "r133m_tools_list.py", "r132m_post_rehearse.sh": "r133m_post_rehearse.sh",
          "r132m_readpreview.py": "r133m_readpreview.py", "r132m_save_report.py": "r133m_save_report.py", "r132m_memory.py": "r133m_memory.py",
          "r132m_state_close.py": "r133m_state_close.py", "r132m_prepcmp.py": "r133m_prepcmp.py", "r132m_spot_rehearse.sh": "r133m_spot_rehearse.sh",
          "r132m_ev_rehearse.sh": "r133m_ev_rehearse.sh", "r132m_gencmp.py": "r133m_gencmp.py",
          "r132.py": "r133.py", "r132_c.sh": "r133_c.sh", "r132_a.sh": "r133_a.sh", "r132_item.sh": "r133_item.sh", "r132_lab.sh": "r133_lab.sh",
          "r132_mutate.sh": "r133_mutate.sh", "r132_messages.py": "r133_messages.py", "r132_matrix.py": "r133_matrix.py",
          "r132_item_message.py": "r133_item_message.py", "r132_spotcheck.py": "r133_spotcheck.py", "r132_evidence.py": "r133_evidence.py",
          "r132_previewdiff.py": "r133_previewdiff.py", "r132_rehearse_setup.py": "r133_rehearse_setup.py", "r132_rehearse.sh": "r133_rehearse.sh",
          "r132_red.sh": "r133_red.sh"}
force = "--force" in sys.argv
done = 0
for name in MAIN + RECORDS:
    assert (T / name).is_file(), name
    target = TARGET[name]
    if (T / target).exists() and not force:
        print(f"kept     {target} (exists)")
        continue
    subprocess.run([PY, "-X", "utf8", str(T / "r133m_gen.py"), name, target], check=True)
    done += 1
print(f"generated {done} tools of run 133")
