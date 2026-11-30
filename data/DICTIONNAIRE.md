# Dictionnaire des données synthétiques

Chaque fichier contient une ligne par triplet `(mois, destination, marche)`.
Le jeu couvre janvier 2024 à décembre 2026 inclus, soit 36 mois, 4 destinations
et 5 marchés. Les trois fichiers ont chacun les mêmes 720 clés.

| Fichier | Champ | Type | Définition et unité |
| --- | --- | --- | --- |
| Les trois QVD | `mois` | Texte `AAAA-MM` | Mois civil |
| Les trois QVD | `destination` | Texte | Agadir, Casablanca, Fès ou Marrakech |
| Les trois QVD | `marche` | Texte | Marché d’origine parmi Allemagne, Espagne, France, Italie et Royaume-Uni |
| `performance.qvd` | `ati` | Entier ≥ 0 | Nombre d’arrivées touristiques internationales |
| `performance.qvd` | `nuitees` | Entier ≥ 0 | Nombre de nuitées correspondant aux arrivées du prototype |
| `commercial.qvd` | `sieges` | Entier ≥ 0 | Nombre de sièges aériens offerts |
| `finance.qvd` | `budget_engage_mad` | Entier ≥ 0 | Montant du budget engagé, en dirhams marocains entiers |

La graine `2026` fixe les tirages du générateur. Les coefficients mensuels
accentuent juillet et août. En août 2025, pour Marrakech et le marché France,
le générateur applique un facteur de 60 % aux arrivées avant de calculer les
nuitées. La réduction de 40 % vise le scénario simulé sans choc pour cette
même ligne. La croissance sur un an compare deux lignes distinctes.

Le lecteur contrôle les colonnes, la validité des mois, les libellés, les
mesures et l’unicité de la clé. Il exige les mêmes clés dans les trois QVD
avant de joindre les lignes. Une clé répétée pourrait multiplier les lignes
lors de la jointure puis gonfler les totaux. Joindre sur les trois champs
conserve la granularité d’origine. Le lecteur accepte un sous-ensemble
cohérent de clés, ce qui permet les jeux de test et les périodes partielles.
