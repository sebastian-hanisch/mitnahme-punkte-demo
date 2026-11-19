"""Jede Zahl der README wird hier nachgerechnet (DEMO-PLAYBOOK §4): über dieselben Auswertungsfunktionen wie in der App, aus dem vorgerechneten Raster und aus der exakten Rechnung.

Die Zählungen stehen als ganze Zahlen im Test, die Prozentwerte als gerundete Zahl; Bänder: halbe Einheit der letzten genannten Stelle. Die README-Sätze werden mit `in README` gesucht, damit Text und Test nicht auseinanderlaufen.
Zahlen, die nicht in diesem Test stehen, sind in der README als „Messung dieser README, nicht im Test“ gekennzeichnet."""

import math
from pathlib import Path

import pytest

import mit_algorithm as A
import mit_constants as C
import mit_evaluation as ev
import mit_grid as G
import mit_scenario as S

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def grids():
    return G.load_grids()


@pytest.fixture(scope="module")
def rows(grids):
    return {r["c"]: r for r in ev.grid_rows(grids, informed=False)}


@pytest.fixture(scope="module")
def rows_informed(grids):
    return {r["c"]: r for r in ev.grid_rows(grids, informed=True)}


def _count(r):
    return round(r["better_l"] * r["n"])


def test_sure_lagen(rows):
    r = rows[0.0]
    assert r["n"] == 20000 and round(r["sure_share"] * r["n"]) == 2358 and round(100 * r["sure_share"], 1) == 11.8
    assert len({round(x["sure_share"], 12) for x in rows.values()}) == 1       # die Sicherheit hängt nicht an c
    assert "**11,8 % der Lagen (2.358 von 20.000)**" in README


def test_without_mitnahme(rows):
    r = rows[0.0]
    assert _count(r) == 418 and round(100 * r["better_l"], 2) == 2.09
    assert round(100 * G.standard_error(r["better_l"], r["n"]), 2) == 0.10
    lo, hi = r["better_l_blocks"]
    assert round(100 * lo, 2) == 1.73 and round(100 * hi, 2) == 2.48
    assert round(100 * r["sure_better_share"], 1) == 15.1 and round(r["sure_better_share"] * 2358) == 355 and r["better_l_unsure_count"] == 63
    assert round(r["better_d"] * r["n"]) == 573 and 100 * r["better_d"] == pytest.approx(2.865, abs=1e-9)       # 573 von 20.000, genau 2,865 %
    assert round(100 * r["sure_mean_gain"], 2) == 0.02 and round(100 * r["sure_max_gain"], 2) == 22.86
    for text in ("**2,09 % aller Lagen (418 von 20.000; Standardfehler 0,10 Prozentpunkte; zwischen den fünf Zufalls-Seeds 1,73 bis 2,48 %)**", "**15,1 % (355 von 2.358)**", "die übrigen 63 Lagen",
                 "Ein Remis lohnt in 2,865 % aller Lagen (573)", "+0,02 Prozentpunkte", "+22,86 Prozentpunkte"):
        assert text in README


def test_small_mitnahme(rows):
    r = rows[0.2]
    assert _count(r) == 32 and round(100 * r["better_l"], 2) == 0.16 and round(r["sure_better_share"] * 2358) == 31 and round(100 * r["sure_better_share"], 2) == 1.31
    assert r["better_l_unsure_count"] == 1 and round(100 * r["sure_max_gain"], 2) == 12.56
    for text in ("0,16 % aller Lagen (32 von 20.000; unter den sicheren Lagen 1,31 %, 31 von 2.358)", "+12,56 Prozentpunkte"):
        assert text in README


def test_larger_mitnahme_never_pays_in_these_lagen(rows, grids):
    g = grids["main"]
    for c in (0.4, 0.5, 0.6, 0.8, 1.0):
        assert _count(rows[c]) == 0 and rows[c]["sure_better_share"] == 0.0
    assert ev.first_zero_c(list(rows.values())) == 0.4
    assert 3 / 20000 == pytest.approx(0.00015)
    for k, c in enumerate(g.cs):
        gains = G.gains(g, k)["l"]
        if c in (0.4, 0.5, 0.6):
            assert round(100 * gains.max(), 2) == 0.44 and int((gains > 1e-9).sum()) == 1
        if c in (0.8, 1.0):
            assert int((gains > 1e-9).sum()) == 0 and gains.max() <= 1e-9
    for text in ("**ab c = 0,4 in keiner der 20.000 Lagen**", "0,015 %", "+0,44 Prozentpunkte (eine Lage)"):
        assert text in README


def test_mean_change_in_sure_lagen(rows):
    expected = {0.2: -6.25, 0.4: -12.11, 0.5: -12.48, 0.6: -12.86, 0.8: -18.20, 1.0: -23.40}
    for c, value in expected.items():
        assert 100 * rows[c]["sure_mean_gain"] == pytest.approx(value, abs=0.0051), c
    assert "−6,25 (c = 0,2), −12,11 (0,4), −12,48 (0,5), −12,86 (0,6), −18,20 (0,8), −23,40 Prozentpunkte (1,0)" in README


def test_draw_pays_with_mitnahme_too(rows):
    expected = {0.2: (173, 0.865), 0.4: (107, 0.535), 0.5: (83, 0.415), 0.6: (66, 0.330), 0.8: (61, 0.305), 1.0: (54, 0.270)}
    for c, (count, share) in expected.items():
        assert round(rows[c]["better_d"] * 20000) == count and 100 * rows[c]["better_d"] == pytest.approx(share, abs=1e-9), c       # genaue Dezimalbrüche: Zählung durch 20.000
    assert "0,865 % (c = 0,2; 173 Lagen), 0,535 % (0,4; 107), 0,415 % (0,5; 83), 0,330 % (0,6; 66), 0,305 % (0,8; 61), 0,270 % (1,0; 54)" in README


def test_with_knowledge_of_the_parallel_game(rows_informed):
    expected = {0.0: (1479, 2.40), 0.2: (216, 0.35), 0.4: (21, 0.03), 0.5: (26, 0.04), 0.6: (38, 0.05), 0.8: (4, 0.003), 1.0: (2, 0.001)}
    for c, (pairs, share) in expected.items():
        r = rows_informed[c]
        assert r["better_l_count"] == pairs and r["pairs"] == 59675, c
        assert round(100 * r["better_l"], 3 if share < 0.01 else 2) == pytest.approx(share, abs=1e-9), c
    assert round(100 * rows_informed[1.0]["sure_max_gain"], 2) == 6.06 and round(100 * rows_informed[0.0]["sure_max_gain"], 2) == 29.70
    assert "(1.479, 216, 21, 26, 38, 4 bzw. 2 Paare)" in README and "59.675 mögliche Paare" in README
    assert "2,40 % (c = 0), 0,35 % (0,2), 0,03 % (0,4), 0,04 % (0,5), 0,05 % (0,6), 0,003 % (0,8), 0,001 % (1,0)" in README
    assert "+6,06 Prozentpunkte" in README


def test_value_of_knowing(rows):
    assert round(100 * rows[0.0]["voi_mean"], 2) == 0.02
    for c in (0.2, 0.4, 0.5, 0.6, 0.8, 1.0):
        assert round(100 * rows[c]["voi_mean"], 2) == 0.01, c
    assert round(100 * rows[0.0]["voi_share"], 2) == 0.67 and round(100 * rows[0.8]["voi_share"], 2) == 0.22
    assert "im Mittel 0,02 Prozentpunkte bei c = 0 und 0,01 bei c ≥ 0,2" in README and "0,67 %" in README and "0,22 %" in README


def test_sigma_table(grids):
    expected = {"sigma50": (10.0, {0.0: (100, 1.25), 0.2: (0, 0.0)}), "sigma150": (13.0, {0.0: (162, 2.025), 0.2: (34, 0.425), 0.4: (5, 0.0625), 0.5: (5, 0.0625), 0.6: (5, 0.0625), 0.8: (0, 0.0), 1.0: (0, 0.0)})}
    for name, (sure, per_c) in expected.items():
        g = grids[name]
        assert g.n == 8000
        for k, c in enumerate(g.cs):
            s = G.summarize(g, k, informed=False)
            assert round(100 * s["sure_share"], 1) == sure
            if c in per_c:
                assert s["better_l_count"] == per_c[c][0] and 100 * s["better_l"] == pytest.approx(per_c[c][1], abs=1e-9), (name, c)       # Zählung durch 8.000: genaue Dezimalbrüche
    g50 = grids["sigma50"]
    assert all(G.summarize(g50, k, informed=False)["better_l_count"] == 0 for k in range(1, len(g50.cs)))
    for text in ("10,0 %", "1,25 % (100 von 8.000 Lagen)", "13,0 %", "2,025 % (162)", "0,425 % (34)", "0,0625 % (5)"):
        assert text in README


def test_the_example_lage(rows):
    a = ev.analyse(ev.Settings(c=0.0, seed=1462))
    assert a.table == (6, 2, 1, 1) and a.sure_loss
    assert [round(100 * float(v), 2) for v in a.value] == [27.99, 30.47, 45.98]
    wins = {r["partner"]: (round(100 * r["share"], 1), round(100 * r["win"], 1)) for r in ev.carried_rows(a, 0)}
    assert wins == {"U": (8.3, 46.0), "V": (69.1, 21.8), "W": (22.5, 40.4)}
    assert {r["partner"]: round(100 * r["share"], 1) for r in ev.carried_rows(a, 2)} == {"U": 100.0, "V": 0.0, "W": 0.0}
    assert round(S.make_lage(1462).ratings[2]) == 232 and max(S.make_lage(1462).ratings) == S.make_lage(1462).ratings[2]
    sweep = {r["c"]: r for r in ev.sweep_c(a.lage)}
    assert [round(100 * sweep[c]["gain_l"], 1) for c in (0.0, 0.2, 0.5, 1.0)] == [18.0, 4.1, -7.9, -32.4]
    for text in ("27,99 %, Remis 30,47 %, Verlieren 45,98 %", "69,1 %", "21,8 %", "+18,0", "+4,1", "−7,9", "−32,4"):
        assert text in README


def test_probe_agrees_with_the_exact_value():
    a = ev.analyse(ev.Settings(c=0.0, seed=1462))
    devs, estimates, errors = [], [], []
    for o in range(3):
        p, se = S.probe(a.lage, 0.0, A.OPTIONS[o], C.MC_N, 1462)
        devs.append(abs(p - a.value[o]) / se)
        estimates.append(round(100 * p, 1))
        errors.append(round(100 * se, 2))
    assert estimates == [28.0, 30.7, 46.1] and errors == [0.32, 0.33, 0.35] and round(max(devs), 1) == 0.6
    worst = 0.0
    for seed in range(1, 6):
        for o in range(3):
            p, se = S.probe(a.lage, 0.0, A.OPTIONS[o], C.MC_N, seed)
            worst = max(worst, abs(p - a.value[o]) / se)
    assert 2.2 < worst <= 2.3
    for text in ("28,0 %, 30,7 % und 46,1 %", "0,32, 0,33 und 0,35 Prozentpunkte", "höchstens 0,6 Standardfehler", "höchstens 2,3 Standardfehler"):
        assert text in README


def test_impossible_results(grids):
    g = grids["main"]
    zero = g.pv <= C.P_MIN
    assert int(zero.sum()) == 325 and zero.size == 60000 and int(zero.any(axis=1).sum()) == 325
    assert round(100 * zero.sum() / zero.size, 2) == 0.54 and round(100 * zero.any(axis=1).mean(), 1) == 1.6
    assert 400 * math.log10(7) == pytest.approx(338.04, abs=0.005)
    for text in ("338,0 Elo", "325 von 60.000", "1,6 %"):
        assert text in README


def test_the_number_of_possible_pairs_in_the_informed_rows(rows_informed):
    assert {r["pairs"] for r in rows_informed.values()} == {59675}
    assert rows_informed[0.0]["pairs"] == 60000 - 325


def test_grid_layout_numbers():
    assert C.GRID_BLOCK_SEEDS == (101, 102, 103, 104, 105) and C.GRID_BLOCK_SIZE == 4000 and C.GRID_SENS_SIZE == 8000 and C.GRID_C == (0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0)
    assert "fünf feste Zufalls-Seeds zu je 4.000 Lagen" in README and "je 8.000 Lagen" in README
    size = (Path(__file__).resolve().parent.parent / C.GRID_FILE).stat().st_size
    assert 2.7e6 < size < 2.9e6 and "2,8 MB" in README


def test_the_plan_numbers_quoted_in_the_readme_are_the_prediction_not_a_result():
    """Zahlen der Vormessung (nicht von dieser Demo gemessen): sie stehen in der README nur im Abschnitt „Befunde und Korrekturen“ und als Plan gekennzeichnet."""
    section = README.split("## Befunde und Korrekturen gegenüber dem Plan")[1].split("## ")[0]
    for text in ("3,1 %", "0,3 %", "17,8 %"):
        assert text in section


def test_every_test_named_in_the_readme_exists():
    """Die Spalte „Test“ der Befund-Tabelle und die Verweise im Text nennen nur Tests, die es gibt (`datei.py::name`, Folgenamen `::name` gehören zur zuletzt genannten Datei)."""
    import re

    tests_dir = Path(__file__).resolve().parent
    current = None
    found = 0
    for span in re.findall(r"`([^`]+)`", README):
        m = re.fullmatch(r"(test_\w+\.py)::(test_\w+)", span)
        if m:
            current = m.group(1)
            name = m.group(2)
        elif re.fullmatch(r"::(test_\w+)", span) and current:
            name = span[2:]
        else:
            continue
        source = (tests_dir / current).read_text(encoding="utf-8")
        assert re.search(rf"^def {name}\(", source, re.M), (current, name)
        found += 1
    assert found >= 17
