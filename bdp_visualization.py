"""Plotly-Figuren der Demo (alle Achsen fest, `fixedrange`): Baum (Tiefe senkrecht), Zeitverhältnisse, Löser gegen DP, Rucksack, Belief Propagation."""

from __future__ import annotations

import plotly.graph_objects as go

import bdp_baeume as B
import bdp_constants as C


def _fest(fig, hoehe=380):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0))
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def baum_koordinaten(par):
    """(x, y) je Knoten: y = −Tiefe, x = Blattreihenfolge (Eltern in der Mitte ihrer Kinder). Iterativ, kein Rekursionsproblem."""
    n = len(par)
    ch = B.kinder(par)
    tiefe = B.tiefen(par)
    x = [0.0] * n
    naechste = 0
    stapel = [(0, False)]
    while stapel:
        u, fertig = stapel.pop()
        if not ch[u]:
            x[u] = float(naechste)
            naechste += 1
        elif fertig:
            x[u] = (x[ch[u][0]] + x[ch[u][-1]]) / 2
        else:
            stapel.append((u, True))
            for c in reversed(ch[u]):
                stapel.append((c, False))
    return x, [-t for t in tiefe]


def build_baum(par, hover, hervorgehoben=(), farbwerte=None, farbtitel="", beschriftung=None, schluessel="baum"):
    """Baum mit Wurzel oben, Kante je (Elternknoten, Kind). `hervorgehoben`: Knoten in Akzentfarbe (z. B. optimale Menge); `farbwerte`: stattdessen eine Zahl je Knoten als Farbe."""
    n = len(par)
    x, y = baum_koordinaten(par)
    ex, ey = [], []
    for i in range(1, n):
        ex += [x[par[i]], x[i], None]
        ey += [y[par[i]], y[i], None]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ex, y=ey, mode="lines", line=dict(color="rgba(130,130,130,0.7)", width=1.5), hoverinfo="skip", showlegend=False))
    text = beschriftung if beschriftung is not None else [str(i) for i in range(n)]
    gross = n <= 25
    if farbwerte is not None:
        marker = dict(size=26 if gross else 14, color=farbwerte, colorscale="Blues", cmin=0, line=dict(color="rgba(80,80,80,0.9)", width=1),
                      colorbar=dict(title=dict(text=farbtitel, side="top"), thickness=12, len=0.8, nticks=4))
    else:
        drin = set(hervorgehoben)
        marker = dict(size=26 if gross else 14, color=[C.COLOR_GEWAEHLT if i in drin else C.COLOR_ANDERE for i in range(n)], line=dict(color="rgba(80,80,80,0.9)", width=1))
    fig.add_trace(go.Scatter(x=x, y=y, mode="markers", marker=marker, hovertext=hover, hoverinfo="text", showlegend=False,
                             selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1))))
    if gross:
        for i in range(n):
            fig.add_annotation(x=x[i], y=y[i], text=text[i], showarrow=False, font=dict(size=12, color="white" if (farbwerte is None and i in set(hervorgehoben)) else "black"))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _fest(fig, hoehe=max(260, 70 * (1 + max(B.tiefen(par))) + 40) if n <= C.ZEICHNEN_MAX else 300)


def build_zeitverhaeltnis(zeilen):
    """Wanduhr-Verhältnis n-mal-DP ÷ Umwurzeln (Median über Bäume) je Form und n, dazu n/2 als Strich."""
    fig = go.Figure()
    ns = sorted({z["n"] for z in zeilen})
    formen = list(dict.fromkeys(z["form"] for z in zeilen))
    for form in formen:
        fig.add_trace(go.Bar(name=form, x=[str(n) for n in ns], y=[next(z["zeit_verh"][1] for z in zeilen if z["n"] == n and z["form"] == form) for n in ns]))
    fig.add_trace(go.Scatter(name="n/2 (Besuche)", x=[str(n) for n in ns], y=[n / 2 for n in ns], mode="markers+lines", line=dict(color="black", dash="dot"), marker=dict(symbol="line-ew", size=26)))
    fig.update_layout(barmode="group", yaxis_title="Zeitverhältnis n-mal-DP ÷ Umwurzeln (Median)", xaxis_title="Knoten n")
    return _fest(fig)


def build_loeser_dp(zeilen):
    """Löser ÷ DP (beste Löserspalte, Median über Bäume) je n und Form; Werte über 1: der Löser braucht länger."""
    fig = go.Figure()
    ns = sorted({z["n"] for z in zeilen})
    for form in dict.fromkeys(z["form"] for z in zeilen):
        fig.add_trace(go.Bar(name=form, x=[f"{n:,}".replace(",", ".") for n in ns], y=[next(z["loeser_zu_dp"][1] for z in zeilen if z["n"] == n and z["form"] == form) for n in ns]))
    fig.add_hline(y=1, line=dict(color="black", dash="dot"))
    fig.update_layout(barmode="group", yaxis_title="beste Löserzeit ÷ DP-Zeit (Median)", xaxis_title="Knoten n")
    return _fest(fig)


def build_rucksack(zeilen):
    """Löser ÷ DP beim Rucksack (Familie A, n = 100) über der Kapazität C; unter 1 gewinnt HiGHS."""
    fig = go.Figure()
    sel = [z for z in zeilen if z["familie"] == "A" and z["n"] == 100]
    for form in dict.fromkeys(z["form"] for z in sel):
        pts = [z for z in sel if z["form"] == form]
        fig.add_trace(go.Scatter(name=form, x=[z["kap"] for z in pts], y=[z["loeser_zu_dp"][1] for z in pts], mode="lines+markers"))
    fig.add_hline(y=1, line=dict(color="black", dash="dot"))
    fig.update_xaxes(type="log")
    fig.update_yaxes(type="log")
    fig.update_layout(yaxis_title="beste Löserzeit ÷ DP-Zeit (Median)", xaxis_title="Kapazität C")
    return _fest(fig)


def build_bp_tabelle(zeilen):
    """Mittlerer Fehler der Randverteilung je Zelle (nur konvergierte Läufe), Balken waagerecht."""
    fig = go.Figure()
    namen = [f"{z['graph']}, {z['kopplung'][:5]}., |J| {str(z['j']).replace('.', ',')}" + (f", Dämpf. {str(z['daempfung']).replace('.', ',')}" if z["daempfung"] else "") for z in zeilen]
    fig.add_trace(go.Bar(x=[z["mittel"] if z["mittel"] is not None else 0 for z in zeilen], y=namen, orientation="h", marker_color=C.COLOR_LINIE,
                         text=[f"{z['nicht_konvergiert']} von {z['anzahl']} nicht konv." for z in zeilen], textposition="outside"))
    fig.update_layout(xaxis_title="mittlerer größter Fehler von P(+1) über die konvergierten Läufe")
    fig.update_yaxes(autorange="reversed")
    return _fest(fig, hoehe=440)


def build_bp_fehler(fehler):
    """Fehler je Knoten der ersten Instanz (BP gegen Aufzählung)."""
    fig = go.Figure(go.Bar(x=[str(i) for i in range(len(fehler))], y=fehler, marker_color=C.COLOR_ROT))
    fig.update_layout(xaxis_title="Knoten", yaxis_title="|P_BP(+1) − P_exakt(+1)|")
    return _fest(fig, hoehe=260)
