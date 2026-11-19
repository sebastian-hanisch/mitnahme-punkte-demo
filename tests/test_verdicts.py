"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier."""

import numpy as np
import pytest

import mit_algorithm as A
import mit_constants as C
import mit_evaluation as ev


def _analysis(value, qualify=(1.0, 1.0, 1.0), sure_loss_row=(True, True, True), p_v=(0.4, 0.2, 0.4), ev_value=None, best_known=(0, 0, 0), value_known=0.0):
    value = np.array(value, dtype=float)
    qualify_a = np.array(qualify, dtype=float)
    matrix = np.tile(value[:, None], (1, 3)) if ev_value is None else np.array(ev_value, dtype=float)
    evaluation = A.Evaluation(p_v=np.array(p_v), qualify=np.tile(qualify_a[:, None], (1, 3)), value=matrix, partner=np.zeros((3, 3, 3)), final_win=np.zeros((3, 3)),
                              sure=np.array([[True] * 3, [True] * 3, list(sure_loss_row)]))
    return ev.Analysis(settings=ev.Settings(), lage=None, table=(0, 0, 0, 0), ev=evaluation, value=value, qualify=qualify_a, gain_l=float(value[2] - value[0]), gain_d=float(value[1] - value[0]),
                       best=int(np.argmax(value)), sure_loss=evaluation.sure_loss_unknown(), best_known=best_known, value_known=value_known, voi=value_known - float(value.max()))


# --- Formatierung ---------------------------------------------------------------------------------------------------------------------------

def test_number_formats_use_the_decimal_comma_and_signs():
    assert ev.de(3.14159, 2) == "3,14" and ev.pct(0.12345) == "12,35 %" and ev.pct(0.5, 1) == "50,0 %"
    assert ev.pp(0.0123) == "+1,23 Prozentpunkte" and ev.pp(-0.0123) == "−1,23 Prozentpunkte"
    assert ev.pp(-1e-15) == "0,00 Prozentpunkte" and ev.pp(0.0) == "0,00 Prozentpunkte"
    assert ev.nde(20000) == "20.000" and ev.nde(999) == "999" and ev.nde(1234567) == "1.234.567"


# --- Kernfrage -------------------------------------------------------------------------------------------------------------------------------

def test_verdict_choice_loss_pays_when_it_beats_winning_by_at_least_one_point():
    kind, text = ev.verdict_choice(_analysis([0.30, 0.31, 0.3101]))                # +1,01 Prozentpunkte
    assert kind == "warning" and "Hier lohnt es sich zu verlieren" in text and "ohne Kosten des Verlierens" in text and "+1,01 Prozentpunkte" in text
    assert "Siegen 30,00 %, Remis 31,00 %, Verlieren 31,01 %" in text
    assert ev.verdict_choice(_analysis([0.30, 0.20, 0.3099]))[0] != "warning"     # +0,99 Prozentpunkte


def test_verdict_choice_draw_pays_more_than_loss():
    kind, text = ev.verdict_choice(_analysis([0.30, 0.35, 0.31]))
    assert kind == "warning" and "Remis" in text and "+5,00 Prozentpunkte" in text
    # Verlieren und Remis beide lohnen, Verlieren ist besser: Verlieren wird genannt
    kind, text = ev.verdict_choice(_analysis([0.30, 0.32, 0.36]))
    assert kind == "warning" and "zu verlieren" in text and "+6,00 Prozentpunkte" in text


def test_verdict_choice_winning_best_and_no_clear_difference():
    kind, text = ev.verdict_choice(_analysis([0.40, 0.30, 0.20]))
    assert kind == "success" and "Siegen ist die beste Wahl" in text and "Vorsprung des Siegens +10,00 Prozentpunkte" in text
    assert ev.verdict_choice(_analysis([0.40, 0.395, 0.20]))[0] == "info"           # Remis nur 0,5 Prozentpunkte hinter dem Siegen
    kind, text = ev.verdict_choice(_analysis([0.40, 0.395, 0.399]))
    assert kind == "info" and "Siegen 40,00 %, Remis 39,50 %, Verlieren 39,90 %" in text


def test_verdict_choice_hopeless_t():
    kind, text = ev.verdict_choice(_analysis([0.0, 0.0, 0.0], qualify=(0.0, 0.0, 0.0)))
    assert kind == "info" and "nicht mehr für die Endrunde qualifizieren" in text


def test_verdict_choice_threshold_value_is_the_documented_one():
    assert ev.GAIN == pytest.approx(0.01) and C.GAIN_PP == 1.0


# --- sicher weiter --------------------------------------------------------------------------------------------------------------------------

def test_verdict_sure_all_possible_results():
    kind, text = ev.verdict_sure(_analysis([0.3, 0.3, 0.3], sure_loss_row=(True, True, True)))
    assert kind == "info" and "in jedem möglichen Ergebnis von V–W sicher weiter" in text and "bei aussichtslosem T kostet Verlieren ebenfalls nichts" in text


def test_verdict_sure_counts_only_possible_results():
    a = _analysis([0.3, 0.3, 0.3], qualify=(1.0, 0.8, 0.6), sure_loss_row=(True, False, False))
    kind, text = ev.verdict_sure(a)
    assert kind == "info" and "nur in 1 von 3 möglichen Ergebnissen" in text and "beim Verlieren: 60,00 %, beim Siegen: 100,00 %" in text
    # das dritte Ergebnis ist unmöglich: nur zwei zählen
    b = _analysis([0.3, 0.3, 0.3], sure_loss_row=(True, False, False), p_v=(0.7, 0.3, 0.0))
    assert "nur in 1 von 2 möglichen Ergebnissen" in ev.verdict_sure(b)[1]
    c = _analysis([0.3, 0.3, 0.3], sure_loss_row=(True, True, False), p_v=(0.7, 0.3, 0.0))
    assert "in jedem möglichen Ergebnis" in ev.verdict_sure(c)[1] and c.sure_loss is True


# --- mit Kenntnis von V–W -------------------------------------------------------------------------------------------------------------------

def test_verdict_informed_loss_pays_in_one_result():
    ev_value = [[0.30, 0.30, 0.30], [0.30, 0.30, 0.30], [0.20, 0.45, 0.20]]
    a = _analysis([0.26, 0.26, 0.26], ev_value=ev_value, best_known=(0, 2, 0), value_known=0.31)
    kind, text = ev.verdict_informed(a)
    assert kind == "warning" and "Mit Kenntnis lohnt Verlieren bei: V–W remis" in text
    assert "V gewinnt: Siegen, V–W remis: Verlieren, W gewinnt: Siegen" in text
    assert "von 26,00 % (ohne Kenntnis) auf 31,00 % (mit Kenntnis)" in text and "Wert des Wissens um V–W +5,00 Prozentpunkte" in text


def test_verdict_informed_no_loss_gain_is_info():
    a = _analysis([0.3, 0.2, 0.1], best_known=(0, 0, 0), value_known=0.3)
    kind, text = ev.verdict_informed(a)
    assert kind == "info" and "bei keinem der drei Ergebnisse" in text
    assert "von 30,00 % (ohne Kenntnis) auf 30,00 % (mit Kenntnis)" in text and "Wert des Wissens um V–W 0,00 Prozentpunkte" in text


# --- Sweep und Raster -----------------------------------------------------------------------------------------------------------------------

def _sweep_rows(gains):
    cs = C.SWEEP_C[: len(gains)]
    return [{"c": c, "gain_l": g, "gain_d": 0.0, "win": 0.3, "draw": 0.3, "loss": 0.3 + g, "voi": 0.0} for c, g in zip(cs, gains)]


def test_verdict_sweep_c_lists_the_values_where_loss_pays():
    rows = _sweep_rows([0.18, 0.04, 0.0099, -0.2])
    kind, text = ev.verdict_sweep_c(rows)
    assert kind == "warning" and "+18,00 Prozentpunkte bei c = 0,00" in text and "−20,00 Prozentpunkte bei c = 0,15" in text
    assert "bei 2 von 4 Mitnahme-Werten: 0,00, 0,05." in text
    kind, text = ev.verdict_sweep_c(_sweep_rows([-0.1, -0.2]))
    assert kind == "success" and "bei 0 von 2 Mitnahme-Werten: bei keinem." in text


def _grid_row(c, better_l, sure_better=0.0, n=20000):
    return {"c": c, "n": n, "better_l": better_l, "sure_better_share": sure_better}


def test_first_zero_c_needs_every_larger_value_to_be_zero_too():
    rows = [_grid_row(0.0, 0.02), _grid_row(0.2, 0.001), _grid_row(0.4, 0.0), _grid_row(0.5, 0.0)]
    assert ev.first_zero_c(rows) == 0.4
    assert ev.first_zero_c([_grid_row(0.0, 0.02), _grid_row(0.2, 0.0), _grid_row(0.4, 0.001), _grid_row(0.5, 0.0)]) == 0.5
    assert ev.first_zero_c([_grid_row(0.0, 0.02), _grid_row(0.2, 0.001)]) is None
    assert ev.first_zero_c([_grid_row(0.0, 0.02), _grid_row(0.2, 0.0)]) == 0.2


def test_verdict_grid_three_cases():
    base = [_grid_row(0.0, 0.0209, 0.1507), _grid_row(0.2, 0.0016, 0.0131)]
    kind, text = ev.verdict_grid(base + [_grid_row(0.4, 0.0), _grid_row(1.0, 0.0)], informed=False)
    assert kind == "info" and "Ohne Mitnahme (c = 0) lohnt Verlieren in 2,09 % aller Lagen, unter den Lagen mit sicherem Weiterkommen in 15,1 %" in text
    assert "Bei c = 0,2 sind es 0,16 % aller Lagen" in text and "ab c = 0,4 kommt es bei keinem Mitnahme-Wert des Rasters in einer der 20.000 Lagen vor" in text
    kind, text = ev.verdict_grid([_grid_row(0.0, 0.0209, 0.15), _grid_row(0.2, 0.0), _grid_row(1.0, 0.0)], informed=False)
    assert "für alle Mitnahme-Werte c > 0 des Rasters kommt es in keiner der 20.000 Lagen vor" in text
    kind, text = ev.verdict_grid(base + [_grid_row(1.0, 0.0004)], informed=False)
    assert "bei der größten Mitnahme c = 1,0 noch 0,04 %" in text
    informed_rows = [dict(r, pairs=59675) for r in [_grid_row(0.0, 0.0209, 0.15), _grid_row(0.2, 0.0), _grid_row(1.0, 0.0)]]
    text = ev.verdict_grid(informed_rows, informed=True)[1]
    assert "aller Paare aus Lage und Ergebnis von V–W (gewichtet)" in text and "unter den Paaren mit sicherem Weiterkommen" in text and "in keinem der 59.675 möglichen Paare vor" in text


# --- Probe ---------------------------------------------------------------------------------------------------------------------------------

def test_pct_nz_never_shows_a_nonzero_share_as_zero():
    assert ev.pct_nz(0.0) == "0,00 %" and ev.pct_nz(0.0209) == "2,09 %" and ev.pct_nz(0.000013) == "0,001 %" and ev.pct_nz(0.0000001, 2) == "0,00001 %"
    assert ev.pct_nz(0.5, 1) == "50,0 %"


def test_verdict_probe_thresholds_and_numbers():
    kind, text = ev.verdict_probe(0.50, 0.505, 0.005, 20000)                                     # 1,0 Standardfehler
    assert kind == "success" and "20000 gewürfelte Turniere" in text and "50,50 %" in text and "Standardfehler 0,50 %" in text and "gegen exakt 50,00 %" in text and "Abstand 1,0 Standardfehler" in text
    assert ev.verdict_probe(0.50, 0.5149, 0.005, 20000)[0] == "success"                          # 2,98 Standardfehler
    kind, text = ev.verdict_probe(0.50, 0.516, 0.005, 20000)                                    # 3,2 Standardfehler
    assert kind == "warning" and "um mehr als drei Standardfehler" in text
    assert ev.verdict_probe(0.0, 0.0, 0.0, 100)[0] == "success" and ev.verdict_probe(0.0, 0.1, 0.0, 100)[0] == "warning"
