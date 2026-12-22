# Phase 8.5.1 · Livraison en deux décisions

**Préparation locale du 22 décembre 2026.** La PR [#29](https://github.com/sally-hj/onmtIA-touriste/pull/29) est fusionnée. La [CI de main](https://github.com/sally-hj/onmtIA-touriste/actions/runs/51092505709) et son Quality Gate ont réussi sur `1ba0b7bc09a0652cc5b26976401a9f079aaf3dbd`. Ce commit contient encore le déploiement en mode Single. Ne pas l’utiliser pour une livraison Blue-Green. Le workflow modifié devra être relu, intégré puis qualifié sur son propre SHA.

## Situation vérifiée en lecture seule

| Élément | Observation |
| --- | --- |
| Abonnement | Azure for Students actif, France Central, groupe rg-onmt-ai |
| Application | ca-onmt-ai, une seule révision active et saine, 100 % du trafic sur la dernière révision |
| Blue | `ca-onmt-ai--s9481ef1d-29-1`, images conformes aux [deux digests de référence](../../deployment/rollback.json), 0 à 1 réplique |
| Environnement | cae-onmt-ai-wp, 4 vCPU Consumption utilisés sur 100. Deux révisions à pleine capacité demanderaient 8 vCPU et 16 Gio en tout. |
| ACR | acrontouriste6fc, Basic, administrateur désactivé, 7 721 692 042 octets utilisés pour 10 737 418 240 inclus |
| Jetons | onmt-pull en lecture et onmt-publish en lecture/écriture pour les deux dépôts uniquement, actifs jusqu’au 11 janvier 2027 à 22 h 37 UTC. Vérifier à nouveau avant livraison. |
| Secours | Les images linux/amd64 référencées par Blue ont pu être exportées intégralement depuis le cache Docker local. La lecture des manifestes avec Entra a échoué avec AADSTS500014. Les [lectures antérieures](preuves-8.5/pull.txt) ne garantissent pas un nouveau téléchargement. |

**Budget à autoriser.** Une réplique Green active pendant 30 minutes représente 7 200 vCPU-s et 14 400 Gio-s. Aux [tarifs publics Azure](https://azure.microsoft.com/fr-fr/pricing/details/container-apps/) relevés via l’[API de prix](https://prices.azure.com/api/retail/prices) en USD pour France Central, 7 200 × 0,000024 + 14 400 × 0,000003 = **0,216 USD** de calcul supplémentaire avant franchises. Deux répliques actives sur cette durée donnent 0,432 USD au total. Ce scénario ne constitue pas un plafond. Le temps réel dépend du démarrage, du modèle et de la durée des validations. Ajouter les requêtes, le réseau, un éventuel dépassement du stockage Basic et les minutes Actions au-delà des franchises. Solde étudiant et franchises restantes non établis. Aucun service de supervision permanent supplémentaire prévu.

## Décision 1 · Autoriser uniquement la mise en validation

1. Laisser `AZURE_DEPLOY_ENABLED=false` pendant la revue, la fusion autorisée et la CI. Vérifier le SHA complet de main et obtenir l’accord explicite pour les coûts, la publication ACR et les modifications de l’application. Examiner les règles de protection de l’environnement GitHub demo-azure.
2. Seulement après accord, activer temporairement le verrou et demander le [workflow Qualité](../../.github/workflows/qualite.yml) sur main avec `deploy_sha` égal au SHA approuvé. La qualification complète est rejouée. Aucun résultat de la PR ne remplace cette exécution. Remettre le verrou à false à l’issue de la tentative, même sur échec. Pour interrompre une exécution, l’annuler explicitement. Changer la variable seule peut ne pas interrompre un run déjà parti.
3. Exiger la validation des quotas, de la révision active et le téléchargement intégral des deux images Blue par digest avec le compte de lecture. En cas de refus ACR, interrompre la livraison. Ne pas activer le compte administrateur. Construire, tester puis pousser les images candidates. Vérifier à nouveau les digests avec le compte de lecture.
4. [Le script de livraison](../../deployment/revision.py) demande le mode Multiple et une règle fixe Blue à 100 %. Il relit l’état avant d’envoyer le nouveau modèle de révision. Il réutilise les secrets de l’application et ne les remplace pas. Si la confirmation échoue, inspecter l’état réel et conserver Blue. Ne pas relancer automatiquement une opération partiellement appliquée.
5. Vérifier les deux révisions et leurs digests. Le [contrôle de routage](../../deployment/verify_revision.py) impose Blue à 100 %, Green à 0 % et valide le nom de domaine exact de Green. [Documentation Azure](https://learn.microsoft.com/en-us/azure/container-apps/blue-green-deployment).

## Recette indépendante de Green

- [Smoke HTTPS](../../deployment/smoke.py) sur le domaine de Green uniquement. Santé, refus anonyme, connexion, formule de croissance citée, 7 065 arrivées à Agadir issues de performance.qvd, PDF et protection de /metrics.
- [Recette multilingue](../../deployment/green.py) sur les six langues avec une pause entre les lots. Exiger les citations, 1 261 arrivées à Marrakech en août 2025 pour la France, la comparaison à août 2024, les graphiques et les PDF. Chromium contrôle la courbe sur plusieurs mois et le retour aux deux échanges initiaux après changement d’onglet.
- [Sonde de supervision](../../deployment/observe-green.sh) sur le runner uniquement. Collecte HTTPS à intervalle de 15 s, certificat vérifié, redirections interdites, fichiers d’authentification temporaires en mémoire. Prometheus n’expose aucun port sur l’hôte. Grafana écoute sur la boucle locale avec authentification temporaire. Contrôler le refus anonyme, la présence du tableau et les mesures de disponibilité, de chat et de PDF via sa source Prometheus. La sonde s’arrête après validation ou échec. Les seuls conteneurs de test du runner sont éphémères. Pour une supervision durable, prévoir une identité distincte en lecture seule. Le contrôle ponctuel réutilise le compte de démonstration.
- Relire les poids et les digests. Garder le lien du run, le SHA, les résultats et la révision dans le bilan. Toute anomalie bloque la promotion. En dehors des tests, utiliser les [métriques de plateforme](https://learn.microsoft.com/en-us/azure/container-apps/metrics). Une application sans trafic peut revenir à zéro réplique.

## Décision 2 · Bascule ou retour arrière

Aucune bascule automatique. Demander un second accord sur le nom exact de Green et ses digests après tous les contrôles. Dans **Container Apps → ca-onmt-ai → Gestion des révisions**, conserver les deux révisions actives en mode Multiple. Ne jamais utiliser une règle flottante vers la dernière révision.

| Action autorisée séparément | Blue | Green |
| --- | ---: | ---: |
| Validation ou arrêt avant promotion | 100 % | 0 % |
| Promotion après accord | 0 % | 100 % |
| Retour après accord | 100 % | 0 % |

Après toute modification autorisée, relire les poids, les digests et la santé. Tester l’URL publique avec le smoke HTTPS, puis observer erreurs et latence. Blue précède l’ajout de /metrics. Utiliser le smoke sans `--metrics` sur Blue et consulter Azure Monitor. Conserver les deux révisions et les images. Une nouvelle livraison après promotion exigera une mise à jour contrôlée de la référence de secours.

## Preuves locales de préparation

Le 22 décembre 2026, Ruff et Black ont réussi, ainsi que 251 tests Python (96 % des lignes de app/) et 12 tests web (99,31 % des lignes de chat.js). Les quatre tests de [routage Blue-Green](../../tests/test_blue_green.py) utilisent des états Azure simulés. Ils contrôlent l’ordre des opérations, le refus d’une règle flottante et l’arrêt en cas d’échec. Ces résultats précèdent la CI du nouveau SHA.

La syntaxe Prometheus a été validée par promtool. Un essai Docker local a rejoué un instantané de /metrics obtenu avec FastAPI TestClient, le moteur QVD sans LLM et un PDF de 248 682 octets. Une cible de test HTTPS avec authentification a servi cet instantané à Prometheus. Grafana a refusé la lecture anonyme, chargé le tableau et retrouvé les comptes de chat et de PDF. Un premier réseau Docker interne empêchait l’accès depuis le Mac. Sur un réseau dédié, le contrôle a rejeté un instantané k6 sans PDF avant de réussir avec les deux mesures présentes. Cette vérification ne couvre ni l’URL Azure ni une mise à zéro réelle.
