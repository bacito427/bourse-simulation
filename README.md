# Simulation de bourse

Un robot place **10 € fictifs par mois** sur des actions qui bougent beaucoup. Aucun argent réel, aucun ordre envoyé, aucune API payante.

- [Simulation en cours](resultats/simulation.md)
- [Test sur le passé](resultats/test_passe.md)

## Comment le robot décide

Au premier jour de bourse de chaque mois, il ajoute 10 €, puis répartit le tout entre les 3 actions de la liste qui ont le plus monté sur environ 6 mois. S'il y en a moins de 3 en hausse, il garde le reste en argent liquide. C'est une stratégie de **tendance** (momentum en anglais) : on parie que ce qui monte continue un peu de monter.

On le compare à deux façons simples d'investir les mêmes 10 € : un **ETF Monde** (un panier de plus de 1 000 entreprises) et toutes les actions de la liste à parts égales.

## Limites

- Le robot suit des règles fixes. Ce n'est pas Claude qui réfléchit chaque jour.
- La simulation compte 0,25 % de frais par achat ou vente, et suppose qu'on peut acheter des morceaux d'action. Les impôts ne sont pas comptés.
- Les cours viennent de Yahoo Finance, une source gratuite et non officielle qui peut tomber en panne.
- L'historique est recalculé à chaque passage avec les règles de `config.json`. Changer ces règles change donc aussi le passé affiché.

## Le même robot avec une autre liste

Test fait une seule fois, le 26/12/2026, sur 30 actions populaires fin 2020 (Zoom, Peloton, Beyond Meat, Tesla, Nvidia...). Avec les mêmes règles et 720 € versés depuis janvier 2021, le robot finit à 919 €, contre 1 114 € pour l'ETF Monde, avec une chute de 61 % en route. Le très beau résultat du test sur le passé vient donc beaucoup du choix de la liste.
