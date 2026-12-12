#!/usr/bin/env bash
# Contrôle en lecture des ressources déjà approuvées.
set -euo pipefail
: "${AZURE_SUBSCRIPTION_ID:?}" "${AZURE_REGION:?}" "${AZURE_RESOURCE_GROUP:?}" "${AZURE_CONTAINER_APP:?}" "${AZURE_ACR_NAME:?}"

[[ "$(az account show --query id -o tsv)" == "$AZURE_SUBSCRIPTION_ID" ]]
[[ "$(az account show --query state -o tsv)" == "Enabled" ]]
acr="$(az acr show --name "$AZURE_ACR_NAME" --query loginServer -o tsv)"
[[ -n "$acr" ]]
location="$(az containerapp show -g "$AZURE_RESOURCE_GROUP" -n "$AZURE_CONTAINER_APP" --query location -o tsv)"
[[ "${location// /}" == "$AZURE_REGION" ]]
query_app() {
  az containerapp show -g "$AZURE_RESOURCE_GROUP" -n "$AZURE_CONTAINER_APP" --query "$1" -o tsv
}
[[ "$(query_app properties.configuration.ingress.external)" == "true" ]]
[[ "$(query_app properties.configuration.ingress.targetPort)" == "8000" ]]
[[ "$(query_app properties.configuration.ingress.allowInsecure)" != "true" ]]
[[ "$(query_app properties.configuration.activeRevisionsMode)" == "Single" ]]
profile="$(query_app properties.workloadProfileName)"
[[ -z "$profile" || "$profile" == "Consumption" ]]
env_id="$(query_app properties.environmentId)"
[[ -n "$env_id" ]] || env_id="$(query_app properties.managedEnvironmentId)"
[[ -n "$env_id" ]]
env_location="$(az resource show --ids "$env_id" --query location -o tsv)"
[[ "${env_location// /}" == "$AZURE_REGION" ]]
[[ "$(az resource show --ids "$env_id" --query "properties.workloadProfiles[?workloadProfileType=='Consumption'].name | [0]" -o tsv)" == "Consumption" ]]
acr_location="$(az acr show --name "$AZURE_ACR_NAME" --query location -o tsv)"
echo "Région app/environnement: $AZURE_REGION. Registre approuvé: $acr ($acr_location)."
[[ -n "$(query_app "properties.configuration.registries[?server=='$acr'].identity | [0]")" ]]
names="$(az containerapp secret list -g "$AZURE_RESOURCE_GROUP" -n "$AZURE_CONTAINER_APP" --query '[].name' -o tsv)"
for name in demo-user demo-password; do
  grep -Fxq "$name" <<< "$names"
done
echo "Registre associé à une identité et références de secrets présentes."
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
  echo "acr=$acr" >> "$GITHUB_OUTPUT"
fi
