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
