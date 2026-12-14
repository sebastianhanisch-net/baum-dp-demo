"""Größte gewichtete unabhängige Menge (MIS) auf dem Baum: Baum-DP, Rückverfolgung, n-mal-DP und Umwurzeln (rerooting).

Baum als Elternfeld in Breitenordnung (par[i] < i, par[0] = -1). Knotenwert w[v]. f0[v] / f1[v] = bester Wert im Teilbaum von v ohne / mit v.
Zähleinheit **Knotenbesuche**: ein Schritt der DP-Schleife für einen Knoten (`cnt[0]` wird im Code hochgezählt, nicht aus einer Formel gebildet).
Alle Funktionen sind Einheiten ohne versteckten Zustand; Rekursion kommt nicht vor (Pfad mit 10^5 Knoten)."""

from __future__ import annotations


def mis_down(par, w, cnt=None):
    """Ein Durchlauf von den Blättern zur Wurzel: (f0, f1). Besuche: n."""
    n = len(par)
    f0 = [0] * n
    f1 = list(w)
    for i in range(n - 1, -1, -1):
        if cnt is not None:
            cnt[0] += 1
        if i:
            p = par[i]
            f0[p] += f0[i] if f0[i] > f1[i] else f1[i]
            f1[p] += f0[i]
    return f0, f1


def mis_wert(f0, f1):
    """Optimum an der Wurzel."""
    return max(f0[0], f1[0])


def mis_menge(par, f0, f1):
    """Eine optimale Menge (Rückverfolgung). Regel bei Gleichstand: Knoten nicht wählen (kleinere Menge)."""
    n = len(par)
    gewaehlt = [False] * n
    gewaehlt[0] = f1[0] > f0[0]
    for i in range(1, n):
        gewaehlt[i] = (not gewaehlt[par[i]]) and f1[i] > f0[i]
    return [i for i in range(n) if gewaehlt[i]]


def mis_naiv_alle(par, w, cnt=None):
    """Für jede Wurzel r das DP neu (Baum bei r aufgehängt), Wert je Knoten = bester Wert einer Menge, die r enthält. Besuche: n^2."""
    n = len(par)
    adj: list[list[int]] = [[] for _ in range(n)]
    for i in range(1, n):
        adj[i].append(par[i])
        adj[par[i]].append(i)
    out = []
    for r in range(n):
        pr = {r: -1}
        order = [r]
        for u in order:
            for v in adj[u]:
                if v not in pr:
                    pr[v] = u
                    order.append(v)
        g0 = dict.fromkeys(order, 0)
        g1 = {u: w[u] for u in order}
        for u in reversed(order):
            if cnt is not None:
                cnt[0] += 1
            p = pr[u]
            if p >= 0:
                g0[p] += g0[u] if g0[u] > g1[u] else g1[u]
                g1[p] += g0[u]
        out.append(g1[r])
    return out


def mis_umwurzeln(par, w, cnt=None, beitrag_oben_weglassen=False):
    """Wert je Knoten v unter der Bedingung „v ist gewählt“, mit zwei Durchläufen. Besuche: 2n.

    Die Kinder werden beim MIS mit + verknüpft: der Beitrag eines Kindes lässt sich abziehen (Subtraktion statt Ausschluss), das gilt nicht für jede Verknüpfung.
    `beitrag_oben_weglassen=True` ist der eingebaute Fehler für den Fehlerfinder in den Tests (der Beitrag oberhalb des Elternknotens fehlt)."""
    n = len(par)
    f0, f1 = mis_down(par, w, cnt)
    a0 = [0] * n  # bester Wert außerhalb des Teilbaums von v, wenn der Elternknoten von v nicht gewählt ist
    a1 = [0] * n  # dasselbe, wenn der Elternknoten gewählt ist
    for v in range(n):
        if cnt is not None:
            cnt[0] += 1
        if v == 0:
            continue
        p = par[v]
        m = max(f0[v], f1[v])
        up0 = a0[p] if (p > 0 and not beitrag_oben_weglassen) else 0
        up1 = a1[p] if (p > 0 and not beitrag_oben_weglassen) else 0
        a1[v] = f1[p] - f0[v] + up0
        a0[v] = f0[p] - m + max(up0, up1)
    return [f1[v] + a0[v] for v in range(n)]


def mis_pruefer(par, w, menge):
    """Unabhängiger Prüfer auf den Rohdaten: ist `menge` unabhängig, und wie groß ist ihr Wert? Rückgabe (zulaessig, wert)."""
    drin = set(menge)
    zulaessig = all(not (par[i] in drin and i in drin) for i in range(1, len(par)))
    return zulaessig, sum(w[v] for v in drin)
