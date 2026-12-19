# Checklist des preuves de soutenance

Contrôle du 13 décembre 2026, suivant la section 6 du plan. Coché = pièce vérifiée pour le dossier. Les vérifications du jour de l’oral restent à faire.

| Livrable | Preuve disponible | À pointer dans le rapport |
| --- | --- | --- |
| ☑ Assistant RAG | [URL protégée](https://ca-onmt-ai.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io/), [six échanges](preuves/azure.json), [export touristique](rapport-touristique.pdf) | p. 4–5 et 7 · citation, 7 065, absence de données, note |
| ☑ Pytest | [Journal CI](preuves/workflow.txt), `tests/test_indicators.py::test_aggregates` | p. 8 · 87 réussites, 92 % Python et calcul reproduit à 3,5 |
| ☑ RAGAS | [21 cas top 3](preuves/cas-top-3.json), [21 cas top 5](preuves/cas-top-5.json) | p. 9, 14–16 · 3/8 réponses documentaires et 8/8 numériques |
| ☑ MLflow | [Résumé top 3](preuves/resume-top-3.json), [résumé top 5](preuves/resume-top-5.json), base locale `mlflow.db` | p. 10 · deux runs FINISHED et leurs identifiants |
| ☑ SonarQube | [Capture main](preuves/sonar-main.png), [projet](https://sonarcloud.io/dashboard?id=sally-hj_onmtIA-touriste&branch=main) | p. 11 · PASSED, 92,3 % global, 91,64 % nouveau code |
| ☑ k6 | [Simulé](preuves/k6-simule.json), [réel](preuves/k6-reel.json) | p. 12 · durée et p95 par profil, 201 et 15 requêtes |
| ☑ CI/CD | [Workflow réussi](https://github.com/sally-hj/onmtIA-touriste/actions/runs/49042449338), [lignes de log](preuves/workflow.txt) | p. 13 · SHA, deux digests, révision, POST HTTPS et durées |

## Avant de commencer

- [ ] Vérifier l’accès HTTPS et se connecter hors projection. Ne pas montrer les secrets, le gestionnaire de mots de passe ou les en-têtes HTTP.
- [ ] Ouvrir les onglets du [scénario](demo.md), le PDF de soutenance, les deux pages du PDF touristique et la capture Sonar.
- [ ] Ouvrir MLflow depuis le répertoire d’origine. Les résumés joints permettent une lecture hors ligne, sans la base ni les modèles.
- [ ] Tester Docker en amont. Vérifier le port 8006 et les deux modèles disponibles. Garder la [fiche CPS](fiche-cps.md) et les [questions orales](questions-reponses.md) sous la main.
- [ ] Répéter la démo cinq minutes. Pour contrôler les écrans distincts, utiliser les **formulaires** Analyse et Rapport avec les mêmes filtres. La trace API jointe utilise le texte « Note de synthèse » dans les deux requêtes filtrées.
- [ ] En cas de délai, montrer les traces datées. Ne pas attribuer une mesure locale au service Azure.

## Portée des pièces

Les traces de CI et les métriques sont des résultats historiques. Les contrôles de ce dossier ont porté sur les journaux, les exports, les deux runs, [la suite Pytest locale](preuves/pytest.txt), le calcul DMS, les [deux formulaires via TestClient sans LLM](preuves/formulaires-locaux.json), Azure et les PDF. Aucun nouvel essai de charge ou de notation n’a été lancé. Les copies des cas remplacent les chemins absolus du Mac par des chemins relatifs. Les journaux sont des extraits sélectionnés et les secrets sont exclus. Le CPS original reste local.

