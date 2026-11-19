"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

Rechenaufwand (DEMO-PLAYBOOK §1c): Die Endrunde zählt alle 3^6 = 729 Ergebnisse der sechs Spiele auf (ein Aufruf rund 0,1 ms bis 1 ms); eine Lage braucht je Mitnahme-Wert höchstens
fünf solche Aufrufe (drei Begleiter, für den Begleiter U je Option einen), der Sweep über 21 Mitnahme-Werte also rund 100 Aufrufe: unter einer Sekunde. Die Rasterrechnung über viele Lagen
steht vorgerechnet in `data/lagen.npz` (Skript `tools/build_grid.py`), nicht in der App."""

# --- Regler ----------------------------------------------------------------------------------------------------------------------------------
C_MIN, C_MAX, C_STEP, DEFAULT_C = 0.0, 1.0, 0.05, 0.0      # Mitnahme c: Anteil der Punkte aus der Partie gegen die andere Mannschaft derselben Gruppe
SEED_MAX, DEFAULT_SEED = 999999, 1462                       # Zufalls-Seed der Lage (Stärken und Ergebnisse der ersten beiden Spieltage)
DEFAULT_INFORMED = False                                    # T kennt das Ergebnis des Parallelspiels V–W vor dem eigenen Spiel

# --- feste Annahmen --------------------------------------------------------------------------------------------------------------------------
SIGMA_ELO = 100.0       # Elo-Stärken der sechs Mannschaften ~ Normal(0, SIGMA_ELO) (Annahme)
DRAW_SHARE = 0.25       # Remisanteil bei gleich starken Mannschaften; bei Stärkeunterschieden höchstens 2 · min(e, 1 − e) (Annahme)
ELO_SCALE = 400.0       # Elo-Erwartung e = 1 / (1 + 10^((r_b − r_a) / 400))
ELO_CLAMP = 300.0       # Exponent höchstens 10^±300: kein Überlauf bei absurden Stärkeabständen (nur in Randfalltests erreicht)
TIE_TOL = 1e-9          # Gleichstand der Endrunden-Punkte (Mitnahme-Werte sind Vielfache von 0,05, Unterschiede also mindestens 0,05 · 1)
P_MIN = 1e-12         # Ergebnisse des Parallelspiels V–W mit höchstens dieser Wahrscheinlichkeit zählen nicht (bei Abstand über 338,0 Elo gewinnt der Schwächere nie: Wahrscheinlichkeit 0)
GAIN_PP = 1.0           # „Verlieren lohnt“: Gewinn an P(T gewinnt die Endrunde) von mindestens einem Prozentpunkt gegenüber dem Siegen

# --- Raster über viele Lagen (vorgerechnet, data/lagen.npz) ----------------------------------------------------------------------------------
GRID_C = (0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0)                 # Mitnahme-Werte des Rasters: 0, je ein Wert in den Stufen (0, 1/3), (1/3, 1/2), (1/2, 2/3), (2/3, 1) und die Sprungstellen 1/2 und 1
GRID_BLOCK_SEEDS = (101, 102, 103, 104, 105)                 # fünf feste Zufalls-Seeds; je Seed ein Block von GRID_BLOCK_SIZE Lagen
GRID_BLOCK_SIZE = 4000
GRID_SIGMAS = (50.0, 150.0)                                  # Empfindlichkeit gegenüber den Stärken: ein Block je Streuung (Seed GRID_SENS_SEED)
GRID_SENS_SIZE = 8000
GRID_SENS_SEED = 201
GRID_FILE = "data/lagen.npz"
SWEEP_C = tuple(round(0.05 * k, 2) for k in range(21))       # Sweep über die Mitnahme für die Lage der Seitenleiste (exakt, live)

# --- Probe mit gewürfelten Turnieren --------------------------------------------------------------------------------------------------------------
MC_N = 20000
MC_N_TEST = 40000

# --- Beschriftungen ---------------------------------------------------------------------------------------------------------------------------
TEAMS = ("T", "U", "V", "W")                  # Gruppe der Lage; letzter Spieltag: T–U und V–W gleichzeitig
OTHER = ("Y", "Z")                            # die beiden Weitergekommenen der anderen Gruppe
OPTION_LABELS = ("Siegen", "Remis", "Verlieren")      # Optionen von T im Spiel T–U (in dieser Reihenfolge: 3, 1, 0 Punkte)
V_LABELS = ("V gewinnt", "V–W remis", "W gewinnt")        # Ergebnisse des Parallelspiels V–W (aus Sicht von V: 3, 1, 0 Punkte)

COLOR_WIN = "#2F6B65"
COLOR_DRAW = "#c9743b"
COLOR_LOSS = "#8e44ad"
COLOR_LINE = "#4c78a8"
COLOR_GREY = "rgba(150,150,150,0.8)"
OPTION_COLORS = (COLOR_WIN, COLOR_DRAW, COLOR_LOSS)

# --- Presets: Lagen (Zufalls-Seeds der Lage, gefunden mit einer Suche über die Seeds 1 bis 4000; die Eigenschaft jeder Lage hält tests/test_presets.py fest) -----
PRESETS = {
    "Verlieren lohnt ohne Mitnahme (c = 0)": {"c": 0.0, "seed": 1462, "informed": False},
    "Dieselbe Lage, Mitnahme c = 0,2": {"c": 0.2, "seed": 1462, "informed": False},
    "Dieselbe Lage, Mitnahme c = 0,5": {"c": 0.5, "seed": 1462, "informed": False},
    "Dieselbe Lage, volle Mitnahme (c = 1)": {"c": 1.0, "seed": 1462, "informed": False},
    "Remis lohnt mehr als der Sieg (c = 0)": {"c": 0.0, "seed": 2052, "informed": False},
    "T nicht sicher weiter: Siegen ist besser (c = 0,5)": {"c": 0.5, "seed": 130, "informed": False},
    "T kennt V–W: Verlieren lohnt bei einem Ergebnis (c = 0,5)": {"c": 0.5, "seed": 1863, "informed": True},
}
PRESET_HELP = {
    "Verlieren lohnt ohne Mitnahme (c = 0)": "Lage mit dem Zufalls-Seed 1462: T hat nach zwei Spieltagen 6 Punkte, U 2, V und W je 1. Nichts wird mitgenommen; T kennt V–W nicht.",
    "Dieselbe Lage, Mitnahme c = 0,2": "Dieselbe Lage mit einer kleinen Mitnahme (c = 0,2): die Mitnahme entscheidet nur noch Gleichstände der Endrunde.",
    "Dieselbe Lage, Mitnahme c = 0,5": "Dieselbe Lage mit halber Mitnahme (c = 0,5): die Niederlage kostet T 1,5 Startpunkte.",
    "Dieselbe Lage, volle Mitnahme (c = 1)": "Dieselbe Lage mit voller Mitnahme (c = 1): die Niederlage kostet T 3 Startpunkte.",
    "Remis lohnt mehr als der Sieg (c = 0)": "Lage mit dem Zufalls-Seed 2052, ohne Mitnahme: hier schlägt das Remis den Sieg, das Verlieren nicht.",
    "T nicht sicher weiter: Siegen ist besser (c = 0,5)": "Lage mit dem Zufalls-Seed 130 und halber Mitnahme: T kommt nach einer Niederlage nicht sicher weiter, Siegen ist klar die beste Option.",
    "T kennt V–W: Verlieren lohnt bei einem Ergebnis (c = 0,5)": "Lage mit dem Zufalls-Seed 1863, halbe Mitnahme, T kennt das Ergebnis von V–W (Gijón-Konstellation): beim Ergebnis „Remis“ von V–W lohnt Verlieren, ohne Kenntnis nicht.",
}
