"""Prüfer-Folge zu beschriftetem Baum (Dekodierer mit Zeiger, linear in n).

Eigene Kopie ohne Quelldatei (die Demos der Reihe sind getrennte Repos): geprüft gegen die Handwerte von `tests/test_baeume.py`
(Folge (3, 3, 4, 4) mit n = 6 gibt die Kanten 1-3, 2-3, 3-4, 4-5, 4-6 nach der Zählung ab 1, hier ab 0 verschoben; alle 6^4 Folgen geben 1296 verschiedene Bäume; Hin und zurück)."""

from __future__ import annotations


def decode(seq, n: int) -> list[tuple[int, int]]:
    """Kanten (u, v) des beschrifteten Baums mit Knoten 0..n-1, dessen Prüfer-Folge `seq` ist (len(seq) == n - 2, n >= 2).

    Regel: Wiederholt wird das kleinste Blatt mit dem nächsten Eintrag der Folge verbunden; am Ende bleiben zwei Knoten, der
    letzte ist Knoten n-1."""
    if n < 2:
        raise ValueError("n muss mindestens 2 sein")
    if len(seq) != n - 2:
        raise ValueError("die Folge hat nicht die Länge n - 2")
    degree = [1] * n
    for x in seq:
        degree[x] += 1
    edges: list[tuple[int, int]] = []
    ptr = 0
    while degree[ptr] != 1:
        ptr += 1
    leaf = ptr
    for v in seq:
        edges.append((leaf, v))
        degree[v] -= 1
        if degree[v] == 1 and v < ptr:
            leaf = v  # v ist jetzt das kleinste Blatt, ohne den Zeiger zu bewegen
        else:
            ptr += 1
            while degree[ptr] != 1:
                ptr += 1
            leaf = ptr
    edges.append((leaf, n - 1))
    return edges
