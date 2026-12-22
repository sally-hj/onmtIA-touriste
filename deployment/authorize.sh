#!/usr/bin/env bash
# Recontrôler la tête de main après les campagnes et les attentes d'approbation.
set -euo pipefail
refuse() {
    echo 'Livraison refusée. Vérifier la référence, la variable et le SHA courant de main.' >&2
    exit 1
}
[[ "$GITHUB_EVENT_NAME" == workflow_dispatch && "$GITHUB_REF" == refs/heads/main ]] || refuse
[[ "$GITHUB_REPOSITORY" == sally-hj/onmtIA-touriste && "$GITHUB_RUN_ATTEMPT" == 1 ]] || refuse
[[ "${AZURE_DEPLOY_ENABLED:-}" == true && "$GITHUB_SHA" =~ ^[a-f0-9]{40}$ ]] || refuse
[[ "${DEPLOY_SHA:-}" == "$GITHUB_SHA" && "$(git rev-parse HEAD)" == "$GITHUB_SHA" ]] || refuse
[[ "$(gh api "repos/$GITHUB_REPOSITORY/commits/main" --jq .sha)" == "$GITHUB_SHA" ]] || refuse
