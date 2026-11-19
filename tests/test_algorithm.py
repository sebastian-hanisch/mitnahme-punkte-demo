"""Einheiten des Kerns gegen Handrechnung auf Mini-Lagen (DEMO-PLAYBOOK §1b): jede Regel einzeln, mit dem Ergebnis von Hand gerechnet."""

import math

import numpy as np
import pytest

import mit_algorithm as A
import mit_constants as C
import mit_scenario as S
from mit_algorithm import Lage
from mit_rng import SplitMix64


# --- Partie: Elo-Erwartung und Ergebniswahrscheinlichkeiten ---------------------------------------------------------------------------------

def test_elo_expectation_known_values():
    """Gleich stark 1/2; 100 Elo-Punkte Vorsprung geben 1 / (1 + 10^(-1/4)) = 0,6400649... (die übliche Tabelle: 0,64); 400 Punkte 10/11."""
    assert A.elo_expectation(0, 0) == pytest.approx(0.5, abs=1e-15)
    assert A.elo_expectation(100, 0) == pytest.approx(1.0 / (1.0 + 10.0 ** -0.25), abs=1e-15)
    assert A.elo_expectation(100, 0) == pytest.approx(0.64, abs=1e-3)
    assert A.elo_expectation(400, 0) == pytest.approx(10.0 / 11.0, abs=1e-15)
    assert A.elo_expectation(0, 400) == pytest.approx(1.0 / 11.0, abs=1e-15)


def test_elo_expectation_is_antisymmetric_and_survives_absurd_gaps():
    assert A.elo_expectation(37, -12) + A.elo_expectation(-12, 37) == pytest.approx(1.0, abs=1e-15)
    assert A.elo_expectation(1e9, -1e9) == 1.0 and A.elo_expectation(-1e9, 1e9) == pytest.approx(0.0, abs=1e-290)


def test_result_probs_equal_teams_have_the_25_percent_draw():
    w, d, l = A.result_probs(0, 0)
    assert (w, d, l) == (0.375, 0.25, 0.375)


def test_result_probs_sum_to_one_and_keep_the_elo_expectation():
    """Sieg + Remis/2 ist die Elo-Erwartung e; bei großem Abstand ist das Remis auf 2 · min(e, 1 − e) begrenzt (sonst wäre eine Wahrscheinlichkeit negativ)."""
    for gap in (-900, -400, -100, 0, 50, 200, 350, 700):
        w, d, l = A.result_probs(gap, 0)
        e = A.elo_expectation(gap, 0)
        assert w + d + l == pytest.approx(1.0, abs=1e-15)
        assert w + d / 2 == pytest.approx(e, abs=1e-15)
        assert min(w, d, l) >= -1e-15
        assert d == pytest.approx(min(0.25, 2 * min(e, 1 - e)), abs=1e-15)


def test_result_probs_without_draws():
    assert A.result_probs(0, 0, draw_share=0.0) == (0.5, 0.0, 0.5)
    w, d, l = A.result_probs(100, 0, draw_share=0.0)
    assert d == 0.0 and w == pytest.approx(A.elo_expectation(100, 0), abs=1e-15)


# --- Stufe 1: Tabelle und Qualifikation ------------------------------------------------------------------------------------------------------

def test_stage1_table_by_hand():
    """tv = 3 (T schlägt V), uw = 1 (U–W Remis), tw = 0 (W schlägt T), uv = 3 (U schlägt V).
    T: 3 + 0 = 3; U: 1 + 3 = 4; V: 0 + 0 = 0; W: 1 + 3 = 4. Je Spiel 3 oder 2 Punkte: 3 + 2 + 3 + 3 = 11 = 3 + 4 + 0 + 4."""
    lage = Lage(ratings=(0.0,) * 6, tv=3, uw=1, tw=0, uv=3, yz=1)
    assert A.stage1_table(lage) == (3, 4, 0, 4)
    assert sum(A.stage1_table(lage)) == 11


def test_stage1_table_all_draws_gives_two_points_each(alles_gleich):
    assert A.stage1_table(alles_gleich) == (2, 2, 2, 2)


def test_top_two_clear_cases():
    assert A.top_two_sets((6, 3, 1, 0)) == {frozenset({0, 1}): 1.0}
    assert A.top_two_sets((0, 4, 9, 4)) == {frozenset({1, 2}): 0.5, frozenset({2, 3}): 0.5}      # Platz 2: U und W mit 4, Los


def test_top_two_ties_by_hand():
    """Drei Mannschaften auf der Grenze und ein freier Platz: jede gleich wahrscheinlich (1/3); vier Gleichauf und zwei Plätze: 6 Paare je 1/6."""
    assert A.top_two_sets((5, 3, 3, 3)) == {frozenset({0, 1}): pytest.approx(1 / 3), frozenset({0, 2}): pytest.approx(1 / 3), frozenset({0, 3}): pytest.approx(1 / 3)}
    sets = A.top_two_sets((3, 3, 3, 3))
    assert len(sets) == 6 and all(p == pytest.approx(1 / 6) for p in sets.values())
    # drei Gleichauf an der Spitze, zwei Plätze: drei Paare je 1/3, die vierte Mannschaft ist nie dabei
    assert set(A.top_two_sets((4, 4, 4, 0))) == {frozenset({0, 1}), frozenset({0, 2}), frozenset({1, 2})}


def test_top_two_probabilities_sum_to_one():
    for points in ((6, 6, 6, 0), (1, 1, 1, 1), (9, 0, 0, 0), (2, 2, 7, 7)):
        assert sum(A.top_two_sets(points).values()) == pytest.approx(1.0, abs=1e-15)


def test_sure_in_top_two_by_hand():
    assert A.sure_in_top_two((6, 3, 1, 0), 0) is True
    assert A.sure_in_top_two((3, 3, 3, 0), 0) is False      # zwei andere haben mindestens so viele Punkte: das Los kann gegen T entscheiden
    assert A.sure_in_top_two((5, 3, 3, 0), 0) is True and A.sure_in_top_two((5, 3, 3, 0), 1) is False
    assert A.sure_in_top_two((3, 3, 0, 0), 0) is True and A.sure_in_top_two((3, 3, 0, 0), 2) is False
    assert A.sure_in_top_two((2, 2, 2, 2), 3) is False


# --- Endrunde ---------------------------------------------------------------------------------------------------------------------------------

def test_endround_equal_teams_without_carry_is_one_quarter():
    probs = A.endround_win_probs((0, 0, 0, 0), (0, 0, 0, 0))
    assert probs == pytest.approx([0.25] * 4, abs=1e-12)


def test_endround_weights_are_probabilities():
    weights = A.endround_weights((120, -40, 10, 300))
    assert len(weights) == 729 and weights.sum() == pytest.approx(1.0, abs=1e-12) and weights.min() >= 0.0


def test_endround_carry_decides_the_final_by_hand():
    """Zehn Startpunkte sind mehr, als ein anderes Team in drei Spielen holen kann (9): T gewinnt mit Wahrscheinlichkeit 1."""
    probs = A.endround_win_probs((0, 0, 0, 0), (10.0, 0, 0, 0))
    assert probs[0] == pytest.approx(1.0, abs=1e-12) and probs[1:].sum() == pytest.approx(0.0, abs=1e-12)


def test_endround_two_strong_teams_split_by_hand():
    """T und X je +4000, Y und Z je −4000 (T und X schlagen Y und Z sicher, Y–Z egal): jedes der beiden strengen Teams holt 6 Punkte aus Y und Z, T–X entscheidet.
    Ohne Mitnahme: Sieg 0,375 + Hälfte des Remis (0,25 / 2, gleiche Punkte, Los) = 0,5. Mit T +3 Startpunkten (T hat X geschlagen, c = 1): Sieg und Remis reichen T allein,
    nach einer Niederlage steht es 9 : 9, Los: 0,375 + 0,25 + 0,375 / 2 = 0,8125."""
    ratings = (4000.0, 4000.0, -4000.0, -4000.0)
    assert A.endround_win_probs(ratings, (0, 0, 0, 0))[0] == pytest.approx(0.5, abs=1e-8)
    assert A.endround_win_probs(ratings, (3.0, 0, 1.0, 1.0))[0] == pytest.approx(0.8125, abs=1e-8)
    assert A.endround_win_probs(ratings, (3.0, 0, 1.0, 1.0))[1] == pytest.approx(0.1875, abs=1e-8)


def test_endround_start_points_can_be_passed_as_the_same_weights():
    ratings = (80.0, -20.0, 40.0, 150.0)
    w = A.endround_weights(ratings)
    for carry in ((0, 0, 0, 0), (1.5, 0.0, 3.0, 0.0), (0.0, 3.0, 1.0, 1.0)):
        assert A.endround_win_probs(ratings, carry, weights=w) == pytest.approx(A.endround_win_probs(ratings, carry), abs=1e-15)


# --- Zusammenbau: carried_points, final_inputs, conditional_values ------------------------------------------------------------------------------

def test_carried_points_by_the_schedule():
    """Begleiter U: das Spiel T–U ist die Option von T. Begleiter V: T–V war Spieltag 1 (tv). Begleiter W: T–W war Spieltag 2 (tw)."""
    lage = Lage(ratings=(0.0,) * 6, tv=3, uw=1, tw=0, uv=3, yz=1)
    assert A.carried_points(lage, 1, A.WIN) == (3, 0) and A.carried_points(lage, 1, A.DRAW) == (1, 1) and A.carried_points(lage, 1, A.LOSS) == (0, 3)
    assert A.carried_points(lage, 2, A.LOSS) == (3, 0)        # T schlug V
    assert A.carried_points(lage, 3, A.WIN) == (0, 3)         # W schlug T


def test_final_inputs_order_and_carry():
    lage = Lage(ratings=(10.0, 20.0, 30.0, 40.0, 50.0, 60.0), tv=3, uw=1, tw=0, uv=3, yz=0)
    ratings, carry = A.final_inputs(lage, 3, A.WIN, 0.5)
    assert ratings == (10.0, 40.0, 50.0, 60.0)                 # T, Begleiter W, Y, Z
    assert carry == (0.0, 1.5, 0.0, 1.5)                       # T–W 0 : 3, Y–Z (yz = 0) 0 : 3, mal 0,5


def test_alles_gleich_the_hand_case(alles_gleich):
    """Alle gleich stark, alle bisherigen Spiele Remis: T, U, V, W je 2 Punkte; V–W: V gewinnt 0,375, Remis 0,25, W gewinnt 0,375.
    Siegen: T hat 5, die anderen höchstens 5 (nur V oder W): T ist immer unter den ersten zwei (qualify 1); Begleiter V bei „V gewinnt“, V oder W je 1/2 bei Remis (3 : 3 gegen U mit 2), W bei „W gewinnt“.
    Remis: T 3, U 3: bei „V gewinnt“ führt V mit 5, T und U teilen Platz 2 (T mit 1/2); bei Remis von V–W haben alle vier 3: T mit 1/2; bei „W gewinnt“ wie bei V: 1/2.
    Verlieren: T hat 2, U 5: T kommt nie weiter (zwei Mannschaften haben mehr). Die Endrunde ist wegen der gleichen Startpunkte (alle Spiele Remis) und gleicher Stärken ein Spiel 1/4 : 1/4 : 1/4 : 1/4 für jeden Begleiter und jedes c."""
    for c in (0.0, 0.5, 1.0):
        ev = A.conditional_values(alles_gleich, c)
        assert ev.p_v == pytest.approx([0.375, 0.25, 0.375], abs=1e-15)
        assert ev.qualify == pytest.approx(np.array([[1, 1, 1], [0.5, 0.5, 0.5], [0, 0, 0]]), abs=1e-15)
        assert ev.value == pytest.approx(np.array([[0.25] * 3, [0.125] * 3, [0.0] * 3]), abs=1e-12)
        assert ev.partner[0] == pytest.approx(np.array([[0, 1, 0], [0, 0.5, 0.5], [0, 0, 1]]), abs=1e-15)      # Zeilen: Ergebnis von V–W; Spalten: Begleiter U, V, W
        assert ev.sure[0].all() and not ev.sure[1].any() and not ev.sure[2].any()
        assert ev.value_unknown() == pytest.approx([0.25, 0.125, 0.0], abs=1e-12)
        assert ev.qualify_unknown() == pytest.approx([1.0, 0.5, 0.0], abs=1e-15)
        assert ev.sure_loss_unknown() is False


def test_t_ueberlegen_by_hand(t_ueberlegen):
    """T hat 6 Punkte und ist stark (+4000): nach jeder Option und jedem Ergebnis von V–W ist T sicher weiter (nach einer Niederlage 6 Punkte gegen höchstens 5 für U und 4 für V und W).
    Ohne Mitnahme (c = 0) gewinnt T die Endrunde fast sicher (9 Punkte gegen höchstens 6). Mit c = 1 kostet die Niederlage 3 Startpunkte und gibt dem Begleiter U 3: T hat 9, U kann mit 6 + 3 = 9 gleichziehen,
    wenn U Y und Z schlägt (0,375 mal 0,375 = 0,140625), dann teilen sie sich den Sieg zur Hälfte: 1 − 0,140625 / 2 = 0,9296875. Siegen (T 12) und Remis (T 10 gegen höchstens 7) gewinnen mit Wahrscheinlichkeit 1."""
    ev0 = A.conditional_values(t_ueberlegen, 0.0)
    assert ev0.sure.all() and ev0.sure_loss_unknown() is True
    assert ev0.qualify == pytest.approx(np.ones((3, 3)), abs=1e-15)
    assert ev0.value == pytest.approx(np.ones((3, 3)), abs=1e-8)
    ev1 = A.conditional_values(t_ueberlegen, 1.0)
    assert ev1.value[0] == pytest.approx([1.0] * 3, abs=1e-8) and ev1.value[1] == pytest.approx([1.0] * 3, abs=1e-8)
    assert ev1.value[2] == pytest.approx([0.9296875] * 3, abs=1e-8)


def test_conditional_values_multi_equals_single_calls():
    lage = S.make_lage(77)
    cs = (0.0, 0.35, 1.0)
    multi = A.conditional_values_multi(lage, cs)
    for c, ev in zip(cs, multi):
        single = A.conditional_values(lage, c)
        assert (ev.value == single.value).all() and (ev.partner == single.partner).all() and (ev.sure == single.sure).all()


def test_partner_probabilities_add_up_to_the_qualification():
    for seed in range(1, 15):
        ev = A.conditional_values(S.make_lage(seed), 0.5)
        assert ev.partner.sum(axis=2) == pytest.approx(ev.qualify, abs=1e-14)
        assert (ev.value <= ev.qualify + 1e-12).all() and (ev.value >= -1e-15).all()


# --- Szenario: gewürfelte Lage und Probe -----------------------------------------------------------------------------------------------------

def test_same_seed_gives_the_same_lage_and_other_seeds_differ():
    assert S.make_lage(35) == S.make_lage(35)
    assert S.make_lage(35) != S.make_lage(36)
    lage = S.make_lage(35)
    assert len(lage.ratings) == 6 and all(x in (0, 1, 3) for x in (lage.tv, lage.uw, lage.tw, lage.uv, lage.yz))


def test_drawn_ratings_follow_the_normal_distribution():
    """4000 Lagen, je sechs Stärken: Mittel nahe 0 (Standardfehler 100 / sqrt(24000) = 0,65), Streuung nahe 100."""
    rng = SplitMix64(5)
    ratings = np.array([S.draw_lage(rng).ratings for _ in range(4000)]).ravel()
    assert abs(ratings.mean()) < 4 * 100 / math.sqrt(ratings.size)
    assert ratings.std() == pytest.approx(100.0, rel=0.02)


def test_drawn_results_follow_the_result_probabilities():
    """Gewürfelte Ergebnisse haben bei festen Stärken (100 gegen 0) die Verteilung `result_probs`: 20000 Würfe, jede Häufigkeit innerhalb von 4 Standardfehlern."""
    rng = SplitMix64(9)
    n = 20000
    draws = [S.draw_result(rng, 100.0, 0.0) for _ in range(n)]
    w, d, l = A.result_probs(100.0, 0.0)
    for pts, p in ((3, w), (1, d), (0, l)):
        freq = draws.count(pts) / n
        assert abs(freq - p) < 4 * math.sqrt(p * (1 - p) / n)


def test_probe_matches_the_exact_values_on_a_lage():
    """Gewürfelte Turniere (Ergebnis von V–W, Los, sechs Spiele) gegen die exakte Rechnung: alle drei Optionen innerhalb von vier Standardfehlern."""
    lage = S.make_lage(1462)
    ev = A.conditional_values(lage, 0.5)
    exact = ev.value_unknown()
    for o in range(3):
        p, se = S.probe(lage, 0.5, A.OPTIONS[o], C.MC_N_TEST, 3)
        assert abs(p - exact[o]) < 4 * max(se, 1e-4), (o, p, exact[o], se)


def test_the_underdog_never_wins_beyond_338_0_elo_and_the_unknown_sure_flag_ignores_impossible_results():
    """Folge der Remis-Formel: ab e ≥ 7/8 (Abstand 400 · log10(7) = 338,0 Elo) ist das Remis 2 · (1 − e) und der Sieg des Schwächeren genau 0. Ein solches Ergebnis von V–W zählt für „sicher“ nicht."""
    assert A.result_probs(340.0, 0.0)[2] == 0.0 and A.result_probs(335.0, 0.0)[2] > 0.0
    assert 400 * math.log10(7) == pytest.approx(338.0, abs=0.05)
    lage = Lage(ratings=(0.0, 0.0, 500.0, 0.0, 0.0, 0.0), tv=1, uw=1, tw=1, uv=1, yz=1)      # V um 500 Elo stärker als W: W gewinnt nie
    ev = A.conditional_values(lage, 0.0)
    assert ev.p_v[2] == 0.0 and list(ev.possible()) == [True, True, False]
    assert ev.sure[2].tolist() == [False, False, False] and ev.sure_loss_unknown() is False
    # ein Fall, in dem das unmögliche Ergebnis den Ausschlag gibt: T hat so viele Punkte, dass T nur bei „W gewinnt“ nicht sicher wäre
    t_strong = Lage(ratings=(0.0, 0.0, 500.0, 0.0, 0.0, 0.0), tv=3, uw=3, tw=3, uv=3, yz=1)    # T 6, U 6; V 0 + 0, W 0 + 0: V und W haben keine Punkte
    e2 = A.conditional_values(t_strong, 0.0)
    assert e2.sure[2].tolist() == [True, True, True] and e2.sure_loss_unknown() is True
