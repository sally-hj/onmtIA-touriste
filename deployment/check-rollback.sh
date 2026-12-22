#!/usr/bin/env bash
# Utiliser les mêmes droits de lecture que la Container App.
set -euo pipefail
python -m deployment.verify_revision
refs="$(python -m deployment.verify_revision --refs)"
if [[ "${1:-}" == --candidate ]]; then
    refs="$(REVISION=candidate python -m deployment.verify_revision --delivered --refs)"
fi
export DOCKER_CONFIG
DOCKER_CONFIG="$(mktemp -d /dev/shm/onmt-read.XXXXXXXX)"
trap 'rm -rf -- "$DOCKER_CONFIG"' EXIT
printf '%s' "${ACR_PULL_PASSWORD:?}" | docker login acrontouriste6fc.azurecr.io -u onmt-pull --password-stdin
unset ACR_PULL_PASSWORD
while IFS= read -r ref; do
    [[ "$ref" =~ ^acrontouriste6fc\.azurecr\.io/onmt-(ia-touriste|ollama)@sha256:[a-f0-9]{64}$ ]] || exit 1
    docker pull --platform linux/amd64 "$ref"
    [[ "$(docker image inspect "$ref" --format '{{.Os}}/{{.Architecture}}')" == linux/amd64 ]] || exit 1
done <<< "$refs"
