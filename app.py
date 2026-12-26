"""Wann lohnt Verlieren? Mitgenommene Punkte im zweistufigen Turnier - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Eine Mannschaft ist vor dem letzten Gruppenspiel schon (fast) sicher weiter. Die Demo rechnet exakt (Aufzählung aller Ergebnisse, keine Simulation), ob Verlieren besser ist als Siegen
und was die Mitnahme von Punkten in die Endrunde ändert. Alles ist ein Modell mit Annahmen.

Lauffähig mit: streamlit run app.py
"""

import pandas as pd
import streamlit as st

import mit_algorithm as A
import mit_constants as C
import mit_evaluation as ev
import mit_grid as G
import mit_scenario as S
from mit_layout import dunkles_design, kopf_css
from mit_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from mit_visualization import build_grid, build_known, build_options, build_sweep_gain, build_sweep_levels

st.set_page_config(page_title="Wann lohnt Verlieren? – Sebastian Hanisch", layout="wide")

de = ev.de
pct = ev.pct
pp = ev.pp


@st.cache_data(show_spinner=False)
def _analysis(settings):
    return ev.analyse(settings)


@st.cache_data(show_spinner=False)
def _sweep(seed):
    return ev.sweep_c(S.make_lage(seed))


@st.cache_resource(show_spinner=False)
def _grids():
    return G.load_grids()


@st.cache_data(show_spinner=False)
def _grid_rows(informed):
    return ev.grid_rows(_grids(), informed)


@st.cache_data(show_spinner=False)
def _sigma_rows(informed):
    return ev.sigma_rows(_grids(), informed)


def _show(verdict):
    kind, text = verdict
    getattr(st, kind)(text)


PCT = st.column_config.NumberColumn(format="%.2f %%")
PCT1 = st.column_config.NumberColumn(format="%.1f %%")
PCT3 = st.column_config.NumberColumn(format="%.3f %%")
PP = st.column_config.NumberColumn(format="%.2f")

# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in mit_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🏳️ Wann lohnt Verlieren? Mitgenommene Punkte im zweistufigen Turnier")

_rows_intro = _grid_rows(False)
_n_lagen = ev.nde(_rows_intro[0]["n"])
_zero, _small = _rows_intro[0], next(r for r in _rows_intro if r["c"] > 0)
_zero_c = ev.first_zero_c(_rows_intro)
_zero_text = f"ab c = {de(_zero_c, 1)} in keiner der {_n_lagen} Lagen" if _zero_c is not None else f"bis c = 1 noch in {pct(_rows_intro[-1]['better_l'], 2)} der Lagen"
st.markdown(
    f"""
**Eine Mannschaft ist vor dem letzten Gruppenspiel schon (fast) sicher weiter. Kann es für sie besser sein, dieses Spiel zu verlieren, und was ändert es, wenn Punkte aus der Gruppe in die Endrunde mitgenommen werden?**
Die Demo rechnet das **exakt**: Sie zählt alle Ergebnisse des letzten Spieltags und alle 3⁶ = 729 Ergebnisse der Endrunde auf (keine Simulation). Ohne Mitnahme (c = 0) lohnt Verlieren in
{pct(_zero['better_l'], 2)} von {_n_lagen} gewürfelten Lagen und in {pct(_zero['sure_better_share'], 1)} der Lagen, in denen T auch bei einer Niederlage sicher weiterkommt; bei c = {de(_small['c'], 1)} sind es {pct(_small['better_l'], 2)} aller Lagen,
{_zero_text}.
**Alle Zahlen gelten für dieses Modell mit seinen Annahmen (Elo-Stärken, Remisanteil, eine Gruppe, Endrunde mit zwei Mannschaften einer anderen Gruppe), nicht für einen echten Wettbewerb.**
Abgrenzung: [`group-knockout-demo`](https://sebastianhanisch-group-knockout-demo.streamlit.app/) rechnet die „Schande von Gijón“: wie oft der letzte Spieltag einer Vierergruppe eine Absprache zweier Mannschaften oder einen Informationsvorteil durch das Parallelergebnis möglich macht; hier geht es um den Anreiz einer einzelnen
Mannschaft, bei sicherem Weiterkommen zu verlieren, und um die Wirkung der mitgenommenen Punkte.

Weiter unten: die **🧭 Lage Schritt für Schritt**, das **🎯 Ergebnis**, die **❓ Kernfrage**, drei Experimente (**🔬 Mitnahme in dieser Lage**, **🔬 Viele Lagen**, **🔬 Stärken**), die **🎲 Probe mit gewürfelten Turnieren**,
**🚧 Wo die Annahmen enden**, der Expander **⚠️ Annahmen, Grenzen und bekannte Probleme** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/verlieren-lohnt-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
In einem Turnier mit zwei Gruppenphasen kann eine Mannschaft schon vor dem letzten Spiel sicher weiter sein. Dann bestimmt ihr Ergebnis noch mit, wer außer ihr weiterkommt, und damit, gegen wen sie in der Endrunde spielt. Verliert sie, hilft das der Mannschaft, gegen die sie gespielt hat, weiterzukommen. Ist diese schwächer als die anderen Anwärter, können damit die Aussichten auf den Turniersieg steigen. **Mitgenommene Punkte** wirken dagegen: Wer verliert, startet in der Endrunde schlechter. Die Demo rechnet für jedes Ergebnis die Chance auf den Turniersieg aus und zeigt, wie oft sich Verlieren in vielen ausgewürfelten Turnierlagen lohnt. Das Modell ist stark vereinfacht und beschreibt kein bestimmtes echtes Turnier.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/verlieren-lohnt-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert das zweistufige Turnier mit Mitnahme", expanded=True):
    st.markdown(
        r"""
**Stufe 1:** eine Gruppe aus vier Mannschaften **T, U, V, W**, jeder gegen jeden (3 Punkte für einen Sieg, 1 für ein Remis). Spieltag 1: T–V und U–W; Spieltag 2: T–W und U–V; **Spieltag 3 gleichzeitig: T–U und V–W**.
Die ersten zwei der Gruppe kommen in die Endrunde; bei Punktgleichheit an der Grenze entscheidet das Los.

**Stufe 2 (Endrunde):** T, der **Begleiter** aus der Gruppe (U, V oder W) und zwei Mannschaften **Y, Z** einer anderen Gruppe spielen jeder gegen jeden (sechs Spiele). Es startet jede Mannschaft mit **c mal den Punkten aus dem Stufe-1-Spiel gegen die andere Mannschaft
derselben Gruppe** (T und Begleiter: ihr Spiel; Y und Z: ihr Spiel). Das ist die **Mitnahme c**: c = 0 nimmt nichts mit, c = 1 alle Punkte dieses einen Spiels. Wer die Endrunde mit den meisten Punkten beendet, gewinnt; bei Gleichstand an der Spitze gleiche Anteile (Los).

**Die Frage:** T kennt vor dem letzten Spieltag den Stand, aber nicht das Ergebnis von V–W (außer im Schalter „T kennt das Ergebnis von V–W“). T wählt, ob es T–U gewinnt, remis spielt oder verliert (das wählt T hier unmittelbar, nur um die drei Fälle zu vergleichen),
und gemessen wird **P(T gewinnt die Endrunde)**. **Verlieren lohnt**, wenn diese Wahrscheinlichkeit beim Verlieren um mindestens einen Prozentpunkt höher ist als beim Siegen.

| Begriff | Was er hier bedeutet |
|---|---|
| **Mitnahme c** | Anteil der Punkte aus dem Stufe-1-Spiel gegen die andere Mannschaft derselben Gruppe, den die Endrunde als Startpunkte übernimmt (nur dieses eine Spiel, nicht die ganze Tabelle). |
| **Begleiter** | Die andere Mannschaft der Gruppe, die neben T weiterkommt (U, V oder W); sie spielt in der Endrunde mit. |
| **Los** | Bei Punktgleichheit an der Grenze der Qualifikation oder an der Spitze der Endrunde entscheidet ein gerechtes Los, das die Demo als gleiche Anteile aller Gleichauf liegenden rechnet. |
| **„T kommt auch bei Niederlage sicher weiter“** | T ist nach einer Niederlage gegen U in jedem der drei Ergebnisse von V–W unter den ersten zwei, und zwar in jeder Losreihenfolge (höchstens eine andere Mannschaft hat mindestens so viele Punkte wie T). |
| **Lage** | Stärken der sechs Mannschaften und die fünf Ergebnisse der ersten beiden Spieltage (vier in der Gruppe, eines in der anderen Gruppe). Die Lage der Seitenleiste kommt aus dem Zufalls-Seed. |
| **Elo-Erwartung, Remis** | Stärken ~ Normal(0, 100) Elo. Die Elo-Erwartung einer Mannschaft gegen eine andere ist e = 1 / (1 + 10^(Stärkeabstand zu ihren Ungunsten / 400)); Sieg e − Remis/2, Niederlage 1 − e − Remis/2. Das Remis ist 25 %, solange der Elo-Abstand höchstens 338,0 beträgt, darüber 2 · min(e, 1 − e): ab 338,0 Elo Abstand gewinnt der Schwächere nie (im Modell). Beides ist eine Annahme. |
| **Lage-Raster** | Die Experimente „Viele Lagen“ und „Stärken“ lesen eine vorgerechnete Datei (`data/lagen.npz`): je Lage und Mitnahme-Wert die neun Wahrscheinlichkeiten aus Option und Ergebnis von V–W. |
        """
    )
    games = pd.DataFrame(ev.game_rows(S.make_lage(C.DEFAULT_SEED)))
    st.caption("Die Spiele der ersten beiden Spieltage in der Lage mit dem Standard-Zufalls-Seed (die Lage wechselt mit dem Zufalls-Seed der Seitenleiste):")
    st.dataframe(games, hide_index=True, width="stretch")

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Mitnahme**")
    c = st.slider("Mitnahme c (Anteil der Punkte aus dem Spiel gegen die andere Mannschaft derselben Gruppe)", *bounds("c_slider"), step=C.C_STEP, key="c_slider",
                  help="0: nichts wird mitgenommen, 1: alle Punkte dieses einen Spiels. Die Wahrscheinlichkeiten ändern sich nur an den Sprungstellen 1/3, 1/2, 2/3 und 1 (siehe Experiment 1).")
    st.markdown("**Information**")
    informed = st.toggle("T kennt das Ergebnis von V–W", key="informed_toggle",
                         help="Aus: T wählt, ohne das gleichzeitige Spiel V–W zu kennen (Erwartung über dessen Ergebnisse). An: T kennt es (die Konstellation von Gijón); dann zählt der Fall je Ergebnis.")
    st.markdown("**Lage**")
    seed = st.number_input("Zufalls-Seed der Lage", *bounds("seed_input"), key="seed_input", step=1,
                           help="Stärken und die fünf Ergebnisse der ersten beiden Spieltage kommen aus diesem Zufalls-Seed; die exakte Rechnung ändert er nicht.")
    st.button("🎲 Neue Lage", width="stretch", on_click=randomize_seed)

sync_query_params({"c_slider": float(c), "informed_toggle": bool(informed), "seed_input": int(seed)})

settings = ev.Settings(c=float(c), seed=int(seed), informed=bool(informed))
a = _analysis(settings)
lage = a.lage

# --- wachsendes Beispiel ---------------------------------------------------------------------------------------------------------------------

st.markdown("## 🧭 Eine Lage Schritt für Schritt")
st.caption("Eine gewürfelte Lage nach zwei Spieltagen mit der Mitnahme der Seitenleiste. Jeder Schritt zeigt exakte Wahrscheinlichkeiten, gegeben alles bis dahin.")

st.markdown("**Schritt 1: Die Tabelle nach zwei Spieltagen**")
left, right = st.columns([1, 2])
with left:
    st.dataframe(pd.DataFrame(ev.standing_rows(a)), hide_index=True, width="stretch", column_config={"Elo-Stärke": st.column_config.NumberColumn(format="%.0f")})
with right:
    st.dataframe(pd.DataFrame(ev.game_rows(lage)), hide_index=True, width="stretch")
st.caption(f"Die Stärken von Y und Z (andere Gruppe) stehen in der Spalte „Stärken (Elo)“ der Spiele; ihr Spiel Y–Z gibt später Startpunkte in die Endrunde (c = {de(settings.c, 2)} mal die Punkte).")

st.markdown("**Schritt 2: Der letzte Spieltag, drei Optionen von T**")
st.caption("T–U und V–W werden gleichzeitig gespielt. T kennt V–W nicht, die Tabelle mittelt über die drei Ergebnisse von V–W (V gewinnt, Remis, W gewinnt) mit ihren Elo-Wahrscheinlichkeiten "
           f"({pct(float(a.ev.p_v[0]), 1)}, {pct(float(a.ev.p_v[1]), 1)}, {pct(float(a.ev.p_v[2]), 1)}).")
rows = ev.option_rows(a)
st.dataframe(
    pd.DataFrame({
        "Option von T im Spiel T–U": [r["Option"] for r in rows],
        "T kommt weiter": [100.0 * r["qualify"] for r in rows],
        "mit U": [100.0 * r["partner"][0] for r in rows],
        "mit V": [100.0 * r["partner"][1] for r in rows],
        "mit W": [100.0 * r["partner"][2] for r in rows],
    }),
    hide_index=True, width="stretch", column_config={c_: PCT for c_ in ("T kommt weiter", "mit U", "mit V", "mit W")},
)
st.caption("„mit U“, „mit V“, „mit W“: Wahrscheinlichkeit, dass T weiterkommt **und** diese Mannschaft die zweite ist (die drei Spalten ergeben „T kommt weiter“). So verschiebt die Option von T, wer in der Endrunde neben T steht.")

st.markdown("**Schritt 3: Die Endrunde mit Mitnahme**")
carry_table = []
for o in range(3):
    for r in ev.carried_rows(a, o):
        carry_table.append({"Option von T": C.OPTION_LABELS[o], "Begleiter": r["partner"], "Punkte T : Begleiter in Stufe 1": f"{r['t_pts']} : {r['p_pts']}",
                            "Start T": r["t_carry"], "Start Begleiter": r["p_carry"], "Wahrscheinlichkeit des Begleiters": 100.0 * r["share"], "T gewinnt die Endrunde, gegeben dieser Begleiter": 100.0 * r["win"]})
st.dataframe(pd.DataFrame(carry_table), hide_index=True, width="stretch",
             column_config={"Start T": st.column_config.NumberColumn(format="%.2f"), "Start Begleiter": st.column_config.NumberColumn(format="%.2f"),
                            "Wahrscheinlichkeit des Begleiters": PCT, "T gewinnt die Endrunde, gegeben dieser Begleiter": PCT})
st.caption("Die Endrunde zählt alle 729 Ergebnisse der sechs Spiele auf. T und der Begleiter starten mit c mal den Punkten ihres Stufe-1-Spiels, Y und Z mit c mal den Punkten ihres Spiels. "
           "P(T gewinnt die Endrunde) einer Option ist die Summe über die Begleiter: Wahrscheinlichkeit des Begleiters mal „gegeben dieser Begleiter“.")

# --- Ergebnis --------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis (exakt)")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Siegen: T gewinnt die Endrunde", pct(float(a.value[0])))
m2.metric("Remis: T gewinnt die Endrunde", pct(float(a.value[1])), delta=pp(a.gain_d), delta_color="off", help="Delta: Remis minus Siegen, in Prozentpunkten.")
m3.metric("Verlieren: T gewinnt die Endrunde", pct(float(a.value[2])), delta=pp(a.gain_l), delta_color="off", help="Delta: Verlieren minus Siegen, in Prozentpunkten.")
m4.metric("Auch bei Niederlage sicher weiter", "ja" if a.sure_loss else "nein", help="T ist nach einer Niederlage gegen U bei jedem Ergebnis von V–W unter den ersten zwei (in jeder Losreihenfolge).")
st.plotly_chart(build_options(a), width="stretch", key="options_chart")
st.caption("Ohne Kenntnis von V–W: Mittel über die drei Ergebnisse. Die Achse beginnt bei null.")
if settings.informed:
    st.markdown("**Mit Kenntnis von V–W (Gijón-Konstellation)**")
    known = pd.DataFrame({
        "Ergebnis von V–W": list(C.V_LABELS),
        "Wahrscheinlichkeit": [100.0 * float(p) for p in a.ev.p_v],
        **{f"{C.OPTION_LABELS[o]}": [100.0 * float(a.ev.value[o, k]) for k in range(3)] for o in range(3)},
        "Beste Option": [C.OPTION_LABELS[o] for o in a.best_known],
    })
    st.dataframe(known, hide_index=True, width="stretch", column_config={"Wahrscheinlichkeit": PCT1, "Siegen": PCT, "Remis": PCT, "Verlieren": PCT})
    st.plotly_chart(build_known(a), width="stretch", key="known_chart")
    st.caption("T gewinnt die Endrunde je Ergebnis von V–W und Option; bei gleichem Wert (Toleranz 10⁻¹²) steht die frühere Option der Reihe Siegen, Remis, Verlieren in der Spalte „Beste Option“.")

# --- Kernfrage -------------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Wann ist Verlieren besser als Siegen?")
_show(ev.verdict_choice(a))
_show(ev.verdict_sure(a))
if settings.informed:
    _show(ev.verdict_informed(a))

st.markdown("---")

# --- Experimente -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Was ändert die Mitnahme in dieser Lage?")
st.caption("Dieselbe Lage der Seitenleiste bei allen Mitnahme-Werten von 0 bis 1 in Schritten von 0,05 (exakt, T kennt V–W nicht). Die Linien springen nur an den gepunkteten Stellen 1/3, 1/2, 2/3 und 1: dazwischen ändert c die Reihenfolge der Punkte nicht, nur ihre Abstände.")
sweep = _sweep(settings.seed)
st.plotly_chart(build_sweep_levels(sweep), width="stretch", key="sweep_levels_chart")
st.plotly_chart(build_sweep_gain(sweep), width="stretch", key="sweep_gain_chart")
_show(ev.verdict_sweep_c(sweep))

st.subheader("🔬 Experiment 2: Wie oft lohnt Verlieren, über viele Lagen?")
_grid = _grids()["main"]
st.caption(f"{ev.nde(_grid.n)} gewürfelte Lagen ({len(C.GRID_BLOCK_SEEDS)} feste Zufalls-Seeds zu je {ev.nde(C.GRID_BLOCK_SIZE)} Lagen, Stärken Normal(0, {C.SIGMA_ELO:.0f}) Elo), vorgerechnet in `data/lagen.npz`; die gleichen Lagen für alle Mitnahme-Werte. "
           + ("Mit Kenntnis von V–W zählt jedes Paar aus Lage und Ergebnis von V–W mit der Wahrscheinlichkeit des Ergebnisses." if settings.informed else "T kennt V–W nicht; jede Lage zählt einmal.") + " Unabhängig von der Seitenleiste.")
grid_rows = _grid_rows(settings.informed)
table = pd.DataFrame({
    "Mitnahme c": [r["c"] for r in grid_rows],
    "T sicher weiter (auch bei Niederlage)": [100.0 * r["sure_share"] for r in grid_rows],
    "Verlieren lohnt (alle Lagen)": [100.0 * r["better_l"] for r in grid_rows],
    "Verlieren lohnt (sichere Lagen)": [100.0 * r["sure_better_share"] for r in grid_rows],
    "Remis lohnt (alle Lagen)": [100.0 * r["better_d"] for r in grid_rows],
    "Mittlere Änderung durch Verlieren (sichere Lagen, Prozentpunkte)": [100.0 * r["sure_mean_gain"] for r in grid_rows],
    "Größter Gewinn durch Verlieren (sichere Lagen, Prozentpunkte)": [100.0 * r["sure_max_gain"] for r in grid_rows],
    "Spanne über die fünf Zufalls-Seeds (alle Lagen)": [f"{de(100.0 * r['better_l_blocks'][0], 2)} bis {de(100.0 * r['better_l_blocks'][1], 2)} %" for r in grid_rows],
})
st.dataframe(table, hide_index=True, width="stretch", column_config={
    "Mitnahme c": st.column_config.NumberColumn(format="%.1f"), "T sicher weiter (auch bei Niederlage)": PCT, "Verlieren lohnt (alle Lagen)": PCT3, "Verlieren lohnt (sichere Lagen)": PCT3,
    "Remis lohnt (alle Lagen)": PCT3, "Mittlere Änderung durch Verlieren (sichere Lagen, Prozentpunkte)": PP, "Größter Gewinn durch Verlieren (sichere Lagen, Prozentpunkte)": PP})
st.plotly_chart(build_grid(grid_rows), width="stretch", key="grid_chart")
_show(ev.verdict_grid(grid_rows, settings.informed))
if settings.informed:
    voi = pd.DataFrame({"Mitnahme c": [r["c"] for r in grid_rows], "Wert des Wissens um V–W (Mittel, Prozentpunkte)": [100.0 * r["voi_mean"] for r in grid_rows],
                        "Lagen, in denen das Wissen mindestens einen Prozentpunkt bringt": [100.0 * r["voi_share"] for r in grid_rows]})
    st.dataframe(voi, hide_index=True, width="stretch", column_config={"Mitnahme c": st.column_config.NumberColumn(format="%.1f"), "Wert des Wissens um V–W (Mittel, Prozentpunkte)": PP,
                                                                       "Lagen, in denen das Wissen mindestens einen Prozentpunkt bringt": PCT})
    st.caption("Wert des Wissens: Erwartung der besten Option je Ergebnis von V–W minus die beste Option ohne Kenntnis, gemittelt über die Lagen des Rasters (immer mindestens null).")

st.subheader("🔬 Experiment 3: Hängt das an der Streuung der Stärken?")
sigma_table = []
for block in _sigma_rows(settings.informed):
    for k, c_ in enumerate(block["cs"]):
        r = block["rows"][k]
        sigma_table.append({"Streuung der Elo-Stärken": block["sigma"], "Lagen": block["n"], "Mitnahme c": c_, "T sicher weiter": 100.0 * r["sure_share"],
                            "Verlieren lohnt (alle Lagen)": 100.0 * r["better_l"], "Verlieren lohnt (sichere Lagen)": 100.0 * r["sure_better_share"]})
st.caption("Dieselbe Rechnung wie in Experiment 2 mit Stärken Normal(0, 50), Normal(0, 100) (das Raster oben) und Normal(0, 150) Elo; die Streuungen 50 und 150 mit je "
           f"{ev.nde(C.GRID_SENS_SIZE)} Lagen und einem Zufalls-Seed.")
st.dataframe(pd.DataFrame(sigma_table), hide_index=True, width="stretch", column_config={
    "Streuung der Elo-Stärken": st.column_config.NumberColumn(format="%.0f"), "Lagen": st.column_config.NumberColumn(format="%d"), "Mitnahme c": st.column_config.NumberColumn(format="%.1f"),
    "T sicher weiter": PCT, "Verlieren lohnt (alle Lagen)": PCT3, "Verlieren lohnt (sichere Lagen)": PCT3})

st.subheader("🎲 Probe: gewürfelte Turniere gegen die exakte Rechnung")
st.caption(f"{C.MC_N} Turniere je Option ab dem letzten Spieltag (Ergebnis von V–W, Los, sechs Spiele der Endrunde) mit dem Zufallsgenerator der Demo (SplitMix64), der Lage, der Mitnahme und dem Zufalls-Seed der Seitenleiste; das Würfeln dauert einige Sekunden.")
if st.button("Turniere würfeln", key="probe_button"):
    with st.spinner(f"Würfle 3 mal {C.MC_N} Turniere (einige Sekunden) …"):
        probe_rows = []
        for o in range(3):
            p, se = S.probe(lage, settings.c, A.OPTIONS[o], C.MC_N, settings.seed)
            probe_rows.append((o, p, se))
        st.session_state["probe"] = (settings, probe_rows)
if "probe" in st.session_state and st.session_state["probe"][0] == settings:
    for o, p, se in st.session_state["probe"][1]:
        st.markdown(f"**{C.OPTION_LABELS[o]}**")
        _show(ev.verdict_probe(float(a.value[o]), p, se, C.MC_N))

st.markdown("---")

# --- Grenzen ---------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Eine Gruppe und eine Endrunde mit zwei Mannschaften einer anderen Gruppe** | Y und Z sind zwei gewürfelte Mannschaften aus der Verteilung aller Stärken, nicht die zwei Besten ihrer Gruppe; stärkere Y und Z sind nicht gerechnet. Wie viele Mannschaften und Gruppen es gibt, ist nicht variiert. | – |
| **Mitgenommen wird nur das Spiel gegen die andere Mannschaft derselben Gruppe** | Andere Regeln (halbe Tabelle, alle Punkte, nur Bonuspunkte) sind nicht gerechnet; c wirkt nur auf dieses eine Spiel. | – |
| **Elo-Stärken Normal(0, 100), Remis höchstens 25 %** | Andere Streuungen verschieben die Anteile (Experiment 3: 50, 100, 150); ein anderer Remisanteil ist nicht gerechnet, und die Remis-Formel macht Siege des Schwächeren ab 338,0 Elo Abstand unmöglich. | – |
| **Keine Form, kein Zustand, keine Absprache** | Ob eine Mannschaft nach Sieg oder Niederlage stärker oder schwächer spielt, und ob T und U sich absprechen, ist nicht modelliert; T und U spielen ihr Ergebnis nicht aus, T wählt es. | Spielplanreihenfolge (Form als Zustand); [`group-knockout-demo`](https://sebastianhanisch-group-knockout-demo.streamlit.app/) (Absprache am letzten Spieltag) |
| **Gewinn gemessen, nicht Kosten** | Gemessen wird nur P(T gewinnt die Endrunde). Prämien, Ruf, Verletzungsrisiko, Folgen für die Platzierung in der Gruppe und Strafen für absichtliches Verlieren sind nicht modelliert. | Draft-Lotterie ohne Tanking |
| **Gleichzeitiger letzter Spieltag, T kennt V–W nicht** | Der Schalter „T kennt das Ergebnis von V–W“ rechnet die zeitversetzte Konstellation; T und V–W bleiben ohne Zustand und ohne Absprache. | [`group-knockout-demo`](https://sebastianhanisch-group-knockout-demo.streamlit.app/) |
| **Ein einzelner Gewinn gegen die gesamte Verteilung der Lagen** | Ob sich ein Anreiz von wenigen Prozentpunkten gegen den Zufall der Endrunde als Verzerrung zeigt, wird hier nicht gemessen. | Rauschen oder Verzerrung? |
| **Verlieren wird nur im Spiel T–U gewählt** | Absichtliches Verlieren in einer anderen Spielrunde (etwa am Anfang eines Schweizer Turniers) ist ein anderes Modell. | Swiss Gambit |
"""
)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        """
**Annahmen:** Elo-Stärken Normal(0, 100) für alle sechs Mannschaften, Elo-Erwartung 1 / (1 + 10^(Abstand / 400)), Remis höchstens 25 % (bei großem Abstand höchstens 2 · min(e, 1 − e)); alle Partien unabhängig; Gruppe mit dem Spielplan T–V, U–W, T–W, U–V, T–U, V–W;
die Endrunde aus T, dem Begleiter und zwei gewürfelten Mannschaften Y, Z; Startpunkte der Endrunde = c mal die Punkte aus dem Stufe-1-Spiel gegen die andere Mannschaft derselben Gruppe; Los bei Gleichstand (gleiche Anteile).

**Grenzen:** nur eine Gruppe, nur das Spiel gegen die andere Mannschaft derselben Gruppe wird mitgenommen, keine Form, keine Absprache, keine echten Mannschaften oder Daten. Der Gewinn von T ist die Wahrscheinlichkeit, die Endrunde zu gewinnen; Kosten des Verlierens sind nicht modelliert.
Die Literatur zur Anreizverträglichkeit von zweistufigen Turnieren (Csató 2022, siehe 📐) betrachtet ein anderes Maß; die Demo sagt nichts darüber, ob eine bestimmte Mitnahme in einem echten Turnier besonders gut oder schlecht ist.

**Bekannte Probleme und Unsicherheiten:** Die Anteile in den Experimenten 2 und 3 sind Stichproben gewürfelter Lagen (Standardfehler und Spanne über die Zufalls-Seeds stehen in der README); seltene Lagen (wenige Zehntel Prozent) sind mit 20.000 Lagen nur grob getroffen.
Das Raster ist in float32 gespeichert (Rundungsfehler unter 10⁻⁶); kein Gewinn liegt näher als 5 · 10⁻⁷ an der Schwelle von einem Prozentpunkt. Im Browser mit echten Klicks ist die Demo nicht getestet, nur mit Streamlits AppTest; die Tests laufen in der CI unter Linux.
        """
    )

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/verlieren-lohnt-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Stärken von sechs Mannschaften, die Ergebnisse der ersten beiden Spieltage und der Anteil $c$ der mitgenommenen Punkte. Gesucht ist $P_o$, die Wahrscheinlichkeit, dass T die Endrunde gewinnt, wenn T im letzten Gruppenspiel gegen U das Ergebnis $o$ erzielt.

| Symbol | Bedeutung |
|---|---|
| $e_{ab}$, $d_{ab}$ | Elo-Erwartung und Remiswahrscheinlichkeit einer Partie zwischen $a$ und $b$ |
| $k$, $\pi_k$ | Ergebnis von V gegen W und seine Wahrscheinlichkeit |
| $q_o(k, X)$ | Wahrscheinlichkeit, dass T und der Begleiter $X$ weiterkommen |
| $w_o(X)$ | Wahrscheinlichkeit, dass T mit dem Begleiter $X$ die Endrunde gewinnt |
| $c$, $s_i$ | Anteil der mitgenommenen Punkte; Startpunkte der Mannschaft $i$ in der Endrunde |
| $b_T$, $b_X$ | Punkte aus dem Gruppenspiel zwischen T und $X$ |
| $y$, $\bar y$ | Punkte von Y und von Z aus ihrem Spiel gegeneinander |
| $\omega$, $p(\omega)$, $t(\omega)$ | ein Ergebnis der sechs Endrundenspiele, seine Wahrscheinlichkeit, Zahl der Mannschaften an der Spitze |
| $G_i(\omega)$ | Punkte der Mannschaft $i$ aus ihren drei Endrundenspielen |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/verlieren-lohnt-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gegeben:** Stärken $r_T, r_U, r_V, r_W, r_Y, r_Z$, die Ergebnisse der ersten beiden Spieltage (die Lage), die Mitnahme $c \in [0, 1]$. **Gesucht:** $P_o$, die Wahrscheinlichkeit, dass T die Endrunde gewinnt, wenn T im Spiel T–U die Option
$o \in \{\text{Siegen}, \text{Remis}, \text{Verlieren}\}$ (3, 1 oder 0 Punkte) wählt, und der Unterschied $\Delta_o = P_o - P_{\text{Siegen}}$.

| Symbol | Bedeutung |
|---|---|
| $e_{ab}$ | Elo-Erwartung von a gegen b |
| $d_{ab}$ | Remiswahrscheinlichkeit der Partie a–b |
| $n_i$ | Punkte von Mannschaft $i$ der Gruppe nach zwei Spieltagen |
| $k$ | Ergebnis von V–W aus Sicht von V (3, 1 oder 0 Punkte) mit Wahrscheinlichkeit $\pi_k$ |
| $\mathcal{Q}$ | die zwei Mannschaften, die weiterkommen (Zufallsmenge wegen des Loses) |
| $X$ | der Begleiter von T in der Endrunde (U, V oder W) |
| $b_T,\ b_X$ | Punkte von T und $X$ im Stufe-1-Spiel T–$X$ |
| $s_i$ | Startpunkte der Endrunde, $c$ mal die mitgenommenen Punkte |
| $G_i$ | Punkte aus den drei Spielen der Endrunde |

**Partie.**

$$e_{ab} = \frac{1}{1 + 10^{(r_b - r_a)/400}}, \qquad d_{ab} = \min\bigl(0{,}25,\ 2 \min(e_{ab}, 1 - e_{ab})\bigr)$$

$$P(a \text{ gewinnt}) = e_{ab} - \tfrac{1}{2} d_{ab}, \qquad P(\text{Remis}) = d_{ab}, \qquad P(b \text{ gewinnt}) = 1 - e_{ab} - \tfrac{1}{2} d_{ab}$$

**Qualifikation.** Nach dem letzten Spieltag hat T $n_T + o$ Punkte, U $n_U + (3 - o)$ (bei Remis 1), V $n_V + k$ und W $n_W + (3 - k)$ (bei Remis 1). Bei Punktgleichheit an der Grenze der zwei Plätze wählt das Los gleichverteilt: liegen $m$ Mannschaften auf der Grenze
und sind noch $s$ Plätze frei, ist jede der $\binom{m}{s}$ Teilmengen gleich wahrscheinlich. Mit $q_o(k, X) = P(\mathcal{Q} = \{T, X\} \mid o, k)$:

$$P_o = \sum_{k} \pi_k \sum_{X \in \{U, V, W\}} q_o(k, X)\; w_o(X)$$

Dabei ist $w_o(X)$ die Wahrscheinlichkeit, dass T die Endrunde mit Begleiter $X$ gewinnt.

**Endrunde.** Die vier Mannschaften T, $X$, Y, Z spielen sechs Partien; es gibt $3^6 = 729$ Ergebnisse $\omega$ mit der Wahrscheinlichkeit $p(\omega)$ (Produkt der sechs Partiewahrscheinlichkeiten). Mit den Startpunkten

$$s_T = c\, b_T, \quad s_X = c\, b_X, \quad s_Y = c\, y, \quad s_Z = c\, \bar y$$

(dabei ist $y$ die Punktzahl von Y im Spiel Y–Z und $\bar y$ die von Z: $\bar y = 0, 1, 3$ für $y = 3, 1, 0$) und den Punkten $G_i(\omega)$ aus den sechs Spielen gewinnt, wer $s_i + G_i(\omega)$ am größten hat; bei Gleichstand an der Spitze teilen die $t(\omega)$ Mannschaften an der Spitze gleich:

$$w_o(X) = \sum_{\omega} p(\omega)\, \frac{\mathbf{1}\bigl[\,s_T + G_T(\omega) = \max_i (s_i + G_i(\omega))\,\bigr]}{t(\omega)}$$

**Warum $P_o$ stufenweise von $c$ abhängt.** Ob eine Mannschaft $i$ mehr Punkte hat als $j$, hängt vom Vorzeichen von $(G_i - G_j) + c\,(b_i - b_j)$ ab, mit ganzzahligem $G_i - G_j$ und $b_i - b_j \in \{-3, \dots, 3\}$. Das Vorzeichen ändert sich nur bei $c\,|b_i - b_j| = |G_i - G_j|$, im Bereich
$0 < c \le 1$ also nur an den Stellen $c \in \{1/3,\ 1/2,\ 2/3,\ 1\}$. Zwischen zwei Sprungstellen sind alle Vergleiche gleich ausgegangen, und $P_o$ ist konstant. Das gilt für jede Lage und jede Option. Für $0 < c < 1/3$ ist $c\,|b_i - b_j| < 1 \le |G_i - G_j|$, sobald $G_i \ne G_j$ (Spielpunkte verschieden): die mitgenommenen Punkte entscheiden also nur zwischen Mannschaften mit gleichen Spielpunkten.

**Wann lohnt Verlieren?** Verlieren lohnt, wenn $\Delta_{\text{Verlieren}} \ge 0{,}01$. Bei $c = 0$ enthält die Endrunde nichts aus der Gruppe: der Verlust von T–U ändert nur, wer Begleiter wird (über $q_o$), nicht die Startpunkte. Mit $c > 0$ kostet die Niederlage T $3c$ Startpunkte und gibt dem Begleiter U $3c$ (wenn U der Begleiter wird).

**Wert des Wissens um V–W.** Kennt T das Ergebnis $k$, wählt T $\max_o P_o(k)$ je $k$:

$$\mathrm{VOI} = \sum_k \pi_k \max_o P_o(k) - \max_o \sum_k \pi_k P_o(k) \ \ge\ 0$$

**Literatur.** L. Csató (2022): *How to design a multistage tournament when some results are carried over?*, [OR Spectrum](https://doi.org/10.1007/s00291-022-00671-2) (frei lesbar, Open Access). Er betrachtet Turniere, in denen die Ergebnisse gegen mit weiterkommende Mannschaften in die nächste Gruppenphase mitgenommen und die übrigen gestrichen werden. Dort kann eine Mannschaft durch ein schwächeres Spiel echt besser dastehen (mehr Punkte oder bei gleichen Punkten die bessere Tordifferenz in der nächsten Runde; Proposition 1). Anreizverträglich ist es, alle Vorrundenergebnisse oder keine zu übernehmen (Proposition 2); er schlägt vor, die Hälfte der Punkte aus allen Vorrundenspielen mitzunehmen. Diese Demo misst etwas anderes (die Chance auf den Titel der Endrunde) und nimmt nur das Spiel gegen die andere Mannschaft derselben Gruppe mit.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Wettbewerbsverzerrung: Reihenfolge und Anreize](https://sebastianhanisch.net/konzepte-wettbewerbsverzerrung.html)."
)
