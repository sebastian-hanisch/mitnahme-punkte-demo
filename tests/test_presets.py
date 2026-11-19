"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, die Eigenschaft jeder Lage; Permalink (Begrenzen, Einrasten, Schalter)."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import mit_constants as C
import mit_evaluation as ev
import mit_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds_and_on_the_grid():
    for name, p in C.PRESETS.items():
        assert C.C_MIN <= p["c"] <= C.C_MAX and abs(p["c"] / C.C_STEP - round(p["c"] / C.C_STEP)) < 1e-9, name
        assert 0 <= p["seed"] <= C.SEED_MAX and isinstance(p["informed"], bool), name


def test_default_preset_equals_the_default_settings():
    assert ev.Settings(**C.PRESETS[next(iter(C.PRESETS))]) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def _a(name):
    return ev.analyse(ev.Settings(**C.PRESETS[name]))


def test_the_presets_have_the_property_their_name_and_help_text_claim():
    """Jede Lage wird gerechnet: die behauptete Eigenschaft steht hier (Bänder: halbe Einheit der letzten genannten Stelle)."""
    a0 = _a("Verlieren lohnt ohne Mitnahme (c = 0)")
    assert a0.sure_loss and a0.gain_l == pytest.approx(0.1800, abs=5e-5) and a0.best == 2 and a0.table == (6, 2, 1, 1)
    assert _a("Dieselbe Lage, Mitnahme c = 0,2").gain_l == pytest.approx(0.0410, abs=1e-3) and _a("Dieselbe Lage, Mitnahme c = 0,2").gain_l >= ev.GAIN
    half = _a("Dieselbe Lage, Mitnahme c = 0,5")
    assert half.gain_l == pytest.approx(-0.0790, abs=1e-3) and half.best == 0 and half.sure_loss
    assert _a("Dieselbe Lage, volle Mitnahme (c = 1)").gain_l == pytest.approx(-0.3240, abs=1e-3)
    remis = _a("Remis lohnt mehr als der Sieg (c = 0)")
    assert remis.gain_d >= 0.06 and remis.gain_l < 0.0 and remis.best == 1
    unsure = _a("T nicht sicher weiter: Siegen ist besser (c = 0,5)")
    assert not unsure.sure_loss and unsure.best == 0 and unsure.value[0] - max(unsure.value[1], unsure.value[2]) > 0.2
    known = _a("T kennt V–W: Verlieren lohnt bei einem Ergebnis (c = 0,5)")
    assert known.settings.informed and known.gain_l < 0.0           # ohne Kenntnis lohnt Verlieren nicht
    loss_better = [k for k in range(3) if known.ev.value[2, k] - known.ev.value[0, k] >= ev.GAIN and known.ev.sure[2, k]]
    assert loss_better == [1] and known.best_known[1] == 2            # nur beim Ergebnis „Remis“ von V–W (Verlieren: 23,65 % gegen 14,91 % beim Siegen)
    assert known.ev.value[2, 1] - known.ev.value[0, 1] == pytest.approx(0.1040, abs=5e-4)


def test_the_same_lage_changes_only_through_c_in_the_three_c_presets():
    names = ["Verlieren lohnt ohne Mitnahme (c = 0)", "Dieselbe Lage, Mitnahme c = 0,2", "Dieselbe Lage, Mitnahme c = 0,5", "Dieselbe Lage, volle Mitnahme (c = 1)"]
    lagen = {ev.analyse(ev.Settings(**C.PRESETS[n])).lage for n in names}
    assert len(lagen) == 1
    assert [C.PRESETS[n]["c"] for n in names] == [0.0, 0.2, 0.5, 1.0]


def test_snap_and_to_bool():
    spec = P.SETTING_SPECS["c_slider"]
    assert P.snap(0.33, spec) == 0.35 and P.snap(9.0, spec) == C.C_MAX and P.snap(-1.0, spec) == C.C_MIN
    assert P.to_bool("True") is True and P.to_bool("false") is False and P.to_bool("1") is True and P.to_bool(0) is False
    with pytest.raises(ValueError):
        P.to_bool("vielleicht")


def test_permalink_sets_clamped_snapped_values_and_switches():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.query_params["c"] = "0.33"
    at.query_params["info"] = "True"
    at.query_params["seed"] = "-5"
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    s = at.session_state
    assert s["c_slider"] == 0.35 and s["informed_toggle"] is True and s["seed_input"] == 0


def test_permalink_clamps_large_values():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.query_params["c"] = "7"
    at.query_params["seed"] = "99999999"
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.session_state["c_slider"] == C.C_MAX and at.session_state["seed_input"] == C.SEED_MAX


def test_permalink_ignores_garbage_values():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.query_params["c"] = "abc"
    at.query_params["info"] = "maybe"
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.session_state["c_slider"] == C.DEFAULT_C and at.session_state["informed_toggle"] is C.DEFAULT_INFORMED


def test_the_sweep_uses_the_fixed_grid_of_21_values_and_covers_all_steps():
    rows = ev.sweep_c(ev.analyse(ev.Settings()).lage)
    assert [r["c"] for r in rows] == list(C.SWEEP_C) and len(rows) == 21 and C.SWEEP_C[0] == 0.0 and C.SWEEP_C[-1] == 1.0
    assert abs(rows[0]["gain_l"] - 0.18) < 5e-5
    # Stufen in der Lage mit dem Standard-Zufalls-Seed: 0,05 bis 0,3 gleich; 0,35 bis 0,45 gleich; 0,55 bis 0,65 gleich; 0,7 bis 0,95 gleich
    by_c = {r["c"]: r["gain_l"] for r in rows}
    for low, high in ((0.05, 0.3), (0.35, 0.45), (0.55, 0.65), (0.7, 0.95)):
        values = [g for c, g in by_c.items() if low - 1e-9 <= c <= high + 1e-9]
        assert max(values) - min(values) < 1e-12, (low, high)
    assert by_c[0.3] != by_c[0.35] and by_c[0.45] != by_c[0.5]
