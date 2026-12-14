"""Bäume erzeugen und umordnen: Elternfeld in Breitenordnung (par[i] < i, par[0] = -1, Wurzel 0), Zählweise der Zufallsbäume.

Zufall nur über einen übergebenen SplitMix64 (`bdp_rng`). Zählweise der Zufallsbäume (in jeder Aussage mitnennen):
  gleichverteilt = unter allen n^(n-2) beschrifteten Bäumen gleichverteilt (Prüfer-Folge), danach von Knoten 0 aus in Breitenordnung umnummeriert,
  rekursiv       = Knoten i hängt an einem unter 0..i-1 gleichverteilt gezogenen Vater,
  sternnah       = Vater 0 mit Wahrscheinlichkeit 0,9, sonst gleichverteilt unter den früheren Knoten 0..i-1 (einschließlich 0),
  breit          = 8-närer Baum, Vater (i - 1) // 8 (feste Form),
  pfad, stern    = feste Formen."""

from __future__ import annotations

import bdp_pruefer

P_NAH = 0.9  # Wahrscheinlichkeit des bevorzugten Vaters bei „sternnah“
HANDBEISPIEL_PAR = [-1, 0, 0, 1, 1, 2]  # Kanten 0-1, 0-2, 1-3, 1-4, 2-5
HANDBEISPIEL_WERTE = [5, 4, 3, 2, 6, 7]


def breiten_eltern(n: int, kanten) -> list[int]:
    """Elternfeld in Breitenordnung ab Knoten 0: Knoten werden in der Reihenfolge ihrer Entdeckung neu nummeriert (Eltern vor Kindern)."""
    adj: list[list[int]] = [[] for _ in range(n)]
    for a, b in kanten:
        adj[a].append(b)
        adj[b].append(a)
    neu = {0: 0}
    order = [0]
    par = [-1] * n
    for u in order:
        for v in adj[u]:
            if v not in neu:
                neu[v] = len(order)
                par[neu[v]] = neu[u]
                order.append(v)
    if len(order) != n:
        raise ValueError("kein zusammenhängender Baum")
    return par


def gleichverteilt(n: int, rng) -> list[int]:
    if n == 1:
        return [-1]
    if n == 2:
        return [-1, 0]
    return breiten_eltern(n, bdp_pruefer.decode([rng.below(n) for _ in range(n - 2)], n))


def rekursiv(n: int, rng) -> list[int]:
    return [-1] + [rng.below(i) for i in range(1, n)]


def sternnah(n: int, rng) -> list[int]:
    return [-1] + [0 if rng.random() < P_NAH else rng.below(i) for i in range(1, n)]


def pfad(n: int, rng=None) -> list[int]:
    return [-1] + [i - 1 for i in range(1, n)]


def stern(n: int, rng=None) -> list[int]:
    return [-1] + [0] * (n - 1)


def breit(n: int, rng=None) -> list[int]:
    return [-1] + [(i - 1) // 8 for i in range(1, n)]


ERZEUGER = {"Pfad": pfad, "Stern": stern, "gleichverteilt": gleichverteilt, "rekursiv": rekursiv, "sternnah": sternnah, "breit": breit}
FORMEN_MESSUNG = ("pfad", "gleichverteilt", "rekursiv", "sternnah", "breit")  # die fünf Formen der Messungen (Kleinschreibung wie in den Tabellen)
_ALIAS = {"pfad": "Pfad", "stern": "Stern"}


def erzeuge(form: str, n: int, rng) -> list[int]:
    """Elternfeld der Form `form` (Schlüssel von ERZEUGER, auch kleingeschrieben `pfad`/`stern`) mit n Knoten."""
    if n < 1:
        raise ValueError("n muss mindestens 1 sein")
    return ERZEUGER[_ALIAS.get(form, form)](n, rng)


def werte_ziehen(n: int, rng, hoechst: int = 20) -> list[int]:
    """n ganzzahlige Knotenwerte, gleichverteilt in 1..hoechst."""
    return [1 + rng.below(hoechst) for _ in range(n)]


def kinder(par) -> list[list[int]]:
    ch: list[list[int]] = [[] for _ in range(len(par))]
    for i in range(1, len(par)):
        ch[par[i]].append(i)
    return ch


def kanten(par) -> list[tuple[int, int]]:
    return [(par[i], i) for i in range(1, len(par))]


def adjazenz(par) -> list[list[int]]:
    adj: list[list[int]] = [[] for _ in range(len(par))]
    for i in range(1, len(par)):
        adj[i].append(par[i])
        adj[par[i]].append(i)
    return adj


def umhaengen(par, wurzel: int):
    """Derselbe Baum mit der Wurzel `wurzel` in Breitenordnung: (neues Elternfeld, ordnung), wobei ordnung[i] der alte Name des neuen Knotens i ist."""
    adj = adjazenz(par)
    neu_par = {wurzel: -1}
    ordnung = [wurzel]
    for u in ordnung:
        for v in adj[u]:
            if v not in neu_par:
                neu_par[v] = u
                ordnung.append(v)
    nummer = {alt: i for i, alt in enumerate(ordnung)}
    return [-1] + [nummer[neu_par[alt]] for alt in ordnung[1:]], ordnung


def tiefen(par) -> list[int]:
    d = [0] * len(par)
    for i in range(1, len(par)):
        d[i] = d[par[i]] + 1
    return d
