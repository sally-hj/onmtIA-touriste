# ONMT IA Touriste

**Assistant multilingue d’analyse touristique · Prototype académique · Données synthétiques**

[Accéder à la démonstration Azure](https://ca-onmt-ai.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io/) · [Rapport final PDF](docs/soutenance/phase-8.6/Rapport_Final_ONMT_IA_Touriste.pdf) · [Rapport Word](docs/soutenance/phase-8.6/Rapport_Final_ONMT_IA_Touriste.docx) · [Rapport touristique exemple](docs/soutenance/rapport-touristique.pdf)

## Quel problème résout l’assistant ?

Pour comparer les arrivées, les sièges aériens et les dépenses d’une destination, il faut rapprocher trois tables, aligner leurs périodes et connaître les conventions de calcul. L’assistant réunit ces opérations dans une conversation. Il permet de retrouver une définition, de vérifier chaque chiffre puis de partager une synthèse en PDF. Les données de démonstration ne décrivent pas les performances réelles du tourisme marocain.

## Découvrir les trois parcours

| Question documentaire | Analyse intermodules | Rapport |
| --- | --- | --- |
| [![Réponse et citation](docs/phase8/qualification-8.5/fr-documentaire.png)](docs/phase8/qualification-8.5/fr-documentaire.png) | [![Indicateurs et graphiques](docs/phase8/qualification-8.5/fr-analyse.png)](docs/phase8/qualification-8.5/fr-analyse.png) | [![Note de synthèse](docs/phase8/qualification-8.5/fr-rapport.png)](docs/phase8/qualification-8.5/fr-rapport.png) |
| Retrouver une formule et ouvrir l’extrait original. | Choisir une période, une destination et un marché. Consulter les KPI, leurs unités et leurs sources. | Comparer deux périodes, lire les faits saillants et télécharger le PDF. |

Captures locales de la phase 8.1, agrandissables par clic. Chaque parcours conserve ses échanges pendant la session de la page. Le rechargement efface cet historique.

### Accès à la démonstration

Utiliser le lien HTTPS ci-dessus et les identifiants de démonstration transmis séparément. Une première ouverture peut prendre du temps après l’arrêt des répliques. En cas de réponse HTTP 429, attendre une minute. La limite de 12 requêtes POST par minute est partagée par les utilisateurs de la réplique. Ne saisir aucune donnée personnelle.

**Version finale du 22 décembre 2026.** Green `ca-onmt-ai--s31e50e24-59-1` reçoit 100 % du trafic. Blue `ca-onmt-ai--s9481ef1d-29-1` demeure active à 0 %. Les deux révisions étaient saines lors de la dernière lecture à 20 h 22 UTC. Le rapport de phase 8.6 remplace celui de phase 7, conservé comme archive.

[Démo de cinq minutes](docs/soutenance/phase-8.6/Demo_5_minutes.md) · [Bascule et rollback](docs/soutenance/phase-8.6/Bascule_et_rollback.md) · [Figures haute résolution](docs/soutenance/phase-8.6/figures/) · [Preuves](docs/soutenance/phase-8.6/preuves/)

### Questions à essayer

Les [douze questions de recette](docs/soutenance/phase-8.6/preuves/green.txt) ont été vérifiées sur Green depuis GitHub Actions. Les six variantes suivantes donnent **1 261 arrivées** en août 2025 pour Marrakech et le marché France, champ `ati` de `performance.qvd`.

| Langue | Question vérifiée |
| --- | --- |
| Français | Combien d’ATI à Marrakech en août 2025 pour la France ? |
| Arabe | كم عدد الوافدين الدوليين في مراكش في أغسطس ٢٠٢٥ من فرنسا؟ |
| Darija | شحال من وافد دولي فمراكش فغشت ٢٠٢٥ من فرنسا؟ |
| Anglais | How many international arrivals in Marrakech in August 2025 from France? |
| Espagnol | ¿Cuántas llegadas internacionales hubo en Marrakech en agosto de 2025 desde Francia? |
| Turc | Ağustos 2025 döneminde Marakeş için Fransa pazarından kaç uluslararası varış? |

Pour vérifier une formule, saisir « Comment calcule-t-on la durée moyenne de séjour (DMS) ? ». La citation attendue est [formules.md#dms](data/corpus/formules.md). Pour un rapport, sélectionner Marrakech, France, août 2025 et comparer avec août 2024. Les arrivées passent de 1 996 à 1 261, soit 735 de moins. Cette différence ne suffit pas à établir une cause.

## Architecture et traçabilité

| Composant | Rôle |
| --- | --- |
| HTML, CSS, JavaScript | Interface responsive, écriture de droite à gauche, graphiques et téléchargement. |
| FastAPI et Pydantic | Service HTTP, validation des entrées et routage de `POST /chat`. |
| LangChain, EmbeddingGemma 300M, Chroma | Indexation des fragments, représentation vectorielle et recherche par proximité. |
| Ollama et Qwen 2.5 3B | Exécution locale des modèles et rédaction à partir des preuves retenues. |
| PyQvd et Python | Lecture des QVD, validation des jointures et calcul des indicateurs. |
| Générateur PDF côté serveur | Production du rapport à partir des sélections validées via `POST /rapport.pdf`. |

**Parcours documentaire.** Les sections Markdown du [corpus](data/corpus) sont découpées en fragments identifiés par fichier et section. Le même modèle transforme la question et les fragments en vecteurs. Chroma retourne les passages proches. Après filtrage par distance, Qwen reçoit les passages retenus. Le système vérifie les citations, distingue la traduction du texte original et peut refuser une réponse insuffisamment étayée.

**Parcours chiffré.** Les [trois tables](data/DICTIONNAIRE.md) couvrent 36 mois de 2024 à 2026, quatre destinations et cinq marchés. La clé commune est `(mois, destination, marche)`. Un doublon peut multiplier les lignes lors de la jointure. Performance fournit les arrivées et nuitées, Commercial les sièges et Finance le budget engagé en MAD. Python calcule la DMS en divisant le total des nuitées par le total des arrivées. Les filtres, champs, unités et formules accompagnent le résultat. Les demandes ambiguës, les données absentes et les divisions par zéro sont signalées. Si le brouillon du modèle ne respecte pas les preuves, Python restitue les résultats directement.

## Démarrage local

Prévoir Python 3.12, Git et Ollama. Depuis la racine du dépôt, sous macOS ou Linux, démarrer `ollama serve` dans un autre terminal si le service est arrêté. Les QVD synthétiques sont fournis.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
ollama pull embeddinggemma:300m
ollama pull qwen2.5:3b
export ONMT_OLLAMA_URL=http://127.0.0.1:11434
python -m app.rag indexer
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Ouvrir [l’interface](http://127.0.0.1:8000/) ou [la documentation API](http://127.0.0.1:8000/docs). Dans un autre terminal, vérifier la santé et demander un KPI.

```sh
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/chat -H 'Content-Type: application/json' \
  -d '{"question":"Combien d’ATI à Agadir en juillet 2025 ?"}'
```

Le test de santé attend `{"status":"ok"}`. Le KPI attendu est de 7 065 arrivées tous marchés. Arrêter Uvicorn avec Ctrl+C. Pour recréer volontairement les données dans une copie de travail, exécuter `python -m app.generate_data`.

## Du commit à la supervision

```mermaid
flowchart TD
  A[PR ou main] --> B[CI · Ruff et Black]
  B --> C[Pytest XML et JavaScript LCOV]
  C --> D[SonarQube Cloud · Quality Gate]
  M[Qualification manuelle du SHA] --> B
  D -->|Campagne complète| E[CT · RAGAS et MLflow]
  D -->|Campagne complète| F[Performance · JMeter et k6]
  D -->|Campagne complète| G[Recette · langues, PDF et supervision]
  E --> H[Contrôle des preuves du même SHA]
  F --> H
  G --> H
  H -->|Qualification seule| I[Docker amd64 et smoke local]
  H -->|main et autorisation explicite| J[CD · OIDC, rollback, Docker, ACR]
  J --> K[Blue 100 % · Green 0 %]
  K --> L[Recette HTTPS sur Green]
  L --> N[CM · Prometheus et Grafana temporaires]
  N --> O[Décision humaine]
  O -->|Accord séparé| P[Green 100 % · Blue 0 %]
  P --> Q[Contrôles du domaine principal]
```

[Workflow principal](.github/workflows/qualite.yml) · [Évaluation](.github/workflows/ct.yml) · [JMeter](.github/workflows/jmeter.yml) · [Recette](.github/workflows/recette.yml)

La CI sur PR exécute aussi les contrôles rapides de données et de performance. La campagne complète évalue des modèles préentraînés. Aucun poids du modèle n’est modifié. Une livraison requiert une exécution manuelle, la tête exacte de `main`, les preuves de qualification du code livré et une activation explicite.

## Résultats et limites

Le [run 51103959547](https://github.com/sally-hj/onmtIA-touriste/actions/runs/51103959547) a qualifié et publié les images de `105e123` avant un échec de préparation de Chromium. Après correction, la [CI de main](https://github.com/sally-hj/onmtIA-touriste/actions/runs/51148554166) et la [livraison Green](https://github.com/sally-hj/onmtIA-touriste/actions/runs/51149132765) ont réussi sur `31e50e2`. Les images ont été relues par digest sans reconstruction. Les temps de performance ci-dessous sont ceux des runners, pas des mesures de charge Azure.

| Contexte | Observation |
| --- | --- |
| CI du SHA de livraison | 247 tests Python réussis, 4 ignorés et 12 tests web réussis. Couverture Python de 96 % et 99,31 % des lignes de chat.js. Les quatre tests du juge avaient réussi dans le job CT source. |
| [SonarQube Cloud](https://sonarcloud.io/dashboard?id=sally-hj_onmtIA-touriste) | Quality Gate réussi. Mesures globales du 22 décembre sur main, couverture 96,1 %, duplication 0 %, sécurité C. Un signalement S8707 sur le répertoire de sortie du générateur reste à examiner. |
| JMeter · 105e123 | 160 requêtes simulées et 16 avec Ollama, aucun échec. p95 global du profil réel de 21,976 s. |
| k6 · 105e123 | 201 requêtes simulées et 15 réelles, aucune erreur HTTP ou de contenu. |
| Recette Green | Six langues, citations, sélection chiffrée, comparaison, historique, graphiques, PDF et sonde Prometheus via Grafana validés. |
| [URL principale après promotion](docs/soutenance/phase-8.6/preuves/bascule.txt) | Santé 200, accès 401 puis 200, citation formules.md#croissance, 7 065 arrivées à Agadir, PDF valide et métriques protégées. |

[Résultats RAGAS et identifiants MLflow](docs/soutenance/phase-8.6/preuves/comparaison.json) · 21 cas par configuration, Qwen 2.5 3B comme juge et rédacteur.

| top_k | Fidélité | Pertinence | Précision des contextes | Citations | KPI | Abstentions attendues |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 0,667 | 0,623 | 0,979 | 3/8 | 8/8 | 5/5 |
| 5 | 0,667 | 0,623 | 0,962 | 3/8 | 8/8 | 5/5 |

Seules trois réponses documentaires ont reçu une note de fidélité et de pertinence. Les huit questions ont servi à évaluer la précision des contextes. Un extrait pertinent ne garantit donc pas une réponse. Le petit échantillon et le recours au même modèle pour rédiger et juger limitent l’interprétation.

## Reproduire les contrôles

Avec l’environnement Python activé et Node.js 24 installé, lancer les commandes suivantes. Les dépendances d’évaluation permettent d’exécuter aussi les tests du juge.

```sh
python -m pip install -r requirements-eval.txt
python -m ruff check .
python -m black --check .
python -m pytest -q --cov --cov-report=term-missing --cov-report=xml:coverage.xml
npm ci
npm run test:coverage
```

<a id="phase-82--évaluation-continue-du-rag"></a>

### Évaluation continue

Avec Ollama local et les deux modèles chargés, consulter le [protocole](docs/phase8/evaluation-8.2.md), puis lancer la campagne et ouvrir [MLflow](http://127.0.0.1:5001).

```sh
python -m evaluation.controles
python -u -m evaluation.runner --ct --top-k 3 5 --judge-timeout 180
mlflow ui --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5001
```

<a id="phase-83--performance-locale-avec-apache-jmeter"></a>

### Performance locale

Suivre le [guide JMeter](docs/phase8/performance-8.3.md) pour Java et JMeter. Définir `JMETER_HOME` vers l’installation locale. Réserver les essais de charge à la boucle locale.

```sh
python -m load_tests.jmeter.runner validation
python -m load_tests.jmeter.runner ollama
bash deployment/check-k6.sh
```

<a id="phase-84--supervision-locale"></a>

### Supervision locale

Avec Docker Compose, ouvrir [Prometheus](http://127.0.0.1:9090) et [Grafana](http://127.0.0.1:3000). Le [tableau local](docs/phase8/monitoring-8.4.md) autorise la lecture anonyme sur la boucle locale. Ne pas le rendre public.

```sh
docker compose -f monitoring/compose.yaml up -d --build --wait --wait-timeout 180
docker compose -f monitoring/compose.yaml down
```

<a id="phase-85--qualification-avant-livraison"></a>

## Sécurité et retour arrière

- Conserver `AZURE_DEPLOY_ENABLED=false` hors autorisation. La qualification seule utilise `qualifier=true` et un SHA de livraison vide. Consultez le [dossier d’intégration](docs/phase8/integration-8.5.md) pour les essais antérieurs.
- La gestion Azure utilise OIDC. Les jetons ACR de publication et de lecture sont séparés et limités aux deux dépôts. Les secrets sont injectés côté serveur. Garder les identifiants hors des questions, journaux et captures.
- Le [plan Blue-Green](docs/phase8/blue-green.md) fixe le trafic sur Blue avant de créer Green. Une URL de révision à 0 % reste accessible directement et exige une authentification. Une validation réussie ne transfère aucun trafic.
- Avant bascule, un échec laisse Blue en service. Après bascule, un retour autorisé rétablit 100 % sur Blue, puis contrôle la santé, l’authentification et les preuves. Conserver les deux révisions et [les images de secours](deployment/rollback.json).
- Pour la version distante, le runner a utilisé une fenêtre courte de collecte HTTPS et un Grafana authentifié. Hors fenêtre, utiliser les métriques de plateforme pour ne pas maintenir une réplique éveillée.

[Livrables de soutenance](docs/soutenance/) · [Historique technique des phases précédentes](https://github.com/sally-hj/onmtIA-touriste/blob/1ba0b7bc09a0652cc5b26976401a9f079aaf3dbd/README.md)

### Historique de la reprise du 22 décembre

Cette reprise est terminée. Ne pas la rejouer sur les deux révisions actives. Pour une intervention, suivre la [procédure à jour](docs/soutenance/phase-8.6/Bascule_et_rollback.md).

Pour le [run 51103959547](https://github.com/sally-hj/onmtIA-touriste/actions/runs/51103959547), la préparation de Chromium a échoué après publication. La reprise manuelle `reprendre_51103959547` exige le SHA complet de main et le verrou autorisé. Elle vérifie les résultats de qualification, les deux digests des journaux et l’identité des fichiers Git depuis `105e123` hors README et workflow principal. Toute différence applicative bloque la reprise. La CI reste obligatoire. Le runner relit les images par digest avec le compte de lecture, sans reconstruction ni publication. La recette de Green reste obligatoire à 0 % de trafic.
