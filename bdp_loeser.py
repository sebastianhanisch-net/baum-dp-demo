"""Gegner der Baum-DP: HiGHS über `scipy.optimize.milp` (Kantenform, `mip_rel_gap = 0`; scipy hat keinen Schalter für die Thread-Zahl).

Aufgaben: unabhängige Menge (Kantenform x_u + x_v <= 1, beim Baum bipartit, die LP-Relaxierung ist ganzzahlig), „alle Wurzeln“ mit n Läufen (abgestimmt: Läufe nur für Knoten
außerhalb der gefundenen optimalen Menge) und Rucksack mit Konfliktbaum. Jede Funktion gibt den Beweisstatus mit zurück: nur `status == 0` heißt bewiesen optimal, `status == 1`
heißt Zeitgrenze (mit Lösung: „beste gefundene“, ohne Lösung: „offen“, nie „unzulässig“). Zeiten sind die Wanduhr des Löseraufrufs (Python gegen C++: die Sprache steckt in jeder Zahl)."""

from __future__ import annotations

import time
from typing import NamedTuple


class LoeserErgebnis(NamedTuple):
    wert: float | None  # bester gefundener Wert (None: keine Lösung)
    sekunden: float
    status: int  # 0 optimal bewiesen, 1 Zeitgrenze, 2 unzulässig, 3 unbeschränkt, 4 sonstiges
    knoten: int  # Knoten des Branch-and-Bound-Baums (0, wenn nicht gemeldet)


def _kantenmatrix(par):
    import numpy as np
    from scipy.sparse import coo_matrix

    n = len(par)
    zeilen = np.repeat(np.arange(n - 1), 2)
    spalten = np.empty(2 * (n - 1), dtype=np.int64)
    spalten[0::2] = np.arange(1, n)
    spalten[1::2] = np.asarray(par[1:], dtype=np.int64)
    return coo_matrix((np.ones(2 * (n - 1)), (zeilen, spalten)), shape=(n - 1, n)).tocsr()


def _loesen(c, constraints, integral, lb, presolve, zeitgrenze):
    import numpy as np
    from scipy.optimize import Bounds, milp

    n = len(c)
    t = time.perf_counter()
    res = milp(c=c, constraints=constraints, integrality=np.ones(n) if integral else np.zeros(n), bounds=Bounds(lb, 1),
               options={"mip_rel_gap": 0.0, "presolve": presolve, "time_limit": zeitgrenze, "disp": False})
    dt = time.perf_counter() - t
    return res, dt


def milp_mis(par, w, presolve=True, ganzzahlig=True, zeitgrenze=60.0) -> LoeserErgebnis:
    """Größte gewichtete unabhängige Menge in der Kantenform. `ganzzahlig=False`: nur die LP-Relaxierung."""
    import numpy as np
    from scipy.optimize import LinearConstraint

    n = len(par)
    if n == 1:
        return LoeserErgebnis(float(w[0]), 0.0, 0, 0)
    cons = [LinearConstraint(_kantenmatrix(par), -np.inf, 1.0)]
    res, dt = _loesen(-np.asarray(w, dtype=float), cons, ganzzahlig, np.zeros(n), presolve, zeitgrenze)
    wert = None if res.x is None else float(-res.fun)
    return LoeserErgebnis(wert, dt, int(res.status), int(getattr(res, "mip_node_count", 0) or 0))


class AlleWurzelnErgebnis(NamedTuple):
    werte: list  # Wert je Knoten unter „v gewählt“ (None: Lauf ohne bewiesene Lösung)
    sekunden: float  # Summe der Löseraufrufe
    laeufe: int
    bewiesen: bool  # alle Läufe mit status == 0


def milp_mis_alle_wurzeln(par, w, presolve=True, zeitgrenze=60.0) -> AlleWurzelnErgebnis:
    """Alle Wurzeln mit dem Löser, abgestimmt: ein Lauf für das Optimum, dann nur für Knoten außerhalb der gefundenen optimalen Menge ein Lauf mit x_v = 1.

    Knoten der gefundenen optimalen Menge haben den Wert des Optimums; dort spart man den Lauf. Die Zahl der Läufe ist n - |S*| + 1."""
    import numpy as np
    from scipy.optimize import LinearConstraint

    n = len(par)
    if n == 1:
        return AlleWurzelnErgebnis([int(w[0])], 0.0, 0, True)
    cons = [LinearConstraint(_kantenmatrix(par), -np.inf, 1.0)]
    c = -np.asarray(w, dtype=float)
    gesamt = 0.0
    laeufe = 0
    bewiesen = True

    def lauf(lb):
        nonlocal gesamt, laeufe, bewiesen
        res, dt = _loesen(c, cons, True, lb, presolve, zeitgrenze)
        gesamt += dt
        laeufe += 1
        bewiesen = bewiesen and res.status == 0 and res.x is not None
        return res

    basis = lauf(np.zeros(n))
    if basis.x is None:
        return AlleWurzelnErgebnis([None] * n, gesamt, laeufe, False)
    opt = int(round(-basis.fun))
    werte: list = [opt if basis.x[v] > 0.5 else None for v in range(n)]
    for v in range(n):
        if werte[v] is None:
            lb = np.zeros(n)
            lb[v] = 1.0
            r = lauf(lb)
            werte[v] = None if r.x is None else int(round(-r.fun))
    return AlleWurzelnErgebnis(werte, gesamt, laeufe, bewiesen)


def milp_rucksack(par, val, size, kap, presolve=True, zeitgrenze=20.0) -> LoeserErgebnis:
    """Rucksack mit Konfliktbaum: max sum val x, x_u + x_v <= 1 je Kante, sum size x <= kap, x binär."""
    import numpy as np
    from scipy.optimize import LinearConstraint
    from scipy.sparse import csr_matrix

    n = len(par)
    cons = [LinearConstraint(csr_matrix(np.asarray(size, dtype=float).reshape(1, n)), -np.inf, float(kap))]
    if n > 1:
        cons.append(LinearConstraint(_kantenmatrix(par), -np.inf, 1.0))
    res, dt = _loesen(-np.asarray(val, dtype=float), cons, True, np.zeros(n), presolve, zeitgrenze)
    wert = None if res.x is None else float(-res.fun)
    return LoeserErgebnis(wert, dt, int(res.status), int(getattr(res, "mip_node_count", 0) or 0))


def statustext(status: int, hat_loesung: bool) -> str:
    """Wortlaut für den Beweisstatus (DEMO-PLAYBOOK §1d): „bewiesen“ nur bei status 0."""
    if status == 0:
        return "bewiesen optimal"
    if status == 1:
        return "Zeitgrenze erreicht: beste gefundene Lösung, nicht bewiesen" if hat_loesung else "Zeitgrenze erreicht: keine Lösung gefunden, Lösbarkeit offen"
    if status == 2:
        return "unzulässig"
    return f"Status {status}"
