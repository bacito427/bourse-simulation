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

Au premier jour de bourse de chaque mois, il ajoute 10 €, puis répartit le tout entre les 3 actions de la liste qui ont le plus monté sur environ 6 mois. S'il y en a moins de 3 en hausse, il garde le reste en argent liquide. C'est une stratégie de **tendance** (momentum en anglais) : on parie que ce qui monte continue un peu de monter.

On le compare à deux façons simples d'investir les mêmes 10 € : un **ETF Monde** (un panier de plus de 1 000 entreprises) et toutes les actions de la liste à parts égales.

## Comment Claude décide

Une fois par semaine, Claude lit les actualités et les cours, puis garde ou change ses actions. Chaque décision et ses raisons sont dans `decisions_claude.json`. Elle s'applique au cours de clôture du jour de bourse **suivant**, et l'historique GitHub montre qu'elle a été écrite avant. Une action ne peut pas dépasser 40 % au moment de la décision.

Claude n'apparaît pas dans le test sur le passé : il pourrait déjà connaître la suite, donc le résultat ne prouverait rien.

## Limites

- Le robot suit des règles fixes. Seul le portefeuille « Claude » dépend de l'actualité.
- La simulation compte 0,25 % de frais par achat ou vente, et suppose qu'on peut acheter des morceaux d'action. Les impôts ne sont pas comptés.
- Les cours viennent de Yahoo Finance, une source gratuite et non officielle qui peut tomber en panne.
- L'historique est recalculé à chaque passage avec les règles de `config.json`. Changer ces règles change donc aussi le passé affiché.

## Le même robot avec une autre liste

Test fait une seule fois, le 26/12/2026, sur 30 actions populaires fin 2020 (Zoom, Peloton, Beyond Meat, Tesla, Nvidia...). Avec les mêmes règles et 720 € versés depuis janvier 2021, le robot finit à 919 €, contre 1 114 € pour l'ETF Monde, avec une chute de 61 % en route. Le très beau résultat du test sur le passé vient donc beaucoup du choix de la liste.
