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
