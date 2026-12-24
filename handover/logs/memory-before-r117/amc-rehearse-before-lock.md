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
