# Alle Wurzeln auf einmal: Baum-DP und Umwurzeln – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-baum-dp-demo.streamlit.app/)**

Stück der Baum-Linie „Struktur“ (`baeume-struktur`) in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die Demo baut auf dem Stück zur Mitte
eines Baumnetzes (`baum-zentrum-demo`, dort ist das Umwurzeln beim Median schon einmal vorgekommen) auf: Hier wird das Umwurzeln selbst zum Gegenstand. Vehikel ist die **größte unabhängige
Menge** (keine zwei benachbarten Knoten gewählt) auf einem Baum mit erfundenen Knotenwerten, dazu der **Rucksack mit Konfliktbaum**. Alle Daten sind erfunden. Der Rechenweg der Zählung
(n-mal-DP, Umwurzeln) und der Löser (HiGHS) sind eigene Gegenstände der Messung.

## Warum dieses Problem

Ein Durchlauf von den Blättern zur Wurzel (Baum-DP, f0 und f1 je Knoten) löst das Problem für den ganzen Baum. Will man für **jeden Knoten** den besten Wert wissen, wenn dieser Knoten gewählt ist,
sieht das nach n Durchläufen aus. Das **Umwurzeln** (rerooting) braucht zwei: n² gegen 2n Knotenbesuche, das Verhältnis ist n/2. Die Kernfrage der Demo: **Wann ist der zweite Durchlauf einfach,
wann braucht er Ausschluss, wann scheitert er, ist die Besuchszahl eine Prognose für die Zeit, und wo ist ein Löser trotzdem schneller?**

**Kernbotschaft (gemessen, siehe Befunde):** Die Besuchszahl n/2 folgt aus dem Aufbau beider Verfahren (Zählregel der Demo: ein Besuch = eine Berechnung der Zahlen f0, f1 eines Knotens; im Code gezählt für die genannten Fälle); die Wanduhr liegt in Python (n ≤ 1.000, fünf Baumformen) im Median je Zelle beim 1,6- bis 1,9-Fachen
davon (diese Umsetzung, dieser Rechner; die Spanne schwankt mit der Rechnerlast). Bei der Summe geht die Subtraktion; bei der größten Entfernung (Exzentrizität, ein Maximum über die Kinder) gibt es keine Subtraktion, und schließt man das Kind nicht aus, ist das Ergebnis in 118 von 200 kleinen Bäumen falsch (mindestens ein Knoten mit falscher Entfernung).
Beim Zählen mit einem als gewählt vorgegebenen Blatt bricht die Division mit 0/0 ab.
Für ein einzelnes Optimum der unabhängigen Menge ist die Python-DP im Median je Zelle 27- bis 90-mal schneller als HiGHS (Python gegen C++, Presolve an, aus und nur LP; Größenordnung und Richtung blieben in einer Wiederholung gleich, die Grenzen nicht). Beim Rucksack mit Konfliktbaum ist HiGHS in 32 von 32 Zellen im Median schneller, gegen diese Python-DP.
Belief Propagation ist dieselbe Rechnung: exakt auf Bäumen, auf Graphen mit Kreisen ohne Garantie.

## Modell

Baum mit n Knoten, **beschriftet**, Wurzel 0, Elternfeld p(i) < i, ganzzahlige Knotenwerte w von 1 bis 20. **Unabhängige Menge** S: keine zwei Knoten von S sind benachbart.

* **Abwärtsdurchlauf:** f0(u) = Σ max(f0(c), f1(c)) über die Kinder c, f1(u) = w(u) + Σ f0(c). Der beste Wert ist max(f0(0), f1(0)). Beim **Zählen** (+, ×) steht das Produkt, bei **Optima mitzählen** ein Paar (Wert, Anzahl).
* **Umwurzeln:** a1(v) = f1(p) − f0(v) + a0(p) und a0(v) = f0(p) − max(f0(v), f1(v)) + max(a0(p), a1(p)); der beste Wert mit gewähltem v ist f1(v) + a0(v). Das ist ein zweiter Durchlauf (2n Besuche).
  Die **Subtraktion** nimmt den Beitrag des Knotens v aus der Summe über die Kinder von p heraus. Beim Maximum und bei (max,+)-Faltungen geht das nicht: dort **Ausschluss** über Präfix und Suffix der Kinder.
* **Rucksack mit Konfliktbaum:** Größen 1 bis 5, Kapazität C; keine Kante darf beidseitig gewählt sein; Felder „höchstens c“ der Länge C + 1, Kinder per (max,+)-Faltung (Arbeit etwa C² je Faltung).
* **Löser:** `scipy.optimize.milp` (HiGHS) mit `mip_rel_gap = 0`; Presolve an und aus, dazu die LP-Relaxierung (bei Bäumen ganzzahlig).
* **Belief Propagation (BP):** Ising-Modell mit 8 Knoten, Spins ±1, Feld h ~ N(0; 0,3²), parallele Aktualisierung, Abbruch bei größter Änderung unter 10^-10 nach höchstens 500 Durchläufen, optional gedämpft;
  Vergleich mit der Aufzählung aller 256 Zustände.
* Formeln und Lesehilfe: Expander „📐 Mathematische Formulierung“ der App.

Baumformen (immer mit der Zählweise genannt, „Zufallsbaum“ gibt es nur mit Formangabe): **Pfad**, **Stern**, **gleichverteilt** (jeder der n^(n−2) beschrifteten Bäume gleich wahrscheinlich, Prüfer-Folge),
**rekursiv** (Knoten i hängt an einem gleichverteilt gezogenen früheren), **sternnah** (mit Wahrscheinlichkeit 0,9 an der Wurzel, sonst gleichverteilt unter den früheren) und **breit** (bis zu 8 Kinder je Knoten).
Diese sechs sind die Formen des Modells (und der Einstellung in der App); die Messungen nutzen je Experiment eine Auswahl: Wanduhr und Löser (Experimente 1, 3, 4) die **fünf Formen** Pfad, gleichverteilt, rekursiv, sternnah und breit
(ohne Stern); die Zählungen gegen die Aufzählung (Experiment 2) fünf Formen im Wechsel (gleichverteilt, rekursiv, Pfad, Stern, sternnah); der Rucksack (Experiment 5) vier (Pfad, gleichverteilt, sternnah, breit). Das Handbeispiel (6 Knoten) ist ein fester Baum.

Begriffe der Messung: Eine **Zelle** ist eine Messeinstellung (z. B. n und Baumform) mit mehreren Bäumen bzw. Instanzen; „im Median je Zelle“ heißt der Median über die Bäume der Zelle, die genannten Spannen laufen über alle Zellen.
Ein **Knoten** des Lösers ist ein Knoten des Branch-and-Bound-Baums (der Suche von HiGHS), kein Knoten des Eingabebaums. **K8** ist der vollständige Graph mit 8 Knoten (jeder Knoten mit jedem verbunden, 28 Kanten).

## Methodik

Die App zeigt oben die Aufgabe auf einem Baum (Handbeispiel mit 6 Knoten, Tabelle f0/f1, Wert je erzwungenem Knoten, gezählte Besuche), dann sechs Experimente. Schwere Messungen sind
eingefroren (`bdp_tables.json`, erzeugt von `tools/bdp_make_tables.py` mit festen Zufalls-Seeds je Zelle, `--check` rechnet die deterministischen Teile neu); leichte laufen live auf Knopfdruck mit Zeitangabe.

1. **Zwei Durchläufe statt n:** Besuche (im Code gezählt) und Wanduhr (Python) von n-mal-DP und Umwurzeln, n = 100, 300, 1.000, fünf Formen, 5 bzw. 3 Bäume je Zelle; live am eingestellten Baum.
2. **Wann geht Subtraktion?** Je Aufgabe (Summe, Maximum, Produkt, Faltung): in k von m kleinen Bäumen richtig gegen die Aufzählung aller Mengen.
3. **Ein Optimum, DP gegen HiGHS:** n = 100 bis 100.000, Presolve an, aus und nur LP; live bis n = 10.000.
4. **Alle Wurzeln:** Umwurzeln, n-mal-DP und abgestimmte Löserläufe (ein Lauf für das Optimum, dann nur für Knoten außerhalb der gefundenen optimalen Menge einer; Zähleinheit Löserläufe).
5. **Gegenfall Rucksack:** 32 Zellen (zwei Familien, n = 100 und 400, C = 30 bis 1.000, vier Formen, je 3 Bäume), DP gegen HiGHS. **Familie A:** Knotenwerte 1 bis 20, Größen 1 bis 5 (unabhängig gezogen);
   **Familie B:** Größen 10 bis 50, Wert = Größe + 10 (Wert und Größe stark gekoppelt).
6. **Belief Propagation:** 14 Zellen mit je 200 Instanzen, live 30 Instanzen.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen stehen in `tests/test_claims.py` und werden dort aus `bdp_tables.json` abgelesen, die deterministischen Zellen zusätzlich neu gerechnet. Zeiten sind Wanduhrzeiten des Rechners der Messung (Windows, ein Prozess)
und werden im Test nie als feste Zahl, nur als Ordnung geprüft. „Bäume“ sind beschriftete Bäume der genannten Form.

| Frage | Befund |
|---|---|
| Besuche (Zähleinheit Knotenbesuche) | Nach der Zählregel der Demo (ein Besuch = eine Berechnung von f0, f1 eines Knotens) n² (n-mal-DP) gegen 2n (Umwurzeln), im Code gezählt für: Handbeispiel (n = 6) 36 gegen 12; in den Tests n = 10, 40 und 120 (gleichverteilt); bei der Erzeugung der Tabellen n = 100, 300 und 1.000 in den fünf Formen der Messung (Pfad, gleichverteilt, rekursiv, sternnah, breit). Das Verhältnis n/2 folgt aus dem Aufbau. |
| Wanduhr, alle Wurzeln beim Maximum (Werte 1 bis 20) | Zeitverhältnis n-mal-DP ÷ Umwurzeln: Median je Zelle (15 Zellen: n = 100, 300, 1.000 mal fünf Formen) das 1,6- bis 1,9-Fache von n/2; je Baum das 1,1- bis 2,0-Fache. Bäume je Zelle: 5, 5 und 3. |
| Abgestimmte Löserläufe für alle Wurzeln (statt n) | 8 bis 549 Löserläufe je Baum statt n; die Löserzeit ist das 222- bis 5.771-Fache des Umwurzelns (je Baum; Größenordnung, Rechner der Messung). Werte je Knoten in allen Zellen gleich Umwurzeln und n-mal-DP. |
| Größte Entfernung (Exzentrizität): Maximum über Kinder, Kind nicht ausschließen | Ohne Ausschluss des Kindes stimmt das Ergebnis nur in 82 von 200 kleinen Bäumen (n = 3 bis 12, fünf Formen im Wechsel; die Quote hängt an dieser Baummischung), falsch in 118; „falsch“ heißt: mindestens ein Knoten mit falscher Entfernung; mit Ausschluss in 200 von 200 (gerechnet mit dem größten und zweitgrößten Wert der Geschwister). Kleinstes Gegenbeispiel: der Baum mit zwei Knoten (n = 2); die Bäume der Tabelle beginnen bei n = 3, dort ist schon der Pfad 0–1–2 ein Gegenbeispiel. |
| Summe (unabhängige Menge): Subtraktion | 400 von 400 Bäumen (n = 2 bis 12) stimmen mit der Aufzählung. Hier genügt die Subtraktion. |
| Zählen mit erzwungenem Blatt | Division: in 150 von 150 Bäumen (n = 3 bis 11) 0/0; Präfix- und Suffixprodukte stimmen in 150 von 150. |
| Rucksack: Umwurzeln mit Präfix/Suffix | Gleich der Aufzählung in 120 von 120 Bäumen (n = 2 bis 9). Das Umwurzeln braucht genau 12 (n − 1) Faltungen, in sechs Formen gezählt (n = 6: 60, n = 40: 468, n = 200: 2.388), das n-mal-DP n · 2 (n − 1): das Verhältnis ist n/6, nicht n/2; beim Handbeispiel (n = 6) 60 gegen 60 Faltungen. |
| Ein Optimum: DP gegen HiGHS | Beste Löserzeit ÷ DP-Zeit: Median je Zelle das 27- bis 90-Fache (20 Zellen: n = 100, 1.000, 10.000 mit 5 Bäumen je Form, n = 100.000 mit einem Baum je Form). Bei n = 10.000 braucht die DP 1,1 bis 1,3 ms, HiGHS (Presolve an) 31 bis 38 ms. Verglichen wird die beste von drei Löservarianten mit einer Python-DP. |
| Presolve am Pfad | Pfad mit n = 100.000, Presolve an: 43,9 s, 44,3 s und 44,3 s, Status 1 (Zeitgrenze 5 s bzw. 10 s nicht eingehalten); Presolve aus 1,5 s und 1,5 s, nur LP 1,3 s und 1,3 s. Bei n = 30.000 unauffällig (0,11 s). In 1 von 240 Löserläufen der Haupttabelle. Die Sekundenwerte sind nicht stabil (siehe Befunde und Korrekturen). |
| Rucksack mit Konfliktbaum: DP gegen HiGHS | In 32 von 32 Zellen ist HiGHS im Median schneller: Löserzeit ÷ DP-Zeit das 0,003- bis 0,43-Fache (je Baum höchstens 0,79); gegen diese Python-DP. Familie A, n = 100: 198 Faltungen je DP-Lauf (ein Durchlauf von unten nach oben; Familien siehe Methodik, Punkt 5). HiGHS (Presolve an) braucht in 32 von 32 Zellen höchstens einen Knoten des Branch-and-Bound-Baums (Maximum über die 3 Bäume). |
| BP auf dem Baum | Größter Fehler von P(+1) in 200 Instanzen je Zelle höchstens 1,6 · 10^-15 (drei Zellen, ferromagnetisch und Spinglas, \|J\| 0,8 bis 1,5). |
| BP, Kreis (8 Knoten) | Ferromagnetisch \|J\| = 0,35: mittlerer Fehler 0,00004; \|J\| = 1,2: 0,059. Ohne Felder exakt 0,5 (Test). |
| BP, Baum + Kanten | Baum + 1 Kante (\|J\| = 0,8): 0,055; Baum + 4 Kanten: 0,255. |
| BP, K8 (vollständiger Graph mit 8 Knoten) | Ferromagnetisch \|J\| = 0,1: 0,013; \|J\| = 0,2: 0,205. |
| BP, Spinglas | Baum + 4 Kanten (\|J\| = 1,2): 155 von 200 nicht konvergiert, gedämpft (0,5) 146; K8 (\|J\| = 0,5): 156 von 200, gedämpft (0,5) 121. |

### Befunde und Korrekturen

Die Vormessungen der Planung (andere Zufalls-Seeds, anderer Löser-Aufbau, `highspy`) und die gebaute Demo stimmen nicht in allem überein; die Demo zeigt die Zahlen der gebauten Fassung mit `scipy.optimize.milp`.

* **Wanduhr, alle Wurzeln:** Die Planung nannte das 1,1- bis 1,9-Fache von n/2 je Baum; gemessen sind es je Baum das 1,1- bis 2,0-Fache, im Median je Zelle das 1,6- bis 1,9-Fache. Die Besuchszahl ist für diese Python-Umsetzung eine brauchbare, aber etwa zweimal zu kleine Prognose (die Wanduhr ist rechnerabhängig, siehe Ehrliche Grenzen).
* **Presolve-Anomalie:** Die Planung beobachtete sie „in zwei Läufen“ an einem Baum (53,2 s, Status 1). Hier: Pfad n = 100.000 in drei Läufen mit zwei Wertezuordnungen (43,9 bis 44,3 s). Die Zeit unterscheidet sich von der Planung; der Befund bleibt auf den Pfad beschränkt, die Ursache ist nicht untersucht. Eine Wiederholung derselben Messung auf einem durch andere Prozesse belasteten Rechner ergab für den Pfad mit n = 100.000 und Presolve an 51,2 s und 78,6 s (die Zelle der Haupttabelle 111,3 s), jedes Mal Status 1 trotz Zeitgrenze; Presolve aus 1,9 s, nur LP 1,5 bis 1,6 s, n = 30.000 mit Presolve an 0,12 s. Die Erscheinung ist reproduziert, die Sekundenwerte sind es nicht.
* **Faltungen:** genau 12 (n − 1) in dieser Umsetzung, das sind 11,8 je Knoten bei n = 60 wie in der Planung (eine frühere Messung zählte 7,99: das hängt an der Umsetzung, hier Ausschluss je Kind über Präfix und Suffix). Dadurch ist das Verhältnis zum n-mal-DP genau n/6; die Planung nannte es nicht.
* **Rucksack, erster Knoten:** Die Planung zählte 29 von 32 Zellen im ersten Knoten (Maximum über beide Presolve-Einstellungen); hier braucht HiGHS mit Presolve an in allen 32 Zellen höchstens einen Knoten, Presolve aus wurde in dieser Zählung nicht erfasst.
* **BP, Dämpfung:** K8 Spinglas: 156 von 200 nicht konvergiert ungedämpft, 121 gedämpft (Planung: 159 von 200 und 57 %); Baum + 4 Kanten: 155 und 146 (Planung 163 und 154). Die Dämpfung 0,5 hilft in diesen Zellen etwas, beseitigt das Problem aber nicht; andere Dämpfungen und andere Toleranzen sind nicht gemessen.
* **Rucksack:** In allen 32 Zellen gewinnt HiGHS im Median, auch im Maximum über die drei Bäume einer Zelle (0,79; Planung höchstens 0,76); die Reserve je Baum ist knapp (in einer Wiederholung unter anderer Last lag das Maximum je Baum bei 0,99). Das gilt für diese Python-DP (eine numpy-Schleife je Faltung), nicht für eine übersetzte DP.
* **Gestrichen:** Der Satz „Die Zählung n/2 sagt nichts über die Sprache“ steht nicht mehr da: n/2 ist die Besuchszahl, die Sprache (Python) steckt im Zeitverhältnis.

## Ehrliche Grenzen

* **Python gegen C++:** Alle Verhältnisse „Löser ÷ DP“ vergleichen eine Python-DP mit HiGHS. Eine übersetzte DP haben wir nicht gemessen; sie würde den Rucksack-Befund ändern können.
* **Nur drei Aufgaben:** unabhängige Menge (Summe, Zählen, Wert und Anzahl) und Rucksack mit Konfliktbaum; die Exzentrizität erscheint nur als Gegenbeispiel. Was für andere Aufgaben gilt, ist nicht gemessen.
* **Bäume:** fünf bis sechs Formen, n ≤ 1.000 (Wanduhr) bzw. n ≤ 100.000 (Löser); größere Bäume und echte Baumdaten nicht.
* **Belief Propagation:** nur das Ising-Modell mit 8 Knoten; auf Graphen mit Kreisen gibt es keine Garantie, die Zahlen gelten für die 14 Zellen.
* **Zeiten** gelten für den Rechner der Messung; auf der Streamlit-Cloud (ein Kern) sind sie langsamer, nicht gemessen. HiGHS-Threads sind über `scipy.optimize.milp` nicht einstellbar.
* **Wiederholung unter anderer Last:** Dieselben Zufalls-Seeds auf einem durch andere Prozesse belasteten Rechner ergaben: Wanduhr-Verhältnis im Median je Zelle das 1,4- bis 1,9-Fache von n/2, je Baum das 1,1- bis 2,7-Fache; Löser ÷ DP im Median je Zelle das 28- bis 109-Fache, bei n = 10.000 DP 1,1 bis 1,5 ms und HiGHS 35 bis 46 ms; Löserzeit ÷ Umwurzeln 248 bis 5.608; Rucksack im Median 0,003 bis 0,53, je Baum höchstens 0,99. Richtung und Größenordnung blieben, die genauen Grenzen der Spannen nicht. Die Spannen der Befunde sind Messwerte eines Laufs, keine Garantie.
* **Literatur:** Das Umwurzeln (Folklore der Wettbewerbsprogrammierung) und Belief Propagation (Pearl 1982) sind Angaben aus dem Gedächtnis des Autors und nicht an den Quellen geprüft; ob „Umwurzeln“ als deutscher Begriff über die Wettbewerbsprogrammierung hinaus üblich ist, ist ebenfalls nicht geprüft; die Demo behauptet keine Neuheit.

## Verifikation

326 Tests. Orakel und Handwerte sind unabhängig vom Code der App (`tests/referenz.py`: Aufzählung aller Mengen, Fibonacci-Zahlen, Exzentrizität per Breitensuche, Ising-Aufzählung).

- **Kern:** Handbeispiel (6 Knoten) von Hand, Randfälle n = 1, 2, Stern, Pfad; Abwärtsdurchlauf, Umwurzeln, Semiringe, Rucksack gegen die Aufzählung (`tests/test_algorithm.py`).
- **Orakel:** `scipy.optimize.milp` gegen die DP auf 40 Bäumen, LP-Relaxierung ganzzahlig, Dreieck-LP 1,5; alle Wurzeln gegen Löserläufe; Rucksack gegen den Löser; Statustexte; BP in Brüchen mit drei Zuständen; BP gleich Umwurzeln mit (+, ×); Ising-BP exakt auf Bäumen; Kreis ohne Felder genau 0,5 (`tests/test_oracle_baum_dp.py`).
- **Bäume und Zufall:** Prüfer-Folge (Handwert), alle Formen, SplitMix64 gegen Referenzwerte (`tests/test_baeume.py`).
- **Verdikte:** jede Zahl und jede Verzweigung an von Hand gesetzten Zeilen, auch der Zweig „die DP gewinnt“ (`tests/test_verdicts.py`).
- **Behauptungen:** jede Zahl dieser README gegen `bdp_tables.json`, Neu-Rechnen der deterministischen Zellen (`tests/test_claims.py`, `tests/test_tables.py`).
- **Presets:** vollständig, Werte in den Grenzen, Standard-Preset gleich Standardeinstellung, jedes Preset zeigt, was seine Hilfe sagt.
- **Oberfläche:** AppTest (jeder Button, jeder Regler an beiden Grenzen, jede Aufgabe mit jeder Form, Randwerte, Permalink), Footer, Layout (Schnellstart oben, fester Kopf, aktives Preset hervorgehoben), Laufzeit-Importe, `modul_frisch`.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `bdp_baeume.py` | Baumformen (Prüfer, rekursiv, sternnah, Pfad, Stern, breit), Hilfen |
| `bdp_bp.py` | Belief Propagation (Ising, Baum und Graph mit Kreisen), Aufzählung |
| `bdp_constants.py` | Regler-Grenzen, feste Annahmen, Farben, Presets |
| `bdp_evaluation.py` | Instanz, Analyse, Tabellen, Verdikte |
| `bdp_exzentrizitaet.py` | Exzentrizität per Umwurzeln mit und ohne Ausschluss (Gegenbeispiel) |
| `bdp_layout.py` | Fester Kopf (Stylesheet) |
| `bdp_loeser.py` | `scipy.optimize.milp`: unabhängige Menge, alle Wurzeln, Rucksack |
| `bdp_messung.py` | Live-Messungen der Experimente |
| `bdp_mis.py` | unabhängige Menge: DP, n-mal-DP, Umwurzeln |
| `bdp_presets.py` | Permalink, Presets (Schnellstart in der Seitenleiste), Zufalls-Seed-Button |
| `bdp_pruefer.py` | Prüfer-Folge zu Baum (eigene Kopie) |
| `bdp_rng.py` | SplitMix64 (Kopie der Vorlage, plattformfest) |
| `bdp_rucksack.py` | Rucksack mit Konfliktbaum, (max,+)-Faltung |
| `bdp_semiring.py` | Halbringe (Zählen, Maximum, Paare), alle Wurzeln, Division |
| `bdp_tables.json` | eingefrorene Tabellen |
| `bdp_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `modul_frisch.py` | lädt Hilfsmodule nach einem Update neu |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `tools/bdp_make_tables.py` | erzeugt `bdp_tables.json` (`--only`, `--check`) |
| `tests/` | Handwerte, Orakel, Behauptungen, Verdikte, Presets, Layout, AppTest, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* **Eine übersetzte DP** als fairer Gegner von HiGHS: die Wanduhr mischt Sprache und Verfahren.
* **Eigene Bäume eingeben** und PDF-Export.
* **Kürzeste Wege, Durchmesser, Mediane** als weitere Umwurzel-Aufgaben.
* **Größere Graphen für Belief Propagation** und andere Modelle als Ising.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
