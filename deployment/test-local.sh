#!/usr/bin/env bash
# Exécuter depuis la racine du dépôt. Les identifiants expirent avec le test.
set -euo pipefail
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    unset ONMT_OLLAMA_IMAGE ONMT_API_IMAGE
fi
export ONMT_DEMO_USER=demo
ONMT_DEMO_PASSWORD="$(openssl rand -hex 20)"
export ONMT_DEMO_PASSWORD
compose=(docker compose -f deployment/compose.yaml)
mkdir -p artifacts/images
git rev-parse HEAD > artifacts/images/sha.txt
if [[ "${1:-}" == "--amd64" ]]; then
    docker buildx build --platform linux/amd64 --load -t "${ONMT_OLLAMA_IMAGE:-onmt-ollama:phase6}" \
        -f deployment/Dockerfile.ollama deployment
    compose+=(-f deployment/compose.amd64.yaml)
fi
docker buildx build --platform linux/amd64 --load -t "${ONMT_API_IMAGE:-onmt-ia-touriste:phase6-interne}" .
if [[ "${1:-}" == "--amd64" ]]; then
    docker image inspect "${ONMT_OLLAMA_IMAGE:-onmt-ollama:phase6}" "${ONMT_API_IMAGE:-onmt-ia-touriste:phase6-interne}" \
        --format '{{.Os}}/{{.Architecture}} {{.Size}} {{.Id}}' | tee artifacts/images/images.txt
    awk '$1 != "linux/amd64" {exit 1} {total += $2} END {if (NR != 2 || total > 8000000000) exit 1}' artifacts/images/images.txt
fi
if [[ -n "$("${compose[@]}" ps -aq)" ]]; then
    echo "Un projet Compose onmt-phase6 existe déjà." >&2
    exit 1
fi
trap '"${compose[@]}" down' EXIT
if ! "${compose[@]}" up -d; then
    "${compose[@]}" logs --tail 50 ollama
    exit 1
fi
"${compose[@]}" exec -T ollama ollama list
if ! python3 deployment/smoke.py http://127.0.0.1:8006 --metrics | tee artifacts/images/smoke.txt; then
    "${compose[@]}" logs --tail 40
    exit 1
fi
"${compose[@]}" logs api
"${compose[@]}" exec -T ollama ollama ps
