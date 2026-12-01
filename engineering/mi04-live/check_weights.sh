#!/usr/bin/env bash
# Offline exercise of the actual launcher function. Caller provides an empty scratch directory.
set -euo pipefail
source "$(dirname "$0")/prepare_weights.sh"
lab=$1
mode=$2
mkdir "$lab/out"
AMC_MATCHED_ARM=B
remote=offline
files=(example-00001-of-00002.gguf example-00002-of-00002.gguf)
hashes=()
for name in "${files[@]}"; do
  hash=$(printf '%s' "$name" | sha256sum)
  hashes+=("${hash%% *}")
done
curl() {
  local output="" url=""
  while (( $# )); do
    if [[ $1 == --output ]]; then output=$2; shift; else url=$1; fi
    shift
  done
  if [[ $mode == corrupt && $url == *00002-of-00002.gguf ]]; then
    printf 'truncated' > "$output"
  else
    printf '%s' "${url##*/}" > "$output"
  fi
}
prepare_weights
test "${#mounts[@]}" -eq 4
test "${mounts[1]}" = "$lab/model.gguf:/weights/${files[0]}:ro"
test "${mounts[3]}" = "$lab/model-2.gguf:/weights/${files[1]}:ro"
test "$(wc -l < "$lab/out/model.sha256")" -eq 2
touch "$lab/ready-to-load"
