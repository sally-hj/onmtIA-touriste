# Phase 8.5 — Qualification et décision de livraison

**Bilan local du 22 décembre 2026 avant publication de la branche.** Livraison
en attente. Les résultats locaux précèdent les validations Actions du candidat. La variable GitHub
`AZURE_DEPLOY_ENABLED` a été lue à `false`. La [PR 28](https://github.com/sally-hj/onmtIA-touriste/pull/28)
a été fusionnée et la [CI de main](https://github.com/sally-hj/onmtIA-touriste/actions/runs/50888263639)
a réussi sur `cfd9a03dd1aa0e4e342d0c44a0443d557cb72e72`.

Ce SHA identifie la base. La [première campagne](preuves-8.5/avant-comparaison.json)
a précédé une correction du repli dans `app/rag.py`. Le dernier lot du 22 décembre
signale honnêtement `sources_modifiees=true` et conserve les empreintes locales
vérifiées. Les QVD, les modèles, le corpus et le protocole sont inchangés.
La future livraison exige sa propre
qualification après fusion sur le SHA définitif de main. Les résultats locaux
ci-dessous ne peuvent pas autoriser ce futur commit.

## Pipeline préparé

```text
PR ou push main → Ruff → Black → Pytest + XML → JavaScript + LCOV → Sonar + Quality Gate
Qualification manuelle ou demande de livraison → même CI
  ├─ CT rapide → Ollama réel → RAGAS k=3 et k=5 → deux runs MLflow
  ├─ JMeter → validation, charge, stress, Ollama
  └─ Recette → Prometheus, Grafana, alertes, langues, PDF, k6 simulé et réel
          ↓
  Vérification commune des artefacts, SHA et identifiants MLflow
          ├─ SHA de livraison vide → images amd64 et smoke local → fin
          └─ Livraison explicitement autorisée sur main → OIDC, précontrôles,
             pull de secours, build, taille et smoke amd64, push par SHA,
             relecture et pull par digest, révision, smoke HTTPS et contrôle Azure
```

- [Qualité](../../.github/workflows/qualite.yml) appelle les workflows
  [CT](../../.github/workflows/ct.yml), [JMeter](../../.github/workflows/jmeter.yml)
  et [recette](../../.github/workflows/recette.yml) depuis la même révision.
  Les PR gardent leurs contrôles rapides. Les campagnes individuelles restent disponibles.
- [Le contrôle des preuves](../../deployment/evidence.py) exige les deux couvertures,
  les artefacts CT, les quatre profils JMeter et la recette non vides du même
  `run_id` et du même `head_sha`. Les deux runs MLflow terminés doivent appartenir au
  lot et au SHA attendus. Toute erreur technique, source modifiée, paire incomplète,
  perte de notes admissibles, régression des huit cas numériques ou des cinq abstentions
  bloque la qualification. Les scores bruts sur de petits échantillons et les replis
  restent visibles et nécessitent une lecture humaine. Les seuils précédents sont conservés.
- [Le test des images](../../deployment/test-local.sh) centralise la limite existante
  de 8 000 000 000 octets et le contrôle Linux amd64. Il remplace la commande
  `docker image inspect` contenant un argument parasite `+`. La livraison teste
  sur son runner les images mêmes qu’elle publiera. Un build de qualification
  antérieur ne suffit pas. Le Dockerfile réutilise des plages de dépendances,
  deux builds du même SHA peuvent donc avoir des digests différents.
- [Le verrou](../../deployment/authorize.sh) exige la première tentative d’une
  demande manuelle, le dépôt attendu, main, `true` exact et la concordance de la
  saisie, du checkout, du SHA Actions et de la tête distante. Le job est sérialisé
  sur `demo-azure`. L’environnement est restreint à main, sans relecteur obligatoire
  observé. La confirmation humaine reste nécessaire. Une modification de variable
  en cours d’exécution ne garantit pas l’annulation d’un run déjà lancé.

## Résultats locaux

[Commandes](../../README.md#phase-85--qualification-avant-livraison) · [Contrôles](preuves-8.5/controles.txt) · Mac arm64, Python 3.12.16.
Ruff, Black, syntaxe Bash et Actionlint 1.7.9 réussis. Pytest **247 réussis**
dont 23 contrôles d’intégration et 10 nouveaux cas de repli documentaire, couverture de `app/` **96 %**. Tests web **12 réussis**,
lignes de `chat.js` **99,31 %**. Les rapports locaux sont dans
`artifacts/phase8-5/`, `coverage.xml` et `coverage/lcov.info`.
Le verdict Sonar du futur SHA reste à vérifier.

### RAGAS et MLflow

[Comparaison](preuves-8.5/comparaison.json) · [Provenance](preuves-8.5/provenance.json) ·
[Par question k=3](preuves-8.5/mesures-3.json) · [k=5](preuves-8.5/mesures-5.json) ·
[Historique](evaluation-8.2.md).

| Campagne | k | Fidélité | Pertinence | Précision des contextes | Citations | KPI | Abstentions | p95 chat |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Phase 4 | 3 | 1,000 | 0,716 | 0,979 | 3/8 | 8/8 | 5/5 | 3,00 s |
| Phase 4 | 5 | 0,667 | 0,706 | 0,962 | 3/8 | 8/8 | 5/5 | 2,93 s |
| 8.2 Mac | 3 | 1,000 | 0,537 | 0,979 | 4/8 | 8/8 | 5/5 | 2,14 s |
| 8.2 Mac | 5 | 1,000 | 0,537 | 0,962 | 4/8 | 8/8 | 5/5 | 2,16 s |
| 8.5 Mac | 3 | 1,000 | 0,537 | 0,979 | 4/8 | 8/8 | 5/5 | 2,38 s |
| 8.5 Mac | 5 | 1,000 | 0,537 | 0,962 | 4/8 | 8/8 | 5/5 | 2,11 s |

Le lot `f8e64784140f` conserve quatre cas de réglage séparés et 21 cas par
configuration. RAGAS 0.4.4, Qwen 2.5 3B pour le chat et le juge local, EmbeddingGemma
300M, MLflow 3.18.0. Les empreintes des modèles du Mac, des données et des annotations
correspondent à celles de la 8.2. Le délai maximal du juge est passé de 45 à 180 s.
Les p95 mesurent le moteur hors HTTP, indexation et juge. La phase 4 utilisait
un seuil cosinus de 0,70 et une version différente du chat. La 8.5 conserve 0,60.

Aucune erreur technique. La précision couvre huit classements. Fidélité et
pertinence portent sur **quatre réponses servies** contre trois en phase 4.
DOC-06 obtient zéro en pertinence. Les refus DOC-03, 04, 07 et 08 limitent la
couverture à 50 %. Les quatre réponses servies passent par le repli, comme
KPI-04 et INT-01. La fidélité parfaite de ce sous-ensemble ne suffit donc pas
à établir une amélioration générale. k=3 garde une meilleure précision sur ce lot.

| k | Run MLflow vérifié dans SQLite | Temps RAGAS cumulé |
|---|---|---:|
| 3 | `4b77e7113a3b4e93ae8bdcf5fe5838c5` | 70,39 s |
| 5 | `d3d7d59003664b6693b6b380d88b75a1` | 100,21 s |

Expérience historique conservée dans `ONMT IA Touriste - CT 8.2`. Les exports
complets sont dans `artifacts/ct/f8e64784140f/`, la base dans `mlflow.db` et
les artefacts dans `mlruns/`. Il s’agit d’évaluation de modèles préentraînés.

### Parcours et replis

[Le smoke protégé](preuves-8.5/smoke-mac.txt) valide HTTP 401 puis 200,
`formules.md#croissance`, 7 065 ATI à Agadir en juillet 2025 tous marchés
(`performance.qvd`, somme de `ati`), le PDF et l’accès protégé aux mesures.
[La recette en six langues](preuves-8.5/parcours.txt) rejoue les questions
réelles avec FastAPI TestClient et Ollama. Français, anglais, espagnol, arabe,
darija et turc ont chacun une réponse DMS citée, 1 261 arrivées à Marrakech
depuis la France en août 2025, trois séries de comparaison et un PDF valide
à la signature et à la fin de fichier. La comparaison utilise août 2024
(1 996 ATI, écart de −735). Aucun nouvel examen visuel des six PDF.

Les [huit replis de 8.4](preuves-8.4/redaction.txt) concernent deux questions
répétées quatre fois. [Nouvel essai JMeter](preuves-8.5/redaction-jmeter.txt)
avec le même constat. Le diagnostic rejoue une fois chaque question, sans
journaliser le brouillon ni modifier les instructions du modèle.

| Essai | DMS | Intermodules |
|---|---|---|
| [Docker CPU 8.4](preuves-8.5/replis-cpu.jsonl) | 17,24 s, citations valides et texte vide | 23,33 s, liste des indicateurs et copie des phrases non conformes |
| [Ollama du Mac](preuves-8.5/replis-mac.jsonl) | 1,81 s, citations valides et texte non extractif | 1,54 s, liste des indicateurs non conforme |

Les quatre générations se terminent par `stop`. Les validateurs restituent
les extraits cités et les lignes calculées en Python. Le temps CPU explique
une partie du délai, aucun timeout n’est observé sur ces rejeux. Les identifiants
des modèles Docker et natifs diffèrent. Leur environnement et la charge de fond
diffèrent aussi. Les journaux historiques ne permettent pas d’attribuer avec
certitude chaque repli à un défaut précis. Pas de régression fonctionnelle
mise en évidence sur ces cas. La rédaction exacte reste une limite de Qwen.

### Docker et correction documentaire

Les [deux images finales](preuves-8.5/images.txt) sont Linux amd64, UID 10001.
Taille rapportée après extraction locale, 965 546 319 octets pour FastAPI
et 5 100 566 188 pour Ollama, soit 6 066 112 507 octets sous la limite du projet.
Les identifiants locaux peuvent différer des futurs digests ACR.
Le [journal condensé](preuves-8.5/docker.txt) conserve les premiers échecs.
Le binaire Go d’Ollama amd64 s’arrête sous émulation Apple Silicon
(`lfstack.push invalid packing`, sortie 2). Le test des deux images sur Linux
amd64 reste obligatoire dans Actions. Aucune validation Azure du candidat.

En mode mixte, FastAPI amd64 a démarré avec Ollama natif dans Docker.
Le premier smoke a bien bloqué sur la croissance des ATI. [Qwen sur CPU](preuves-8.5/croissance-cpu.jsonl)
a renvoyé un texte vide avec trois références retenues dont la formule classée
première (distance 0,266). [Sur le Mac](preuves-8.5/croissance-mac.jsonl),
la première génération a atteint 400 jetons, la seconde a cité la formule.
Le correctif étend le repli extractif existant aux questions explicites de méthode
sur la croissance. Le fragment doit être retenu, cité et identique au corpus local
avec la formule présente. Aucun changement de seuil ni de référence attendue.
Les citations invalides et les demandes composées restent refusées par ce repli.

Après redémarrage du Mac, un premier essai local a échoué sur une couche Docker
introuvable. La reprise a permis de tester l’API corrigée, les 14 fragments,
la connexion, la croissance, les 7 065 arrivées, le PDF de 248 682 octets et
les métriques protégées. Le résultat vaut pour ce montage mixte uniquement.
Pour le rejouer avec des tags de test distincts, utiliser

```sh
export ONMT_API_IMAGE=onmt-ia-touriste:integration-cfd9a03
export ONMT_OLLAMA_IMAGE=onmt-ollama:integration-cfd9a03
bash deployment/test-local.sh
# Sur Linux amd64
bash deployment/test-local.sh --amd64
```

### Performances et supervision

| JMeter 5.6.3 local | VU | Requêtes | Moyenne | p95 | Échecs |
|---|---:|---:|---:|---:|---:|
| [Validation simulée](preuves-8.5/validation.jtl) | 1 | 4 | 101 ms | 312 ms | 0 |
| [Charge simulée](preuves-8.5/charge.jtl) | 3 | 60 | 144 ms | 598 ms | 0 |
| [Stress simulé](preuves-8.5/stress.jtl) | 6 | 96 | 184 ms | 684 ms | 0 |
| [Ollama du Mac](preuves-8.5/ollama.jtl) | 1 | 16 | 910 ms | 1 873 ms | 0 |

Les p95 JMeter regroupent santé, DMS, intermodules et PDF. k6 2.4.0 mesure
séparément santé et chat. Les [201 requêtes simulées](preuves-8.5/k6-simule.txt)
et les [15 réelles](preuves-8.5/k6-reel.txt) ont respecté les budgets et les
seuils, sans erreur HTTP ou métier. À chaud, le p95 atteint 1,58 s pour les KPI
(3 appels) et 1,83 s pour le RAG (2 appels). Les petits volumes et les activités
concomitantes sur le Mac limitent toute extrapolation. Aucun test de charge distant.

La configuration Prometheus et les cinq règles ont passé `promtool`, y compris
les tests sur séries isolées. Le flux réel après k6 est valide. Les panneaux
et la source Grafana locaux correspondent à la configuration versionnée.
Les incidents contrôlés et captures de la phase 8.4 restent [documentés ici](monitoring-8.4.md).

## Azure existant et conservation du retour arrière

Le contrôle du 21 décembre porte sur **la livraison de décembre**
[9481ef1d](https://github.com/sally-hj/onmtIA-touriste/actions/runs/49042449338).
L’abonnement Azure for Students est actif. Le précontrôle confirme France Central,
`rg-onmt-ai`, l’environnement `cae-onmt-ai-wp` en WorkloadProfiles avec Consumption
seul et le registre Basic. Le mode Single dirige 100 % du trafic vers
`ca-onmt-ai--s9481ef1d-29-1`, dernière révision prête et saine, min 0, max 1.
Avant le GET, l’état d’exécution était `ScaledToZero`.
[GET /health](https://ca-onmt-ai.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io/health)
a renvoyé HTTP 200 et `{"status":"ok"}` en 68,92 s sur un seul appel à froid.
Cette durée ne mesure pas le chat.

Les [deux digests de référence](../../deployment/rollback.json) correspondent
aux images de la révision active et aux [manifestes ACR](preuves-8.5/pull.txt).
Les comptes `onmt-publish` et `onmt-pull` sont actifs et expirent le **11 janvier
2027 à 22:37:14 UTC**. Le premier a lecture et écriture de contenu, le second
lecture seule, uniquement sur les deux dépôts ONMT. La configuration et les
noms de secrets GitHub ont été vérifiés. Leur valeur et l’écriture réelle du
compte de publication restent à tester dans le job autorisé.

Le chemin Entra direct a échoué avec `AADSTS500014`, et l’échange ARM avec
trois HTTP 503. Aucun élargissement des droits. Le compte de lecture utilisé par
la Container App a obtenu les deux index et les deux manifestes Linux amd64
avec vérification SHA-256. Les contrôles HEAD et lectures partielles ont réussi
sur les 12 objets API et les 6 objets Ollama, configurations comprises.
Les [deux pulls complets par digest](preuves-8.5/rollback-images.txt) ont
ensuite réussi, le second après reprise le 22 décembre. À 10:07 UTC, Docker
a confirmé Linux amd64 et les deux digests de la révision, toujours saine
à 100 % du trafic. Le SHA de main et le verrou à `false` ont été revérifiés.
Les images sont récupérables. Aucune restauration réelle n’a été exécutée.
Le [contrôle CD](../../deployment/check-rollback.sh) exige un pull Docker des
deux références avec les secrets du runner avant publication, puis des deux
candidates avant mise à jour. La paire de référence est volontairement figée.
Si la révision de départ change, suspendre la livraison et réexaminer le plan.

### Procédure de livraison sous autorisation séparée

1. Après accord sur les opérations Git, fusionner sur main en laissant le
   verrou à `false`. Relever le SHA complet de main, puis lancer **Qualité
   Python et SonarQube Cloud** avec `qualifier=true`, `deploy_sha` vide. Examiner
   tous les jobs et artefacts du même run, les replis, le Quality Gate et le test
   Linux amd64. En cas de divergence, corriger puis repartir d’un nouveau SHA.
2. Demander l’accord explicite sur le SHA, le créneau, le budget et le maintien
   du retour arrière. Vérifier les dates ACR et les restrictions de
   `demo-azure`. Une revue indépendante est recommandée. Aucun droit
   supplémentaire n’est accordé par les fichiers de cette phase.
3. Seulement après ces accords, autoriser temporairement la variable de dépôt
   à la valeur exacte `true`. Lancer une **nouvelle** exécution manuelle du même
   workflow sur main, `qualifier=false`, en collant le SHA de 40 caractères dans
   `deploy_sha`. Toutes les campagnes sont rejouées. Une PR, un push ou la
   relance d’une ancienne tentative ne peuvent pas publier les images.
4. Avant le PUT, le workflow vérifie les ressources par OIDC, les références
   de secours, les images testées et les digests retournés par le registre.
   Il conserve la limite de 1 vCPU / 2 Gio pour FastAPI et 3 vCPU / 6 Gio
   pour Ollama. Chaque nouvelle référence prend la forme `dépôt@sha256:…`.
5. Une fois la révision prête, le [smoke](../../deployment/smoke.py) contrôle
   l’origine HTTPS autorisée sans suivre les redirections, la santé, le 401,
   la connexion, la citation, le KPI, le PDF et les compteurs protégés.
   [La vérification Azure](../../deployment/verify_revision.py) compare les deux
   digests, la révision prête et active, le trafic, la santé, HTTPS et les limites.
   Conserver le résumé du run, sa révision et les digests.
6. Remettre le verrou à `false` après succès ou échec et vérifier sa valeur.
   Contrôler les répliques, erreurs et latences pendant la séance. Si un défaut
   apparaît après le basculement, une exécution en échec ne restaure pas la
   version précédente. Suivre le [plan de retour arrière](rollback.md)
   avec une autorisation distincte.

## Supervision distante proposée, non activée

**Pour la soutenance**, utiliser les [métriques de plateforme Container Apps](https://learn.microsoft.com/en-us/azure/container-apps/metrics)
dans Azure Monitor, dont `Replicas` et les requêtes. Conserver Prometheus et Grafana
sur le poste et ne collecter les métriques applicatives distantes qu’en séance,
après livraison du nouveau code. La version actuellement déployée précède
l’instrumentation de la phase 8.4. Aucun tableau local existant ne surveille Azure.

- Prévoir une tâche de collecte distincte `onmt-azure`, arrêtée par défaut,
  HTTPS strict sur le nom approuvé, sans redirection. Utiliser un accès
  dédié en lecture seule aux métriques, avec mot de passe monté en fichier
  temporaire hors dépôt. Cette séparation reste à mettre en place avant
  collecte régulière. La garde actuelle utilise le même compte que la démo.
  Limiter l’accès réseau si possible. Ne jamais publier le Grafana anonyme
  de la phase 8.4, désactiver l’anonymat pour tout partage et imposer une
  identité et des droits de consultation. Séparer les sources et les tableaux.
- Une requête HTTP périodique peut réveiller l’API et empêcher son retour à zéro.
  Préférer une fenêtre manuelle après ouverture de la démo, puis arrêter
  la collecte. En dehors de cette fenêtre, suivre les métriques de plateforme.
  Une réplique à zéro sans demande est normale. N’alerter sur l’absence de
  collecte que pendant une fenêtre active, avec une grâce de démarrage
  supérieure au froid observé. Signaler immédiatement une révision en échec.
- Cette solution n’ajoute aucune ressource cloud permanente. Estimation
  **0 € de nouvelle infrastructure** hors machine locale, requêtes, sortie réseau
  et activité additionnelle de l’application existante. À titre d’ordre de grandeur,
  dix heures actives à 4 vCPU et 8 Gio représentent 144 000 vCPU-s et
  288 000 Gio-s. Ces valeurs tiennent dans les franchises mensuelles
  de 180 000 et 360 000 seulement si elles restent disponibles au niveau
  de l’abonnement. [Tarification Consumption](https://azure.microsoft.com/fr-fr/pricing/details/container-apps/).
- **Option managée à chiffrer avant accord** — espace Azure Monitor, collecteur
  privé avec identité managée et [remote write](https://learn.microsoft.com/en-us/azure/azure-monitor/metrics/prometheus-remote-write),
  autorisations minimales, Grafana Standard avec Entra et règles d’alerte.
  L’allocation actuelle de la réplique est déjà utilisée, ne pas ajouter de
  conteneur sans réévaluer la capacité. Aux [tarifs publics France Central](preuves-8.5/tarifs.json)
  relevés le 21 décembre via l’[API Microsoft](https://prices.azure.com/api/retail/prices),
  une hypothèse d’une unité Standard pendant 730 h et d’un utilisateur donne
  730 × 0,039 € + 5,4692 € ≈ **33,94 €/mois pour Grafana seul**. Requêtes
  Prometheus à 0,0009 €/10 millions d’échantillons interrogés. Ajouter ingestion,
  collecte, réseau et alertes selon volumes. Ce sous-total ne constitue pas
  un devis. Confirmer la taille, le nombre d’unités et les tarifs dans
  [Grafana](https://azure.microsoft.com/fr-fr/pricing/details/managed-grafana/)
  et [Azure Monitor](https://azure.microsoft.com/fr-fr/pricing/details/monitor/).
