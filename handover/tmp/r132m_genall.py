"""Run 132 (main session): generates the whole per-run tool set of run 132 from the tools of run 131 by name substitution
(tmp/r132m_gen.py, one file per call) and prints, for each pair, whether the generated file differs from its model by the
names of the generator ONLY (tmp/r132m_gencmp.py) — a pair marked «MORE THAN NAMES» cannot occur here (pure substitution); the
point of the list is the ANCHORS the copies still carry: every «r132» tool must be re-anchored by command before use.
Not generated (run-131 specific content that is written anew for run 132): the patch tools r131m_fix*.py, the review-facts
tools r131_review_facts.py / r131_ra32_facts.py / r131_verify.py, the texts r131-texts.json, the generator and this driver,
the memory patch r131m_memory_patch.py and the state close r131m_state_close.py (both hold the closed record of run 131).
Usage: r132m_genall.py"""
import re
import subprocess
import sys
from pathlib import Path

T = Path(__file__).resolve().parent
PY = sys.executable
MAIN = """r131m_lock.sh r131m_wait.sh r131m_release.sh r131m_post.py r131m_usage.sh r131m_usage_evidence.py r131m_evidence_agents.py
r131m_scan.sh r131m_token_rescan.py r131m_prelock_tests.sh r131m_mutate.sh r131m_locktest.sh r131m_marker.sh r131m_rehearse.sh
r131m_rehearse_seed.py r131m_rehearse_tamper.py r131m_rehearse_c.sh r131m_ev_rehearse.sh r131m_post_rehearse.sh r131m_readpreview.py
r131m_spandiff.py r131m_usage_agents.py r131m_save_report.py r131m_factkeys.py r131m_check_r131.py r131m_check_r131b.py
r131m_check_e.py r131m_readhash.py r131m_regexprobe.py r131m_texts_make.py r131m_texts_preview.py r131m_texts_proof.py""".split()
RECORDS = """r131.py r131_c.sh r131_a.sh r131_item.sh r131_lab.sh r131_mutate.sh r131_default.sh r131_messages.py r131_matrix.py
r131_item_message.py r131_review_text.py r131_spotcheck.py r131_evidence.py r131_previewdiff.py r131_rehearse_setup.py
r131_rehearse.sh r131_rec_probe.py r131_red.sh q131_mutate.py""".split()
STEPS = [(re.compile(r"r131m_"), "r132m_"), (re.compile(r"r131_"), "r132_"), (re.compile(r"r131"), "r132"), (re.compile(r"q131"), "q132"),
         (re.compile(r"R131"), "R132"), (re.compile(r"r130"), "r131"), (re.compile(r"AD-61b"), "AD-61c"), (re.compile(r"AD-61a"), "AD-61b"),
         (re.compile(r"(?<!\d)131(?!\d)"), "132"), (re.compile(r"(?<!\d)130(?!\d)"), "131")]
if (T / "r132m_gencmp.py").exists():
    sys.exit("the set was already generated (r132m_gencmp.py exists): use r132m_gen.py per file for a fresh copy")
subprocess.run([PY, "-X", "utf8", str(T / "r132m_gen.py"), "r131m_gencmp.py", "r132m_gencmp.py"], check=True)
print(f"{'main session':14s} {'r131m_gencmp.py':32s} -> {'r132m_gencmp.py':32s} (the comparator itself: compared with its model by eye)")
done = 1
for role, names in (("main session", MAIN), ("records agent", RECORDS)):
    for name in names:
        assert (T / name).is_file(), name
        target = name
        for pattern, new in STEPS:
            target = pattern.sub(new, target)
        assert target != name, ("the name has nothing of run 131 in it", name)
        subprocess.run([PY, "-X", "utf8", str(T / "r132m_gen.py"), name, target], check=True, stdout=subprocess.DEVNULL)
        compare = subprocess.run([PY, "-X", "utf8", str(T / "r132m_gencmp.py"), str(T / name), str(T / target)], capture_output=True, text=True, encoding="utf-8")
        verdict = compare.stdout.strip().splitlines()[-1][:110] if compare.returncode == 0 else "COMPARATOR FAILED: " + compare.stderr.strip()[-110:]
        print(f"{role:14s} {name:32s} -> {target:32s} {verdict}")
        done += 1
print(f"generated {done} tools of run 132")
