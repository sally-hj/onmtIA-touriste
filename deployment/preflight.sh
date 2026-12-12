#!/usr/bin/env bash
# Contrôle en lecture des ressources dédiées, y compris au premier déploiement.
set -euo pipefail
trap 'echo "Échec du contrôle Azure à la ligne $LINENO" >&2' ERR
check_region() {
    local canonical
    canonical="$(printf '%s' "$1" | tr -d ' ' | tr '[:upper:]' '[:lower:]')"
    [[ "$canonical" == "$AZURE_REGION" ]] || {
        echo "Région inattendue : $1" >&2
        return 1
    }
}
: "${AZURE_SUBSCRIPTION_ID:?}" "${AZURE_REGION:?}" "${AZURE_RESOURCE_GROUP:?}" "${AZURE_CONTAINER_APP:?}" "${AZURE_ACR_NAME:?}"
[[ "$AZURE_RESOURCE_GROUP" == rg-onmt-ai && "$AZURE_REGION" == francecentral ]]
[[ "$AZURE_CONTAINER_APP" == ca-onmt-ai ]]
[[ "$(az account show --query id -o tsv)" == "$AZURE_SUBSCRIPTION_ID" ]]
[[ "$(az account show --query state -o tsv)" == "Enabled" ]]
group_id="$(az group show -n "$AZURE_RESOURCE_GROUP" --query id -o tsv)"
env_id="$group_id/providers/Microsoft.App/managedEnvironments/cae-onmt-ai"
check_region "$(az resource show --ids "$env_id" --query location -o tsv)"
[[ "$(az resource show --ids "$env_id" --query "properties.workloadProfiles[?workloadProfileType=='Consumption'].name | [0]" -o tsv)" == "Consumption" ]]
pull_id="$(az identity show -g "$AZURE_RESOURCE_GROUP" -n id-onmt-pull --query id -o tsv)"
registry=(az acr show -g "$AZURE_RESOURCE_GROUP" -n "$AZURE_ACR_NAME")
[[ "$("${registry[@]}" --query sku.name -o tsv)" == Basic ]]
check_region "$("${registry[@]}" --query location -o tsv)"
acr="$("${registry[@]}" --query loginServer -o tsv)"
[[ -n "$acr" && -n "$pull_id" ]]
echo "Registre Basic et environnement Consumption vérifiés dans $AZURE_RESOURCE_GROUP."
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    echo "acr=$acr" >> "$GITHUB_OUTPUT"
    echo "env_id=$env_id" >> "$GITHUB_OUTPUT"
    echo "pull_id=$pull_id" >> "$GITHUB_OUTPUT"
fi
