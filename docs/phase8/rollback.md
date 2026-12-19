# Retour à la version validée du 13 décembre 2026

Dernière vérification en lecture le 16 décembre 2026. **Ne déclencher une restauration qu’après accord explicite.** La révision de référence est actuellement saine. La procédure décrit une intervention future et n’a pas été exécutée sur Azure.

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
- **Limite actuelle**. La lecture directe par Azure CLI a échoué avec `AADSTS500014`. L’échange ARM autorisé par le registre a répondu deux fois `503 SERVER_BUSY`. La disponibilité indépendante des manifestes pour un futur téléchargement reste à confirmer. Les contrôles de la révision active et du journal de publication sont concordants. Ne pas conclure à une suppression des images. Ne pas activer le compte administrateur pour contourner cette limite.

## Contrôles sans déploiement

Dans un terminal Azure CLI déjà connecté au bon abonnement, vérifier d’abord son nom et son état. Arrêter si l’abonnement ou la cible diffère de la référence.

```sh
az account show --query '[name,state]' -o tsv
export AZURE_SUBSCRIPTION_ID="$(az account show --query id -o tsv)"
export AZURE_REGION=francecentral AZURE_RESOURCE_GROUP=rg-onmt-ai
export AZURE_CONTAINER_APP=ca-onmt-ai AZURE_ACR_NAME=acrontouriste6fc
bash deployment/preflight.sh
base="https://management.azure.com/subscriptions/$AZURE_SUBSCRIPTION_ID/resourceGroups/rg-onmt-ai/providers/Microsoft.App/containerApps/ca-onmt-ai"
az rest --method get --url "$base?api-version=2025-01-01" \
  --query 'properties.[latestRevisionName,latestReadyRevisionName,configuration.activeRevisionsMode,configuration.ingress.traffic]'
az rest --method get --url "$base/revisions?api-version=2025-01-01" \
  --query 'value[?properties.active].[name,properties.healthState,properties.trafficWeight,properties.template.containers[].image]'
```

## Intervention future sous autorisation

1. En mode Single, préparer une nouvelle révision à partir des deux digests ci-dessus. Conserver l’ancienne révision tant que la cible n’est pas prête. Une nouvelle révision aura son propre nom. Éviter une relance du workflow de publication, qui reconstruirait les images et pourrait déplacer les étiquettes.
2. Utiliser une exécution GitHub Actions dédiée, restreinte à main et à l’environnement approuvé, à préparer en phase 8.5. Le dépôt actuel ne propose pas de bouton de restauration. Relire le script `deployment/revision.py` au SHA de référence et comparer sa configuration à la configuration effective avant tout PUT. Son exécution remplace aussi des paramètres applicatifs et des références aux secrets.
3. Après OIDC et le contrôle préalable, transmettre le registre et l’environnement vérifiés, les deux `sha256:…` respectivement dans `IMAGE_DIGEST` et `OLLAMA_DIGEST`, et un `REVISION_SUFFIX` inédit. Réutiliser les secrets de démo et de lecture en vigueur uniquement via les gestionnaires prévus. Ne rien reconstruire ni publier.
4. Attendre que la nouvelle révision soit la dernière prête, saine et seule à 100 %. Comparer les deux références complètes, la région, le profil, les quotas et l’accès HTTPS. En cas d’écart, arrêter les tentatives et conserver les journaux expurgés pour diagnostic.
5. Exécuter une seule fois le contrôle ci-dessous avec les identifiants de démo déjà injectés dans l’environnement. Relever les codes, la citation, les chiffres et la taille réellement reçue. Vérifier visuellement le PDF si le défaut concerne son contenu. Conserver le lien du run et la nouvelle révision avant de décider de la reprise du CD.

```sh
./.venv/bin/python deployment/smoke.py https://ca-onmt-ai.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io
```

Résultat attendu : santé 200, accueil anonyme 401 puis authentifié 200, citation `formules.md#croissance`, 7 065 ATI à Agadir en juillet 2025 tous marchés avec `performance.qvd` et PDF valide de Marrakech, France, août 2025. La taille de 40 412 octets observée le 16 décembre est indicative.

Le retour applicatif et la correction Git sont deux opérations distinctes. Une éventuelle correction du code doit passer par une branche et une PR, avec CD maîtrisé. Aucun reset de main ni fusion automatique.

