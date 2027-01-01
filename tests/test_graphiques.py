import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
from graphiques import dessiner, ecarter
from simulation import comparer

CONFIG = {"actions": ["A", "B"], "etf_monde": "E", "nombre_actions": 1, "jours_tendance": 5,
          "versement_mensuel": 10, "cout_par_transaction": 0.0025}
DECISIONS = [{"date": "2025-01-01", "resume": "", "choix": {"A": {"part": 0.4, "raison": ""}}}]


@pytest.mark.parametrize("debut", ["2025-02-03", "2025-05-20", "2025-05-21", "2026-01-01"])
def test_graphiques_quel_que_soit_le_nombre_de_jours(tmp_path, debut):
    index = pd.bdate_range("2025-01-01", "2025-05-20")
    prix = pd.DataFrame({n: range(k, k + len(index)) for k, n in enumerate("ABE", 1)},
                        index=index, dtype=float)
    direct = comparer(prix, debut, CONFIG, DECISIONS)
    dessiner(tmp_path, prix, direct, comparer(prix, "2025-02-03", CONFIG), DECISIONS, debut)
    assert len(list(tmp_path.glob("*.svg"))) == 6


def test_nouvelles_regles_sans_reecrire_le_passe():
    index = pd.bdate_range("2025-01-01", "2025-03-31")
    prix = pd.DataFrame({n: range(k, k + len(index)) for k, n in enumerate("ABE", 1)},
                        index=index, dtype=float)
    c = CONFIG | {"actions": ["B"], "regles_avant": {
        "jusqu_a_la_cloture_du": "2025-02-27", "jours_tendance": 5, "actions": ["A"]}}
    robot = comparer(prix, "2025-02-03", c, [])["Robot"]
    assert [j["achats"] for j in robot.journal] == [["A"], ["B"]]
    assert comparer(prix, "2025-02-03", c)["Robot"].journal[0]["achats"] == ["B"]


def test_etiquettes_ecartees():
    a, b, c = ecarter([1.0, 1.0, 5.0], 1.0)
    assert abs(a - b) == pytest.approx(1) and c == 5
