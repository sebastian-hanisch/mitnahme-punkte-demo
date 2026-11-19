"""Plotly-Abbildungen: alle Achsen gesperrt (fixedrange), Spuren und Werte stammen aus der Rechnung, die Achse der Balken beginnt bei null."""

import pytest

import mit_constants as C
import mit_evaluation as ev
import mit_grid as G
import mit_visualization as V


@pytest.fixture(scope="module")
def analysis():
    return ev.analyse(ev.Settings(c=0.0, seed=1462, informed=True))


def _locked(fig):
    return fig.layout.xaxis.fixedrange is True and fig.layout.yaxis.fixedrange is True


def test_every_figure_has_locked_axes(analysis):
    rows = ev.sweep_c(analysis.lage)
    grid_rows = ev.grid_rows(G.load_grids(), False)
    for fig in (V.build_options(analysis), V.build_known(analysis), V.build_sweep_levels(rows), V.build_sweep_gain(rows), V.build_grid(grid_rows)):
        assert _locked(fig)


def test_options_bars_show_the_exact_values_and_start_at_zero(analysis):
    fig = V.build_options(analysis)
    assert list(fig.data[0].x) == list(C.OPTION_LABELS)
    assert list(fig.data[0].y) == pytest.approx([100.0 * float(v) for v in analysis.value], abs=1e-12)
    assert fig.layout.yaxis.range[0] == 0


def test_known_chart_has_one_trace_per_option_with_the_three_parallel_results(analysis):
    fig = V.build_known(analysis)
    assert [t.name for t in fig.data] == list(C.OPTION_LABELS)
    for o, trace in enumerate(fig.data):
        assert list(trace.y) == pytest.approx([100.0 * float(analysis.ev.value[o, k]) for k in range(3)], abs=1e-12)
        assert list(trace.x) == list(C.V_LABELS)


def test_sweep_figures_use_the_21_values_and_mark_the_jump_points(analysis):
    rows = ev.sweep_c(analysis.lage)
    levels, gains = V.build_sweep_levels(rows), V.build_sweep_gain(rows)
    assert len(levels.data) == 3 and all(len(t.x) == 21 for t in levels.data) and len(gains.data) == 2
    jumps = sorted(shape.x0 for shape in levels.layout.shapes if shape.type == "line" and shape.x0 is not None)
    assert jumps == pytest.approx(sorted(ev.JUMPS))
    assert list(gains.data[0].y) == pytest.approx([100.0 * r["gain_l"] for r in rows], abs=1e-12)


def test_grid_chart_has_one_bar_per_mitnahme_value():
    rows = ev.grid_rows(G.load_grids(), False)
    fig = V.build_grid(rows)
    assert len(fig.data) == 2 and all(len(t.x) == len(C.GRID_C) for t in fig.data)
    assert list(fig.data[0].y) == pytest.approx([100.0 * r["better_l"] for r in rows], abs=1e-12)
