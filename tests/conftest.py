"""Gemeinsame Fixtures: das Handbeispiel, an dem jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

KINDER_FORMEN = ("pfad", "gleichverteilt", "rekursiv", "sternnah", "stern")


@pytest.fixture
def hand():
    """Handbeispiel: Baum mit Kanten 0-1, 0-2, 1-3, 1-4, 2-5 und Werten (5, 4, 3, 2, 6, 7).

    Von Hand: Blätter 3, 4, 5 haben (f0, f1) = (0, 2), (0, 6), (0, 7); Knoten 1: f1 = 4, f0 = 2 + 6 = 8; Knoten 2: f1 = 3, f0 = 7;
    Wurzel: f1 = 5 + 8 + 7 = 20, f0 = 8 + 7 = 15. Optimum 20 mit {0, 3, 4, 5}. Wert mit erzwungenem v: (20, 11, 11, 20, 20, 20)."""
    return [-1, 0, 0, 1, 1, 2], [5, 4, 3, 2, 6, 7]


def zufallsbaeume(anzahl, n_min, n_max, seed, formen=KINDER_FORMEN):
    """Reproduzierbare kleine Testbäume (Elternfeld) der Reihe nach über die Formen; Rückgabe Liste von (form, par, rng)."""
    import bdp_baeume as B
    from bdp_rng import SplitMix64

    rng = SplitMix64(seed)
    out = []
    spanne = n_max - n_min + 1
    for t in range(anzahl):
        n = n_min + t % spanne
        form = formen[t % len(formen)]
        out.append((form, B.erzeuge(form, n, rng)))
    return out, rng
