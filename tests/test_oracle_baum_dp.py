"""Orakel-Tests baum-dp-demo: andere Rechenwege als die Demo.

* MIS-Optimum und Wert je Knoten: Aufzählung aller 2^n Teilmengen (`referenz.py`), `scipy.optimize.milp` (zweites Verfahren, n <= 26, Kantenform), LP-Relaxierung (beim Baum ganzzahlig).
* Rucksack mit Konfliktbaum: Aufzählung (`test_algorithm.py`) und `milp` mit Kapazitätszeile.
* Belief Propagation: Aufzählung aller Zustandsfolgen in Brüchen (3 Zustände), Aufzählung aller 2^8 Ising-Zustände, Kreis ohne Felder (Symmetrie).
* Zählformeln: Pfad F_(n+2), Stern 2^(n-1) + 1 (`test_algorithm.py`).
Die Tests prüfen Werte, nie Laufzeiten."""

from fractions import Fraction

import pytest
from conftest import zufallsbaeume
from referenz import ising_aufzaehlen, mis_werte_aufzaehlen, rucksack_werte_aufzaehlen

import bdp_baeume as B
import bdp_bp as BP
import bdp_loeser as L
import bdp_mis as M
import bdp_rucksack as R
from bdp_rng import SplitMix64

pytest.importorskip("scipy")


def test_milp_gleich_dp_in_40_baeumen_und_lp_ist_ganzzahlig():
    baeume, rng = zufallsbaeume(40, 2, 26, 600)
    for t, (_, par) in enumerate(baeume):
        w = [1 + rng.below(20) for _ in par]
        f0, f1 = M.mis_down(par, w)
        opt = M.mis_wert(f0, f1)
        r = L.milp_mis(par, w)
        assert r.status == 0 and abs(r.wert - opt) < 1e-6, t
        lp = L.milp_mis(par, w, ganzzahlig=False)
        assert lp.status == 0 and abs(lp.wert - opt) < 1e-6, t  # Baum bipartit: die Relaxierung ist ganzzahlig


def test_dreieck_lp_relaxierung_ist_nicht_ganzzahlig():
    """Abgrenzung: der ungerade Kreis ist kein Baum; LP-Wert 1,5 gegen ganzzahlig 1 (alle Werte 1)."""
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp

    a3 = np.array([[1, 1, 0], [0, 1, 1], [1, 0, 1]], dtype=float)
    lp = milp(c=-np.ones(3), constraints=[LinearConstraint(a3, -np.inf, 1.0)], integrality=np.zeros(3), bounds=Bounds(0, 1))
    assert abs(-lp.fun - 1.5) < 1e-9


def test_milp_alle_wurzeln_gleich_umwurzeln_und_aufzaehlung():
    baeume, rng = zufallsbaeume(25, 2, 12, 99)
    for t, (_, par) in enumerate(baeume):
        w = [1 + rng.below(20) for _ in par]
        erg = L.milp_mis_alle_wurzeln(par, w)
        assert erg.bewiesen and erg.werte == mis_werte_aufzaehlen(par, w)[0] == M.mis_umwurzeln(par, w), t
        f0, f1 = M.mis_down(par, w)
        assert erg.laeufe == len(par) - len(M.mis_menge(par, f0, f1)) + 1, t  # abgestimmt: Läufe nur außerhalb der gefundenen Menge


def test_milp_rucksack_gleich_dp_und_aufzaehlung():
    baeume, rng = zufallsbaeume(60, 2, 10, 321)
    for t, (_, par) in enumerate(baeume):
        val = [1 + rng.below(20) for _ in par]
        size = [1 + rng.below(5) for _ in par]
        kap = 4 + rng.below(10)
        erwartet = [v for v in rucksack_werte_aufzaehlen(par, val, size, kap) if v is not None]
        opt = max(erwartet) if erwartet else 0
        r = L.milp_rucksack(par, val, size, kap)
        assert r.status == 0 and abs(r.wert - opt) < 1e-6, t
        assert R.rucksack_wert(par, val, size, kap) == opt, t


def test_statustext_trennt_bewiesen_von_zeitgrenze():
    assert L.statustext(0, True) == "bewiesen optimal"
    assert "nicht bewiesen" in L.statustext(1, True)
    assert "Lösbarkeit offen" in L.statustext(1, False) and "unzulässig" not in L.statustext(1, False)  # Status 1 ohne Lösung ist nie „unzulässig“
    assert L.statustext(2, False) == "unzulässig"


def test_zeitgrenze_status_wird_gemeldet():
    """Ein Lauf, der die Zeitgrenze erreicht, darf nicht als bewiesen gelten: mit absurd kleiner Grenze liefert HiGHS Status 1 oder 0, nie eine stille Lüge."""
    par = B.gleichverteilt(3000, SplitMix64(1))
    w = B.werte_ziehen(3000, SplitMix64(2))
    r = L.milp_mis(par, w, zeitgrenze=1e-6)
    assert r.status in (0, 1)
    if r.status == 1:
        assert "bewiesen optimal" != L.statustext(r.status, r.wert is not None)


# ---------------------------------------------------------------- Belief Propagation
def _zufalls_potentiale(par, rng, s=3):
    n = len(par)
    phi = [[Fraction(1 + rng.below(4)) for _ in range(s)] for _ in range(n)]
    psi = {(par[i], i): [[Fraction(1 + rng.below(5)) for _ in range(s)] for _ in range(s)] for i in range(1, n)}
    return phi, psi


def test_bp_exakt_auf_dem_baum_in_bruechen_120_baeume():
    baeume, rng = zufallsbaeume(120, 2, 7, 2025)
    for t, (_, par) in enumerate(baeume):
        phi, psi = _zufalls_potentiale(par, rng)
        assert BP.bp_baum(par, phi, psi) == BP.randverteilung_aufzaehlen(par, phi, psi), t


def test_bp_ist_dasselbe_umwurzeln_zaehlmodell():
    """Mit dem Zählmodell (kein Nachbar beidseitig gewählt) ist die BP-Randverteilung = Zahl der Mengen mit v ÷ Gesamtzahl."""
    import bdp_semiring as S

    par = B.gleichverteilt(8, SplitMix64(9))
    phi = [[Fraction(1), Fraction(1)] for _ in range(8)]
    psi = {(par[i], i): [[Fraction(1), Fraction(1)], [Fraction(1), Fraction(0)]] for i in range(1, 8)}
    mb = BP.bp_baum(par, phi, psi)
    zaehl = S.SEMIRINGE["zaehlen"]
    f0, f1 = S.abwaerts(par, [1] * 8, zaehl)
    gesamt = S.wurzelwert(f0, f1, zaehl)
    mit_v = S.alle_wurzeln(par, [1] * 8, zaehl)
    assert all(mb[v][1] == Fraction(mit_v[v], gesamt) for v in range(8))


def _ising_instanz(par_kanten, jabs, seed):
    rng = SplitMix64(seed)
    h = [BP.FELD_STREUUNG * rng.normal() for _ in range(8)]
    return h, [jabs] * len(par_kanten)


@pytest.mark.parametrize("seed", range(6))
def test_bp_schleife_exakt_auf_baeumen(seed):
    par = B.gleichverteilt(8, SplitMix64(seed))
    kanten = B.kanten(par)
    h, J = _ising_instanz(kanten, 0.8, seed + 100)
    erg = BP.bp_schleife(8, kanten, J, h)
    assert erg.konvergiert
    ex = ising_aufzaehlen(8, kanten, J, h)
    assert max(abs(a - b) for a, b in zip(erg.p_plus, ex)) < 1e-9
    assert BP.ising_exakt(8, kanten, J, h) == pytest.approx(ex, abs=1e-12)


def test_kreis_ohne_felder_ist_exakt_und_dreieck_mit_feldern_nicht():
    kreis = [(i, (i + 1) % 4) for i in range(4)]
    erg = BP.bp_schleife(4, kreis, [0.8] * 4, [0.0] * 4)
    assert max(abs(p - 0.5) for p in erg.p_plus) < 1e-12 and ising_aufzaehlen(4, kreis, [0.8] * 4, [0.0] * 4)[0] == pytest.approx(0.5)  # Symmetrie
    h = [0.5, -0.2, 0.1]
    dreieck = [(0, 1), (1, 2), (0, 2)]
    ex = ising_aufzaehlen(3, dreieck, [0.5] * 3, h)
    fehler = max(abs(a - b) for a, b in zip(BP.bp_schleife(3, dreieck, [0.5] * 3, h).p_plus, ex))
    assert 1e-4 < fehler < 0.05  # Handbeispiel H: größter Fehler 0,034, nicht Null und nicht groß


def test_bp_zelle_baum_hat_fehler_null_und_konvergiert_immer():
    z = BP.bp_zelle("Baum", "ferromagnetisch", 0.8, 0.0, 30, 70000)
    assert z["nicht_konvergiert"] == 0 and z["maximum"] < 1e-9
