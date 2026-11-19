"""Kennzahlen, Verdikte, Experimente und das wachsende Beispiel.

Verdikte sind reine Funktionen `verdict_*(...) -> (Art, Text)`; die App ruft `getattr(st, Art)(Text)`, `tests/test_verdicts.py` prüft Schwellen und jede Zahl im Text."""

from dataclasses import dataclass

import numpy as np

import mit_algorithm as A
import mit_constants as C
import mit_grid as G
import mit_scenario as S

GAIN = C.GAIN_PP / 100.0                    # Schwelle „lohnt“ als Wahrscheinlichkeit
JUMPS = (1 / 3, 1 / 2, 2 / 3, 1.0)           # Sprungstellen von c: dort ändert sich die Reihenfolge der Endrunden-Punkte (Beweis im 📐-Expander, Test in test_eigenschaften)
RESULT_TEXT = {3: "Sieg", 1: "Remis", 0: "Niederlage"}


def de(x: float, digits: int = 2) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{digits}f}".replace(".", ",")


def pct(p: float, digits: int = 2) -> str:
    """Wahrscheinlichkeit als Prozentzahl mit Dezimalkomma."""
    return de(100.0 * p, digits) + " %"


def pp(delta: float, digits: int = 2) -> str:
    """Differenz zweier Wahrscheinlichkeiten in Prozentpunkten (mit Vorzeichen)."""
    text = de(abs(100.0 * delta), digits)
    if float(text.replace(",", ".")) == 0.0:
        return text + " Prozentpunkte"       # null (auch −1e-15 aus der Rundung) ohne Vorzeichen
    return ("+" if delta > 0 else "−") + text + " Prozentpunkte"


@dataclass(frozen=True)
class Settings:
    c: float = C.DEFAULT_C
    seed: int = C.DEFAULT_SEED
    informed: bool = C.DEFAULT_INFORMED


@dataclass(frozen=True)
class Analysis:
    settings: Settings
    lage: A.Lage
    table: tuple              # Punkte von T, U, V, W nach zwei Spieltagen
    ev: A.Evaluation
    value: np.ndarray         # (3,) P(T gewinnt die Endrunde) je Option, wenn T V–W nicht kennt
    qualify: np.ndarray       # (3,) P(T kommt in die Endrunde) je Option, wenn T V–W nicht kennt
    gain_l: float             # Verlieren minus Siegen
    gain_d: float             # Remis minus Siegen
    best: int                 # beste Option (Index in OPTIONS; bei Gleichheit die frühere: Siegen vor Remis vor Verlieren)
    sure_loss: bool           # T kommt auch bei Niederlage bei jedem Ergebnis von V–W sicher weiter
    best_known: tuple         # beste Option je Ergebnis von V–W, wenn T es kennt
    value_known: float        # Erwartung der besten Option je Ergebnis von V–W
    voi: float                # value_known minus bester Wert ohne Kenntnis (Wert des Wissens um V–W)


def _first_best(values) -> int:
    """Index des größten Werts; bei Gleichheit (Toleranz 1e-12) der kleinste Index."""
    top = max(values)
    return next(i for i, v in enumerate(values) if v >= top - 1e-12)


def analyse(s: Settings) -> Analysis:
    lage = S.make_lage(s.seed)
    return analyse_lage(lage, s)


def analyse_lage(lage: A.Lage, s: Settings) -> Analysis:
    ev = A.conditional_values(lage, s.c)
    value = ev.value_unknown()
    best_known = tuple(_first_best(ev.value[:, k]) for k in range(3))
    value_known = float(sum(ev.p_v[k] * ev.value[best_known[k], k] for k in range(3)))
    return Analysis(
        settings=s, lage=lage, table=A.stage1_table(lage), ev=ev, value=value, qualify=ev.qualify_unknown(),
        gain_l=float(value[2] - value[0]), gain_d=float(value[1] - value[0]), best=_first_best(value),
        sure_loss=ev.sure_loss_unknown(), best_known=best_known, value_known=value_known, voi=value_known - float(value.max()),
    )


def sweep_c(lage: A.Lage, cs=C.SWEEP_C) -> list:
    """Dieselbe Lage bei allen Mitnahme-Werten `cs` (exakt): P(T gewinnt die Endrunde) je Option ohne Kenntnis, Gewinne gegenüber dem Siegen, Wert des Wissens."""
    rows = []
    for c, ev in zip(cs, A.conditional_values_multi(lage, cs)):
        v = ev.value_unknown()
        known = sum(ev.p_v[k] * ev.value[:, k].max() for k in range(3))
        rows.append({"c": c, "win": float(v[0]), "draw": float(v[1]), "loss": float(v[2]), "gain_l": float(v[2] - v[0]), "gain_d": float(v[1] - v[0]), "voi": float(known - v.max())})
    return rows


# --- Tabellen des wachsenden Beispiels ---------------------------------------------------------------------------------------------------------------------

def game_rows(lage: A.Lage) -> list:
    """Die fünf Spiele der ersten beiden Spieltage mit Ergebnis (aus Sicht der zuerst genannten Mannschaft)."""
    names = C.TEAMS + C.OTHER
    games = [("Spieltag 1", 0, 2, lage.tv), ("Spieltag 1", 1, 3, lage.uw), ("Spieltag 2", 0, 3, lage.tw), ("Spieltag 2", 1, 2, lage.uv), ("andere Gruppe", 4, 5, lage.yz)]
    return [{"Spieltag": day, "Spiel": f"{names[i]} – {names[j]}", "Ergebnis": {3: f"{names[i]} gewinnt", 1: "Remis", 0: f"{names[j]} gewinnt"}[pts], "Stärken (Elo)": f"{lage.ratings[i]:.0f} / {lage.ratings[j]:.0f}"}
            for day, i, j, pts in games]


def standing_rows(a: Analysis) -> list:
    return [{"Mannschaft": C.TEAMS[i], "Elo-Stärke": float(a.lage.ratings[i]), "Punkte nach zwei Spieltagen": int(a.table[i])} for i in range(4)]


def option_rows(a: Analysis) -> list:
    """Je Option von T (ohne Kenntnis von V–W): P(T kommt weiter), Begleiter, P(T gewinnt die Endrunde)."""
    rows = []
    for o in range(3):
        partner = a.ev.partner[o].T @ a.ev.p_v          # (3,) P(T kommt mit U, V, W weiter), gemittelt über V–W
        rows.append({"o": o, "Option": C.OPTION_LABELS[o], "qualify": float(a.qualify[o]), "partner": tuple(float(x) for x in partner), "value": float(a.value[o]),
                     "sure": bool(a.ev.sure[o].all()) if o == 2 else None})
    return rows


def carried_rows(a: Analysis, o: int) -> list:
    """Für eine Option von T je möglichem Begleiter (U, V, W): die mitgenommenen Punkte von T und Begleiter (c mal die Stufe-1-Punkte), die Wahrscheinlichkeit des Begleiters
    (T kommt weiter und er ist der Zweite, gemittelt über V–W) und P(T gewinnt die Endrunde | Begleiter)."""
    rows = []
    for partner in A.PARTNERS:
        t_pts, p_pts = A.carried_points(a.lage, partner, A.OPTIONS[o])
        rows.append({"partner": C.TEAMS[partner], "t_pts": t_pts, "p_pts": p_pts, "t_carry": a.settings.c * t_pts, "p_carry": a.settings.c * p_pts,
                     "share": float(a.ev.partner[o, :, partner - 1] @ a.ev.p_v), "win": float(a.ev.final_win[o, partner - 1])})
    return rows


# --- Raster über viele Lagen -------------------------------------------------------------------------------------------------------------------------------

def grid_rows(grids: dict, informed: bool, name: str = "main") -> list:
    """Eine Zeile je Mitnahme-Wert des Rasters: Kennzahlen aus `mit_grid.summarize` (aus der Datei gezählt)."""
    grid = grids[name]
    rows = []
    for k, c in enumerate(grid.cs):
        s = G.summarize(grid, k, informed)
        s["c"] = c
        s["voi_mean"] = float(G.value_of_knowing(grid, k).mean())
        s["voi_share"] = float((G.value_of_knowing(grid, k) >= GAIN).mean())
        rows.append(s)
    return rows


def sigma_rows(grids: dict, informed: bool) -> list:
    """Empfindlichkeit gegenüber der Streuung der Stärken: je Streuung und Mitnahme „Verlieren lohnt“ unter den sicheren Lagen und der Anteil sicherer Lagen."""
    out = []
    for name in ("sigma50", "main", "sigma150"):
        grid = grids[name]
        rows = [G.summarize(grid, k, informed) for k in range(len(grid.cs))]
        out.append({"sigma": grid.sigma, "n": grid.n, "cs": grid.cs, "rows": rows})
    return out


# --- Verdikte (reine Funktionen) ------------------------------------------------------------------------------------------------------------------

def verdict_choice(a: Analysis) -> tuple:
    """Verdikt der Kernfrage für die Lage der Seitenleiste, T kennt V–W nicht."""
    w, d, l = (float(x) for x in a.value)
    if a.qualify.max() <= 0.0:
        return "info", "In dieser Lage kann sich T nicht mehr für die Endrunde qualifizieren: alle drei Optionen geben P(T gewinnt die Endrunde) = 0 %."
    numbers = f"Siegen {pct(w)}, Remis {pct(d)}, Verlieren {pct(l)}"
    if a.gain_l >= GAIN and a.gain_l >= a.gain_d:
        return "warning", f"**Hier lohnt es sich zu verlieren** (gemessen nur an der Chance auf den Titel der Endrunde, ohne Kosten des Verlierens). P(T gewinnt die Endrunde) steigt gegenüber dem Siegen um {pp(a.gain_l)} ({numbers}); T kennt V–W nicht, die Werte sind Mittel über die drei Ergebnisse."
    if a.gain_d >= GAIN:
        return "warning", f"**Hier lohnt ein Remis mehr als der Sieg.** P(T gewinnt die Endrunde) steigt gegenüber dem Siegen um {pp(a.gain_d)} ({numbers}); T kennt V–W nicht."
    if w - max(d, l) >= GAIN:
        return "success", f"**Siegen ist die beste Wahl.** P(T gewinnt die Endrunde): {numbers}, Vorsprung des Siegens {pp(w - max(d, l))}."
    return "info", f"Kein Unterschied von mindestens {de(C.GAIN_PP, 0)} Prozentpunkt zwischen den Optionen, die den Sieg schlagen: {numbers}."


def verdict_sure(a: Analysis) -> tuple:
    """Kommt T auch bei Niederlage sicher weiter? (Eigenschaft der Lage, unabhängig von c.)"""
    possible = a.ev.possible()
    sure = a.ev.sure[2][possible]
    if sure.all():
        return "info", "T kommt auch bei einer Niederlage gegen U **in jedem möglichen Ergebnis von V–W sicher weiter** (auch wenn das Los an der Grenze gegen T entscheidet). Nur in solchen Lagen ist das Weiterkommen auch nach einer Niederlage gesichert (bei aussichtslosem T kostet Verlieren ebenfalls nichts, es nützt aber auch nichts)."
    return "info", (f"T kommt bei einer Niederlage gegen U nur in {int(sure.sum())} von {int(possible.sum())} möglichen Ergebnissen von V–W **sicher** weiter; das Weiterkommen steht beim Verlieren also auf dem Spiel "
                    f"(P(T kommt weiter) beim Verlieren: {pct(float(a.qualify[2]))}, beim Siegen: {pct(float(a.qualify[0]))}).")


def verdict_informed(a: Analysis) -> tuple:
    """Verdikt für den Fall, dass T das Ergebnis von V–W kennt (Gijón-Konstellation)."""
    names = [C.OPTION_LABELS[o] for o in a.best_known]
    per_v = ", ".join(f"{C.V_LABELS[k]}: {names[k]}" for k in range(3))
    loss_better = [k for k in range(3) if a.ev.value[2, k] - a.ev.value[0, k] >= GAIN]
    text = (f"Beste Option je Ergebnis von V–W: {per_v}. Im Erwartungswert steigt P(T gewinnt die Endrunde) von {pct(float(a.value.max()))} (ohne Kenntnis) auf {pct(a.value_known)} (mit Kenntnis): "
            f"Wert des Wissens um V–W {pp(a.voi)}.")
    if loss_better:
        labels = ", ".join(C.V_LABELS[k] for k in loss_better)
        return "warning", f"**Mit Kenntnis lohnt Verlieren bei: {labels}** (Gewinn gegenüber dem Siegen mindestens {de(C.GAIN_PP, 0)} Prozentpunkt). " + text
    return "info", "Mit Kenntnis von V–W lohnt Verlieren bei keinem der drei Ergebnisse (Gewinn gegenüber dem Siegen unter einem Prozentpunkt). " + text


def verdict_sweep_c(rows: list) -> tuple:
    """Verdikt für den Sweep über die Mitnahme in der Lage der Seitenleiste (ohne Kenntnis von V–W)."""
    worth = [r["c"] for r in rows if r["gain_l"] >= GAIN]
    first, last = rows[0], rows[-1]
    text = (f"Änderung durch Verlieren gegenüber Siegen: {pp(first['gain_l'])} bei c = {de(first['c'], 2)}, {pp(last['gain_l'])} bei c = {de(last['c'], 2)}. "
            f"Verlieren lohnt (mindestens {de(C.GAIN_PP, 0)} Prozentpunkt) bei {len(worth)} von {len(rows)} Mitnahme-Werten")
    if not worth:
        return "success", text + ": bei keinem."
    return "warning", text + ": " + ", ".join(de(c, 2) for c in worth) + "."


def pct_nz(p: float, digits: int = 2) -> str:
    """Wie `pct`, aber eine Zahl über null wird nie als „0,00 %“ gezeigt: Stellen werden ergänzt, bis eine von null verschiedene Ziffer erscheint (höchstens 5 Stellen)."""
    for d in range(digits, 6):
        if p == 0.0 or float(f"{100.0 * p:.{d}f}") != 0.0:
            return pct(p, d)
    return pct(p, 5)


def nde(n: int) -> str:
    """Ganze Zahl mit Punkt als Tausendertrenner (20.000)."""
    return f"{n:,}".replace(",", ".")


def first_zero_c(rows: list):
    """Kleinster Mitnahme-Wert des Rasters, ab dem „Verlieren lohnt“ in keiner Lage (bzw. keinem Paar) vorkommt, und zwar für ihn und alle größeren Werte; sonst None."""
    zero = None
    for r in reversed(rows):
        if r["better_l"] > 0.0:
            break
        zero = r["c"]
    return zero


def verdict_grid(rows: list, informed: bool) -> tuple:
    """Verdikt für das Raster über viele Lagen: Anteil „Verlieren lohnt“ ohne Mitnahme, mit der kleinsten Mitnahme des Rasters und ab wann nie.
    Mit Kenntnis von V–W zählen Paare aus Lage und Ergebnis von V–W (gewichtet mit der Wahrscheinlichkeit des Ergebnisses)."""
    first = rows[0]
    small = next(r for r in rows if r["c"] > 0)
    if informed:
        all_text, sure_text = "aller Paare aus Lage und Ergebnis von V–W (gewichtet)", "den Paaren mit sicherem Weiterkommen"
        none, one = f"keinem der {nde(first['pairs'])} möglichen Paare", f"einem der {nde(first['pairs'])} möglichen Paare"
    else:
        all_text, sure_text = "aller Lagen", "den Lagen mit sicherem Weiterkommen"
        none, one = f"keiner der {nde(first['n'])} Lagen", f"einer der {nde(first['n'])} Lagen"
    text = (f"Ohne Mitnahme (c = 0) lohnt Verlieren in {pct_nz(first['better_l'], 2)} {all_text}, unter {sure_text} in {pct_nz(first['sure_better_share'], 1)}. "
            f"Bei c = {de(small['c'], 1)} sind es {pct_nz(small['better_l'], 2)} {all_text}")
    zero = first_zero_c(rows)
    if zero is None:
        return "info", text + f"; bei der größten Mitnahme c = {de(rows[-1]['c'], 1)} noch {pct_nz(rows[-1]['better_l'], 2)}."
    if zero <= small["c"]:
        return "info", text + f"; für alle Mitnahme-Werte c > 0 des Rasters kommt es in {none} vor."
    return "info", text + f"; ab c = {de(zero, 1)} kommt es bei keinem Mitnahme-Wert des Rasters in {one} vor."


def verdict_probe(exact: float, mc: float, se: float, n: int) -> tuple:
    """Vergleich der gewürfelten Turniere mit der exakten Wahrscheinlichkeit, gemessen in Standardfehlern."""
    dev = abs(mc - exact) / se if se > 0 else (0.0 if mc == exact else float("inf"))
    base = f"{n} gewürfelte Turniere: P(T gewinnt) = {pct(mc, 2)} (Standardfehler {pct(se, 2)}) gegen exakt {pct(exact, 2)}, Abstand {de(dev, 1)} Standardfehler."
    if dev <= 3.0:
        return "success", base + " Die Probe stimmt mit der exakten Rechnung überein."
    return "warning", base + " Die Probe weicht um mehr als drei Standardfehler ab."
