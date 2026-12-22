HEAD
# onmtIA-touriste

## Phase 0 — Exécution locale

Depuis la racine du dépôt, avec un environnement `.venv` créé sous Python 3.12, activez-le puis installez les dépendances de développement. Le fichier `requirements-dev.txt` inclut déjà les dépendances de l’API via `requirements.txt`.

```sh
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
./.venv/bin/python -m pytest -q
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Dans un second terminal, vérifiez que la route de santé répond avec le statut HTTP 200 et le corps `{"status":"ok"}`.

```sh
curl -fsS -i http://127.0.0.1:8000/health
```

Ouvrez [la documentation interactive de l’API](http://127.0.0.1:8000/docs) dans le navigateur. Pour vérifier la réponse HTTP et le HTML servi, utilisez cette commande.

```sh
curl -fsS -i http://127.0.0.1:8000/docs
```

Arrêtez le serveur avec `Ctrl+C` dans le terminal où Uvicorn tourne.

# onmtIA-touriste
origin/main

## Phase 1 — Données et indicateurs synthétiques

Avec Python 3.12, depuis la racine du dépôt, exécutez les commandes suivantes.
La génération réécrit les trois fichiers de démonstration du dossier `data/`.

```sh
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m app.generate_data
./.venv/bin/python -m pytest -q
```

L’essai PyQvd 2.4.0 a écrit et relu deux lignes comprenant des mois au format
`AAAA-MM`, un libellé accentué et un entier nul. Les colonnes, les valeurs
et le type entier ont été conservés. Le lecteur ouvre directement
`data/performance.qvd`, `data/commercial.qvd` et `data/finance.qvd`.
Le [dictionnaire des données](data/DICTIONNAIRE.md) décrit la clé, les champs,
les unités et la baisse simulée.

```sh
python -m app.indicators dms --debut 2025-01 --fin 2025-12
python -m app.indicators croissance --debut 2025-08 --fin 2025-08 \
  --destination Marrakech --marche France --reference 2024-08 2024-08
python -m app.indicators croise --debut 2025-08 --fin 2025-08 \
  --destination Marrakech --marche France
```

Les indicateurs principaux sont `ati`, `nuitees`, `dms`, `croissance`,
`sieges` et `budget_engage`. Les bornes mensuelles sont inclusives. Un
filtre de destination ou de marché omis agrège toutes les valeurs
disponibles sur cette dimension. Les libellés doivent correspondre
exactement au dictionnaire. La croissance des ATI applique les mêmes
filtres géographiques aux deux périodes. Choisissez des périodes de
durée comparable pour interpréter la variation.

Les arrivées, nuitées, sièges et montants s’additionnent sur les lignes
sélectionnées. La durée moyenne de séjour (DMS) divise le total des
nuitées par le total des arrivées. Par exemple, avec 10 arrivées pour 20
nuitées et 30 arrivées pour 120 nuitées, la DMS agrégée vaut
`140 / 40 = 3,5` nuitées par arrivée. Une moyenne simple des ratios mensuels
donnerait 3 et accorderait le même poids à chaque mois.

La commande `croise` réunit les arrivées de Performance, les sièges de
Commercial et le budget engagé de Finance sur les mêmes clés. Elle
affiche aussi le budget par arrivée et les arrivées par siège. Ce dernier
ratio décrit les deux volumes du prototype et ne mesure pas le remplissage
des vols.

Le JSON indique les fichiers effectivement lus pour valider la jointure.
Chaque indicateur précise sa valeur, son statut, son unité, les fichiers et
champs utilisés, ses filtres et sa formule. Une sélection vide ou un
dénominateur nul donne `null` et un statut explicite. Un total nul sur
des lignes présentes conserve la valeur 0. Une période partiellement
couverte agrège les lignes disponibles et le JSON indique leur nombre.

## Phase 2 — Recherche documentaire et réponse avec Ollama

Le corpus synthétique dans `data/corpus/` contient trois documents en français.
`glossaire.md` définit les termes, `formules.md` décrit les KPI Python et
`conventions.md` documente les clés et les champs des tables Performance,
Commercial et Finance.

Le **découpage en fragments** (*chunking*) prend une section Markdown de
niveau 2 par fragment, avec son titre et son contenu, sans chevauchement.
Chaque section déclare un marqueur `<!-- fragment: identifiant -->`.
L’identifiant complet `fichier.md#identifiant` reste stable lorsque le contenu
ou l’ordre des sections change. Les métadonnées contiennent le chemin
relatif au corpus, le titre de section et l’identifiant complet.

Les **embeddings** sont des vecteurs numériques qui représentent le sens
des textes. LangChain utilise Ollama avec le modèle multilingue
[EmbeddingGemma 300M](https://ai.google.dev/gemma/docs/embeddinggemma/model_card)
et les préfixes de recherche recommandés pour les extraits et les questions.
La **recherche** (*retrieval*) classe les fragments Chroma par distance cosinus.
Une distance basse indique une plus grande proximité. Les réglages par défaut
sont `top_k=3` et `distance_max=0.60`, inclusif. Le JSON montre tous les
candidats et indique ceux qui franchissent le seuil.

Avec des fragments retenus, LangChain les transmet à `qwen2.5:3b` via Ollama
(température 0, graine 42, maximum 400 jetons générés, sortie JSON structurée).
Le modèle peut signaler qu’il lui manque des éléments. Python vérifie que
chaque identifiant cité appartient aux fragments retenus et reconstruit
les citations depuis leurs métadonnées. Sans fragment retenu, le programme
renvoie le refus sans appeler Qwen. Le seuil est un réglage de démonstration
et la vérification des identifiants ne garantit pas la fidélité de chaque
phrase générée. Ce parcours consulte les Markdown. Les calculs sur les QVD
passent par la commande Python de la phase 1.

### Installation et reconstruction

Utilisez Python 3.12 et un service Ollama local sur `127.0.0.1:11434`.
Démarrez `ollama serve` dans un terminal si le service est à l’arrêt.
Les modèles occupent environ 2,5 Go au total.
Les identifiants affichés par `ollama list` lors de la démonstration
étaient `85462619ee72` pour EmbeddingGemma et `357c53fb659c` pour Qwen.

```sh
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
ollama pull embeddinggemma:300m
ollama pull qwen2.5:3b
python -m app.rag indexer
python -m app.rag chercher 'Comment calcule-t-on la durée moyenne de séjour (DMS) ?' --top-k 3
python -m app.rag repondre 'Comment calcule-t-on la durée moyenne de séjour (DMS) ?'
python -m app.rag repondre 'Quelle est la température à la surface de Neptune ?'
./.venv/bin/python -m pytest -q
```

Chroma conserve la collection `onmt-phase2-embeddinggemma-v1` dans
`chroma/phase2/`, dossier ignoré par Git. `chercher` et `repondre`
rouvrent cette collection dans un nouveau processus. Après une modification
du corpus, relancez `indexer`. Les écrits remplacent les documents de même
identifiant, puis les identifiants retirés du corpus sont supprimés.
Deux indexations successives du corpus fourni ont renvoyé les mêmes
14 identifiants. Une reconstruction dans un dossier vide a également
retrouvé les trois mêmes fragments aux mêmes distances pour la question
sur la DMS. Pour repartir dans un dossier vide, indiquez son chemin
avec `--index-dir` avant la sous-commande, puis réutilisez-le pour la recherche.

```sh
python -m app.rag --index-dir chroma/phase2-reconstruit indexer
python -m app.rag --index-dir chroma/phase2-reconstruit chercher 'Comment calcule-t-on la durée moyenne de séjour (DMS) ?'
```

### Démonstration observée

Pour la question sur le calcul de la DMS, les fragments revenus dans l’ordre
étaient `formules.md#dms` (0,182, retenu), `glossaire.md#dms` (0,225, retenu)
et `formules.md#ratios-croises` (0,675, écarté). Qwen a répondu en citant
`formules.md#dms`.

> La durée moyenne de séjour (DMS) est calculée en divisant la somme des nuitées par la somme des arrivées touristiques internationales sur les lignes filtrées. L'unité est la nuitée par arrivée. Si la somme des arrivées est nulle, la DMS est indéfinie.

Pour la question sur Neptune, les trois distances étaient comprises entre
0,864 et 0,896. Aucun fragment n’a franchi le seuil et la liste des citations
était vide. La demande d’une valeur de DMS à Fès en janvier 2025 a également
été refusée. Dans ce cas, un fragment décrivant la formule avait passé le
seuil (0,587), mais les extraits ne contenaient aucune valeur pour ce filtre.

> Les extraits retrouvés sont insuffisants pour répondre à cette question.

## Phase 3 — Chat FastAPI

Avec les deux modèles Ollama de la phase 2 disponibles et Ollama en cours
d’exécution, lancez ces commandes depuis la racine du dépôt.

```sh
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m app.rag indexer
./.venv/bin/python -m pytest -q
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Ouvrez [le chat local](http://127.0.0.1:8000/) ou
[Swagger](http://127.0.0.1:8000/docs). La page propose une question
documentaire, une question intermodules et une courte note de synthèse.
Lors d’une clarification, complétez la question dans le champ avant
de la renvoyer. Chaque requête est indépendante.

```sh
curl -sS http://127.0.0.1:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"question":"Croise les ATI, les sièges et le budget engagé à Marrakech en août 2025 pour le marché France."}'
```

Le JSON accepte `question`, le format facultatif `reponse` ou `note`, et un
objet facultatif `filtres`. Des filtres structurés pilotent directement
le parcours chiffré. Pour la croissance, ajoutez une période `reference`
dans `filtres`. Un exemple de sélection intermodules suit.

```json
{
  "question": "Rédige une courte note de synthèse intermodules.",
  "format": "note",
  "filtres": {
    "indicateur": "croise",
    "periode": {"debut": "2025-08", "fin": "2025-08"},
    "destination": "Marrakech",
    "marche": "France"
  }
}
```

Le routage en texte libre reconnaît les formulations françaises courantes,
les années et les mois explicites. Par exemple, « août 2025 » sélectionne
un mois et « 2025 » sélectionne l’année entière. Les bornes sont inclusives.
L’absence d’un filtre géographique agrège la dimension. Une période absente,
des filtres concurrents ou des mots inexpliqués sur le parcours chiffré
donnent une clarification. Les schémas valident les codes, les villes,
les marchés, les mois et l’ordre des bornes. Un corps JSON invalide
reçoit HTTP 422. Un mois valide hors couverture peut donner `sans_donnees`.
Le seul exemple darija vérifié est la formulation mixte
« Ch7al les ATI à Fès en janvier 2025 ? ».

### Origine des réponses

- **Documentation**. EmbeddingGemma et Chroma retrouvent les extraits.
  Qwen compose une réponse à partir des passages retenus. Python vérifie
  les identifiants et compare les phrases complètes aux extraits cités.
  Si le texte proposé diffère, Python affiche les passages cités tels
  qu’ils sont dans le corpus. Sans preuves suffisantes, le chat refuse.
- **Valeurs**. Le moteur Python lit, valide et joint les trois QVD, puis
  applique les filtres et les formules de la phase 1. Qwen reçoit des
  phrases déjà calculées et peut les ordonner pour la réponse ou la
  note. Toute ligne proposée qui diffère des phrases vérifiées déclenche
  le rendu Python. Les champs de `donnees.indicateurs` fournissent les
  valeurs numériques de référence, les unités, les formules, les
  filtres et les fichiers et champs sources. La page affiche ces
  preuves directement. L’affichage arrondit les ratios à quatre
  décimales au maximum.
- **Indisponibilité**. Ollama dispose d’un délai HTTP de 25 secondes
  pour les appels de recherche et de génération. Un délai côté
  documentaire donne HTTP 504. Un fournisseur ou une source
  indisponible donne HTTP 503 si la réponse ne peut pas être produite.
  Côté chiffré, une panne de rédaction conserve les preuves calculées
  et indique le repli dans `statut_redaction`.

Avec les QVD fournis, Marrakech, marché France, août 2025, donne 1 261
arrivées (`performance.qvd`, `ati`), 3 003 sièges (`commercial.qvd`,
`sieges`) et 340 416 MAD engagés (`finance.qvd`, `budget_engage_mad`).
Les ratios du même périmètre divisent le budget par les arrivées et
les arrivées par les sièges. La formulation mixte sur Fès a donné
5 273 arrivées, soit la somme de `ati` en janvier 2025 sur tous les
marchés dans `performance.qvd`.

## Phase 4 — Évaluation RAGAS et suivi MLflow

Le fichier [evaluation/cas.json](evaluation/cas.json) contient 25 cas en
français. Quatre cas servent au réglage et 21 au bilan. Le lot évalué compte
8 questions documentaires, 6 KPI, 2 questions intermodules et 5 cas
d’abstention. Les références documentaires sont annotées à partir des
Markdown. Les références numériques proviennent d’une lecture directe
des colonnes QVD et d’un calcul indépendant de la réponse du chat.

### Lancer et consulter les runs

Depuis la racine, avec Ollama et les deux modèles locaux de la phase 2
disponibles, exécutez les commandes suivantes.

```sh
source .venv/bin/activate
python -m pip install -r requirements-eval.txt
python -m evaluation.runner --top-k 3 5
mlflow ui --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5001
```

Dans [MLflow local](http://127.0.0.1:5001), ouvrez l’expérience
`ONMT IA Touriste - Phase 4`. Les deux runs partagent l’identifiant de lot.
Le runner affiche le dossier `artifacts/evaluation/<lot>/`. Dans chaque
sous-dossier `top_3` ou `top_5`, `cas.json` contient les questions, réponses,
extraits classés, citations, valeurs, références, erreurs et temps par cas.
`resume.json` contient les versions, les empreintes, la configuration,
les scores et les identifiants retenus pour chaque moyenne.
Les fichiers de réglage et les exports par cas sont aussi attachés aux
runs MLflow.

### Méthode de comparaison

Le runner reconstruit l’index depuis le corpus, puis examine les seuils
0,45, 0,60 et 0,70 sur les quatre cas de réglage. Un cas documentaire est
réussi si au moins une source attendue passe le seuil. Un cas hors corpus
est réussi si aucun extrait ne le passe. En cas d’égalité, le seuil le plus
proche de celui de la phase 2, 0,60, est retenu. Le seuil est ensuite fixé
pour les deux configurations. Le corpus, les QVD, les questions et les
modèles sont identiques. Seul `top_k` varie.

[Les métriques RAGAS](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/context_precision/)
utilisent l’API `metrics.collections` de RAGAS 0.4.4.

- **Fidélité**. Le juge vérifie les affirmations à partir des extraits
  effectivement retenus et fournis au chat.
- **Pertinence de la réponse**. Le juge reformule une question à partir de
  la réponse, puis EmbeddingGemma compare cette question à l’originale.
  Le runner utilise une reformulation par réponse.
- **Précision des contextes**. Le juge compare les candidats classés avant
  seuil à la réponse de référence. La métrique favorise les contextes
  utiles placés en tête. Elle s’applique également si la recherche a
  trouvé des candidats et que le chat a refusé de répondre.

Les moyennes comparent les identifiants disposant d’un score fini dans les
deux runs pour la métrique concernée. La fidélité et la pertinence exigent
d’abord une réponse étayée des deux côtés. Les exports distinguent cas
non admissibles, tentatives, scores obtenus et erreurs. Aucun score
manquant n’est converti en zéro.

Pour les KPI et les cas intermodules, les contrôles comparent chaque
valeur et unité, les fichiers et champs attendus ainsi que les filtres.
Les entiers sont comparés exactement et les ratios à une tolérance
relative et absolue de `1e-9`. Pour les cas documentaires, la citation
doit appartenir aux sources annotées. Pour les cas d’abstention, le
statut attendu distingue refus, clarification et absence de données.
Les sources sont également contrôlées sur ces cas, y compris la preuve
du filtre hors couverture lorsqu’elle est attendue.

Le juge par défaut est `qwen2.5:3b`, également utilisé par le chat.
La pertinence utilise `embeddinggemma:300m`. Le juge peut se montrer
indulgent envers des réponses issues du même modèle. Les scores sont
propres à ce petit jeu synthétique, et la latence inclut les appels au
service local. Les configurations s’exécutent dans l’ordre indiqué, ce
qui peut donner un avantage au modèle déjà chargé.

### Résultats observés le 5 décembre 2026

Lot `1420dc040238`, sur macOS arm64 avec Python 3.12.16, RAGAS 0.4.4
et MLflow 3.18.0. Le réglage a donné 2/4 à 0,45, 3/4 à 0,60 et 4/4 à 0,70.
Les deux runs ont utilisé le seuil 0,70 et le juge `qwen2.5:3b`
(empreinte Ollama `357c53fb659c`).

| Mesure | top_k 3 | top_k 5 |
| --- | ---: | ---: |
| Fidélité, 3 cas appariés | 1,000 | 0,667 |
| Pertinence, 3 cas appariés | 0,716 | 0,706 |
| Précision des contextes, 8 cas appariés | 0,979 | 0,962 |
| Questions documentaires avec citation attendue | 3/8 | 3/8 |
| Valeurs et unités exactes par cas numérique | 8/8 | 8/8 |
| Sources et filtres corrects par cas numérique | 8/8 | 8/8 |
| Refus, clarifications et absences attendus | 5/5 | 5/5 |
| Refus documentaires stricts attendus | 2/2 | 2/2 |
| Sources attendues sur les cas d’abstention | 5/5 | 5/5 |
| Latence du chat, médiane / 95e percentile | 1,37 s / 3,00 s | 1,25 s / 2,93 s |
| Temps de notation RAGAS | 63,98 s | 90,94 s |
| Erreurs techniques du runner et du juge | 0 | 0 |

Cinq questions documentaires répondables ont reçu un refus dans chaque
run. Pour `DOC-03`, la recherche a placé `conventions.md#cle` en tête
et l’a transmis au modèle. Le chat a pourtant refusé de répondre.
Sur `DOC-05`, le texte et la citation sur la croissance étaient identiques.
Deux contextes supplémentaires sont passés dans la configuration à cinq
candidats, et le score de fidélité est passé de 1 à 0. Avec trois réponses
appariées, ce verdict suffit à faire varier fortement la moyenne.

Les identifiants MLflow sont `0a30384d18874709a7695477eb33123b`
pour `top_k=3` et `529265abfef74e58bb7eb355e065d081` pour `top_k=5`.

## Phase 5 — Couverture, Quality Gate et charge locale

### Couverture et SonarQube Cloud

Depuis la racine du dépôt, cette commande lance les tests en Python 3.12
et exporte la couverture des lignes de `app/` au format Cobertura.

```sh
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q --cov --cov-report=term-missing --cov-report=xml:coverage.xml
```

Le workflow [Qualité Python et SonarQube Cloud](.github/workflows/qualite.yml)
exécute la même commande sur les pull requests, les pushes sur `main` et les
lancements manuels. Il conserve `coverage.xml` dans l’artefact GitHub Actions
`couverture-python`. Sonar analyse `app/`, classe `tests/` comme code de
test et importe le rapport avec `sonar.python.coverage.reportPaths`.
La configuration de Coverage.py garde les chemins relatifs au dépôt.
[Documentation Sonar sur la couverture Python](https://docs.sonarsource.com/sonarqube-cloud/analyzing-source-code/test-coverage/python-test-coverage.md)

1. Importez le dépôt GitHub dans votre organisation sur [SonarQube Cloud](https://sonarcloud.io).
   Dans **Administration → Analysis Method**, choisissez l’analyse par CI
   et désactivez l’analyse automatique si elle est active.
2. Dans GitHub **Settings → Secrets and variables → Actions**, créez les
   variables de dépôt `SONAR_ORGANIZATION` et `SONAR_PROJECT_KEY` avec les clés
   affichées par Sonar. Dans **Secrets**, enregistrez **`SONAR_TOKEN`** avec un
   jeton disposant du droit d’exécuter l’analyse de ce projet.
3. Après l’exécution, vérifiez dans **Actions → Qualité Python et SonarQube Cloud**
   les tests, le rapport et l’étape d’analyse. Le scanner attend le Quality
   Gate jusqu’à 300 secondes. Dans SonarQube Cloud, ouvrez le projet, puis
   **Summary** et sélectionnez la branche ou la pull request. Avec
   l’intégration GitHub active, le statut apparaît aussi dans les
   vérifications de la pull request.
   [Documentation Sonar sur le Quality Gate](https://docs.sonarsource.com/sonarqube-cloud/standards/quality-gates)

Depuis la phase 8.1, si le secret ou une clé manque, y compris dans une
pull request de fork sans accès au secret, le job qualité échoue après
l’export des couvertures. Le workflow cible la région SonarQube Cloud EU
(`sonarcloud.io`). Une organisation hébergée dans une autre région
doit fournir son URL Sonar dans le workflow.

### Deux profils k6

Les profils visent exclusivement les ports locaux `8015` et `8016`.
Une requête de vérification du schéma OpenAPI confirme l’identité de
l’instance avant les paliers. Les redirections sont désactivées et
le profil réel doit être sélectionné explicitement.

- **Débit applicatif simulé**. Trois paliers de 1, 3 et 6 utilisateurs
  virtuels, 10 itérations par utilisateur et une pause de 150 ms par
  itération. Chaque itération appelle `/health` puis `/chat`. Le budget
  est de 201 requêtes HTTP, dont une vérification initiale. FastAPI
  valide la demande, lit les QVD et calcule les résultats intermodules.
  Une dépendance de test remplace le modèle.
- **Bout en bout réel**. Un utilisateur et sept itérations séquentielles,
  soit sept appels `/chat`, sept appels `/health` et une vérification
  initiale. Quatre appels lisent les QVD et sollicitent Qwen. Trois
  produisent la réponse documentaire en passant par EmbeddingGemma et
  Chroma, puis Qwen. Le premier appel de chaque parcours est mesuré
  séparément des suivants. `ollama ps` indique si les modèles étaient
  chargés avant le test.

Les deux profils vérifient HTTP 200, le statut de santé, les valeurs et la
provenance du cas intermodules ou la citation attendue sur la DMS. Les seuils
de démonstration exigent un p95 inférieur à 150 ms sur `/health`, 500 ms
sur `/chat` simulé et 10 s sur les appels réels à chaud pour chaque
parcours. Le premier appel réel est borné à 55 s. Les contrôles exigent
zéro erreur de contenu et zéro erreur HTTP sur les groupes mesurés. Les
quotas sont fixés dans les scénarios k6.
[Documentation k6 sur les itérations par utilisateur](https://grafana.com/docs/k6/latest/using-k6/scenarios/executors/per-vu-iterations/)

Démarrez le simulateur dans un terminal à la racine du dépôt.

```sh
source .venv/bin/activate
python -m uvicorn load_tests.simulateur:app --host 127.0.0.1 --port 8015
```

Dans un second terminal, avec k6 installé, conservez la sortie et le JSON.

```sh
mkdir -p artifacts/phase5
K6_NO_USAGE_REPORT=true MODE=simule k6 run --quiet load_tests/k6.js > artifacts/phase5/k6-simule.txt 2>&1
```

Pour le profil réel, démarrez Ollama avec les deux modèles de la phase 2
disponibles et reconstruisez l’index si nécessaire. Dans le premier terminal,
lancez l’instance FastAPI réelle.

```sh
source .venv/bin/activate
python -m app.rag indexer  # si l’index de la phase 2 doit être reconstruit
python -m uvicorn app.main:app --host 127.0.0.1 --port 8016
```

Dans le second terminal, relevez les modèles chargés et lancez le petit lot.

```sh
mkdir -p artifacts/phase5
ollama ps > artifacts/phase5/ollama-avant.txt
K6_NO_USAGE_REPORT=true MODE=reel k6 run --quiet load_tests/k6.js > artifacts/phase5/k6-reel.txt 2>&1
ollama ps > artifacts/phase5/ollama-apres.txt
```

La **couverture** mesure les lignes exécutées par Pytest. Le **Quality Gate**
combine les conditions configurées dans SonarQube Cloud pour une branche
ou une pull request, par exemple la couverture du nouveau code et les
problèmes détectés par analyse statique. Le **p95** est le 95e percentile
des durées observées pour un groupe de requêtes. Sur un groupe de deux ou
trois appels réels, il décrit ce petit échantillon et reste trop instable
pour servir d’engagement de performance.

### Résultats locaux observés le 5 décembre 2026

Pytest a réussi **60 tests** et exécuté **477 des 541 lignes** de `app/`
(88,17 %). Les chemins des sept fichiers Python du rapport XML ont été
résolus localement. Le YAML du workflow a été validé localement.
L’exécution GitHub Actions, l’import côté Sonar et le statut du Quality
Gate restent à vérifier dans le dépôt configuré.

Avec k6 2.4.0 sur macOS arm64, les deux profils finaux ont respecté leur
budget et passé leurs seuils, avec **0 erreur HTTP et 0 erreur de contenu**.
Le scénario simulé a réalisé 201 requêtes, soit 16,78 requêtes/s sur la
durée totale des paliers, pauses incluses. Le scénario réel a réalisé
15 requêtes, dont 7 appels au chat.

| Profil | Périmètre | Appels par route | p95 `/health` | p95 `/chat` |
| --- | --- | ---: | ---: | ---: |
| Simulé | 1 utilisateur virtuel | 10 | 4,85 ms | 28,37 ms |
| Simulé | 3 utilisateurs virtuels | 30 | 2,58 ms | 49,82 ms |
| Simulé | 6 utilisateurs virtuels | 60 | 47,89 ms | 74,64 ms |
| Réel | `/health`, tous appels | 7 | 3,43 ms | |
| Réel | KPI, appels à chaud | 3 | | 2,70 s |
| Réel | RAG, appels à chaud | 2 | | 1,67 s |

Lors du premier lot réel, `ollama ps` a montré que les deux modèles étaient
déchargés avant le test. Le premier appel KPI a pris **3,42 s** et le premier
appel documentaire **2,31 s**. Ce dernier a eu lieu après les appels KPI,
avec Qwen déjà sollicité. Lors du lot final, les deux modèles étaient
déjà chargés. Les deux premiers appels ont alors pris **2,75 s** (KPI)
et **1,76 s** (RAG). Ces temps mêlent chargement, traitement et génération.

Les deux premiers lots réels ont signalé trois faux échecs de contenu
chacun. Le contrôle cherchait le mot « nuitées » au pluriel, tandis que
la réponse citée exprimait la formule avec les champs `nuitees` et `ati`.
Le contrôle final accepte la formule des champs ou son équivalent textuel,
et conserve l’exigence de citation. Les rapports JSON, journaux k6,
journaux Uvicorn, relevés Ollama et le rapport de couverture sont conservés
localement dans `artifacts/phase5/`.

## Démonstration locale — Analyse, note et PDF

Avec Ollama actif et les deux modèles de la phase 2 installés, lancez depuis
la racine du dépôt les commandes suivantes.

```sh
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m app.rag indexer
./.venv/bin/python -m pytest -q
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Ouvrez [l’interface locale](http://127.0.0.1:8000/). Choisissez la langue,
puis l’un des trois parcours.

- **Question documentaire**. Le corpus français est interrogé et les
  citations conservent leur fichier, section et identifiant. Les extraits
  restent affichés dans leur version originale. Une traduction de réponse
  est identifiée comme telle. La formulation de démonstration sur la DMS
  utilise des traductions relues et vérifie que le fragment source est présent.
  Les autres questions passent par la recherche multilingue et, si nécessaire,
  la traduction avec Ollama. Si elle échoue, la réponse est marquée comme
  originale en français.
- **Analyse intermodules**. Sélectionnez la période, la destination et le
  marché pour afficher le tableau et les preuves. Les champs structurés sont
  adaptés aux périmètres précis. Le mode **Votre question** accepte aussi du
  texte libre pour les indicateurs et le vocabulaire reconnus. L’ambiguïté
  déclenche une clarification. Pour une comparaison, cochez l’option et
  indiquez les deux bornes de la période de référence.
- **Rapport**. Avec la même sélection, la note comporte un résumé exécutif,
  les faits saillants, leur lecture et les points à vérifier. Les liens des
  constats ouvrent les preuves correspondantes. Le téléchargement envoie la
  sélection validée au serveur, qui relit les QVD et compose le PDF depuis
  le même calcul Python. Le document affiche le caractère synthétique des
  données, les filtres, la note, le tableau, les formules et les sources.
  Les dates ISO et les codes techniques restent de gauche à droite dans
  un rapport arabe. FPDF2 utilise HarfBuzz et les polices DejaVu incluses
  avec leur licence.

Le contrat de `POST /chat` conserve ses champs historiques. Les nouveaux
champs facultatifs de requête sont `langue`, `parcours` et `periode_reference`.
La langue par défaut reste le français. Les réponses peuvent aussi fournir
`selection`, `comparaison`, `note`, `traduction` et `reponse_originale`.
`POST /rapport.pdf` accepte le même corps de requête et recalcule la note
côté serveur. Une comparaison renvoie les preuves des deux périodes et
les écarts absolus et relatifs. L’écart relatif reste indisponible pour
une référence nulle, et les deux écarts sont absents si l’une des valeurs
manque.

Le menu fixe la langue des formulaires. En saisie libre, la langue détectée
prévaut pour la réponse, ses graphiques et son PDF. Le français, l’arabe,
la darija en écriture arabe, l’anglais, l’espagnol et le turc sont disponibles.
Chaque exemple documentaire localisé et une question en texte libre
sur les ATI ont été vérifiés dans Chromium. La reconnaissance couvre
le vocabulaire du prototype. Les variantes dialectales et les
formulations libres complexes peuvent demander une reformulation.

Pour Marrakech, marché France, en août 2025, l’analyse, la note et les
PDF ont concordé sur 1 261 arrivées (`performance.qvd`, `ati`),
3 003 sièges (`commercial.qvd`, `sieges`) et 340 416 MAD engagés
(`finance.qvd`, `budget_engage_mad`). Par rapport à août 2024,
le total des ATI passe de 1 996 à 1 261, soit −735 arrivées
et −36,82 %. Les PDF français et arabe ont été téléchargés, ouverts
et contrôlés localement. Le rendu arabe et le mouvement réduit ont aussi
été vérifiés sur un écran mobile émulé.

Une question saisie dans **Question documentaire** peut déclencher un
calcul si elle désigne un indicateur et une période. Le même texte donne
alors les mêmes preuves dans **Analyse intermodules → Votre question**.
Par exemple, « Quelle est la croissance des arrivées touristiques
internationales à Fès en janvier 2025 par rapport à janvier 2024 ? » et
« Croissance des ATI à Fès en 2025-01 par rapport à 2024-01 » comparent
les mêmes périodes et agrègent tous les marchés. « Comment calcule-t-on
la croissance des ATI ? » interroge la documentation. Lancez l’API comme
ci-dessus et utilisez `./.venv/bin/python -m pytest -q tests/test_chat.py`
pour rejouer les tests de routage.

### Couverture JavaScript et vérification dans la PR

Avec Node.js 24, lancez les deux suites depuis la racine du dépôt.

```sh
source .venv/bin/activate
python -m pytest -q --cov --cov-report=term-missing --cov-report=xml:coverage.xml
npm ci
npm run test:coverage
```

Les tests web exécutent `app/web/chat.js` avec le HTML réel et des réponses
HTTP simulées. c8 écrit `coverage/lcov.info`. GitHub Actions génère le LCOV
et `coverage.xml` avant le scan et les conserve dans les artefacts
`couverture-javascript` et `couverture-python`. Dans la PR, vérifiez la
réussite des deux suites, l’import des deux chemins de rapport dans le
journal Sonar, la résolution de `Web:S5254` et le Quality Gate du nouveau
code. Les seuils et les répertoires `app/` et `tests/` sont conservés.

Le choix « الدارجة المغربية » envoie toujours `ary` à l’API. Le HTML
annonce `ar-MA` et l’interface s’affiche de droite à gauche. En saisie
libre, une question sans indice linguistique distinctif, comme « ATI 2025-08 »,
garde la langue du menu. Une demande explicite de quantité sans période
déclenche une clarification. Une période valide hors couverture garde
le statut `sans_donnees`.

## Phase 6 — Image Docker et Azure Container Apps

Pour vérifier la protection de la démo et la configuration Ollama en local,
lancez depuis la racine du dépôt avec le venv activé

```sh
python -m pytest -q tests/test_demo.py tests/test_rag.py
```

Les tests simulent le temps pour vérifier le quota glissant à 60 secondes
et remplacent les clients Ollama par des doubles. Chroma utilise un
répertoire temporaire. Les commandes de couverture Python et web figurent
dans [Couverture JavaScript et vérification dans la PR](#couverture-javascript-et-vérification-dans-la-pr).

### Vérification locale de l’image

Depuis la racine du dépôt, démarrez Docker Desktop et Ollama avec
`qwen2.5:3b` et `embeddinggemma:300m`. Les commandes suivantes
construisent et affichent une image Linux amd64, y compris sur macOS ARM.

```sh
docker buildx build --platform linux/amd64 --load --tag onmt-ia-touriste:phase6 .
docker image inspect onmt-ia-touriste:phase6 --format '{{.Id}} {{.Os}}/{{.Architecture}}'
docker run --rm --platform linux/amd64 --entrypoint python onmt-ia-touriste:phase6 --version
```

Dans le terminal de lancement, chargez des identifiants de démonstration
dans `ONMT_DEMO_USER` et `ONMT_DEMO_PASSWORD` et exportez-les. Utilisez un
mot de passe d’au moins 16 caractères. Le passage de `-e NOM` transmet
la variable sans écrire sa valeur dans la commande.

```sh
docker run --rm --platform linux/amd64 -p 127.0.0.1:8000:8000 \
  -e ONMT_DEMO_USER -e ONMT_DEMO_PASSWORD \
  -e ONMT_OLLAMA_URL=http://host.docker.internal:11434 onmt-ia-touriste:phase6
```

Ouvrez [la démo locale](http://127.0.0.1:8000/) et authentifiez-vous.
Dans un second terminal, exportez les mêmes identifiants et lancez
`./.venv/bin/python deployment/smoke.py http://127.0.0.1:8000`.
Le contrôle vérifie `/health`, le refus d’accès anonyme, la connexion,
deux `POST /chat` avec preuves documentaires et QVD et le téléchargement
d’un PDF pour Marrakech, France, août 2025.

L’image embarque les trois QVD synthétiques et le corpus suivi par Git.
Avant d’ouvrir FastAPI, le conteneur non privilégié valide les QVD, appelle
Qwen et reconstruit Chroma dans `/var/lib/onmt/chroma`. Les identifiants
stables permettent de relancer l’indexation sans doublons. L’indexation
et la recherche partagent le fournisseur, `embeddinggemma:300m` et
les préfixes adaptés à chaque opération. Le répertoire est local à la
réplique et reconstruit à chaque démarrage. Conservez les mêmes poids
d’embeddings sur le fournisseur approuvé. Le choix du modèle ne repose
pas sur un repli automatique.

### Essai avec Ollama interne

Depuis la racine du dépôt, avec Docker Desktop et les deux modèles dans
`~/.ollama/models`, libérez le port 8006 et lancez

```sh
bash deployment/test-local.sh
```

Compose partage le réseau des deux conteneurs. Seul FastAPI est publié
sur `127.0.0.1:8006`. Le script crée des identifiants éphémères, monte
les poids locaux en lecture seule et arrête le projet après les contrôles.
Sur Mac ARM, Ollama utilise l’architecture native et FastAPI tourne en amd64.
Pour tester les deux images Linux amd64 avec les poids embarqués, exécutez
`bash deployment/test-local.sh --amd64`. Ce mode utilise Docker Compose
avec la directive `!reset` pour retirer le montage des modèles du Mac.
Le [test sur runner Linux amd64](https://github.com/sally-hj/onmtIA-touriste/actions/runs/49027888730)
a validé les deux modèles, la connexion, les deux chats et le PDF.
Sur le Mac ARM testé, la construction aboutit mais l’émulateur QEMU
échoue au démarrage du binaire Go amd64 (`lfstack.push invalid packing`).
Utilisez le mode natif sur ce Mac pour les essais interactifs.
Sur Azure, les deux images sont amd64. La construction de l’image Ollama
télécharge les modèles et vérifie la présence des deux empreintes de poids.
Le trafic Ollama reste sur `127.0.0.1:11434` dans la réplique.
Le délai HTTP de génération sur cette adresse est de 75 secondes pour
les démarrages à froid sur CPU. Les embeddings conservent 25 secondes.
Le chat et les embeddings vérifient `ONMT_OLLAMA_URL` ou, à défaut,
`OLLAMA_HOST`. Utiliser une URL HTTPS directe pour tout fournisseur
distant ou avec jeton. Les redirections ne sont pas suivies. Pour Ollama
local en HTTP, laisser `ONMT_OLLAMA_TOKEN` et `OLLAMA_API_KEY` absents.
Vérifier la configuration et le repli documentaire sans serveur avec
`./.venv/bin/python -m pytest -q tests/test_rag.py tests/test_chat.py tests/test_jmeter.py`.

**Essai local vérifié avec les deux conteneurs.** Le démarrage a validé
les QVD et indexé 14 fragments. L’accueil a répondu 401 sans identifiants
et 200 après connexion. Le chat a cité `formules.md#croissance`, puis
renvoyé 7 065 arrivées à Agadir en juillet 2025, tous marchés
(`performance.qvd`, champ `ati`). Le PDF de Marrakech, marché France,
août 2025, a été téléchargé avec le type PDF et les marqueurs de début
et de fin attendus (40 412 octets).

### Déploiement réservé à main

> **Phase 8.5** — La procédure courante figure dans le [guide de qualification](docs/phase8/integration-8.5.md).
> Laisser `AZURE_DEPLOY_ENABLED=false` pour toute validation sans livraison.

- **Variables GitHub**. Renseignez `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`,
  `AZURE_SUBSCRIPTION_ID`, `AZURE_REGION` (nom canonique), `AZURE_RESOURCE_GROUP`,
  `AZURE_CONTAINER_APP` et `AZURE_ACR_NAME`. La cible dédiée est
  `AZURE_RESOURCE_GROUP=rg-onmt-ai`, `AZURE_REGION=francecentral`,
  `AZURE_CONTAINER_APP=ca-onmt-ai`. Le contrôle préalable vérifie
  l’abonnement, le registre Basic `acrontouriste6fc` et l’environnement
  `cae-onmt-ai-wp`. L’ancien environnement Express `cae-onmt-ai` est conservé.
- **OIDC**. Utilisez une identité Azure déjà autorisée et une fédération
  correspondant au sujet exact émis pour ce dépôt et cet environnement,
  `repo:sally-hj@190634451/onmtIA-touriste@1477040118:environment:demo-azure`.
  Elle doit pouvoir lire les ressources et créer ou mettre à jour la
  Container App. Le compte administrateur ACR est désactivé.
  [Connexion Azure OIDC](https://learn.microsoft.com/en-us/azure/developer/github/connect-from-azure)
- **Jetons ACR**. Les deux jetons de 30 jours portent uniquement sur
  `onmt-ia-touriste` et `onmt-ollama`. Dans `demo-azure`, le secret
  `ACR_PUBLISH_PASSWORD` permet à `onmt-publish` de publier et de relire
  les digests. Le secret `ACR_PULL_PASSWORD` sert à vérifier les téléchargements
  avant livraison et à renseigner `acr-pull` dans Container Apps pour le compte de lecture `onmt-pull`.
  Le registre utilise ce secret pour télécharger les images au démarrage.
  Renouvelez les deux mots de passe avant expiration, remplacez les secrets
  GitHub et redéployez pour mettre à jour le secret Azure avant les prochains
  démarrages à froid.
- **Ressources existantes**. Vérifiez la disponibilité de Consumption
  dans la région et les quotas de l’abonnement avant toute création.
  Vérifiez `properties.environmentMode` avec l’API Azure `2026-07-01`.
  Le mode `Express` peut aussi afficher un profil `Consumption`, mais refuse
  la réplique à deux conteneurs. Le contrôle exige `WorkloadProfiles`
  avant de construire ou publier les images.
  Utilisez un environnement avec profils de charge et le profil Consumption
  (4 vCPU et 8 Gio au total). L’application cible doit être en mode révision unique, avec ingress
  externe HTTPS sur le port 8000 et une sonde compatible avec le temps
  de reconstruction. Le job met à jour les répliques à min 0 et max 1.
- **Secrets injectés**. Le job transmet les secrets GitHub `ONMT_DEMO_USER`
  et `ONMT_DEMO_PASSWORD` à Container Apps sous les noms `demo-user` et
  `demo-password`. Seul FastAPI les reçoit dans la réplique. Le contrôle
  HTTP réutilise les mêmes identifiants.
- **Accès et limites**. La démo utilise HTTP Basic sous HTTPS.
  `GET /health` reste accessible pour les sondes. Les POST vers
  `/chat` et `/rapport.pdf` sont limités à 16 Kio et à 12 appels
  par minute sur l’instance. Ce quota en mémoire redémarre avec la réplique.

Le job teste les deux images avant publication, les étiquette avec le SHA complet, déploie leurs
deux digests dans une seule révision via `deployment/revision.py` et attend
que la révision soit prête avant de contrôler l’URL distante.
Il consigne l’URL, le SHA, les digests et la révision
dans le résumé GitHub Actions.

**Premier essai local avec Ollama sur l’hôte.** L’image `onmt-ia-touriste:phase6`
a été construite en `linux/amd64` avec Python 3.12.16. Le conteneur
a validé les QVD, joint Ollama sur l’hôte Docker et indexé 14 fragments.
`GET /health` a renvoyé 200, et l’accueil sans identifiants 401.
Le chat documentaire a cité `formules.md#croissance`. Le chat
chiffré a renvoyé 7 065 arrivées à Agadir en juillet 2025, tous marchés,
avec `performance.qvd` et le champ `ati` comme preuve. Les 79 tests
Pytest et 8 tests web ont réussi. Les journaux locaux se trouvent
dans `artifacts/phase6/`. La vérification distante ultérieure figure dans le dossier de soutenance.

## Phase 7 — Soutenance

Le [rapport PDF](docs/soutenance/rapport.pdf) et sa [source Markdown](docs/soutenance/rapport.md)
documentent les deux cours et les sept preuves. Le [PDF touristique](docs/soutenance/rapport-touristique.pdf)
est la note de Marrakech téléchargée depuis Azure. Suivre la [checklist](docs/soutenance/checklist.md)
et le [scénario de cinq minutes](docs/soutenance/demo.md) pour la présentation.

Depuis la racine du dépôt, dans l’environnement Python 3.12 avec les dépendances de test,
reproduire le contrôle de couverture et ouvrir les deux PDF sur macOS.

```sh
./.venv/bin/python -m pytest -q --cov --cov-report=term-missing --cov-report=xml:coverage.xml
open docs/soutenance/rapport.pdf docs/soutenance/rapport-touristique.pdf
```

Le 13 décembre 2026, la suite locale a donné 87 tests réussis et 92 % de couverture.
Le [journal de déploiement](docs/soutenance/preuves/workflow.txt) relie le commit
`9481ef1d` aux deux images et à la révision Azure.

## Phase 8.0 — Audit et retour arrière

L’[audit du 16 décembre 2026](docs/phase8/audit-8.0.md) décrit les tests,
les conditions de livraison et les étapes proposées. La [procédure de retour
arrière](docs/phase8/rollback.md) conserve les deux digests et les contrôles Azure.
Au moment de cet audit, un push sur `main` pouvait déclencher le CD
si `AZURE_DEPLOY_ENABLED` valait `true`. La PR nº 20 a ensuite inversé la condition.

Pour reproduire les tests locaux depuis la racine avec les dépendances installées,
Python 3.12 et Node 24, lancer les commandes suivantes.

```sh
mkdir -p artifacts/phase8-0
COVERAGE_FILE=artifacts/phase8-0/.coverage ./.venv/bin/python -m pytest -q --cov --cov-report=term-missing --cov-report=xml:artifacts/phase8-0/coverage.xml
npm run test:coverage
```

## Phase 8.0.1 — Interface verticale et rapports touristiques

> **Point de vigilance au 19 décembre 2026.** Sur `origin/main` au commit
> `3fad982`, la condition de déploiement dans `.github/workflows/qualite.yml`
> exige la valeur **false**. La variable de dépôt lue vaut **true**. Le job
> Azure a été ignoré lors de la dernière fusion. Passer la variable seule
> à false rendrait possible un déploiement au prochain push sur main.
> Cette phase laisse les deux réglages intacts.

### Démonstration locale

Depuis la racine sur le Mac, avec le venv Python 3.12, les QVD, Ollama et
l’index Chroma de phase 2 disponibles, lancer le serveur.

```sh
./.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8010 --no-access-log
```

Ouvrir [l’interface locale](http://127.0.0.1:8010/). La bannière, les trois onglets
et le sélecteur de langue restent en place. Le formulaire et les résultats occupent
la largeur de la bannière. Sur petit écran, les cellules de chaque indicateur sont
regroupées pour préserver la lecture des comparaisons.

1. **Question documentaire** — cliquer sur « Formule de la DMS », envoyer et ouvrir la citation.
2. **Analyse intermodules** — garder la saisie libre décochée. Sélectionner Marrakech,
   France, août 2025 pour le début et la fin. Activer la comparaison avec août 2024,
   envoyer et ouvrir « Sources et calcul ». Vérifier 1 261 arrivées contre 1 996.
3. **Rapport** — reprendre ces filtres, envoyer puis choisir « Télécharger le rapport PDF ».
   Désactiver la comparaison pour la note courte. Choisir janvier à décembre 2025
   pour la courbe. Pour les barres par marché, sélectionner Marrakech, août 2025
   et tous les marchés. Choisir la langue avant d’envoyer une nouvelle demande.

Le serveur valide la sélection et recalcule les indicateurs du PDF. Les cartes
reprennent les mesures disponibles. Les ventilations graphiques réutilisent
`select` et `calculate` sur les mêmes QVD, sans ajout de modèle ni de dépendance.
Un mois isolé ne crée aucune courbe. Une série de mois incomplète est signalée.
Les variations nécessitent une référence exploitable. Les formules emploient
Σ pour les sommes. Les noms de fichiers et les champs techniques restent identiques
dans les six langues. La date d’édition est en UTC.

### Reproduire les contrôles

Depuis la racine, avec les dépendances de développement et Node 24 installés,
exécuter les tests suivants. Sur un clone neuf, installer les dépendances web
avec `npm ci` au préalable.

```sh
mkdir -p artifacts/phase8-ui-pdf/controle
d=artifacts/phase8-ui-pdf/controle
COVERAGE_FILE="$d/.coverage" ./.venv/bin/python -m pytest -q --cov --cov-report=term-missing --cov-report=xml:"$d/coverage.xml"
npm run test:coverage
```

Les preuves locales sont dans `artifacts/phase8-ui-pdf/` (ignoré par Git).
Le dossier contient les captures `avant/` et `apres/`, les exemples dans `pdf/`
et les rapports de validation dans `controle/`. Le dossier de soutenance de
phase 7 est indépendant. Pour un exemple PDF via l’API locale, serveur démarré,
exécuter dans un second terminal :

```sh
curl -fsS http://127.0.0.1:8010/rapport.pdf \
  -H 'Content-Type: application/json' \
  -d '{"question":"Rapport","langue":"fr","filtres":{"indicateur":"croise","periode":{"debut":"2025-08","fin":"2025-08"},"destination":"Marrakech","marche":"France"},"periode_reference":{"debut":"2024-08","fin":"2024-08"}}' \
  -o /tmp/onmt-comparaison.pdf
open /tmp/onmt-comparaison.pdf
```

## Phase 8.0.2 — Historique, graphiques et rapports A4

Sur le Mac déjà configuré, démarrer Ollama s’il est arrêté, puis lancer depuis
la racine du dépôt avec les QVD et l’index Chroma locaux.

```sh
ollama list
./.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8022 --no-access-log
```

Ouvrir [l’application locale](http://127.0.0.1:8022/). Si le serveur est
déjà actif, ouvrir directement la page. Les essais du 19 décembre 2026
ont utilisé Chromium à 1 440 et 390 pixels de largeur, Ollama avec
`qwen2.5:3b` et `embeddinggemma:300m`, et les données synthétiques du dépôt.

### Cinq questions vérifiées

Dans **Analyse intermodules**, choisir **Français**, cocher **Votre question**
et envoyer chaque ligne séparément. Aucun filtre du formulaire à remplir.

| Question à copier | Graphique observé |
|---|---|
| Donne les ATI à Marrakech en 2025 pour le marché France. | Courbe de janvier à décembre, 17 423 arrivées. Maximum de 2 034 en juillet. |
| Compare les ATI à Fès en janvier 2025 par rapport à janvier 2024. | Deux barres, 5 273 contre 4 976 arrivées, tous marchés. |
| Compare les ATI, les sièges et le budget engagé à Marrakech en août 2025 pour la France par rapport à août 2024. | Trois paires de barres, 1 261 contre 1 996 arrivées, 3 003 contre 2 994 sièges, 340 416 contre 339 430 MAD. |
| Donne les ATI en août 2025 pour le marché France. | Quatre destinations, 6 361 arrivées au total. |
| Donne les ATI à Marrakech en août 2025. | Cinq marchés, 9 800 arrivées au total. |

Les ATI proviennent de `performance.qvd` (somme de `ati`), les sièges de
`commercial.qvd` (somme de `sieges`) et le budget de `finance.qvd` (somme de
`budget_engage_mad`). Les filtres portent sur `mois`, `destination` et `marche`.
La réponse de `POST /chat` ajoute `graphiques` avec l’indicateur, l’axe et
les points. Le navigateur et le PDF utilisent les mêmes séries calculées en
Python. Une période incomplète ne produit aucune courbe. Un seul mois avec
destination et marché fixés nécessite une référence pour obtenir des barres.
Lors de cet essai, la rédaction des exemples 1, 2, 4 et 5 a utilisé le rendu
de secours après validation de la sortie du modèle. Les cinq calculs ont abouti.

### Vérifier l’historique et le PDF

Décocher **Votre question**. Dans **Rapport**, envoyer Marrakech, France,
août 2025 comparé à août 2024. Désactiver la comparaison et envoyer Casablanca,
France, de juin à août 2025. Changer les filtres puis télécharger le PDF de
chaque message. Le premier doit encore indiquer 1 261 arrivées à Marrakech,
le second 4 539 à Casablanca. L’historique reste disponible lors des changements
d’onglet et de langue jusqu’au rechargement de la page. Le téléchargement
recalcule les KPI sur les QVD avec les paramètres du message d’origine.

L’en-tête associe le visuel local de la médina à
[Merzouga, Vesperal Vertigo, CC0](https://commons.wikimedia.org/wiki/File:Merzouga.20200114.12.jpg).
Les fichiers de contrôle et la galerie sont locaux et ignorés par Git.
Pour les consulter puis reproduire les tests avec Node 24 et le venv Python 3.12,
utiliser un second terminal.

```sh
open artifacts/phase8-ui-pdf-2/index.html
d=artifacts/phase8-ui-pdf-2/controle
mkdir -p "$d"
COVERAGE_FILE="$d/.coverage" ./.venv/bin/python -m pytest -q --cov --cov-report=term-missing --cov-report=xml:"$d/coverage.xml"
npm run test:coverage
```

### Correction 8.0.2 — langue de chaque échange

Pour tester la version corrigée avec les modèles Ollama et l’index existants,
ouvrir un nouveau serveur depuis la racine puis actualiser la page.

```sh
./.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8023 --reload --reload-dir app --no-access-log
```

Sur [le port 8023](http://127.0.0.1:8023/), garder le menu en français.
Dans **Analyse intermodules**, cocher **Votre question**. Envoyer
« Show international arrivals in Marrakech in 2025 from France. » puis
« Muéstrame las llegadas internacionales en Marrakech en 2025 desde Francia. ».
Les deux courbes donnent 17 423 arrivées et douze points, avec leurs titres
et leurs unités en anglais puis en espagnol.

Les indices linguistiques sont communs au serveur et au message d’erreur
réseau du navigateur. Les demandes qui contiennent des filtres structurés
conservent la langue choisie. Les termes techniques des QVD gardent leur
orthographe. Qwen sélectionne des phrases françaises vérifiées avant la
traduction. Les définitions relues de la DMS et des ATI dépendent de
preuves documentaires. Si la traduction libre échoue aux contrôles de langue
ou de nombres, un message localisé renvoie vers les originaux français.

Les essais locaux des trois parcours, leurs questions exactes, les captures,
les PDF et les sorties de tests sont dans
`artifacts/phase8-ui-pdf-2/langues/verification.md` et son dossier (hors Git).
Pour rejouer les tests depuis un second terminal avec Node 24 et Python 3.12 :

```sh
./.venv/bin/python -m pytest -q --cov
npm run test:coverage
```

### Soutenance — routage des comparaisons multilingues sur 8023

Avec le serveur précédent, ouvrir [l’interface locale](http://127.0.0.1:8023/)
et forcer l’actualisation dans Chromium sur Mac avec Cmd + Maj + R.
Choisir **Question documentaire** ou **Analyse intermodules → Votre question**.
Envoyer séparément ces questions avec le menu en français ou en espagnol.

1. Muéstrame las llegadas internacionales en Marrakech en 2025 desde Francia.
2. Compara las llegadas de turistas internacionales (ATI) en Fez en enero de 2025 con enero de 2024.

Les huit essais Chromium ont utilisé la route chiffrée. Le premier résultat
affiche une courbe de douze mois et 17 423 arrivées. Le second compare
5 273 à 4 976 arrivées à Fès, tous marchés, soit +297 et +5,9686 %.
Les deux calculs utilisent le champ `ati` de `performance.qvd`.
La normalisation traite les espaces de copie et reconnaît les comparaisons
avec deux périodes explicites. Une référence ambiguë ou un filtre inconnu
reste soumis à clarification. Les questions, captures et preuves locales
sont dans `artifacts/phase8-ui-pdf-2/routage/verification.md` (hors Git).

Pour rejouer les tests de routage, exécuter
`./.venv/bin/python -m pytest -q tests/test_chat.py`.

## Phase 8.1 — Qualité et autorisation de livraison

### Vérifier localement

Depuis la racine avec Python 3.12, Node 24 et les QVD du projet. Sur un
clone neuf, installer les dépendances web avec `npm ci`. La dernière
commande nécessite [actionlint](https://github.com/rhysd/actionlint) (1.7.9 testé).

```sh
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m black --check .
python -m pytest -q --cov --cov-report=term-missing --cov-report=xml:coverage.xml
npm run test:coverage
actionlint .github/workflows/*.yml
```

Ruff vérifie les imports, les erreurs Python et les pièges courants.
Black est le seul formateur. Utiliser `python -m black .` pour appliquer
le formatage, puis relire le diff. Les deux outils ciblent Python 3.12 et
100 caractères par ligne. Leurs versions sont fixées dans `requirements-dev.txt`.

### Chemin du workflow

```text
PR / push main / demande manuelle
  → Ruff → Black → Pytest et XML → tests web et LCOV
  → contrôle des rapports et paramètres Sonar → scan et Quality Gate
  → fin de la CI, sauf demande de livraison autorisée
      → demo-azure → OIDC → contrôles Azure → essais locaux des images
      → publication ACR par SHA → révision par digests → vérifications HTTPS
```

Les artefacts `couverture-python` et `couverture-javascript` sont conservés.
Le scanner attend le verdict pendant 300 secondes au maximum. Un échec,
une configuration Sonar incomplète ou un rapport vide bloque la livraison.
Le périmètre reste défini par `sonar-project.properties`.

### Historique de la migration du verrou en phase 8.1

Les étapes ci-dessous décrivent une transition déjà réalisée. Ne pas les rejouer.
Pour une nouvelle qualification, suivre le guide de la phase 8.5.

1. Vérifier le diff de la PR et les exécutions en cours. L’ancienne version
   sur `main` à `194431a` teste **false**. Ne pas passer la variable à
   `false` pendant que cette version peut être lancée. Ne pas relancer
   les anciens workflows. La valeur observée était `true`.
2. Après accord et réussite des contrôles, fusionner la PR contenant le
   nouveau workflow. Le push de fusion exécute la CI seule, même avec
   `true`. Vérifier dans Actions que `qualite` réussit et que
   `deploiement` est ignoré. Une demande manuelle avec `deploy_sha`
   vide sert aussi à tester la CI seule.
3. Après vérification et autorisation distincte, laisser le CD désactivé
   en retirant la variable de dépôt, en vérifiant qu’aucune valeur héritée
   ne la remplace. Une valeur absente bloque aussi l’ancienne condition
   inversée. Avec la nouvelle version, `false` désactive également le CD.
4. Avant une future livraison, protéger `main`, exiger le contrôle
   `qualite` et configurer une revue obligatoire sur `demo-azure` si
   disponible. La confirmation du SHA par la personne qui lance le workflow
   ne garantit pas une seconde approbation indépendante.

Pour une livraison explicitement approuvée, la variable de dépôt doit
valoir exactement `true`. Dans Actions, lancer une **nouvelle** exécution
manuelle de Qualité sur `main` avec son SHA complet dans `deploy_sha`.
Le workflow compare la saisie au SHA de cette exécution après le Quality
Gate. Une relance ou une autre branche ne permet aucune livraison.
La comparaison stricte dans Bash complète les
[comparaisons GitHub insensibles à la casse](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions).

**Historique du smoke test.** En phase 8.1, la question sur la croissance
des ATI échouait malgré un extrait pertinent. La phase 8.2 traite la sortie
JSON tronquée et le smoke test passe sur le Mac. Il reste obligatoire
dans `deployment/test-local.sh` avant publication.

## Phase 8.2 · Évaluation continue du RAG

Depuis la racine avec Python 3.12, les QVD du dépôt et une instance
Ollama locale sur `127.0.0.1:11434`. Vérifier avec `ollama list` la
présence de `embeddinggemma:300m` et `qwen2.5:3b`. Utiliser `ollama pull`
uniquement pour les modèles absents.

```sh
source .venv/bin/activate
python -m pip install -r requirements-eval.txt
python -m evaluation.controles
python -m evaluation.runner --ct --top-k 3 5
mlflow ui --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5001
```

Le premier contrôle fonctionne sans Ollama avec `requirements.txt`. La
campagne réelle reconstruit son index par lot dans `artifacts/ct/` et
ajoute deux runs à **ONMT IA Touriste - CT 8.2** dans [MLflow local](http://127.0.0.1:5001).
Conserver ensemble `mlflow.db` et `mlruns/`. Les modèles restent préentraînés.

Sur PR, le workflow **Évaluation continue du RAG** lance uniquement le
contrôle rapide. Dans Actions, cocher `campagne` au lancement manuel
pour ajouter le passage RAGAS réel. Aucun accès Azure dans ce workflow.
Voir [résultats, seuils et captures](docs/phase8/evaluation-8.2.md).

### Reproduire le réglage CPU de GitHub Actions

Avec les mêmes prérequis, lancer depuis la racine du dépôt dans le venv actif.

```sh
python -m pytest -q tests/test_ct_cpu.py
python -u -m evaluation.runner --ct --top-k 3 5 --judge-timeout 180
```

Le délai de lecture porte sur chaque génération du juge. Sans option,
il reste à 45 s. Les embeddings gardent 45 s et le chat CT local 75 s.
Les fichiers `chat_3.json` et `chat_5.json` enregistrent la progression.
Seul `comparaison.json` contient le bilan apparié final.

Après publication autorisée de la correction, lancer une **nouvelle**
exécution de `ct.yml` sur la référence corrigée avec `campagne=true`.
Une relance de l’ancienne exécution reprendrait son code. Vérifier le SHA,
les scores appariés, les erreurs et les artefacts dans Actions.
Voir le [diagnostic de la campagne échouée](docs/phase8/preuves-8.2/github-50671998026/README.md).

## Phase 8.3 · Performance locale avec Apache JMeter

Depuis la racine, utiliser le venv Python 3.12 du projet, Java et Apache
JMeter 5.6.3. Adapter `JMETER_HOME` si nécessaire. Les trois premières
commandes de mesure simulent le modèle et la recherche. La quatrième
nécessite Ollama sur `127.0.0.1:11434` avec `embeddinggemma:300m` et
`qwen2.5:3b`. Lancer chaque profil dans son propre processus.

```sh
source .venv/bin/activate
export JMETER_HOME="$HOME/Downloads/apache-jmeter"
python -m load_tests.jmeter.runner validation
python -m load_tests.jmeter.runner charge
python -m load_tests.jmeter.runner stress
python -m load_tests.jmeter.runner ollama
```

Le lanceur démarre puis arrête son propre FastAPI sur un port temporaire
de `127.0.0.1`. Aucune URL à fournir. Il refuse un environnement de démo
protégée. Options `--vus`, `--loops`, `--ramp` (secondes). Les plafonds sont
de 6 utilisateurs × 5 cycles en simulation et 1 × 4 avec Ollama.
Chaque cycle réalise quatre requêtes, dont trois POST. Le profil réel
reconstruit un index temporaire avant le chronométrage.

Ouvrir `html/index.html` dans le dossier affiché sous
`artifacts/jmeter/<horodatage UTC>/<profil>/`. Le JTL, le journal JMeter
et la configuration restent à côté du tableau de bord. Pour reconstruire
le rapport Ollama depuis les preuves, choisir un dossier de sortie neuf.

```sh
java -Djava.awt.headless=true -jar "$JMETER_HOME/bin/ApacheJMeter.jar" \
  -g docs/phase8/preuves-8.3/ollama.jtl -o artifacts/jmeter/rapport-ollama \
  -j artifacts/jmeter/regeneration.log -Jjmeter.reportgenerator.overall_granularity=1000
```

Le [workflow JMeter](.github/workflows/jmeter.yml) lance la validation
sur PR. Pour les quatre profils, sélectionner **Run workflow** puis
`complet` sur la branche publiée. Chaque job archive ses résultats dans
`jmeter-<profil>-<sha>`, y compris après un échec de contrôle.
Voir les [mesures, captures et limites](docs/phase8/performance-8.3.md).

### Diagnostic du profil Ollama sur CPU

Le profil utilise toujours le port local 11434 par défaut. Pour reproduire
le test avec un conteneur Ollama 0.13.5 déjà démarré sur le port local
11485, avec les deux modèles installés, exécuter dans le venv actif

```sh
python -m load_tests.jmeter.runner ollama --ollama-port 11485
```

Consulter `resultats.jtl`, `fastapi.log` et `jmeter.log` dans le dossier
affiché. Une réponse DMS marquée `repli` restitue la formule citée depuis
le corpus lorsque Qwen a renvoyé des citations valides avec un texte vide.
Le workflow signale alors ce repli. Le contrôle des refus reste bloquant.
Voir les [preuves avant et après correction](docs/phase8/preuves-8.3/github-50688356232/README.md).

## Phase 8.4 — Supervision locale

Docker Desktop, Python 3.12 dans `.venv`, Java et JMeter 5.6.3 sont requis pour
rejouer la campagne. Vérifier que `embeddinggemma:300m` et `qwen2.5:3b`
sont déjà dans `~/.ollama/models` (voir les commandes `ollama pull` plus haut).
Depuis la racine du projet, lancer la pile indépendante de la démo Azure.

```sh
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
docker compose -f monitoring/compose.yaml up -d --build --wait --wait-timeout 180
curl -fsS http://127.0.0.1:8084/health
export JMETER_HOME="$HOME/Downloads/apache-jmeter"
# Laisser passer deux collectes Prometheus.
sleep 10
python -m monitoring.traffic
```

Ouvrir [Grafana](http://127.0.0.1:3000/d/onmt-app/),
[Prometheus](http://127.0.0.1:9090/targets) et
[les métriques FastAPI](http://127.0.0.1:8084/metrics).
Le [guide de supervision](docs/phase8/monitoring-8.4.md) contient le schéma, les alertes,
les captures et les résultats. Pour arrêter en conservant les volumes, utiliser

```sh
docker compose -f monitoring/compose.yaml down
```

## Phase 8.5 — Qualification avant livraison

[Procédure, résultats et limites](docs/phase8/integration-8.5.md) · [Preuves](docs/phase8/preuves-8.5) · [Retour arrière](docs/phase8/rollback.md)

La CI ordinaire reste sans livraison. Sur le SHA à qualifier, lancer manuellement
**Qualité Python et SonarQube Cloud**, cocher `qualifier`, laisser `deploy_sha`
vide et conserver `AZURE_DEPLOY_ENABLED=false`. Cette exécution rejoue les contrôles
sur le même SHA, sans connexion Azure. Le job `deploiement` doit rester ignoré.

Pour reproduire la recette sur le Mac avec Ollama et les deux modèles déjà installés,
JMeter 5.6.3, k6 2.4.0 et les dépendances de développement et d’évaluation, utiliser
la racine du dépôt et un dossier d’index local dédié.

```sh
source .venv/bin/activate
export ONMT_OLLAMA_URL=http://127.0.0.1:11434
export ONMT_INDEX_DIR="$PWD/artifacts/index-recette"
export JMETER_HOME="$HOME/Downloads/apache-jmeter"
python -m ruff check .
python -m black --check .
python -m pytest -q --cov --cov-report=term-missing --cov-report=xml:coverage.xml
npm run test:coverage
python -m evaluation.controles
python -u -m evaluation.runner --ct --top-k 3 5 --judge-timeout 180
python -m app.rag indexer
python -m deployment.check_journeys
python -m deployment.diagnose_drafts
for profil in validation charge stress ollama; do
  python -m load_tests.jmeter.runner "$profil" || break
done
bash deployment/check-k6.sh
mlflow ui --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5001
```

Les contrôles de performance utilisent uniquement la boucle locale. Le guide
précise la différence entre le smoke mixte du Mac et le contrôle bloquant
`bash deployment/test-local.sh --amd64` sur un runner Linux amd64.
