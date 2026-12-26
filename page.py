"""Prépare les données de la page web (site/donnees.json)."""
import json
from pathlib import Path

import pandas as pd


def arrondir(s: pd.Series, decimales: int = 4) -> list:
    return [None if pd.isna(v) else round(float(v), decimales) for v in s]


def bloc(res: dict, pas: int = 1) -> dict:
    index = res["Robot"].valeur.index
    garder = sorted({*range(0, len(index), pas), len(index) - 1}) if len(index) else []
    return {
        "dates": [f"{index[i]:%Y-%m-%d}" for i in garder],
        "verse": arrondir(res["Robot"].verse.iloc[garder], 2),
        "portefeuilles": {nom: {
            "valeur": arrondir(r.valeur.iloc[garder], 2),
            "performance": arrondir((r.indice.iloc[garder] - 1) * 100, 2),
            "positions": {t: round(float(v), 2) for t, v in r.positions.items()},
            "achats": {t: {"date": a["date"], "premier": round(a["premier"], 2),
                           "prix": round(a["prix"], 2)}
                       for t, a in r.achats.items()},
            "liquide": round(r.liquide, 2),
            "mouvements": r.journal[-24:],
        } for nom, r in res.items()},
    }


def ecrire(chemin: Path, prix, direct: dict, passe: dict, decisions: list, debut: str) -> None:
    detenues = decisions[-1]["choix"] if decisions else {}
    cours = prix.iloc[-127:]
    donnees = {
        "cours_du": f"{prix.index[-1]:%Y-%m-%d}",
        "debut": debut,
        "direct": bloc(direct),
        "passe": bloc(passe, 5),
        "decisions": decisions[::-1],
        "cours": {"dates": [f"{d:%Y-%m-%d}" for d in cours.index],
                  "actions": {t: arrondir(cours[t], 2) for t in detenues}},
    }
    chemin.write_text(json.dumps(donnees, ensure_ascii=False, separators=(",", ":"),
                                 allow_nan=False), encoding="utf-8")
