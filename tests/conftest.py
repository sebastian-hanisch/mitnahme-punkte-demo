"""Gemeinsame Fixtures: Mini-Lagen, an denen jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mit_algorithm import Lage  # noqa: E402


@pytest.fixture
def alles_gleich():
    """Alle sechs Mannschaften gleich stark, jedes Spiel der ersten beiden Spieltage ein Remis: T, U, V, W haben je 2 Punkte, Y–Z Remis.
    Jede Partie: Sieg 0,375, Remis 0,25, Niederlage 0,375 (Remisanteil 25 % bei gleicher Stärke). Alle Handrechnungen der Tests stehen in den Docstrings."""
    return Lage(ratings=(0.0,) * 6, tv=1, uw=1, tw=1, uv=1, yz=1)


@pytest.fixture
def t_ueberlegen():
    """T mit 6 Punkten (zwei Siege) und so stark, dass T jede Endrundenpartie mit Wahrscheinlichkeit nahe 1 gewinnt; die anderen gleich stark."""
    return Lage(ratings=(4000.0, 0.0, 0.0, 0.0, 0.0, 0.0), tv=3, uw=1, tw=3, uv=1, yz=1)
