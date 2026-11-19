"""Kern: zweistufiges Turnier mit mitgenommenen Punkten, exakt gerechnet (keine Simulation).

Stufe 1: eine Gruppe aus vier Mannschaften T, U, V, W, einfache Runde mit 3/1/0 Punkten; Spieltag 1: T–V und U–W, Spieltag 2: T–W und U–V, Spieltag 3 (gleichzeitig): T–U und V–W.
Die ersten zwei kommen in die Endrunde. Stufe 2: T, der Begleiter aus der Gruppe und zwei Mannschaften Y, Z einer anderen Gruppe spielen eine einfache Runde (sechs Spiele).
Startpunkte der Endrunde = c mal die Punkte aus dem Stufe-1-Spiel gegen die andere Mannschaft derselben Gruppe. Bei Punktgleichheit entscheidet das Los (gleiche Anteile).

Einheiten (DEMO-PLAYBOOK §1b), je eine Funktion: `elo_expectation`, `result_probs`, `top_two_sets` (Qualifikation mit Los), `sure_in_top_two`, `endround_win_probs`
(Aufzählung der 3^6 Ergebnisse), `stage1_table`, `conditional_values` (Zusammenbau je Option und Parallelergebnis)."""

import itertools
from dataclasses import dataclass

import numpy as np

import mit_constants as C

WIN, DRAW, LOSS = 3, 1, 0                  # Punkte einer Partie; zugleich das Ergebnis aus Sicht der zuerst genannten Mannschaft
OPTIONS = (WIN, DRAW, LOSS)                # Optionen von T im Spiel T–U (Index 0, 1, 2)
OPP = {3: 0, 1: 1, 0: 3}                   # Punkte des Gegners
PARTNERS = (1, 2, 3)                       # Index von U, V, W in der Gruppe (T ist 0)

PAIRS = ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))     # die sechs Spiele der Endrunde
_OUTCOMES = np.array(list(itertools.product(range(3), repeat=6)))     # 729 Ergebnisse, je Spiel Index in OPTIONS (aus Sicht der zuerst genannten Mannschaft)
_PTS_FIRST = np.array(OPTIONS)
_PTS_SECOND = np.array([OPP[o] for o in OPTIONS])
_BASE_POINTS = np.zeros((len(_OUTCOMES), 4))
for _g, (_i, _j) in enumerate(PAIRS):
    _BASE_POINTS[:, _i] += _PTS_FIRST[_OUTCOMES[:, _g]]
    _BASE_POINTS[:, _j] += _PTS_SECOND[_OUTCOMES[:, _g]]


def elo_expectation(rating_a: float, rating_b: float) -> float:
    """Elo-Erwartung der Mannschaft a gegen b (Sieg zählt 1, Remis 1/2)."""
    x = max(-C.ELO_CLAMP, min(C.ELO_CLAMP, (rating_b - rating_a) / C.ELO_SCALE))
    return 1.0 / (1.0 + 10.0 ** x)


def result_probs(rating_a: float, rating_b: float, draw_share: float = C.DRAW_SHARE) -> tuple[float, float, float]:
    """(P(a gewinnt), P(Remis), P(b gewinnt)). Remis höchstens `draw_share`, bei großem Stärkeunterschied höchstens 2 · min(e, 1 − e); die Erwartung bleibt e."""
    e = elo_expectation(rating_a, rating_b)
    draw = min(draw_share, 2.0 * min(e, 1.0 - e))
    return e - draw / 2.0, draw, 1.0 - e - draw / 2.0


@dataclass(frozen=True)
class Lage:
    """Stand nach zwei Spieltagen. `ratings`: Elo-Stärken von T, U, V, W, Y, Z. Ergebnisse als Punkte der zuerst genannten Mannschaft (3, 1 oder 0):
    tv (T gegen V), uw (U gegen W), tw (T gegen W), uv (U gegen V), yz (Y gegen Z, das Stufe-1-Spiel der anderen Gruppe, das in die Endrunde mitgenommen wird)."""
    ratings: tuple
    tv: int
    uw: int
    tw: int
    uv: int
    yz: int


def stage1_table(lage: Lage) -> tuple[int, int, int, int]:
    """Punkte von T, U, V, W nach zwei Spieltagen."""
    t = lage.tv + lage.tw
    u = lage.uw + lage.uv
    v = OPP[lage.tv] + OPP[lage.uv]
    w = OPP[lage.uw] + OPP[lage.tw]
    return t, u, v, w


def top_two_sets(points) -> dict:
    """Die zwei Mannschaften mit den meisten Punkten; bei Gleichstand an der Grenze entscheidet das Los. Rückgabe: {frozenset({i, j}): Wahrscheinlichkeit}.
    Mannschaften mit mehr Punkten als die Grenze sind sicher drin; die Gleichauf-Gruppe an der Grenze liefert ihre Plätze mit gleichen Anteilen aller Teilmengen."""
    slots = 2
    fixed: list[int] = []
    for level in sorted(set(points), reverse=True):
        group = [i for i, p in enumerate(points) if p == level]
        if len(group) <= slots:
            fixed += group
            slots -= len(group)
            if slots == 0:
                break
            continue
        combos = list(itertools.combinations(group, slots))
        return {frozenset(fixed + list(combo)): 1.0 / len(combos) for combo in combos}
    return {frozenset(fixed): 1.0}


def sure_in_top_two(points, team: int) -> bool:
    """Kommt `team` sicher weiter, auch wenn das Los an der Grenze gegen sie entscheidet? Genau dann, wenn höchstens eine andere Mannschaft mindestens so viele Punkte hat."""
    return sum(1 for i, p in enumerate(points) if i != team and p >= points[team]) <= 1


def endround_weights(ratings, draw_share: float = C.DRAW_SHARE) -> np.ndarray:
    """Wahrscheinlichkeit jedes der 3^6 = 729 Ergebnisse der Endrunde (unabhängige Spiele); hängt nur von den Stärken ab, nicht von den Startpunkten."""
    weights = np.ones(len(_OUTCOMES))
    for g, (i, j) in enumerate(PAIRS):
        probs = np.array(result_probs(ratings[i], ratings[j], draw_share))
        weights = weights * probs[_OUTCOMES[:, g]]
    return weights


def endround_win_probs(ratings, carry, draw_share: float = C.DRAW_SHARE, weights=None) -> np.ndarray:
    """P(jede der vier Mannschaften gewinnt die Endrunde), exakt: Aufzählung aller 3^6 Ergebnisse. `carry`: Startpunkte; bei Gleichstand an der Spitze gleiche Anteile.
    `weights`: schon berechnete `endround_weights` (nur zur Beschleunigung, wenn dieselben Stärken mit mehreren Startpunkten gebraucht werden)."""
    if weights is None:
        weights = endround_weights(ratings, draw_share)
    points = _BASE_POINTS + np.asarray(carry, dtype=float)[None, :]
    is_top = points >= points.max(axis=1, keepdims=True) - C.TIE_TOL
    share = is_top / is_top.sum(axis=1, keepdims=True)
    return (weights[:, None] * share).sum(axis=0)


def carried_points(lage: Lage, partner: int, option: int) -> tuple[int, int]:
    """Punkte von T und vom Begleiter aus ihrem Stufe-1-Spiel (die Mitnahme ist c mal diese Punkte)."""
    if partner == 1:                      # U: das Spiel T–U ist die Option von T
        return option, OPP[option]
    if partner == 2:                      # V: T–V war am ersten Spieltag
        return lage.tv, OPP[lage.tv]
    return lage.tw, OPP[lage.tw]          # W: T–W war am zweiten Spieltag


def final_inputs(lage: Lage, partner: int, option: int, c: float) -> tuple[tuple, tuple]:
    """Stärken und Startpunkte der Endrunde (T, Begleiter, Y, Z)."""
    t_pts, p_pts = carried_points(lage, partner, option)
    ratings = (lage.ratings[0], lage.ratings[partner], lage.ratings[4], lage.ratings[5])
    carry = (c * t_pts, c * p_pts, c * lage.yz, c * OPP[lage.yz])
    return ratings, carry


@dataclass(frozen=True)
class Evaluation:
    """Alles, was zu einer Lage und einer Mitnahme c gehört. Zeilen: Option von T (Siegen, Remis, Verlieren); Spalten: Ergebnis von V–W aus Sicht von V (V gewinnt, Remis, W gewinnt)."""
    p_v: np.ndarray             # (3,) P(Ergebnis von V–W)
    qualify: np.ndarray         # (3, 3) P(T kommt in die Endrunde | Option, Parallelergebnis)
    value: np.ndarray           # (3, 3) P(T gewinnt die Endrunde | Option, Parallelergebnis)
    partner: np.ndarray         # (3, 3, 3) P(T kommt mit dem Begleiter U, V, W weiter | Option, Parallelergebnis)
    final_win: np.ndarray       # (3, 3) P(T gewinnt die Endrunde | Option, Begleiter U, V, W): Zeile Option, Spalte Begleiter
    sure: np.ndarray            # (3, 3) bool: T kommt sicher weiter (auch beim Los gegen sie)

    def value_unknown(self) -> np.ndarray:
        """P(T gewinnt die Endrunde) je Option, wenn T das Parallelspiel nicht kennt: Mittel über die drei Ergebnisse von V–W."""
        return self.value @ self.p_v

    def qualify_unknown(self) -> np.ndarray:
        return self.qualify @ self.p_v

    def possible(self) -> np.ndarray:
        """(3,) bool: Ergebnisse von V–W, die vorkommen können (Wahrscheinlichkeit über C.P_MIN)."""
        return self.p_v > C.P_MIN

    def sure_loss_unknown(self) -> bool:
        """T kommt auch bei Niederlage gegen U in jedem möglichen Ergebnis von V–W sicher weiter."""
        return bool(self.sure[2][self.possible()].all())


def conditional_values_multi(lage: Lage, cs, draw_share: float = C.DRAW_SHARE) -> list:
    """`conditional_values` für mehrere Mitnahme-Werte; die Gewichte der Endrunde (hängen nur von den Stärken ab) werden je Begleiter einmal berechnet."""
    table = stage1_table(lage)
    pv = np.array(result_probs(lage.ratings[2], lage.ratings[3], draw_share))
    weights = {}
    for partner in PARTNERS:
        ratings, _ = final_inputs(lage, partner, WIN, 0.0)
        weights[partner] = endround_weights(ratings, draw_share)
    final_sets = {}
    for o, opt in enumerate(OPTIONS):
        for k, v_res in enumerate(OPTIONS):            # Ergebnis von V–W aus Sicht von V
            final = (table[0] + opt, table[1] + OPP[opt], table[2] + v_res, table[3] + OPP[v_res])
            final_sets[o, k] = (sure_in_top_two(final, 0), top_two_sets(final))
    out = []
    for c in cs:
        final_win = np.zeros((3, 3))
        for partner in PARTNERS:
            # Begleiter V oder W: das Stufe-1-Spiel mit T steht fest, die Option von T ändert die Endrunde nicht (ein Aufruf genügt)
            for o in (range(3) if partner == 1 else (0,)):
                ratings, carry = final_inputs(lage, partner, OPTIONS[o], c)
                final_win[o, partner - 1] = endround_win_probs(ratings, carry, draw_share, weights[partner])[0]
            if partner != 1:
                final_win[1:, partner - 1] = final_win[0, partner - 1]
        qualify = np.zeros((3, 3))
        value = np.zeros((3, 3))
        partner_p = np.zeros((3, 3, 3))
        sure = np.zeros((3, 3), dtype=bool)
        for (o, k), (is_sure, sets) in final_sets.items():
            sure[o, k] = is_sure
            for members, prob in sets.items():
                if 0 not in members:
                    continue
                (other,) = members - {0}
                qualify[o, k] += prob
                partner_p[o, k, other - 1] += prob
                value[o, k] += prob * final_win[o, other - 1]
        out.append(Evaluation(p_v=pv, qualify=qualify, value=value, partner=partner_p, final_win=final_win, sure=sure))
    return out


def conditional_values(lage: Lage, c: float, draw_share: float = C.DRAW_SHARE) -> Evaluation:
    """Für jede Option von T und jedes Ergebnis von V–W: Qualifikation (mit Los), Begleiter, P(T gewinnt die Endrunde)."""
    return conditional_values_multi(lage, (c,), draw_share)[0]
