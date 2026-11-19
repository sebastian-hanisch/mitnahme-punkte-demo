"""Rasterrechnung über viele gewürfelte Lagen: vorgerechnet (`tools/build_grid.py`), als Datei abgelegt (`data/lagen.npz`) und hier ausgewertet.

Je Lage und Mitnahme-Wert aus `GRID_C` stehen die neun Werte P(T gewinnt die Endrunde | Option von T, Ergebnis von V–W) in der Datei, dazu P(Ergebnis von V–W) und die Angabe,
bei welchen Ergebnissen von V–W T auch nach einer Niederlage sicher weiterkommt. Die Werte sind in float32 gespeichert (Rundungsfehler unter 10⁻⁶); alle Anteile unten werden daraus gezählt."""

import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import mit_algorithm as A
import mit_constants as C
import mit_scenario as S
from mit_rng import SplitMix64

ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Grid:
    cs: tuple
    values: np.ndarray      # (N, K, 3, 3): P(T gewinnt die Endrunde | Option, Ergebnis von V–W), Mitnahme cs[k]
    pv: np.ndarray          # (N, 3): P(Ergebnis von V–W)
    sure: np.ndarray        # (N, 3) bool: T kommt nach einer Niederlage gegen U bei diesem Ergebnis von V–W sicher weiter
    block: np.ndarray       # (N,): Nummer des Blocks (fester Zufalls-Seed)
    sigma: float

    @property
    def n(self) -> int:
        return len(self.values)


def compute_block(seed: int, n: int, sigma: float, cs=C.GRID_C, start_time=None) -> dict:
    """n Lagen aus dem SplitMix64-Strom des Zufalls-Seeds `seed`; je Lage `conditional_values_multi` für alle Mitnahme-Werte."""
    rng = SplitMix64(seed)
    values = np.zeros((n, len(cs), 3, 3))
    pv = np.zeros((n, 3))
    sure = np.zeros((n, 3), dtype=bool)
    for i in range(n):
        lage = S.draw_lage(rng, sigma)
        evs = A.conditional_values_multi(lage, cs)
        for k, ev in enumerate(evs):
            values[i, k] = ev.value
        pv[i] = evs[0].p_v
        sure[i] = evs[0].sure[2]
        if start_time is not None and i and i % 1000 == 0:
            print(f"  Seed {seed}: {i}/{n} Lagen, {time.perf_counter() - start_time:.0f} s", flush=True)
    return {"values": values, "pv": pv, "sure": sure}


def build_arrays() -> dict:
    """Alle Blöcke des Rasters als Felder für `np.savez_compressed`."""
    t0 = time.perf_counter()
    out: dict = {"cs": np.array(C.GRID_C)}
    parts = [compute_block(seed, C.GRID_BLOCK_SIZE, C.SIGMA_ELO, start_time=t0) for seed in C.GRID_BLOCK_SEEDS]
    out["main_values"] = np.concatenate([p["values"] for p in parts]).astype(np.float32)
    out["main_pv"] = np.concatenate([p["pv"] for p in parts]).astype(np.float32)
    out["main_sure"] = np.concatenate([p["sure"] for p in parts]).astype(np.uint8)
    out["main_block"] = np.repeat(np.arange(len(parts)), C.GRID_BLOCK_SIZE).astype(np.uint8)
    out["main_sigma"] = np.array(C.SIGMA_ELO)
    for sigma in C.GRID_SIGMAS:
        p = compute_block(C.GRID_SENS_SEED, C.GRID_SENS_SIZE, sigma, start_time=t0)
        name = f"sigma{int(sigma)}"
        out[f"{name}_values"] = p["values"].astype(np.float32)
        out[f"{name}_pv"] = p["pv"].astype(np.float32)
        out[f"{name}_sure"] = p["sure"].astype(np.uint8)
        out[f"{name}_block"] = np.zeros(C.GRID_SENS_SIZE, dtype=np.uint8)
        out[f"{name}_sigma"] = np.array(sigma)
    return out


def load_grids(path=None) -> dict:
    """{'main': Grid, 'sigma50': Grid, 'sigma150': Grid} aus der vorgerechneten Datei."""
    with np.load(Path(path) if path else ROOT / C.GRID_FILE) as data:
        cs = tuple(float(x) for x in data["cs"])
        grids = {}
        for name in ("main",) + tuple(f"sigma{int(s)}" for s in C.GRID_SIGMAS):
            grids[name] = Grid(cs=cs, values=data[f"{name}_values"].astype(float), pv=data[f"{name}_pv"].astype(float),
                               sure=data[f"{name}_sure"].astype(bool), block=data[f"{name}_block"], sigma=float(data[f"{name}_sigma"]))
    return grids


def gains(grid: Grid, k: int) -> dict:
    """Je Lage und Mitnahme cs[k]: Änderung von P(T gewinnt die Endrunde) gegenüber dem Siegen, ohne (gemittelt über V–W) und mit Kenntnis des Parallelergebnisses."""
    v = grid.values[:, k]                                            # (N, 3 Optionen, 3 Parallelergebnisse)
    per_v_l = v[:, 2, :] - v[:, 0, :]
    per_v_d = v[:, 1, :] - v[:, 0, :]
    return {"l": (per_v_l * grid.pv).sum(axis=1), "d": (per_v_d * grid.pv).sum(axis=1), "l_v": per_v_l, "d_v": per_v_d}


def value_of_knowing(grid: Grid, k: int) -> np.ndarray:
    """Je Lage: Erwartung der besten Option je Parallelergebnis minus beste Option im Mittel; ≥ 0. So viel wäre dem Wissen um V–W wert."""
    v = grid.values[:, k]
    informed = (v.max(axis=1) * grid.pv).sum(axis=1)
    uninformed = (v * grid.pv[:, None, :]).sum(axis=2).max(axis=1)
    return informed - uninformed


def summarize(grid: Grid, k: int, informed: bool, gain=C.GAIN_PP / 100.0) -> dict:
    """Kennzahlen über alle Lagen des Rasters bei Mitnahme cs[k].
    Ohne Kenntnis: jede Lage zählt einmal; „sicher“ heißt, T kommt nach einer Niederlage bei allen drei Ergebnissen von V–W sicher weiter.
    Mit Kenntnis: jedes Paar (Lage, Ergebnis von V–W) zählt mit der Wahrscheinlichkeit des Ergebnisses; „sicher“ heißt sicher bei diesem Ergebnis."""
    g = gains(grid, k)
    n = grid.n
    if informed:
        w = grid.pv * (grid.pv > C.P_MIN)                              # Gewicht je (Lage, Ergebnis); unmögliche Ergebnisse zählen nicht
        better_l = (g["l_v"] >= gain) * w
        better_d = (g["d_v"] >= gain) * w
        possible = grid.pv > C.P_MIN
        sure = (grid.sure & possible) * w
        sure_w = sure.sum()
        sure_better = (better_l * (grid.sure & possible)).sum()
        sure_gain = (g["l_v"] * sure).sum() / sure_w
        sure_max = g["l_v"][grid.sure & possible].max() if (grid.sure & possible).any() else 0.0
        return {"n": n, "better_l": better_l.sum() / n, "better_d": better_d.sum() / n, "sure_share": sure_w / n, "sure_better_share": sure_better / sure_w,
                "sure_mean_gain": sure_gain, "sure_max_gain": float(sure_max), "all_max_gain": float(g["l_v"][possible].max()),
                "pairs": int(possible.sum()), "better_l_count": int(((g["l_v"] >= gain) & possible).sum()), "sure_pairs": int((grid.sure & possible).sum()),
                "better_l_blocks": _block_shares(grid, better_l.sum(axis=1))}
    sure_all = (grid.sure | (grid.pv <= C.P_MIN)).all(axis=1)             # in jedem möglichen Ergebnis von V–W sicher
    better_l = g["l"] >= gain
    better_d = g["d"] >= gain
    n_sure = int(sure_all.sum())
    return {"n": n, "better_l": float(better_l.mean()), "better_d": float(better_d.mean()), "sure_share": n_sure / n,
            "sure_better_share": float((better_l & sure_all).sum() / n_sure) if n_sure else 0.0,
            "sure_mean_gain": float(g["l"][sure_all].mean()) if n_sure else 0.0, "sure_max_gain": float(g["l"][sure_all].max()) if n_sure else 0.0,
            "all_max_gain": float(g["l"].max()), "better_l_count": int(better_l.sum()), "better_l_unsure_count": int((better_l & ~sure_all).sum()),
            "better_l_blocks": _block_shares(grid, better_l.astype(float))}


def _block_shares(grid: Grid, per_lage: np.ndarray) -> tuple:
    """Anteil je Block (fester Zufalls-Seed): (kleinster, größter) Wert; zeigt, wie stabil eine Zahl über die Blöcke ist."""
    shares = [float(per_lage[grid.block == b].mean()) for b in np.unique(grid.block)]
    return min(shares), max(shares)


def standard_error(p: float, n: int) -> float:
    return float(np.sqrt(max(p * (1.0 - p), 0.0) / n))
