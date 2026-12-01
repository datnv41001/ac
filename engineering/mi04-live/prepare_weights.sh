#!/usr/bin/env bash
# Sourced by launch.sh. Arrays contain only reviewed filenames and full SHA-256 pins.
prepare_weights() {
  local i name file
  local -a local_names=(model model-2)
  mounts=()
  for i in "${!files[@]}"; do
    name="${local_names[i]}"
    file="$lab/$name.gguf"
    (set -C; : > "$file")
    stat -c '%d:%i' "$file" > "$lab/$name.identity"
    curl --fail --silent --show-error --location --max-time 135 --output "$file" "$remote/${files[i]}"
    echo "${hashes[i]}  $file" | sha256sum -c -
    chmod 444 "$file"
    if [[ -n "${AMC_MATCHED_ARM:-}" ]]; then
      printf '%s  %s\n' "${hashes[i]}" "${files[i]}" >> "$lab/out/model.sha256"
    else
      printf '%s\n' "${hashes[i]}" > "$lab/out/model.sha256"
    fi
    mounts+=(-v "$file:/weights/${files[i]}:ro")
  done
}
