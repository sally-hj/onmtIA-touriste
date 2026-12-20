# Campagne CT échouée sur CPU · 20 décembre 2026

[Exécution 50671998026](https://github.com/sally-hj/onmtIA-touriste/actions/runs/50671998026)
sur `main` à `72e630210598224d37eb50fcaa30f93e1b835a21`. Contrôle rapide
réussi sur 11 cas. Le [job RAGAS](https://github.com/sally-hj/onmtIA-touriste/actions/runs/50671998026/job/156358186482)
a quitté avec le code 1 après avoir écrit les deux runs MLflow du lot
`48e80b866cb3`. Le contrôle « Aucun score apparié pour fidelite » a fonctionné.

| k | Fidélité | Pertinence | Précision appariée | Citations | KPI | Abstentions attendues | Erreurs |
|---|---|---|---|---|---|---|---|
| 3 | N/D (0/2) | 0,458 (2/2) | 1,000 (5/8) | 2/8 | 8/8 | 5/5 | 5 |
| 5 | N/D (0/2) | 0,458 (2/2) | 0,973 (5/8) | 2/8 | 8/8 | 5/5 | 4 |

**Diagnostic.** Sur les 21 questions par configuration, seuls DOC-05 et
DOC-06 ont reçu une réponse documentaire étayée pour les deux k. Les
quatre mesures de fidélité ont expiré. La précision a expiré sur ces mêmes
cas et sur DOC-01 à k=3. DOC-01 réussit à k=5, d’où six notes brutes mais
cinq appariées. N/D ne vaut pas zéro. Les six refus sur questions
documentées par configuration restent une limite distincte du délai du juge.

Les [logs extraits](extraits.log.txt) montrent neuf POST Ollama en HTTP 500
entre 45,005 et 45,048 s et neuf `ReadTimeout`. Les horodatages GIN internes
font foi car le service livre ses logs à la fin du job. Le client du juge
attendait 45 s par appel non diffusé. RAGAS 0.4.4 génère d’abord les
affirmations puis les verdicts de fidélité. L’ordre des appels indique que
le second appel expirait après un premier succès en environ 26 s. Le chat
a terminé en 21,81 s au maximum. Aucune expiration des embeddings.
Le budget global de 90 minutes n’a pas été atteint.

**Réglages de la prochaine exécution.** Le profil CPU autorise 180 s par
appel du juge pour laisser de la marge aux verdicts longs. Cette valeur
reste à valider sur GitHub. Les appels restent séquentiels. Ollama 0.13.5
annonçait déjà un seul traitement parallèle et 15,6 Gio de mémoire sur CPU.
La rétention passe de 5 à 60 minutes avec deux modèles au maximum pour
éviter le rechargement d’EmbeddingGemma observé à 20:16 UTC. Modèles,
références, graine, températures, contexte de 4 096 jetons et limites de
400 jetons pour le chat et 600 pour le juge sont conservés. Le journal
identifie chaque étape du juge, sa durée et les erreurs. Aucun nouvel essai
automatique. Une génération tronquée reste inexploitable. Le calcul dispose
de 80 minutes dans le job de 90 minutes pour réserver du temps à la
préparation et aux exports. Les résultats intermédiaires sont écrits après
chaque question documentaire.

## Conservation

[Comparaison originale](comparaison.json) · [Paramètres et empreintes](provenance.json).
Les deux fichiers sont copiés à l’identique depuis l’archive. Les réponses
par cas concordent avec les artefacts des deux runs MLflow. Les empreintes
des annotations, du corpus et des QVD correspondent aux fichiers du dépôt.

ZIP originaux conservés hors Git dans `artifacts/phase8-2/github-50671998026/`.
Les empreintes SHA-256 ont été vérifiées auprès de GitHub.

| Archive | SHA-256 |
|---|---|
| `17384327722.zip` · rapide | `24254da9ac27eaf065e84972e721641257ebd485938cb0123b9c76a14245efd3` |
| `17386485105.zip` · RAGAS et MLflow | `4a4603d1345d5af19df5dff99b9886790f26a7b5605c4cc822864a10f5dcb0d1` |

Pour consulter la base historique, extraire le ZIP dans un dossier séparé
afin de préserver la base MLflow locale. Vérifier la nouvelle campagne
sur son propre SHA et comparer les effectifs admissibles avant les moyennes.

## Vérification locale distincte

Le 20 décembre 2026, sur Mac arm64, la commande du README avec
`--judge-timeout 180` a terminé les 21 cas par configuration avec
Ollama réel. Le lot `55dae4e8f6e2` utilise les mêmes empreintes de modèles
et de données, sur la base `72e6302` avec la correction locale non commitée.
Les deux runs MLflow sont terminés sans erreur, avec 8/8 KPI, 5/5 abstentions
attendues et 4/8 réponses documentaires citées par configuration.

| k | Fidélité (4) | Pertinence (4) | Précision (8) | p95 chat | Run MLflow local |
|---|---|---|---|---|---|
| 3 | 1,000 | 0,537 | 0,979 | 2,48 s | `25abd91f35c941acbc4f5d03b289f2f2` |
| 5 | 1,000 | 0,537 | 0,962 | 2,17 s | `c56f384bbb814de99bcddc43c6f825d5` |

Exports dans `artifacts/ct/55dae4e8f6e2/`. La validation du délai sur le
CPU GitHub nécessite une nouvelle campagne distante. Aucun score local
ne remplace les notes manquantes de l'exécution 50671998026.
