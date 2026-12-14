"""Belief Propagation (BP, Summe-Produkt-Nachrichten): auf dem Baum dasselbe Umwurzeln mit (+, ×) und Randverteilungen, auf Graphen mit Kreisen ohne Garantie.

Modell (Ising, n = 8): p(s) ~ exp(Σ h_i s_i + Σ_{(i,j) ∈ E} J_ij s_i s_j) mit s_i = ±1. Wahrheit: Aufzählung aller 2^8 Zustände.
Loopy BP: parallele Aktualisierung aller Nachrichten, Abbruch bei größter Änderung < TOLERANZ (höchstens MAX_DURCHLAEUFE Durchläufe), optional gedämpft
(neu = (1 − d) · Aktualisierung + d · alt). Fehlermaß: je Instanz der größte Betrag über die Knoten von P_BP(s_i = +1) − P_exakt(s_i = +1)."""

from __future__ import annotations

import itertools
import math
from typing import NamedTuple

import bdp_baeume as B

N_KNOTEN = 8
TOLERANZ = 1e-10
MAX_DURCHLAEUFE = 500
FELD_STREUUNG = 0.3  # Felder h_i ~ N(0; 0,3^2)
GRAPHEN = ("Baum", "Baum + 1 Kante", "Baum + 4 Kanten", "Kreis", "K8")
KOPPLUNGEN = ("ferromagnetisch", "Spinglas")
_ZUSATZ = {"Baum": 0, "Baum + 1 Kante": 1, "Baum + 4 Kanten": 4}


def kanten_graph(art: str, rng, n: int = N_KNOTEN) -> list[tuple[int, int]]:
    """Kantenliste: Kreis, K8 oder gleichverteilter Baum (Prüfer) mit 0, 1 oder 4 zufälligen Zusatzkanten."""
    if art == "Kreis":
        return [(i, (i + 1) % n) for i in range(n)]
    if art == "K8":
        return [(i, j) for i in range(n) for j in range(i + 1, n)]
    par = B.gleichverteilt(n, rng)
    kanten = [(par[i], i) for i in range(1, n)]
    habe = set(kanten) | {(b, a) for a, b in kanten}
    rest = _ZUSATZ[art]
    while rest:
        a, b = rng.below(n), rng.below(n)
        if a != b and (a, b) not in habe:
            kanten.append((min(a, b), max(a, b)))
            habe.add((a, b))
            habe.add((b, a))
            rest -= 1
    return kanten


def ising_exakt(n, kanten, J, h):
    """P(s_i = +1) je Knoten durch Aufzählung aller 2^n Zustände (Wahrheit)."""
    z = 0.0
    p = [0.0] * n
    for s in itertools.product((-1, 1), repeat=n):
        e = sum(h[i] * s[i] for i in range(n)) + sum(J[k] * s[a] * s[b] for k, (a, b) in enumerate(kanten))
        wgt = math.exp(e)
        z += wgt
        for i in range(n):
            if s[i] == 1:
                p[i] += wgt
    return [x / z for x in p]


class BpErgebnis(NamedTuple):
    p_plus: list  # P(s_i = +1) je Knoten laut BP
    konvergiert: bool
    durchlaeufe: int


def bp_schleife(n, kanten, J, h, daempfung=0.0, max_durchlaeufe=MAX_DURCHLAEUFE, toleranz=TOLERANZ) -> BpErgebnis:
    """Loopy BP mit paralleler Aktualisierung. Nachricht m[(i, j)] = (Wert für s_j = −1, Wert für s_j = +1), je Paar normiert."""
    nb: list[list[int]] = [[] for _ in range(n)]
    jd = {}
    for k, (a, b) in enumerate(kanten):
        nb[a].append(b)
        nb[b].append(a)
        jd[(a, b)] = jd[(b, a)] = J[k]
    msg = {(i, j): (0.5, 0.5) for i in range(n) for j in nb[i]}
    konv = False
    it = 0
    for it in range(1, max_durchlaeufe + 1):
        neu = {}
        delta = 0.0
        for (i, j) in msg:
            pm = [1.0, 1.0]  # Produkt der eingehenden Nachrichten an i ohne die von j, je Zustand von i (−1, +1)
            for k in nb[i]:
                if k != j:
                    m = msg[(k, i)]
                    pm[0] *= m[0]
                    pm[1] *= m[1]
            out = [sum(math.exp(h[i] * si + jd[(i, j)] * si * sj) * pm[(si + 1) // 2] for si in (-1, 1)) for sj in (-1, 1)]
            z = out[0] + out[1]
            alt = msg[(i, j)]
            wert = ((1 - daempfung) * out[0] / z + daempfung * alt[0], (1 - daempfung) * out[1] / z + daempfung * alt[1])
            neu[(i, j)] = wert
            delta = max(delta, abs(wert[1] - alt[1]))
        msg = neu
        if delta < toleranz:
            konv = True
            break
    p = []
    for i in range(n):
        b = [math.exp(-h[i]), math.exp(h[i])]
        for k in nb[i]:
            b[0] *= msg[(k, i)][0]
            b[1] *= msg[(k, i)][1]
        p.append(b[1] / (b[0] + b[1]))
    return BpErgebnis(p, konv, it)


def bp_baum(par, phi, psi):
    """Zwei-Durchlauf-BP (Umwurzeln mit (+, ×)) auf dem Baum. phi[v][x] Knotenfaktor, psi[(p, i)][xp][xi] Kantenfaktor (Eltern p, Kind i), beliebig viele Zustände.

    Rechnet mit jedem Zahlentyp, der + und * kann (Fraction für exakte Tests). Rückgabe: normierte Randverteilung je Knoten."""
    n = len(par)
    ch = B.kinder(par)
    s = len(phi[0])
    auf: list = [None] * n  # Nachricht Kind -> Elternknoten als Funktion des Elternzustands
    for i in range(n - 1, 0, -1):
        p = par[i]
        m = []
        for xp in range(s):
            tot = 0
            for xi in range(s):
                term = phi[i][xi] * psi[(p, i)][xp][xi]
                for c in ch[i]:
                    term = term * auf[c][xi]
                tot = tot + term
            m.append(tot)
        auf[i] = m
    ab: list = [None] * n  # Nachricht Elternknoten -> Kind als Funktion des Kindzustands
    for p in range(n):
        for v in ch[p]:
            m = []
            for xv in range(s):
                tot = 0
                for xp in range(s):
                    term = phi[p][xp] * psi[(p, v)][xp][xv]
                    if p > 0:
                        term = term * ab[p][xp]
                    for c in ch[p]:
                        if c != v:
                            term = term * auf[c][xp]
                    tot = tot + term
                m.append(tot)
            ab[v] = m
    res = []
    for v in range(n):
        b = []
        for x in range(s):
            val = phi[v][x]
            for c in ch[v]:
                val = val * auf[c][x]
            if v > 0:
                val = val * ab[v][x]
            b.append(val)
        z = sum(b)
        res.append([x / z for x in b])
    return res


def randverteilung_aufzaehlen(par, phi, psi):
    """Wahrheit für `bp_baum`: Aufzählung aller Zustandsfolgen (nur für kleine Bäume)."""
    n = len(par)
    s = len(phi[0])
    tot = [[0] * s for _ in range(n)]
    for xs in itertools.product(range(s), repeat=n):
        wgt = 1
        for i in range(n):
            wgt = wgt * phi[i][xs[i]]
        for i in range(1, n):
            wgt = wgt * psi[(par[i], i)][xs[par[i]]][xs[i]]
        for i in range(n):
            tot[i][xs[i]] = tot[i][xs[i]] + wgt
    z = sum(tot[0])
    return [[x / z for x in row] for row in tot]


class BpInstanz(NamedTuple):
    kanten: list
    J: list
    h: list
    exakt: list
    bp: BpErgebnis
    fehler: float  # größter Betrag über die Knoten


def bp_instanz(art, kopplung, jabs, daempfung, rng, n=N_KNOTEN) -> BpInstanz:
    """Eine Zufallsinstanz: Graph, Kopplungen (ferromagnetisch +|J| oder Spinglas ±|J|), Felder, Wahrheit, BP und Fehler."""
    kanten = kanten_graph(art, rng, n)
    if kopplung == "ferromagnetisch":
        J = [jabs] * len(kanten)
    else:
        J = [jabs if rng.random() < 0.5 else -jabs for _ in kanten]
    h = [FELD_STREUUNG * rng.normal() for _ in range(n)]
    ex = ising_exakt(n, kanten, J, h)
    bp = bp_schleife(n, kanten, J, h, daempfung)
    fehler = max(abs(bp.p_plus[i] - ex[i]) for i in range(n))
    return BpInstanz(kanten, J, h, ex, bp, fehler)


def bp_zelle(art, kopplung, jabs, daempfung, anzahl, seed0) -> dict:
    """Mittel und Maximum des Fehlers über die konvergierten Läufe, Zahl der nicht konvergierten (Instanzen i mit Zufalls-Seed seed0 + i)."""
    from bdp_rng import SplitMix64

    fehler, nicht = [], 0
    for i in range(anzahl):
        inst = bp_instanz(art, kopplung, jabs, daempfung, SplitMix64(seed0 + i))
        if inst.bp.konvergiert:
            fehler.append(inst.fehler)
        else:
            nicht += 1
    return {
        "anzahl": anzahl, "konvergiert": len(fehler), "nicht_konvergiert": nicht,
        "mittel": (sum(fehler) / len(fehler)) if fehler else None, "maximum": max(fehler) if fehler else None,
    }
