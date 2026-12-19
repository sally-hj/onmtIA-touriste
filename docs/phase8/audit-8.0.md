# Phase 8.0 — Audit du pipeline ONMT IA Touriste

Contrôles du 16 décembre 2026 sur Mac ARM64, GitHub, SonarQube Cloud et Azure. La branche locale `phase8/audit-protection` part de `origin/main` après actualisation. Aucun changement distant, aucune publication et aucun test de charge.

## État de référence

| Élément | Constat vérifié |
| --- | --- |
| Git | `origin/main` et HEAD de la branche d’audit pointent sur `9481ef1d072b298aa2d0f33d9dd1d2e5b93f6030`, fusion de la PR 19 |
| Arbre local | Branche initiale `phase6-delai-ollama` à `256c72d`, même arbre que le commit de fusion. La branche locale `main` reste à `5040a2e`, 17 commits derrière la référence distante |
| Travaux à conserver | Modifications du README et 18 fichiers non suivis de `docs/soutenance/` présents avant l’audit. Ils restent à enregistrer séparément |
| GitHub Actions | [Dernier workflow main réussi](https://github.com/sally-hj/onmtIA-touriste/actions/runs/49042449338), déclenché par push le 12 décembre à 23 h 51 UTC. Jobs [qualité](https://github.com/sally-hj/onmtIA-touriste/actions/runs/49042449338/job/150851829629) et [déploiement](https://github.com/sally-hj/onmtIA-touriste/actions/runs/49042449338/job/150852666867) réussis |
| SonarQube Cloud | [Projet main](https://sonarcloud.io/dashboard?id=sally-hj_onmtIA-touriste&branch=main), analyse `99388df6-871f-47df-a004-943da40bb80f` du 12 décembre à 23 h 52 UTC sur le même SHA. Verdict **OK**, couverture globale 92,3 %, nouveau code 91,64 % pour un minimum de 80 %, duplication nouvelle 0 % pour un maximum de 3 % |
| Déploiement | [Application HTTPS](https://ca-onmt-ai.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io/), révision active, dernière et prête `ca-onmt-ai--s9481ef1d-29-1`. État Healthy, 100 % du trafic, une réplique au moment de la lecture |

La [fiche de retour arrière](rollback.md) conserve les deux références complètes par digest, les conditions et les limites de restauration. Conserver cette fiche indépendamment de la branche qui serait à corriger.

## Tests rejoués

| Vérification | Résultat | Périmètre |
| --- | --- | --- |
| Pytest, Python 3.12.16 | 87 réussites en 3,57 s, 841/917 instructions, 92 % affichés | `app/`, XML local |
| Node 24.11.1, c8 | 8 réussites sur 8, 323/329 lignes (98,17 %), 91/113 branches (80,53 %) | `app/web/chat.js`, LCOV local |
| HTTPS, santé et accès | `GET /health` 200 et statut ok, accueil 401 sans identifiants puis 200 avec identifiants | Contrôle public puis session de démo |
| Chat documentaire | 200, statut ok, citation `formules.md#croissance` | « Comment calcule-t-on la croissance des ATI ? » |
| Chat chiffré | 200, statut ok, 7 065 arrivées | Agadir, juillet 2025, tous marchés. Somme de `performance.qvd/ati`, source et marché contrôlés |
| PDF touristique | 200, 40 412 octets | Marrakech, France, août 2025. Type MIME, pièce jointe et délimiteurs PDF contrôlés |

Le test existant `deployment/smoke.py` a exécuté deux POST de chat et un POST de rapport. Une lecture de santé complémentaire a également réussi. La santé confirme que FastAPI répond. Le test documentaire vérifie la présence de la citation, sans noter la qualité de la rédaction. Le contrôle PDF ne relit pas visuellement les pages.

Le parcours documentaire encode la question avec EmbeddingGemma, recherche les sections dans Chroma et vérifie la rédaction de Qwen servi par Ollama. Le parcours chiffré filtre les QVD synthétiques et calcule en Python. Le navigateur reçoit les preuves avec les valeurs. Le serveur recalcule la sélection pour le PDF.

Les rapports locaux ignorés par Git sont `artifacts/phase8-0/pytest.txt`, `artifacts/phase8-0/coverage.xml`, `artifacts/phase8-0/web.txt`, `coverage/lcov.info` et `artifacts/phase8-0/smoke.txt`. Node a été téléchargé temporairement et vérifié par SHA-256. Les dépendances web étaient déjà installées. Aucun nouveau scan Sonar, run RAGAS/MLflow, essai k6/JMeter, build Docker ou exercice de bascule. Les métriques Sonar proviennent du dernier scan enregistré.

## Ce qui peut déployer

| Événement | Comportement des fichiers audités |
| --- | --- |
| Push sur la branche d’audit sans PR | Aucun des deux workflows ne démarre |
| Ouverture ou mise à jour d’une PR | `qualite.yml` exécute les tests et analyse Sonar si configuré. Job de déploiement exclu |
| Lancement manuel | La condition de déploiement exige un événement push. Le workflow de validation amd64 teste uniquement en local sur le runner |
| Push sur `phase6-ollama-interne` | `validation-amd64.yml` construit et teste sur le runner, sans publication |
| Push sur `main`, y compris fusion documentaire | `qualite.yml` peut déployer après succès de `qualite`, car `AZURE_DEPLOY_ENABLED=true`. Aucun filtre de chemins |

**Risque prioritaire.** GitHub indique `protected=false` pour main et la consultation des règles applicables n’a renvoyé aucune règle. L’environnement `demo-azure` limite les déploiements à main. Aucune approbation humaine obligatoire n’est visible. La concurrence `onmt-demo-azure` sérialise les déploiements sans supprimer ce risque. Une relance d’un ancien workflow issu d’un push main peut également republier des images.

Avant toute fusion, obtenir l’accord pour suspendre le CD via la variable du dépôt, confirmer sa valeur et contrôler les jobs déjà en attente ou en cours. Une suspension ne stoppe pas un job déjà engagé. Réserver la réactivation à une livraison expressément approuvée. Aucun de ces réglages n’a été modifié.

Autres points à traiter dans les phases autorisées ultérieurement :

- Une configuration Sonar absente produit actuellement un avis et permet au job qualité de réussir. Exiger une analyse réellement réussie avant toute livraison. Conserver le périmètre de `sonar-project.properties` et les seuils.
- Le workflow auxiliaire `validation-amd64.yml` contient un argument `+` isolé dans `docker image inspect`. Risque d’échec sur une référence invalide. Constat statique à vérifier hors production. Le job de déploiement appelle directement `deployment/test-local.sh --amd64`.
- Les tests HTTPS interviennent après activation en mode Single. Une erreur fonctionnelle peut donc laisser une révision défaillante en service. Aucun retour automatique n’est défini.
- Les jetons ACR expirent et la relecture indépendante des manifestes reste à confirmer. Voir [les conditions de restauration](rollback.md).

## Reproduire les contrôles

Depuis la racine du dépôt avec Python 3.12, les dépendances de développement et Node 24 disponibles, exécuter les commandes suivantes. `npm ci` est nécessaire sur un clone neuf.

```sh
git status -sb
git rev-parse HEAD origin/main main
git rev-list --count main..origin/main
mkdir -p artifacts/phase8-0
COVERAGE_FILE=artifacts/phase8-0/.coverage ./.venv/bin/python -m pytest -q --cov --cov-report=term-missing --cov-report=xml:artifacts/phase8-0/coverage.xml
npm run test:coverage
gh run list --branch main --workflow qualite.yml --limit 4
gh variable get AZURE_DEPLOY_ENABLED
gh api repos/sally-hj/onmtIA-touriste/branches/main --jq '.protected'
gh api repos/sally-hj/onmtIA-touriste/environments/demo-azure --jq '.protection_rules[].type'
gh api repos/sally-hj/onmtIA-touriste/environments/demo-azure/deployment-branch-policies --jq '.branch_policies[].name'
curl -fsS 'https://sonarcloud.io/api/qualitygates/project_status?analysisId=99388df6-871f-47df-a004-943da40bb80f'
```

## État des technologies et plan soumis à validation

Chaque ligne nécessite une autorisation distincte avant exécution. Les contrôles ci-dessous sont des objectifs.

| Phase | Existant | Travail proposé et critère de sortie |
| --- | --- | --- |
| 8.1 · CI | Pytest, c8, XML, LCOV et Sonar | Ajouter Ruff et Black aux dépendances de développement, centraliser dans `pyproject.toml`, harmoniser les règles et vérifier localement puis en PR. Aucun accès CD depuis la PR |
| 8.2 · Évaluation continue | `evaluation/runner.py`, 4 cas de réglage, 21 cas évalués, RAGAS et MLflow locaux | Versionner la référence choisie, comparer les mêmes questions et modèles, définir les limites de régression avant mesure. Distinguer simulations et Ollama réel, conserver les runs avec SHA et exports, prévoir une campagne complète manuelle. Les modèles préentraînés restent inchangés |
| 8.3 · Performance | k6 et simulateur, seuils existants | Ajouter un JMX, essais unitaires et progressifs sur instance éphémère, quota réel limité, assertions santé et chat, JTL et HTML. Bloquer la livraison si les contrôles obligatoires échouent |
| 8.4 · Supervision | Santé, sondes et journaux de déploiement | Inventorier Azure Monitor, étudier Prometheus et Grafana localement. Mesurer disponibilité, trafic, erreurs, latences HTTP et Ollama, CPU et mémoire sans conversations. Soumettre coûts et droits avant intégration distante |
| 8.5 · Intégration | CI puis CD existant avec OIDC, deux images testées et déploiement par digest | Chaîner les jobs CI, évaluation, performance et CD. Isoler la supervision, exiger l’autorisation de livraison, vérifier les digests et préparer une restauration contrôlée après échec |
| 8.6 · Soutenance | Dossier local de phase 7 | Actualiser rapport, README et preuves avec les seules mesures observées, leurs dates, versions et limites |

