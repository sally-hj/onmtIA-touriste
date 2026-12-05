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
