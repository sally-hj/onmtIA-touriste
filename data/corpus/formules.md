# Formules des indicateurs du prototype

## Totaux additifs
<!-- fragment: totaux -->

Sur les lignes filtrées, les ATI valent `somme(ati)` en arrivées et les nuitées
valent `somme(nuitees)` en nuits. Les sièges offerts valent `somme(sieges)` en
sièges. Le budget engagé vaut `somme(budget_engage_mad)` en MAD.

## Calcul de la DMS
<!-- fragment: dms -->

Pour calculer la durée moyenne de séjour (DMS), on divise `somme(nuitees)` par
`somme(ati)` sur les lignes filtrées. L’unité est la nuitée par arrivée.
Le ratio agrégé pondère chaque ligne par son nombre d’arrivées. Si la somme
des arrivées est nulle, la DMS est indéfinie.

## Croissance des arrivées
<!-- fragment: croissance -->

La croissance des ATI en pourcentage vaut
`100 × (somme(ati) période / somme(ati) référence − 1)`. Les deux périodes
doivent être explicites et utilisent les mêmes filtres de destination et de marché.
Si la période de référence contient zéro arrivée, le taux est indéfini.

## Ratios entre modules
<!-- fragment: ratios-croises -->

Le budget par arrivée vaut `somme(budget_engage_mad) / somme(ati)` en MAD par
arrivée. Les arrivées par siège valent `somme(ati) / somme(sieges)`. Ces ratios
portent sur les clés communes des tables. Un dénominateur nul rend le ratio indéfini.

## Résultat absent et total nul
<!-- fragment: resultat-absent -->

Une sélection vide produit une valeur absente. Un total sur des lignes présentes
peut valoir zéro. Un ratio avec dénominateur nul est indéfini. Les calculs sur les
données tabulaires du prototype sont exécutés par le module Python des indicateurs.
