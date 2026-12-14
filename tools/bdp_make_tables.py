"""Erzeugt die eingefrorenen Tabellen `bdp_tables.json` (alle Messungen der Demo, die live zu teuer sind) und prüft sie (`--check`).

Aufruf (Ordner der Demo, OMP_NUM_THREADS=1; jeder Aufruf mit `< /dev/null`):
    python tools/bdp_make_tables.py --only umwurzeln|mis_loeser|rucksack|zaehlungen|bp   # ein Abschnitt, schreibt/aktualisiert bdp_tables.json
    python tools/bdp_make_tables.py --check [--only ...]   # rechnet die deterministischen Teile neu (Zählungen, BP-Tabelle, Besuchszahlen) und vergleicht mit der Datei

Entscheidungskriterien, vor dem Lauf festgelegt (DEMO-PLAYBOOK §4, §11a):
  * Besuche (Zähleinheit Knotenbesuche) sind exakt n² (n-mal-DP) und 2n (Umwurzeln), im Code gezählt; die Wanduhr (Sekunden, nur als Verteilung mit Minimum/Median/Maximum
    über Bäume) wird NICHT als feste Zahl geprüft, nur als Ordnung. Die Kernbotschaft „Zählung ist eine brauchbare Prognose“ gilt nur, wenn das Zeitverhältnis in allen gemessenen
    Zellen im Bereich 0,5 bis 3 mal n/2 liegt; sonst wird die Botschaft geändert, nicht die Messung.
  * Löser: `scipy.optimize.milp`, `mip_rel_gap = 0`, Presolve an / aus / nur LP, alle Spalten werden gezeigt; Abstimmung (Presolve) auf getrennten Zufalls-Seeds (1000 + …), Messung auf anderen.
    Nur `status == 0` zählt als bewiesen; Zellen mit Status 1 werden einzeln aufgeführt.
  * Rucksack: HiGHS gewinnt, wenn Löser ÷ DP < 1 in einer Zelle; die Aussage „in allen Zellen“ ist eine Zählung (k von 32).
  * Zählungen (Subtraktion, Ausschluss): gegen Aufzählung, feste Baumreihen (Zufalls-Seeds im Code).
Zeiten gelten für den Rechner, der die Tabellen erzeugt hat (Windows, Python 3.14, ein Prozess, belastet durch parallele Arbeit anderer Sitzungen): Verteilung, keine Konstante."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

import numpy as np  # noqa: E402

import bdp_baeume as B  # noqa: E402
import bdp_bp as BP  # noqa: E402
import bdp_exzentrizitaet as EX  # noqa: E402
import bdp_loeser as L  # noqa: E402
import bdp_mis as M  # noqa: E402
import bdp_rucksack as R  # noqa: E402
import bdp_semiring as S  # noqa: E402
from bdp_rng import SplitMix64  # noqa: E402

DATEI = ROOT / "bdp_tables.json"
FORMEN = B.FORMEN_MESSUNG  # ("pfad", "gleichverteilt", "rekursiv", "sternnah", "breit")
T0 = time.time()


def zeitgemessen(fn, wiederholungen):
    out = []
    for _ in range(wiederholungen):
        t = time.perf_counter()
        fn()
        out.append(time.perf_counter() - t)
    return out


def q3(xs):
    xs = sorted(xs)
    return [xs[0], xs[len(xs) // 2], xs[-1]]


def lade():
    return json.loads(DATEI.read_text(encoding="utf-8")) if DATEI.exists() else {}


def speichere(daten):
    DATEI.write_text(json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def pruefe(bedingung, text):
    if not bedingung:
        raise AssertionError(text)


# ---------------------------------------------------------------- 1. Alle Wurzeln: n-mal-DP, Umwurzeln, n Löserläufe
def abschnitt_umwurzeln():
    """Zufalls-Seeds Messen 40000 + 1000 * n_index + 100 * Form + Baum; Werte 1..20."""
    zeilen = []
    for ni, (n, baeume, wdh_naiv) in enumerate(((100, 5, 3), (300, 5, 3), (1000, 3, 2))):
        for ki, form in enumerate(FORMEN):
            tn, tr, quot, tm, laeufe, mip_zu_um = [], [], [], [], [], []
            for b in range(baeume):
                rng = SplitMix64(40000 + 1000 * ni + 100 * ki + b)
                par = B.erzeuge(form, n, rng)
                w = B.werte_ziehen(n, rng)
                cn, cu = [0], [0]
                naiv = M.mis_naiv_alle(par, w, cn)
                um = M.mis_umwurzeln(par, w, cu)
                pruefe(naiv == um, f"Umwurzeln != naiv n={n} {form} {b}")
                pruefe(max(um) == M.mis_wert(*M.mis_down(par, w)), "Maximum über alle Knoten != Optimum")
                pruefe((cn[0], cu[0]) == (n * n, 2 * n), "Besuche")
                t_n = sorted(zeitgemessen(lambda: M.mis_naiv_alle(par, w), wdh_naiv))[wdh_naiv // 2]
                t_r = sorted(zeitgemessen(lambda: M.mis_umwurzeln(par, w), 15))[7]
                erg = L.milp_mis_alle_wurzeln(par, w)
                pruefe(erg.bewiesen and erg.werte == um, f"MIP je Knoten != Umwurzeln n={n} {form} {b}")
                tn.append(t_n)
                tr.append(t_r)
                quot.append(t_n / t_r)
                tm.append(erg.sekunden)
                laeufe.append(erg.laeufe)
                mip_zu_um.append(erg.sekunden / t_r)
            zeilen.append({"n": n, "form": form, "baeume": baeume, "besuche_naiv": n * n, "besuche_um": 2 * n, "naiv_s": q3(tn), "um_s": q3(tr), "zeit_verh": q3(quot),
                           "mip_laeufe": laeufe, "mip_s": q3(tm), "mip_zu_um": q3(mip_zu_um)})
            print(f"umwurzeln n={n} {form}: Zeitverhältnis {q3(quot)}, Läufe {laeufe}", flush=True)
    return {"beschreibung": "Alle Wurzeln beim MIS (Werte 1..20): n-mal-DP, Umwurzeln, n Löserläufe (abgestimmt)", "zeilen": zeilen}


# ---------------------------------------------------------------- 2. Ein Optimum: DP gegen HiGHS
def abschnitt_mis_loeser():
    abstimm = []
    for ki, form in enumerate(FORMEN):
        res = {"an": [], "aus": [], "lp": []}
        for b in range(5):
            rng = SplitMix64(1000 + 100 * ki + b)
            par = B.erzeuge(form, 1000, rng)
            w = B.werte_ziehen(1000, rng)
            res["an"].append(L.milp_mis(par, w, presolve=True).sekunden)
            res["aus"].append(L.milp_mis(par, w, presolve=False).sekunden)
            res["lp"].append(L.milp_mis(par, w, ganzzahlig=False).sekunden)
        abstimm.append({"form": form, "an": q3(res["an"])[1], "aus": q3(res["aus"])[1], "lp": q3(res["lp"])[1]})
        print("abstimmung", abstimm[-1], flush=True)
    zeilen, grenze = [], []
    for ni, (n, baeume) in enumerate(((100, 5), (1000, 5), (10000, 5), (100000, 1))):
        for ki, form in enumerate(FORMEN):
            td, ta, tu, tl, rt = [], [], [], [], []
            for b in range(baeume):
                rng = SplitMix64(50000 + 1000 * ni + 100 * ki + b)
                par = B.erzeuge(form, n, rng)
                w = B.werte_ziehen(n, rng)
                wdh = 20 if n <= 1000 else (5 if n <= 10000 else 2)
                f0, f1 = M.mis_down(par, w)
                opt = M.mis_wert(f0, f1)
                d = sorted(zeitgemessen(lambda: M.mis_down(par, w), wdh))[wdh // 2]
                lauf = {"an": L.milp_mis(par, w, presolve=True, zeitgrenze=5.0), "aus": L.milp_mis(par, w, presolve=False, zeitgrenze=5.0),
                        "lp": L.milp_mis(par, w, ganzzahlig=False, zeitgrenze=5.0)}
                for name, r in lauf.items():
                    if r.status != 0:
                        grenze.append({"n": n, "form": form, "baum": b, "variante": name, "status": r.status, "sekunden": r.sekunden})
                    else:
                        pruefe(abs(r.wert - opt) < 1e-6, f"Wert n={n} {form} {b} {name}")
                td.append(d)
                ta.append(lauf["an"].sekunden)
                tu.append(lauf["aus"].sekunden)
                tl.append(lauf["lp"].sekunden)
                rt.append(min(ta[-1], tu[-1], tl[-1]) / d)
            zeilen.append({"n": n, "form": form, "baeume": baeume, "dp_s": q3(td), "an_s": q3(ta)[1], "aus_s": q3(tu)[1], "lp_s": q3(tl)[1], "loeser_zu_dp": q3(rt)})
            print(f"mis_loeser n={n} {form}: Löser÷DP {q3(rt)}", flush=True)
    # Beobachtung am Pfad: wo kippt Presolve an? (ein Baum je n, Wiederholungen 2, Zeitgrenze 10 s)
    pfad = []
    for n in (10000, 30000, 100000):
        par = B.pfad(n)
        w = B.werte_ziehen(n, SplitMix64(70000 + n))
        for name, kw in (("an", {"presolve": True}), ("aus", {"presolve": False}), ("lp", {"ganzzahlig": False})):
            for wdh in range(2):
                r = L.milp_mis(par, w, zeitgrenze=10.0, **kw)
                pfad.append({"n": n, "variante": name, "lauf": wdh, "sekunden": r.sekunden, "status": r.status})
                print("pfad", pfad[-1], flush=True)
    return {"beschreibung": "Ein Optimum der unabhängigen Menge: Baum-DP (Python) gegen HiGHS (scipy.optimize.milp), Zeitgrenze 5 s je Aufruf", "abstimmung": abstimm, "zeilen": zeilen,
            "zeitgrenze_erreicht": grenze, "pfad_presolve": pfad}


# ---------------------------------------------------------------- 3. Rucksack mit Konfliktbaum
RUCKSACK_ZELLEN = [("A", 100, c) for c in (30, 100, 300, 1000)] + [("A", 400, c) for c in (30, 300)] + [("B", 100, 300), ("B", 400, 300)]
RUCKSACK_FORMEN = ("pfad", "gleichverteilt", "sternnah", "breit")


def rucksack_instanz(familie, n, form, b, zelle):
    rng = SplitMix64(61000 + 1000 * zelle + 100 * RUCKSACK_FORMEN.index(form) + b)
    par = B.erzeuge(form, n, rng)
    if familie == "A":
        val = [1 + rng.below(20) for _ in range(n)]
        size = [1 + rng.below(5) for _ in range(n)]
    else:  # stark korreliert: Wert = Größe + 10, Größen 10..50
        size = [10 + rng.below(41) for _ in range(n)]
        val = [s + 10 for s in size]
    return par, val, size


def abschnitt_rucksack():
    zeilen = []
    for zi, (fam, n, kap) in enumerate(RUCKSACK_ZELLEN):
        for form in RUCKSACK_FORMEN:
            td, ta, tu, knoten, quot = [], [], [], [], []
            falt = None
            for b in range(3):
                par, val, size = rucksack_instanz(fam, n, form, b, zi)
                cnt = [0]
                opt = None
                zeiten = []
                for _ in range(2):
                    cnt = [0]
                    t = time.perf_counter()
                    opt = R.rucksack_wert(par, val, size, kap, cnt)
                    zeiten.append(time.perf_counter() - t)
                falt = cnt[0]
                ra = L.milp_rucksack(par, val, size, kap, presolve=True, zeitgrenze=10.0)
                ru = L.milp_rucksack(par, val, size, kap, presolve=False, zeitgrenze=10.0)
                for r in (ra, ru):
                    pruefe(r.status == 0 and abs(r.wert - opt) < 1e-6, f"Rucksack {fam} n={n} C={kap} {form} {b}: DP {opt} Löser {r}")
                td.append(min(zeiten))
                ta.append(ra.sekunden)
                tu.append(ru.sekunden)
                knoten.append(ra.knoten)
                quot.append(min(ra.sekunden, ru.sekunden) / min(zeiten))
            zeilen.append({"familie": fam, "n": n, "kap": kap, "form": form, "baeume": 3, "faltungen": falt, "dp_s": q3(td), "an_s": q3(ta)[1], "aus_s": q3(tu)[1],
                           "knoten_max": max(knoten), "loeser_zu_dp": q3(quot)})
            print(f"rucksack {fam} n={n} C={kap} {form}: Löser÷DP {q3(quot)}", flush=True)
    return {"beschreibung": "Rucksack mit Konfliktbaum: Python-DP mit (max,+)-Faltungen (Minimum von 2 Läufen) gegen HiGHS (Presolve an/aus), Zeitgrenze 10 s", "zeilen": zeilen}


# ---------------------------------------------------------------- 4. Zählungen: wann geht Subtraktion, wann braucht es den Ausschluss?
ZAEHL_FORMEN = ("gleichverteilt", "rekursiv", "pfad", "stern", "sternnah")


def zaehlbaeume(anzahl, n_min, n_max, seed):
    rng = SplitMix64(seed)
    baeume = []
    spanne = n_max - n_min + 1
    for t in range(anzahl):
        n = n_min + t % spanne
        baeume.append((ZAEHL_FORMEN[t % len(ZAEHL_FORMEN)], B.erzeuge(ZAEHL_FORMEN[t % len(ZAEHL_FORMEN)], n, rng)))
    return baeume, rng


def mis_aufzaehlen(par, w):
    n = len(par)
    ed = B.kanten(par)
    best = [None] * n
    for mask in range(1 << n):
        if any((mask >> a) & 1 and (mask >> b) & 1 for a, b in ed):
            continue
        v = sum(w[i] for i in range(n) if (mask >> i) & 1)
        for i in range(n):
            if (mask >> i) & 1 and (best[i] is None or v > best[i]):
                best[i] = v
    return best


def anzahl_mengen_mit(par, v):
    n = len(par)
    ed = B.kanten(par)
    z = 0
    for mask in range(1 << n):
        if (mask >> v) & 1 and not any((mask >> a) & 1 and (mask >> b) & 1 for a, b in ed):
            z += 1
    return z


def abschnitt_zaehlungen():
    """Je Aufgabe und Verfahren: in wie vielen von m Bäumen stimmt das Ergebnis mit der Aufzählung (Wahrheit) überein?"""
    zeilen = []
    # (a) MIS: Umwurzeln mit Subtraktion, 400 Bäume n = 2..12, Werte 1..9
    baeume, rng = zaehlbaeume(400, 2, 12, 31)
    ok_sub = ok_naiv = 0
    for _, par in baeume:
        w = [1 + rng.below(9) for _ in par]
        wahr = mis_aufzaehlen(par, w)
        ok_sub += M.mis_umwurzeln(par, w) == wahr
        ok_naiv += M.mis_naiv_alle(par, w) == wahr
    zeilen.append({"aufgabe": "mis", "verfahren": "Subtraktion", "richtig": ok_sub, "von": 400, "n_bereich": [2, 12]})
    zeilen.append({"aufgabe": "mis", "verfahren": "n-mal-DP", "richtig": ok_naiv, "von": 400, "n_bereich": [2, 12]})
    # (b) Exzentrizität (Maximum über Kinder): mit und ohne Ausschluss, 200 Bäume n = 3..12
    baeume, _ = zaehlbaeume(200, 3, 12, 77)
    mit = ohne = 0
    for _, par in baeume:
        wahr = EX.exzentrizitaet_wahrheit(par)
        mit += EX.exzentrizitaet_umwurzeln(par) == wahr
        ohne += EX.exzentrizitaet_umwurzeln(par, kind_nicht_ausschliessen=True) == wahr
    zeilen.append({"aufgabe": "exzentrizitaet", "verfahren": "mit Ausschluss des Kindes", "richtig": mit, "von": 200, "n_bereich": [3, 12]})
    zeilen.append({"aufgabe": "exzentrizitaet", "verfahren": "ohne Ausschluss des Kindes", "richtig": ohne, "von": 200, "n_bereich": [3, 12]})
    # (c) Zählen mit einem erzwungenen Blatt: Division, Ausschluss (Präfix/Suffix); Wahrheit: Zahl der Mengen mit v bei erzwungenem Blatt
    baeume, _ = zaehlbaeume(150, 3, 11, 808)
    div_ok = div_bricht = pre_ok = 0
    for _, par in baeume:
        blatt = max(i for i in range(len(par)) if i not in set(par[1:]))  # letztes Blatt (Knoten ohne Kinder)
        n = len(par)
        wahr = [anzahl_mengen_mit_erzwungen(par, v, blatt) for v in range(n)]
        pre_ok += S.alle_wurzeln(par, [1] * n, S.SEMIRINGE["zaehlen"], erzwungen={blatt}) == wahr
        try:
            div_ok += S.alle_wurzeln_division(par, erzwungen={blatt}) == wahr
        except ZeroDivisionError:
            div_bricht += 1
    zeilen.append({"aufgabe": "zaehlen_erzwungen", "verfahren": "Division", "richtig": div_ok, "bricht": div_bricht, "von": 150, "n_bereich": [3, 11]})
    zeilen.append({"aufgabe": "zaehlen_erzwungen", "verfahren": "Präfix/Suffix", "richtig": pre_ok, "von": 150, "n_bereich": [3, 11]})
    # (d) Rucksack: Präfix/Suffix gegen Aufzählung, 120 Bäume n = 2..9 (Subtraktion gibt es für (max,+)-Faltungen nicht)
    baeume, rng = zaehlbaeume(120, 2, 9, 123)
    rk_ok = 0
    for _, par in baeume:
        n = len(par)
        val = [1 + rng.below(20) for _ in par]
        size = [1 + rng.below(5) for _ in par]
        kap = 4 + rng.below(10)
        rk_ok += R.rucksack_umwurzeln(par, val, size, kap) == rucksack_aufzaehlen(par, val, size, kap)
    zeilen.append({"aufgabe": "rucksack", "verfahren": "Präfix/Suffix-Faltungen", "richtig": rk_ok, "von": 120, "n_bereich": [2, 9]})
    return {"beschreibung": "Zählungen gegen Aufzählung: richtig in k von m Bäumen", "zeilen": zeilen}


def anzahl_mengen_mit_erzwungen(par, v, blatt):
    n = len(par)
    ed = B.kanten(par)
    z = 0
    for mask in range(1 << n):
        if (mask >> v) & 1 and (mask >> blatt) & 1 and not any((mask >> a) & 1 and (mask >> b) & 1 for a, b in ed):
            z += 1
    return z


def rucksack_aufzaehlen(par, val, size, kap):
    n = len(par)
    ed = B.kanten(par)
    best = [None] * n
    for mask in range(1 << n):
        if any((mask >> a) & 1 and (mask >> b) & 1 for a, b in ed):
            continue
        if sum(size[i] for i in range(n) if (mask >> i) & 1) > kap:
            continue
        v = sum(val[i] for i in range(n) if (mask >> i) & 1)
        for i in range(n):
            if (mask >> i) & 1 and (best[i] is None or v > best[i]):
                best[i] = v
    return best


# ---------------------------------------------------------------- 5. Belief Propagation
BP_ZELLEN = [("Baum", "ferromagnetisch", 0.8, 0.0), ("Baum", "ferromagnetisch", 1.5, 0.0), ("Baum", "Spinglas", 1.2, 0.0),
             ("Kreis", "ferromagnetisch", 0.35, 0.0), ("Kreis", "ferromagnetisch", 1.2, 0.0),
             ("Baum + 1 Kante", "ferromagnetisch", 0.8, 0.0), ("Baum + 4 Kanten", "ferromagnetisch", 0.8, 0.0),
             ("Baum + 4 Kanten", "Spinglas", 1.2, 0.0), ("Baum + 4 Kanten", "Spinglas", 1.2, 0.5),
             ("K8", "ferromagnetisch", 0.1, 0.0), ("K8", "ferromagnetisch", 0.2, 0.0), ("K8", "ferromagnetisch", 0.2, 0.5),
             ("K8", "Spinglas", 0.5, 0.0), ("K8", "Spinglas", 0.5, 0.5)]
BP_INSTANZEN = 200


def bp_zelle_tabelle(ci, zelle, anzahl=BP_INSTANZEN):
    art, kopplung, jabs, daempfung = zelle
    z = BP.bp_zelle(art, kopplung, jabs, daempfung, anzahl, 90000 + 1000 * ci)
    return {"graph": art, "kopplung": kopplung, "j": jabs, "daempfung": daempfung, **z}


def abschnitt_bp():
    zeilen = []
    for ci, zelle in enumerate(BP_ZELLEN):
        t = time.time()
        zeilen.append(bp_zelle_tabelle(ci, zelle))
        print("bp", zeilen[-1], f"{time.time() - t:.1f} s", flush=True)
    return {"beschreibung": f"Loopy BP im Ising-Modell, n = 8, {BP_INSTANZEN} Instanzen je Zelle, Fehler = größter Betrag über die Knoten, Mittel/Maximum über die konvergierten Läufe; "
                            f"Abbruch bei größter Änderung < {BP.TOLERANZ:g}, höchstens {BP.MAX_DURCHLAEUFE} Durchläufe, parallele Aktualisierung", "zeilen": zeilen}


ABSCHNITTE = {"umwurzeln": abschnitt_umwurzeln, "mis_loeser": abschnitt_mis_loeser, "rucksack": abschnitt_rucksack, "zaehlungen": abschnitt_zaehlungen, "bp": abschnitt_bp}
DETERMINISTISCH = ("zaehlungen", "bp")  # werden von --check neu gerechnet; die Zeitabschnitte nur auf Besuchszahlen und Aufbau geprüft


def check(namen):
    daten = lade()
    fehler = 0
    for name in namen:
        if name not in daten:
            print(f"FEHLT: {name}")
            fehler += 1
            continue
        if name == "zaehlungen":
            neu = abschnitt_zaehlungen()
            if neu != daten[name]:
                print("ABWEICHUNG zaehlungen")
                fehler += 1
        elif name == "bp":
            for ci, zelle in enumerate(BP_ZELLEN):
                neu = bp_zelle_tabelle(ci, zelle)
                alt = daten["bp"]["zeilen"][ci]
                gleich = all(neu[k] == alt[k] for k in ("graph", "kopplung", "j", "daempfung", "anzahl", "konvergiert", "nicht_konvergiert"))
                gleich = gleich and all((neu[k] is None and alt[k] is None) or abs(neu[k] - alt[k]) < 1e-9 for k in ("mittel", "maximum"))
                if not gleich:
                    print(f"ABWEICHUNG bp Zelle {ci}: {neu} gegen {alt}")
                    fehler += 1
        elif name == "umwurzeln":
            for z in daten[name]["zeilen"]:
                if (z["besuche_naiv"], z["besuche_um"]) != (z["n"] ** 2, 2 * z["n"]):
                    print("ABWEICHUNG Besuche", z)
                    fehler += 1
        print(f"geprüft: {name}", flush=True)
    print(f"GESAMT: {len(namen)} Abschnitte geprüft, {fehler} Abweichungen")
    return fehler


def main(argv):
    namen = list(ABSCHNITTE)
    if "--only" in argv:
        namen = [argv[argv.index("--only") + 1]]
    if "--check" in argv:
        return 1 if check(namen) else 0
    daten = lade()
    for name in namen:
        t = time.time()
        daten[name] = ABSCHNITTE[name]()
        daten.setdefault("meta", {})["numpy"] = np.__version__
        speichere(daten)
        print(f"== {name} fertig in {time.time() - t:.1f} s", flush=True)
    print(f"Gesamtlaufzeit {time.time() - T0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
