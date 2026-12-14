"""Alle Wurzeln auf einmal: Baum-DP und Umwurzeln - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Alle Daten sind erfunden. Aufbau nach DEMO-PLAYBOOK §2: fester Kopf, Schnellstart in der Seitenleiste, Experimente mit Verdikt, Grenzen, Formeln.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import modul_frisch

modul_frisch.aktualisieren(__file__)  # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import bdp_baeume as B
import bdp_constants as C
import bdp_evaluation as EV
import bdp_messung as ME
import bdp_visualization as V
from bdp_layout import dunkles_design, kopf_css
from bdp_presets import (
    aktives_preset,
    bounds,
    form_geaendert,
    handbeispiel_verlassen,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from bdp_rng import SplitMix64

modul_frisch.aktualisieren(__file__)  # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Alle Wurzeln auf einmal – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _analysis(settings):
    return EV.analyse(settings)


@st.cache_data(show_spinner=False)
def _gegenbeispiel():
    return EV.kleinstes_gegenbeispiel()


def _messung_zeigen(schluessel, aktuell, verdict_fn):
    """Letzte Live-Messung eines Experiments zeigen, wenn sie zum aktuellen Stand der Regler gehört; sonst Hinweis."""
    gespeichert = st.session_state.get(schluessel)
    if gespeichert is None:
        return False
    if gespeichert[0] != aktuell:
        st.caption("Die letzte Messung gehört zu anderen Einstellungen; zum Aktualisieren den Knopf erneut drücken.")
        return False
    kind, text = verdict_fn(gespeichert[1])
    getattr(st, kind)(text)
    return True


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in bdp_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🌳 Alle Wurzeln auf einmal: Baum-DP und Umwurzeln")
st.markdown(
    """
Die **dynamische Programmierung auf einem Baum** (Baum-DP) löst die **größte unabhängige Menge** (keine zwei benachbarten Knoten gewählt) in einem Durchlauf von den Blättern zur Wurzel.
Das **Umwurzeln** (rerooting) liefert den besten Wert, wenn Knoten *v* gewählt sein muss, **für alle *n* Knoten** in zwei Durchläufen statt *n*: **2n gegen n² Knotenbesuche**, das Verhältnis ist n/2.
Die Demo prüft, **wann der zweite Durchlauf einfach ist (Subtraktion, Summe), wann er Ausschluss braucht (Präfix und Suffix) und wo er scheitert (Division durch 0)**, ob die Besuchszahl die
Wanduhr prognostiziert, wo ein Löser (HiGHS) dennoch schneller ist (Rucksack mit Konfliktbaum) und wo dieselbe Rechnung auf Graphen mit Kreisen (Belief Propagation) keine Garantie mehr hat.

Alle Daten sind erfunden; Bäume sind **beschriftete Bäume mit Wurzel 0** (Zählweise je Baumform unten), keine Aussage über echte Netze und keine Beratung. Eine Kurzfassung ohne Formeln öffnet „💬 In einfachen Worten“. Weiter unten: die **🔬 Experimente**
(zwei Durchläufe statt n, wann geht Subtraktion, DP gegen Löser, alle Wurzeln, Rucksack, Belief Propagation), **🚧 Wo die Annahmen enden**, **⚠️ Annahmen, Grenzen und bekannte Probleme**
und **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/baum-dp-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Stellen Sie sich ein Organigramm vor, in dem eine möglichst wertvolle Runde gewählt werden soll, in der niemand direkt Vorgesetzte oder Untergebene einer anderen Person der Runde ist. Ein Durchlauf von unten nach oben löst das für die ganze Firma. Will man für **jede** Person wissen, wie gut die beste Runde ist, wenn sie dabei sein muss, scheint man für jede Person neu rechnen zu müssen. Das **Umwurzeln** spart das: Ein zweiter Durchlauf von oben nach unten reicht, weil jede Person erfährt, was der Rest der Firma beiträgt. Dafür muss man einen Beitrag wieder herausnehmen. Bei Summen geht das durch Abziehen, beim Maximum nur mit Zusatzaufwand (die zwei größten Werte, Präfix und Suffix), und beim Zählen scheitert eine Division durch null.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/baum-dp-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert das Umwurzeln", expanded=True):
    st.markdown(
        """
1. **Abwärtsdurchlauf (Baum-DP).** Für jeden Knoten *u* zwei Zahlen: *f0(u)* = bester Wert im Teilbaum von *u*, wenn *u* nicht gewählt ist, *f1(u)* = bester Wert, wenn *u* gewählt ist. Es gilt
   *f1(u)* = Wert von *u* + Summe der *f0* der Kinder, *f0(u)* = Summe der Maxima aus *f0* und *f1* der Kinder. Besucht werden die Knoten von den Blättern zur Wurzel: *n* Knotenbesuche.
2. **Umwurzeln (rerooting, Aufwärtsdurchlauf).** Für jeden Knoten *v* gibt *a1(v)* an, was der Rest des Baums außerhalb des Teilbaums von *v* beiträgt, wenn *v* gewählt ist, und *a0(v)* für „*v* nicht gewählt“.
   Der Wert „*v* gewählt“ ist dann *f1(v)* + *a0(v)*. Der Beitrag des Elternknotens *p* an *v* enthält die Beiträge aller **anderen** Kinder von *p* (die Geschwister) und den von *p* nach oben.
   Zwei Durchläufe, zusammen **2n Besuche** (im Code gezählt), statt *n* Abwärtsdurchläufe mit je *n* Besuchen, also **n² Besuche** (n-mal-DP): das Verhältnis ist **n/2**.
3. **Die Geschwister ausschließen: Subtraktion, Ausschluss, Division.** Bei der **Summe** (unabhängige Menge mit Werten) lässt sich der Beitrag eines Kindes vom Gesamtbeitrag **subtrahieren**.
   Bei einem **Maximum** (größte Entfernung, Exzentrizität) geht das nicht: Man braucht die **beste und zweitbeste** Zahl oder **Präfix- und Suffixwerte** („alle Kinder links von *v*“ und „alle rechts“).
   Beim **Zählen** (Produkt der Beiträge) bräche eine **Division** durch den Beitrag 0 ab, sobald ein Kind erzwungen ist; Präfix- und Suffixprodukte brauchen keine Division.
   Der **Rucksack mit Konfliktbaum** verknüpft Kinder per **(max,+)-Faltung** (zwei Felder „höchstens *c* Kapazität“ ergeben ein Feld; Arbeit etwa *C*² je Faltung), die nicht umkehrbar ist: dort sind Präfix- und Suffixfaltungen nötig.
4. **Dieselbe Rechnung für mehrere Aufgaben.** Ersetzt man (+, ×) durch (max, +), bekommt man den besten Wert statt der Anzahl; mit Paaren *(Wert, Anzahl)* beides zugleich. Man nennt das einen **Halbring** (Semiring); die Gerüste der drei Aufgaben
   (Zählen, Maximum, Optima mitzählen) sind derselbe Code mit anderen Rechenoperationen.
5. **Die Zählung ist keine Zeit.** n² gegen 2n sind Besuche; die Wanduhr misst Experiment 1 (Python, n ≤ 1.000). Ein Löser (**HiGHS** über `scipy.optimize.milp`, **Presolve** = Vereinfachen vor dem Lösen, ein- oder ausgeschaltet)
   braucht pro Optimum ein Vielfaches der DP-Zeit; beim Rucksack ist er dagegen im Median schneller (Experimente 3 und 5; Python gegen C++).
6. **Belief Propagation (BP).** Nachrichten zwischen Knoten berechnen Randverteilungen. Auf einem **Baum** ist das exakt (dieselbe Rechnung wie das Umwurzeln mit (+, ×)); auf einem Graphen mit Kreisen
   gibt es **keine Garantie** (Experiment 6, Ising-Modell mit 8 Knoten).

**Baumformen** (immer mit Zählweise genannt): **Pfad**, **Stern** (alle an der Wurzel), **gleichverteilt** (jeder der n^(n−2) beschrifteten Bäume gleich wahrscheinlich, per Prüfer-Folge), **rekursiv** (Knoten *i* hängt an einem
gleichverteilt gezogenen früheren Knoten), **sternnah** (mit Wahrscheinlichkeit 0,9 an der Wurzel, sonst gleichverteilt unter den früheren) und **breit** (bis zu 8 Kinder je Knoten). „Zufallsbaum“ meint hier keine dieser Formen allein.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Baum**")
    form = st.selectbox("Baumform", C.FORMEN, key="form_select", on_change=form_geaendert,
                        help="Handbeispiel: 6 Knoten, fester Baum und feste Werte (von Hand nachzurechnen). Pfad, Stern: feste Formen. Gleichverteilt: unter allen beschrifteten Bäumen gleichverteilt (Prüfer-Folge). "
                             "Rekursiv: jeder Knoten hängt an einem früheren. Sternnah: mit Wahrscheinlichkeit 0,9 an der Wurzel, sonst gleichverteilt unter den früheren. Breit: bis zu 8 Kinder je Knoten.")
    n = st.slider("Knoten n", *bounds("n_slider"), key="n_slider", on_change=handbeispiel_verlassen,
                  help="Zahl der Knoten. Bis 1.000 live in der Hauptansicht; das Handbeispiel hat immer 6 Knoten (eine Änderung wechselt auf „gleichverteilt“).")
    seed = st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1, on_change=handbeispiel_verlassen,
                           help="Legt Baum, Werte und Größen fest (getrennte Zufallsströme). Beim Handbeispiel wechselt eine Änderung auf „gleichverteilt“.")
    st.button("🎲 Neuen Baum würfeln", width="stretch", on_click=randomize_seed)
    st.markdown("**Aufgabe**")
    aufgabe = st.selectbox("Aufgabe", C.AUFGABEN, key="aufgabe_select",
                           help="Maximum: größter Wert einer unabhängigen Menge, (max, +). Zählen: Zahl der unabhängigen Mengen, (+, ×). Optima mitzählen: Paare (Wert, Anzahl der optimalen Mengen). "
                                "Rucksack: zusätzlich Größen und Kapazität C.")
    kap = st.slider("Kapazität C (Rucksack)", *bounds("kap_slider"), key="kap_slider",
                    help="Gesamtgröße der gewählten Knoten höchstens C. Wirkt in der Aufgabe Rucksack und in Experiment 5. Rucksack live bis n = 200.")

sync_query_params({
    "form_select": form, "n_slider": int(n), "seed_input": int(seed), "aufgabe_select": aufgabe, "kap_slider": int(kap),
    "bp_graph_select": st.session_state["bp_graph_select"], "bp_j_slider": st.session_state["bp_j_slider"],
    "bp_kopplung_radio": st.session_state["bp_kopplung_radio"], "bp_daempfung_slider": st.session_state["bp_daempfung_slider"],
})

akt = aktives_preset()
if akt in C.PRESET_ZIEL:
    st.caption(f"Schnellstart „{akt}“: {C.PRESET_ZIEL[akt]}")

settings = EV.Settings(form, int(n), int(seed), aufgabe, int(kap))
a = _analysis(settings)
inst = a["inst"]
exp_form = form if form != C.HANDBEISPIEL else "gleichverteilt"
stand = (inst.form, inst.n, int(seed), int(kap))  # Schlüssel für Live-Messungen

# --- Hauptansicht --------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Die Aufgabe auf einem Baum")
if a["art"] == "rucksack":
    if a.get("zu_gross"):
        kind, text = EV.verdict_rucksack_haupt(a)
        getattr(st, kind)(text)
    else:
        m1, m2, m3 = st.columns(3)
        m1.metric("Bester Wert (Rucksack)", EV.zahl(a["opt"]), delta=f"Kapazität C = {a['kap']}", delta_color="off")
        m2.metric("Faltungen: Umwurzeln", EV.zahl(a["faltungen_um"]), delta=f"n-mal-DP: {EV.zahl(a['faltungen_naiv'])}", delta_color="off")
        m3.metric("Faltungen: ein Abwärtsdurchlauf", EV.zahl(a["faltungen_ab"]), delta="2 je Kante", delta_color="off")
else:
    b = a["besuche"]
    m1, m2, m3 = st.columns(3)
    if a["art"] == "maximum":
        m1.metric("Bester Wert (unabhängige Menge)", EV.zahl(a["wurzel"]), delta=f"gewählt: {EV.menge_text(a['menge'])}", delta_color="off")
    elif a["art"] == "zaehlen":
        m1.metric("Unabhängige Mengen insgesamt", EV.grosse_zahl(a["wurzel"]), delta="Anzahl, leere Menge eingeschlossen", delta_color="off")
    else:
        m1.metric("(Bester Wert, Anzahl der Optima)", f"({EV.zahl(a['wurzel'][0])}, {EV.grosse_zahl(a['wurzel'][1])})", delta="Paar (Wert, Anzahl)", delta_color="off")
    m2.metric("Besuche: Umwurzeln", EV.zahl(b["um"]), delta="2n, im Code gezählt", delta_color="off")
    m3.metric("Besuche: n-mal-DP", EV.zahl(b["naiv"]), delta="n²" + (", im Code gezählt" if b["gezaehlt"] else ", nach der Formel"), delta_color="off")
if not a.get("zu_gross"):
    if inst.n <= C.ZEICHNEN_MAX:
        fig = V.build_baum(inst.par, EV.hover_baum(a), hervorgehoben=a.get("menge", ()), farbwerte=EV.farbwerte(a),
                           farbtitel="Anteil" if a["art"] == "zaehlen" else "Wert", beschriftung=[str(i) for i in range(inst.n)])
        st.plotly_chart(fig, width="stretch", key="main_chart")
        if a["art"] == "maximum":
            bild = "Baum mit Wurzel 0 oben (Tiefe senkrecht). Grün: die gezeigte beste unabhängige Menge (bei Gleichstand wird der Knoten nicht gewählt)."
        elif a["art"] == "zaehlen":
            bild = "Baum mit Wurzel 0 oben. Farbe: Anteil der unabhängigen Mengen, die den Knoten enthalten."
        elif a["art"] == "rucksack":
            bild = "Baum mit Wurzel 0 oben. Farbe: bester Wert, wenn der Knoten gewählt ist (hell: passt nicht oder wenig)."
        else:
            bild = "Baum mit Wurzel 0 oben (Tiefe senkrecht)."
        st.caption(bild)
    else:
        st.caption(f"Ab {C.ZEICHNEN_MAX + 1} Knoten wird der Baum nicht gezeichnet; die Tabelle zeigt die ersten {C.TABELLE_MAX} Knoten.")
    st.dataframe(EV.tabelle_haupt(a), hide_index=True, width="stretch")
    if inst.n > C.TABELLE_MAX:
        st.caption(f"Gezeigt: die ersten {C.TABELLE_MAX} von {EV.zahl(inst.n)} Knoten.")
    if a["art"] == "rucksack":
        kind, text = EV.verdict_rucksack_haupt(a)
    else:
        kind, text = EV.verdict_besuche(inst.n, a["besuche"]["naiv"], a["besuche"]["um"], a["besuche"]["gezaehlt"])
    st.markdown("## ❓ Kernfrage: Wie viel spart das Umwurzeln?")
    getattr(st, kind)(text)
    st.caption(f"Gilt für diesen Baum ({inst.form}, n = {EV.zahl(inst.n)}); die Besuchszahlen folgen aus dem Aufbau, die Zeit misst Experiment 1.")
    if a["art"] == "zaehlen":
        st.markdown("**Division gegen Präfix und Suffix**, wenn ein Blatt als gewählt vorgegeben ist")
        kind, text = EV.verdict_division(a["division"])
        getattr(st, kind)(text)
        if a["division"] is not None:
            st.dataframe(EV.tabelle_division(a["division"], inst), hide_index=True, width="stretch")

st.markdown("---")

# --- Experiment 1: Zwei Durchläufe statt n ---------------------------------------------------------------------------------------------------

tab = EV.lade_tabellen()
st.subheader("🔬 Zwei Durchläufe statt n: Besuche und Wanduhr")
st.caption(
    "Alle Wurzeln beim Maximum der unabhängigen Menge (Werte 1 bis 20): n-mal-DP (n Abwärtsdurchläufe) gegen Umwurzeln. Die **Besuche** (Zähleinheit Knotenbesuche) sind n² gegen 2n, im Code gezählt; die **Wanduhr** "
    "(Sekunden, Python) misst, ob die Zählung eine Prognose ist. Eingefroren: Median über 5 Bäume (n = 100, 300) bzw. 3 Bäume (n = 1.000) je Form; Erzeuger `tools/bdp_make_tables.py`."
)
st.plotly_chart(V.build_zeitverhaeltnis(tab["umwurzeln"]["zeilen"]), width="stretch", key="zeit_chart")
kind, text = EV.verdict_umwurzeln_tabelle()
getattr(st, kind)(text)
st.dataframe(EV.tabelle_umwurzeln(), hide_index=True, width="stretch")
st.markdown("**Live auf dem Baum der Seitenleiste**")
wdh = C.WDH_ZEIT if inst.n <= C.ZEIT_N_GROSS else C.WDH_ZEIT_GROSS
if st.button(f"Zeiten messen (n = {EV.zahl(inst.n)}, {wdh} Läufe n-mal-DP)", key="zeit_messen",
             help="Rechnet n-mal-DP und Umwurzeln auf diesem Baum; bei n = 1.000 etwa eine Sekunde, auf einem langsameren Rechner länger."):
    with st.spinner(f"Misst n = {EV.zahl(inst.n)} (bei n = 1.000 etwa eine Sekunde, auf einem langsameren Rechner länger) …"):
        st.session_state["messung_zeit"] = (stand[:3], ME.zeit_umwurzeln(inst.par, inst.w))
    st.rerun()
if not _messung_zeigen("messung_zeit", stand[:3], EV.verdict_zeit):
    st.caption("Noch keine Live-Messung für diesen Baum.")

st.markdown("---")

# --- Experiment 2: Wann geht Subtraktion? ----------------------------------------------------------------------------------------------------

st.subheader("🔬 Wann geht Subtraktion, wann braucht es Ausschluss?")
st.caption(
    "Das Umwurzeln muss den Beitrag eines Kindes aus dem Gesamtbeitrag des Elternknotens herausnehmen. Hier steht, was gegen eine Aufzählung aller Mengen herauskommt: **in k von m Bäumen richtig** "
    "(Zähleinheit Bäume, gleichverteilte, rekursive, Pfad-, Stern- und sternnahe Bäume im Wechsel, kleine n, damit Aufzählen geht)."
)
wahl = st.radio("Aufgabe", list(EV.AUSSCHLUSS_WAHL), key="ausschluss_wahl", horizontal=True)
st.dataframe(EV.tabelle_zaehlungen(EV.AUSSCHLUSS_WAHL[wahl]), hide_index=True, width="stretch")
kind, text = EV.verdict_ausschluss(wahl)
getattr(st, kind)(text)
if EV.AUSSCHLUSS_WAHL[wahl] == "exzentrizitaet":
    gb = _gegenbeispiel()
    if gb is not None:
        st.caption(f"Kleinstes gefundenes Gegenbeispiel unter den Bäumen ab n = 3 (hier n = {gb['n']}, gleichverteilt, Elternfeld {gb['par']}): richtige Exzentrizitäten {gb['wahr']}, ohne Ausschluss {gb['falsch']}. Schon der Baum mit zwei Knoten ist eines.")

st.markdown("---")

# --- Experiment 3: DP gegen Löser, ein Optimum ----------------------------------------------------------------------------------------------

st.subheader("🔬 Ein Optimum: Baum-DP gegen HiGHS")
st.caption(
    "Größte unabhängige Menge (Werte 1 bis 20), Baum-DP in Python gegen `scipy.optimize.milp` (HiGHS, `mip_rel_gap = 0`) mit Presolve an, Presolve aus und nur der LP-Relaxierung. "
    "Zeiten in Sekunden, Median über 5 Bäume (n = 100 bis 10.000; n = 100.000: ein Baum) je Form; **Python gegen C++**. Jedes Löserergebnis wird gegen die DP geprüft."
)
st.plotly_chart(V.build_loeser_dp(tab["mis_loeser"]["zeilen"]), width="stretch", key="loeser_chart")
kind, text = EV.verdict_loeser_tabelle()
getattr(st, kind)(text)
st.dataframe(EV.tabelle_mis_loeser(), hide_index=True, width="stretch")
st.markdown("**Presolve am Pfad**")
st.dataframe(EV.tabelle_pfad_presolve(), hide_index=True, width="stretch")
st.markdown("**Live**")
ln = st.select_slider("n (live)", options=list(C.LOESER_N_OPTIONEN), value=1000, key="loeser_n", help="Baum der gewählten Form mit n Knoten und dem Zufalls-Seed der Seitenleiste; bis n = 10.000 live.")
if st.button(f"Messen (n = {EV.zahl(ln)}, Form {exp_form})", key="loeser_messen", help="Löst einmal mit der DP und dreimal mit HiGHS (je höchstens 5 s); bei n = 10.000 etwa eine Sekunde."):
    with st.spinner(f"Löst n = {EV.zahl(ln)} (bei n = 10.000 etwa eine Sekunde, auf einem langsameren Rechner länger) …"):
        _par = B.erzeuge(exp_form, int(ln), SplitMix64(int(seed)))
        _w = B.werte_ziehen(int(ln), SplitMix64(2 * int(seed) + 1), C.WERT_MAX)
        st.session_state["messung_loeser"] = ((exp_form, int(ln), int(seed)), ME.zeit_loeser(_par, _w))
    st.rerun()
if not _messung_zeigen("messung_loeser", (exp_form, int(ln), int(seed)), EV.verdict_loeser):
    st.caption("Noch keine Live-Messung für diese Einstellungen.")

st.markdown("---")

# --- Experiment 4: Alle Wurzeln, drei Verfahren ---------------------------------------------------------------------------------------------

st.subheader("🔬 Alle Wurzeln: Umwurzeln, n-mal-DP und abgestimmte Löserläufe")
st.caption(
    "Der Wert „Knoten gewählt“ für alle Knoten, mit Umwurzeln, n-mal-DP und HiGHS (abgestimmt: höchstens ein Lauf je Knoten außerhalb der zuerst gefundenen optimalen Menge; Zähleinheit Löserläufe). "
    "Eingefroren: dieselben Bäume wie in Experiment 1 (n = 100, 300 und 1.000, je Form); live bis n = 300."
)
zl = [z for z in tab["umwurzeln"]["zeilen"]]
st.dataframe([{"n": EV.zahl(z["n"]), "Form": EV.FORM_NAME[z["form"]], "Löserläufe (je Baum)": ", ".join(str(x) for x in z["mip_laeufe"]), "Löser (Median, s)": EV.sek(z["mip_s"][1]),
               "Umwurzeln (Median)": EV.sek(z["um_s"][1]), "Löser ÷ Umwurzeln (Median)": EV.zahl(z["mip_zu_um"][1], 0)} for z in zl], hide_index=True, width="stretch")
if inst.n <= C.ALLE_WURZELN_N_MAX:
    if st.button(f"Alle drei Verfahren messen (n = {EV.zahl(inst.n)})", key="alle_messen", help="Bis n = 300 etwa zwei bis fünf Sekunden (höchstens n Löserläufe), auf einem langsameren Rechner länger."):
        with st.spinner(f"Rechnet {EV.zahl(inst.n)} Wurzeln mit drei Verfahren (bei n = 300 einige Sekunden, auf einem langsameren Rechner länger) …"):
            st.session_state["messung_alle"] = (stand[:3], ME.zeit_alle_wurzeln(inst.par, inst.w))
        st.rerun()
    if not _messung_zeigen("messung_alle", stand[:3], EV.verdict_alle_wurzeln):
        st.caption("Noch keine Live-Messung für diesen Baum.")
else:
    st.info(f"Live nur bis n = {C.ALLE_WURZELN_N_MAX} (höchstens n Löserläufe); der Baum der Seitenleiste hat {EV.zahl(inst.n)} Knoten. Die Tabelle oben zeigt die eingefrorenen Messungen.")

st.markdown("---")

# --- Experiment 5: Rucksack -----------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Gegenfall: Rucksack mit Konfliktbaum, DP gegen HiGHS")
st.caption(
    "Die DP verknüpft Kinder mit (max,+)-Faltungen (Arbeit etwa C² je Faltung, Zähleinheit Faltungen); HiGHS bekommt die Kapazität als eine Zeile. Eingefroren: 32 Zellen (Familie A: Werte 1 bis 20, Größen 1 bis 5; Familie B: Wert = Größe + 10, "
    "Größen 10 bis 50), vier Formen, je 3 Bäume, Zeitgrenze 10 s. Hier **gewinnt der Löser** gegen die Python-DP (Python gegen C++)."
)
st.plotly_chart(V.build_rucksack(tab["rucksack"]["zeilen"]), width="stretch", key="rucksack_chart")
kind, text = EV.verdict_rucksack_tabelle()
getattr(st, kind)(text)
st.dataframe(EV.tabelle_rucksack(), hide_index=True, width="stretch")
st.markdown("**Live** (Baum und Kapazität der Seitenleiste; Größen 1 bis 5)")
if inst.n <= C.RUCKSACK_N_MAX:
    if st.button(f"Rucksack messen (n = {EV.zahl(inst.n)}, C = {int(kap)})", key="rucksack_messen",
                 help="Python-DP (zwei Läufe) und HiGHS (zweimal); bei n = 200 und C = 300 einige Sekunden, auf einem langsameren Rechner länger."):
        with st.spinner(f"Rechnet n = {EV.zahl(inst.n)}, C = {int(kap)} (bei n = 200 und C = 300 einige Sekunden, auf einem langsameren Rechner länger) …"):
            st.session_state["messung_rucksack"] = (stand, ME.zeit_rucksack(inst.par, inst.w, inst.groesse, int(kap)))
        st.rerun()
    if not _messung_zeigen("messung_rucksack", stand, EV.verdict_rucksack):
        st.caption("Noch keine Live-Messung für diese Einstellungen.")
else:
    st.info(f"Live nur bis n = {C.RUCKSACK_N_MAX}; der Baum der Seitenleiste hat {EV.zahl(inst.n)} Knoten.")

st.markdown("---")

# --- Experiment 6: Belief Propagation -------------------------------------------------------------------------------------------------------

st.subheader("🔬 Dieselbe Rechnung auf Graphen mit Kreisen: Belief Propagation")
st.caption(
    "**Ising-Modell** mit 8 Knoten (Spins ±1, Kopplung J je Kante, Feld h je Knoten, Zufalls-Seed der Seitenleiste): **Belief Propagation** (BP) schätzt die Randverteilung P(Spin = +1) je Knoten. "
    "Auf einem Baum ist sie exakt; auf Graphen mit Kreisen gibt es **keine Garantie**. Verglichen wird mit der Aufzählung aller 256 Zustände. **Konvergiert** heißt: größte Änderung einer Nachricht unter 10^-10 "
    "nach höchstens 500 parallelen Durchläufen. Eingefroren: 14 Zellen mit je 200 Instanzen (Zähleinheit Instanzen)."
)
st.dataframe(EV.tabelle_bp(), hide_index=True, width="stretch")
st.plotly_chart(V.build_bp_tabelle(tab["bp"]["zeilen"]), width="stretch", key="bp_chart")
b1, b2, b3, b4 = st.columns(4)
bg = b1.selectbox("Graph", C.BP_GRAPHEN, key="bp_graph_select", help="Baum: 8 Knoten, 7 Kanten. Baum + 1 Kante und + 4 Kanten: zufällige Zusatzkanten. Kreis: 8 Knoten in einem Ring. K8: alle 28 Kanten.")
bk = b2.radio("Kopplung", C.BP_KOPPLUNGEN, key="bp_kopplung_radio", help="Ferromagnetisch: alle Kopplungen +|J|. Spinglas: Vorzeichen je Kante zufällig.")
bj = b3.slider("Betrag der Kopplung |J|", *bounds("bp_j_slider"), key="bp_j_slider", step=0.05)
bd = b4.slider("Dämpfung", *bounds("bp_daempfung_slider"), key="bp_daempfung_slider", step=0.1,
               help="Neue Nachricht = (1 − Dämpfung) · berechnet + Dämpfung · alte. 0 = ungedämpft.")
fest = EV.bp_zelle_tabelle(bg, bk, bj, bd)
if fest is not None:
    st.markdown("**Eingefroren** (200 Instanzen, diese Einstellung ist eine der 14 Zellen)")
    kind, text = EV.verdict_bp(fest)
    getattr(st, kind)(text)
if st.button(f"{C.BP_LIVE_INSTANZEN} Instanzen live rechnen", key="bp_messen",
             help="Rechnet 30 Zufallsinstanzen mit diesen Einstellungen; Spinglas auf K8 etwa zwei Sekunden, auf einem langsameren Rechner länger."):
    with st.spinner(f"Rechnet {C.BP_LIVE_INSTANZEN} Instanzen (Spinglas auf K8 etwa zwei Sekunden, auf einem langsameren Rechner länger) …"):
        st.session_state["messung_bp"] = ((bg, bk, round(float(bj), 3), round(float(bd), 3), int(seed)), ME.bp_live(bg, bk, float(bj), float(bd), int(seed)))
    st.rerun()
gespeichert = st.session_state.get("messung_bp")
if gespeichert is not None and gespeichert[0] == (bg, bk, round(float(bj), 3), round(float(bd), 3), int(seed)):
    z = gespeichert[1]
    kind, text = EV.verdict_bp(z)
    st.markdown(f"**Live** ({z['anzahl']} Instanzen)")
    getattr(st, kind)(text)
    st.plotly_chart(V.build_bp_fehler(z["erste_fehler"]), width="stretch", key="bp_fehler_chart")
    st.caption("Fehler je Knoten der ersten Instanz" + ("" if z["erste_konvergiert"] else " (BP ist bei dieser Instanz nicht konvergiert; gezeigt ist der Stand nach 500 Durchläufen)") + ".")
elif gespeichert is not None:
    st.caption("Die letzte Live-Messung gehört zu anderen Einstellungen; zum Aktualisieren den Knopf erneut drücken.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(EV.grenzen_markdown())

st.markdown("---")

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(EV.annahmen_markdown())

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/baum-dp-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist ein Baum mit ganzzahligen Knotenwerten. Gesucht ist die größte Wertsumme einer Knotenmenge, in der keine zwei Knoten benachbart sind, für den ganzen Baum und für jeden Knoten, der gewählt sein muss.

| Symbol | Bedeutung |
|---|---|
| $T=(V,E)$ | Baum mit Knotenmenge $V$ und Kanten $E$, $n$ Knoten, Wurzel $0$ |
| $p(i)$ | Elternknoten von $i$ (es gilt $p(i) \lt i$) |
| $w_v$ | Wert des Knotens $v$, ganzzahlig von 1 bis 20 |
| $S$ | unabhängige Menge: Knotenmenge ohne zwei benachbarte Knoten |
| $\mathrm{ch}(u)$ | Kinder des Knotens $u$ |
| $f_0(u)$, $f_1(u)$ | bester Wert im Teilbaum von $u$, wenn $u$ nicht gewählt ($f_0$) bzw. gewählt ($f_1$) ist |
| $a_s(v)$ | bester Wert aller Knoten außerhalb des Teilbaums von $v$ (Elternknoten $p$ eingeschlossen), wenn $p$ im Zustand $s$ ist (0: nicht gewählt, 1: gewählt) |
| $R(v)$ | bester Wert einer unabhängigen Menge, die $v$ enthält |
| $\oplus$, $x_{c_j}$ | Verknüpfung der Aufgabe (Summe, Maximum oder Faltung) und Beitrag des Kindes $c_j$ |
| $s_v$, $C$, $F_u[c]$ | Rucksack: Größe des Knotens $v$, Kapazität, bester Wert im Teilbaum von $u$ bei höchstens $c$ Gesamtgröße |
| $J_{ij}$, $h_i$, $x_i$ | Ising-Modell: Kopplung der Kante $(i,j)$, Feld und Zustand ($\pm 1$) des Knotens $i$ |
| $m_{i \to j}$, $b_i$, $N(i)$ | Nachricht von $i$ an $j$, Randverteilung des Knotens $i$, Nachbarn von $i$ |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/baum-dp-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gegeben:** ein Baum $T=(V,E)$ mit $n$ Knoten, Wurzel $0$, Elternfeld $p(i) < i$ (Breitenordnung), Knotenwerte $w_v \in \{1,\dots,20\}$.
**Unabhängige Menge:** $S \subseteq V$ ohne zwei benachbarte Knoten. Größte Summe $\max_S \sum_{v \in S} w_v$.

**Abwärtsdurchlauf** (Kinder $\mathrm{ch}(u)$):

$$f_0(u) = \sum_{c \in \mathrm{ch}(u)} \max\bigl(f_0(c), f_1(c)\bigr), \qquad f_1(u) = w_u + \sum_{c \in \mathrm{ch}(u)} f_0(c)$$

Das Optimum ist $\max(f_0(0), f_1(0))$. Das Zählen (+, ×) setzt $f_0(u) = \prod_{c} (f_0(c) + f_1(c))$ und $f_1(u) = \prod_{c} f_0(c)$.

**Umwurzeln:** Für $v \ne 0$ mit Elternknoten $p$ sei $a_s(v)$ der beste Wert aller Knoten **außerhalb** des Teilbaums von $v$ (der Elternknoten $p$ eingeschlossen), wenn $p$ im Zustand $s \in \{0,1\}$ (nicht gewählt, gewählt) ist; für die Wurzel gilt $a_0(0) = a_1(0) = 0$. Dann

$$a_1(v) = f_1(p) - f_0(v) + a_0(p)$$

$$a_0(v) = f_0(p) - \max\bigl(f_0(v), f_1(v)\bigr) + \max\bigl(a_0(p), a_1(p)\bigr)$$

Ist $v$ gewählt, ist $p$ nicht gewählt; der beste Wert einer Menge, die $v$ enthält, ist

$$R(v) = f_1(v) + a_0(v), \qquad R(0) = f_1(0)$$

Beim Summieren wird der Beitrag von $v$ aus der Summe über die Kinder von $p$ **subtrahiert** (die Terme $-f_0(v)$ und $-\max(f_0(v), f_1(v))$). Beim Maximum und bei (max,+)-Faltungen geht das nicht; dort wird das Kind $c_i$ **ausgeschlossen**, mit Präfix- und Suffixwerten über die Kinder $c_1, \dots, c_k$ von $p$:

$$\bigoplus_{j \ne i} x_{c_j} = \Bigl(\bigoplus_{j<i} x_{c_j}\Bigr) \oplus \Bigl(\bigoplus_{j>i} x_{c_j}\Bigr)$$

**Besuche:** $n$-mal-DP: $n \cdot n = n^2$, Umwurzeln: $n + n = 2n$ (Zähleinheit Knotenbesuche; ein Besuch ist die Berechnung der Zahlen $f_0, f_1$ eines Knotens), Verhältnis $n/2$.

**Rucksack mit Konfliktbaum:** Größen $s_v$, Kapazität $C$, Felder $F_u[c]$ = bester Wert im Teilbaum bei höchstens $c$ Gesamtgröße. Die Faltung

$$(a \oplus b)[c] = \max_{0 \le i \le c} \bigl(a[i] + b[c-i]\bigr)$$

hat Arbeit $O(C^2)$ und ist nicht umkehrbar.

**Belief Propagation im Ising-Modell:** Zustände $x \in \{\pm 1\}^n$ mit

$$p(x) \propto \exp\Bigl(\sum_{(i,j) \in E} J_{ij}\, x_i x_j + \sum_i h_i x_i\Bigr)$$

Nachrichten von $i$ an $j$:

$$m_{i \to j}(x_j) \propto \sum_{x_i} \exp\bigl(J_{ij} x_i x_j + h_i x_i\bigr) \prod_{k \in N(i)\setminus\{j\}} m_{k \to i}(x_i)$$

und die Randverteilung $b_i(x_i) \propto e^{h_i x_i} \prod_{k \in N(i)} m_{k \to i}(x_i)$. Auf einem Baum ist $b_i$ exakt; sonst gibt es keine Garantie.

**Literatur.** Das Umwurzeln (rerooting) ist ein Standardverfahren der Wettbewerbsprogrammierung; Belief Propagation geht auf Pearl (1982) zurück. Beide Angaben stammen aus dem Gedächtnis des Autors und sind nicht an den Quellen geprüft.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
