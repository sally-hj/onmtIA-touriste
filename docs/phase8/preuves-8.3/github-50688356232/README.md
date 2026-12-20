# JMeter et Ollama CPU · diagnostic du 20 décembre 2026

[Workflow 50688356232](https://github.com/sally-hj/onmtIA-touriste/actions/runs/50688356232)
sur `main` à `12ca2a66b0e86ab301c03e3cc9dd7925405cb8ed`.
Le [job Ollama](https://github.com/sally-hj/onmtIA-touriste/actions/runs/50688356232/job/156409577492)
a échoué sur quatre réponses à « Comment calcule-t-on la durée moyenne de séjour (DMS) ? ».

| N° de requête sur 16 | HTTP | Assertion JMeter | Durée |
|---:|---:|---|---:|
| 2 | 200 | Statut refus/ok | 15 635 ms |
| 6 | 200 | Statut refus/ok | 14 219 ms |
| 10 | 200 | Statut refus/ok | 14 334 ms |
| 14 | 200 | Statut refus/ok | 14 263 ms |

Les quatre `POST /chat` documentaires ont échoué au contrôle du statut métier.
`refus` est le statut de la réponse et `ok` celui de la rédaction.
Les douze autres échantillons réussissent. Le téléchargement des deux modèles
est confirmé dans Actions. Aucune expiration observée pour les embeddings
(25 s), le chat local (75 s) ou JMeter (165 s). Un utilisateur, quatre
cycles, aucune relance HTTP. Le job ne conservait ni la sortie de Qwen,
ni les journaux FastAPI, ni les durées de chargement des modèles.

[Configuration](configuration.json) · [JTL original](resultats.jtl) ·
[Statistiques](statistics.json) · [Journal JMeter](github-jmeter-extrait.txt).
ZIP original hors Git dans `artifacts/jmeter/github-50688356232/17390997827.zip`.
SHA-256 conforme à GitHub
`5bfd644ff4231759f4dc64104fb7aeedf04b35e28431ad15f1ee95c8895fd8b8`.

## Reproduction locale

La [campagne CT réussie](https://github.com/sally-hj/onmtIA-touriste/actions/runs/50679443199)
présente aussi ce refus dans [DOC-02](ct-doc-02.json) malgré deux fragments
retenus aux distances 0,1814 et 0,2253, sous le seuil 0,60. Même question,
corpus et code applicatif. Le rejeu de ces extraits sur Linux ARM64 avec
Ollama 0.13.5 a reproduit le refus. Qwen a renvoyé un texte vide avec
`formules.md#dms` et `glossaire.md#dms`. Le code rejetait tout texte vide.
Cette explication est reproduite localement. Les sorties brutes distantes
ne permettent pas de la confirmer directement pour chacun des quatre appels.

Le correctif conserve l’appel au modèle. Pour la demande de méthode DMS
reconnue, si le texte est vide, il faut que tous les identifiants soient
retenus et que la formule soit explicitement citée et identique au corpus
courant. Seul le texte de cette source est alors restitué avec
`statut_redaction=repli`. Sans preuve valide, le refus demeure. Les
assertions vérifient aussi que chaque citation figure parmi les extraits retenus.

[Rejeu avant](avant-cpu.txt) · [Rejeu après](apres-cpu.txt) ·
[FastAPI local](local-fastapi.log) · [JMeter local](local-jmeter-extrait.txt) ·
[JTL corrigé](local-cpu.jtl).

Le test complet utilise un index neuf, les QVD et les deux modèles chargés
à 100 % sur CPU. Les manifestes locaux enveloppent les manifestes GitHub
`357c53fb659c` et `85462619ee72` avec les mêmes configurations et couches.
Les 16 appels réussissent. Les quatre réponses DMS sont des restitutions
de la source. Les quatre réponses intermodules utilisent aussi le repli
rédactionnel existant sur les KPI calculés. Le rapport local est dans
`artifacts/jmeter/20261220T232630363566Z/ollama/html/index.html`.

Les profils simulés passent également (4, 60 et 96 appels). La reproduction
Linux amd64 a échoué au démarrage du runtime Go sous émulation sur le Mac.
Le prochain lancement manuel sur GitHub avec `complet=true` doit confirmer
le résultat sur x86-64. Les rapports antérieurs restent inchangés.
