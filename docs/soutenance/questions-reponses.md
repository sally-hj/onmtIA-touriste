# Questions probables des deux professeurs

## Développement d’applications IA

**Quel problème résolvez-vous ?**  
Un utilisateur peut retrouver une formule ou demander un indicateur sans préparer un nouveau tableau de bord. Il peut vérifier le texte cité ou refaire le calcul.

**Pourquoi FastAPI ?**  
Il sert la page et expose le chat et le PDF. Les schémas définissent la forme des filtres et des réponses. Le navigateur peut afficher directement les valeurs et les preuves.

**Comment distinguez-vous « comment calculer la croissance » et « quelle croissance à Fès » ?**  
Le routeur cherche une demande de méthode ou une sélection chiffrée. Pour calculer une croissance, je dois connaître les deux périodes. Une ambiguïté appelle une précision.

**Pourquoi trois outils pour le RAG ?**  
EmbeddingGemma représente le sens par un vecteur. Chroma retrouve les sections proches. Qwen reçoit les passages pour proposer une réponse et des identifiants. Ollama sert les deux modèles et LangChain relie les appels.

**Pourquoi découper par section ?**  
La définition et ses conditions restent ensemble. Un identifiant tel que `formules.md#croissance` permet d’ouvrir précisément la section qui justifie la réponse.

**Le modèle a-t-il écrit la réponse affichée sur Azure ?**  
Dans l’exemple de croissance, il a proposé une rédaction et une citation. La comparaison des phrases a déclenché le repli. L’utilisateur a lu le passage original. Le champ `statut_redaction` permet de le vérifier.

**Comment empêchez-vous un nombre inventé ?**  
Python calcule les mesures et prépare les lignes autorisées. Pour le parcours français avec rédaction assistée, un brouillon divergent déclenche le rendu de référence. Le PDF recalcule les KPI côté serveur.

**Pourquoi 7 065 et quelle table fait foi ?**  
Juillet 2025 à Agadir contient cinq lignes. La somme des ATI vaut 1 149 + 1 288 + 1 394 + 1 562 + 1 672. Les trois tables sont validées mais cette mesure vient uniquement de `performance.qvd`.

**Pourquoi inclure le marché dans la clé ?**  
Pour éviter d’associer une ligne à celles de plusieurs marchés. Les clés doivent être uniques et identiques dans les trois fichiers.

**Pourquoi la DMS ne vaut-elle pas 3 dans le test ?**  
Février compte trois fois plus d’arrivées que janvier. Les 140 nuitées divisées par les 40 arrivées donnent 3,5. Une moyenne mensuelle simple perd cette pondération.

**Que faites-vous si une valeur manque ?**  
Je distingue une sélection vide, une somme observée à zéro et un ratio indéfini parce que le dénominateur vaut zéro. Seul le deuxième cas est une mesure égale à zéro.

**Peut-on conclure que 42 % des sièges sont occupés ?**  
Non. Le rapport entre 1 261 arrivées et 3 003 sièges rapproche deux populations potentiellement différentes. Il faudrait les passagers transportés et la capacité correspondante.

**La baisse injectée de 40 % est-elle retrouvée ?**  
Le coefficient 0,60 modifie un scénario sans choc. La croissance annuelle compare deux observations différentes, 1 261 et 1 996, soit −36,82 %.

**Pourquoi une fidélité de 1 avec seulement trois réponses ?**  
Seules les trois réponses documentaires communes sont notées sur cet axe. Cinq refus excessifs échappent à cette moyenne. Je présente donc à côté 3/8 réponses avec citation attendue.

**Pourquoi ne pas choisir automatiquement cinq passages ?**  
Deux passages de plus n’ont amélioré ni le nombre de réponses ni les citations. La note de fidélité de DOC-05 a changé malgré le même texte. Il faudrait davantage de questions et un juge indépendant.

**Les essais RAGAS évaluent-ils cette version Azure ?**  
Ce sont des essais locaux du 5 décembre au seuil 0,70. Le service actuel utilise 0,60. Je ne transpose pas ces scores au déploiement.

**Quelles langues sont prouvées ici ?**  
Les échanges joints montrent notamment le français, l’anglais et une requête darija. L’interface propose aussi arabe, espagnol et turc. Une phrase réussie ne mesure pas la qualité générale dans une langue.

## Déploiement d’applications IA

**Comment remonter de l’URL au code ?**  
Je pars de la révision prête, je compare ses deux digests à ceux publiés par le workflow 49042449338, puis je vérifie son commit `9481ef1d` sur main.

**Pourquoi deux images ?**  
L’une contient FastAPI, le corpus et les QVD. L’autre contient Ollama et les modèles. La communication reste sur la boucle locale de la réplique. Seule l’application est exposée en HTTPS.

**Que se passe-t-il au démarrage ?**  
L’application contrôle les QVD, attend Ollama, interroge Qwen et reconstruit Chroma avec EmbeddingGemma. Ensuite Uvicorn démarre. Un premier accès après mise à zéro peut attendre.

**Pourquoi conserver un digest en plus du SHA Git ?**  
Le SHA désigne le code. Le digest désigne le contenu publié d’une image. La révision référence les deux empreintes contrôlées après publication.

**À quoi sert OIDC ?**  
GitHub échange l’identité du job contre un accès temporaire de gestion Azure. Pour ACR, les autorisations sont séparées entre publication par la CI et lecture par Container Apps.

**Quelles protections restent limitées ?**  
La démonstration exige une authentification sauf sur la santé et limite les POST et leur taille. Elle ne fournit ni séparation des droits par module ni audit institutionnel. Les données sont synthétiques.

**Pourquoi une seule réplique au maximum ?**  
Le minimum zéro limite l’usage au repos. Le plafond un borne les ressources de calcul, avec une contrepartie sur la concurrence. Le registre reste une ressource distincte.

**Pourquoi 92 %, 92,3 % et 91,64 % ?**  
Pytest affiche la couverture Python arrondie. Sonar combine les rapports sur le périmètre global, puis distingue le nouveau code. Le Quality Gate a réussi avec un seuil de 80 % sur ce dernier.

**Un bon Quality Gate prouve-t-il que les réponses sont correctes ?**  
Il vérifie des règles de qualité du code. Les cas annotés, les calculs manuels et les citations apportent d’autres preuves sur le comportement.

**Pourquoi 44 secondes sur Azure et 1,67 seconde avec k6 ?**  
La première mesure porte sur une seule requête distante. La seconde est un p95 de deux requêtes documentaires locales à chaud. Ces conditions ne permettent pas d’isoler le coût du démarrage.

**Le service peut-il accueillir 50 personnes ?**  
Je ne l’ai pas établi. Les essais montent à six utilisateurs virtuels avec fournisseur simulé et un avec Ollama réel. Le quota de démonstration est partagé.

**Que montre MLflow ?**  
Il relie les paramètres aux métriques et aux exports question par question. On peut ouvrir DOC-05 dans les deux runs pour comprendre la variation de fidélité.

**Peut-on y charger les données réelles de l’ONMT ?**  
Ce démonstrateur est réservé aux données synthétiques. Le CPS impose notamment l’hébergement au Maroc et des contrôles d’accès qui dépassent la démonstration en France Central.

