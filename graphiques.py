"""Dessine les graphiques des rapports, en version claire et sombre."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter, MaxNLocator

THEMES = {
    "clair": {"fond": "#ffffff", "encre": "#191919", "gris": "#666666", "grille": "#e7e7e7",
              "axe": "#c2c2c2", "series": ["#257de0", "#f47230", "#00b894", "#f2a600"]},
    "sombre": {"fond": "#191919", "encre": "#efefef", "gris": "#9c9c9c", "grille": "#303030",
               "axe": "#474747", "series": ["#338ced", "#e76624", "#00a888", "#d28e05"]},
}
# Chaque portefeuille garde toujours la même couleur.
PORTEFEUILLES = ["Claude", "Robot", "Toutes les actions de la liste", "ETF Monde"]
COURT = {"Toutes les actions de la liste": "Toute la liste"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "svg.hashsalt": "bourse"})


def nombre(x: float, decimales: int = 0) -> str:
    return f"{x:,.{decimales}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def pourcent(x: float, decimales: int = 1) -> str:
    return ("+" if x > 0 else "") + nombre(x, decimales) + " %"


def preparer(ax, t: dict) -> None:
    ax.set_facecolor(t["fond"])
    for cote in ("top", "right", "left"):
        ax.spines[cote].set_visible(False)
    ax.spines["bottom"].set_color(t["axe"])
    ax.grid(axis="y", color=t["grille"], linewidth=1)
    ax.set_axisbelow(True)
    ax.tick_params(colors=t["gris"], length=0, pad=6)


def titrer(fig, t: dict, titre: str, sous_titre: str) -> None:
    h = fig.get_figheight()
    fig.text(0.02, 1 - 0.2 / h, titre, color=t["encre"], fontsize=15, weight="bold", va="top")
    fig.text(0.02, 1 - 0.52 / h, sous_titre, color=t["gris"], fontsize=10.5, va="top")


def dates_francaises(ax, index: pd.DatetimeIndex, reperes: int = 7) -> None:
    mois = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.",
            "nov.", "déc."]
    duree = (index[-1] - index[0]).days
    if duree < 10:
        ax.set_xticks(index)
    elif duree > 900:
        ax.xaxis.set_major_locator(mdates.YearLocator())
    else:
        ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=2, maxticks=reperes))

    def texte(x, _):
        d = mdates.num2date(x)
        if duree > 900:
            return str(d.year)
        return f"{d.day} {mois[d.month - 1]}" if duree < 120 else f"{mois[d.month - 1]} {d.year}"
    ax.xaxis.set_major_formatter(FuncFormatter(texte))


def ecarter(valeurs: list, ecart: float) -> list:
    """Décale les étiquettes trop proches pour qu'elles ne se chevauchent pas."""
    ordre = sorted(range(len(valeurs)), key=lambda i: valeurs[i])
    places = [valeurs[i] for i in ordre]
    for _ in range(200):
        for a in range(len(places) - 1):
            manque = ecart - (places[a + 1] - places[a])
            if manque > 1e-9:
                places[a] -= manque / 2
                places[a + 1] += manque / 2
    resultat = [0.0] * len(valeurs)
    for i, p in zip(ordre, places):
        resultat[i] = p
    return resultat


def lignes(series: dict, titre: str, sous_titre: str, unite, t: dict, verse=None):
    fig, ax = plt.subplots(figsize=(9.6, 5), facecolor=t["fond"])
    fig.subplots_adjust(left=0.09, right=0.74, top=0.8, bottom=0.1)
    preparer(ax, t)
    index = next(iter(series.values())).index
    couleurs = {n: t["series"][PORTEFEUILLES.index(n)] for n in series}
    if verse is not None:
        ax.step(verse.index, verse, where="post", color=t["gris"], linewidth=1.5,
                linestyle=(0, (4, 3)))
        couleurs["Argent versé"] = t["gris"]
    for nom, s in series.items():
        ax.plot(s.index, s, color=couleurs[nom], linewidth=2, solid_capstyle="round",
                marker="o" if len(s) < 10 else None, markersize=7,
                markeredgecolor=t["fond"], markeredgewidth=1.5)
    fins = {n: s.iloc[-1] for n, s in series.items()}
    if verse is not None:
        fins["Argent versé"] = verse.iloc[-1]
    ax.margins(x=0.01 if len(index) > 1 else 0.5, y=0.12)
    ax.yaxis.set_major_locator(MaxNLocator(6, steps=[1, 2, 5, 10]))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: unite(v)))
    dates_francaises(ax, index)
    bas, haut = ax.get_ylim()
    for (nom, fin), y in zip(fins.items(), ecarter(list(fins.values()), (haut - bas) * 0.065)):
        place = ax.get_yaxis_transform()
        ax.plot([1.02, 1.05], [y, y], transform=place, color=couleurs[nom], linewidth=3,
                clip_on=False, linestyle="-" if nom != "Argent versé" else (0, (1.2, 0.8)))
        ax.text(1.065, y, f"{COURT.get(nom, nom)}  {unite(fin)}", transform=place,
                color=t["encre"], fontsize=10.5, va="center")
    ax.set_ylim(bas, haut)
    titrer(fig, t, titre, sous_titre)
    return fig


def performance(res: dict, debut: str, t: dict):
    titre = "Qui gagne ?"
    if res["Robot"].indice.empty:
        fig = plt.figure(figsize=(9.6, 2.2), facecolor=t["fond"])
        titrer(fig, t, titre, "Performance de chaque portefeuille fictif, sans l'effet des versements")
        fig.text(0.02, 0.28, f"La course commence avec les cours du {pd.Timestamp(debut):%d/%m/%Y}.",
                 color=t["encre"], fontsize=12)
        return fig
    return lignes({n: (r.indice - 1) * 100 for n, r in res.items()}, titre,
                  "Performance de chaque portefeuille fictif, sans l'effet des versements",
                  pourcent, t)


def passe(res: dict, t: dict):
    def semaine(s):
        points = s.iloc[::5]
        return points if points.index[-1] == s.index[-1] else pd.concat([points, s.iloc[[-1]]])
    return lignes({n: semaine(r.valeur) for n, r in res.items()},
                  "Test sur le passé : 10 € par mois depuis 2021",
                  "Résultat embelli : la liste d'actions a été choisie en connaissant déjà la suite",
                  lambda v: nombre(v) + " €", t, verse=semaine(res["Robot"].verse))


def actions(prix: pd.DataFrame, choix: dict, t: dict):
    """Un petit graphique par action choisie par Claude, sur environ 6 mois."""
    noms = sorted(choix, key=lambda n: -choix[n]["part"])
    rangs = -(-len(noms) // 2)
    hauteur = 0.9 + 2.3 * rangs
    fig, axes = plt.subplots(rangs, 2, figsize=(9.6, hauteur), facecolor=t["fond"], squeeze=False)
    fig.subplots_adjust(left=0.08, right=0.97, top=1 - 1.25 / hauteur, bottom=0.35 / hauteur,
                        hspace=0.55, wspace=0.2)
    for ax in axes.flat[len(noms):]:
        ax.set_visible(False)
    for ax, nom in zip(axes.flat, noms):
        s = prix[nom].dropna().iloc[-127:]
        preparer(ax, t)
        ax.plot(s.index, s, color=t["series"][0], linewidth=2, solid_capstyle="round")
        ax.plot(s.index[-1], s.iloc[-1], "o", color=t["series"][0], markersize=8,
                markeredgecolor=t["fond"], markeredgewidth=1.5, clip_on=False)
        ax.margins(x=0.02, y=0.15)
        ax.yaxis.set_major_locator(MaxNLocator(4))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: nombre(v) + " €"))
        dates_francaises(ax, s.index, 4)
        ax.set_title(f"{nom} · {choix[nom]['part'] * 100:.0f} % du portefeuille · "
                     f"{pourcent((s.iloc[-1] / s.iloc[0] - 1) * 100, 0)} en 6 mois",
                     color=t["encre"], fontsize=10.5, loc="left", pad=8)
    titrer(fig, t, "Les actions choisies par Claude",
           "Cours en euros sur 6 mois. L'échelle change d'une action à l'autre.")
    return fig


def dessiner(dossier: Path, prix, direct: dict, passe_: dict, decisions: list, debut: str) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    for theme, t in THEMES.items():
        figures = {"performance": performance(direct, debut, t), "test_passe": passe(passe_, t)}
        if decisions and decisions[-1]["choix"]:
            figures["actions"] = actions(prix, decisions[-1]["choix"], t)
        for nom, fig in figures.items():
            fig.savefig(dossier / f"{nom}_{theme}.svg", facecolor=t["fond"],
                        metadata={"Date": None})
            plt.close(fig)


def image(nom: str, texte: str, dossier: str = "graphiques") -> str:
    """Image Markdown qui suit le mode clair ou sombre de GitHub."""
    return (f'<picture>\n  <source media="(prefers-color-scheme: dark)" '
            f'srcset="{dossier}/{nom}_sombre.svg">\n'
            f'  <img alt="{texte}" src="{dossier}/{nom}_clair.svg">\n</picture>')
