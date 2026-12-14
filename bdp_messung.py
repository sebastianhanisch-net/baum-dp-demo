"""Live-Messungen der Experimente (auf Knopfdruck): Wanduhr in Sekunden als Verteilung (Minimum, Median, Maximum), Zähleinheiten getrennt.

Jede Funktion rechnet beide Seiten auf denselben Daten und prüft, dass sie dasselbe Ergebnis geben (sonst AssertionError, nie eine stille Zahl). Zeiten gelten für den Rechner,
auf dem die App läuft; die Cloud hat einen Kern und ist etwa dreimal langsamer (nicht gemessen)."""

from __future__ import annotations

import time

import bdp_bp as BP
import bdp_constants as C
import bdp_loeser as L
import bdp_mis as M
import bdp_rucksack as R
from bdp_rng import SplitMix64


def _zeiten(fn, wiederholungen: int) -> list[float]:
    out = []
    for _ in range(wiederholungen):
        t = time.perf_counter()
        fn()
        out.append(time.perf_counter() - t)
    return out


def verteilung(xs) -> list[float]:
    """[Minimum, Median, Maximum]."""
    xs = sorted(xs)
    return [xs[0], xs[len(xs) // 2], xs[-1]]


def zeit_umwurzeln(par, w) -> dict:
    """Experiment 1: n-mal-DP gegen Umwurzeln (alle Wurzeln beim MIS). Besuche im Code gezählt; Wanduhr 5 Läufe (n <= 300) bzw. 3 Läufe."""
    n = len(par)
    cn, cu = [0], [0]
    naiv = M.mis_naiv_alle(par, w, cn)
    um = M.mis_umwurzeln(par, w, cu)
    assert naiv == um, "Umwurzeln und n-mal-DP geben verschiedene Werte"
    wdh = C.WDH_ZEIT if n <= C.ZEIT_N_GROSS else C.WDH_ZEIT_GROSS
    t_naiv = _zeiten(lambda: M.mis_naiv_alle(par, w), wdh)
    t_um = _zeiten(lambda: M.mis_umwurzeln(par, w), 15)
    return {"n": n, "besuche_naiv": cn[0], "besuche_um": cu[0], "naiv_s": verteilung(t_naiv), "um_s": verteilung(t_um), "wdh": wdh}


def zeit_loeser(par, w, zeitgrenze: float = C.LOESER_ZEITGRENZE) -> dict:
    """Experiment 3: ein Optimum, Baum-DP gegen HiGHS (Presolve an, Presolve aus, nur LP-Relaxierung)."""
    n = len(par)
    wdh = 20 if n <= 1000 else 5
    f0, f1 = M.mis_down(par, w)
    opt = M.mis_wert(f0, f1)
    t_dp = sorted(_zeiten(lambda: M.mis_down(par, w), wdh))[wdh // 2]
    lauf = {"an": L.milp_mis(par, w, presolve=True, zeitgrenze=zeitgrenze), "aus": L.milp_mis(par, w, presolve=False, zeitgrenze=zeitgrenze),
            "lp": L.milp_mis(par, w, ganzzahlig=False, zeitgrenze=zeitgrenze)}
    for name, r in lauf.items():
        if r.status == 0:
            assert abs(r.wert - opt) < 1e-6, f"Löser {name}: {r.wert} gegen DP {opt}"
    return {"n": n, "opt": opt, "dp_s": t_dp, "an_s": lauf["an"].sekunden, "aus_s": lauf["aus"].sekunden, "lp_s": lauf["lp"].sekunden,
            "status": {k: v.status for k, v in lauf.items()}, "zeitgrenze": zeitgrenze}


def zeit_alle_wurzeln(par, w, zeitgrenze: float = C.ALLE_WURZELN_ZEITGRENZE) -> dict:
    """Experiment 4: alle Wurzeln mit Umwurzeln, n-mal-DP und n Löserläufen (abgestimmt: Läufe nur außerhalb der gefundenen optimalen Menge)."""
    n = len(par)
    um = M.mis_umwurzeln(par, w)
    t_um = sorted(_zeiten(lambda: M.mis_umwurzeln(par, w), 15))[7]
    t_naiv = sorted(_zeiten(lambda: M.mis_naiv_alle(par, w), 3))[1]
    erg = L.milp_mis_alle_wurzeln(par, w, zeitgrenze=zeitgrenze)
    if erg.bewiesen:
        assert erg.werte == um, "Löserläufe und Umwurzeln geben verschiedene Werte"
    return {"n": n, "um_s": t_um, "naiv_s": t_naiv, "loeser_s": erg.sekunden, "laeufe": erg.laeufe, "bewiesen": erg.bewiesen}


def zeit_rucksack(par, val, size, kap, zeitgrenze: float = 10.0) -> dict:
    """Experiment 5: Rucksack mit Konfliktbaum, Python-DP mit (max,+)-Faltungen (Minimum von 2 Läufen) gegen HiGHS (Presolve an, aus)."""
    cnt = [0]
    zeiten = []
    opt = None
    for _ in range(2):
        cnt = [0]
        t = time.perf_counter()
        opt = R.rucksack_wert(par, val, size, kap, cnt)
        zeiten.append(time.perf_counter() - t)
    an = L.milp_rucksack(par, val, size, kap, presolve=True, zeitgrenze=zeitgrenze)
    aus = L.milp_rucksack(par, val, size, kap, presolve=False, zeitgrenze=zeitgrenze)
    for r in (an, aus):
        if r.status == 0:
            assert abs(r.wert - opt) < 1e-6, f"Löser {r.wert} gegen DP {opt}"
    return {"n": len(par), "kap": kap, "opt": opt, "faltungen": cnt[0], "dp_s": min(zeiten), "an_s": an.sekunden, "aus_s": aus.sekunden,
            "knoten": max(an.knoten, aus.knoten), "status": {"an": an.status, "aus": aus.status}}


def bp_live(graph: str, kopplung: str, jabs: float, daempfung: float, seed: int, anzahl: int = C.BP_LIVE_INSTANZEN) -> dict:
    """Experiment 6: `anzahl` Zufallsinstanzen (Zufalls-Seed seed * 1000 + i), dazu die Fehler je Knoten der ersten Instanz."""
    zelle = BP.bp_zelle(graph, kopplung, jabs, daempfung, anzahl, seed * C.BP_SEED_FAKTOR)
    erste = BP.bp_instanz(graph, kopplung, jabs, daempfung, SplitMix64(seed * C.BP_SEED_FAKTOR))
    zelle["erste_fehler"] = [abs(a - b) for a, b in zip(erste.bp.p_plus, erste.exakt)]
    zelle["erste_konvergiert"] = erste.bp.konvergiert
    zelle["graph"], zelle["kopplung"], zelle["j"], zelle["daempfung"] = graph, kopplung, jabs, daempfung
    return zelle
