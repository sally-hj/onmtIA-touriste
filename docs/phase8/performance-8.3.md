# Performance locale · Apache JMeter · 20 décembre 2026

MacBook Air M5, 10 cœurs, 24 Go, macOS 26.6 arm64. Java Zulu 8u514,
JMeter 5.6.3 en ligne de commande et Python 3.12.16. Base Git
`8837c6ed0a96d4f0b921f40009b55e2c3fd423ba` avec le banc de test local.
Un serveur Uvicorn par essai. [Commandes du projet](../../README.md#phase-83--performance-locale-avec-apache-jmeter).

## Mesures

Les temps sont en millisecondes. Le débit en requêtes par seconde vient de la
ligne **Total** du tableau HTML. Chaque requête doit satisfaire l’assertion
HTTP et métier. Un seul échec ou un volume incorrect fait échouer le lanceur.

| Profil | VU × cycles | Requêtes | Moyenne | Médiane | p90 | p95 | p99 | Débit | Erreur | Assertions réussies |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Validation simulée | 1 × 1 | 4 | 39,00 | 17 | 119 | 119 | 119 | 8,15 | 0 % | 4/4 |
| Charge simulée | 3 × 5 | 60 | 61,25 | 16,5 | 228,7 | 238,6 | 284 | 33,43 | 0 % | 60/60 |
| Stress simulé | 6 × 4 | 96 | 135,40 | 41 | 474,3 | 501,9 | 519 | 37,01 | 0 % | 96/96 |
| Ollama réel | 1 × 4 | 16 | 985,88 | 860 | 2 281,5 | 3 258 | 3 258 | 0,99 | 0 % | 16/16 |

### p95 par parcours

| Profil | Santé | Documentaire | Intermodules | PDF téléchargé |
|---|---:|---:|---:|---:|
| Validation | 23 | 3 | 11 | 119 |
| Charge | 38 | 36 | 91 | 284 |
| Stress | 96,25 | 92,25 | 158 | 518,75 |
| Ollama | 21 | 3 258 | 1 723 | 144 |

En passant de 3 à 6 utilisateurs simulés, le débit augmente d’environ
11 % et le p95 global double. Le PDF est le parcours le plus lent. La
charge monte sur une seconde et le stress démarre en rafale. Les fenêtres
mesurées de 1,795 et 2,594 secondes ne permettent pas d’estimer une capacité
soutenue ni d’établir un point de saturation.

Avec Ollama, la première réponse documentaire prend 3 258 ms, les trois
suivantes 1 863, 1 842 et 1 860 ms. Le premier appel intermodules prend
1 723 ms, les suivants 1 583, 1 577 et 1 576 ms. L’état initial du cache
du modèle est inconnu. Avec quatre observations par parcours, le p95 et
le p99 sont ici des maxima. Les requêtes du chat dépassent toutes le seuil
de frustration Apdex par défaut de 1 500 ms, malgré les réponses correctes.
L’Apdex global réel est 0,500. Les seuils JMeter restent inchangés.

## Ce que parcourt chaque utilisateur

1. `GET /health` vérifie le statut JSON `ok`.
2. `POST /chat` reçoit « Comment calcule-t-on la durée moyenne de séjour (DMS) ? ».
   Le test vérifie le routage, la formule et une citation du corpus sur la DMS.
3. `POST /chat` reçoit « Croise les ATI, les sièges et le budget engagé à
   Marrakech en août 2025 pour le marché France. » Les sommes Python après
   filtrage doivent donner 1 261 arrivées (`performance.qvd/ati`),
   3 003 sièges (`commercial.qvd/sieges`) et 340 416 MAD
   (`finance.qvd/budget_engage_mad`). L’assertion vérifie aussi les sources
   et les filtres. Le repli rédactionnel validé est admis. Les erreurs du
   fournisseur et les délais dépassés échouent.
4. `POST /rapport.pdf` génère une note pour la même sélection et télécharge
   la réponse complète. Le test contrôle le type MIME, la pièce jointe,
   l’en-tête PDF et la fin de fichier. Il ne contrôle pas la mise en page.

Le [plan](../../load_tests/jmeter/onmt.jmx) impose HTTP 200 et désactive les
redirections. Le [lanceur](../../load_tests/jmeter/runner.py) simule uniquement
la récupération du fragment DMS et le modèle pour les trois premiers profils.
Les lectures QVD, les calculs et le PDF restent réels. Le quatrième profil
utilise Chroma, EmbeddingGemma 300M et Qwen 2.5 3B via Ollama. Le PDF utilise
toujours les données calculées directement. Le serveur est local, sans garde
Azure, avec un budget indépendant par route. Les POST réels sont limités à 12.

Les questions reprennent celles de k6. Les essais de phase 5 employaient un
autre code, des paliers, des pauses et un mélange de routes différents,
sans génération PDF. Aucun gain ou recul chiffré entre outils n’est déduit.

## Preuves

Les rapports HTML sont restés locaux sous `artifacts/jmeter/`. Les quatre
tableaux ont été ouverts avec Chromium. Chaque JTL et son export statistique
sont également copiés ci-dessous pour permettre une reconstruction hors du Mac.

| Profil | Rapport HTML local | Preuves conservées |
|---|---|---|
| Validation | [HTML](../../artifacts/jmeter/20261220T214859909933Z/validation/html/index.html) | [Capture](preuves-8.3/validation.png) · [JTL](preuves-8.3/validation.jtl) · [JSON](preuves-8.3/validation.json) |
| Charge | [HTML](../../artifacts/jmeter/20261220T215125110938Z/charge/html/index.html) | [Capture](preuves-8.3/charge.png) · [JTL](preuves-8.3/charge.jtl) · [JSON](preuves-8.3/charge.json) |
| Stress | [HTML](../../artifacts/jmeter/20261220T215250535672Z/stress/html/index.html) | [Capture](preuves-8.3/stress.png) · [JTL](preuves-8.3/stress.jtl) · [JSON](preuves-8.3/stress.json) |
| Ollama | [HTML](../../artifacts/jmeter/20261220T215643928779Z/ollama/html/index.html) | [Capture](preuves-8.3/ollama.png) · [JTL](preuves-8.3/ollama.jtl) · [JSON](preuves-8.3/ollama.json) |

**Essais préliminaires exclus.** Le bac à sable a d’abord refusé l’ouverture
du port local, avant tout appel. Le premier essai simulé a ensuite été
interrompu après 1 531 échantillons enregistrés au lieu des quatre attendus.
Le JTL brut reste dans `artifacts/jmeter/20261220T214728296562Z/validation/resultats.jtl`.
La répétition infinie est désormais explicitement désactivée et un plafond côté
serveur empêche le dépassement du budget. Les [tests](../../tests/test_jmeter.py)
vérifient ces garde-fous et le rejet des résultats incorrects.

Les 189 tests Python et 12 tests JavaScript passent en local. Ruff, Black
et actionlint sont conformes. L’exécution du nouveau workflow sur GitHub reste
à vérifier après publication autorisée. Aucune charge n’a été envoyée à Azure.
