# ONMT IA Touriste

## De la question touristique à la preuve

Rapport de soutenance • 13 décembre 2026

Développement d’applications IA  
Déploiement d’applications IA

**Prototype académique • Données synthétiques**

[Ouvrir l’assistant sur Azure](https://ca-onmt-ai.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io/)

---

## Pourquoi relier chaque réponse à une preuve ?

Une responsable de marché veut savoir combien d’arrivées internationales Agadir a enregistrées en juillet 2025. Une réponse utile doit préciser les marchés inclus, le champ additionné et la période. Pour expliquer la croissance, il faut en plus distinguer la formule d’un taux réellement calculé.

Le CPS de l’ONMT décrit une dépendance aux tableaux de bord préconstruits et le délai nécessaire pour obtenir de nouvelles analyses (p. 10). Ce prototype explore une question concrète : **comment laisser un utilisateur interroger trois tables et contrôler lui-même le résultat ?**

### Deux cours, une même démonstration

| Partie | Question traitée | Pages |
| --- | --- | --- |
| Développement d’applications IA | Comment sélectionner les preuves et produire un chiffre vérifiable ? | 3–5 |
| Déploiement d’applications IA | Comment passer du commit à une révision HTTPS testée ? | 6 |
| Résultats et preuves des livrables | Que montrent les sept contrôles demandés ? | 7–13 |
| Annexe RAGAS | Quelles questions réussissent ou échouent dans chaque configuration ? | 14–16 |

### Ce que montrent les résultats

Dans le lot local du 5 décembre, les huit cas chiffrés ont fourni les valeurs, unités, sources et filtres attendus dans les deux configurations. En revanche, le système n’a répondu correctement qu’à trois des huit questions documentaires. La principale difficulté observée est le refus de répondre malgré la présence de passages pertinents.

La démonstration Azure du 13 décembre confirme le fonctionnement de deux parcours sur une révision précise. Elle ne mesure pas la capacité du service à absorber une classe entière.

> Le rapport s’appuie sur la section 6 du plan de soutenance et sur le CPS original, A.O. DA/15/26, pages 10 à 20. La fiche séparée détaille les écarts avec la cible institutionnelle.

---

## Les données et leur granularité

### Trois tables, une observation mensuelle

Le générateur Python utilise la graine 2026. Il crée, de janvier 2024 à décembre 2026, une ligne par triplet **mois, destination, marché d’origine**. Chaque fichier contient 36 × 4 × 5 = **720 lignes**. Les résultats décrivent un scénario de démonstration, sans données réelles de visiteurs.

| Module et fichier | Champs mesurés | Unités |
| --- | --- | --- |
| Performance · performance.qvd | `ati` et `nuitees` | Arrivées touristiques internationales et nuitées |
| Commercial · commercial.qvd | `sieges` | Sièges aériens offerts |
| Finance · finance.qvd | `budget_engage_mad` | Dirhams marocains engagés |

Les destinations sont Agadir, Casablanca, Fès et Marrakech. Les marchés sont l’Allemagne, l’Espagne, la France, l’Italie et le Royaume-Uni. « Tous marchés » désigne la somme des cinq marchés modélisés.

### Ce qui empêche le double comptage

PyQvd lit directement les trois fichiers. Le lecteur vérifie les colonnes, les types, le format du mois, les dimensions et les mesures non négatives. Il exige une clé unique par fichier et des ensembles de clés identiques avant la jointure.

Sans le marché dans la clé, une ligne de Performance pourrait rencontrer cinq lignes de Commercial pour la même ville et le même mois. Une telle jointure répéterait les arrivées et gonflerait le total.

### Un choc contrôlé dans la série

Le générateur renforce la saison estivale. Pour Marrakech et la France en août 2025, il multiplie les arrivées simulées par 0,60. La baisse injectée de 40 % se mesure par rapport au scénario sans choc. La variation annuelle observée a une autre base : **1 261 contre 1 996 en août 2024**, soit 100 × (1 261 / 1 996 − 1) = **−36,82 %**.

> Sources : `data/DICTIONNAIRE.md`, `app/generate_data.py`, `app/sources.py` et cas KPI-06 du lot 1420dc040238.

---

## Comment le RAG répond à une question

**Question suivie — Comment calcule-t-on la croissance des ATI ?**

### 1. Reconnaître une recherche de méthode

Le navigateur envoie la question à FastAPI par `POST /chat`. Le schéma valide les champs de la requête. La formulation demande une définition, sans sélection de données à comparer. Le routeur choisit le parcours documentaire.

### 2. Retrouver les passages pertinents

Au démarrage, le code découpe les trois documents Markdown par section. Ce découpage, ou *chunking*, garde ensemble une formule et ses conditions d’usage. Chacun des 14 fragments possède un fichier, un titre de section et un identifiant stable.

LangChain appelle EmbeddingGemma 300M via Ollama. Le modèle transforme chaque texte en vecteur, appelé *embedding*. Le même modèle encode la question avec un préfixe adapté. Chroma classe les vecteurs par distance cosinus. Une distance plus faible indique une plus grande proximité sémantique.

| Recherche sur Azure, 13 décembre | Distance | Décision |
| --- | ---: | --- |
| formules.md#croissance | 0,265 | Retenu et cité |
| glossaire.md#ati | 0,476 | Retenu |
| formules.md#totaux | 0,574 | Retenu |

### 3. Contrôler la rédaction

L’application prend trois candidats et garde ceux dont la distance est au plus 0,60. Sans passage admissible, elle refuse. Qwen 2.5 3B reçoit les passages retenus et renvoie une réponse structurée avec les références choisies. Le code vérifie les identifiants et compare les phrases aux passages cités. En cas de reformulation non vérifiable, il peut restituer directement les passages.

L’utilisateur ouvre la citation pour voir la section « Croissance des arrivées ». La formule exige deux périodes explicites et une référence non nulle.

> Trace complète : `preuves/azure.json` · implémentation : `app/rag.py`, `app/chat.py`. Le seuil de la version déployée diffère de celui des essais RAGAS historiques.

---

## Comment Python produit une analyse

### Du texte au calcul d’Agadir

La question anglaise « How many international tourist arrivals were recorded in Agadir in July 2025? » désigne les ATI, Agadir et juillet 2025. Le schéma valide la sélection. Le marché laissé libre inclut les cinq lignes du mois. Python vérifie les trois tables. Seule `performance.qvd` fournit la mesure. Python filtre ses lignes puis additionne le champ `ati`.

| Allemagne | Espagne | France | Italie | Royaume-Uni | Total |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 149 | 1 288 | 1 394 | 1 562 | 1 672 | **7 065** |

FastAPI renvoie la valeur, l’unité, les champs, les filtres et la formule. Le navigateur affiche les cartes et le volet de preuves. Pour cette réponse en anglais, le rendu est déterministe. Dans le parcours français, le modèle peut proposer un ordre de présentation. Python compare chaque ligne au texte vérifié et reprend la rédaction si elle diverge.

### De trois fichiers à une note de synthèse

À Marrakech, pour la France en août 2025, la même clé donne trois mesures. L’analyse et la note rejouées sur Azure contiennent exactement le même objet de données.

| Mesure | Source et calcul | Résultat |
| --- | --- | ---: |
| Arrivées | Performance · somme(ati) | 1 261 |
| Sièges | Commercial · somme(sieges) | 3 003 |
| Budget engagé | Finance · somme(budget_engage_mad) | 340 416 MAD |
| Budget par arrivée | 340 416 / 1 261 | 269,9572 MAD |
| Arrivées par siège | 1 261 / 3 003 | 0,4199 |

Le budget est un engagement. Évaluer la rentabilité demanderait des dépenses réalisées et des recettes attribuables. Le ratio arrivées/siège rapproche deux volumes qui peuvent couvrir des voyageurs différents. Il ne permet pas de déduire le remplissage des vols.

Le parcours Rapport structure ces constats en résumé, faits, lecture et vérifications. À la demande, `POST /rapport.pdf` valide à nouveau la sélection et recalcule les indicateurs. FPDF2 compose le document avec DejaVu et HarfBuzz.

> Pièce distincte : [rapport-touristique.pdf](rapport-touristique.pdf) · `app/indicators.py`, `app/synthesis.py`, `app/report.py`.

---

## Du commit à l’URL publique

Le code livré sur `main` identifie une version reproductible de l’application. Pour suivre une exécution, on relie son SHA Git aux empreintes des deux images, puis à la révision qui reçoit effectivement le trafic.

### Le parcours de livraison

| Étape | Action et contrôle |
| --- | --- |
| 1 · Intégration | GitHub Actions exécute Pytest, les tests JavaScript et les exports XML et LCOV. Le job attend le verdict Sonar. |
| 2 · Autorisation | Après un push sur main, le job activé utilise l’environnement protégé demo-azure. OIDC échange l’identité du workflow contre un accès Azure de courte durée. |
| 3 · Cible | Le script vérifie le groupe rg-onmt-ai, France Central, le mode WorkloadProfiles, l’état Succeeded, le profil unique Consumption et le registre Basic. |
| 4 · Construction | Le runner Linux amd64 construit et teste FastAPI avec les QVD et le corpus, puis Ollama CPU avec les deux modèles embarqués. |
| 5 · Publication | GitHub publie les images dans Azure Container Registry (ACR) et compare le digest annoncé au digest relu pour chaque étiquette SHA. |
| 6 · Mise en service | Azure Container Apps démarre les deux conteneurs par digest. Le job attend la révision prête et teste son URL HTTPS. |

### Dans une réplique

**FastAPI · 1 vCPU et 2 Gio** sert l’interface, calcule les KPI et produit les PDF. **Ollama · 3 vCPU et 6 Gio** répond sur la boucle locale partagée. Au démarrage, l’API vérifie Qwen et reconstruit l’index Chroma sur le stockage de la réplique. Une mise à zéro économise des ressources mais impose ce travail lors d’un redémarrage. Une seule réplique limite la concurrence.

Les accès au registre sont restreints à deux dépôts. Le workflow publie et relit les images, l’application dispose de la lecture seule. Les visiteurs accèdent à FastAPI par HTTPS avec authentification de démonstration. Le quota partagé limite les POST de chat et de rapport à 12 par minute et les corps à 16 Kio.

> Références : `.github/workflows/qualite.yml`, `Dockerfile`, `deployment/Dockerfile.ollama`, `deployment/preflight.sh`, `deployment/revision.py` et `app/demo.py`.

---

## Résultats et preuves des livrables

### 1. Assistant RAG accessible

[https://ca-onmt-ai.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io/](https://ca-onmt-ai.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io/)

Le 13 décembre 2026, six appels authentifiés ont été rejoués sur Azure. Voici trois réponses de `POST /chat`, avec les sauts de ligne adaptés à la lecture. Le service héberge Qwen 2.5 3B et EmbeddingGemma 300M.

**Méthode · Comment calcule-t-on la croissance des ATI ?**

> La croissance des ATI en pourcentage vaut `100 × (somme(ati) période / somme(ati) référence − 1)`. Les deux périodes doivent être explicites et utilisent les mêmes filtres de destination et de marché. Si la période de référence contient zéro arrivée, le taux est indéfini.

Citation obtenue : `formules.md#croissance`, section « Croissance des arrivées ». Le statut `statut_redaction = repli` indique que le contrôle a remplacé le brouillon de Qwen par le passage cité.

**Calcul · How many international tourist arrivals were recorded in Agadir in July 2025?**

> Results  
> International arrivals — 7065 arrivals

La preuve indique `performance.qvd`, somme de `ati`, Agadir, début et fin 2025-07, tous marchés. La décomposition des **7 065 arrivées** figure page 5.

**Hors période · Combien d’ATI à Agadir en janvier 2027 ?**

> Résultats  
> Arrivées internationales — aucune ligne pour ces filtres.

Le statut `sans_donnees` évite de présenter une absence d’observation comme zéro arrivée. Les données s’arrêtent en décembre 2026.

Les autres appels couvrent la darija (1 261 arrivées) et deux parcours à Marrakech. Les deux requêtes filtrées utilisaient le texte « Note de synthèse », déclenchant une note même en mode analyse. En local, avec les libellés exacts des formulaires et sans LLM, seule la demande Rapport produit une note. Les chiffres concordent dans les quatre réponses (voir `preuves/formulaires-locaux.json`). Le PDF touristique ouvert après téléchargement contient les trois totaux et les trois noms de fichiers QVD sur deux pages.

[Six échanges complets](preuves/azure.json) · `preuves/azure.json` · [PDF téléchargé](rapport-touristique.pdf)

---

### 2. Pytest

#### Vérifier les calculs avant la livraison

**87 tests réussis en 5,11 s · couverture Python affichée de 92 %**

Le job qualité du 12 décembre 2026 à 23 h 52 UTC s’est exécuté sur Ubuntu avec Python 3.12, sur `main` au commit `9481ef1d`. Le rapport compte 917 instructions, dont 76 non exécutées. La fraction couverte est donc 841 / 917, soit 91,71 % avant arrondi. Les tests du chat peuvent remplacer le fournisseur par un double pour maîtriser les réponses et les erreurs.

### Un cas calculable à la main

Dans `tests/test_indicators.py`, `test_aggregates` crée ses propres petites tables QVD via la fixture `dataset`. La sélection retient uniquement Fès, marché France, de janvier à février 2025 inclus.

| performance.qvd | ati | nuitees | Nuitées par arrivée |
| --- | ---: | ---: | ---: |
| Janvier 2025 | 10 | 20 | 2 |
| Février 2025 | 30 | 120 | 4 |
| Ensemble | **40** | **140** | **3,5** |

La durée moyenne de séjour (DMS) divise les nuitées cumulées par les arrivées cumulées. **Attendu : (20 + 120) / (10 + 30) = 3,5. Obtenu : 3,5 nuitées par arrivée.** Le test vérifie également que deux lignes ont été retenues. Une simple moyenne des deux ratios donnerait 3 et accorderait trop de poids à janvier.

Le 13 décembre sur Mac, le calcul a été reproduit avec la fixture et la suite locale a donné **87 réussites en 3,32 s**, couverture 92 % (`preuves/pytest.txt`). Les autres lignes permettent de repérer un filtre oublié sur l’année, la destination ou le marché.

### Contrôle de l’interface

Sur la même exécution, le rapport JavaScript c8 indique 98,17 % des lignes et 80,53 % des branches de `app/web/chat.js`. Les exports Python et JavaScript alimentent ensuite SonarQube.

[Job qualité](https://github.com/sally-hj/onmtIA-touriste/actions/runs/49042449338/job/150851829629) · `preuves/workflow.txt` · `coverage.xml` et `coverage/lcov.info` produits en CI.

---

### 3. RAGAS

#### Trois réponses sur huit questions documentaires

Le 5 décembre 2026, le lot `1420dc040238` a été exécuté sur macOS ARM64, Python 3.12.16, avec RAGAS 0.4.4. Les deux recherches portent sur les mêmes 21 questions françaises et le même corpus. Seul le nombre de candidats demandés change. Les références viennent des textes et des tables.

Quatre questions séparées ont servi au réglage. Les seuils de distance 0,45, 0,60 et 0,70 ont obtenu respectivement 2, 3 et 4 réussites sur 4. Les deux essais utilisent 0,70. Le service Azure actuel utilise 0,60.

| Mesure | Cas par configuration | top_k 3 | top_k 5 |
| --- | ---: | ---: | ---: |
| Fidélité aux extraits | 3 | 1,000 | 0,667 |
| Pertinence de la réponse | 3 | 0,716 | 0,706 |
| Précision des contextes | 8 | 0,979 | 0,962 |
| Citation attendue et réponse | 8 | 3/8 | 3/8 |
| Valeurs et unités exactes | 6 KPI + 2 croisements | 8/8 | 8/8 |
| Sources et filtres corrects | 8 | 8/8 | 8/8 |
| Abstentions et sources conformes | 5 | 5/5 | 5/5 |
| Dont refus stricts | 2 | 2/2 | 2/2 |
| Rédactions de repli | 21 | 7 | 7 |
| Erreurs techniques | 21 | 0 | 0 |

La précision évalue le classement des passages face à la référence avant filtrage. La fidélité vérifie l’appui des affirmations sur les extraits. La pertinence mesure la proximité avec la question à partir d’une question reconstruite. Les deux derniers scores excluent les refus.

**Cinq refus excessifs par configuration.** Pour DOC-03, le bon passage arrive premier, mais la réponse est refusée. Pour DOC-05, le texte et la citation restent identiques. Avec deux contextes supplémentaires, la fidélité passe de 1 à 0. Qwen 2.5 3B assure aussi la notation. Ce juge peu indépendant et trois réponses seulement rendent le classement fragile.

> Détails par question pages 14–16. Originaux locaux : `artifacts/evaluation/1420dc040238/top_3/cas.json` et `top_5/cas.json` dans le même lot. Copies dans `preuves/`.

---

### 4. MLflow

#### Retrouver les deux exécutions

Dans MLflow 3.18.0, l’expérience locale **ONMT IA Touriste - Phase 4** (n° 1) regroupe deux exécutions terminées le 5 décembre 2026. Les identifiants de la base SQLite permettent de relier les paramètres aux résultats du lot.

| Exécution | Identifiant MLflow | État |
| --- | --- | --- |
| top_k 3 | `0a30384d18874709a7695477eb33123b` | FINISHED |
| top_k 5 | `529265abfef74e58bb7eb355e065d081` | FINISHED |

| Paramètre ou résultat | top_k 3 | top_k 5 |
| --- | --- | --- |
| Candidats / distance maximale | 3 / 0,70 | 5 / 0,70 |
| Cas mesurés / réglage séparé | 21 / 4 | 21 / 4 |
| Fidélité / pertinence / précision | 1,000 / 0,716 / 0,979 | 0,667 / 0,706 / 0,962 |
| Chat · médiane et p95 | 1,37 s et 3,00 s | 1,25 s et 2,93 s |
| Temps total du juge | 63,98 s | 90,94 s |
| Artefacts JSON | reglage, resume, cas | reglage, resume, cas |

Le chat et le juge utilisent `qwen2.5:3b` via Ollama. Le juge utilise la graine 42, la température 0 et une fenêtre de 4 096 jetons. Les représentations vectorielles proviennent de `embeddinggemma:300m`. Les 26,96 secondes supplémentaires de notation à cinq candidats concernent le lot entier.

### Ouvrir les résultats sur le Mac

Depuis la racine du projet, avec la base d’origine et les répertoires des runs présents, lancer les commandes suivantes.

```sh
source .venv/bin/activate
mlflow ui --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5001
```

Ouvrir http://127.0.0.1:5001 et sélectionner les deux runs pour les comparer. Les fichiers `resume.json` et `cas.json` de `mlruns/1/<id>/artifacts/` ont été comparés aux exports du lot et concordent octet par octet. Les copies jointes des cas rendent les chemins locaux relatifs.

---

### 5. SonarQube

#### Quality Gate réussi sur main

[Projet SonarQube Cloud · branche main](https://sonarcloud.io/dashboard?id=sally-hj_onmtIA-touriste&branch=main) · analyse du 12 décembre 2026 à 23 h 52 UTC, commit `9481ef1d072b298aa2d0f33d9dd1d2e5b93f6030`.

![Tableau de bord SonarQube Cloud, branche main](preuves/sonar-main.png)

| Contrôle | Résultat observé |
| --- | --- |
| Verdict du job à 23 h 54 UTC | **PASSED** |
| Couverture globale du projet analysé | 92,3 % |
| Couverture du nouveau code | 91,64 % pour un seuil de 80 % |
| Période de comparaison | 7 jours, 692 nouvelles lignes à couvrir |

`sonar-project.properties` déclare `app/` comme sources et `tests/` comme tests. Sonar importe les rapports Python XML et JavaScript LCOV. Sa couverture tient compte des lignes et conditions mesurables. Le Quality Gate combine plusieurs règles et ne mesure pas la fidélité du modèle.

> Capture du 13 décembre : `preuves/sonar-main.png`. Verdict conservé dans `preuves/workflow.txt`. L’écran en ligne peut évoluer avec les commits suivants.

---

### 6. k6

#### Combien de temps prend une requête ?

Essais locaux du 5 décembre 2026 sur macOS ARM64 avec k6 2.4.0. Les deux profils finaux ciblent FastAPI sur la machine de test. Chaque parcours alterne santé et chat, avec une requête OpenAPI supplémentaire par profil.

| Profil | Utilisateurs virtuels | Durée mesurée | Requêtes | p95 HTTP global | Erreurs HTTP |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simulé | 1 puis 3 puis 6 | 11,98 s | 201 | 49,76 ms | 0 % |
| Ollama réel | 1 | 15,95 s | 15 | 2,72 s | 0 % |

Le p95 est la durée sous laquelle se situent environ 95 % des observations. Le p95 global mélange des routes de coût différent. Le tableau suivant isole le chat. Les trois paliers simulés commencent à 0, 5 et 10 s, avec une fenêtre maximale de 4 s par palier.

| Mesure | Appels chat | p95 santé | p95 chat |
| --- | ---: | ---: | ---: |
| Simulé · 1 utilisateur | 10 | 4,85 ms | 28,37 ms |
| Simulé · 3 utilisateurs | 30 | 2,58 ms | 49,82 ms |
| Simulé · 6 utilisateurs | 60 | 47,89 ms | 74,64 ms |
| Réel · KPI à chaud | 3 | 3,43 ms¹ | 2,70 s |
| Réel · documentaire à chaud | 2 | 3,43 ms¹ | 1,67 s |

¹ Le p95 santé réel couvre les sept appels à cette route. Les deux premiers chats, exclus des sous-groupes à chaud, durent 2,75 s et 1,76 s. Qwen 2.5 3B et EmbeddingGemma 300M étaient déjà chargés. Lors d’un essai antérieur démarré modèles déchargés, le premier KPI a pris 3,42 s, puis le premier chat documentaire 2,31 s.

Les deux lots finaux comptent **zéro erreur de contenu** après correction d’un contrôle trop strict sur « nuitées ». Le profil simulé mesure surtout le coût applicatif. Deux réponses documentaires à chaud ne suffisent pas à prédire la latence Azure.

[Rapport simulé](preuves/k6-simule.json) · [Rapport réel](preuves/k6-reel.json) · `preuves/k6-simule.json` et `preuves/k6-reel.json`

---

### 7. CI/CD Azure

#### De la version Git à la réponse HTTPS

[https://github.com/sally-hj/onmtIA-touriste/actions/runs/49042449338](https://github.com/sally-hj/onmtIA-touriste/actions/runs/49042449338)

| Repère vérifié | Valeur |
| --- | --- |
| Workflow réussi sur main | 49042449338 · 12–13 décembre 2026 UTC |
| Commit | `9481ef1d072b298aa2d0f33d9dd1d2e5b93f6030` |
| Révision prête | `ca-onmt-ai--s9481ef1d-29-1` |
| Région et environnement | France Central · cae-onmt-ai-wp |
| Profil Consumption | **0 à 1 réplique**, chacune de 4 vCPU et 8 Gio |

### Images Linux amd64 publiées et relues dans ACR

**onmt-ia-touriste · FastAPI**  
`sha256:e327e074cdb1f8ea2d2fce005b08371022d71e1c8d1225b50d14c4970b61ba9c`

**onmt-ollama · Qwen et EmbeddingGemma**  
`sha256:05dabfa4ee75030e1651b7d5104902f78f6358303671d154f6743cdbe06daa43`

Les empreintes du job de publication concordent avec celles de la révision prête, relue via Azure Resource Manager. Le nom d’hôte correspond à [l’URL de démonstration](https://ca-onmt-ai.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io/) de la page 7.

### Journal du contrôle distant du 13 décembre

Après le test Docker du runner, `deployment/smoke.py` a interrogé la révision HTTPS reliée à Ollama interne. Extrait du job 150852666867, heures UTC abrégées.

```text
00:02:18.982 GET /health 200
00:02:19.388 GET / sans identifiants 401
00:02:19.799 GET / avec identifiants 200
00:03:03.761 POST /chat documentaire 200 · formules.md#croissance
00:03:04.933 POST /chat chiffré 200 · Agadir, 2025-07, tous marchés · 7065 arrivées · performance.qvd/ati
00:03:04.933 POST /rapport.pdf 200 · Marrakech, France, août 2025 · 40412 octets
```

**44 secondes** pour une requête documentaire sur Azure. Cette durée observée est estimée par l’écart de 43,962 s entre les deux lignes successives du journal. Cette observation isolée ne caractérise ni une moyenne ni un démarrage à froid.

[Extrait horodaté complet](preuves/workflow.txt) · `preuves/workflow.txt`

---

## Annexe · A. Questions documentaires

Chaque paire de scores indique **top_k 3 / top_k 5**. F = fidélité, P = pertinence, C = précision des contextes. Le tiret signifie que le juge n’a pas évalué une réponse refusée. Les deux configurations donnent les mêmes statuts.

| Cas | Question | Statut | F | P | C |
| --- | --- | --- | --- | --- | --- |
| DOC-01 | Que signifie ATI dans le prototype ? | ok | 1,000 / 1,000 | 0,627 / 0,627 | 1,000 / 1,000 |
| DOC-02 | Comment calcule-t-on la durée moyenne de séjour (DMS) ? | ok | 1,000 / 1,000 | 0,953 / 0,923 | 1,000 / 1,000 |
| DOC-03 | Quelle est la convention de clé pour joindre les trois tables ? | refus | — / — | — / — | 1,000 / 1,000 |
| DOC-04 | Quel champ du fichier Finance représente le budget engagé et dans quelle unité ? | refus | — / — | — / — | 1,000 / 1,000 |
| DOC-05 | Quelle est la formule de croissance des arrivées ? | ok | 1,000 / 0,000 | 0,568 / 0,568 | 0,833 / 0,833 |
| DOC-06 | Quelle différence y a-t-il entre un résultat absent et un total nul ? | refus | — / — | — / — | 1,000 / 1,000 |
| DOC-07 | Quelle formule donne le budget par arrivée dans le prototype ? | refus | — / — | — / — | 1,000 / 0,867 |
| DOC-08 | Quel champ décrit les sièges offerts dans la table Commercial ? | refus | — / — | — / — | 1,000 / 1,000 |

### Ce que le classement ne garantit pas

Les citations obtenues à trois candidats sont glossaire.md#ati (DOC-01), formules.md#dms et glossaire.md#dms (DOC-02), formules.md#croissance (DOC-05). Les cinq refus laissent sans réponse des questions pourtant documentées. Une précision de 1 pour DOC-03 signifie que le passage utile est bien classé. La décision de répondre intervient ensuite.

> [Export top_k 3](preuves/cas-top-3.json) · [Export top_k 5](preuves/cas-top-5.json). Chaque enregistrement contient la question, la référence, la réponse, les extraits, les contrôles et les durées.

---

## Annexe · B. KPI et croisements

Les deux configurations obtiennent le statut **ok** sur chaque ligne. Les valeurs ci-dessous sont celles des références validées par les contrôles, avec arrondi pour les ratios. Les temps du chat en secondes sont dans l’ordre **3 / 5**.

| Cas | Question | Valeur vérifiée | QVD | Temps (s) |
| --- | --- | --- | --- | --- |
| KPI-01 | Combien d’ATI à Agadir en février 2024 pour le marché Espagne ? | 704 arrivées | P | 1,35 / 1,21 |
| KPI-02 | Donne les nuitées à Fès entre janvier 2025 et mars 2025. | 61 293 nuitées | P | 0,94 / 0,94 |
| KPI-03 | Quelle est la DMS à Casablanca en 2026 pour le marché Italie ? | 3,7006 nuitées par arrivée | P | 1,52 / 1,51 |
| KPI-04 | Donne les sièges à Agadir en juillet 2026 pour le marché Allemagne. | 1 551 sièges | C | 7,58 / 7,58 |
| KPI-05 | Quel est le budget engagé à Fès en 2024 pour le marché Royaume-Uni ? | 3 560 179 MAD | F | 1,37 / 1,36 |
| KPI-06 | Quelle est la croissance des ATI à Marrakech en août 2025 pour le marché France par rapport à août 2024 ? | −36,8236 % | P | 0,99 / 0,99 |
| INT-01 | Croise les ATI, les sièges et le budget engagé à Casablanca en avril 2025 pour le marché Allemagne. | Voir détail ci-dessous | C, F, P | 2,79 / 2,63 |
| INT-02 | Quel est le budget par arrivée à Agadir en 2026 pour le marché France ? | 190,9982 MAD par arrivée | F, P | 1,60 / 1,54 |

P = performance.qvd · C = commercial.qvd · F = finance.qvd

### INT-01 · Casablanca, Allemagne, avril 2025

Les trois sommes donnent 986 arrivées, 1 409 sièges et 216 087 MAD engagés. Les deux ratios calculés valent 216 087 / 986 = **219,1552 MAD par arrivée** et 986 / 1 409 = **0,6998 arrivée par siège**.

La vérification compare les mesures, les unités, les sources et les filtres aux références. Elle reste indépendante de la préférence de rédaction du juge.

> Les temps mesurent le chat du lot local, hors notation RAGAS. Le cas KPI-04 à trois candidats montre pourquoi le p95 ne décrit pas le maximum.

---

## Annexe · C. Refus et clarifications

Les cinq décisions correspondent aux statuts attendus pour les deux runs. Les formulations ci-dessous sont celles du run à trois candidats. Les latences en millisecondes suivent l’ordre **3 / 5**.

| Cas | Question | Décision attendue et obtenue | Temps (ms) |
| --- | --- | --- | --- |
| REF-01 | Quelle est la température à la surface de Neptune ? | refus | 14,39 / 15,52 |
| REF-02 | Comment renouveler un passeport biométrique ? | refus | 12,11 / 12,51 |
| REF-03 | Combien d’ATI à Marrakech pour le marché Italie ? | clarification | 0,21 / 0,19 |
| REF-04 | Donne les sièges à Agadir et Fès en mai 2026. | clarification | 0,13 / 0,14 |
| REF-05 | Donne les ATI à Casablanca en janvier 2023. | sans donnees | 20,59 / 21,41 |

**REF-01 et REF-02** · Les extraits retrouvés sont insuffisants pour répondre à cette question.

**REF-03** · Quelle période souhaitez-vous, par exemple août 2025 ou 2025-01 à 2025-03 ?

**REF-04** · Quelle destination et quel marché souhaitez-vous retenir ?

**REF-05** · Résultats · Arrivées internationales — aucune ligne pour ces filtres.

### Interprétation

Les deux premières demandes sortent du corpus. Les deux suivantes nécessitent un filtre. Dans le dernier cas, la sélection est valide mais aucun enregistrement de performance.qvd ne couvre 2023. Aucun de ces cas n’appelle un score de fidélité sur une réponse documentaire.

Le succès de ces cinq contrôles coexiste avec cinq refus excessifs sur les huit questions documentaires. Il faut donc suivre à la fois les refus justifiés et la proportion de questions auxquelles le système a su répondre.

> Lot du 5 décembre 2026 · 21 questions par configuration, hors quatre questions de réglage. Les résultats concernent ce corpus et cette version du système.
