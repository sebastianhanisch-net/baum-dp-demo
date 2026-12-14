"""Randfälle und Zählungen im Code: n = 1 und 2, Besuche und Faltungen (im Code gezählt), große Bäume, Formatierung, Instanzbau."""

import pytest
from referenz import rucksack_werte_aufzaehlen

import bdp_baeume as B
import bdp_constants as C
import bdp_evaluation as ev
import bdp_mis as M
import bdp_rucksack as R
import bdp_semiring as S
from bdp_rng import SplitMix64

FORMEN = ("pfad", "stern", "gleichverteilt", "rekursiv", "sternnah", "breit")


# --- n = 1 und n = 2 -----------------------------------------------------------------------------------------------------------------------------
def test_einzelner_knoten():
    f0, f1 = M.mis_down([-1], [7])
    assert (f0, f1) == ([0], [7]) and M.mis_wert(f0, f1) == 7
    assert M.mis_umwurzeln([-1], [7]) == [7]
    assert M.mis_naiv_alle([-1], [7]) == [7]
    assert R.rucksack_wert([-1], [7], [2], 3) == 7.0 and R.rucksack_wert([-1], [7], [4], 3) == 0.0
    assert R.rucksack_umwurzeln([-1], [7], [4], 3) == [None]


@pytest.mark.parametrize("form", FORMEN)
def test_zwei_knoten_alle_formen(form):
    par = B.erzeuge(form, 2, SplitMix64(1))
    assert par == [-1, 0]
    assert M.mis_umwurzeln(par, [3, 5]) == [3, 5]
    assert M.mis_naiv_alle(par, [3, 5]) == [3, 5]


def test_n_gleich_2_gleiche_besuche():
    cn, cu = [0], [0]
    M.mis_naiv_alle([-1, 0], [3, 5], cn)
    M.mis_umwurzeln([-1, 0], [3, 5], cu)
    assert (cn[0], cu[0]) == (4, 4)  # n/2 = 1


# --- Besuche und Faltungen im Code gezählt ------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("n", [10, 40, 120])
@pytest.mark.parametrize("form", FORMEN)
def test_besuche_sind_n_quadrat_und_2n(form, n):
    rng = SplitMix64(n)
    par = B.erzeuge(form, n, rng)
    w = B.werte_ziehen(n, rng)
    cn, cu = [0], [0]
    assert M.mis_naiv_alle(par, w, cn) == M.mis_umwurzeln(par, w, cu)
    assert (cn[0], cu[0]) == (n * n, 2 * n)


@pytest.mark.parametrize("form", FORMEN)
@pytest.mark.parametrize("n", [2, 3, 10, 40, 121])
def test_umwurzeln_braucht_genau_12_mal_n_minus_1_faltungen(form, n):
    par = B.erzeuge(form, n, SplitMix64(7))
    val = [1 + i % 7 for i in range(n)]
    size = [1 + i % 5 for i in range(n)]
    ab, um = [0], [0]
    R.rucksack_wert(par, val, size, 6, ab)
    R.rucksack_umwurzeln(par, val, size, 6, um)
    assert ab[0] == 2 * (n - 1)
    assert um[0] == 12 * (n - 1)


@pytest.mark.parametrize("form", ("pfad", "gleichverteilt", "sternnah"))
def test_rucksack_n_mal_dp_zaehlt_n_mal_2_n_minus_1_und_gleicht_dem_umwurzeln(form):
    n = 9
    rng = SplitMix64(11)
    par = B.erzeuge(form, n, rng)
    val = [1 + rng.below(20) for _ in range(n)]
    size = [1 + rng.below(5) for _ in range(n)]
    cnt = [0]
    naiv = R.rucksack_naiv_alle(par, val, size, 8, cnt)
    assert cnt[0] == n * 2 * (n - 1)
    assert naiv == R.rucksack_umwurzeln(par, val, size, 8) == rucksack_werte_aufzaehlen(par, val, size, 8)


def test_rucksack_handbeispiel_60_gegen_60():
    a = ev.analyse(ev.Settings(aufgabe=C.AUFGABEN[3]))
    assert (a["faltungen_ab"], a["faltungen_um"], a["faltungen_naiv"]) == (10, 60, 60)


# --- große Bäume ----------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("aufgabe", C.AUFGABEN[:3])
def test_analyse_bei_n_1000_alle_aufgaben(aufgabe):
    a = ev.analyse(ev.Settings(form="Pfad", n=C.N_MAX, aufgabe=aufgabe))
    assert a["inst"].n == C.N_MAX and a["besuche"]["naiv"] == C.N_MAX**2 and not a["besuche"]["gezaehlt"]
    assert len(ev.tabelle_haupt(a)) == C.TABELLE_MAX


def test_zaehlen_pfad_1000_ist_eine_fibonacci_zahl_riesengross_und_formatiert():
    a = ev.analyse(ev.Settings(form="Pfad", n=C.N_MAX, aufgabe=C.AUFGABEN[1]))
    assert a["wurzel"] > 10**200
    assert "× 10^" in ev.grosse_zahl(a["wurzel"]) and "." not in ev.grosse_zahl(a["wurzel"]).split(" × ")[0].replace(",", "")


def test_rucksack_ueber_der_grenze_wird_nicht_gerechnet():
    a = ev.analyse(ev.Settings(form="gleichverteilt", n=C.RUCKSACK_N_MAX + 1, aufgabe=C.AUFGABEN[3]))
    assert a["zu_gross"] is True and "opt" not in a


# --- Formatierung -----------------------------------------------------------------------------------------------------------------------------
def test_zahl_und_sek():
    assert ev.zahl(1234567) == "1.234.567" and ev.zahl(0.5, 2) == "0,50"
    assert ev.sek(4e-5) == "40 µs" and ev.sek(0.0123) == "12 ms" and ev.sek(0.00123) == "1,2 ms" and ev.sek(2.34) == "2,3 s"
    assert ev.grosse_zahl(999_999_999_999) == "999.999.999.999" and ev.grosse_zahl(10**12) == "1,000 × 10^12"


def test_menge_text_kurz_und_lang():
    assert ev.menge_text([0, 3]) == "{0, 3}" and ev.menge_text(list(range(30))) == "30 Knoten"


# --- Instanzbau -------------------------------------------------------------------------------------------------------------------------------
def test_instanz_werte_und_groessen_in_den_grenzen_und_getrennte_stroeme():
    inst = ev.baue_instanz(ev.Settings(form="gleichverteilt", n=200, seed=17))
    assert min(inst.w) >= 1 and max(inst.w) <= C.WERT_MAX
    assert min(inst.groesse) >= 1 and max(inst.groesse) <= C.GROESSE_MAX
    inst2 = ev.baue_instanz(ev.Settings(form="Pfad", n=200, seed=17))
    assert inst2.w == inst.w and inst2.groesse == inst.groesse and inst2.par != inst.par  # die Form ändert Werte und Größen nicht


def test_handbeispiel_ist_fest_und_unabhaengig_von_n_und_seed():
    a = ev.baue_instanz(ev.Settings(form=C.HANDBEISPIEL, n=50, seed=999))
    assert a.par == [-1, 0, 0, 1, 1, 2] and a.w == [5, 4, 3, 2, 6, 7] and a.n == 6


def test_kleinstes_gegenbeispiel_ist_der_pfad_mit_drei_knoten():
    gb = ev.kleinstes_gegenbeispiel()
    assert gb["n"] == 3 and gb["par"] == [-1, 0, 1] and gb["wahr"] == [2, 1, 2] and gb["falsch"] != gb["wahr"]


def test_division_mit_zwei_knoten():
    d = ev.division_vergleich([-1, 0])
    assert d["bricht"] is True and d["blatt"] == 1


def test_semiring_alle_wurzeln_n_gleich_2():
    par = [-1, 0]
    assert S.alle_wurzeln(par, [3, 5], S.SEMIRINGE["zaehlen"]) == [1, 1]  # die einzige Menge mit v (ohne den Nachbarn) je Knoten
