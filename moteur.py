"""Moteur de la simulation : aucun argent réel, aucun ordre envoyé."""
from dataclasses import dataclass, field

import pandas as pd


@dataclass
class Resultat:
    valeur: pd.Series
    verse: pd.Series
    indice: pd.Series  # performance hors versements, départ à 1
    positions: dict
    liquide: float
    journal: list = field(default_factory=list)


def choisir_tendance(historique: pd.DataFrame, nombre: int, jours: int) -> list[str]:
    """Les actions qui ont le plus monté sur la période, seulement si elles ont monté."""
    if len(historique) <= jours:
        return []
    hausse = (historique.iloc[-1] / historique.iloc[-1 - jours] - 1).dropna()
    return list(hausse[hausse > 0].nlargest(nombre).index)


def simuler(prix, debut, versement, cout, choisir, places=None) -> Resultat:
    """Le premier jour de bourse de chaque mois : versement, puis rééquilibrage.

    Le choix utilise les cours de la veille et l'achat se fait au cours du jour,
    pour ne jamais utiliser une information du futur. `choisir` reçoit les cours
    jusqu'à la veille. Avec `places`, chaque choix reçoit 1/places du total et
    les places vides restent en argent liquide.
    """
    parts, liquide, verse, niveau = {}, 0.0, 0.0, 1.0
    valeurs, versements, indices, journal = {}, {}, {}, []
    mois, precedente = None, None
    connus = prix.ffill()  # une action retirée de la bourse garde son dernier cours jusqu'à la vente

    for i, jour in enumerate(prix.index):
        if jour < pd.Timestamp(debut):
            continue
        cours = connus.iloc[i]
        avant = liquide + sum(n * cours[t] for t, n in parts.items())
        if precedente:
            niveau *= avant / precedente
        apres = avant

        if (jour.year, jour.month) != mois:
            mois = (jour.year, jour.month)
            verse += versement
            total = avant + versement
            choix = [t for t in choisir(prix.iloc[:i]) if pd.notna(prix.iloc[i][t])]
            div = places or max(len(choix), 1)
            anciennes = {t: n * cours[t] for t, n in parts.items()}

            def frais_pour(net):
                return cout * sum(
                    abs((net / div if t in choix else 0.0) - anciennes.get(t, 0.0))
                    for t in set(choix) | set(anciennes))

            # Les frais dépendent des montants échangés, eux-mêmes réduits par les frais.
            net = total
            for _ in range(50):
                net = total - frais_pour(net)
            frais = total - net
            nouvelles = {t: net / div for t in choix}
            liquide = net - sum(nouvelles.values())
            parts = {t: v / cours[t] for t, v in nouvelles.items()}
            apres = net
            niveau *= apres / total
            journal.append({
                "date": jour.date().isoformat(),
                "achats": sorted(set(choix) - set(anciennes)),
                "ventes": sorted(set(anciennes) - set(choix)),
                "gardees": sorted(set(choix) & set(anciennes)),
                "frais": frais,
            })

        valeurs[jour], versements[jour], indices[jour] = apres, verse, niveau
        precedente = apres

    derniers = connus.iloc[-1] if len(prix) else {}
    return Resultat(
        pd.Series(valeurs, dtype=float), pd.Series(versements, dtype=float),
        pd.Series(indices, dtype=float),
        {t: n * derniers[t] for t, n in parts.items()}, liquide, journal)


def pire_chute(indice: pd.Series) -> float:
    if indice.empty:
        return 0.0
    return float((indice / indice.cummax().clip(lower=1.0) - 1).min())
