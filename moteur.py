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
    achats: dict = field(default_factory=dict)  # date et prix moyen des actions détenues


def choisir_tendance(historique: pd.DataFrame, nombre: int, jours) -> list[str]:
    """Les actions qui ont le plus monté, classées par la moyenne de plusieurs
    fenêtres (ex. 4, 6 et 8 mois). Avec une seule fenêtre, se comporte comme avant.
    Seulement les titres en hausse sur le score moyen."""
    if isinstance(jours, int):
        jours = [jours]
    if any(len(historique) <= j for j in jours):
        return []
    hausse = sum((historique.iloc[-1] / historique.iloc[-1 - j] - 1).dropna()
                 for j in jours) / len(jours)
    return list(hausse[hausse > 0].nlargest(nombre).index)


def simuler(prix, debut, versement, cout, choisir=None, places=None,
            decisions=None) -> Resultat:
    """Le premier jour de bourse de chaque mois : versement, puis rééquilibrage.

    Le choix utilise les cours de la veille et l'achat se fait au cours du jour,
    pour ne jamais utiliser une information du futur. `choisir` reçoit les cours
    jusqu'à la veille. Avec `places`, chaque choix reçoit 1/places du total et
    les places vides restent en argent liquide.

    Avec `decisions` (liste de couples date, {action: part du total}), c'est la
    dernière décision prise avant le jour même qui compte. Une nouvelle décision
    déclenche un rééquilibrage dès le jour de bourse suivant.
    """
    parts, liquide, verse, niveau = {}, 0.0, 0.0, 1.0
    achats = {}
    valeurs, versements, indices, journal = {}, {}, {}, []
    mois, precedente, appliquee = None, None, None
    connus = prix.ffill()  # une action retirée de la bourse garde son dernier cours jusqu'à la vente

    for i, jour in enumerate(prix.index):
        if jour < pd.Timestamp(debut):
            continue
        cours = connus.iloc[i]
        avant = liquide + sum(n * cours[t] for t, n in parts.items())
        if precedente:
            niveau *= avant / precedente
        apres = avant

        nouveau_mois = (jour.year, jour.month) != mois
        decision = max((d for d in decisions or [] if pd.Timestamp(d[0]) < jour),
                       key=lambda d: d[0], default=None)
        if nouveau_mois or decision != appliquee:
            mois, appliquee = (jour.year, jour.month), decision
            apport = versement if nouveau_mois else 0.0
            verse += apport
            total = avant + apport
            if decisions is None:
                noms = [t for t in choisir(prix.iloc[:i]) if pd.notna(prix.iloc[i][t])]
                cibles = {t: 1 / (places or len(noms)) for t in noms}
            else:
                cibles = {t: p for t, p in (decision[1] if decision else {}).items()
                          if pd.notna(prix.iloc[i][t])}
            choix = list(cibles)
            anciennes = {t: n * cours[t] for t, n in parts.items()}

            def frais_pour(net):
                return cout * sum(
                    abs(net * cibles.get(t, 0.0) - anciennes.get(t, 0.0))
                    for t in set(choix) | set(anciennes))

            # Les frais dépendent des montants échangés, eux-mêmes réduits par les frais.
            net = total
            for _ in range(50):
                net = total - frais_pour(net)
            frais = total - net
            nouvelles = {t: net * p for t, p in cibles.items()}
            liquide = net - sum(nouvelles.values())
            anciennes_parts, parts = parts, {t: v / cours[t] for t, v in nouvelles.items()}
            ordres = []
            for t in sorted(set(parts) | set(anciennes_parts)):
                avant_t, apres_t = anciennes_parts.get(t, 0.0), parts.get(t, 0.0)
                montant = (apres_t - avant_t) * cours[t]
                if abs(montant) >= 0.005:
                    ordres.append({"action": t, "sens": "Achat" if montant > 0 else "Vente",
                                   "cours": float(cours[t]), "montant": float(abs(montant))})
                if not apres_t:
                    achats.pop(t, None)
                elif not avant_t:
                    achats[t] = {"date": jour.date().isoformat(), "premier": float(cours[t]),
                                 "prix": float(cours[t])}
                elif montant > 0:  # renforcement : le prix d'achat devient une moyenne
                    achats[t]["prix"] = float((achats[t]["prix"] * avant_t + montant) / apres_t)
            apres = net
            niveau *= apres / total
            journal.append({
                "date": jour.date().isoformat(),
                "achats": sorted(set(choix) - set(anciennes)),
                "ventes": sorted(set(anciennes) - set(choix)),
                "gardees": sorted(set(choix) & set(anciennes)),
                "frais": frais,
                "ordres": ordres,
            })

        valeurs[jour], versements[jour], indices[jour] = apres, verse, niveau
        precedente = apres

    derniers = connus.iloc[-1] if len(prix) else {}
    return Resultat(
        pd.Series(valeurs, dtype=float), pd.Series(versements, dtype=float),
        pd.Series(indices, dtype=float),
        {t: n * derniers[t] for t, n in parts.items()}, liquide, journal, achats)


def pire_chute(indice: pd.Series) -> float:
    if indice.empty:
        return 0.0
    return float((indice / indice.cummax().clip(lower=1.0) - 1).min())
