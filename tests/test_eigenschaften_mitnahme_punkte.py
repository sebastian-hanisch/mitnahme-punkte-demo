"""Eigenschaftstests (ORACLE-PLAYBOOK §5.2): Aussagen, die für das Modell gelten müssen, ohne dass man das richtige Ergebnis kennt. Je 20 bis 50 Lagen mit festem Zufalls-Seed."""

import itertools

import numpy as np
import pytest

import mit_algorithm as A
import mit_constants as C
import mit_scenario as S
from mit_algorithm import Lage
from mit_rng import SplitMix64


def _lagen(n, seed, sigma=C.SIGMA_ELO):
    rng = SplitMix64(seed)
    return [S.draw_lage(rng, sigma) for _ in range(n)]


# Stufen von c: dazwischen ändert sich die Reihenfolge der Endrunden-Punkte nicht (Sprungstellen 1/3, 1/2, 2/3, 1; Beweis im 📐-Expander)
STEPS = {"(0, 1/3)": (0.05, 0.1, 0.2, 0.3), "(1/3, 1/2)": (0.35, 0.4, 0.45), "(1/2, 2/3)": (0.55, 0.6, 0.65), "(2/3, 1)": (0.7, 0.8, 0.95)}


def test_values_are_constant_on_each_step_of_c():
    """Auf jeder Stufe zwischen den Sprungstellen gilt für jede Lage, jede Option und jedes Ergebnis von V–W: gleicher Wert (Band 10⁻¹²). 50 Lagen, 13 Mitnahme-Werte."""
    for lage in _lagen(50, seed=21):
        for cs in STEPS.values():
            evs = A.conditional_values_multi(lage, cs)
            for other in evs[1:]:
                assert np.allclose(other.value, evs[0].value, atol=1e-12, rtol=0)
                assert np.allclose(other.partner, evs[0].partner, atol=1e-12, rtol=0)


def test_every_jump_point_and_step_differs_from_its_neighbour_on_some_lage():
    """Zweigtest: Die Stufen sind keine toten Zweige. Zwischen benachbarten Stufen und zwischen c = 0 und der ersten Stufe unterscheidet sich der Wert in mindestens einer der 300 Lagen;
    die Sprungstellen 1/2 und 1 haben eigene Werte."""
    sequence = [0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0]
    changed = {pair: 0 for pair in zip(sequence, sequence[1:])}
    for lage in _lagen(300, seed=22):
        evs = dict(zip(sequence, A.conditional_values_multi(lage, sequence)))
        for (a, b) in changed:
            if not np.allclose(evs[a].value, evs[b].value, atol=1e-9, rtol=0):
                changed[(a, b)] += 1
    assert all(n > 0 for n in changed.values()), changed


def test_at_c_zero_the_final_does_not_depend_on_the_option():
    """Ohne Mitnahme sind die Startpunkte null: die Endrunde mit Begleiter U ist für Siegen, Remis und Verlieren dieselbe; die Option wirkt nur auf die Qualifikation."""
    for lage in _lagen(40, seed=23):
        ev = A.conditional_values(lage, 0.0)
        for partner in range(3):
            assert ev.final_win[:, partner] == pytest.approx([ev.final_win[0, partner]] * 3, abs=1e-12)


def test_swapping_v_and_w_mirrors_the_parallel_result():
    """Umbenennen: V und W tauschen Stärke und Ergebnisse (T–V ↔ T–W, U–W ↔ U–V); dann spiegelt sich das Ergebnis von V–W (V gewinnt ↔ W gewinnt), und die Begleiter V und W tauschen."""
    for lage in _lagen(30, seed=24):
        r = lage.ratings
        swapped = Lage(ratings=(r[0], r[1], r[3], r[2], r[4], r[5]), tv=lage.tw, uw=lage.uv, tw=lage.tv, uv=lage.uw, yz=lage.yz)
        for c in (0.0, 0.5, 1.0):
            a, b = A.conditional_values(lage, c), A.conditional_values(swapped, c)
            assert np.allclose(a.value, b.value[:, ::-1], atol=1e-12, rtol=0)
            assert np.allclose(a.qualify, b.qualify[:, ::-1], atol=1e-12, rtol=0)
            assert np.allclose(a.partner, b.partner[:, ::-1, :][:, :, [0, 2, 1]], atol=1e-12, rtol=0)   # Begleiter U bleibt, V und W tauschen
            assert (a.sure == b.sure[:, ::-1]).all()


def test_swapping_y_and_z_changes_nothing():
    for lage in _lagen(30, seed=25):
        r = lage.ratings
        opp = A.OPP[lage.yz]
        swapped = Lage(ratings=(*r[:4], r[5], r[4]), tv=lage.tv, uw=lage.uw, tw=lage.tw, uv=lage.uv, yz=opp)
        for c in (0.0, 0.35, 1.0):
            assert np.allclose(A.conditional_values(lage, c).value, A.conditional_values(swapped, c).value, atol=1e-12, rtol=0)


def test_adding_a_constant_to_all_strengths_changes_nothing():
    """Nur Stärkeunterschiede zählen."""
    for lage in _lagen(30, seed=26):
        shifted = Lage(ratings=tuple(x + 137.0 for x in lage.ratings), tv=lage.tv, uw=lage.uw, tw=lage.tw, uv=lage.uv, yz=lage.yz)
        for c in (0.0, 0.5):
            assert np.allclose(A.conditional_values(lage, c).value, A.conditional_values(shifted, c).value, atol=1e-11, rtol=0)


def test_a_stronger_t_wins_the_final_more_often():
    """Stärker bei sonst gleicher Endrunde (gleiche Startpunkte): P(T gewinnt) steigt mit der Stärke von T (Partien sind stochastisch größer, das Los bevorzugt nie die Verlierer). 40 Endrunden."""
    rng = SplitMix64(27)
    for _ in range(40):
        ratings = [100.0 * rng.normal() for _ in range(4)]
        carry = [float(rng.below(4)) * rng.below(2) for _ in range(4)]
        low = A.endround_win_probs(ratings, carry)[0]
        ratings[0] += 60.0
        high = A.endround_win_probs(ratings, carry)[0]
        assert high >= low - 1e-12


def test_probabilities_of_the_final_sum_to_one_and_values_are_below_the_qualification():
    for lage in _lagen(25, seed=28):
        for c in (0.0, 0.4, 1.0):
            ev = A.conditional_values(lage, c)
            for partner in range(3):
                ratings, carry = A.final_inputs(lage, partner + 1, A.WIN, c)
                assert A.endround_win_probs(ratings, carry).sum() == pytest.approx(1.0, abs=1e-12)
            assert (ev.value <= ev.qualify + 1e-12).all()
            assert ev.qualify.max() <= 1.0 + 1e-12 and (ev.qualify >= -1e-15).all()


def test_the_qualification_sums_over_all_pairs_to_one_for_random_points():
    rng = SplitMix64(29)
    for _ in range(200):
        points = tuple(rng.below(9) for _ in range(4))
        assert sum(A.top_two_sets(points).values()) == pytest.approx(1.0, abs=1e-14)
        sets = A.top_two_sets(points)
        for team in range(4):
            assert sum(p for s, p in sets.items() if team in s) <= 1.0 + 1e-12
            if A.sure_in_top_two(points, team):
                assert sum(p for s, p in sets.items() if team in s) == pytest.approx(1.0, abs=1e-12)


def test_sure_means_in_every_lot_so_unsure_means_some_lot_excludes_team():
    for points in itertools.product(range(0, 7), repeat=4):
        for team in range(4):
            probability = sum(p for s, p in A.top_two_sets(points).items() if team in s)
            assert A.sure_in_top_two(points, team) == (probability > 1.0 - 1e-12)


def test_the_same_seed_gives_the_same_exact_values():
    a = A.conditional_values(S.make_lage(31), 0.5)
    b = A.conditional_values(S.make_lage(31), 0.5)
    assert (a.value == b.value).all() and (a.sure == b.sure).all()


def test_a_win_by_t_never_helps_a_hopeless_t_to_lose_the_chance_to_win():
    """Siegen gegen Verlieren: bei c = 1 gewinnt T in jeder Lage nach dem Siegen mindestens so oft die Endrunde wie nach dem Verlieren, wenn der Begleiter in beiden Fällen derselbe ist
    (V oder W: das Stufe-1-Spiel mit T steht fest): dann hat die Option keine Wirkung auf die Endrunde, die Werte sind gleich."""
    for lage in _lagen(30, seed=32):
        ev = A.conditional_values(lage, 1.0)
        for partner in (1, 2):                     # Begleiter V, W
            assert ev.final_win[0, partner] == ev.final_win[1, partner] == ev.final_win[2, partner]
