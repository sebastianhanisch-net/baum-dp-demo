"""Behauptungen der README: jede Zahl steht hier, aus `bdp_tables.json` abgelesen oder im Code gezählt (DEMO-PLAYBOOK §4).

Stufen: (1) die README enthält genau die Zeichenketten, die sich aus der Tabelle ergeben; (2) jede Zahl der Befunde-Tabelle ist durch eine dieser Zeichenketten gedeckt;
(3) die Tabellen sind reproduzierbar (`tests/test_tables.py`) und die Zählungen (Besuche, Faltungen) laufen hier im Code. Zeiten sind Wanduhrzeiten und werden nie neu gemessen,
nur in ihrer Form und ihren Verhältnissen gelesen."""

import re
from pathlib import Path

import bdp_baeume as B
import bdp_constants as C
import bdp_evaluation as ev
import bdp_mis as M
import bdp_rucksack as R
from bdp_rng import SplitMix64

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
T = ev.lade_tabellen()
Z = ev.zahl


def abschnitt(von, bis):
    i = README.index(von)
    return README[i : README.index(bis, i)]


BEFUNDE = abschnitt("## Befunde (gemessen", "### Befunde und Korrekturen")
KORREKTUREN = abschnitt("### Befunde und Korrekturen", "## Ehrliche Grenzen")

# ---- Zahlen aus den Tabellen ------------------------------------------------------------------------------------------------------------------
UM = T["umwurzeln"]["zeilen"]
LO = T["mis_loeser"]["zeilen"]
RU = T["rucksack"]["zeilen"]
BPZ = T["bp"]["zeilen"]
ZA = {(z["aufgabe"], z["verfahren"]): z for z in T["zaehlungen"]["zeilen"]}
PFAD = T["mis_loeser"]["pfad_presolve"]


def _pfad(n, v):
    return [z for z in PFAD if z["n"] == n and z["variante"] == v]


def _bp(graph, kopplung, j, d=0.0):
    z = ev.bp_zelle_tabelle(graph, kopplung, j, d)
    assert z is not None
    return z


def claims() -> list[str]:
    """Die Zeichenketten, die in der Befunde-Tabelle stehen müssen."""
    c = []
    zv = [z["zeit_verh"][1] / (z["n"] / 2) for z in UM]
    c.append(f"das {Z(min(zv), 1)}- bis {Z(max(zv), 1)}-Fache von n/2")
    c.append(f"je Baum das {Z(min(z['zeit_verh'][0] / (z['n'] / 2) for z in UM), 1)}- bis {Z(max(z['zeit_verh'][2] / (z['n'] / 2) for z in UM), 1)}-Fache")
    c.append(f"({len(UM)} Zellen")
    je_n = {z["n"]: z["baeume"] for z in UM}
    c.append(f"Bäume je Zelle: {je_n[100]}, {je_n[300]} und {je_n[1000]}")
    laeufe = [x for z in UM for x in z["mip_laeufe"]]
    c.append(f"{min(laeufe)} bis {max(laeufe)} Löserläufe")
    c.append(f"das {Z(min(z['mip_zu_um'][0] for z in UM), 0)}- bis {Z(max(z['mip_zu_um'][2] for z in UM), 0)}-Fache")
    for aufg, verf, text in (
        ("exzentrizitaet", "ohne Ausschluss des Kindes", "nur in {r} von {v} kleinen Bäumen"),
        ("exzentrizitaet", "mit Ausschluss des Kindes", "mit Ausschluss in {r} von {v}"),
        ("mis", "Subtraktion", "{r} von {v} Bäumen (n = 2 bis 12)"),
        ("zaehlen_erzwungen", "Präfix/Suffix", "stimmen in {r} von {v}"),
        ("rucksack", "Präfix/Suffix-Faltungen", "in {r} von {v} Bäumen (n = 2 bis 9)"),
    ):
        z = ZA[(aufg, verf)]
        c.append(text.format(r=z["richtig"], v=z["von"]))
    ohne = ZA[("exzentrizitaet", "ohne Ausschluss des Kindes")]
    c.append(f"falsch in {ohne['von'] - ohne['richtig']};")
    div = ZA[("zaehlen_erzwungen", "Division")]
    c.append(f"in {div['bricht']} von {div['von']} Bäumen (n = 3 bis 11) 0/0")
    q = [z["loeser_zu_dp"][1] for z in LO]
    c.append(f"das {Z(min(q), 0)}- bis {Z(max(q), 0)}-Fache ({len(LO)} Zellen")
    n4 = [z for z in LO if z["n"] == 10000]
    c.append(f"braucht die DP {Z(min(z['dp_s'][1] for z in n4) * 1000, 1)} bis {Z(max(z['dp_s'][1] for z in n4) * 1000, 1)} ms")
    c.append(f"HiGHS (Presolve an) {Z(min(z['an_s'] for z in n4) * 1000, 0)} bis {Z(max(z['an_s'] for z in n4) * 1000, 0)} ms")
    haupt = next(z for z in LO if z["n"] == 100000 and z["form"] == "pfad")
    an = _pfad(100000, "an")
    c.append(", ".join([ev.sek(haupt["an_s"])] + [ev.sek(z["sekunden"]) for z in an]).replace(", ", ", ", 1).rsplit(", ", 1)[0] + " und " + ev.sek(an[-1]["sekunden"]))
    assert all(z["status"] == 1 for z in an) and haupt["an_s"] > 30
    aus, lp = _pfad(100000, "aus"), _pfad(100000, "lp")
    c.append(f"Presolve aus {ev.sek(aus[0]['sekunden'])} und {ev.sek(aus[1]['sekunden'])}, nur LP {ev.sek(lp[0]['sekunden'])} und {ev.sek(lp[1]['sekunden'])}")
    c.append(f"({Z(_pfad(30000, 'an')[0]['sekunden'], 2)} s)")
    gr = T["mis_loeser"]["zeitgrenze_erreicht"]
    c.append(f"In {len(gr)} von {3 * sum(z['baeume'] for z in LO)} Löserläufen")
    rq = [z["loeser_zu_dp"][1] for z in RU]
    c.append(f"In {sum(1 for x in rq if x < 1)} von {len(RU)} Zellen ist HiGHS im Median schneller")
    c.append(f"das {Z(min(rq), 3)}- bis {Z(max(rq), 2)}-Fache (je Baum höchstens {Z(max(z['loeser_zu_dp'][2] for z in RU), 2)})")
    c.append(f"Familie A, n = 100: {next(z for z in RU if z['familie'] == 'A' and z['n'] == 100)['faltungen']} Faltungen")
    c.append(f"in {sum(1 for z in RU if z['knoten_max'] <= 1)} von {len(RU)} Zellen höchstens einen Knoten")
    baum = [_bp("Baum", "ferromagnetisch", 0.8), _bp("Baum", "ferromagnetisch", 1.5), _bp("Baum", "Spinglas", 1.2)]
    c.append(f"höchstens {Z(max(z['maximum'] for z in baum) * 1e15, 1)} · 10^-15")
    k1, k2 = _bp("Kreis", "ferromagnetisch", 0.35), _bp("Kreis", "ferromagnetisch", 1.2)
    c.append(f"mittlerer Fehler {Z(k1['mittel'], 5)}; |J| = 1,2: {Z(k2['mittel'], 3)}".replace("|J|", "\\|J\\|"))
    c.append(f"(\\|J\\| = 0,8): {Z(_bp('Baum + 1 Kante', 'ferromagnetisch', 0.8)['mittel'], 3)}; Baum + 4 Kanten: {Z(_bp('Baum + 4 Kanten', 'ferromagnetisch', 0.8)['mittel'], 3)}")
    c.append(f"|J| = 0,1: {Z(_bp('K8', 'ferromagnetisch', 0.1)['mittel'], 3)}".replace("|J|", "\\|J\\|"))
    c.append(f"|J| = 0,2: {Z(_bp('K8', 'ferromagnetisch', 0.2)['mittel'], 3)}".replace("|J|", "\\|J\\|"))
    b4, b4d = _bp("Baum + 4 Kanten", "Spinglas", 1.2), _bp("Baum + 4 Kanten", "Spinglas", 1.2, 0.5)
    k8, k8d = _bp("K8", "Spinglas", 0.5), _bp("K8", "Spinglas", 0.5, 0.5)
    c.append(f"{b4['nicht_konvergiert']} von 200 nicht konvergiert, gedämpft (0,5) {b4d['nicht_konvergiert']}")
    c.append(f"{k8['nicht_konvergiert']} von 200, gedämpft (0,5) {k8d['nicht_konvergiert']}")
    return c


def test_jede_behauptung_der_befunde_tabelle_steht_in_der_readme():
    fehlt = [c for c in claims() if c not in BEFUNDE]
    assert not fehlt, fehlt


def test_korrekturen_nennen_die_gemessenen_zahlen():
    b4, b4d = _bp("Baum + 4 Kanten", "Spinglas", 1.2), _bp("Baum + 4 Kanten", "Spinglas", 1.2, 0.5)
    k8, k8d = _bp("K8", "Spinglas", 0.5), _bp("K8", "Spinglas", 0.5, 0.5)
    for text in (f"{k8['nicht_konvergiert']} von 200 nicht konvergiert ungedämpft, {k8d['nicht_konvergiert']} gedämpft", f"Baum + 4 Kanten: {b4['nicht_konvergiert']} und {b4d['nicht_konvergiert']}"):
        assert text in KORREKTUREN, text
    an = _pfad(100000, "an")
    haupt = next(z for z in LO if z["n"] == 100000 and z["form"] == "pfad")
    zeiten = [haupt["an_s"]] + [z["sekunden"] for z in an]
    assert f"{Z(min(zeiten), 1)} bis {Z(max(zeiten), 1)} s" in KORREKTUREN
    zv = [z["zeit_verh"][1] / (z["n"] / 2) for z in UM]
    assert f"im Median je Zelle das {Z(min(zv), 1)}- bis {Z(max(zv), 1)}-Fache" in KORREKTUREN


def test_planzahlen_stehen_nur_in_den_korrekturen_und_sind_als_solche_benannt():
    for plan in ("53,2 s", "159 von 200", "163 und 154", "höchstens 0,76", "7,99", "29 von 32", "1,1- bis 1,9-Fache von n/2 je Baum"):
        assert plan in KORREKTUREN, plan
        assert plan not in BEFUNDE, plan
    assert "Planung" in KORREKTUREN


def test_jede_zahl_der_befunde_tabelle_ist_gedeckt():
    """Jedes Zahlenwort der Befunde-Tabelle kommt in einer der Zeichenketten aus `claims()` oder in der Liste der hier im Code gezählten Zahlen vor."""
    gedeckt = " ".join(claims()) + " " + GEZAEHLT
    muster = r"\d[\d.,]*\d|\d"
    zahlwoerter = set(re.findall(muster, BEFUNDE))
    ungedeckt = {z for z in zahlwoerter if z not in set(re.findall(muster, gedeckt)) and z not in {"0", "1", "2", "3", "4", "5", "6", "8", "10", "100", "300"}}
    assert not ungedeckt, sorted(ungedeckt)


# Eingaben der Messung (nicht gemessen): n-Werte, Kopplungen, Dämpfung, Zeitgrenzen; gezählt: Besuche und Faltungen (siehe unten)
GEZAEHLT = ("36 12 10 40 120 1.000 10.000 100.000 30.000 5 s 10 s 3 bis 12 0–1–2 60 468 2.388 12 (n − 1) n/6 n/2 20 n = 2 bis 12 0,35 0,5 0,8 1,2 1,5 0,1 0,2 "
            "10^-10 -15")


# ---- im Code gezählte Zahlen ------------------------------------------------------------------------------------------------------------------
def test_handbeispiel_36_gegen_12_und_60_gegen_60():
    a = ev.analyse(ev.Settings())
    assert (a["besuche"]["naiv"], a["besuche"]["um"]) == (36, 12) and "36 gegen 12" in README
    r = ev.analyse(ev.Settings(aufgabe=C.AUFGABEN[3]))
    assert (r["faltungen_um"], r["faltungen_naiv"]) == (60, 60) and "60 gegen 60 Faltungen" in README


def test_faltungen_12_n_minus_1_fuer_die_in_der_readme_genannten_n():
    for n in (6, 40, 200):
        par = B.erzeuge("gleichverteilt", n, SplitMix64(3))
        cnt = [0]
        R.rucksack_umwurzeln(par, [1 + i % 7 for i in range(n)], [1 + i % 5 for i in range(n)], 6, cnt)
        assert cnt[0] == 12 * (n - 1)
        assert Z(12 * (n - 1)) in README


def test_besuche_n_quadrat_und_2n_fuer_10_40_120():
    for n in (10, 40, 120):
        par = B.erzeuge("gleichverteilt", n, SplitMix64(n))
        w = B.werte_ziehen(n, SplitMix64(n + 1))
        cn, cu = [0], [0]
        M.mis_naiv_alle(par, w, cn)
        M.mis_umwurzeln(par, w, cu)
        assert (cn[0], cu[0]) == (n * n, 2 * n)


def test_readme_nennt_die_zellenzahlen():
    assert len(LO) == 20 and len(RU) == 32 and len(BPZ) == 14 and len(UM) == 15
    assert all(z["anzahl"] == 200 for z in BPZ)
    for text in ("32 Zellen", "14 Zellen mit je 200 Instanzen", "n = 100, 300, 1.000, fünf Formen, 5 bzw. 3 Bäume"):
        assert text in README


def test_readme_nennt_keine_verbotenen_woerter():
    for wort in ("trägt", "tragen", "Schwanz", "Saatwert", "Gestalt"):
        assert wort not in README, wort
