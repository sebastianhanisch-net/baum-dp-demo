"""Verdikte: jede Zahl und jede Verzweigung an von Hand gesetzten Zeilen (DEMO-PLAYBOOK §3). Die Verdikte sind reine Funktionen `(Art, Text)`."""

import bdp_constants as C
import bdp_evaluation as ev


def _ok(v):
    kind, text = v
    assert kind in ("success", "info", "warning")
    assert isinstance(text, str) and text
    assert "trägt" not in text and "tragen" not in text and "Schwanz" not in text and "Saatwert" not in text
    return kind, text


# --- Besuche ----------------------------------------------------------------------------------------------------------------------------------
def test_besuche_handbeispiel_36_gegen_12():
    kind, text = _ok(ev.verdict_besuche(6, 36, 12, True))
    assert kind == "success"
    assert "36" in text and "12" in text and "Knotenbesuche" in text and "im Code gezählt" in text and "n/2" in text


def test_besuche_nach_formel_nennt_die_herkunft():
    kind, text = _ok(ev.verdict_besuche(1000, 1_000_000, 2000, False))
    assert "1.000.000" in text and "2.000" in text and "nach der Formel" in text and "500" in text


def test_besuche_bei_n_gleich_2_kein_gewinn():
    kind, text = _ok(ev.verdict_besuche(2, 4, 4, True))
    assert kind == "info" and "kein Gewinn" in text


# --- Division ---------------------------------------------------------------------------------------------------------------------------------
def test_division_bricht_und_praefix_rechnet():
    kind, text = _ok(ev.verdict_division({"blatt": 7, "bricht": True, "division": None, "praefix": [0]}))
    assert kind == "warning" and "ZeroDivisionError" in text and "Blatt 7" in text and "Präfix" in text


def test_division_ohne_abbruch_und_ohne_blatt():
    assert _ok(ev.verdict_division({"blatt": 3, "bricht": False, "division": [1], "praefix": [1]}))[0] == "success"
    assert _ok(ev.verdict_division(None))[0] == "info"


# --- Zeit, live -------------------------------------------------------------------------------------------------------------------------------
def _zeit(naiv, um, n=100):
    return {"n": n, "besuche_naiv": n * n, "besuche_um": 2 * n, "naiv_s": [naiv * 0.9, naiv, naiv * 1.1], "um_s": [um * 0.9, um, um * 1.1], "wdh": 5}


def test_zeit_im_bereich_ist_success_mit_vielfachem_von_n_halbe():
    kind, text = _ok(ev.verdict_zeit(_zeit(3.0e-3, 4.0e-5)))  # Verhältnis 75 gegen n/2 = 50: das 1,5-Fache
    assert kind == "success" and "75" in text and "1,5-Fache" in text and "Python" in text


def test_zeit_ausserhalb_des_bereichs_ist_warning():
    kind, text = _ok(ev.verdict_zeit(_zeit(1.0e-1, 1.0e-5)))  # 10.000 gegen 50
    assert kind == "warning" and "außerhalb" in text


def test_zeit_n_2_ist_info():
    assert _ok(ev.verdict_zeit(_zeit(1.0e-5, 1.0e-5, n=2)))[0] == "info"


# --- Löser, live ------------------------------------------------------------------------------------------------------------------------------
def _loeser(dp, an, aus, lp, status=None, n=1000):
    return {"n": n, "opt": 777, "dp_s": dp, "an_s": an, "aus_s": aus, "lp_s": lp, "status": status or {"an": 0, "aus": 0, "lp": 0}, "zeitgrenze": 5.0}


def test_loeser_dp_gewinnt():
    kind, text = _ok(ev.verdict_loeser(_loeser(1.0e-3, 3.0e-2, 6.0e-2, 4.0e-2)))
    assert kind == "success" and "30" in text and "Python gegen C++" in text and "777" in text


def test_loeser_loeser_gewinnt_zweig():
    kind, text = _ok(ev.verdict_loeser(_loeser(5.0e-2, 1.0e-2, 2.0e-2, 3.0e-2)))
    assert kind == "info" and "schneller als die Python-DP" in text


def test_loeser_ohne_beweis_ist_warning_mit_statustext():
    kind, text = _ok(ev.verdict_loeser(_loeser(1.0e-3, 5.0, 6.0e-2, 4.0e-2, status={"an": 1, "aus": 0, "lp": 0})))
    assert kind == "warning" and "Nicht bewiesen" in text and "an:" in text


# --- Alle Wurzeln -----------------------------------------------------------------------------------------------------------------------------
def test_alle_wurzeln_zeigt_laeufe_und_verhaeltnis():
    kind, text = _ok(ev.verdict_alle_wurzeln({"n": 300, "um_s": 1.0e-4, "naiv_s": 3.0e-2, "loeser_s": 0.5, "laeufe": 140, "bewiesen": True}))
    assert kind == "success" and "140 Löserläufen" in text and "5.000" in text


def test_alle_wurzeln_nicht_bewiesen_ist_warning():
    kind, text = _ok(ev.verdict_alle_wurzeln({"n": 300, "um_s": 1.0e-4, "naiv_s": 3.0e-2, "loeser_s": 10.0, "laeufe": 140, "bewiesen": False}))
    assert kind == "warning" and "nicht bewiesen" in text


# --- Rucksack ---------------------------------------------------------------------------------------------------------------------------------
def _ruck(dp, an, aus, status=None):
    return {"n": 100, "kap": 300, "opt": 400, "faltungen": 198, "dp_s": dp, "an_s": an, "aus_s": aus, "knoten": 1, "status": status or {"an": 0, "aus": 0}}


def test_rucksack_loeser_gewinnt():
    kind, text = _ok(ev.verdict_rucksack(_ruck(0.1, 0.002, 0.004)))
    assert kind == "info" and "HiGHS ist schneller" in text and "0,02" in text and "übersetzte DP haben wir nicht gemessen" in text


def test_rucksack_dp_gewinnt_zweig_mit_handgesetzten_zahlen():
    kind, text = _ok(ev.verdict_rucksack(_ruck(0.001, 0.05, 0.08)))
    assert kind == "success" and "die DP schneller" in text and "50" in text


def test_rucksack_ohne_beweis_ist_warning():
    kind, text = _ok(ev.verdict_rucksack(_ruck(0.1, 0.002, 10.0, status={"an": 0, "aus": 1})))
    assert kind == "warning" and "Zeitgrenze" in text


def test_rucksack_haupt_handbeispiel_60_gegen_60():
    a = ev.analyse(ev.Settings(aufgabe=C.AUFGABEN[3]))
    kind, text = _ok(ev.verdict_rucksack_haupt(a))
    assert kind == "success" and "Wert 20" in text and "10" in text and "60" in text and "n/6" in text


def test_rucksack_haupt_zu_gross_nennt_die_grenze():
    a = ev.analyse(ev.Settings(form="gleichverteilt", n=C.RUCKSACK_N_MAX + 1, aufgabe=C.AUFGABEN[3]))
    kind, text = _ok(ev.verdict_rucksack_haupt(a))
    assert kind == "info" and "200" in text


def test_rucksack_haupt_knoten_die_nicht_passen():
    a = ev.analyse(ev.Settings(aufgabe=C.AUFGABEN[3], kap=2))  # Größen 3, 2, 4, 1, 2, 3: Knoten 0, 2 und 5 passen nicht
    kind, text = _ok(ev.verdict_rucksack_haupt(a))
    assert "3 Knoten passen nicht" in text


# --- Belief Propagation -----------------------------------------------------------------------------------------------------------------------
def _bp(graph="Kreis", kopplung="ferromagnetisch", mittel=0.059, maximum=0.088, konv=200, nicht=0, daempfung=0.0):
    return {"graph": graph, "kopplung": kopplung, "j": 1.2, "daempfung": daempfung, "anzahl": konv + nicht, "konvergiert": konv, "nicht_konvergiert": nicht, "mittel": mittel, "maximum": maximum}


def test_bp_baum_ist_exakt():
    kind, text = _ok(ev.verdict_bp(_bp("Baum", mittel=3e-16, maximum=9e-16)))
    assert kind == "success" and "exakt" in text


def test_bp_kreis_nennt_kriterium_und_keine_garantie():
    kind, text = _ok(ev.verdict_bp(_bp()))
    assert kind == "info" and "keine Garantie" in text and "10^-10" in text and "500" in text and "0,0590" in text and "falsch" not in text


def test_bp_nicht_konvergiert_ist_warning_mit_zaehlung():
    kind, text = _ok(ev.verdict_bp(_bp("K8", "Spinglas", konv=44, nicht=156, daempfung=0.5)))
    assert kind == "warning" and "156 von 200 nicht konvergiert" in text and "Dämpfung 0,5" in text and "Spinglas" in text


def test_bp_keine_konvergenz_gibt_kein_ergebnis():
    kind, text = _ok(ev.verdict_bp(_bp("K8", "Spinglas", mittel=None, maximum=None, konv=0, nicht=200)))
    assert kind == "warning" and "keiner von 200" in text


# --- Tabellenverdikte (aus den eingefrorenen Tabellen, ohne Handzeilen: Struktur und Wortlaut) ------------------------------------------------
def test_tabellenverdikte_haben_art_und_ihre_kernaussagen():
    k, t = _ok(ev.verdict_subtraktion())
    assert "118" in t and "200" in t and "400 von 400" in t
    k, t = _ok(ev.verdict_division_zaehlung())
    assert k == "warning" and "150 von 150" in t
    k, t = _ok(ev.verdict_umwurzeln_tabelle())
    assert "n/2" in t and "Python" in t
    k, t = _ok(ev.verdict_loeser_tabelle())
    assert "Status 1" in t and "nicht untersucht" in t
    k, t = _ok(ev.verdict_rucksack_tabelle())
    assert "32 von 32" in t and "Python gegen C++" in t


def test_ausschluss_wahl_hat_zu_jeder_aufgabe_ein_verdikt():
    for wahl in ev.AUSSCHLUSS_WAHL:
        _ok(ev.verdict_ausschluss(wahl))
