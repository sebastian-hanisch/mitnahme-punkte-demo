"""Rechnet das Raster über viele gewürfelte Lagen vor und legt es in data/lagen.npz ab (rund 3 bis 6 Minuten).

Aufruf im Ordner der Demo: python tools/build_grid.py. Die Datei wird nur überschrieben, wenn sie neu gerechnet wurde; die Tests (tests/test_grid.py) rechnen Stichproben daraus
neu und vergleichen sie mit der Datei. Nach jeder Änderung an Kern, Zufallsstrom oder Konstanten des Rasters neu ausführen und die README-Zahlen nachziehen."""

import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import mit_constants as C  # noqa: E402
import mit_grid as G  # noqa: E402


def main() -> None:
    t0 = time.perf_counter()
    arrays = G.build_arrays()
    target = ROOT / C.GRID_FILE
    target.parent.mkdir(exist_ok=True)
    np.savez_compressed(target, **arrays)
    print(f"{target} geschrieben ({target.stat().st_size / 1e6:.2f} MB, {time.perf_counter() - t0:.0f} s)")


if __name__ == "__main__":
    main()
