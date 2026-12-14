"""Unabhängige Referenzen der Tests: Aufzählung aller Teilmengen bzw. Zustände, geschlossene Formeln. Kein Import aus den Rechenmodulen der Demo
(außer dem Zufallsgenerator zum Erzeugen der Testbäume)."""

import itertools
import math
from fractions import Fraction


def kanten_von(par):
    return [(par[i], i) for i in range(1, len(par))]


def zaehle_unabhaengige_mengen(par, w):
    """(Optimum, Zahl der optimalen Mengen, Zahl aller unabhängigen Mengen) durch Aufzählung aller 2^n Teilmengen."""
    n = len(par)
    ed = kanten_von(par)
    best, cnt_best, total = -1, 0, 0
    for mask in range(1 << n):
        if any((mask >> a) & 1 and (mask >> b) & 1 for a, b in ed):
            continue
        total += 1
        v = sum(w[i] for i in range(n) if (mask >> i) & 1)
        if v > best:
            best, cnt_best = v, 1
        elif v == best:
            cnt_best += 1
    return best, cnt_best, total


def mis_werte_aufzaehlen(par, w):
    """Bester Wert einer unabhängigen Menge, die v enthält, je Knoten v, und das Optimum."""
    n = len(par)
    ed = kanten_von(par)
    best = [None] * n
    opt = 0
    for mask in range(1 << n):
        if any((mask >> a) & 1 and (mask >> b) & 1 for a, b in ed):
            continue
        v = sum(w[i] for i in range(n) if (mask >> i) & 1)
        opt = max(opt, v)
        for i in range(n):
            if (mask >> i) & 1 and (best[i] is None or v > best[i]):
                best[i] = v
    return best, opt


def mengen_mit_knoten_zaehlen(par, phi):
    """Gewichtete Zahl der unabhängigen Mengen, die v enthalten, mit Knotengewichten phi[v] = (phi0, phi1) (Brüche)."""
    n = len(par)
    ed = kanten_von(par)
    res = [Fraction(0)] * n
    for mask in range(1 << n):
        if any((mask >> a) & 1 and (mask >> b) & 1 for a, b in ed):
            continue
        wgt = Fraction(1)
        for i in range(n):
            wgt *= phi[i][(mask >> i) & 1]
        for i in range(n):
            if (mask >> i) & 1:
                res[i] += wgt
    return res


def rucksack_werte_aufzaehlen(par, val, size, kap):
    n = len(par)
    ed = kanten_von(par)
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


def fibonacci(k):
    a, b = 0, 1
    for _ in range(k):
        a, b = b, a + b
    return a


def exzentrizitaet_breitensuche(par):
    n = len(par)
    adj = [[] for _ in range(n)]
    for a, b in kanten_von(par):
        adj[a].append(b)
        adj[b].append(a)
    res = []
    for r in range(n):
        dist = {r: 0}
        q = [r]
        for u in q:
            for v in adj[u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)
        res.append(max(dist.values()))
    return res


def ising_aufzaehlen(n, edges, J, h):
    z = 0.0
    p = [0.0] * n
    for s in itertools.product((-1, 1), repeat=n):
        e = sum(h[i] * s[i] for i in range(n)) + sum(J[k] * s[a] * s[b] for k, (a, b) in enumerate(edges))
        wgt = math.exp(e)
        z += wgt
        for i in range(n):
            if s[i] == 1:
                p[i] += wgt
    return [x / z for x in p]
