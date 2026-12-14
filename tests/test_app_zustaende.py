"""AppTest über alle Aufgaben, Baumformen und Randwerte (DEMO-PLAYBOOK §3): keine Ausnahme, die erwarteten Bestandteile sind da,
Live-Messknöpfe laufen, und die Handbeispiel-Zahlen stehen auf der Seite."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import bdp_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _texte(at) -> str:
    teile = [m.value for m in at.markdown] + [c.value for c in at.caption] + [s.value for s in at.success] + [i.value for i in at.info] + [w.value for w in at.warning]
    return "\n".join(teile)


def _setze(at, **werte):
    for key, wert in werte.items():
        for bereich in (at.sidebar, at.main):
            gefunden = False
            for art in ("selectbox", "slider", "number_input", "select_slider", "radio"):
                try:
                    getattr(bereich, art)(key=key).set_value(wert)
                    gefunden = True
                    break
                except KeyError:
                    continue
            if gefunden:
                break
        else:
            raise AssertionError(key)
    at.run()
    assert not at.exception, ({k: v for k, v in werte.items()}, [str(e) for e in at.exception])


def test_handbeispiel_zeigt_das_optimum_20_und_die_besuche_36_und_12():
    at = _app()
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Bester Wert (unabhängige Menge)"] == "20"
    assert metrics["Besuche: Umwurzeln"] == "12"
    assert metrics["Besuche: n-mal-DP"] == "36"
    assert "{0, 3, 4, 5}" in at.metric[0].delta


@pytest.mark.parametrize("aufgabe", C.AUFGABEN)
@pytest.mark.parametrize("form", C.FORMEN)
def test_jede_aufgabe_mit_jeder_form(aufgabe, form):
    at = _app()
    _setze(at, aufgabe_select=aufgabe, form_select=form)


@pytest.mark.parametrize("aufgabe", C.AUFGABEN)
@pytest.mark.parametrize("n", [C.N_MIN, C.N_MAX])
def test_jede_aufgabe_an_den_grenzen_von_n(aufgabe, n):
    at = _app()
    _setze(at, form_select="gleichverteilt", n_slider=n, aufgabe_select=aufgabe)


def test_rucksack_am_regler_maximum_ist_live_noch_moeglich():
    at = _app()
    _setze(at, form_select="gleichverteilt", n_slider=C.RUCKSACK_N_MAX, aufgabe_select=C.AUFGABEN[3], kap_slider=C.KAP_MAX)
    assert any(m.label == "Bester Wert (Rucksack)" for m in at.metric)


def test_rucksack_ueber_der_live_grenze_zeigt_hinweis_statt_rechnung():
    at = _app()
    _setze(at, form_select="gleichverteilt", n_slider=C.RUCKSACK_N_MAX + 1, aufgabe_select=C.AUFGABEN[3])
    assert not any(m.label == "Bester Wert (Rucksack)" for m in at.metric)
    assert "rechnet live nur bis" in _texte(at)


@pytest.mark.parametrize("kap", [C.KAP_MIN, 1, C.KAP_MAX])
def test_rucksack_kapazitaet_an_den_grenzen(kap):
    at = _app()
    _setze(at, aufgabe_select=C.AUFGABEN[3], kap_slider=kap)


def test_stern_zaehlen_zeigt_den_divisionsabbruch():
    at = _app()
    at.sidebar.button(key="preset_Stern: Division scheitert").click().run()
    assert not at.exception
    assert any("ZeroDivisionError" in w.value for w in at.warning)


def test_n_gleich_2_ist_ehrlich_kein_gewinn():
    at = _app()
    at.sidebar.button(key="preset_Ohne Effekt: n = 2").click().run()
    assert not at.exception
    assert any("kein Gewinn" in i.value for i in at.info)


def test_handbeispiel_wechselt_bei_aenderung_von_n_auf_gleichverteilt():
    at = _app()
    _setze(at, n_slider=30)
    assert at.sidebar.selectbox(key="form_select").value == "gleichverteilt"


def test_neuer_baum_wuerfeln_wechselt_vom_handbeispiel():
    at = _app()
    knopf = next(b for b in at.sidebar.button if "würfeln" in b.label)
    knopf.click().run()
    assert not at.exception
    assert at.sidebar.selectbox(key="form_select").value == "gleichverteilt"
    assert at.sidebar.slider(key="n_slider").value >= 12


MESSKNOEPFE = ["zeit_messen", "loeser_messen", "alle_messen", "rucksack_messen", "bp_messen"]


@pytest.mark.parametrize("key", MESSKNOEPFE)
def test_live_messknopf_laeuft_und_zeigt_ein_verdikt(key):
    at = _app()
    _setze(at, form_select="gleichverteilt", n_slider=60)
    vorher = len(at.success) + len(at.info) + len(at.warning)
    at.button(key=key).click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert len(at.success) + len(at.info) + len(at.warning) >= vorher + 1


def test_bp_live_fuer_spinglas_auf_k8_laeuft():
    at = _app()
    _setze(at, bp_graph_select="K8", bp_kopplung_radio="Spinglas", bp_j_slider=0.5)
    at.button(key="bp_messen").click().run()
    assert not at.exception
    assert any("keine Garantie" in w.value for w in list(at.warning) + list(at.info))


def test_permalink_mit_ungueltigen_werten_wird_begrenzt():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.query_params["n"] = "99999"
    at.query_params["form"] = "Unsinn"
    at.query_params["kap"] = "-5"
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.sidebar.slider(key="n_slider").value == C.N_MAX
    assert at.sidebar.selectbox(key="form_select").value == C.DEFAULT_FORM
    assert at.sidebar.slider(key="kap_slider").value == C.KAP_MIN


def test_permalink_handbeispiel_setzt_n_auf_6():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.query_params["form"] = "Handbeispiel"
    at.query_params["n"] = "50"
    at.run()
    assert not at.exception
    assert at.sidebar.slider(key="n_slider").value == C.HANDBEISPIEL_N
