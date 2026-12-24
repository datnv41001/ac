#!/usr/bin/env bash
# Push of 2026-12-24 (the owner's explicit request in the conversation: «đẩy hết code đã làm … lên git … đẩy vào nhánh main»):
# the local main of the working repo goes to the GitHub repository the integration checkout names as ITS origin
# (datnv41001/ac, read from AMC-MAIN-INTEGRATION/.git/config). The working repo's own «origin» is the read-only integration
# checkout and is NOT touched: the push names the GitHub URL directly, so no remote, no tracking branch and no git
# configuration changes. Fast-forward only (the remote main must be an ancestor of the local main), never forced.
# Credentials: the token of the owner account, taken from the gh keyring into an environment variable for this one command
# and never printed. Nothing is committed here: the tree must already be clean.
# Usage: bash r133m_push.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
URL=https://github.com/datnv41001/ac.git
cd "$W/main" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY — nothing is pushed"; git status --short | head -n 10; exit 1; }
LOCAL="$(git rev-parse HEAD)"
REMOTE="$(git ls-remote "$URL" refs/heads/main 2>/dev/null | cut -f1)"
[ -n "$REMOTE" ] || { echo "REMOTE MAIN NOT READABLE"; exit 1; }
if [ "$REMOTE" = "$LOCAL" ]; then echo "already there: remote main == local main ($LOCAL)"; exit 0; fi
git merge-base --is-ancestor "$REMOTE" "$LOCAL" || { echo "NOT A FAST-FORWARD: remote main $REMOTE is not an ancestor of local main $LOCAL — stop (no merge, no force)"; exit 1; }
echo "fast-forward: remote main $(git rev-parse --short "$REMOTE") -> local main $(git rev-parse --short "$LOCAL"), $(git rev-list --count "$REMOTE..$LOCAL") commits, at $(date '+%H:%M:%S')"
GH_TOKEN="$(gh auth token --user datnv41001 2>/dev/null)"
[ -n "$GH_TOKEN" ] || { echo "NO TOKEN FOR THE OWNER ACCOUNT (gh auth token failed)"; exit 1; }
export GH_TOKEN GIT_TERMINAL_PROMPT=0
git -c credential.helper= -c credential.helper='!gh auth git-credential' push --porcelain "$URL" main:main 2>&1 | grep -v -i 'token' | cut -c1-200
unset GH_TOKEN
AFTER="$(git ls-remote "$URL" refs/heads/main 2>/dev/null | cut -f1)"
if [ "$AFTER" = "$LOCAL" ]; then echo "PUSHED: GitHub main == local main $LOCAL at $(date '+%H:%M:%S')"; else echo "NOT CONFIRMED: GitHub main is ${AFTER:-unreadable}, local main is $LOCAL"; exit 1; fi
echo "local repo unchanged: HEAD $(git rev-parse --short HEAD), dirty $(git status --porcelain | wc -l | tr -d ' '), origin/main (the integration checkout) still $(git rev-parse --short origin/main)"
