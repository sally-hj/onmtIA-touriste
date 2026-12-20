# Évaluation continue du RAG · 20 décembre 2026

**Retenir top_k = 3 pour ce lot.** Les deux configurations donnent les mêmes
réponses documentaires, avec 4 réponses citées sur 8. Le juge évalue les
contextes plus favorablement à 3 et prend environ 26 s de moins au total.
Cet essai unique ne permet pas de généraliser l’écart de temps.

## Mesures réelles sur le Mac

| Indicateur | Phase 4 · k=3 | Phase 4 · k=5 | 8.2 · k=3 | 8.2 · k=5 |
|---|---:|---:|---:|---:|
| Faithfulness · fidélité | 1,000 | 0,667 | 1,000 | 1,000 |
| Answer Relevancy · pertinence | 0,716 | 0,706 | 0,537 | 0,537 |
| Réponses évaluées pour ces deux scores | 3 | 3 | 4 | 4 |
| Context Precision · précision sur 8 classements | 0,979 | 0,962 | 0,979 | 0,962 |
| Réponses documentaires avec citation attendue | 3/8 | 3/8 | 4/8 | 4/8 |
| Cas chiffrés exacts, unités, filtres et sources conformes | 8/8 | 8/8 | 8/8 | 8/8 |
| Abstentions attendues | 5/5 | 5/5 | 5/5 | 5/5 |
| Erreurs techniques | 0 | 0 | 0 | 0 |
| Rédactions de secours sur 21 cas | 7 | 7 | 6 | 6 |
| Médiane du chat en secondes | 1,37 | 1,25 | 1,00 | 1,01 |
| p95 du chat en secondes | 3,00 | 2,93 | 2,14 | 2,16 |
| Temps cumulé des métriques RAGAS en secondes | 63,98 | 90,94 | 69,53 | 95,69 |

[Comparaison 8.2](preuves-8.2/comparaison.json) · [Phase 4](preuves-8.2/phase4.json) ·
[Questions et réponses k=3](preuves-8.2/cas-k3.json) · [k=5](preuves-8.2/cas-k5.json).
Seuls les chemins du dépôt sont rendus relatifs dans ces deux copies.

### Comment lire les résultats

- **Couverture de 50 %.** Pour les deux valeurs de k, un fragment attendu
  passe le seuil dans 8 cas sur 8. DOC-03, 04, 07 et 08 restent sans réponse
  malgré cette preuve. Il faut examiner la génération et la validation des
  citations avant d’élargir la recherche. Les quatre réponses servies
  reprennent les extraits cités via le repli de sécurité. La fidélité de 1,000
  porte donc sur ces seuls textes affichés.
- **Pertinence.** DOC-06 est désormais admissible et obtient une note de zéro.
  Sur les seuls DOC-01, 02 et 05 déjà notés en phase 4, la moyenne actuelle est
  de 0,716 pour les deux configurations. La baisse globale dépend donc du
  changement d’échantillon. Une note manquante reste absente des moyennes.
- **Abstentions.** Deux refus documentaires justifiés, deux demandes de
  précision et un cas sans données sont correctement traités. Les quatre
  refus sur des questions documentées sont comptés séparément.
- **Latence.** Les 21 appels par configuration mesurent le moteur du chat en
  processus, sans HTTP, navigateur, indexation ni notation. Le p95 inclusif
  sur un si petit lot reste indicatif. L’ordre fixe 3 puis 5 peut favoriser
  une configuration lorsque les modèles sont déjà chargés.

## Protocole et traçabilité

Lot `d602545509e4` sur macOS 26.6 arm64, Python 3.12.16, RAGAS 0.4.4 et
MLflow 3.18.0. La [provenance](preuves-8.2/provenance.json) consigne le SHA
de base `f7d5b98fdb5281be9f716c4a929721029334b1cb` et les empreintes des
sources locales **avec modifications non commitées**. Les empreintes des
25 annotations, des trois fichiers Markdown, des trois QVD et des deux
modèles correspondent au lot historique `1420dc040238`.

1. Quatre cas de réglage restent à part. Le seuil de distance cosinus de
   phase 4 était choisi sur ces cas (0,70). Ici, le seuil applicatif de
   0,60 reste fixe. Le chat et ses instructions ont également évolué.
   On ne peut donc attribuer les écarts historiques au seul changement de k.
2. Le moteur reçoit uniquement la question. Chroma classe les extraits
   avec `embeddinggemma:300m`. Les deux configurations retiennent les mêmes
   12 extraits cumulés. Les six questions KPI et les deux croisements
   utilisent les calculs Python sur les QVD. Les références servent au contrôle.
3. Ollama exécute `qwen2.5:3b` pour le chat et le juge, avec température 0,
   graine 42 et limites de génération de 400 et 600 jetons respectivement.
   Un juge commun au générateur et une seule question reconstruite par
   réponse limitent l’indépendance et la stabilité de la pertinence.
   La précision utilise le classement avant seuil. La fidélité utilise
   les extraits retenus. Chaque moyenne compare les mêmes identifiants
   ayant une note valide dans les deux configurations du lot.
4. MLflow journalise les paramètres, le SHA, les métriques globales et
   les latences et erreurs par question. Chaque étape correspond à la
   position dans `cas.json`, à partir de zéro. La durée affichée pour un run
   correspond à l’enregistrement après évaluation. Utiliser les métriques
   de latence pour mesurer les appels. Aucun poids de modèle n’est modifié.

| k | Run MLflow local | Artefacts par run |
|---|---|---|
| 3 | [142fbac1fecf499ba10bcdb7bee3e3b3](http://127.0.0.1:5001/#/experiments/2/runs/142fbac1fecf499ba10bcdb7bee3e3b3) | `cas.json`, `resume.json`, `reglage.json` |
| 5 | [916e04d831724f43848c34a6a486e70d](http://127.0.0.1:5001/#/experiments/2/runs/916e04d831724f43848c34a6a486e70d) | mêmes fichiers |

Les anciens runs restent dans l’expérience Phase 4. Les exports complets
sont dans `artifacts/ct/d602545509e4/` et `mlruns/2/<run_id>/artifacts/`.
[Voir les artefacts du premier run](preuves-8.2/artefacts.png).

![Les deux runs terminés dans MLflow local](preuves-8.2/mlflow.png)

## Diagnostic du smoke test

« Comment calcule-t-on la croissance des ATI ? » retrouve en premier
`formules.md#croissance` à 0,265485, sous 0,60. Qwen se répétait jusqu’à
la limite de génération (`done_reason=length`). Le JSON coupé avant
les citations échouait à la validation. Dans `app/rag.py`, une seule
nouvelle tentative extractive courte reprend la question et les mêmes
preuves en cas de troncature. Un second dépassement entraîne un refus.
Les contrôles de citation, de texte et le seuil restent en place.
Cette tentative peut allonger une réponse tronquée.

[Smoke local sur FastAPI protégé et Ollama réel](preuves-8.2/smoke.txt) ·
accès anonyme 401, authentifié 200, croissance avec citation 200,
7 065 arrivées à Agadir en juillet 2025 avec `performance.qvd/ati` et
PDF de 248 684 octets. La formulation du smoke est distincte de DOC-05.
Les traces brutes locales sont dans `artifacts/phase8-2/diagnostic-*.txt`.

## Contrôles et reproduction

Suivre les [commandes du README](../../README.md#phase-82--évaluation-continue-du-rag).
Le [workflow CT](../../.github/workflows/ct.yml) s’ajoute à la CI qualité.

| Étape | Ce qui fait échouer le job | Ce qui reste informatif |
|---|---|---|
| PR ou lancement manuel, sans modèle | Lot invalide, doublon, référence absente ou écart sur les 11 cas déterministes | Aucune note RAGAS en mode rapide |
| Manuel avec `campagne=true`, après le contrôle rapide | Erreur du chat, écart sur les cas chiffrés ou les abstentions attendues, réponse documentaire sans citation ou citation non retenue, aucune paire valide pour une métrique | Scores RAGAS, latences, erreurs partielles du juge, couverture et conformité des citations attendues |

Les calculs reproductibles exigent 100 % de conformité, avec une tolérance
absolue ou relative de 10⁻⁹ pour les décimaux. La faible taille de
l’échantillon documentaire ne justifie pas de seuil qualitatif bloquant.
Une alerte signale moins de 3 citations conformes sur 8, le repère historique,
ou des erreurs. Les échecs bloquent le job concerné. Rendre ce contrôle
obligatoire pour la fusion dépend des règles du dépôt.

Les artefacts prévus sont `ct-rapide-<sha>` et `ct-ragas-mlflow-<sha>`
(JSON, journal, base et artefacts MLflow pour le second). Chaque runner
a sa propre base. Les exports JSON restent portables si les chemins
d’artefacts SQLite pointent vers le runner. Les tags Ollama peuvent évoluer,
d’où la vérification des digests entre campagnes.

**Validation locale** · 11/11 contrôles rapides, Ruff et Black conformes,
174 tests Python (96,11 % des lignes de l’application), 12 tests web
(99,31 % des lignes de `chat.js`), trois workflows vérifiés avec actionlint.
Aucune exécution distante de la nouvelle CI. Le délai de 90 minutes sur CPU
GitHub reste à valider. Le workflow CT ne dispose d’aucune étape de déploiement.
