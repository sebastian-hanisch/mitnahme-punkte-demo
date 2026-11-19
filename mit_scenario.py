"""Szenario: Lagen würfeln (Stärken und Ergebnisse der ersten beiden Spieltage) und die Probe mit gewürfelten Turnieren. Zufall nur über SplitMix64 (`mit_rng.py`)."""

import numpy as np

import mit_algorithm as A
import mit_constants as C
from mit_rng import SplitMix64


def draw_result(rng: SplitMix64, rating_a: float, rating_b: float, draw_share: float = C.DRAW_SHARE) -> int:
    """Punkte der Mannschaft a (3, 1, 0) aus einer gewürfelten Partie: Inversion der Verteilung (Sieg, Remis, Niederlage)."""
    w, d, _ = A.result_probs(rating_a, rating_b, draw_share)
    u = rng.random()
    return A.WIN if u < w else (A.DRAW if u < w + d else A.LOSS)


def draw_lage(rng: SplitMix64, sigma: float = C.SIGMA_ELO, draw_share: float = C.DRAW_SHARE) -> A.Lage:
    """Eine Lage nach zwei Spieltagen: sechs Stärken Normal(0, sigma) in der Reihenfolge T, U, V, W, Y, Z, dann die fünf Ergebnisse tv, uw, tw, uv, yz (in dieser Reihenfolge)."""
    ratings = tuple(sigma * rng.normal() for _ in range(6))
    r = ratings
    tv = draw_result(rng, r[0], r[2], draw_share)
    uw = draw_result(rng, r[1], r[3], draw_share)
    tw = draw_result(rng, r[0], r[3], draw_share)
    uv = draw_result(rng, r[1], r[2], draw_share)
    yz = draw_result(rng, r[4], r[5], draw_share)
    return A.Lage(ratings=ratings, tv=tv, uw=uw, tw=tw, uv=uv, yz=yz)


def make_lage(seed: int, sigma: float = C.SIGMA_ELO) -> A.Lage:
    """Die Lage zu einem Zufalls-Seed (die Lage der Seitenleiste)."""
    return draw_lage(SplitMix64(seed), sigma)


def _lottery(rng: SplitMix64, points, candidates) -> int:
    """Los unter den Mannschaften `candidates` (Indizes) mit den meisten Punkten: eine zufällig gewählte; die Punkte sind Zahlen mit Toleranz C.TIE_TOL."""
    top = max(points[i] for i in candidates)
    tied = [i for i in candidates if points[i] >= top - C.TIE_TOL]
    return tied[rng.below(len(tied))]


def play_once(rng: SplitMix64, lage: A.Lage, c: float, option: int, draw_share: float = C.DRAW_SHARE) -> bool:
    """Ein gewürfeltes Turnier ab dem letzten Spieltag: T wählt `option` (3, 1 oder 0 Punkte gegen U), V–W wird gewürfelt, die Qualifikation entscheidet das Los,
    die Endrunde wird gespielt. Rückgabe: T gewinnt die Endrunde."""
    table = A.stage1_table(lage)
    v_res = draw_result(rng, lage.ratings[2], lage.ratings[3], draw_share)
    final = [table[0] + option, table[1] + A.OPP[option], table[2] + v_res, table[3] + A.OPP[v_res]]
    ranked: list[int] = []
    remaining = [0, 1, 2, 3]
    while len(ranked) < 2:                                  # Los unter den Gleichauf liegenden, Platz für Platz
        best = _lottery(rng, final, remaining)
        ranked.append(best)
        remaining.remove(best)
    if 0 not in ranked:
        return False
    partner = ranked[1] if ranked[0] == 0 else ranked[0]
    ratings, carry = A.final_inputs(lage, partner, option, c)
    points = list(carry)
    for (i, j) in A.PAIRS:
        res = draw_result(rng, ratings[i], ratings[j], draw_share)
        points[i] += res
        points[j] += A.OPP[res]
    return _lottery(rng, points, [0, 1, 2, 3]) == 0


def probe(lage: A.Lage, c: float, option: int, n: int, seed: int) -> tuple[float, float]:
    """Anteil der gewürfelten Turniere, die T gewinnt, und sein Standardfehler (n Wiederholungen)."""
    rng = SplitMix64(seed)
    wins = sum(play_once(rng, lage, c, option) for _ in range(n))
    p = wins / n
    return p, float(np.sqrt(p * (1.0 - p) / n))
