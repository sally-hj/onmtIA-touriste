# Démonstration en cinq minutes

## Avant d’afficher l’écran

- Ouvrir [l’application Azure](https://ca-onmt-ai.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io/) et se connecter hors projection avec les identifiants reçus séparément. Vérifier [/health](https://ca-onmt-ai.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io/health). Laisser la session ouverte.
- Préparer trois onglets de l’application. Garder le premier en français pour la question documentaire. Dans les deux autres, préparer **Analyse intermodules** et **Rapport**, avec début et fin août 2025, Marrakech, France, comparaison décochée. Générer une première fois les deux vues pour disposer de résultats si la réponse suivante tarde.
- Ouvrir le [rapport de soutenance](rapport.pdf) aux pages 4, 7 et 13, la [note téléchargée](rapport-touristique.pdf) et le [workflow réussi](https://github.com/sally-hj/onmtIA-touriste/actions/runs/49042449338). Ne projeter ni le terminal de connexion ni les paramètres du compte.
- Prévoir le secours Docker avant le cours. La démo est limitée à 12 POST par minute pour toute l’instance. Ne pas multiplier les envois pendant l’attente.

## Chronomètre

| Temps | Écran et manipulation | Phrase à dire ou preuve à ouvrir |
| --- | --- | --- |
| 0:00–0:15 | **Question documentaire**, français. Envoyer immédiatement « Comment calcule-t-on la croissance des ATI ? » | « Je vais distinguer une formule retrouvée dans un texte et une valeur calculée sur des données synthétiques. » |
| 0:15–1:05 | Pendant l’attente, afficher la page 4. Montrer les trois distances puis la page 13. Revenir à la réponse et déplier la citation. | « EmbeddingGemma encode la question. Chroma retrouve les passages et Qwen propose une réponse. Une requête documentaire Azure a pris environ 44 secondes. » Montrer `formules.md#croissance`, les filtres identiques et la référence non nulle. Si la réponse tarde, montrer la trace p. 7 et avancer. |
| 1:05–1:45 | **Analyse intermodules**, cocher **Votre question**, passer en anglais. Saisir « How many international tourist arrivals were recorded in Agadir in July 2025? » | Montrer **7 065 arrivées**, Agadir, juillet 2025, tous marchés. Ouvrir le volet de preuves. « Python additionne les cinq lignes du champ ati dans performance.qvd. » |
| 1:45–2:35 | Revenir au français, décocher **Votre question**. Sélectionner début et fin **2025-08**, **Marrakech**, **France**, sans comparaison. Envoyer. | « La même clé relie Performance, Commercial et Finance. » Pointer **1 261 arrivées**, **3 003 sièges**, **340 416 MAD**, puis les trois fichiers et les ratios. En cas de délai, montrer la vue préparée. |
| 2:35–3:25 | **Rapport**, reprendre les mêmes filtres. Envoyer, puis cliquer sur **Télécharger le rapport PDF** et ouvrir les deux pages. | Comparer les trois valeurs à celles de l’analyse. « La note interprète les ratios. Les 0,4199 arrivée par siège ne mesurent pas le remplissage des vols. Il faudrait vérifier les populations comparées. » Montrer la mention synthétique et les formules. |
| 3:25–3:55 | **Analyse intermodules**, **Votre question**, français. « Combien d’ATI à Agadir en janvier 2027 ? » | « Aucune ligne pour ces filtres. La série s’arrête en décembre 2026. Afficher zéro serait trompeur. » |
| 3:55–4:20 | Choisir darija dans le sélecteur, texte libre. Coller la phrase ci-dessous. | Montrer **1 261** et la lecture de droite à gauche. « Le choix de langue change la restitution. Le calcul reste celui de Marrakech. » |
| 4:20–5:00 | Ouvrir le workflow et la page 13. Terminer sur les pages 9 et 11 si le temps le permet. | « Les 87 tests et le Quality Gate ont réussi. Les images sont reliées à la révision par leurs empreintes. Le principal point à améliorer reste le refus excessif sur cinq des huit questions documentaires évaluées. » |

**Texte darija testé sur Azure**

شحال من وافد دولي فمراكش فغشت ٢٠٢٥ من فرنسا؟

Réponse obtenue · « الوافدين الدوليين — 1261 وافد ». Les [échanges enregistrés](preuves/azure.json) permettent de montrer le résultat si Internet se coupe. Présenter ces traces comme des réponses enregistrées.

## Secours Docker sur le Mac

Le parcours avec Ollama sur l’hôte est documenté dans le README et dans `artifacts/phase6/smoke-local.txt`. Avant la séance, démarrer Docker Desktop et Ollama, vérifier avec `ollama list` la présence de `qwen2.5:3b` et `embeddinggemma:300m`. Conserver l’image locale `onmt-ia-touriste:phase6`. Si nécessaire, la reconstruire **avant** de perdre le réseau, depuis la racine du dépôt.

```sh
docker buildx build --platform linux/amd64 --load --tag onmt-ia-touriste:phase6 .
```

Dans zsh, utiliser un identifiant local et un mot de passe de démonstration d’au moins 16 caractères, saisis hors projection. Le port 8006 côté Mac redirige vers 8000 dans le conteneur. La commande ci-dessous adapte la liaison de port du README.

```sh
read -r "ONMT_DEMO_USER?Identifiant local : "
read -rs "ONMT_DEMO_PASSWORD?Mot de passe local : "
echo
export ONMT_DEMO_USER ONMT_DEMO_PASSWORD
docker run --rm -d --name onmt-soutenance --platform linux/amd64 \
  -p 127.0.0.1:8006:8000 -e ONMT_DEMO_USER -e ONMT_DEMO_PASSWORD \
  -e ONMT_OLLAMA_URL=http://host.docker.internal:11434 onmt-ia-touriste:phase6
docker logs --tail 30 -f onmt-soutenance
```

Quitter le suivi avec Ctrl+C, puis exécuter `curl -fsS http://127.0.0.1:8006/health`. Ouvrir http://127.0.0.1:8006/ et reprendre les mêmes questions. Les journaux historiques confirment la santé, le refus sans identifiants, la citation et les 7 065 arrivées. La note jointe est le recours hors ligne pour le PDF.

```sh
docker stop onmt-soutenance
unset ONMT_DEMO_USER ONMT_DEMO_PASSWORD
```

Autre contrôle disponible, port 8006 libre et poids sous `~/.ollama/models`, depuis la racine : `bash deployment/test-local.sh`. Ce test Compose avec Ollama interne s’arrête automatiquement. Sur le Mac ARM, éviter sa variante `--amd64`, dont le démarrage Ollama a échoué sous QEMU. Le runner Linux a validé les deux images amd64.

