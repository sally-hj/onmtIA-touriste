#!/usr/bin/env bash
# Exécuter depuis la racine du dépôt. Les identifiants expirent avec le test.
set -euo pipefail
export ONMT_DEMO_USER=demo
ONMT_DEMO_PASSWORD="$(openssl rand -hex 20)"
export ONMT_DEMO_PASSWORD
compose=(docker compose -f deployment/compose.yaml)
if [[ "${1:-}" == "--amd64" ]]; then
    docker buildx build --platform linux/amd64 --load -t onmt-ollama:phase6 \
        -f deployment/Dockerfile.ollama deployment
    compose+=(-f deployment/compose.amd64.yaml)
fi
docker buildx build --platform linux/amd64 --load -t onmt-ia-touriste:phase6-interne .
if [[ -n "$("${compose[@]}" ps -aq)" ]]; then
    echo "Un projet Compose onmt-phase6 existe déjà." >&2
    exit 1
fi
trap '"${compose[@]}" down' EXIT
"${compose[@]}" up -d
"${compose[@]}" exec -T ollama ollama list
if ! python3 deployment/smoke.py http://127.0.0.1:8006; then
    "${compose[@]}" logs --tail 40
    exit 1
fi
"${compose[@]}" logs api
"${compose[@]}" exec -T ollama ollama ps
