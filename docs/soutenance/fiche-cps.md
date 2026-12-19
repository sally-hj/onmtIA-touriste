# Couverture du cahier des prescriptions spéciales

**Référence** · ONMT, A.O. DA/15/26, `CPS.pdf` original de 24 pages, consulté localement. Les pages sont celles du PDF. La section 6 du `Plan_ONMT_IA_Touriste_13_jours.md` organise les preuves universitaires. Elle ne remplace pas la recette du marché.

**Réalisé** désigne une fonction effectivement démontrée dans le périmètre synthétique. **Partiel** indique un écart avec le critère du CPS. **Prévu au CPS** désigne une cible hors prototype, sans engagement de livraison. Les chemins de code partent de la racine du dépôt. Les pièces jointes sont relatives à cette fiche.

| Exigence du CPS | Fonctionnalité réalisée | Preuve | Limite ou état |
| --- | --- | --- | --- |
| Trois modules, p. 10–11 | Performance, Commercial et Finance reliés par mois, destination, marché | [Rapport p. 3 et 5](rapport.pdf), `app/sources.py` | **Réalisé** sur trois tables synthétiques de 720 lignes chacune |
| A1 · Lecture QVD et croisement, p. 11–12 | Lecture PyQvd et jointure un à un | `tests/test_indicators.py`, [échanges Azure](preuves/azure.json) | **Partiel** · schémas fixes, découverte et délai sur QVD de production non validés |
| A2 · Fichiers et filtres, p. 12 | Chaque KPI porte source, champs, sélection, unité et formule | [Annexe B](rapport.pdf), 8/8 par configuration | **Réalisé** sur les cas mesurés, série de recette de dix analyses à compléter |
| A3 · Actualisation en moins de cinq minutes, p. 12 | Génération déterministe à la construction | `app/generate_data.py` | **Prévu au CPS** · aucune synchronisation incrémentale |
| A4 · Analyses via le chat, p. 12 | Texte libre, formulaires, comparaison et rapport | `app/chat.py`, `app/web/chat.js` | **Partiel** · indicateurs et dimensions délimités |
| A5 · Contexte de plus de 50 échanges, p. 12 | Fil affiché par le navigateur | `app/web/chat.js` | **Prévu au CPS** · pas de mémoire des références implicites sur 20 questions liées |
| A6 · FR, AR, darija, EN, ES, p. 12 | Sélecteur, routage, traduction, écriture droite à gauche et turc supplémentaire | `app/localisation.py`, [réponses FR, EN et darija](preuves/azure.json) | **Partiel** · une question darija réussie ne valide pas toutes les formulations |
| A7 · Explication visible, p. 12 | Volet des sources, filtres, calculs et extraits | [PDF touristique](rapport-touristique.pdf), `app/web/chat.js` | **Partiel** · étapes vérifiables, pas de fenêtre de raisonnement agentique |
| B8 · Agents spécialisés, p. 12 | Routage vers RAG ou calcul Python | `app/chat.py` | **Prévu au CPS** · les modules ne sont pas des agents autonomes |
| B9 · Surveillance et alertes en moins de dix minutes, p. 12 | Baisse simulée visible à la demande | Cas KPI-06 dans [top 3](preuves/cas-top-3.json) | **Prévu au CPS** · aucun envoi automatique 24 h/24 |
| B10 · Processus autonome, p. 12–13 | Croisement et note sur demande | [Note](rapport-touristique.pdf) | **Partiel** · sans benchmark ni envoi par courriel |
| B11 · Injection CSV et autocorrection, p. 13 | Contrôles des QVD à la lecture | `app/sources.py` | **Prévu au CPS** · rejet d’incohérences, pas d’autocorrection multisource |
| C · Plus de 30 KPI, p. 13 | ATI, nuitées, DMS, croissance entre périodes, sièges, budget, deux ratios | [Annexe B](rapport.pdf), `app/indicators.py` | **Partiel** · ni TCAM ni RevPAR, croissance annuelle uniquement si les périodes le permettent |
| C · Matrices et diagnostic, p. 13 | Tableaux et ratios | `app/web/chat.js` | **Prévu au CPS** · BCG, valeur-volume et Butler absents |
| C · Comparaison internationale et KPI créés par chat, p. 13–14 | Sélections dans les tables locales | `app/chat.py` | **Prévu au CPS** · aucune source OMT/WTTC, aucun KPI persistant créé par l’utilisateur |
| D17–18 · Note argumentée, p. 14 | Résumé, trois faits, interprétation et vérifications | [Note de deux pages](rapport-touristique.pdf), `app/synthesis.py` | **Partiel** · trois ans de données, sans diagnostic sur cinq ans ni scénarios à quinze pages |
| D19–20 · Publics et itérations, p. 14 | Nouvelle note par sélection | `app/report.py` | **Prévu au CPS** · aucune adaptation par profil ou édition conversationnelle persistante |
| D21 · Présentation PDF, p. 14 | Export serveur du tableau et de la note | [PDF touristique](rapport-touristique.pdf) | **Partiel** · aucun diaporama de 25 pages |
| E22 · Hébergement souverain, p. 14 | Azure France Central, Ollama interne | [Révision et profil](preuves/workflow.txt) | **Prévu au CPS** · la région de démonstration ne satisfait pas l’hébergement au Maroc |
| E23–24 · Cloisonnement, classification, p. 14–15 | Accès de démonstration authentifié | `app/demo.py`, test 401 puis 200 | **Partiel** · pas d’habilitations par module ni coffre documentaire classifié |
| E25 · Audit immuable, p. 15 | Journaux CI et traces de tests | [Journal filtré](preuves/workflow.txt) | **Prévu au CPS** · pas de piste immuable sur trente jours |
| E26 · Vérification et refus, p. 15 | Contrôle des chiffres, citations et abstentions | [Annexes A–C](rapport.pdf) | **Partiel** · 5/5 abstentions justifiées, cinq refus excessifs, test de dix questions inexistantes à faire |
| Interface et architecture, p. 15–18 | Interface responsive, choix de langue, API, limites de requête, PDF | `app/web/`, `app/demo.py` | **Partiel** · sans SSO, streaming, Qlik en production ni GPU souverain |
| Livrables et POC, p. 19–20 | Démonstrateur et dossier de preuves | [Démo](demo.md), [checklist](checklist.md) | **Partiel** · ni QVD institutionnels anonymisés, ni prévisions 2030, ni ROI CAN, ni alerte autonome |
| Recette, exploitation et support, p. 19–22 | CI, couverture, k6, déploiement | [Rapport p. 8–13](rapport.pdf) | **Partiel** · maximum six VU simulés et un réel, pas de validation à 50 utilisateurs, de pentest, de conformité CNDP ni de SLA démontré |

