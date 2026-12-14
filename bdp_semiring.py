"""Ein Rechner für mehrere Semiringe: dieselbe Baum-Rekursion zählt, optimiert und zählt die Optima mit.

Rekursion (für die unabhängige Menge): f0[u] = ⊗ über Kinder c von (f0[c] ⊕ f1[c]), f1[u] = phi(w[u]) ⊗ ⊗ über Kinder von f0[c].
  zaehlen: (+, ×), Einbettung phi(w) = 1                 -> Zahl der unabhängigen Mengen
  maximum: (max, +), Einbettung phi(w) = w                -> Wert der besten Menge
  paar:    (Wert, Anzahl): ⊕ nimmt den größeren Wert und addiert die Anzahlen bei Gleichstand, ⊗ addiert Werte und multipliziert Anzahlen
           -> bester Wert und Zahl der Mengen mit diesem Wert.
`alle_wurzeln` rechnet den Wert „v ist gewählt“ je Knoten mit **Präfix- und Suffixprodukten** über die Geschwister (Ausschluss des Kindes): das geht in jedem Semiring, auch ohne Umkehrung.
`alle_wurzeln_division` teilt stattdessen den Gesamtbeitrag durch den Beitrag des Kindes: das geht nur im (+, ×)-Semiring und nur, solange nicht durch 0 geteilt wird."""

from __future__ import annotations

from typing import NamedTuple

import bdp_baeume as B

NEG_UNENDLICH = float("-inf")


class Semiring(NamedTuple):
    name: str
    plus: object
    mal: object
    null: object
    eins: object
    phi: object  # Wert eines gewählten Knotens aus seinem Knotenwert


def _paar_plus(a, b):
    if a[0] > b[0]:
        return a
    if b[0] > a[0]:
        return b
    return (a[0], a[1] + b[1])


SEMIRINGE = {
    "zaehlen": Semiring("Zählen (+, ×)", lambda a, b: a + b, lambda a, b: a * b, 0, 1, lambda w: 1),
    "maximum": Semiring("Maximum (max, +)", max, lambda a, b: a + b, NEG_UNENDLICH, 0, lambda w: w),
    "paar": Semiring("Optima mitzählen (Wert, Anzahl)", _paar_plus, lambda a, b: (a[0] + b[0], a[1] * b[1]), (NEG_UNENDLICH, 0), (0, 1), lambda w: (w, 1)),
}


def abwaerts(par, w, sr: Semiring, erzwungen=frozenset()):
    """(f0, f1) je Knoten. `erzwungen`: Knoten, die gewählt sein müssen (f0 = null, Beobachtung); sie machen die Division unmöglich."""
    n = len(par)
    f0: list = [sr.eins] * n
    f1 = [sr.phi(w[u]) for u in range(n)]
    for u in range(n - 1, 0, -1):
        if u in erzwungen:
            f0[u] = sr.null
        p = par[u]
        f0[p] = sr.mal(f0[p], sr.plus(f0[u], f1[u]))
        f1[p] = sr.mal(f1[p], f0[u])
    if 0 in erzwungen:
        f0[0] = sr.null
    return f0, f1


def wurzelwert(f0, f1, sr: Semiring):
    return sr.plus(f0[0], f1[0])


def alle_wurzeln(par, w, sr: Semiring, erzwungen=frozenset()):
    """Wert je Knoten v unter der Bedingung „v gewählt“, mit Präfix- und Suffixprodukten über die Geschwister (Ausschluss des Kindes)."""
    n = len(par)
    ch = B.kinder(par)
    f0, f1 = abwaerts(par, w, sr, erzwungen)
    a0: list = [sr.eins] * n  # Beitrag außerhalb des Teilbaums von v, wenn der Elternknoten von v ungewählt ist
    a1: list = [sr.eins] * n  # dasselbe, wenn der Elternknoten gewählt ist
    for p in range(n):
        kids = ch[p]
        if not kids:
            continue
        k = len(kids)
        hoch_gewaehlt = a0[p] if p > 0 else sr.eins  # ist p gewählt, muss sein Elternknoten ungewählt sein
        hoch_beliebig = sr.plus(a0[p], a1[p]) if p > 0 else sr.eins
        pre0 = [sr.eins]
        preb = [sr.eins]
        for c in kids:
            pre0.append(sr.mal(pre0[-1], f0[c]))
            preb.append(sr.mal(preb[-1], sr.plus(f0[c], f1[c])))
        suf0 = [sr.eins] * (k + 1)
        sufb = [sr.eins] * (k + 1)
        for i in range(k - 1, -1, -1):
            c = kids[i]
            suf0[i] = sr.mal(f0[c], suf0[i + 1])
            sufb[i] = sr.mal(sr.plus(f0[c], f1[c]), sufb[i + 1])
        phi_p = sr.phi(w[p])
        for i, v in enumerate(kids):
            ohne0 = sr.mal(pre0[i], suf0[i + 1])
            ohneb = sr.mal(preb[i], sufb[i + 1])
            a1[v] = sr.mal(sr.mal(phi_p, ohne0), hoch_gewaehlt)
            a0[v] = sr.mal(ohneb, hoch_beliebig) if p not in erzwungen else sr.null
    return [sr.mal(f1[v], a0[v]) if v else f1[0] for v in range(n)]


def alle_wurzeln_division(par, erzwungen=frozenset(), w=None):
    """Zählen mit Division statt Ausschluss: Gesamtbeitrag der Geschwister durch den Beitrag des Kindes. Wirft ZeroDivisionError bei Beitrag 0."""
    sr = SEMIRINGE["zaehlen"]
    n = len(par)
    w = w if w is not None else [1] * n
    ch = B.kinder(par)
    f0, f1 = abwaerts(par, w, sr, erzwungen)
    a0 = [1] * n
    a1 = [1] * n
    for p in range(n):
        kids = ch[p]
        if not kids:
            continue
        hoch_gewaehlt = a0[p] if p > 0 else 1
        hoch_beliebig = (a0[p] + a1[p]) if p > 0 else 1
        tot0 = 1
        totb = 1
        for c in kids:
            tot0 *= f0[c]
            totb *= f0[c] + f1[c]
        for v in kids:
            ohne0 = tot0 // f0[v]  # ZeroDivisionError, wenn f0[v] = 0
            ohneb = totb // (f0[v] + f1[v])
            a1[v] = ohne0 * hoch_gewaehlt
            a0[v] = ohneb * hoch_beliebig if p not in erzwungen else 0
    return [f1[v] * a0[v] if v else f1[0] for v in range(n)]
