"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: lädt app.py mit den Standardeinstellungen, klickt jeden Button, fährt jeden Regler an seine Grenzen und prüft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere st.plotly_chart-Aufrufe ohne eindeutiges key= können zufällig identischen Inhalt rendern
und kollidieren) und `StreamlitAPIException` bei Reglern mit berechneten Grenzen."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import mit_constants as C
import mit_evaluation as ev

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "▶"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _metrics(at):
    return {m.label: m.value for m in at.metric}


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


# --- Erweiterung für diese Demo ---------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", list(C.PRESETS))
def test_every_preset_runs_and_shows_the_exact_result_for_its_settings(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    a = ev.analyse(ev.Settings(**C.PRESETS[name]))
    m = _metrics(at)
    assert m["Siegen: T gewinnt die Endrunde"] == ev.pct(float(a.value[0]))
    assert m["Remis: T gewinnt die Endrunde"] == ev.pct(float(a.value[1]))
    assert m["Verlieren: T gewinnt die Endrunde"] == ev.pct(float(a.value[2]))
    assert m["Auch bei Niederlage sicher weiter"] == ("ja" if a.sure_loss else "nein")


def test_the_app_passes_every_control_to_the_right_setting():
    """Schlüsselwörter statt Reihenfolge (feedback_settings_dataclass_keyword_args): jeder Regler wirkt auf seine Größe."""
    at = _fresh_app()
    at.sidebar.slider(key="c_slider").set_value(0.35)
    at.sidebar.number_input(key="seed_input").set_value(130)
    at.sidebar.toggle(key="informed_toggle").set_value(True)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    a = ev.analyse(ev.Settings(c=0.35, seed=130, informed=True))
    assert _metrics(at)["Verlieren: T gewinnt die Endrunde"] == ev.pct(float(a.value[2]))
    assert _metrics(at)["Siegen: T gewinnt die Endrunde"] == ev.pct(float(a.value[0]))


def test_the_informed_switch_adds_the_known_table_and_the_verdict():
    at = _fresh_app()
    texts = " ".join(e.value for e in list(at.warning) + list(at.info) + list(at.success))
    assert "Beste Option je Ergebnis von V–W" not in texts and "Mit Kenntnis" not in " ".join(m.value for m in at.markdown)
    at.sidebar.toggle(key="informed_toggle").set_value(True).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert any("Mit Kenntnis von V–W (Gijón-Konstellation)" in m.value for m in at.markdown)
    texts = " ".join(e.value for e in list(at.warning) + list(at.info) + list(at.success))
    assert "Beste Option je Ergebnis von V–W" in texts
    assert any("Wert des Wissens" in str(df.value.columns.tolist()) for df in at.dataframe)      # Raster mit Wert des Wissens
    at.sidebar.toggle(key="informed_toggle").set_value(False).run(timeout=TIMEOUT)
    assert not [m for m in at.markdown if "Mit Kenntnis von V–W (Gijón-Konstellation)" in m.value]


@pytest.mark.parametrize("c", [C.C_MIN, C.C_MAX])
@pytest.mark.parametrize("informed", [False, True])
def test_corners_of_the_controls_do_not_raise(c, informed):
    for seed in (0, C.SEED_MAX):
        at = _fresh_app()
        at.sidebar.slider(key="c_slider").set_value(c)
        at.sidebar.number_input(key="seed_input").set_value(seed)
        at.sidebar.toggle(key="informed_toggle").set_value(informed)
        at.run(timeout=TIMEOUT)
        assert not at.exception, (c, seed, informed, [str(e) for e in at.exception])


def test_the_probe_button_shows_three_verdicts_and_they_vanish_after_a_change():
    at = _fresh_app()
    assert not [s for s in list(at.success) + list(at.warning) if "gewürfelte Turniere" in s.value]
    next(b for b in at.button if b.key == "probe_button").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    shown = [s for s in list(at.success) + list(at.warning) if "gewürfelte Turniere" in s.value]
    assert len(shown) == 3 and all(f"{C.MC_N} gewürfelte Turniere" in s.value for s in shown)
    at.sidebar.slider(key="c_slider").set_value(0.5).run(timeout=TIMEOUT)
    assert not [s for s in list(at.success) + list(at.warning) if "gewürfelte Turniere" in s.value]


def test_page_has_the_sections_and_the_tables():
    at = _fresh_app()
    headers = " ".join(m.value for m in at.markdown)
    for text in ("🧭 Eine Lage Schritt für Schritt", "🎯 Ergebnis (exakt)", "❓ Kernfrage", "🚧 Wo die Annahmen enden", "Schritt 1", "Schritt 2", "Schritt 3"):
        assert text in headers or any(text in sub.value for sub in at.subheader), text
    labels = [e.label for e in at.expander]
    assert "📐 Mathematische Formulierung" in labels and "⚠️ Annahmen, Grenzen und bekannte Probleme" in labels
    subs = [sub.value for sub in at.subheader]
    assert any(v.startswith("🔬 Experiment 1") for v in subs) and any(v.startswith("🔬 Experiment 2") for v in subs) and any(v.startswith("🔬 Experiment 3") for v in subs)
    assert len(at.dataframe) >= 7      # Spiele (Erklärung), Tabelle, Spiele, Optionen, Endrunde, Raster, Streuung


def test_the_intro_numbers_come_from_the_grid_file():
    """Die Zahlen der Einleitung sind aus dem Raster gebildet (nicht von Hand getippt): sie stehen im Text und stimmen mit `grid_rows` überein."""
    import mit_grid as G

    rows = ev.grid_rows(G.load_grids(), False)
    at = _fresh_app()
    intro = next(m.value for m in at.markdown if m.value.lstrip().startswith("**Eine Mannschaft ist vor dem letzten Gruppenspiel"))
    assert ev.pct(rows[0]["better_l"], 2) in intro and ev.pct(rows[0]["sure_better_share"], 1) in intro
