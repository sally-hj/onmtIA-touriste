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
env_id="$group_id/providers/Microsoft.App/managedEnvironments/cae-onmt-ai-wp"
environment="$(az rest --method get --url "https://management.azure.com${env_id}?api-version=2026-07-01" \
    --query '[properties.environmentMode,properties.provisioningState,location,length(properties.workloadProfiles),properties.workloadProfiles[0].workloadProfileType,properties.workloadProfiles[0].name]' -o tsv)"
IFS=$'\t' read -r mode state region count profile_type profile_name <<< "${environment//$'\n'/$'\t'}"
if [[ "$mode" != WorkloadProfiles ]]; then
    echo "Mode Azure reçu : $mode. Les deux conteneurs ONMT nécessitent WorkloadProfiles." >&2
    exit 1
fi
[[ "$state" == Succeeded ]]
check_region "$region"
[[ "$count" == 1 && "$profile_type" == Consumption && "$profile_name" == Consumption ]]
registry=(az acr show -g "$AZURE_RESOURCE_GROUP" -n "$AZURE_ACR_NAME")
[[ "$("${registry[@]}" --query sku.name -o tsv)" == Basic ]]
check_region "$("${registry[@]}" --query location -o tsv)"
acr="$("${registry[@]}" --query loginServer -o tsv)"
[[ "$acr" == "acrontouriste6fc.azurecr.io" ]]
echo "Registre Basic et environnement ${env_id##*/} vérifiés dans $AZURE_RESOURCE_GROUP ($mode, Consumption seul)."
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    echo "acr=$acr" >> "$GITHUB_OUTPUT"
    echo "env_id=$env_id" >> "$GITHUB_OUTPUT"
fi

# Deux révisions simultanées de 4 vCPU au maximum.
az rest --method get --url "https://management.azure.com${env_id}/usages?api-version=2025-01-01" |
    jq -e '[.value[] | select(.name.value == "ManagedEnvironmentConsumptionCores")] |
           length == 1 and (.[0].limit - .[0].currentValue >= 8)'
