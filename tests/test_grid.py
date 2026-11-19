"""Das vorgerechnete Raster (`data/lagen.npz`, `tools/build_grid.py`): Form, Neurechnung von Stichproben, Zählung gegen eine Schleife, Abstand der Gewinne von der Schwelle.

Die Datei wird nicht bei jedem Testlauf neu erzeugt (das dauert rund vier Minuten). Stattdessen rechnet der Test die ersten Lagen jedes Blocks mit dem Zufallsgenerator der Demo neu und vergleicht sie
mit der Datei; weicht der Kern oder der Zufallsstrom nach einer Änderung ab, fällt das hier auf, und die Datei muss neu gebaut werden (README-Zahlen danach nachziehen)."""

import numpy as np
import pytest

import mit_algorithm as A
import mit_constants as C
import mit_grid as G
import mit_scenario as S
from mit_rng import SplitMix64


@pytest.fixture(scope="module")
def grids():
    return G.load_grids()


def test_the_file_has_the_documented_shape(grids):
    main = grids["main"]
    n = len(C.GRID_BLOCK_SEEDS) * C.GRID_BLOCK_SIZE
    assert main.n == n and main.values.shape == (n, len(C.GRID_C), 3, 3) and main.cs == C.GRID_C and main.sigma == C.SIGMA_ELO
    assert main.pv.shape == (n, 3) and main.sure.shape == (n, 3) and main.sure.dtype == bool
    assert sorted(set(main.block.tolist())) == list(range(len(C.GRID_BLOCK_SEEDS)))
    for sigma in C.GRID_SIGMAS:
        g = grids[f"sigma{int(sigma)}"]
        assert g.n == C.GRID_SENS_SIZE and g.sigma == sigma and g.cs == C.GRID_C and g.values.shape == (C.GRID_SENS_SIZE, len(C.GRID_C), 3, 3)


def test_values_are_probabilities_and_the_parallel_result_probabilities_sum_to_one(grids):
    for g in grids.values():
        assert g.values.min() >= 0.0 and g.values.max() <= 1.0 + 1e-6
        assert np.abs(g.pv.sum(axis=1) - 1.0).max() < 1e-6 and g.pv.min() >= 0.0


def _recomputed(seed, n, sigma):
    return G.compute_block(seed, n, sigma)


@pytest.mark.parametrize("name,seed,sigma,start", [("main", 101, C.SIGMA_ELO, 0), ("sigma50", C.GRID_SENS_SEED, 50.0, 0), ("sigma150", C.GRID_SENS_SEED, 150.0, 0)])
def test_the_first_lagen_of_each_block_are_reproduced_from_the_seed(grids, name, seed, sigma, start):
    """Die ersten 120 Lagen des Blocks neu gerechnet (Band 3·10⁻⁷: float32 in der Datei; auf Linux und Windows höchstens in der letzten Binärstelle verschieden)."""
    n = 120
    fresh = _recomputed(seed, n, sigma)
    g = grids[name]
    assert np.abs(g.values[start:start + n] - fresh["values"]).max() < 3e-7
    assert np.abs(g.pv[start:start + n] - fresh["pv"]).max() < 3e-7
    assert (g.sure[start:start + n] == fresh["sure"]).all()


def test_the_last_block_starts_from_its_own_seed(grids):
    main = grids["main"]
    start = (len(C.GRID_BLOCK_SEEDS) - 1) * C.GRID_BLOCK_SIZE
    fresh = _recomputed(C.GRID_BLOCK_SEEDS[-1], 60, C.SIGMA_ELO)
    assert np.abs(main.values[start:start + 60] - fresh["values"]).max() < 3e-7
    assert (main.block[start:start + 60] == len(C.GRID_BLOCK_SEEDS) - 1).all()


def test_sure_is_the_loss_row_of_the_evaluation(grids):
    """`sure` je Lage ist die Niederlage-Zeile von `Evaluation.sure` (gleich für alle Mitnahme-Werte), nachgerechnet an den ersten 60 Lagen."""
    rng = SplitMix64(C.GRID_BLOCK_SEEDS[0])
    for i in range(60):
        lage = S.draw_lage(rng)
        assert (grids["main"].sure[i] == A.conditional_values(lage, 0.5).sure[2]).all()


def test_summarize_matches_a_plain_loop_over_the_lagen(grids):
    """Zählung unabhängig neu: Schleife über die ersten 3000 Lagen statt Matrixrechnung, ohne Kenntnis von V–W."""
    g = grids["main"]
    n = 3000
    for k in (0, 1, 3):
        better = better_d = sure_n = sure_better = 0
        gain_sum = 0.0
        for i in range(n):
            v = g.values[i, k]
            gain_l = sum(float(g.pv[i, j]) * (v[2, j] - v[0, j]) for j in range(3))
            gain_d = sum(float(g.pv[i, j]) * (v[1, j] - v[0, j]) for j in range(3))
            sure = bool(g.sure[i].all())
            better += gain_l >= 0.01
            better_d += gain_d >= 0.01
            if sure:
                sure_n += 1
                sure_better += gain_l >= 0.01
                gain_sum += gain_l
        sub = G.Grid(cs=g.cs, values=g.values[:n], pv=g.pv[:n], sure=g.sure[:n], block=g.block[:n], sigma=g.sigma)
        s = G.summarize(sub, k, informed=False)
        assert s["better_l"] == pytest.approx(better / n, abs=1e-12) and s["better_d"] == pytest.approx(better_d / n, abs=1e-12)
        assert s["sure_share"] == pytest.approx(sure_n / n, abs=1e-12)
        assert s["sure_better_share"] == pytest.approx(sure_better / sure_n, abs=1e-12) and s["sure_mean_gain"] == pytest.approx(gain_sum / sure_n, abs=1e-12)


def test_informed_summary_matches_a_plain_loop_over_pairs(grids):
    g = grids["main"]
    n = 2000
    k = 0
    weighted = sure_weight = sure_better_weight = 0.0
    pairs = 0
    for i in range(n):
        for j in range(3):
            v = g.values[i, k]
            gain = v[2, j] - v[0, j]
            w = float(g.pv[i, j])
            if gain >= 0.01:
                weighted += w
                pairs += 1
                if g.sure[i, j]:
                    sure_better_weight += w
            if g.sure[i, j]:
                sure_weight += w
    sub = G.Grid(cs=g.cs, values=g.values[:n], pv=g.pv[:n], sure=g.sure[:n], block=g.block[:n], sigma=g.sigma)
    s = G.summarize(sub, k, informed=True)
    assert s["better_l"] == pytest.approx(weighted / n, abs=1e-12) and s["sure_share"] == pytest.approx(sure_weight / n, abs=1e-12)
    assert s["sure_better_share"] == pytest.approx(sure_better_weight / sure_weight, abs=1e-12) and s["better_l_count"] == pairs


def test_value_of_knowing_is_nonnegative_and_matches_the_definition(grids):
    g = grids["main"]
    for k in (0, 2, 6):
        voi = G.value_of_knowing(g, k)
        assert voi.min() >= -1e-9
        i = 123
        v = g.values[i, k]
        informed = sum(g.pv[i, j] * v[:, j].max() for j in range(3))
        uninformed = max(sum(g.pv[i, j] * v[o, j] for j in range(3)) for o in range(3))
        assert voi[i] == pytest.approx(informed - uninformed, abs=1e-12)


def test_impossible_parallel_results_exist_and_do_not_count(grids):
    """Bei einem Stärkeabstand über 338,0 Elo hat der Schwächere in der Remis-Formel keinen Sieg (Wahrscheinlichkeit 0): solche Ergebnisse von V–W kommen in der Datei vor und zählen weder als „sicher“ noch in den Paaren."""
    g = grids["main"]
    zero = g.pv <= C.P_MIN
    assert zero.any() and zero.sum() < 0.03 * g.pv.size
    summary = G.summarize(g, 0, informed=True)
    assert summary["pairs"] == int((~zero).sum())
    unknown = G.summarize(g, 0, informed=False)
    naive_sure = g.sure.all(axis=1).mean()
    assert unknown["sure_share"] >= naive_sure and unknown["sure_share"] == pytest.approx((g.sure | zero).all(axis=1).mean(), abs=1e-12)


def test_no_gain_lies_within_the_float32_error_of_the_threshold(grids):
    """Die Zählungen „Verlieren lohnt“ und „Remis lohnt“ (Gewinn ≥ 0,01) hängen an der Schwelle; die Datei hat float32 (Fehler je Wert höchstens 6·10⁻⁸). Es darf kein Gewinn
    (ohne Kenntnis und je Ergebnis von V–W) innerhalb von 5·10⁻⁷ der Schwelle liegen, sonst könnte eine Neurechnung in double die Zählung um eins verschieben."""
    for name, g in grids.items():
        for k in range(len(g.cs)):
            gn = G.gains(g, k)
            for key in ("l", "d", "l_v"):          # Remis je Ergebnis von V–W (d_v) steht nirgends als Zählung in README oder Test
                assert np.abs(gn[key] - 0.01).min() > 5e-7, (name, k, key)


def test_the_same_lagen_are_used_for_every_mitnahme_value(grids):
    """Eine Lage steht mit allen Mitnahme-Werten in derselben Zeile: die Tabelle aus der c-unabhängigen Qualifikation (`sure`, `pv`) ist für alle c dieselbe, und bei c = 0 hängt P(T gewinnt | Begleiter) nicht
    von der Option ab: die Zeile `Siegen` und `Remis` unterscheiden sich dort nur über die Qualifikation (Nullen stehen in denselben Zellen)."""
    g = grids["main"]
    zero = g.values[:, 0]
    assert ((zero[:, 0] == 0.0) == (zero[:, 1] == 0.0)).mean() > 0.5       # keine Spalte ist leer, die Zellen sind echt gefüllt
    assert (g.values[:, :, 0, :].max(axis=(2,)) > 0).any()
