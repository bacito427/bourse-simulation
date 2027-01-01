import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
from donnees import assembler, lire_reponse
from moteur import choisir_tendance, pire_chute, simuler
from simulation import lire_decisions


def cours(**colonnes):
    n = len(next(iter(colonnes.values())))
    return pd.DataFrame(colonnes, index=pd.bdate_range("2025-01-01", periods=n), dtype=float)


def test_versements_mensuels_sans_mouvement():
    p = cours(A=[5] * 45)  # janvier, février, début mars
    r = simuler(p, "2025-01-01", 10, 0, lambda h: ["A"])
    assert r.verse.iloc[-1] == 30
    assert r.valeur.iloc[-1] == pytest.approx(30)
    assert r.indice.iloc[-1] == pytest.approx(1)


def test_gain_et_frais():
    p = cours(A=[1, 2])
    r = simuler(p, "2025-01-01", 10, 0.01, lambda h: ["A"])
    investi = 10 / 1.01
    assert r.valeur.tolist() == pytest.approx([investi, 2 * investi])
    assert r.journal[0]["frais"] == pytest.approx(10 - investi)


def test_places_vides_en_liquide():
    r = simuler(cours(A=[1, 2]), "2025-01-01", 9, 0, lambda h: ["A"], places=3)
    assert r.liquide == pytest.approx(6)
    assert r.valeur.iloc[-1] == pytest.approx(12)


def test_changement_d_action():
    p = cours(A=[1] * 30, B=[2] * 30)
    r = simuler(p, "2025-01-01", 10, 0, lambda h: ["A"] if len(h) < 5 else ["B"])
    assert r.journal[1]["ventes"] == ["A"] and r.journal[1]["achats"] == ["B"]
    assert list(r.positions) == ["B"] and r.valeur.iloc[-1] == pytest.approx(20)


def test_pas_d_information_du_futur():
    p = cours(A=range(1, 41))
    vus = []
    simuler(p, "2025-01-15", 10, 0, lambda h: vus.append(h.index[-1]) or ["A"])
    assert vus[0] < pd.Timestamp("2025-01-15")


def test_tendance_ignore_les_baisses():
    h = cours(A=[1, 1, 3], B=[1, 1, 2], C=[2, 2, 1], D=[None, None, 9])
    assert choisir_tendance(h, 3, 2) == ["A", "B"]
    assert choisir_tendance(h, 3, 5) == []


def test_tendance_plusieurs_fenetres():
    # A monte surtout en fin de période, B monte plus tôt mais moins fort au total.
    # Moyenne des fenêtres 2 et 5 : A 2,0 €, B 1,57 €, C baisse.
    h = cours(A=[1, 1, 1, 1, 2, 4], B=[1, 2, 2.5, 3, 3.5, 4], C=[2, 2, 2, 2, 1.5, 1])
    assert choisir_tendance(h, 2, [2, 5]) == ["A", "B"]
    assert choisir_tendance(h, 1, [2, 5]) == ["A"]
    # historique trop court pour la plus longue fenêtre : rien
    assert choisir_tendance(h, 3, [10, 20]) == []


def test_pire_chute():
    assert pire_chute(pd.Series([1, 2, 1, 3])) == pytest.approx(-0.5)
    assert pire_chute(pd.Series([0.9, 0.8])) == pytest.approx(-0.2)


def test_conversion_en_euros_et_jours_fermes():
    j = pd.to_datetime(["2025-01-02", "2025-01-03", "2025-01-06"])
    t = assembler({"A": pd.Series([10, 12], j[[0, 2]]), "E": pd.Series([1, 2, 3], j),
                   "FX": pd.Series([2, 2, 1.5], j)}, ["A"], "E", "FX")
    assert t["A"].tolist() == [5, 8] and t["E"].tolist() == [1, 3]


def test_lecture_yahoo():
    c = {"chart": {"result": [{"meta": {"exchangeTimezoneName": "America/New_York"},
         "timestamp": [1735828200, 1735914600],
         "indicators": {"adjclose": [{"adjclose": [1.5, None]}], "quote": [{"close": [2, 3]}]}}]}}
    s = lire_reponse(c)
    assert s.to_dict() == {pd.Timestamp("2025-01-02"): 1.5}


def test_action_retiree_de_la_bourse():
    p = cours(A=[2] * 10 + [None] * 20, B=[1] * 30)
    r = simuler(p, "2025-01-01", 10, 0, lambda h: ["A"] if len(h) < 5 else ["A", "B"])
    assert r.valeur.notna().all() and r.valeur.iloc[-1] == pytest.approx(20)
    assert list(r.positions) == ["B"]


def test_decision_appliquee_le_jour_de_bourse_suivant():
    p = cours(A=[1] * 10, B=[1] * 5 + [2] * 5)
    d = [("2025-01-01", {"A": 0.4}), ("2025-01-06", {"B": 0.4})]
    r = simuler(p, "2025-01-02", 10, 0, decisions=d)
    assert [j["date"] for j in r.journal] == ["2025-01-02", "2025-01-07"]
    assert r.journal[1]["ventes"] == ["A"] and r.journal[1]["achats"] == ["B"]
    assert r.verse.iloc[-1] == 10
    assert r.valeur.iloc[-1] == pytest.approx(6 + 4 * 2)


def test_parts_controlees():
    def texte(part):
        return json.dumps([{"date": "2025-01-01", "resume": "", "choix": {"A": {"part": part}}}])
    assert lire_decisions(texte(0.4))
    with pytest.raises(ValueError):
        lire_decisions(texte(0.5))


def test_date_et_prix_d_achat():
    p = cours(A=[1] * 23 + [2] * 5)  # premier février : le cours a doublé
    r = simuler(p, "2025-01-01", 10, 0, lambda h: ["A"])
    # 10 actions à 1 €, puis 5 à 2 € : prix moyen de 20 / 15.
    assert r.achats["A"] == {"date": "2025-01-01", "premier": 1.0,
                             "prix": pytest.approx(20 / 15)}
    assert r.journal[1]["ordres"] == [
        {"action": "A", "sens": "Achat", "cours": 2.0, "montant": pytest.approx(10)}]


def test_action_vendue_puis_rachetee():
    p = cours(A=[1] * 5 + [3] * 5, B=[1] * 10)
    d = [("2024-12-31", {"A": 0.4}), ("2025-01-02", {"B": 0.4}), ("2025-01-08", {"A": 0.4})]
    r = simuler(p, "2025-01-01", 10, 0, decisions=d)
    assert list(r.achats) == ["A"] and r.achats["A"] == {"date": "2025-01-09", "premier": 3.0,
                                                            "prix": 3.0}
    assert [o["sens"] for o in r.journal[1]["ordres"]] == ["Vente", "Achat"]
