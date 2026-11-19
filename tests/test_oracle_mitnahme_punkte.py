"""Orakel: ein zweiter, unabhängiger Rechenweg für den Kern (ORACLE-PLAYBOOK §2 und §5, Verfahrenstyp „Turnierformate: Enumeration“).

Die Demo faltet die Qualifikation über Gruppen Gleichauf liegender (`top_two_sets`) und zählt die Endrunde als Matrix mit „gleiche Anteile unter den Ersten“. Das Orakel hier geht anders vor:
* **Das Los ist wörtlich ausgespielt:** alle 4! = 24 gleichwahrscheinlichen Losreihenfolgen, sortiert wird nach (−Punkte, Platz im Los); die Mannschaften mit gleichen Punkten stehen dann in Losreihenfolge.
* **Punkte sind exakte Ganzzahlen** (alle Punkte mal 20, denn die Mitnahme ist ein Vielfaches von 0,05), Gleichstand ist Gleichheit, keine Toleranz.
* **Aufzählung ohne Matrix:** alle 3^6 Ergebnisse der Endrunde als Schleife über `itertools.product`, Wahrscheinlichkeit als Produkt von Hand; die Ergebniswahrscheinlichkeit einer Partie
  kommt aus einer eigenen Schreibweise der Elo-Erwartung (`math.pow`, ausgeschriebene Fallunterscheidung).
* **„Sicher weiter“ als Eigenschaft aller Losreihenfolgen** (T ist in jeder der 24 Reihenfolgen unter den ersten zwei), nicht als Zählregel „höchstens eine andere Mannschaft mit mindestens so vielen Punkten“.
Verglichen werden Qualifikation, Begleiter, P(T gewinnt die Endrunde) und die Sicherheit für alle neun Fälle (Option von T mal Ergebnis von V–W) auf gewürfelten Lagen und auf Randlagen."""

import itertools
import math
from functools import lru_cache

import numpy as np
import pytest

import mit_algorithm as A
import mit_constants as C
import mit_scenario as S
from mit_rng import SplitMix64

OPP = {3: 0, 1: 1, 0: 3}
_PERMS = list(itertools.permutations(range(4)))


def _partie(ra, rb):
    """P(a gewinnt), P(Remis), P(b gewinnt) als Wörterbuch nach Punkten von a; die Fallunterscheidung ist ausgeschrieben."""
    e = 1.0 / (1.0 + math.pow(10.0, (rb - ra) / 400.0))
    if e <= 0.5:
        remis = min(0.25, 2.0 * e)
    else:
        remis = min(0.25, 2.0 * (1.0 - e))
    return {3: e - remis / 2.0, 1: remis, 0: (1.0 - e) - remis / 2.0}


@lru_cache(maxsize=None)
def _los_erster(punkte):
    """Wahrscheinlichkeit je Mannschaft, nach Losreihenfolge Erste zu werden."""
    res = [0.0] * 4
    for perm in _PERMS:
        platz = {team: pos for pos, team in enumerate(perm)}
        ordnung = sorted(range(4), key=lambda i: (-punkte[i], platz[i]))
        res[ordnung[0]] += 1.0 / len(_PERMS)
    return tuple(res)


@lru_cache(maxsize=None)
def _los_zwei(punkte):
    """{frozenset der ersten zwei: Wahrscheinlichkeit}; zugleich ob die Menge für Mannschaft 0 in jeder Losreihenfolge enthalten ist."""
    res: dict = {}
    for perm in _PERMS:
        platz = {team: pos for pos, team in enumerate(perm)}
        ordnung = sorted(range(4), key=lambda i: (-punkte[i], platz[i]))
        key = frozenset(ordnung[:2])
        res[key] = res.get(key, 0.0) + 1.0 / len(_PERMS)
    return res


SKALA = 20      # Punkte mal 20: die Mitnahme c ist ein Vielfaches von 0,05, alle Endrunden-Punkte also ganze Zahlen


def endrunde_t(staerken, startpunkte):
    """P(Mannschaft 0 gewinnt die Endrunde): Schleife über alle 729 Ergebnisse. `startpunkte`: ganze Zahlen, also Startpunkte mal SKALA."""
    spiele = list(itertools.combinations(range(4), 2))
    summe = 0.0
    for ergebnis in itertools.product((3, 1, 0), repeat=6):
        p = 1.0
        punkte = list(startpunkte)
        for (i, j), o in zip(spiele, ergebnis):
            p *= _partie(staerken[i], staerken[j])[o]
            punkte[i] += SKALA * o
            punkte[j] += SKALA * OPP[o]
        summe += p * _los_erster(tuple(punkte))[0]
    return summe


def orakel(lage, c):
    """Alle neun Fälle einer Lage bei Mitnahme c: (value, qualify, sure, partner) als Felder wie in `A.Evaluation`."""
    c20 = round(c * SKALA)                      # c mal 20, ganzzahlig
    assert abs(c20 - c * SKALA) < 1e-9
    r = lage.ratings
    t0 = lage.tv + lage.tw
    u0 = lage.uw + lage.uv
    v0 = OPP[lage.tv] + OPP[lage.uv]
    w0 = OPP[lage.uw] + OPP[lage.tw]
    value = np.zeros((3, 3))
    qualify = np.zeros((3, 3))
    partner = np.zeros((3, 3, 3))
    sure = np.zeros((3, 3), dtype=bool)
    cache: dict = {}
    for o, opt in enumerate((3, 1, 0)):
        for k, v_res in enumerate((3, 1, 0)):
            punkte = (t0 + opt, u0 + OPP[opt], v0 + v_res, w0 + OPP[v_res])
            sets = _los_zwei(punkte)
            sure[o, k] = all(0 in members for members in sets)
            for members, pq in sets.items():
                if 0 not in members:
                    continue
                (x,) = members - {0}
                tp, xp = {1: (opt, OPP[opt]), 2: (lage.tv, OPP[lage.tv]), 3: (lage.tw, OPP[lage.tw])}[x]
                key = (x, tp, xp)
                if key not in cache:
                    start = (c20 * tp, c20 * xp, c20 * lage.yz, c20 * OPP[lage.yz])
                    cache[key] = endrunde_t((r[0], r[x], r[4], r[5]), start)
                qualify[o, k] += pq
                partner[o, k, x - 1] += pq
                value[o, k] += pq * cache[key]
    return value, qualify, sure, partner


def _lagen(n, seed=11, sigma=C.SIGMA_ELO):
    rng = SplitMix64(seed)
    return [S.draw_lage(rng, sigma) for _ in range(n)]


@pytest.mark.parametrize("c", [0.0, 0.05, 0.35, 0.5, 1.0])
def test_the_demo_matches_the_enumeration_on_random_lagen(c):
    for lage in _lagen(4):
        value, qualify, sure, partner = orakel(lage, c)
        ev = A.conditional_values(lage, c)
        assert np.allclose(ev.value, value, atol=1e-11, rtol=0)
        assert np.allclose(ev.qualify, qualify, atol=1e-12, rtol=0)
        assert np.allclose(ev.partner, partner, atol=1e-12, rtol=0)
        assert (ev.sure == sure).all()


def _lage(ratings, tv, uw, tw, uv, yz):
    return A.Lage(ratings=tuple(float(x) for x in ratings), tv=tv, uw=uw, tw=tw, uv=uv, yz=yz)


# Randlagen: gleich starke Teams (Remis 25 % überall), ein sehr starkes T, ein sehr schwaches T, T mit allen Punkten, T ohne Punkt, alles Remis
EDGE_LAGEN = {
    "gleich stark, alles Remis": _lage([0, 0, 0, 0, 0, 0], 1, 1, 1, 1, 1),
    "T sehr stark, T hat 6 Punkte": _lage([400, 0, 0, 0, 0, 0], 3, 3, 3, 3, 0),
    "T sehr schwach, T ohne Punkt": _lage([-400, 100, 0, 0, 50, 50], 0, 3, 0, 0, 3),
    "T hat 6 Punkte, U 6 Punkte": _lage([0, 0, 0, 0, 0, 0], 3, 3, 3, 3, 1),
    "Stärken gespreizt": _lage([250, -250, 120, -120, 300, -300], 3, 0, 1, 3, 1),
}


@pytest.mark.parametrize("name", list(EDGE_LAGEN))
@pytest.mark.parametrize("c", [0.0, 0.5, 1.0])
def test_the_demo_matches_the_enumeration_on_edge_lagen(name, c):
    lage = EDGE_LAGEN[name]
    value, qualify, sure, partner = orakel(lage, c)
    ev = A.conditional_values(lage, c)
    assert np.allclose(ev.value, value, atol=1e-11, rtol=0)
    assert np.allclose(ev.qualify, qualify, atol=1e-12, rtol=0)
    assert (ev.sure == sure).all()


def test_sure_by_the_counting_rule_equals_sure_by_all_lot_orders():
    """Die Zählregel der Demo („höchstens eine andere Mannschaft mit mindestens so vielen Punkten“) gegen die Eigenschaft „in jeder Losreihenfolge unter den ersten zwei“ auf allen Punktetupeln."""
    for punkte in itertools.product(range(0, 10), repeat=4):
        punkte = tuple(punkte)
        for team in range(4):
            reihenfolgen = _los_zwei(punkte)
            nach_los = all(team in members for members in reihenfolgen)
            assert A.sure_in_top_two(punkte, team) == nach_los, (punkte, team)


def test_top_two_sets_equal_the_lot_enumeration_on_all_point_tuples():
    for punkte in itertools.product(range(0, 8), repeat=4):
        erwartet = _los_zwei(tuple(punkte))
        ist = A.top_two_sets(punkte)
        assert set(ist) == set(erwartet)
        for key in erwartet:
            assert ist[key] == pytest.approx(erwartet[key], abs=1e-12)


def test_the_four_win_probabilities_of_the_final_sum_to_one_and_t_matches():
    for lage in _lagen(4, seed=5):
        for c in (0.0, 0.4, 1.0):
            ratings, carry = A.final_inputs(lage, 1, 3, c)
            probs = A.endround_win_probs(ratings, carry)
            assert probs.sum() == pytest.approx(1.0, abs=1e-12)
            assert probs[0] == pytest.approx(endrunde_t(ratings, [round(c * SKALA) * p for p in (3, 0, lage.yz, OPP[lage.yz])]), abs=1e-11)


def test_the_oracle_itself_on_a_hand_case():
    """Das Orakel an einem Handfall: vier gleich starke Mannschaften ohne Startpunkte, T gewinnt die Endrunde mit 1/4 (Symmetrie)."""
    assert endrunde_t([0, 0, 0, 0], [0, 0, 0, 0]) == pytest.approx(0.25, abs=1e-12)
    # T mit sehr großem Vorsprung gewinnt fast sicher
    assert endrunde_t([4000, 0, 0, 0], [0, 0, 0, 0]) == pytest.approx(1.0, abs=1e-9)
    # Startvorsprung von 10 Punkten (mehr als die 9 Punkte, die ein anderes Team in drei Spielen holen kann): T gewinnt mit Wahrscheinlichkeit 1
    assert endrunde_t([0, 0, 0, 0], [10 * SKALA, 0, 0, 0]) == pytest.approx(1.0, abs=1e-12)


def test_the_unknown_sure_flag_matches_the_oracle_definition_including_impossible_results():
    """„Auch bei Niederlage sicher weiter“ ohne Kenntnis von V–W: in jedem möglichen Ergebnis (Wahrscheinlichkeit über 10⁻¹²) in jeder Losreihenfolge unter den ersten zwei. Lagen mit großer Streuung (300 Elo),
    damit unmögliche Ergebnisse vorkommen (Abstand über 338 Elo: der Schwächere gewinnt nie)."""
    impossible = 0
    for lage in _lagen(60, seed=33, sigma=300.0):
        _, _, sure, _ = orakel(lage, 0.0)
        p = _partie(lage.ratings[2], lage.ratings[3])           # aus Sicht von V
        possible = [p[3] > 1e-12, p[1] > 1e-12, p[0] > 1e-12]
        impossible += possible.count(False)
        expected = all(sure[2, k] for k in range(3) if possible[k])
        assert A.conditional_values(lage, 0.0).sure_loss_unknown() == expected
    assert impossible > 0
