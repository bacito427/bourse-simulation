"""Télécharge les cours quotidiens (Yahoo Finance, source gratuite et non officielle)."""
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests

URL = "https://query1.finance.yahoo.com/v8/finance/chart/{}"


def lire_reponse(contenu: dict) -> pd.Series:
    r = contenu["chart"]["result"][0]
    fuseau = r["meta"]["exchangeTimezoneName"]
    jours = (pd.to_datetime(r["timestamp"], unit="s", utc=True)
             .tz_convert(fuseau).normalize().tz_localize(None))
    ind = r["indicators"]
    cours = ind["adjclose"][0]["adjclose"] if "adjclose" in ind else ind["quote"][0]["close"]
    s = pd.Series(cours, index=jours, dtype=float).dropna()
    return s[~s.index.duplicated(keep="last")]


def telecharger(symbole: str, debut: pd.Timestamp) -> pd.Series:
    parametres = {"period1": int(debut.timestamp()), "period2": int(time.time()),
                  "interval": "1d", "events": "div,splits"}
    for essai in range(4):
        try:
            rep = requests.get(URL.format(symbole), params=parametres, timeout=30,
                               headers={"User-Agent": "Mozilla/5.0"})
            rep.raise_for_status()
            return lire_reponse(rep.json())
        except (requests.RequestException, KeyError, TypeError, IndexError) as erreur:
            if essai == 3:
                raise RuntimeError(f"Cours indisponibles pour {symbole}") from erreur
            time.sleep(5 * 2 ** essai)


def assembler(series: dict, actions: list, etf: str, change: str) -> pd.DataFrame:
    """Tableau des cours en euros, sur les jours d'ouverture de la bourse américaine."""
    brut = pd.DataFrame(series).sort_index()
    ouverts = brut[actions].notna().sum(axis=1) >= brut[actions].ffill().notna().sum(axis=1) / 2
    ouverts &= brut[actions].notna().any(axis=1)
    complet = brut.ffill(limit=5)
    euros = complet[actions].div(complet[change], axis=0)
    euros[etf] = complet[etf]
    return euros[ouverts]


def charger(config: dict, en_plus=()) -> pd.DataFrame:
    debut = pd.Timestamp(config["debut_test_passe"], tz="UTC") - pd.Timedelta(days=400)
    actions = config["actions"] + [a for a in dict.fromkeys(en_plus) if a not in config["actions"]]
    symboles = actions + [config["etf_monde"], config["taux_change"]]
    with ThreadPoolExecutor(4) as groupe:
        series = dict(zip(symboles, groupe.map(lambda s: telecharger(s, debut), symboles)))
    return assembler(series, actions, config["etf_monde"], config["taux_change"])
