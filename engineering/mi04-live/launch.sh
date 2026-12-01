#!/usr/bin/env bash
# Called inside a host timeout; workflow cleanup runs even on preparation failure.
set -euo pipefail
here="$GITHUB_WORKSPACE/reviewed/engineering/mi04-live"
source_tree="$GITHUB_WORKSPACE/candidate"
lab="$RUNNER_TEMP/mi04"
image='ghcr.io/ggml-org/llama.cpp:server@sha256:20db01dc9a92bff54a5b9fe4078caa52be6a0c1fa73859c6449e25b9cb67f998'
case "${AMC_MATCHED_ARM:-historical}" in
  A|B)
    source_sha=bd7d10e48b3a2d24e59df90c5297e182cb52e669
    source_digest=12945cdff79d84c2feffa5e93fa743241a11618b
    ;;
  historical)
    source_sha=782f2ed6115a36cbfb7945d70da26f9ab7ba9794
    source_digest=30f322e312aa308f55a8d45355603a825b84bef8
    ;;
  *) exit 1 ;;
esac
test "$(git -C "$source_tree" rev-parse HEAD)" = "$source_sha"
test "$(git -C "$source_tree" rev-parse 'HEAD^{tree}')" = "$source_digest"
test -z "$(git -C "$source_tree" status --porcelain)"
test "$(git -C "$GITHUB_WORKSPACE/reviewed" rev-parse HEAD)" = "$GITHUB_SHA"
git -C "$source_tree" rev-parse HEAD 'HEAD^{tree}' > "$lab/out/candidate.txt"
sha256sum "$source_tree/docs/evaluation/mi-sprint04/MANIFEST.json" | cut -d' ' -f1 >> "$lab/out/candidate.txt"
mkdir "$lab/source" "$lab/control"
test "$(nproc)" -ge 2
owner="$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
docker info -f '{{.DockerRootDir}}' > "$lab/docker-root"
if [[ -n "${AMC_MATCHED_ARM:-}" ]]; then
  python3 "$here/matched_admission.py" "$lab"
fi
git -C "$source_tree" archive HEAD | tar -x -C "$lab/source"
if [[ -n "${AMC_MATCHED_ARM:-}" ]]; then
  # The original D3 manifest includes its historical HANDOFF; D3.1 freezes a newer one.
  test "$(git -C "$source_tree" rev-parse HEAD^)" = 782f2ed6115a36cbfb7945d70da26f9ab7ba9794
  git -C "$source_tree" show HEAD^:HANDOFF.md > "$lab/source/.mi04-d3-handoff"
fi
docker pull --platform linux/amd64 "$image"
client_ref='python:3.12.16-slim@sha256:4a68d3169325c47e1bafbb86425220f03fbdff6f079a419e8d39407183288217'
docker pull --platform linux/amd64 "$client_ref"
client_image=$(docker image inspect -f '{{.Id}}' "$client_ref")
mkdir "$lab/deps"
stat -c '%d:%i' "$lab/deps" > "$lab/deps.identity"
# Only the dependency preparer has registry access. It has no model, source or evidence mount.
docker create --cidfile "$lab/prep.cid" --label "amc.mi04.owner=$owner-prep" --user "$(id -u):$(id -g)" \
  --cap-drop ALL --read-only --security-opt no-new-privileges --tmpfs /tmp:rw,noexec,nosuid \
  -e PYTHONDONTWRITEBYTECODE=1 -v "$lab/deps:/deps:rw" -v "$here/client.lock:/client.lock:ro" \
  "$client_ref" sh -ec 'python -m pip --isolated install --disable-pip-version-check --no-cache-dir --target /deps --only-binary=:all: --require-hashes --no-deps -r /client.lock && PYTHONPATH=/deps python -m pip check'
prep=$(cat "$lab/prep.cid")
docker start -a "$prep"
test "$(docker inspect -f '{{.Image}} {{.State.ExitCode}}' "$prep")" = "$client_image 0"
printf '%s\n' "$client_ref" "$client_image" > "$lab/out/client-pin.txt"
sha256sum "$here/client.lock" | cut -d' ' -f1 >> "$lab/out/client-pin.txt"
# Each split GGUF keeps its original basename inside the same model directory.
if [[ "${AMC_MATCHED_ARM:-}" == B ]]; then
  remote='https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/resolve/bb5d59e06d9551d752d08b292a50eb208b07ab1f'
  files=(qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf)
  hashes=(dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db 539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a)
else
  remote='https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67'
  files=(qwen2.5-0.5b-instruct-q4_k_m.gguf)
  hashes=(74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db)
fi
# shellcheck source=prepare_weights.sh
source "$here/prepare_weights.sh"
prepare_weights
engine_id=$(docker image inspect -f '{{.Id}}' "$image")
docker create --cidfile "$lab/engine.cid" --label "amc.mi04.owner=$owner-engine" --cpus 2 --network none --read-only --cap-drop ALL --security-opt no-new-privileges --user 10001:10001 --tmpfs /tmp:rw,noexec,nosuid -e HOME=/tmp \
  "${mounts[@]}" "$image" -m "/weights/${files[0]}" --alias amc-local --host 127.0.0.1 --port 8080 -c 8192 -np 1 --no-warmup
eid=$(cat "$lab/engine.cid")
docker start "$eid"
test "$(docker inspect -f '{{.Image}} {{.HostConfig.NetworkMode}} {{.HostConfig.ReadonlyRootfs}}' "$eid")" = "$engine_id none true"
printf '%s\n' "$image" "$engine_id" "$eid" "$client_image" > "$lab/out/engine.txt"
# The client shares only the network namespace. The engine sees only its verified read-only weights.
docker create --cidfile "$lab/client.cid" --label "amc.mi04.owner=$owner-client" --network "container:$eid" --read-only --cap-drop ALL --security-opt no-new-privileges \
  --user "$(id -u):$(id -g)" --tmpfs /tmp:rw,noexec,nosuid --workdir /tmp \
  -v "$lab/control:/control:ro" -v "$lab/deps:/deps:ro" -e AMC_MATCHED_ARM="${AMC_MATCHED_ARM:-}" -e PYTHONPATH=/source:/deps -e PYTHONDONTWRITEBYTECODE=1 -v "$lab/source:/source:ro" -v "$here:/study:ro" -v "$lab/out:/out:rw" \
  "$client_ref" python /study/study.py /source /out "$MI04_DEADLINE"
cid=$(cat "$lab/client.cid")
test "$(docker inspect -f '{{.Image}} {{.HostConfig.NetworkMode}} {{.HostConfig.ReadonlyRootfs}}' "$cid")" = "$client_image container:$eid true"
python3 "$here/observer.py" supervise "$lab" "$MI04_DEADLINE"
