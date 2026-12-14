"""Exzentrizität (größter Abstand in Kanten zu einem Knoten) für jeden Knoten: Umwurzeln mit Maximum statt Summe.

Beim Maximum über die Kinder gibt es kein Inverses (kein „Abziehen“ des Beitrags eines Kindes): wer den Beitrag des Kindes v nicht ausschließt, lässt den Weg zurück in den eigenen
Teilbaum zu. Richtig ist der Ausschluss (hier mit den zwei größten Geschwisterwerten); die falsche Fassung ist der Fehlerfinder der Tests und des Experiments „Wann geht Subtraktion?“."""

from __future__ import annotations

import bdp_baeume as B


def exzentrizitaet_wahrheit(par):
    """Wahrheit aus der Definition: Breitensuche von jedem Knoten."""
    adj = B.adjazenz(par)
    res = []
    for r in range(len(par)):
        dist = {r: 0}
        queue = [r]
        for u in queue:
            for v in adj[u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    queue.append(v)
        res.append(max(dist.values()))
    return res


def exzentrizitaet_umwurzeln(par, kind_nicht_ausschliessen=False):
    """Exzentrizität je Knoten mit zwei Durchläufen. `kind_nicht_ausschliessen=True`: der eingebaute Fehler (das Maximum über die Geschwister schließt das Kind selbst ein)."""
    n = len(par)
    ch = B.kinder(par)
    ab = [0] * n  # längster Weg in Kanten von v abwärts
    for u in range(n - 1, -1, -1):
        if ch[u]:
            ab[u] = 1 + max(ab[c] for c in ch[u])
    auf = [0] * n  # längster Weg von v über den Elternknoten hinaus
    for p in range(n):
        kids = ch[p]
        if not kids:
            continue
        werte = sorted(((ab[c] + 1, c) for c in kids), reverse=True)
        erster, zweiter = werte[0], (werte[1][0] if len(werte) > 1 else 0)
        for v in kids:
            if kind_nicht_ausschliessen:
                andere = erster[0]
            else:
                andere = zweiter if v == erster[1] else erster[0]
            auf[v] = 1 + max(auf[p], andere)
    return [max(ab[v], auf[v]) for v in range(n)]
