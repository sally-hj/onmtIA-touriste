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
