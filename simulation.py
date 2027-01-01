"""Lance la simulation et écrit les rapports dans resultats/."""
import json
from pathlib import Path

import pandas as pd

from donnees import charger
from graphiques import dessiner, image
from moteur import choisir_tendance, pire_chute, simuler
from page import ecrire

ICI = Path(__file__).parent
SORTIE = ICI / "resultats"


def lire_decisions(texte: str) -> list:
    """Décisions de Claude, de la plus ancienne à la plus récente."""
    decisions = sorted(json.loads(texte), key=lambda d: d["date"])
    if len({d["date"] for d in decisions}) != len(decisions):
        raise ValueError("Deux décisions portent la même date")
    for d in decisions:
        pd.Timestamp(d["date"])
        parts = [c["part"] for c in d["choix"].values()]
        if any(p <= 0 or p > 0.4 for p in parts) or sum(parts) > 1.000001:
            raise ValueError(f"Parts incorrectes dans la décision du {d['date']}")
    return decisions


def regles(c: dict, historique: pd.DataFrame, en_direct: bool) -> dict:
    """Règles du robot à cette date : un changement ne réécrit jamais les achats passés."""
    avant = c.get("regles_avant")
    if en_direct and avant and len(historique) \
            and historique.index[-1] <= pd.Timestamp(avant["jusqu_a_la_cloture_du"]):
        return avant
    return c


def comparer(prix: pd.DataFrame, debut: str, c: dict, decisions=None) -> dict:
    etf, n, en_direct = c["etf_monde"], c["nombre_actions"], decisions is not None
    titres = prix.drop(columns=etf)

    def robot(h):
        r = regles(c, h, en_direct)
        return choisir_tendance(h[r["actions"]], n, r["jours_tendance"])

    def liste(h):
        return list(h[regles(c, h, en_direct)["actions"]].iloc[-1].dropna().index) if len(h) else []

    commun = dict(debut=debut, versement=c["versement_mensuel"], cout=c["cout_par_transaction"])
    claude = {} if decisions is None else {"Claude": simuler(
        prix, decisions=[(d["date"], {t: x["part"] for t, x in d["choix"].items()})
                         for d in decisions], **commun)}
    return claude | {
        "Robot": simuler(titres, places=n, **commun, choisir=robot),
        "Toutes les actions de la liste": simuler(titres, choisir=liste, **commun),
        "ETF Monde": simuler(prix[[etf]], choisir=lambda h: [etf], **commun),
    }


def eur(x: float) -> str:
    return f"{x:.2f} €".replace(".", ",")


def pct(x: float) -> str:
    return f"{x * 100:+.1f} %".replace(".", ",")


def tableau(resultats: dict) -> str:
    lignes = ["| Portefeuille | Versé | Valeur | Gain ou perte | Performance* | Pire chute |",
              "|---|---:|---:|---:|---:|---:|"]
    for nom, r in resultats.items():
        v, w = r.valeur.iloc[-1], r.verse.iloc[-1]
        lignes.append(f"| {nom} | {eur(w)} | {eur(v)} | {eur(v - w)} ({pct(v / w - 1)}) "
                      f"| {pct(r.indice.iloc[-1] - 1)} | {pct(pire_chute(r.indice))} |")
    lignes.append("\n*Performance de la stratégie sans l'effet des versements.")
    return "\n".join(lignes)


def journal(r, limite: int = 12) -> str:
    lignes = ["| Date | Achats | Ventes | Gardées | Frais |", "|---|---|---|---|---:|"]
    for j in reversed(r.journal[-limite:]):
        noms = [", ".join(j[k]) or "-" for k in ("achats", "ventes", "gardees")]
        lignes.append(f"| {j['date']} | {' | '.join(noms)} | {eur(j['frais'])} |")
    return "\n".join(lignes)


def courbes(resultats: dict) -> pd.DataFrame:
    df = pd.DataFrame({nom: r.valeur for nom, r in resultats.items()})
    df.insert(0, "Versé", resultats["Robot"].verse)
    return df.round(4)


def detail(nom: str, r) -> str:
    pos = "\n".join(
        f"- {t} : {eur(v)}, premier achat le {pd.Timestamp(r.achats[t]['date']):%d/%m/%Y} "
        f"à {eur(r.achats[t]['premier'])}, prix moyen payé {eur(r.achats[t]['prix'])}"
        for t, v in r.positions.items())
    return (f"## {nom}\n\n**En portefeuille**\n\n{pos}\n- Argent liquide : {eur(r.liquide)}\n\n"
            f"**Derniers mouvements**\n\n{journal(r)}\n")


def explication(decision: dict) -> str:
    choix = "\n".join(f"- **{t}** ({c['part']:.0%}) : {c['raison']}"
                      for t, c in decision["choix"].items())
    return (f"## Dernière décision de Claude ({pd.Timestamp(decision['date']):%d/%m/%Y})\n\n"
            f"{decision['resume']}\n\n{choix}\n")


def rapport_direct(res: dict, dernier_jour, decisions: list) -> str:
    titre = "# Simulation en cours\n\nArgent **fictif**."
    fin = explication(decisions[-1]) if decisions else ""
    if decisions and decisions[-1]["choix"]:
        fin += "\n" + image("actions", "Cours des actions choisies par Claude sur 6 mois") + "\n"
    courbe = image("performance", "Performance comparée des portefeuilles fictifs")
    if res["Robot"].valeur.empty:
        return f"{titre} La simulation commencera au prochain jour de bourse.\n\n{courbe}\n\n{fin}"
    return (f"{titre} Cours du {dernier_jour:%d/%m/%Y}.\n\n{courbe}\n\n{tableau(res)}\n\n{fin}\n"
            f"{detail('Claude', res['Claude'])}\n{detail('Robot', res['Robot'])}")


def rapport_passe(res: dict, dernier_jour) -> str:
    debut = res["Robot"].valeur.index[0]
    return (f"# Test sur le passé\n\nDu {debut:%d/%m/%Y} au {dernier_jour:%d/%m/%Y}, "
            f"argent **fictif**.\n\n"
            f"{image('test_passe', 'Valeur des portefeuilles dans le test sur le passé')}\n\n{tableau(res)}\n\n"
            "**À lire avec prudence.** La liste d'actions a été choisie aujourd'hui, en "
            "connaissant déjà les entreprises devenues célèbres. Cela embellit les résultats du "
            "robot et de la liste. Avec d'autres actions, le résultat peut être très différent.\n")


def main() -> None:
    c = json.loads((ICI / "config.json").read_text(encoding="utf-8"))
    decisions = lire_decisions((ICI / "decisions_claude.json").read_text(encoding="utf-8"))
    choisies = sorted({t for d in decisions for t in d["choix"]})
    prix = charger(c, choisies + c.get("regles_avant", {}).get("actions", []))
    dernier = prix.index[-1]
    if pd.Timestamp.now() - dernier > pd.Timedelta(days=7):
        raise RuntimeError(f"Cours trop anciens : {dernier:%Y-%m-%d}")
    absentes = [a for a in dict.fromkeys(c["actions"] + choisies) if pd.isna(prix[a].iloc[-1])]
    alerte = f"\n**Attention :** plus de cours pour {', '.join(absentes)}.\n" if absentes else ""
    SORTIE.mkdir(exist_ok=True)
    direct = comparer(prix, c["debut"], c, decisions)
    passe = comparer(prix, c["debut_test_passe"], c)
    (SORTIE / "simulation.md").write_text(rapport_direct(direct, dernier, decisions) + alerte, encoding="utf-8")
    (SORTIE / "test_passe.md").write_text(rapport_passe(passe, dernier), encoding="utf-8")
    dessiner(SORTIE / "graphiques", prix, direct, passe, decisions, c["debut"])
    ecrire(ICI / "site" / "donnees.json", prix, direct, passe, decisions, c["debut"])
    courbes(direct).to_csv(SORTIE / "simulation.csv", index_label="Date")
    courbes(passe).to_csv(SORTIE / "test_passe.csv", index_label="Date")
    print((SORTIE / "simulation.md").read_text(encoding="utf-8"))
    print((SORTIE / "test_passe.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
