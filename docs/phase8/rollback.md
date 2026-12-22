# Retour à la version validée du 13 décembre 2026

Dernier contrôle de la révision en lecture le 22 décembre 2026. **Ne déclencher une restauration qu’après accord explicite.** La révision de référence est actuellement saine. La procédure décrit une intervention future et n’a pas été exécutée sur Azure.

## Référence à préserver

| Élément | Valeur |
| --- | --- |
| Code | [9481ef1d072b298aa2d0f33d9dd1d2e5b93f6030](https://github.com/sally-hj/onmtIA-touriste/commit/9481ef1d072b298aa2d0f33d9dd1d2e5b93f6030) |
| Exécution | [GitHub Actions 49042449338](https://github.com/sally-hj/onmtIA-touriste/actions/runs/49042449338), dernière livraison réussie |
| Cible | Azure for Students activé, France Central, `rg-onmt-ai`, `cae-onmt-ai-wp`, WorkloadProfiles avec Consumption seul |
| Application | `ca-onmt-ai`, révision `ca-onmt-ai--s9481ef1d-29-1`, Single, HTTPS externe vers 8000 |
| Ressources | 0 à 1 réplique, API 1 vCPU et 2 Gio, Ollama 3 vCPU et 6 Gio sur la boucle locale |
| Registre | `acrontouriste6fc.azurecr.io`, Basic, administrateur désactivé |

**FastAPI**

```text
acrontouriste6fc.azurecr.io/onmt-ia-touriste@sha256:e327e074cdb1f8ea2d2fce005b08371022d71e1c8d1225b50d14c4970b61ba9c
```

**Ollama**

```text
acrontouriste6fc.azurecr.io/onmt-ollama@sha256:05dabfa4ee75030e1651b7d5104902f78f6358303671d154f6743cdbe06daa43
```

Les deux empreintes du journal de publication correspondent aux conteneurs de la révision active. Un contrôle local de `deployment.revision.template()` a reproduit les deux références et les limites avec un suffixe factice, sans requête Azure. Les empreintes identifient les images, le SHA identifie le code. Conserver les deux manifestes, leurs couches et les étiquettes historiques. Exclure cette paire de tout nettoyage ou réétiquetage. Aucune sauvegarde externe ni protection d’immuabilité n’a été créée.

## Conditions à satisfaire avant intervention

- Déclencheurs possibles après une livraison future : nouvelle révision non prête, perte de l’authentification, erreur ou divergence persistante de citation, de KPI ou de PDF. Documenter le SHA fautif, la révision, le trafic et les résultats anonymisés.
- Si la dernière révision prête reste celle de référence et reçoit 100 % du trafic, vérifier les parcours avant d’envisager une intervention. En cas de panne du registre, conserver la réplique saine et éviter tout redémarrage volontaire.
- Faire autoriser la suspension des livraisons concurrentes. Vérifier les exécutions déjà lancées et les protections de `demo-azure`. Préserver les secrets actuels, la fédération OIDC, les limites et les droits. Un changement d’images seul ne rétablit pas des secrets expirés ou une configuration réseau modifiée.
- Vérifier en lecture les deux manifestes par digest depuis un contexte autorisé. Les comptes `onmt-publish` et `onmt-pull` étaient activés le 16 décembre, avec expiration le **11 janvier 2027 à 22 h 37 min 14 s UTC**. Le premier a lecture et écriture de contenu et le second lecture seule, sur les deux dépôts concernés. Programmer le renouvellement avec accord avant échéance. Un démarrage à froid peut nécessiter un nouveau téléchargement.
- **Historique au 16 décembre**. La lecture directe par Azure CLI a échoué avec `AADSTS500014`. L’échange ARM autorisé par le registre a répondu deux fois `503 SERVER_BUSY`. La disponibilité indépendante des manifestes pour un futur téléchargement reste à confirmer. Les contrôles de la révision active et du journal de publication sont concordants. Ne pas conclure à une suppression des images. Ne pas activer le compte administrateur pour contourner cette limite.

## Mise à jour de la phase 8.5

[La paire figée](../../deployment/rollback.json) concorde avec la révision active.
La voie de lecture via le jeton limité à ces deux dépôts a permis de vérifier les
deux manifestes et leurs objets. Voir le [bilan détaillé](integration-8.5.md)
et les [deux pulls Docker réussis par digest](preuves-8.5/rollback-images.txt). Une restauration reste une intervention
distincte. Le workflow de livraison s'arrête si la référence de départ a changé.
Ne pas le relancer pour revenir à une image historique.

## Contrôles sans déploiement

Dans un terminal Azure CLI déjà connecté au bon abonnement, vérifier d’abord son nom et son état. Arrêter si l’abonnement ou la cible diffère de la référence.

```sh
az account show --query '[name,state]' -o tsv
export AZURE_SUBSCRIPTION_ID="$(az account show --query id -o tsv)"
export AZURE_REGION=francecentral AZURE_RESOURCE_GROUP=rg-onmt-ai
export AZURE_CONTAINER_APP=ca-onmt-ai AZURE_ACR_NAME=acrontouriste6fc
bash deployment/preflight.sh
python -m deployment.verify_revision
python -m deployment.verify_revision --refs
base="https://management.azure.com/subscriptions/$AZURE_SUBSCRIPTION_ID/resourceGroups/rg-onmt-ai/providers/Microsoft.App/containerApps/ca-onmt-ai"
az rest --method get --url "$base?api-version=2025-01-01" \
  --query 'properties.[latestRevisionName,latestReadyRevisionName,configuration.activeRevisionsMode,configuration.ingress.traffic]'
az rest --method get --url "$base/revisions?api-version=2025-01-01" \
  --query 'value[?properties.active].[name,properties.healthState,properties.trafficWeight,properties.template.containers[].image]'
```

## Intervention future sous autorisation

1. Documenter la révision défaillante, sa configuration, son trafic et le SHA.
   Geler les autres livraisons et demander une autorisation spécifique portant
   sur cette révision et la paire historique. Vérifier les secrets en vigueur.
   Si le trafic pointe déjà sur la référence saine, ne rien modifier.
2. Dans un contexte de secours GitHub Actions protégé par OIDC et approbation,
   relire la [révision historique](https://learn.microsoft.com/en-us/azure/container-apps/revisions)
   et vérifier qu’elle existe toujours avec les deux références exactes, le profil
   et les limites indiqués plus haut. Refaire les deux pulls par digest avec le
   compte de lecture. Le contrôle d'avant livraison exige que la version historique
   soit encore active et ne s'utilise donc pas tel quel après une bascule.
3. Uniquement si la copie a été autorisée, reprendre le modèle de la révision
   historique via [Azure CLI](https://learn.microsoft.com/en-us/cli/azure/containerapp/revision?view=azure-cli-latest#az-containerapp-revision-copy).
   La commande ci-dessous est prévue pour le contexte de secours, hors du workflow
   normal. Aucun bouton de rollback automatique n’a été activé. Si la révision
   n’existe plus ou si les secrets, le réseau ou les limites divergent, interrompre
   la procédure et faire valider un modèle complet avant toute écriture.

```sh
# Écriture distante réservée à l'intervention approuvée.
suffix="rb9481ef1d-${GITHUB_RUN_ID:?}"
az containerapp revision copy --resource-group rg-onmt-ai --name ca-onmt-ai \
  --from-revision ca-onmt-ai--s9481ef1d-29-1 --revision-suffix "$suffix" --output none
```

4. Attendre que la nouvelle révision soit prête. Vérifier à nouveau le SHA de
   référence, les digests, la santé et 100 % du trafic. L’ancienne image n’expose
   pas les mesures ajoutées en phase 8.4. Contrôler les métriques de plateforme
   et utiliser le smoke historique sans option `--metrics`.

```sh
export REVISION="ca-onmt-ai--$suffix"
export IMAGE_DIGEST="$(jq -r .api deployment/rollback.json)"
export OLLAMA_DIGEST="$(jq -r .ollama deployment/rollback.json)"
python deployment/smoke.py https://ca-onmt-ai.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io
python -m deployment.verify_revision --delivered
```

5. Conserver l’identifiant de l’intervention et les résultats. Si un contrôle
   échoue, maintenir le gel, ne pas répéter la copie en boucle et analyser la
   cause. Garder le verrou GitHub fermé en sortie.
