# Phase 8.4 — Supervision de l’application

[Commandes de démarrage et d’arrêt](../../README.md#phase-84--supervision-locale) · [Tableau de bord JSON](../../monitoring/grafana/dashboards/onmt.json) · [Alertes](../../monitoring/alerts.yml)

## Chemin des données

```mermaid
flowchart LR
  U["Navigateur et JMeter"] -->|"127.0.0.1:8084"| A["FastAPI"]
  A -->|"Calculs Python"| Q["QVD"]
  A -->|"Recherche"| C["Chroma"]
  A -->|"Embeddings et génération"| O["Ollama interne"]
  A --> R["Rendu PDF"]
  P["Prometheus · 9090"] -->|"GET /metrics toutes les 5 s"| A
  P --> L["5 règles locales"]
  G["Grafana · 3000"] -->|"PromQL"| P
```

[Compose](../../monitoring/compose.yaml) reprend le Dockerfile FastAPI sous le tag
`monitoring-8.4`. La base Python 3.12 résolue pendant le test avait le digest
`sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2`.
Ollama 0.13.5 lit les modèles de l’hôte en lecture seule. L’API partage son espace
réseau. Prometheus 3.5.1 collecte donc FastAPI sur `ollama:8000`. Le port du modèle
reste interne. Grafana 12.3.3 charge automatiquement la source et le tableau.
Les volumes conservent Chroma, les séries Prometheus (7 jours) et Grafana.
Le démarrage réindexe le corpus. Éviter `down -v` pour garder ces volumes.

Les ports publiés sont liés à 127.0.0.1. La démo locale ne requiert pas de mot de
passe, Grafana autorise la consultation anonyme. Ne pas publier cette configuration.
Dans l’application protégée, la garde de démo couvre aussi `/metrics`.
[Le collecteur](../../app/monitoring.py) conserve des catégories bornées par route,
classe HTTP, parcours, statut et issue. Les questions, extraits, exceptions,
filtres, en-têtes et adresses des utilisateurs ne sont jamais des labels.

## Preuves locales du 21 décembre 2026, heures UTC

Docker Desktop sur Mac, conteneurs Linux, Ollama réel sur CPU, Qwen 2.5 3B
(`cd232a7a8d59`) et EmbeddingGemma 300M (`d1a9ad04c642`).
Le [pilote local](../../monitoring/traffic.py) appelle trois fois le chat
avant de rejouer le [plan JMeter](../../load_tests/jmeter/onmt.jmx) intact.
Il impose la boucle locale et reprend les contrôles du profil Ollama.

| Question hors JMeter | Parcours | Résultat |
|---|---|---|
| Combien de nuitées à Agadir ? | Chiffré | Clarification |
| Quelle est la température à la surface de Neptune ? | Documentaire | Refus |
| Combien d’ATI à Agadir en janvier 2027 ? | Chiffré | Sans données |

**JMeter 5.6.3**, de 19 h 22 min 25 s à 19 h 23 min 40 s, un utilisateur,
quatre cycles, 16 réponses HTTP 200 et toutes les assertions réussies.
Les durées ci-dessous sont mesurées côté client dans le [JTL](preuves-8.4/ollama.jtl).

| Scénario | Requêtes | Moyenne | p95 | Échecs |
|---|---:|---:|---:|---:|
| Santé | 4 | 5,25 ms | 16 ms | 0 |
| DMS documentaire | 4 | 9 603,25 ms | 10 005 ms | 0 |
| Intermodules | 4 | 8 852,25 ms | 8 929 ms | 0 |
| PDF | 4 | 115,25 ms | 131 ms | 0 |
| Ensemble | 16 | 4 644 ms | 10 005 ms | 0 |

Les [lignes JMeter](preuves-8.4/redaction.txt) confirment **8 replis sur 8 réponses**,
dont quatre DMS avec citation `formules.md#dms`. La réussite des assertions valide
les réponses métier, sans garantir une rédaction directe de Qwen. Prometheus mesure
8 appels au modèle de texte en 72,37 s cumulées et 4 rendus PDF en 0,413 s cumulée.
Le rendu PDF exclut le recalcul des KPI et le transfert. Le chronomètre du chat
couvre le moteur, celui d’Ollama mesure chaque invocation de génération, hors embeddings.

| Capture réelle de Grafana | HTTP cumulés | Documentaire | Chiffré | PDF | Part cumulée des erreurs |
|---|---:|---:|---:|---:|---:|
| [Avant le trafic](preuves-8.4/avant.png) | 12 | 0 | 0 | 0 | 0 % |
| [Après JMeter](preuves-8.4/jmeter.png) | 39 | 5 | 6 | 4 | 0 % |
| [Après le test d’alertes](preuves-8.4/retablissement.png) | 48 | 5 | 6 | 4 | 12,5 % |

Le compteur HTTP inclut les sondes de santé Docker, la page et les contrôles
d’identité de l’API. Il ignore les collectes. Les six erreurs 422 provoquées après
JMeter expliquent les 12,5 % (6/48). Les 15 panneaux correspondent à l’export
Grafana local, hors identifiant interne et version du tableau. Les [24 requêtes](preuves-8.4/panneaux.json)
ont toutes produit des valeurs finies sur la période de test, vérifiées au pas de 5 s.
Dans Grafana, sélectionner le 21 décembre 2026 de 19:21:40 à 19:24:50 UTC
tant que les séries sont conservées. Au repos, les durées sans observations restent vides.

## Alertes et contrôles

Les [états relevés](preuves-8.4/alertes.jsonl) viennent de l’API Prometheus.
Après six POST invalides, `OnmtRequetesInvalides` était en alerte à 19:24:04.
Une pause du seul conteneur FastAPI a déclenché `OnmtApiIndisponible`
à 19:24:34. Après reprise, `/health` a renvoyé `{"status":"ok"}` et aucune
alerte ne restait active à 19:24:48. Pour rejouer sur cette pile locale uniquement,
attendre une minute de collecte puis ouvrir [les alertes](http://127.0.0.1:9090/alerts).

```sh
python -m monitoring.traffic --test-alerte
# Attendre l’état « firing » de la première règle avant la pause locale.
(
  trap 'docker compose -f monitoring/compose.yaml unpause api' EXIT
  docker compose -f monitoring/compose.yaml pause api && sleep 38
)
curl -fsS http://127.0.0.1:8084/health
```

Les seuils locaux signalent une collecte perdue pendant 20 s, au moins 5 réponses
4xx du chat en 1 min ou 2 réponses 5xx en 2 min pendant 10 s, un échec de rendu
PDF en 2 min ou un p95 du chat supérieur à 30 s pendant 1 min sur au moins
10 observations en 5 min. Ces valeurs filtrent les incidents isolés et les faibles
volumes. Les trois derniers types d’incident (5xx, PDF, lenteur) ont uniquement été
testés sur séries artificielles isolées avec `promtool`. Aucune notification externe.

```sh
docker compose -f monitoring/compose.yaml exec -T prometheus promtool check config /etc/prometheus/prometheus.yml
docker run --rm --network none -v "$PWD/monitoring:/etc/prometheus:ro" --entrypoint /bin/promtool prom/prometheus:v3.5.1 test rules /etc/prometheus/alerts.test.yml
python -m ruff check .
python -m black --check .
python -m pytest -q --cov --cov-report=term-missing --cov-report=xml:coverage.xml
npm run test:coverage
```

Ruff et Black réussis. Pytest a validé 214 tests, dont 8 nouveaux,
avec 96 % de couverture des lignes de l’application et 100 % de `app/monitoring.py`.
Les 12 tests web ont réussi, avec 99,31 % des lignes de `chat.js` couvertes.
Les sorties locales sont dans `artifacts/monitoring/`, `coverage.xml` et `coverage/lcov.info`.

## Limites et adaptation future à Azure

Les compteurs repartent de zéro avec le processus unique. Le CPU et la mémoire
résidente concernent Python sur Linux, hors Ollama. La série `up` indique le succès
de la collecte. Elle ne prouve pas qu’une réponse métier est correcte. Le p95
Grafana est interpolé à partir des histogrammes sur une minute. Les quatre mesures
par scénario ne permettent pas d’estimer solidement les extrêmes.

Pour une phase 8.5 éventuelle, garder la collecte privée, authentifier le collecteur
et restreindre Grafana par rôle. Agréger les compteurs par réplique et distinguer
une mise à zéro volontaire d’une panne grâce à l’état des répliques. Éviter une
sonde publique périodique qui maintiendrait l’application active. Évaluer le coût
de la rétention et des notifications avant activation. Aucune modification Azure.
