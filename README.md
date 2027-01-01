# Simulation de bourse

Un robot place **10 € fictifs par mois** sur des actions qui bougent beaucoup. Aucun argent réel, aucun ordre envoyé, aucune API payante.

Claude gère aussi son propre portefeuille fictif, avec les mêmes 10 € par mois.

**[Ouvrir la page interactive](https://bacito427.github.io/bourse-simulation/)**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="resultats/graphiques/performance_sombre.svg">
  <img alt="Performance comparée des portefeuilles fictifs" src="resultats/graphiques/performance_clair.svg">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="resultats/graphiques/actions_sombre.svg">
  <img alt="Cours des actions choisies par Claude sur 6 mois" src="resultats/graphiques/actions_clair.svg">
</picture>

- [Simulation en cours](resultats/simulation.md)
- [Test sur le passé](resultats/test_passe.md)

## Comment le robot décide

Au premier jour de bourse de chaque mois, il ajoute 10 €, puis répartit le tout entre les 3 actions de la liste dont le **score de tendance** est le plus élevé. Ce score est la moyenne des hausses sur environ 4, 6 et 8 mois. S'il y a moins de 3 scores positifs, il garde le reste en argent liquide. C'est une stratégie de **tendance** (momentum en anglais) : on parie que ce qui monte continue un peu de monter.

Ces règles et la liste de 76 actions s'appliquent depuis janvier 2027. Les achats du 28/12/2026 gardent les anciennes règles (19 actions, hausse sur 6 mois), rangées dans `regles_avant` de `config.json`.

On le compare à deux façons simples d'investir les mêmes 10 € : un **ETF Monde** (un panier de plus de 1 000 entreprises) et toutes les actions de la liste à parts égales.

## Comment Claude décide

Une fois par semaine, Claude lit les actualités et les cours, puis garde ou change ses actions. Chaque décision et ses raisons sont dans `decisions_claude.json`. Elle s'applique au cours de clôture du jour de bourse **suivant**, et l'historique GitHub montre qu'elle a été écrite avant. Une action ne peut pas dépasser 40 % au moment de la décision.

Claude n'apparaît pas dans le test sur le passé : il pourrait déjà connaître la suite, donc le résultat ne prouverait rien.

## Limites

- Le robot suit des règles fixes. Seul le portefeuille « Claude » dépend de l'actualité.
- La simulation compte 0,25 % de frais par achat ou vente, et suppose qu'on peut acheter des morceaux d'action. Les impôts ne sont pas comptés.
- Les cours viennent de Yahoo Finance, une source gratuite et non officielle qui peut tomber en panne.
- L'historique est recalculé à chaque passage avec les règles de `config.json`. Pour changer de règles sans réécrire le passé, il faut ranger les anciennes dans `regles_avant`.

## Que valent les nouvelles règles ?

Vérification du 01/01/2027, avec 10 € par mois et les mêmes 3 actions au maximum :

| Portefeuille | 2021-2023 (360 € versés) | 2024-2026 (360 € versés) |
|---|---:|---:|
| Nouveau robot, 76 actions | 729 € | 1 392 € |
| Ancienne règle de 6 mois, 76 actions | 888 € | 977 € |
| Nouveau robot, 30 actions populaires fin 2020 | 458 € | 319 € |
| Nouveau robot, sans Palantir, Micron et Western Digital | non mesuré | 380 € |
| ETF Monde | 408 € | 454 € |

- Sur 2021-2023, l'ancienne règle faisait mieux. Le nouveau réglage n'aurait donc pas été choisi avec ces seules années.
- Presque toute l'avance de 2024-2026 vient de trois actions.
- La liste a été écrite en 2027, en connaissant déjà la suite. Seule la simulation en cours pourra départager les portefeuilles.
