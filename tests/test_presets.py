"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, jedes Preset zeigt, was seine Hilfe sagt."""

import pytest

import bdp_constants as C
import bdp_evaluation as ev
import bdp_presets as P

DEFAULT_PRESET = "Handbeispiel (6 Knoten)"


def _settings(name):
    p = C.PRESETS[name]
    return ev.Settings(p["form"], p["n"], p["seed"], p["aufgabe"], p["kap"])


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_ziel_nennt_nur_vorhandene_presets():
    assert set(C.PRESET_ZIEL) <= set(C.PRESETS)


def test_preset_values_are_inside_the_slider_bounds_and_options():
    for name, preset in C.PRESETS.items():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            wert = preset[key]
            if spec.options is not None:
                assert wert in spec.options, (name, key)
            else:
                assert spec.lo <= wert <= spec.hi, (name, key)


def test_default_preset_equals_the_default_settings():
    assert next(iter(C.PRESETS)) == DEFAULT_PRESET
    assert _settings(DEFAULT_PRESET) == ev.Settings()
    for state_key, spec in P.SETTING_SPECS.items():
        key = next(k for k, v in P.PRESET_KEYS.items() if v == state_key)
        assert C.PRESETS[DEFAULT_PRESET][key] == spec.default, state_key


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_begrenzen_bei_auswahl_und_zahl():
    n = P.SETTING_SPECS["n_slider"]
    assert P.begrenzen(n, 5000) == C.N_MAX and P.begrenzen(n, 0) == C.N_MIN and P.begrenzen(n, 40) == 40
    form = P.SETTING_SPECS["form_select"]
    assert P.begrenzen(form, "Pfad") == "Pfad" and P.begrenzen(form, "Baum") is None
    j = P.SETTING_SPECS["bp_j_slider"]
    assert P.begrenzen(j, 9.0) == C.BP_J_MAX and P.begrenzen(j, 0.0) == C.BP_J_MIN


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_every_preset_runs_through_the_analysis(name):
    a = ev.analyse(_settings(name))
    assert a["inst"].n == C.PRESETS[name]["n"]


def test_presets_zeigen_ihr_ergebnis():
    """Die Hilfetexte sagen, was das Preset zeigt: das muss auch stimmen."""
    a = ev.analyse(_settings("Handbeispiel (6 Knoten)"))
    assert a["wurzel"] == 20 and a["menge"] == [0, 3, 4, 5]  # „Optimum 20 mit den Knoten 0, 3, 4, 5“
    a = ev.analyse(_settings("Pfad: alle Wurzeln, n = 300"))
    assert a["inst"].n == 300 and a["besuche"]["naiv"] == 90000 and a["besuche"]["um"] == 600
    a = ev.analyse(_settings("Stern: Division scheitert"))
    assert a["art"] == "zaehlen" and a["division"]["bricht"] is True and a["inst"].n == 8
    a = ev.analyse(_settings("Rucksack mit C = 30"))
    assert a["art"] == "rucksack" and a["inst"].n == 40 and a["kap"] == 30
    a = ev.analyse(_settings("Ohne Effekt: n = 2"))
    assert a["besuche"]["naiv"] == 4 and a["besuche"]["um"] == 4  # n/2 = 1
    assert C.PRESETS["Baum + 4 Kanten (Belief Propagation)"]["bp_graph"] == "Baum + 4 Kanten"


def test_bp_preset_trifft_eine_eingefrorene_zelle():
    p = C.PRESETS["Baum + 4 Kanten (Belief Propagation)"]
    z = ev.bp_zelle_tabelle(p["bp_graph"], p["bp_kopplung"], p["bp_j"], p["bp_daempfung"])
    assert z is not None and z["anzahl"] == 200


def test_jeder_regler_wirkt_auf_die_analyse():
    """Kein toter Regler: jeder Regler der Analyse ändert mindestens eine Ausgabe."""
    basis = ev.Settings(form="gleichverteilt", n=30, seed=3, aufgabe=C.AUFGABEN[3], kap=20)
    a0 = ev.analyse(basis)
    assert ev.analyse(basis._replace(n=31))["inst"].n == 31
    assert ev.analyse(basis._replace(seed=4))["inst"].par != a0["inst"].par
    assert ev.analyse(basis._replace(kap=5))["opt"] != a0["opt"]
    assert ev.analyse(basis._replace(form="Pfad"))["inst"].par != a0["inst"].par
    assert ev.analyse(basis._replace(aufgabe=C.AUFGABEN[1]))["art"] == "zaehlen"
