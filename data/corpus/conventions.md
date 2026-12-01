# Conventions des tables de démonstration

## Clé commune et jointure
<!-- fragment: cle -->

La clé unique est le triplet `(mois, destination, marche)`. Le mois civil est
un texte AAAA-MM, la destination est une ville et le marché désigne l’origine.
Les trois QVD partagent les mêmes clés pour une jointure un-à-un. Une clé
dupliquée peut multiplier les lignes et fausser les sommes.

## Table Performance
<!-- fragment: performance -->

`performance.qvd` contient `ati` (arrivées touristiques internationales) et
`nuitees` (nuits de séjour). Les deux mesures sont des entiers positifs ou nuls
pour chaque mois, destination et marché d’origine.

## Table Commercial
<!-- fragment: commercial -->

`commercial.qvd` contient `sieges`, le nombre entier positif ou nul de sièges
aériens offerts par mois, destination et marché d’origine.

## Table Finance
<!-- fragment: finance -->

`finance.qvd` contient `budget_engage_mad`, un montant engagé exprimé en
dirhams marocains entiers, positif ou nul, par mois, destination et marché
d’origine.

## Filtres et périmètre
<!-- fragment: periode -->

Les deux bornes mensuelles sont inclusives. L’absence de filtre de destination
ou de marché agrège toutes les valeurs disponibles sur cette dimension.
Les données couvrent janvier 2024 à décembre 2026 et sont synthétiques.
