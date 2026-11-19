"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import mit_constants as C
import mit_evaluation as ev


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=340, bottom=10):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=bottom), legend=dict(orientation="h", y=-0.3), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def _label(p):
    return f"{100.0 * p:.2f}".replace(".", ",") + " %"


def build_options(a):
    """P(T gewinnt die Endrunde) je Option (T kennt V–W nicht); die Achse beginnt bei null."""
    values = [100.0 * float(v) for v in a.value]
    fig = go.Figure(go.Bar(x=list(C.OPTION_LABELS), y=values, marker_color=list(C.OPTION_COLORS), text=[_label(v / 100.0) for v in values], textposition="outside", cliponaxis=False,
                           hovertemplate="%{x}: %{y:.2f} %<extra></extra>"))
    fig.update_yaxes(title_text="T gewinnt die Endrunde (%)", range=[0, max(5.0, 1.25 * max(values))])
    return _base(fig)


def build_known(a):
    """Mit Kenntnis von V–W: P(T gewinnt die Endrunde) je Ergebnis von V–W und Option."""
    fig = go.Figure()
    for o in range(3):
        ys = [100.0 * float(a.ev.value[o, k]) for k in range(3)]
        fig.add_trace(go.Bar(x=list(C.V_LABELS), y=ys, name=C.OPTION_LABELS[o], marker_color=C.OPTION_COLORS[o], hovertemplate="%{x}, " + C.OPTION_LABELS[o] + ": %{y:.2f} %<extra></extra>"))
    fig.update_layout(barmode="group")
    top = max(float(a.ev.value.max()) * 100.0, 5.0)
    fig.update_yaxes(title_text="T gewinnt die Endrunde (%)", range=[0, 1.15 * top])
    fig.update_xaxes(title_text="Ergebnis des Parallelspiels V–W")
    return _base(fig, bottom=40)


def _jump_lines(fig):
    for x in ev.JUMPS:
        fig.add_vline(x=x, line=dict(color=C.COLOR_GREY, dash="dot", width=1))
    return fig


def build_sweep_levels(rows):
    """Dieselbe Lage bei allen Mitnahme-Werten: P(T gewinnt die Endrunde) je Option; gestrichelt die Sprungstellen von c."""
    xs = [r["c"] for r in rows]
    fig = go.Figure()
    for key, name, color in (("win", "Siegen", C.COLOR_WIN), ("draw", "Remis", C.COLOR_DRAW), ("loss", "Verlieren", C.COLOR_LOSS)):
        fig.add_trace(go.Scatter(x=xs, y=[100.0 * r[key] for r in rows], mode="lines+markers", name=name, line=dict(color=color, width=3, shape="hv"), marker=dict(size=6),
                                 hovertemplate="c = %{x}: %{y:.2f} %<extra>" + name + "</extra>"))
    _jump_lines(fig)
    fig.update_xaxes(title_text="Mitnahme c (Punktlinien: Sprungstellen 1/3, 1/2, 2/3, 1)", range=[-0.02, 1.02])
    fig.update_yaxes(title_text="T gewinnt die Endrunde (%)")
    return _base(fig, bottom=40)


def build_sweep_gain(rows):
    """Änderung gegenüber dem Siegen in Prozentpunkten; die gepunktete Linie bei +1 ist die Schwelle „lohnt“."""
    xs = [r["c"] for r in rows]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=[100.0 * r["gain_l"] for r in rows], mode="lines+markers", name="Verlieren minus Siegen", line=dict(color=C.COLOR_LOSS, width=3, shape="hv"), marker=dict(size=6),
                             hovertemplate="c = %{x}: %{y:.2f} Prozentpunkte<extra></extra>"))
    fig.add_trace(go.Scatter(x=xs, y=[100.0 * r["gain_d"] for r in rows], mode="lines+markers", name="Remis minus Siegen", line=dict(color=C.COLOR_DRAW, width=3, shape="hv"), marker=dict(size=6),
                             hovertemplate="c = %{x}: %{y:.2f} Prozentpunkte<extra></extra>"))
    _jump_lines(fig)
    fig.add_hline(y=0, line=dict(color=C.COLOR_GREY, dash="dot"))
    fig.add_hline(y=C.GAIN_PP, line=dict(color=C.COLOR_LINE, dash="dash"), annotation_text="Schwelle „lohnt“", annotation_position="top left")
    fig.update_xaxes(title_text="Mitnahme c", range=[-0.02, 1.02])
    fig.update_yaxes(title_text="Änderung gegenüber dem Siegen (Prozentpunkte)")
    return _base(fig, bottom=40)


def build_grid(rows):
    """Anteil der Lagen, in denen Verlieren um mindestens einen Prozentpunkt besser ist: unter allen Lagen und unter denen mit sicherem Weiterkommen (nach Mitnahme-Wert des Rasters)."""
    xs = [f"c = {r['c']:.1f}".replace(".", ",") for r in rows]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=xs, y=[100.0 * r["better_l"] for r in rows], name="unter allen Lagen", marker_color=C.COLOR_LOSS, hovertemplate="%{x}: %{y:.2f} %<extra>alle Lagen</extra>"))
    fig.add_trace(go.Bar(x=xs, y=[100.0 * r["sure_better_share"] for r in rows], name="unter den Lagen mit sicherem Weiterkommen", marker_color=C.COLOR_LINE,
                         hovertemplate="%{x}: %{y:.2f} %<extra>sichere Lagen</extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Verlieren lohnt in … % der Lagen", rangemode="tozero")
    return _base(fig, bottom=40)
