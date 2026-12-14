"""Eingefrorene Tabellen: Aufbau, innere Stimmigkeit und Neu-Rechnen der deterministischen Teile (Zählungen, BP-Zellen, Besuche).

Zeiten werden nicht neu gemessen; geprüft werden nur ihre Form (Minimum <= Median <= Maximum, Status) und ihre Ordnung."""

import importlib.util
from pathlib import Path

import pytest

import bdp_evaluation as ev

ROOT = Path(__file__).resolve().parent.parent
T = ev.lade_tabellen()


@pytest.fixture(scope="module")
def werkzeug():
    spec = importlib.util.spec_from_file_location("bdp_make_tables", ROOT / "tools" / "bdp_make_tables.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def test_aufbau_der_abschnitte():
    assert set(T) >= {"umwurzeln", "mis_loeser", "rucksack", "zaehlungen", "bp"}
    assert len(T["umwurzeln"]["zeilen"]) == 15 and len(T["mis_loeser"]["zeilen"]) == 20
    assert len(T["rucksack"]["zeilen"]) == 32 and len(T["bp"]["zeilen"]) == 14
    assert {z["form"] for z in T["umwurzeln"]["zeilen"]} == {"pfad", "gleichverteilt", "rekursiv", "sternnah", "breit"}


def test_besuche_der_tabelle_sind_n_quadrat_und_2n():
    for z in T["umwurzeln"]["zeilen"]:
        assert (z["besuche_naiv"], z["besuche_um"]) == (z["n"] ** 2, 2 * z["n"])


def test_verteilungen_sind_geordnet_und_zeiten_positiv():
    for z in T["umwurzeln"]["zeilen"]:
        for key in ("naiv_s", "um_s", "zeit_verh", "mip_s", "mip_zu_um"):
            lo, mid, hi = z[key]
            assert 0 < lo <= mid <= hi, (z["n"], z["form"], key)
        assert z["naiv_s"][1] > z["um_s"][1]  # Ordnung: das n-mal-DP ist langsamer (nie eine feste Zahl)
        assert z["mip_s"][1] > z["um_s"][1]
        assert len(z["mip_laeufe"]) == z["baeume"] and max(z["mip_laeufe"]) <= z["n"]  # abgestimmt: nie mehr als n Läufe
    for z in T["mis_loeser"]["zeilen"]:
        assert z["dp_s"][0] <= z["dp_s"][1] <= z["dp_s"][2] and z["loeser_zu_dp"][1] > 1
    for z in T["rucksack"]["zeilen"]:
        assert z["loeser_zu_dp"][0] <= z["loeser_zu_dp"][1] <= z["loeser_zu_dp"][2] and z["faltungen"] == 2 * (z["n"] - 1)


def test_zeitverhaeltnis_in_der_naehe_von_n_halbe_nur_als_bereich():
    for z in T["umwurzeln"]["zeilen"]:
        r = z["zeit_verh"][1] / (z["n"] / 2)
        assert 0.5 <= r <= 3, (z["n"], z["form"], r)  # Kriterium aus tools/bdp_make_tables.py; fester Wert nie


def test_status_der_loeser_ist_0_ausser_der_aufgefuehrten_zelle():
    gr = T["mis_loeser"]["zeitgrenze_erreicht"]
    assert len(gr) == 1 and gr[0]["n"] == 100000 and gr[0]["form"] == "pfad" and gr[0]["variante"] == "an" and gr[0]["status"] == 1
    for z in T["mis_loeser"]["pfad_presolve"]:
        assert z["status"] == (1 if (z["n"] == 100000 and z["variante"] == "an") else 0), z


def test_abstimmung_und_messung_nutzen_getrennte_zufalls_seeds():
    quelle = (ROOT / "tools" / "bdp_make_tables.py").read_text(encoding="utf-8")
    assert "SplitMix64(1000 + 100 * ki + b)" in quelle and "SplitMix64(50000 + 1000 * ni" in quelle


def test_check_der_zaehlungen_rechnet_neu_und_stimmt(werkzeug):
    assert werkzeug.check(["zaehlungen"]) == 0


def test_check_der_besuche_stimmt(werkzeug):
    assert werkzeug.check(["umwurzeln"]) == 0


def test_bp_zellen_ohne_spinglas_auf_kreisen_werden_neu_gerechnet(werkzeug):
    """Neu gerechnet werden die schnellen Zellen (die Zellen mit 45 bis 156 nicht konvergierten Läufen brauchen je mehrere Sekunden); gleiche Zufalls-Seeds, gleiche Zahlen."""
    schnell = [ci for ci, (art, kopplung, jabs, d) in enumerate(werkzeug.BP_ZELLEN) if kopplung == "ferromagnetisch" and not (art == "K8" and jabs == 0.2 and d > 0)]
    assert len(schnell) >= 8
    for ci in schnell:
        neu = werkzeug.bp_zelle_tabelle(ci, werkzeug.BP_ZELLEN[ci])
        alt = T["bp"]["zeilen"][ci]
        for key in ("graph", "kopplung", "j", "daempfung", "anzahl", "konvergiert", "nicht_konvergiert"):
            assert neu[key] == alt[key], (ci, key)
        for key in ("mittel", "maximum"):
            assert abs(neu[key] - alt[key]) < 1e-9, (ci, key)


def test_bp_baum_zellen_sind_exakt_und_konvergieren_immer():
    for z in T["bp"]["zeilen"]:
        if z["graph"] == "Baum":
            assert z["nicht_konvergiert"] == 0 and z["maximum"] < 1e-12


def test_bp_spinglas_zellen_konvergieren_oft_nicht_und_die_zaehlung_stimmt():
    for z in T["bp"]["zeilen"]:
        assert z["konvergiert"] + z["nicht_konvergiert"] == z["anzahl"]
        if z["kopplung"] == "Spinglas" and z["graph"] != "Baum":
            assert z["nicht_konvergiert"] > 100  # die Aussage „keine Garantie“ ist hier eine Zählung


def test_zaehlungen_summen():
    for z in T["zaehlungen"]["zeilen"]:
        assert 0 <= z["richtig"] <= z["von"]
