"""Kerneinheiten an der Mini-Instanz (Handbeispiel von Hand gerechnet), gegen Aufzählung aller Teilmengen und mit eingebauten Fehlern, die der Test finden muss."""

from fractions import Fraction

import pytest
from conftest import zufallsbaeume
from referenz import (
    exzentrizitaet_breitensuche,
    fibonacci,
    mengen_mit_knoten_zaehlen,
    mis_werte_aufzaehlen,
    rucksack_werte_aufzaehlen,
    zaehle_unabhaengige_mengen,
)

import bdp_baeume as B
import bdp_exzentrizitaet as EX
import bdp_mis as M
import bdp_rucksack as R
import bdp_semiring as S
from bdp_rng import SplitMix64

FORMEN = ("pfad", "gleichverteilt", "rekursiv", "sternnah", "stern")


# ---------------------------------------------------------------- MIS: Handbeispiel, Besuche, Aufzählung
def test_handbeispiel_f0_f1_und_menge(hand):
    par, w = hand
    f0, f1 = M.mis_down(par, w)
    assert f0 == [15, 8, 7, 0, 0, 0] and f1 == [20, 4, 3, 2, 6, 7]  # von Hand, siehe conftest
    assert M.mis_wert(f0, f1) == 20
    menge = M.mis_menge(par, f0, f1)
    assert menge == [0, 3, 4, 5]
    assert M.mis_pruefer(par, w, menge) == (True, 20)


def test_handbeispiel_wert_je_erzwungenem_knoten_und_besuche(hand):
    par, w = hand
    assert M.mis_umwurzeln(par, w) == [20, 11, 11, 20, 20, 20]  # Knoten 1: 4 + 7 = 11; Knoten 2: 3 + 8 = 11
    c_naiv, c_um = [0], [0]
    assert M.mis_naiv_alle(par, w, c_naiv) == [20, 11, 11, 20, 20, 20]
    M.mis_umwurzeln(par, w, c_um)
    assert (c_naiv[0], c_um[0]) == (36, 12)  # n² und 2n, im Code gezählt


def test_fehlerfinder_ohne_beitrag_oberhalb_stimmt_der_wert_nicht(hand):
    par, w = hand
    assert M.mis_umwurzeln(par, w, beitrag_oben_weglassen=True) != mis_werte_aufzaehlen(par, w)[0]


@pytest.mark.parametrize("form", FORMEN)
@pytest.mark.parametrize("n", [10, 40, 120])
def test_besuche_sind_n_quadrat_und_zwei_n_in_jeder_form(form, n):
    rng = SplitMix64(900 + n)
    par = B.erzeuge(form, n, rng)
    w = B.werte_ziehen(n, rng)
    cn, cu = [0], [0]
    assert M.mis_naiv_alle(par, w, cn) == M.mis_umwurzeln(par, w, cu)
    assert (cn[0], cu[0]) == (n * n, 2 * n)


def test_umwurzeln_gleich_aufzaehlung_in_400_baeumen():
    baeume, rng = zufallsbaeume(400, 2, 12, 31)
    for t, (_, par) in enumerate(baeume):
        w = [1 + rng.below(9) for _ in par]
        bv, opt = mis_werte_aufzaehlen(par, w)
        f0, f1 = M.mis_down(par, w)
        assert M.mis_umwurzeln(par, w) == bv, t
        assert M.mis_wert(f0, f1) == opt, t
        menge = M.mis_menge(par, f0, f1)
        zul, wert = M.mis_pruefer(par, w, menge)
        assert zul and wert == opt, t


def test_randfaelle_n1_n2_und_pfad():
    assert M.mis_umwurzeln([-1], [7]) == [7]
    assert M.mis_umwurzeln([-1, 0], [3, 5]) == [3, 5]  # n = 2: jeder Knoten allein
    assert M.mis_umwurzeln([-1, 0, 1, 2], [3, 1, 1, 3]) == [6, 4, 4, 6]  # Pfad (3, 1, 1, 3): Wert 6 mit den Endknoten
    assert M.mis_wert(*M.mis_down([-1], [7])) == 7


def test_alle_werte_gleich_viele_optima_und_pruefer_erkennt_verletzung():
    par = [-1, 0, 1, 2]
    f0, f1 = M.mis_down(par, [1, 1, 1, 1])
    assert M.mis_wert(f0, f1) == 2
    assert M.mis_pruefer(par, [1, 1, 1, 1], [0, 1])[0] is False  # Nachbarn beidseitig gewählt


def test_stern_mit_10000_blaettern_ohne_rekursion():
    par = B.stern(10001)
    f0, f1 = M.mis_down(par, [1] * 10001)
    assert M.mis_wert(f0, f1) == 10000


# ---------------------------------------------------------------- Semiringe
def test_semiring_pfad_fibonacci_und_stern():
    for n in range(2, 16):
        par = B.pfad(n)
        f0, f1 = S.abwaerts(par, [1] * n, S.SEMIRINGE["zaehlen"])
        assert S.wurzelwert(f0, f1, S.SEMIRINGE["zaehlen"]) == fibonacci(n + 2)  # F_(n+2): Zahl der unabhängigen Mengen im Pfad
        assert zaehle_unabhaengige_mengen(par, [1] * n)[2] == fibonacci(n + 2)
    par = B.stern(10)
    f0, f1 = S.abwaerts(par, [1] * 10, S.SEMIRINGE["zaehlen"])
    assert S.wurzelwert(f0, f1, S.SEMIRINGE["zaehlen"]) == 513  # 2^9 + 1


def test_semiring_paar_kleine_faelle():
    paar = S.SEMIRINGE["paar"]
    f0, f1 = S.abwaerts(B.pfad(4), [1] * 4, paar)
    assert S.wurzelwert(f0, f1, paar) == (2, 3)  # Optimum 2 in drei Mengen {0,2} {0,3} {1,3}
    f0, f1 = S.abwaerts(B.pfad(5), [1] * 5, paar)
    assert S.wurzelwert(f0, f1, paar) == (3, 1)


def test_ein_rechner_drei_semiringe_gleich_aufzaehlung_in_200_baeumen():
    baeume, rng = zufallsbaeume(200, 1, 12, 4242)
    for t, (_, par) in enumerate(baeume):
        w = [1 + rng.below(3) for _ in par]  # kleine Werte: viele Gleichstände
        best, cnt_best, total = zaehle_unabhaengige_mengen(par, w)
        for name, erwartet in (("zaehlen", total), ("maximum", best), ("paar", (best, cnt_best))):
            sr = S.SEMIRINGE[name]
            f0, f1 = S.abwaerts(par, w, sr)
            assert S.wurzelwert(f0, f1, sr) == erwartet, (name, t)


@pytest.mark.parametrize("name", ["zaehlen", "maximum", "paar"])
def test_alle_wurzeln_im_semiring_gleich_aufzaehlung(name):
    """Wert „v gewählt“ je Knoten: Zählen = Zahl der Mengen mit v, Maximum = bester Wert mit v, Paar = (bester Wert mit v, Zahl der Mengen mit diesem Wert)."""
    sr = S.SEMIRINGE[name]
    baeume, rng = zufallsbaeume(100, 2, 10, 17)
    for t, (_, par) in enumerate(baeume):
        w = [1 + rng.below(3) for _ in par]
        n = len(par)
        got = S.alle_wurzeln(par, w, sr)
        if name == "zaehlen":
            assert got == [int(x) for x in mengen_mit_knoten_zaehlen(par, [(Fraction(1), Fraction(1))] * n)], t
        elif name == "maximum":
            assert got == mis_werte_aufzaehlen(par, w)[0], t
        else:
            for v in range(n):
                phi = [(Fraction(1), Fraction(1))] * n
                bester = mis_werte_aufzaehlen(par, w)[0][v]
                # Zahl der Mengen mit v und dem besten Wert: Aufzählung
                anzahl = _anzahl_mit_wert(par, w, v, bester)
                assert got[v] == (bester, anzahl), (t, v)
                assert phi


def _anzahl_mit_wert(par, w, v, wert):
    n = len(par)
    ed = [(par[i], i) for i in range(1, n)]
    z = 0
    for mask in range(1 << n):
        if not (mask >> v) & 1 or any((mask >> a) & 1 and (mask >> b) & 1 for a, b in ed):
            continue
        z += sum(w[i] for i in range(n) if (mask >> i) & 1) == wert
    return z


def test_division_gleich_ausschluss_ohne_erzwungenen_knoten():
    baeume, _ = zufallsbaeume(150, 2, 10, 808)
    for t, (_, par) in enumerate(baeume):
        ref = S.alle_wurzeln(par, [1] * len(par), S.SEMIRINGE["zaehlen"])
        assert S.alle_wurzeln_division(par) == ref, t


def test_division_bricht_bei_erzwungenem_blatt_praefix_suffix_nicht():
    par = B.stern(5)
    with pytest.raises(ZeroDivisionError):
        S.alle_wurzeln_division(par, erzwungen={1})
    got = S.alle_wurzeln(par, [1] * 5, S.SEMIRINGE["zaehlen"], erzwungen={1})
    phi = [(Fraction(1), Fraction(1)), (Fraction(0), Fraction(1))] + [(Fraction(1), Fraction(1))] * 3
    assert got == [int(x) for x in mengen_mit_knoten_zaehlen(par, phi)]
    assert got[0] == 0 and got[1] == 8  # die Mitte kann neben dem erzwungenen Blatt nicht gewählt sein; Blatt 1 erzwungen: 2^3 Mengen der übrigen drei Blätter


def test_ueberdeckung_ist_gesamtwert_minus_mis():
    baeume, rng = zufallsbaeume(60, 2, 10, 5)
    for _, par in baeume:
        n = len(par)
        w = [1 + rng.below(9) for _ in par]
        ed = [(par[i], i) for i in range(1, n)]
        kleinste = min(sum(w[i] for i in range(n) if (m >> i) & 1) for m in range(1 << n) if all((m >> a) & 1 or (m >> b) & 1 for a, b in ed))
        f0, f1 = M.mis_down(par, w)
        assert kleinste == sum(w) - M.mis_wert(f0, f1)


# ---------------------------------------------------------------- Exzentrizität: Ausschluss des Kindes
def test_exzentrizitaet_mit_ausschluss_richtig_ohne_ausschluss_falsch():
    baeume, _ = zufallsbaeume(200, 3, 12, 77)
    falsch = 0
    for t, (_, par) in enumerate(baeume):
        wahr = exzentrizitaet_breitensuche(par)
        assert EX.exzentrizitaet_wahrheit(par) == wahr, t
        assert EX.exzentrizitaet_umwurzeln(par) == wahr, t
        falsch += EX.exzentrizitaet_umwurzeln(par, kind_nicht_ausschliessen=True) != wahr
    assert falsch >= 100  # der Fehlerfinder fällt in der Mehrzahl der kleinen Bäume auf (Zählung in den Claims)


def test_exzentrizitaet_zwei_knoten_ist_schon_ein_gegenbeispiel():
    # Kante 0-1: wahre Exzentrizitäten [1, 1]; ohne Ausschluss meldet Knoten 1 den Weg zurück zu sich selbst (2)
    assert EX.exzentrizitaet_wahrheit(B.pfad(2)) == [1, 1]
    assert EX.exzentrizitaet_umwurzeln(B.pfad(2)) == [1, 1]
    assert EX.exzentrizitaet_umwurzeln(B.pfad(2), kind_nicht_ausschliessen=True) == [1, 2]


def test_exzentrizitaet_kleinster_baum_mit_fehler():
    # Pfad 0-1-2: ohne Ausschluss meldet Knoten 1 den Weg zurück in den eigenen Teilbaum und Knoten 2 die Länge 3 statt 2
    assert EX.exzentrizitaet_umwurzeln(B.pfad(3)) == [2, 1, 2]
    assert EX.exzentrizitaet_umwurzeln(B.pfad(3), kind_nicht_ausschliessen=True) != [2, 1, 2]


# ---------------------------------------------------------------- Rucksack mit Konfliktbaum
def test_rucksack_handbeispiel_klein():
    # Pfad 0-1-2, Werte (4, 5, 4), Größen (2, 2, 2), C = 4: {0, 2} (Wert 8, Größe 4) gegen {1} (5)
    par = B.pfad(3)
    assert R.rucksack_wert(par, [4, 5, 4], [2, 2, 2], 4) == 8
    assert R.rucksack_umwurzeln(par, [4, 5, 4], [2, 2, 2], 4) == [8, 5, 8]
    # C = 2: nur ein Knoten
    assert R.rucksack_umwurzeln(par, [4, 5, 4], [2, 2, 2], 2) == [4, 5, 4]
    # Knoten, der nicht in die Kapazität passt: ungültig
    assert R.rucksack_umwurzeln(par, [4, 5, 4], [2, 9, 2], 4) == [8, None, 8]


def test_rucksack_gleich_aufzaehlung_in_120_baeumen_und_faltungen():
    baeume, rng = zufallsbaeume(120, 2, 9, 123)
    for t, (_, par) in enumerate(baeume):
        n = len(par)
        val = [1 + rng.below(20) for _ in par]
        size = [1 + rng.below(5) for _ in par]
        kap = 4 + rng.below(10)
        erwartet = rucksack_werte_aufzaehlen(par, val, size, kap)
        assert R.rucksack_umwurzeln(par, val, size, kap) == erwartet, t
        opt = max(v for v in erwartet if v is not None) if any(v is not None for v in erwartet) else 0
        assert R.rucksack_wert(par, val, size, kap) == max(opt, 0), t
        assert n == len(erwartet)


def test_rucksack_faltungen_je_kante_und_beim_umwurzeln():
    rng = SplitMix64(5)
    par = B.gleichverteilt(60, rng)
    val = [1 + rng.below(20) for _ in par]
    size = [1 + rng.below(5) for _ in par]
    c_ab, c_um = [0], [0]
    R.rucksack_wert(par, val, size, 8, c_ab)
    R.rucksack_umwurzeln(par, val, size, 8, c_um)
    assert c_ab[0] == 2 * 59  # zwei Faltungen je Kante
    assert 6 * 60 <= c_um[0] <= 14 * 60  # diese Fassung: Zahl hängt an der Umsetzung (Messung in den Claims)


def test_rucksack_ohne_kapazitaet_und_mit_zu_grossen_knoten():
    par = B.pfad(4)
    assert R.rucksack_wert(par, [3, 3, 3, 3], [5, 5, 5, 5], 0) == 0.0  # C = 0: nichts passt, leere Menge
    assert R.rucksack_umwurzeln(par, [3, 3, 3, 3], [5, 5, 5, 5], 0) == [None] * 4


def test_rucksack_pruefer_erkennt_verletzungen():
    par = B.pfad(3)
    assert R.rucksack_pruefer(par, [4, 5, 4], [2, 2, 2], 4, [0, 2]) == (True, 8, 4)
    assert R.rucksack_pruefer(par, [4, 5, 4], [2, 2, 2], 4, [0, 1])[0] is False  # Kantenkonflikt
    assert R.rucksack_pruefer(par, [4, 5, 4], [2, 2, 2], 3, [0, 2])[0] is False  # zu groß
