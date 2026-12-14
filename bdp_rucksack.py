"""Rucksack mit Konfliktbaum: Wert val, Größe size, Kapazität C; keine Kante des Baums darf beidseitig gewählt sein.

Felder „höchstens c“ der Länge C + 1 (Index c = verfügbare Kapazität). Kinder werden per (max,+)-Faltung verknüpft: die Faltung ist nicht umkehrbar, darum braucht das
Umwurzeln Präfix- und Suffixfaltungen (Ausschluss des Kindes). Zähleinheit **Faltungen** (`cnt[0]`, im Code gezählt). Ungültig (Knoten passt nicht in C) heißt Wert unter NEG."""

from __future__ import annotations

import numpy as np

import bdp_baeume as B

NEG = -1.0e9
NEG_HALB = NEG / 2


def faltung(a, b, kap, cnt=None):
    """(max,+)-Faltung zweier „höchstens c“-Felder der Länge kap + 1: out[c] = max über i <= c von a[i] + b[c - i]. Arbeit je Aufruf etwa kap^2."""
    if cnt is not None:
        cnt[0] += 1
    out = np.full(kap + 1, NEG)
    for i in range(kap + 1):
        if a[i] > NEG_HALB:
            np.maximum(out[i:], a[i] + b[: kap + 1 - i], out=out[i:])
    return out


def _knoten_feld(val, size, u, kap):
    a = np.full(kap + 1, NEG)
    if size[u] <= kap:
        a[size[u]:] = val[u]
    return a


def rucksack_abwaerts(par, val, size, kap, cnt=None):
    """(f0, f1, best) je Knoten als Felder; f0 ohne den Knoten, f1 mit ihm, best = Maximum beider. Ein Durchlauf, zwei Faltungen je Kante."""
    n = len(par)
    ch = B.kinder(par)
    eins = np.zeros(kap + 1)
    f0: list = [None] * n
    f1: list = [None] * n
    best: list = [None] * n
    for u in range(n - 1, -1, -1):
        acc0, acc1 = eins, _knoten_feld(val, size, u, kap)
        for c in ch[u]:
            acc0 = faltung(acc0, best[c], kap, cnt)
            acc1 = faltung(acc1, f0[c], kap, cnt)
        f0[u], f1[u], best[u] = acc0, acc1, np.maximum(acc0, acc1)
    return f0, f1, best


def rucksack_wert(par, val, size, kap, cnt=None):
    """Optimum an der Wurzel (Gesamtgröße höchstens kap)."""
    f0, f1, _ = rucksack_abwaerts(par, val, size, kap, cnt)
    return float(max(f0[0][kap], f1[0][kap]))


def rucksack_umwurzeln(par, val, size, kap, cnt=None):
    """Bester Wert je Knoten v unter der Bedingung „v gewählt“ (None, wenn v nicht in die Kapazität passt), mit Präfix- und Suffixfaltungen."""
    n = len(par)
    ch = B.kinder(par)
    eins = np.zeros(kap + 1)
    f0, f1, best = rucksack_abwaerts(par, val, size, kap, cnt)
    a0: list = [eins] * n
    a1: list = [eins] * n
    for p in range(n):
        kids = ch[p]
        if not kids:
            continue
        k = len(kids)
        hoch_gewaehlt = a0[p] if p > 0 else eins
        hoch_beliebig = np.maximum(a0[p], a1[p]) if p > 0 else eins
        pre0, preb = [eins], [eins]
        for c in kids:
            pre0.append(faltung(pre0[-1], f0[c], kap, cnt))
            preb.append(faltung(preb[-1], best[c], kap, cnt))
        suf0, sufb = [eins] * (k + 1), [eins] * (k + 1)
        for i in range(k - 1, -1, -1):
            suf0[i] = faltung(f0[kids[i]], suf0[i + 1], kap, cnt)
            sufb[i] = faltung(best[kids[i]], sufb[i + 1], kap, cnt)
        feld_p = _knoten_feld(val, size, p, kap)
        for i, v in enumerate(kids):
            ohne0 = faltung(pre0[i], suf0[i + 1], kap, cnt)
            ohneb = faltung(preb[i], sufb[i + 1], kap, cnt)
            a1[v] = faltung(faltung(feld_p, ohne0, kap, cnt), hoch_gewaehlt, kap, cnt)
            a0[v] = faltung(ohneb, hoch_beliebig, kap, cnt)
    out = []
    for v in range(n):
        wert = float(f1[0][kap]) if v == 0 else float(faltung(f1[v], a0[v], kap, cnt)[kap])
        out.append(None if wert < NEG_HALB else int(round(wert)))
    return out


def rucksack_naiv_alle(par, val, size, kap, cnt=None):
    """Wert „v gewählt“ je Knoten durch n-mal-DP: der Baum wird bei jedem v zur Wurzel gemacht (Faltungen: n · 2(n − 1))."""
    out = []
    for r in range(len(par)):
        neu, ordnung = B.umhaengen(par, r)
        f0, f1, _ = rucksack_abwaerts(neu, [val[a] for a in ordnung], [size[a] for a in ordnung], kap, cnt)
        wert = float(f1[0][kap])
        out.append(None if wert < NEG_HALB else int(round(wert)))
    return out


def rucksack_pruefer(par, val, size, kap, menge):
    """Unabhängiger Prüfer auf den Rohdaten: (zulässig, Wert, Gesamtgröße) einer Menge."""
    drin = set(menge)
    ok_kante = all(not (par[i] in drin and i in drin) for i in range(1, len(par)))
    groesse = sum(size[v] for v in drin)
    return ok_kante and groesse <= kap, sum(val[v] for v in drin), groesse
