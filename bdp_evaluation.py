"""Instanz, Analyse der Hauptansicht, Tabellen und Verdikte als reine Funktionen `verdict_*(...) -> (Art, Text)` (Art = `success`, `info`, `warning`).

Zähleinheiten (nie vermischen): Knotenbesuche (je DP-Schritt eines Knotens), Faltungen (ein (max,+)-Aufruf), Löserläufe (HiGHS-Aufrufe), Sekunden (Wanduhr, Verteilung),
BP-Durchläufe, Instanzen, Bäume. Jede Verhältniszahl nennt Zähler und Nenner; jede Baumzahl nennt die Zählweise der Bäume."""

from __future__ import annotations

import json
from pathlib import Path
from typing import NamedTuple

import bdp_baeume as B
import bdp_constants as C
import bdp_mis as M
import bdp_rucksack as R
import bdp_semiring as S
from bdp_rng import SplitMix64

TABELLEN = Path(__file__).resolve().parent / "bdp_tables.json"
HANDBEISPIEL_GROESSEN = [3, 2, 4, 1, 2, 3]  # Rucksack-Größen zum Handbeispiel (Werte 5, 4, 3, 2, 6, 7), Gesamtgröße 15
BESUCHE_ZAEHLEN_BIS = 120  # bis dahin werden die n² Besuche des n-mal-DP in der App im Code gezählt (sonst nach der Formel)


# ---------------------------------------------------------------- Formatierung
def zahl(x: float, nd: int = 0) -> str:
    """Zahl mit deutschem Dezimalkomma und Punkt als Tausendertrenner."""
    s = f"{x:,.{nd}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def grosse_zahl(x: int) -> str:
    """Ganze Zahl; ab 10^12 als Mantisse mal Zehnerpotenz (Zahl der unabhängigen Mengen wächst exponentiell)."""
    if abs(x) < 10**12:
        return zahl(x)
    s = str(abs(x))
    return f"{'-' if x < 0 else ''}{s[0]},{s[1:4]} × 10^{len(s) - 1}"


def sek(x: float) -> str:
    """Zeit in Sekunden als lesbare Einheit (µs, ms, s)."""
    if x < 1e-3:
        return f"{zahl(x * 1e6, 0)} µs"
    if x < 1.0:
        return f"{zahl(x * 1e3, 1 if x < 0.01 else 0)} ms"
    return f"{zahl(x, 1)} s"


def menge_text(menge) -> str:
    return "{" + ", ".join(str(v) for v in menge) + "}" if len(menge) <= 12 else f"{len(menge)} Knoten"


# ---------------------------------------------------------------- Instanz und Analyse
class Settings(NamedTuple):
    form: str = C.DEFAULT_FORM
    n: int = C.DEFAULT_N
    seed: int = C.DEFAULT_SEED
    aufgabe: str = C.DEFAULT_AUFGABE
    kap: int = C.DEFAULT_KAP


class Instanz(NamedTuple):
    form: str
    n: int
    par: list
    w: list  # Knotenwerte (Rucksack: val)
    groesse: list  # Rucksack-Größen


def baue_instanz(s: Settings) -> Instanz:
    """Baum, Werte und Größen. Baum, Werte und Größen haben getrennte Zufallsströme aus demselben Zufalls-Seed (ein Zufalls-Seed ändert alle drei)."""
    if s.form == C.HANDBEISPIEL:
        return Instanz(s.form, C.HANDBEISPIEL_N, list(B.HANDBEISPIEL_PAR), list(B.HANDBEISPIEL_WERTE), list(HANDBEISPIEL_GROESSEN))
    par = B.erzeuge(s.form, s.n, SplitMix64(s.seed))
    w = B.werte_ziehen(s.n, SplitMix64(2 * s.seed + 1), C.WERT_MAX)
    rng = SplitMix64(3 * s.seed + 2)
    groesse = [1 + rng.below(C.GROESSE_MAX) for _ in range(s.n)]
    return Instanz(s.form, s.n, par, w, groesse)


def besuche(inst: Instanz) -> dict:
    """Besuche des n-mal-DP (n²) und des Umwurzelns (2n), im Code gezählt; das n-mal-DP nur bis BESUCHE_ZAEHLEN_BIS Knoten, sonst nach der Formel (im Test für n = 10, 40, 120 gezählt)."""
    n = inst.n
    cu = [0]
    M.mis_umwurzeln(inst.par, inst.w, cu)
    if n <= BESUCHE_ZAEHLEN_BIS:
        cn = [0]
        M.mis_naiv_alle(inst.par, inst.w, cn)
        return {"naiv": cn[0], "um": cu[0], "gezaehlt": True}
    return {"naiv": n * n, "um": cu[0], "gezaehlt": False}


def division_vergleich(par) -> dict:
    """Zählen mit einem erzwungenen Blatt (dem letzten Blatt): Umwurzeln per Division gegen Präfix- und Suffixprodukte."""
    n = len(par)
    eltern = set(par[1:])
    blatt = max(i for i in range(n) if i not in eltern)
    zaehlen = S.SEMIRINGE["zaehlen"]
    pre = S.alle_wurzeln(par, [1] * n, zaehlen, erzwungen={blatt})
    try:
        div = S.alle_wurzeln_division(par, erzwungen={blatt})
        return {"blatt": blatt, "bricht": False, "division": div, "praefix": pre}
    except ZeroDivisionError:
        return {"blatt": blatt, "bricht": True, "division": None, "praefix": pre}


def analyse(s: Settings) -> dict:
    """Alles, was die Hauptansicht zeigt, für die gewählte Aufgabe."""
    inst = baue_instanz(s)
    a: dict = {"inst": inst, "aufgabe": s.aufgabe, "kap": s.kap}
    par, w, n = inst.par, inst.w, inst.n
    if s.aufgabe == C.AUFGABEN[3]:
        a["art"] = "rucksack"
        if n > C.RUCKSACK_N_MAX:
            a["zu_gross"] = True
            return a
        ab, um = [0], [0]
        a["opt"] = R.rucksack_wert(par, w, inst.groesse, s.kap, ab)
        a["erzwungen"] = R.rucksack_umwurzeln(par, w, inst.groesse, s.kap, um)
        a["faltungen_ab"], a["faltungen_um"] = ab[0], um[0]
        a["faltungen_naiv"] = n * 2 * (n - 1)  # n Durchläufe mit je zwei Faltungen je Kante (im Test für kleine n im Code gezählt)
        return a
    a["besuche"] = besuche(inst)
    sr_name = C.AUFGABE_SEMIRING[s.aufgabe]
    sr = S.SEMIRINGE[sr_name]
    f0, f1 = S.abwaerts(par, w, sr)
    a["art"] = sr_name
    a["f0"], a["f1"] = f0, f1
    a["wurzel"] = S.wurzelwert(f0, f1, sr)
    a["mit_v"] = S.alle_wurzeln(par, w, sr)
    if sr_name == "maximum":
        a["menge"] = M.mis_menge(par, *M.mis_down(par, w))
        a["erzwungen"] = a["mit_v"]
    if sr_name == "zaehlen":
        a["division"] = division_vergleich(par) if n >= 2 else None
    return a


# ---------------------------------------------------------------- Tabellen der Hauptansicht
def _zeile_ende(n):
    return n > C.TABELLE_MAX


def tabelle_haupt(a: dict) -> list[dict]:
    inst = a["inst"]
    n = inst.n
    zeilen = []
    for v in range(min(n, C.TABELLE_MAX)):
        if a["art"] == "rucksack":
            zeilen.append({"Knoten": v, "Elternknoten": inst.par[v] if v else None, "Wert": inst.w[v], "Größe": inst.groesse[v],
                           f"Bester Wert, wenn Knoten gewählt (C = {a['kap']})": str(a["erzwungen"][v]) if a["erzwungen"][v] is not None else "passt nicht"})
        elif a["art"] == "maximum":
            zeilen.append({"Knoten": v, "Elternknoten": inst.par[v] if v else None, "Wert": inst.w[v], "f0 (Teilbaum ohne Knoten)": a["f0"][v], "f1 (Teilbaum mit Knoten)": a["f1"][v],
                           "Bester Wert, wenn Knoten gewählt": a["erzwungen"][v], "in der gezeigten Menge": "✓" if v in set(a["menge"]) else ""})
        elif a["art"] == "zaehlen":
            zeilen.append({"Knoten": v, "Elternknoten": inst.par[v] if v else None, "f0 (Mengen im Teilbaum ohne Knoten)": grosse_zahl(a["f0"][v]),
                           "f1 (Mengen mit Knoten)": grosse_zahl(a["f1"][v]), "Mengen insgesamt, die den Knoten enthalten": grosse_zahl(a["mit_v"][v])})
        else:
            zeilen.append({"Knoten": v, "Elternknoten": inst.par[v] if v else None, "Wert": inst.w[v], "f0 (Wert, Anzahl)": f"({a['f0'][v][0]}, {grosse_zahl(a['f0'][v][1])})",
                           "f1 (Wert, Anzahl)": f"({a['f1'][v][0]}, {grosse_zahl(a['f1'][v][1])})",
                           "Knoten gewählt: (bester Wert, Anzahl)": f"({a['mit_v'][v][0]}, {grosse_zahl(a['mit_v'][v][1])})"})
    return zeilen


def hover_baum(a: dict) -> list[str]:
    inst = a["inst"]
    out = []
    for v in range(inst.n):
        t = f"Knoten {v}, Wert {inst.w[v]}"
        if a["art"] == "rucksack":
            t += f", Größe {inst.groesse[v]}, Wert wenn gewählt: {a['erzwungen'][v] if a['erzwungen'][v] is not None else 'passt nicht'}"
        elif a["art"] == "maximum":
            t += f", f0 {a['f0'][v]}, f1 {a['f1'][v]}, Wert wenn gewählt {a['erzwungen'][v]}"
        elif a["art"] == "zaehlen":
            t += f", Mengen mit dem Knoten: {grosse_zahl(a['mit_v'][v])}"
        else:
            t += f", wenn gewählt: bester Wert {a['mit_v'][v][0]}, Anzahl {grosse_zahl(a['mit_v'][v][1])}"
        out.append(t)
    return out


def farbwerte(a: dict):
    """Farbzahl je Knoten für den Baum: Anteil der unabhängigen Mengen mit dem Knoten (Zählen), sonst None (Hervorhebung der Menge)."""
    if a["art"] == "zaehlen":
        gesamt = a["wurzel"]
        return [m / gesamt for m in a["mit_v"]]
    if a["art"] == "rucksack":
        mx = max([x for x in a["erzwungen"] if x is not None] or [1])
        return [(x / mx) if x is not None else 0.0 for x in a["erzwungen"]]
    return None


def tabelle_division(d: dict, inst: Instanz) -> list[dict]:
    zeilen = []
    for v in range(min(inst.n, C.TABELLE_MAX)):
        zeilen.append({"Knoten": v, "Präfix/Suffix": grosse_zahl(d["praefix"][v]), "Division": "0/0: bricht" if d["bricht"] else grosse_zahl(d["division"][v])})
    return zeilen


# ---------------------------------------------------------------- Verdikte der Hauptansicht
def verdict_besuche(n: int, naiv: int, um: int, gezaehlt: bool) -> tuple[str, str]:
    """Zwei Durchläufe statt n: Besuche (Zähleinheit Knotenbesuche), die Verhältnisse folgen aus dem Aufbau."""
    herkunft = "im Code gezählt" if gezaehlt else "n² nach der Formel, im Test für n = 10, 40 und 120 im Code gezählt"
    if n <= 2:
        return "info", (f"n = {n}: n/2 = {zahl(naiv / um, 0)}, kein Gewinn: {zahl(naiv)} Besuche beim n-mal-DP gegen {zahl(um)} beim Umwurzeln "
                        f"(Zähleinheit Knotenbesuche, {herkunft}).")
    return "success", (f"Der Wert „Knoten gewählt“ für alle {zahl(n)} Knoten kostet {zahl(naiv)} Besuche mit n-mal-DP und {zahl(um)} mit Umwurzeln: Verhältnis {zahl(naiv / um, 1 if (naiv / um) % 1 else 0)} = n/2, "
                       f"durch den Aufbau (zwei Durchläufe gegen n; Zähleinheit Knotenbesuche, {herkunft}). Das gilt für jede Baumform; die Wanduhr misst Experiment 1.")


def verdict_division(d: dict | None) -> tuple[str, str]:
    """Zählen mit erzwungenem Blatt: Division gegen Präfix und Suffix."""
    if d is None:
        return "info", "Mit nur einem Knoten gibt es kein Blatt, das sich erzwingen ließe."
    if d["bricht"]:
        return "warning", (f"Ist das Blatt {d['blatt']} als gewählt vorgegeben, teilt das Umwurzeln per Division durch den Beitrag dieses Blatts, und der ist 0: 0/0, ZeroDivisionError. "
                           f"Präfix- und Suffixprodukte rechnen ohne Division und geben die Zahlen in der Spalte „Präfix/Suffix“.")
    return "success", "Die Division gab hier dasselbe wie Präfix und Suffix."


def verdict_rucksack_haupt(a: dict) -> tuple[str, str]:
    """Rucksack mit Konfliktbaum, Hauptansicht: Optimum, Kapazität, Faltungen."""
    if a.get("zu_gross"):
        return "info", (f"Der Rucksack mit Konfliktbaum rechnet live nur bis n = {C.RUCKSACK_N_MAX} Knoten (jede (max,+)-Faltung kostet etwa C² Arbeit); dieser Baum hat {a['inst'].n} Knoten. "
                        f"Die Eingefrorenen Messungen stehen im Experiment 5.")
    n, kap = a["inst"].n, a["kap"]
    nicht = sum(1 for x in a["erzwungen"] if x is None)
    text = (f"Beste Auswahl ohne beidseitig gewählte Kante bei Gesamtgröße höchstens {kap}: Wert {zahl(a['opt'])}. "
            f"Faltungen (Zähleinheit (max,+)-Aufrufe): ein Abwärtsdurchlauf 2(n − 1) = {zahl(a['faltungen_ab'])}, Umwurzeln mit Präfix- und Suffixfaltungen {zahl(a['faltungen_um'])}, "
            f"n-mal-DP n · 2(n − 1) = {zahl(a['faltungen_naiv'])}: Verhältnis {zahl(a['faltungen_naiv'] / max(1, a['faltungen_um']), 1)}. "
            "Das Umwurzeln kostet hier 12 Faltungen je Kante (Präfix und Suffix, Ausschluss je Kind) statt 2 beim Abwärtsdurchlauf; das Verhältnis ist deshalb n/6, nicht n/2.")
    if nicht:
        text += f" {zahl(nicht)} Knoten passen nicht in die Kapazität und haben keinen Wert."
    if n == 1:
        return "info", text
    return "success", text


# ---------------------------------------------------------------- Eingefrorene Tabellen
_CACHE: dict = {}


def lade_tabellen() -> dict:
    if "t" not in _CACHE:
        _CACHE["t"] = json.loads(TABELLEN.read_text(encoding="utf-8"))
    return _CACHE["t"]


def verh(x: float, nd: int = 1) -> str:
    """Verhältnis mit Dezimalkomma (≥ 100 ohne Nachkommastelle)."""
    return zahl(x, 0 if x >= 100 else nd)


FORM_NAME = {"pfad": "Pfad", "gleichverteilt": "gleichverteilt", "rekursiv": "rekursiv", "sternnah": "sternnah", "breit": "breit", "stern": "Stern"}
FORM_ERKLAERUNG = (
    "**Baumformen** (immer mit Zählweise: alle Bäume sind beschriftet, Wurzel Knoten 0, Elternknoten vor Kind): "
    "**Pfad**: jeder Knoten hängt am vorigen. **Stern**: alle hängen an der Wurzel. "
    "**gleichverteilt**: jeder der n^(n−2) beschrifteten Bäume gleich wahrscheinlich (Prüfer-Folge, dann ab Knoten 0 aufgehängt). "
    "**rekursiv**: Knoten i hängt an einem gleichverteilt gezogenen früheren Knoten (rekursiver Baum). "
    "**sternnah**: Knoten i hängt mit Wahrscheinlichkeit 0,9 an der Wurzel, sonst gleichverteilt unter den früheren. "
    "**breit**: jeder Knoten hat bis zu 8 Kinder, in Breitenreihenfolge gefüllt."
)


def tabelle_umwurzeln() -> list[dict]:
    out = []
    for z in lade_tabellen()["umwurzeln"]["zeilen"]:
        out.append({"n": z["n"], "Form": FORM_NAME[z["form"]], "Bäume": z["baeume"], "Besuche n-mal-DP": zahl(z["besuche_naiv"]), "Besuche Umwurzeln": zahl(z["besuche_um"]),
                    "Besuche-Verhältnis (n/2)": zahl(z["n"] / 2), "Zeitverhältnis (Median über Bäume)": verh(z["zeit_verh"][1]),
                    "Zeitverhältnis (Minimum – Maximum)": f"{verh(z['zeit_verh'][0])} – {verh(z['zeit_verh'][2])}",
                    "Zeitverhältnis ÷ (n/2)": zahl(z["zeit_verh"][1] / (z["n"] / 2), 2)})
    return out


def umwurzeln_spanne() -> tuple[float, float]:
    """Kleinstes und größtes Verhältnis (Zeitverhältnis ÷ n/2) über alle Zellen, Median je Zelle."""
    r = [z["zeit_verh"][1] / (z["n"] / 2) for z in lade_tabellen()["umwurzeln"]["zeilen"]]
    return min(r), max(r)


def verdict_umwurzeln_tabelle() -> tuple[str, str]:
    t = lade_tabellen()["umwurzeln"]["zeilen"]
    lo, hi = umwurzeln_spanne()
    bäume = sorted({(z["n"], z["baeume"]) for z in t})
    wo = ", ".join(f"n = {zahl(n)}: {k} Bäume je Form" for n, k in bäume)
    return "info", (f"In allen {len(t)} Zellen (Baumformen × n; {wo}) liegt das Zeitverhältnis (n-mal-DP ÷ Umwurzeln, Median über die Bäume einer Zelle, Python) beim {zahl(lo, 1)}- bis {zahl(hi, 1)}-Fachen von n/2. "
                    "Die Besuchszahl n/2 ist eine brauchbare Prognose für die Zeit, aber etwa zweimal zu klein: je Knoten kostet das Umwurzeln etwas mehr als ein Besuch des Abwärtsdurchlaufs. "
                    "Gemessen nur für das unabhängige-Mengen-Problem (Werte 1 bis 20) mit dieser Python-Umsetzung und n ≤ 1.000.")


def verdict_zeit(r: dict) -> tuple[str, str]:
    """Experiment 1 live: Zeitverhältnis dieses Baums gegen n/2."""
    n = r["n"]
    naiv, um = r["naiv_s"][1], r["um_s"][1]
    if um <= 0:
        return "info", "Zeit nicht messbar."
    quot = naiv / um
    erwartet = r["besuche_naiv"] / r["besuche_um"]
    text = (f"Besuche: {zahl(r['besuche_naiv'])} (n-mal-DP) gegen {zahl(r['besuche_um'])} (Umwurzeln), Verhältnis {zahl(erwartet, 1)}. "
            f"Wanduhr (Median über {r['wdh']} Läufe n-mal-DP und 15 Läufe Umwurzeln, Python): {sek(naiv)} gegen {sek(um)}, Verhältnis {verh(quot)}, das {zahl(quot / erwartet, 1)}-Fache von n/2. "
            "Gemessen für diesen einen Baum.")
    if n <= 2:
        return "info", text + " Bei n = 2 gibt es nichts zu sparen."
    if 0.5 <= quot / erwartet <= 3:
        return "success", text
    return "warning", text + " Das liegt außerhalb des Bereichs 0,5 bis 3 mal n/2, den die eingefrorenen Messungen zeigen (verlässlich nur bei ruhigem Rechner, bei n < 30 dominiert das Rauschen)."


AUSSCHLUSS_WAHL = {"Summe (unabhängige Menge)": "mis", "Maximum (größte Entfernung, Exzentrizität)": "exzentrizitaet", "Produkt (Zählen mit erzwungenem Blatt)": "zaehlen_erzwungen",
                   "Faltung (Rucksack mit Konfliktbaum)": "rucksack"}


def tabelle_zaehlungen(aufgabe: str | None = None) -> list[dict]:
    names = {"mis": "Unabhängige Menge (Summe der Werte)", "exzentrizitaet": "Größte Entfernung (Exzentrizität, Maximum über Kinder)", "zaehlen_erzwungen": "Zählen mit einem erzwungenen Blatt",
             "rucksack": "Rucksack mit Konfliktbaum"}
    return [{"Aufgabe": names[z["aufgabe"]], "Verfahren": z["verfahren"], "richtig": f"{z['richtig']} von {z['von']}", "Bäume mit n von … bis": f"{z['n_bereich'][0]} bis {z['n_bereich'][1]}"}
            for z in lade_tabellen()["zaehlungen"]["zeilen"] if aufgabe is None or z["aufgabe"] == aufgabe]


def kleinstes_gegenbeispiel() -> dict | None:
    """Der kleinste Baum (n = 3 aufwärts, gleichverteilt, Zufalls-Seeds 0 bis 199), in dem das Maximum über die Kinder ohne Ausschluss ein falsches Ergebnis gibt."""
    import bdp_exzentrizitaet as EX

    for n in range(3, 9):
        for seed in range(200):
            par = B.gleichverteilt(n, SplitMix64(seed))
            wahr = EX.exzentrizitaet_wahrheit(par)
            falsch = EX.exzentrizitaet_umwurzeln(par, kind_nicht_ausschliessen=True)
            if falsch != wahr:
                return {"par": par, "wahr": wahr, "falsch": falsch, "n": n}
    return None


def verdict_ausschluss(wahl: str) -> tuple[str, str]:
    """Wann reicht Subtraktion? Je nach Aufgabe (Summe, Maximum, Produkt, Faltung)."""
    art = AUSSCHLUSS_WAHL[wahl]
    if art == "mis":
        m = zaehlung("mis", "Subtraktion")
        return "success", (f"Bei der Summe ist der Beitrag eines Kindes umkehrbar: Subtraktion statt Ausschluss gibt in {m['richtig']} von {m['von']} Bäumen (n = {m['n_bereich'][0]} bis {m['n_bereich'][1]}) "
                           "dasselbe wie die Aufzählung. Hier genügt die Subtraktion; Präfix und Suffix brauchen es nicht.")
    if art == "exzentrizitaet":
        return verdict_subtraktion()
    if art == "zaehlen_erzwungen":
        return verdict_division_zaehlung()
    r = zaehlung("rucksack", "Präfix/Suffix-Faltungen")
    return "info", (f"Eine (max,+)-Faltung ist nicht umkehrbar: Das Umwurzeln muss den Beitrag des Kindes ausschließen (Präfix- und Suffixfaltungen) und bekommt in {r['richtig']} von {r['von']} Bäumen "
                    f"(n = {r['n_bereich'][0]} bis {r['n_bereich'][1]}) dasselbe wie die Aufzählung. Das kostet genau 12 (n − 1) Faltungen statt der 2 (n − 1) eines Abwärtsdurchlaufs (im Test gezählt), das Verhältnis zum n-mal-DP ist n/6.")


def zaehlung(aufgabe: str, verfahren: str) -> dict:
    return next(z for z in lade_tabellen()["zaehlungen"]["zeilen"] if z["aufgabe"] == aufgabe and z["verfahren"] == verfahren)


def verdict_subtraktion() -> tuple[str, str]:
    a, b = zaehlung("exzentrizitaet", "ohne Ausschluss des Kindes"), zaehlung("exzentrizitaet", "mit Ausschluss des Kindes")
    m = zaehlung("mis", "Subtraktion")
    return "info", (f"Beim Maximum über die Kinder muss das Kind, von dem man kommt, ausgeschlossen werden: ohne Ausschluss stimmt das Ergebnis nur in {a['richtig']} von {a['von']} kleinen Bäumen "
                    f"(n = {a['n_bereich'][0]} bis {a['n_bereich'][1]}, fünf Formen im Wechsel), falsch in {a['von'] - a['richtig']}; mit Ausschluss in {b['richtig']} von {b['von']}. "
                    f"Bei der Summe (unabhängige Menge) reicht die Subtraktion des Beitrags: {m['richtig']} von {m['von']} Bäumen (n = {m['n_bereich'][0]} bis {m['n_bereich'][1]}) stimmen. "
                    "Gezählt gegen Aufzählung aller Mengen; die Zahlen gelten für diese Bäume und diese Aufgaben.")


def verdict_division_zaehlung() -> tuple[str, str]:
    d, p = zaehlung("zaehlen_erzwungen", "Division"), zaehlung("zaehlen_erzwungen", "Präfix/Suffix")
    return "warning", (f"Zählen mit einem als gewählt vorgegebenen Blatt: das Umwurzeln mit Division bricht in {d['bricht']} von {d['von']} Bäumen (n = {d['n_bereich'][0]} bis {d['n_bereich'][1]}) mit 0/0 ab, "
                       f"Präfix- und Suffixprodukte stimmen in {p['richtig']} von {p['von']} mit der Aufzählung.")


def tabelle_mis_loeser() -> list[dict]:
    out = []
    for z in lade_tabellen()["mis_loeser"]["zeilen"]:
        out.append({"n": zahl(z["n"]), "Form": FORM_NAME[z["form"]], "Bäume": z["baeume"], "DP (Median)": sek(z["dp_s"][1]), "HiGHS Presolve an": sek(z["an_s"]), "HiGHS Presolve aus": sek(z["aus_s"]),
                    "nur LP": sek(z["lp_s"]), "beste Löserzeit ÷ DP (Median)": verh(z["loeser_zu_dp"][1])})
    return out


def tabelle_pfad_presolve() -> list[dict]:
    zeilen = lade_tabellen()["mis_loeser"]["pfad_presolve"]
    out = []
    for n in sorted({z["n"] for z in zeilen}):
        row = {"Pfad, n": zahl(n)}
        for v, name in (("an", "Presolve an"), ("aus", "Presolve aus"), ("lp", "nur LP")):
            runs = [z for z in zeilen if z["n"] == n and z["variante"] == v]
            row[name] = " und ".join(f"{sek(z['sekunden'])}" + ("" if z["status"] == 0 else f" (Status {z['status']})") for z in runs)
        out.append(row)
    return out


def verdict_loeser_tabelle() -> tuple[str, str]:
    t = lade_tabellen()["mis_loeser"]
    q = [z["loeser_zu_dp"][1] for z in t["zeilen"]]
    pfad = [z for z in t["pfad_presolve"] if z["n"] == 100000]
    an = [z["sekunden"] for z in pfad if z["variante"] == "an"]
    andere = [z["sekunden"] for z in pfad if z["variante"] != "an"]
    haupt = next(z for z in t["zeilen"] if z["n"] == 100000 and z["form"] == "pfad")
    gr = t["zeitgrenze_erreicht"]
    drei = [haupt["an_s"]] + an
    return "info", (f"In allen {len(q)} Zellen ist die beste Löserzeit (Presolve an, aus oder nur LP) mindestens das {zahl(min(q), 0)}-Fache der DP-Zeit (Median über die Bäume, bis zum {zahl(max(q), 0)}-Fachen; Python-DP gegen HiGHS, Zahlen für diese Bäume). "
                    f"Auffällig: Pfad mit n = 100.000, Presolve an: {', '.join(sek(x) for x in drei)} in {len(drei)} Läufen (zwei Wertezuordnungen auf demselben Pfad), Status 1: die Zeitgrenze (5 s bzw. 10 s) wurde nicht eingehalten; "
                    f"in der Haupttabelle haben {len(gr)} von {3 * sum(z['baeume'] for z in t['zeilen'])} Löserläufen Status 1. Presolve aus oder nur LP lösten denselben Pfad in {sek(min(andere))} bis {sek(max(andere))}. "
                    "Bei n = 30.000 war Presolve an unauffällig. Wir haben das nur am Pfad gesehen und nicht untersucht, woran es liegt; die Sekundenwerte sind nicht stabil (eine Wiederholung unter anderer Rechnerlast dauerte länger); die Live-Grenze der App bleibt bei n ≤ 10.000.")


# ---------------------------------------------------------------- Live-Verdikte der Experimente
def verdict_loeser(r: dict) -> tuple[str, str]:
    """Experiment 3 live: DP gegen HiGHS an einem Baum."""
    import bdp_loeser as L

    nicht = {k: v for k, v in r["status"].items() if v != 0}
    best = min(r["an_s"], r["aus_s"], r["lp_s"])
    q = best / r["dp_s"] if r["dp_s"] > 0 else float("inf")
    text = (f"Optimum {zahl(r['opt'])} (Baum-DP, Python): {sek(r['dp_s'])}. HiGHS (scipy.optimize.milp, Lücke 0): Presolve an {sek(r['an_s'])}, Presolve aus {sek(r['aus_s'])}, nur LP-Relaxierung {sek(r['lp_s'])}. "
            f"Beste Löserzeit ÷ DP = {verh(q)} (Python gegen C++, ein Baum, n = {zahl(r['n'])}).")
    if nicht:
        text += " Nicht bewiesen: " + "; ".join(f"{k}: {L.statustext(v, True)}" for k, v in nicht.items()) + "."
        return "warning", text
    if q < 1:
        return "info", text + " Hier ist der Löser schneller als die Python-DP."
    return "success", text


def verdict_alle_wurzeln(r: dict) -> tuple[str, str]:
    """Experiment 4 live: alle Wurzeln mit drei Verfahren."""
    text = (f"Alle {zahl(r['n'])} Werte „Knoten gewählt“: Umwurzeln {sek(r['um_s'])}, n-mal-DP {sek(r['naiv_s'])}, Löser {sek(r['loeser_s'])} in {zahl(r['laeufe'])} Löserläufen "
            f"(abgestimmt: nur für Knoten außerhalb der zuerst gefundenen optimalen Menge ein eigener Lauf). Löser ÷ Umwurzeln = {verh(r['loeser_s'] / r['um_s'] if r['um_s'] else float('inf'), 0)}.")
    if not r["bewiesen"]:
        return "warning", text + " Mindestens ein Lauf erreichte die Zeitgrenze, die Werte sind nicht bewiesen."
    return "success", text


def verdict_rucksack(r: dict) -> tuple[str, str]:
    """Experiment 5 live: Rucksack, DP gegen HiGHS; mit eigenem Zweig für den Fall, dass die DP gewinnt."""
    best = min(r["an_s"], r["aus_s"])
    q = best / r["dp_s"] if r["dp_s"] > 0 else float("inf")
    kopf = (f"n = {zahl(r['n'])}, C = {zahl(r['kap'])}, Optimum {zahl(r['opt'])}. Python-DP mit (max,+)-Faltungen: {sek(r['dp_s'])} ({zahl(r['faltungen'])} Faltungen); "
            f"HiGHS: Presolve an {sek(r['an_s'])}, aus {sek(r['aus_s'])}. Beste Löserzeit ÷ DP = {verh(q, 2)} (Python gegen C++, ein Baum).")
    if any(v != 0 for v in r["status"].values()):
        return "warning", kopf + " Mindestens ein Löserlauf wurde nicht bewiesen (Zeitgrenze)."
    if q < 1:
        return "info", kopf + " HiGHS ist schneller: Die Faltungen kosten etwa C² Arbeit je Aufruf, der Löser kennt die Kapazitätszeile nur als eine Ungleichung. Das gilt für diese Python-DP; eine übersetzte DP haben wir nicht gemessen."
    return "success", kopf + " Hier ist die DP schneller als HiGHS (Python-DP, gleiche Löseraufrufe)."


def tabelle_rucksack() -> list[dict]:
    out = []
    for z in lade_tabellen()["rucksack"]["zeilen"]:
        out.append({"Familie": z["familie"], "n": z["n"], "C": z["kap"], "Form": FORM_NAME[z["form"]], "Faltungen": zahl(z["faltungen"]), "DP (Median)": sek(z["dp_s"][1]),
                    "HiGHS an": sek(z["an_s"]), "HiGHS aus": sek(z["aus_s"]), "Löser ÷ DP (Median)": verh(z["loeser_zu_dp"][1], 3)})
    return out


def verdict_rucksack_tabelle() -> tuple[str, str]:
    z = lade_tabellen()["rucksack"]["zeilen"]
    schneller = [x for x in z if x["loeser_zu_dp"][1] < 1]
    anders = [x for x in z if x["loeser_zu_dp"][1] >= 1]
    q = [x["loeser_zu_dp"][1] for x in z]
    text = (f"In {len(schneller)} von {len(z)} Zellen (acht Kombinationen aus Familie, n und C, vier Baumformen, je 3 Bäume) ist HiGHS im Median schneller als die Python-DP, "
            f"die Löserzeit liegt beim {verh(min(q), 3)}- bis {verh(max(q), 2)}-Fachen der DP-Zeit. Jede Faltung der DP kostet etwa C² Arbeit, der Löser sieht die Kapazität als eine Zeile; "
            "das gilt für diese Python-DP mit einer numpy-Schleife je Faltung (Python gegen C++); eine übersetzte DP haben wir nicht gemessen.")
    if anders:
        text += " Ausnahmen: " + "; ".join(f"Familie {x['familie']}, n = {x['n']}, C = {x['kap']}, {FORM_NAME[x['form']]}" for x in anders) + "."
    return "info", text


def verdict_bp(z: dict, eingefroren: bool = False) -> tuple[str, str]:
    """Experiment 6: loopy BP gegen die Aufzählung. Nie „falsch“, immer „keine Garantie“; Kriterium genannt."""
    import bdp_bp as BP

    nicht = z["nicht_konvergiert"]
    kopplung = f"{z['kopplung']} (|J| = {str(z['j']).replace('.', ',')}" + (f", Dämpfung {str(z['daempfung']).replace('.', ',')}" if z["daempfung"] else "") + ")"
    kriterium = f"konvergiert heißt: größte Änderung einer Nachricht kleiner als 10^-10 nach höchstens {BP.MAX_DURCHLAEUFE} parallelen Durchläufen"
    if z["mittel"] is None:
        return "warning", f"{z['graph']}, {kopplung}: keiner von {z['anzahl']} Läufen konvergierte ({kriterium}). Ein Ergebnis gibt es nicht; für Belief Propagation gibt es auf Graphen mit Kreisen keine Garantie."
    text = (f"{z['graph']}, {kopplung}, n = 8: größter Fehler von P(+1) über die Knoten, im Mittel {zahl(z['mittel'], 4)}, im Maximum {zahl(z['maximum'], 4)} über {z['konvergiert']} konvergierte von {z['anzahl']} Instanzen "
            f"({kriterium}); {nicht} von {z['anzahl']} nicht konvergiert. Gemessen gegen die Aufzählung aller 256 Zustände. ")
    if z["graph"] == "Baum":
        text += "Auf dem Baum ist BP exakt (Rundungsfehler)."
        return "success", text
    text += "Auf Graphen mit Kreisen gibt es keine Garantie; die Zahlen gelten nur für diese Zellen."
    return ("warning" if nicht else "info"), text


def tabelle_bp() -> list[dict]:
    out = []
    for z in lade_tabellen()["bp"]["zeilen"]:
        out.append({"Graph": z["graph"], "Kopplung": z["kopplung"], "|J|": zahl(z["j"], 2), "Dämpfung": zahl(z["daempfung"], 1), "konvergiert": f"{z['konvergiert']} von {z['anzahl']}",
                    "mittlerer Fehler": "–" if z["mittel"] is None else zahl(z["mittel"], 4), "größter Fehler": "–" if z["maximum"] is None else zahl(z["maximum"], 4)})
    return out


def bp_zelle_tabelle(graph: str, kopplung: str, j: float, daempfung: float) -> dict | None:
    for z in lade_tabellen()["bp"]["zeilen"]:
        if (z["graph"], z["kopplung"], round(z["j"], 3), round(z["daempfung"], 3)) == (graph, kopplung, round(j, 3), round(daempfung, 3)):
            return z
    return None


# ---------------------------------------------------------------- Texte: Grenzen und Annahmen
def grenzen_markdown() -> str:
    return (
        "* **Ein Löser, eine Sprache.** Die DP ist Python (eine Schleife je Knoten, für den Rucksack eine numpy-Schleife je Faltung); der Löser ist HiGHS über `scipy.optimize.milp`. Alle Zeitverhältnisse „Löser ÷ DP“ sind Python gegen C++ "
        "und sagen nichts über eine übersetzte DP.\n"
        f"* **Zählung gegen Zeit.** n² gegen 2n Knotenbesuche gelten für jeden Baum. Die Wanduhr ist gemessen und nur für die gezeigten Formen und n ≤ 1.000; sie liegt im Median je Zelle beim {zahl(umwurzeln_spanne()[0], 1)}- bis {zahl(umwurzeln_spanne()[1], 1)}-Fachen von n/2 (Tabelle in Experiment 1) und schwankt mit der Rechnerlast.\n"
        "* **Nur drei Aufgaben.** Unabhängige Menge (Summe, Zählen, Wert und Anzahl) und Rucksack mit Konfliktbaum; die Exzentrizität erscheint nur als Gegenbeispiel in Experiment 2. Was für andere Aufgaben gilt (etwa Diameter, Mediane), ist nicht gemessen.\n"
        "* **Bäume.** Alle Bäume sind beschriftete Bäume mit Wurzel 0; die Formen stehen in „So funktioniert es“. „Zufallsbaum“ gibt es hier nicht ohne Formangabe.\n"
        "* **Belief Propagation** läuft nur im Ising-Modell mit n = 8 Knoten und höchstens 8 + 4 Kanten; Größeres ist nicht gemessen. Auf Graphen mit Kreisen gibt es keine Konvergenz- und keine Genauigkeitsgarantie.\n"
        "* **Rechner.** Zeiten gelten für den Rechner der Messung (Windows, ein Prozess, durch parallele Arbeit belastet) und ändern sich auf der Streamlit-Cloud (ein Kern, vermutlich langsamer; nicht gemessen)."
    )


def annahmen_markdown() -> str:
    return (
        "* Knotenwerte sind ganze Zahlen von 1 bis 20, Rucksack-Größen von 1 bis 5; alle Zahlen sind erfundene Daten.\n"
        "* **Beste Menge bei Gleichstand:** Bei gleichem Wert wird der Knoten nicht gewählt (Regel `f1 > f0`); bei Optima mit gleichem Wert zeigt die Menge nur eines von mehreren (die Anzahl steht in der Aufgabe „Optima mitzählen“).\n"
        "* **Löser:** `scipy.optimize.milp` mit `mip_rel_gap = 0`; ein Status 0 gilt hier nicht als Beweis, jedes Ergebnis wird gegen die DP geprüft (Orakel-Tests). Eine Zeitgrenze, die nicht eingehalten wird, steht mit ihrem Status in der Tabelle. Presolve: an, aus, und nur LP-Relaxierung als Vergleich.\n"
        "* **Zufall:** Zufalls-Seed und Baumform legen Baum, Werte und Größen fest (SplitMix64 mit eigenen Teilströmen); gleicher Zufalls-Seed, gleicher Baum.\n"
        "* **Messung:** Zeiten sind Mediane über 3 bis 20 Läufe (n-mal-DP: 3 bis 5, Umwurzeln: 15), die Verteilung über Bäume steht als Minimum und Maximum; sie ändern sich mit dem Rechner.\n"
        "* **Belief Propagation:** parallele Aktualisierung aller Nachrichten, Abbruch bei größter Änderung unter 10^-10, höchstens 500 Durchläufe; Felder normalverteilt mit Streuung 0,3; Kopplungen ferromagnetisch (alle positiv gleich) oder Spinglas (Vorzeichen zufällig)."
    )
