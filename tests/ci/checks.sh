# shellcheck shell=bash
# Source this in a CI step that runs several commands: a failing one no longer hides those behind it.
#   check <command…>    runs it; a failure is remembered and the step goes on
#   fresh <database>    the next commands use this new, empty database in the container amc-test-pg
#   report              last line of the step: writes the table of all commands and fails when one of them failed
failed=()
table="${RUNNER_TEMP:-/tmp}/checks.tsv"
check() {
  local began=$SECONDS result=0
  echo "::group::$*"
  "$@" || result=$?
  echo "::endgroup::"
  printf '%s\t%s\t%s\n' "$result" "$((SECONDS - began))" "$*" >> "$table"
  if ((result)); then
    failed+=("$*")
    echo "::error::exit $result: $*"
  fi
}
fresh() {
  docker exec amc-test-pg createdb -U postgres "$1"
  export AMC_MIGRATION_DSN="${AMC_MIGRATION_DSN%/*}/$1" DATABASE_URL="${DATABASE_URL%/*}/$1"
}
report() {
  { echo "| Exit | Seconds | Command |"; echo "|---:|---:|---|"
    while IFS=$'\t' read -r code seconds command; do echo "| $code | $seconds | \`$command\` |"; done < "$table"; } | tee -a "${GITHUB_STEP_SUMMARY:-/dev/null}"
  echo "${#failed[@]} failed"
  ((${#failed[@]} == 0))
}
