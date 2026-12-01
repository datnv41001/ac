#!/usr/bin/env bash
# Called inside a host timeout; workflow cleanup runs even on preparation failure.
set -euo pipefail
here="$GITHUB_WORKSPACE/reviewed/engineering/mi04-live"
source_tree="$GITHUB_WORKSPACE/candidate"
lab="$RUNNER_TEMP/mi04"
image='ghcr.io/ggml-org/llama.cpp:server@sha256:20db01dc9a92bff54a5b9fe4078caa52be6a0c1fa73859c6449e25b9cb67f998'
test "$(git -C "$source_tree" rev-parse HEAD)" = 782f2ed6115a36cbfb7945d70da26f9ab7ba9794
test "$(git -C "$source_tree" rev-parse 'HEAD^{tree}')" = 30f322e312aa308f55a8d45355603a825b84bef8
test -z "$(git -C "$source_tree" status --porcelain)"
test "$(git -C "$GITHUB_WORKSPACE/reviewed" rev-parse HEAD)" = "$GITHUB_SHA"
git -C "$source_tree" rev-parse HEAD 'HEAD^{tree}' > "$lab/out/candidate.txt"
sha256sum "$source_tree/docs/evaluation/mi-sprint04/MANIFEST.json" | cut -d' ' -f1 >> "$lab/out/candidate.txt"
mkdir "$lab/source"
git -C "$source_tree" archive HEAD | tar -x -C "$lab/source"
docker pull --platform linux/amd64 "$image"
docker build --platform linux/amd64 -t "mi04-study:$GITHUB_RUN_ID" "$lab/source"
curl --fail --silent --show-error --location --max-time 135 --output "$lab/model.gguf" 'https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf'
echo "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db  $lab/model.gguf" | sha256sum -c -
sha256sum "$lab/model.gguf" | cut -d' ' -f1 > "$lab/out/model.sha256"
chmod 444 "$lab/model.gguf"
engine_id=$(docker image inspect -f '{{.Id}}' "$image")
docker run -d --name mi04-engine --network none --read-only --cap-drop ALL --security-opt no-new-privileges --user 10001:10001 --tmpfs /tmp:rw,noexec,nosuid -e HOME=/tmp \
  -v "$lab/model.gguf:/study.gguf:ro" "$image" -m /study.gguf --alias amc-local --host 127.0.0.1 --port 8080 -c 8192 -np 1 --no-warmup
eid=$(docker inspect -f '{{.Id}}' mi04-engine)
test "$(docker inspect -f '{{.Image}} {{.HostConfig.NetworkMode}} {{.HostConfig.ReadonlyRootfs}}' mi04-engine)" = "$engine_id none true"
docker inspect -f '{{.State.Pid}}' mi04-engine > "$lab/engine.pid"
printf '%s\n' "$image" "$engine_id" "$eid" "$(docker image inspect -f '{{.Id}}' "mi04-study:$GITHUB_RUN_ID")" > "$lab/out/engine.txt"
# The client shares only the network namespace. The model sees one read-only GGUF.
docker create --name mi04-client --network "container:$eid" --read-only --cap-drop ALL --security-opt no-new-privileges \
  --user "$(id -u):$(id -g)" --tmpfs /tmp:rw,noexec,nosuid --workdir /tmp \
  -e PYTHONPATH=/source -e PYTHONDONTWRITEBYTECODE=1 -v "$lab/source:/source:ro" -v "$here:/study:ro" -v "$lab/out:/out:rw" \
  "mi04-study:$GITHUB_RUN_ID" python /study/study.py /source /out "$MI04_DEADLINE"
test "$(docker inspect -f '{{.HostConfig.NetworkMode}} {{.HostConfig.ReadonlyRootfs}}' mi04-client)" = "container:$eid true"
docker start -a mi04-client
test "$(docker inspect -f '{{.State.ExitCode}}' mi04-client)" = 0
