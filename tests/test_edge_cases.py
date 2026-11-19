"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen (DEMO-PLAYBOOK §12): Gleichstände, entartete Lagen, Extremwerte der Regler, Grenzen inklusive."""

import numpy as np
import pytest

import mit_algorithm as A
import mit_constants as C
import mit_evaluation as ev
import mit_scenario as S
from mit_algorithm import Lage

# T hat 0 Punkte (V und W haben T geschlagen), U 6: nach dem letzten Spieltag hat T höchstens 3 und mindestens zwei Mannschaften mehr, egal wie V–W ausgeht
HOPELESS = Lage(ratings=(0.0,) * 6, tv=0, uw=3, tw=0, uv=3, yz=1)


def test_hopeless_t_has_zero_chance_in_every_option_and_for_every_c():
    assert A.stage1_table(HOPELESS) == (0, 6, 3, 3)
    for c in (0.0, 0.5, 1.0):
        e = A.conditional_values(HOPELESS, c)
        assert (e.qualify == 0.0).all() and (e.value == 0.0).all() and not e.sure.any()
    a = ev.analyse_lage(HOPELESS, ev.Settings(c=0.5))
    assert a.gain_l == 0.0 and a.gain_d == 0.0 and a.best == 0
    kind, text = ev.verdict_choice(a)
    assert kind == "info" and "nicht mehr für die Endrunde qualifizieren" in text


def test_c_at_both_ends_of_the_slider_is_finite_and_consistent():
    for seed in (1, 2, 3, 500):
        lage = S.make_lage(seed)
        for c in (C.C_MIN, C.C_MAX):
            e = A.conditional_values(lage, c)
            assert np.isfinite(e.value).all() and (e.value >= 0).all() and (e.value <= e.qualify + 1e-12).all()


def test_extreme_strengths_do_not_overflow():
    """Stärkeabstände von 10^9 Elo: Erwartung exakt 0 oder 1, kein Überlauf, die Endrunde bleibt eine Wahrscheinlichkeit."""
    ratings = (1e9, -1e9, 0.0, 5e8)
    probs = A.endround_win_probs(ratings, (0, 0, 0, 0))
    assert np.isfinite(probs).all() and probs.sum() == pytest.approx(1.0, abs=1e-12) and probs[0] == pytest.approx(1.0, abs=1e-12)
    assert A.result_probs(1e9, -1e9) == (1.0, 0.0, 0.0)


def test_all_equal_teams_and_all_equal_points_have_no_preference_between_options_at_c_zero():
    """Gleiche Stärken, gleiche Punkte: bei c = 0 ändert die Option nur, wer in die Endrunde kommt, und alle sind gleich stark: P(T gewinnt) ist Qualifikation / 4."""
    lage = Lage(ratings=(0.0,) * 6, tv=1, uw=1, tw=1, uv=1, yz=1)
    e = A.conditional_values(lage, 0.0)
    assert e.value == pytest.approx(e.qualify / 4.0, abs=1e-12)


def test_three_way_tie_on_the_cut_gives_t_one_third_of_the_second_place():
    """T, U und V mit gleich vielen Punkten auf Platz 2 hinter W: jede Mannschaft hat 1/3 (zwei Gleichauf und ein Platz: 1/2, drei Gleichauf und ein Platz: 1/3)."""
    sets = A.top_two_sets((3, 3, 3, 9))
    assert sets[frozenset({0, 3})] == pytest.approx(1 / 3) and len(sets) == 3


def test_a_draw_in_every_game_leaves_the_qualification_to_the_last_day(alles_gleich):
    e = A.conditional_values(alles_gleich, 0.5)
    assert e.sure[0].all() and not e.sure[1].any() and not e.sure[2].any()


def test_option_indices_are_the_documented_order():
    """Siegen, Remis, Verlieren in der Reihenfolge 3, 1, 0 Punkte; Zeile 2 ist die Niederlage."""
    assert A.OPTIONS == (3, 1, 0) and C.OPTION_LABELS == ("Siegen", "Remis", "Verlieren") and C.V_LABELS[0] == "V gewinnt" and C.V_LABELS[2] == "W gewinnt"
    assert A.OPP[3] == 0 and A.OPP[1] == 1 and A.OPP[0] == 3


def test_tie_tolerance_is_smaller_than_the_smallest_real_difference():
    """Die kleinste echte Punktdifferenz in der Endrunde ist die Mitnahme-Stufe 0,05 (nur bei c im Raster des Reglers); die Toleranz 10⁻⁹ liegt weit darunter."""
    assert C.TIE_TOL < C.C_STEP * 1e-3
    # Zwei Gleichstände, die in Gleitkommazahlen nicht exakt gleich sind: 0,1 · 3 + 1 gegen 0,3 · 1 + 1 + 0 liefert 1,3 und 1,3 (bis auf ein Ulp)
    assert abs((0.1 * 3 + 1) - (0.3 + 1)) < C.TIE_TOL
    probs = A.endround_win_probs((0, 0, 0, 0), (0.1 * 3, 0.3, 0.0, 0.0))
    assert probs[0] == pytest.approx(probs[1], abs=1e-12) and probs.sum() == pytest.approx(1.0, abs=1e-12)
