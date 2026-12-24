---
name: amc-rehearse-before-lock
description: AMC documentation runs — rehearse the whole lock phase on a
  temporary clone and temporary W folder before taking the lock (run 112 held
  the lock 98 seconds); start the ledger reader before the lock; shell/tool
  hazards met on the way
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Run 112 (2026-12-15, item AD-60, a documentation run): the lock was held 98 seconds because everything was rehearsed first.

**How to apply (a run that changes documents or status lines only):**
- Before `run-begin`: do the previous run's post-release work, start the read-only ledger reader (Explore) in the background, then rehearse on `git clone --shared --no-checkout` of the repo plus a temporary W folder holding a masked lock copy with a fictitious start, copies of the logs the closing script reads, and `backup/HEAD.txt`. Patch, document check, word spans, shape check and the closing script's dry run all run there (eight rehearsal dry runs found six faults of the script; under the lock one dry run).
- Under the lock use two prepared shell scripts with the reading of the preview between them: A = run-begin, lock copy, model count, automation check, runtime lock check, patch, check, own commit, check again, model count, dry run; B = prewrite, real write, shape, guard, records commit, backup, release.
- Prove identity of what the reader read by wrapping `git show <previous records commit>:ledger` again and comparing; record prompt time and lock time separately.
- A reader that answers before the lock: say so in the record ("answered N minutes before the lock").

**Why:** a scheduled prompt arriving mid-turn stalls the turn for an hour or more; nothing is lost when no lock is held, so all slow work belongs before the lock (see [[amc-schedule-arrivals-stall-a-running-turn]]).

**Hazards met (my own observations, one session):**
- Backticks inside a double-quoted `python -c "..."` in bash are eaten by command substitution: put such checks in a script file.
- A Read issued in the same tool block as the Bash that writes its file runs in parallel and returns the old content: read in the next block.
- Never chain `rm -rf` of a temporary folder after a step that can fail on the same command line; a failed composition was followed by the removal anyway and the rehearsal outputs were lost.
- The lint wants numbers quoted from a reader's remark read back from the ledger (`trust_text` after a command check); a journal row has six cells.
- Facts files of the closing script may lack a key you assume (`floor_run`): derive such numbers by command instead.

Run 115 (review 8 #14 and AD-59 opened by its sheet): 17 dry runs before the lock (11 stopped on tool faults: number words, files missing from the temporary W, regexes of the schedule and work rows, the 700-character cap of field 10, a decimal comma), whole part B on the clone (guard, message, a commit on the clone only), the spot check 25 ok there and 7 red on a seeded copy; the lock was held 102 seconds. Two tools of the lock phase were NOT in the rehearsal, the lock-copy tool and the model-call tool, both labelled AD-60: the first dry run under the lock stopped and the second tool overwrote two files of run 114. Put every tool the lock-phase scripts call into the rehearsal, with the run's label inside, and check the labels before `run-begin`.

Related: [[amc-closing-library-gotchas]], [[amc-project-location-and-env-caveats]].


**Run 116 (a code run; lock held 17 minutes).** The code and the records script were written by agents on scratch clones and I reviewed both; the lock phase ran as five scripts (`r116_a.sh`, `r116_lab.sh`, `r116_commit.sh`, `r116_default.sh`, `r116_c.sh`), each rehearsed before the lock. The full default suite rehearsed on a COPY of the code clone (not the clone itself while the agent edits it) takes about 8 minutes on an idle machine and needs the fingerprint recorded in the copy first: six `test_adapter_fingerprint` tests are red while it is not (expected, not a regression). **How to apply:** give lock-phase tools the label as an argument (`r116_lockcopy.py <lock> <copy> <item>`, `r116_model.py <W> <before|after> <label>`), take the «after» model measure before the first dry run (it sits at the head of `r116_c.sh`), and compare the real preview with the rehearsal preview after masking hashes, dates and numbers (`$W/tmp/r116_cmp.py`): 0 differing lines this run, so only the key rows with their real values had to be read. A background command of the harness may be cut at its timeout: start the suite detached (`nohup … &`) and wait for its `.done` file in a foreground loop.


**Run 117 (a page run; lock held 12 minutes 23 seconds).** Page and journey were written by the main session on a clone (the journey red on the old page in a second clone holding only the new test file; the default suite rehearsed on a copy with the fingerprint recorded in the copy: about 7.5 minutes, and it gave the exact numbers); the closing script and the lock-phase scripts were written by an agent and rehearsed by it in both modes. Four faults still appeared only under the lock: (1) `r117_journey.sh` used `$T` without defining it (`set -u`: «T: unbound variable») — the one script the agent could not rehearse; (2) the first dry ran before the after-measure of the model calls (again); (3) the parser of the observation file had only seen the agent's placeholder (a dict) while the real file is a list; (4) the records named the WRITE time as the time of the sheet amendment. **How to apply:** before the lock run `bash -n` on every shell script and invoke each one at least up to its first real line; put a REAL observation file from the clone rehearsal into the rehearsal workspace; take the after-measure before the first dry run; read the times of earlier commits from Git. Run the journey before the default suite (it is timing-sensitive). `$W/tmp/r117_evidence.py` refuses a second run once files were added after its first: add every extra copy before its first run, or move its three lists away and rerun it.


**Run 118 (a tests-and-mutations run).** The lab arm and the mutation driver were rehearsed on the clone before the lock (about one minute per attempt) and that is where three faults showed: the hook that `Session.scalar` bypasses, the dead keep-alive connection after the 500, and the driver's verdict taken from the last variant. Two faults of mine in the same minutes: I edited a bash script WHILE it was running (bash reads by offset: a later line became «p: command not found»), and I wrote a patch script through a heredoc (it collapsed `\\[` and failed on its own anchor; the Write tool is the only way). **How to apply:** rehearse on the lab before the lock whenever new tests are lab-only; never edit a running script; write patch scripts with the Write tool and normalise line endings of both the script and its target.

Under the lock of run 118 (held 10 minutes 58 seconds) my own phase-2 wrapper called the closing script WITHOUT `--dry`: it wrote the three record documents at 03:11:55 (uncommitted; no guard, no commit). Recovered by `git checkout --` of exactly those three files (the rollback sheet field 15 names), then a true dry run, then the real write. **How to apply:** put `--dry` inside the wrapper script itself and never type the dry-run command by hand; after every dry run check `git status --porcelain` is still empty before going on; an empty log from a refused call is counted as a "stopped dry run" by the evidence tool, so name files truthfully (the early write's log was renamed `…-write-early-restored.out`). Also from run 118: a records agent that is still iterating on an unneeded mode gets stopped at a fixed cutoff (02:50) and its scripts patched by the main session (13 patches: a lab script demanding a clean tree where the item file is uncommitted by design, a stale commit message, repairs of the ledger read unwritten, a spot check tied to its own wording, two seeds broken); its usage file then has no totals (status `stopped`) and must not sit under the name the closing script reads. Give own tools names an agent cannot collide with: the agent overwrote my `r118_lab_rehearse.sh`.
