"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

Komplexität am Regler-Maximum (DEMO-PLAYBOOK §1c):
  n = 1000, Hauptansicht Unabhängige Menge: O(n) Besuche; Experiment 1 „Zwei Durchläufe“: n-mal-DP O(n²) = 10^6 Besuche (etwa 0,3 s, Wanduhr gemessen) nur auf Knopfdruck;
  Rucksack: je Faltung O(C²) Arbeit (C + 1 numpy-Aufrufe), 2(n − 1) Faltungen im Abwärtsdurchlauf, mit Umwurzeln etwa 12 n: live nur n ≤ 200, C ≤ 300;
  Löser live bis n = 10^4 (HiGHS etwa 0,05 s), n = 10^5 nur eingefroren; BP: 256 Zustände je Instanz, 30 Instanzen live."""

# ---- Netz
FORMEN = ("Handbeispiel", "Pfad", "Stern", "gleichverteilt", "rekursiv", "sternnah", "breit")
HANDBEISPIEL = "Handbeispiel"
HANDBEISPIEL_N = 6
N_MIN, N_MAX = 2, 1000
DEFAULT_FORM, DEFAULT_N = HANDBEISPIEL, HANDBEISPIEL_N
SEED_MAX, DEFAULT_SEED = 999999, 35
WERT_MAX = 20  # Knotenwerte ganzzahlig 1..20
GROESSE_MAX = 5  # Rucksack: Größen 1..5
ZEICHNEN_MAX = 40  # bis dahin wird der Baum gezeichnet und je Knoten eine Zeile gezeigt
TABELLE_MAX = 60  # Zeilen der Knotentabelle

# ---- Aufgabe und Rechner
AUFGABEN = (
    "Unabhängige Menge: Maximum (max, +)",
    "Unabhängige Menge: Zählen (+, ×)",
    "Unabhängige Menge: Optima mitzählen (Wert, Anzahl)",
    "Rucksack mit Konfliktbaum",
)
DEFAULT_AUFGABE = AUFGABEN[0]
AUFGABE_SEMIRING = {AUFGABEN[0]: "maximum", AUFGABEN[1]: "zaehlen", AUFGABEN[2]: "paar"}
KAP_MIN, KAP_MAX, DEFAULT_KAP = 0, 300, 30
RUCKSACK_N_MAX = 200  # live nur bis dahin (Faltungen)

# ---- Zeitmessungen auf Knopfdruck
WDH_ZEIT = 5  # Wiederholungen n-mal-DP (n <= 300), darüber 3
WDH_ZEIT_GROSS = 3
ZEIT_N_GROSS = 300
LOESER_N_MAX = 10000  # Experiment „DP gegen Löser“ live
LOESER_N_OPTIONEN = (100, 300, 1000, 3000, 10000)
LOESER_ZEITGRENZE = 5.0  # Sekunden je Löseraufruf (live)
ALLE_WURZELN_N_MAX = 300  # n Löserläufe live
ALLE_WURZELN_ZEITGRENZE = 10.0

# ---- Belief Propagation
BP_GRAPHEN = ("Baum", "Baum + 1 Kante", "Baum + 4 Kanten", "Kreis", "K8")
BP_KOPPLUNGEN = ("ferromagnetisch", "Spinglas")
BP_J_MIN, BP_J_MAX, DEFAULT_BP_J = 0.1, 1.5, 0.8
BP_DAEMPFUNG_MAX = 0.9
DEFAULT_BP_GRAPH, DEFAULT_BP_KOPPLUNG, DEFAULT_BP_DAEMPFUNG = "Baum", "ferromagnetisch", 0.0
BP_LIVE_INSTANZEN = 30
BP_SEED_FAKTOR = 1000  # Instanz i hat den Zufalls-Seed seed * BP_SEED_FAKTOR + i

# ---- Farben (Seite, hell und dunkel lesbar)
COLOR_GEWAEHLT = "#2F6B65"
COLOR_ANDERE = "rgba(150,150,150,0.55)"
COLOR_LINIE = "#4c78a8"
COLOR_ROT = "#c0504d"
COLOR_GELB = "#d9a441"

PRESETS = {
    "Handbeispiel (6 Knoten)": {"form": HANDBEISPIEL, "n": HANDBEISPIEL_N, "seed": DEFAULT_SEED, "aufgabe": AUFGABEN[0], "kap": DEFAULT_KAP,
                                "bp_graph": DEFAULT_BP_GRAPH, "bp_j": DEFAULT_BP_J, "bp_kopplung": DEFAULT_BP_KOPPLUNG, "bp_daempfung": DEFAULT_BP_DAEMPFUNG},
    "Pfad: alle Wurzeln, n = 300": {"form": "Pfad", "n": 300, "seed": DEFAULT_SEED, "aufgabe": AUFGABEN[0], "kap": DEFAULT_KAP,
                                    "bp_graph": DEFAULT_BP_GRAPH, "bp_j": DEFAULT_BP_J, "bp_kopplung": DEFAULT_BP_KOPPLUNG, "bp_daempfung": DEFAULT_BP_DAEMPFUNG},
    "Stern: Division scheitert": {"form": "Stern", "n": 8, "seed": DEFAULT_SEED, "aufgabe": AUFGABEN[1], "kap": DEFAULT_KAP,
                                  "bp_graph": DEFAULT_BP_GRAPH, "bp_j": DEFAULT_BP_J, "bp_kopplung": DEFAULT_BP_KOPPLUNG, "bp_daempfung": DEFAULT_BP_DAEMPFUNG},
    "Rucksack mit C = 30": {"form": "gleichverteilt", "n": 40, "seed": DEFAULT_SEED, "aufgabe": AUFGABEN[3], "kap": 30,
                            "bp_graph": DEFAULT_BP_GRAPH, "bp_j": DEFAULT_BP_J, "bp_kopplung": DEFAULT_BP_KOPPLUNG, "bp_daempfung": DEFAULT_BP_DAEMPFUNG},
    "Baum + 4 Kanten (Belief Propagation)": {"form": "gleichverteilt", "n": 40, "seed": DEFAULT_SEED, "aufgabe": AUFGABEN[0], "kap": DEFAULT_KAP,
                                             "bp_graph": "Baum + 4 Kanten", "bp_j": DEFAULT_BP_J, "bp_kopplung": "ferromagnetisch", "bp_daempfung": DEFAULT_BP_DAEMPFUNG},
    "Ohne Effekt: n = 2": {"form": "gleichverteilt", "n": 2, "seed": DEFAULT_SEED, "aufgabe": AUFGABEN[0], "kap": DEFAULT_KAP,
                           "bp_graph": DEFAULT_BP_GRAPH, "bp_j": DEFAULT_BP_J, "bp_kopplung": DEFAULT_BP_KOPPLUNG, "bp_daempfung": DEFAULT_BP_DAEMPFUNG},
}
PRESET_HELP = {
    "Handbeispiel (6 Knoten)": "Der Baum mit Kanten 0–1, 0–2, 1–3, 1–4, 2–5 und den Werten 5, 4, 3, 2, 6, 7: von Hand nachzurechnen. Optimum 20 mit den Knoten 0, 3, 4, 5. Baum und Werte sind fest.",
    "Pfad: alle Wurzeln, n = 300": "Ein Pfad mit 300 Knoten: der Wert „v gewählt“ für alle 300 Knoten kostet mit Umwurzeln zwei Durchläufe statt 300. Die Zeiten misst Experiment 1 auf Knopfdruck.",
    "Stern: Division scheitert": "Ein Stern mit 8 Knoten, Aufgabe Zählen: Ist ein Blatt als gewählt vorgegeben, bricht das Umwurzeln mit Division (0 durch 0); Präfix- und Suffixprodukte rechnen richtig.",
    "Rucksack mit C = 30": "40 Knoten mit Werten 1 bis 20 und Größen 1 bis 5, Kapazität 30, gleichverteilter Baum: der Rucksack mit Konfliktbaum (je Kante höchstens ein Ende). Experiment 5 stellt DP und HiGHS gegenüber.",
    "Baum + 4 Kanten (Belief Propagation)": "Belief Propagation im Ising-Modell mit 8 Knoten: ein Baum mit vier Zusatzkanten, ferromagnetisch. Experiment 6 zeigt den Fehler gegen die Aufzählung.",
    "Ohne Effekt: n = 2": "Zwei Knoten: n/2 = 1, das Umwurzeln spart nichts (n² = 4 Besuche beim n-mal-DP gegen 2n = 4 beim Umwurzeln, Verhältnis 1).",
}
PRESET_ZIEL = {
    "Handbeispiel (6 Knoten)": "Hauptansicht unten (Tabelle, Baum, Wert je erzwungenem Knoten).",
    "Pfad: alle Wurzeln, n = 300": "Experiment 1 „Zwei Durchläufe statt n“ (Zeiten per Knopf).",
    "Stern: Division scheitert": "Hauptansicht unten (Block „Division gegen Präfix und Suffix“) und Experiment 2.",
    "Rucksack mit C = 30": "Hauptansicht unten (Aufgabe Rucksack) und Experiment 5.",
    "Baum + 4 Kanten (Belief Propagation)": "Experiment 6 „Belief Propagation“.",
    "Ohne Effekt: n = 2": "Hauptansicht und Experiment 1 (Verhältnis n/2 = 1).",
}
