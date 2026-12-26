# Wann lohnt Verlieren? Mitgenommene Punkte im zweistufigen Turnier – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-mitnahme-punkte-demo.streamlit.app/)**

Wurzel des **Anreiz-Astes** der Linie **„Wettbewerbsverzerrung erklärt“** (Konzepte-Reihe, Bereich Wertung und Wahl): Andere Stücke der Linie fragen, ob die **Anordnung** eines Wettbewerbs (Reihenfolge, Ort) das Ergebnis verschiebt; dieses fragt, wann eine Mannschaft einen **Anreiz** hat,
selbst zu verzerren. Eine Mannschaft, die schon (fast) sicher weiter ist, überlegt, ob sie ihr letztes Gruppenspiel lieber verliert, weil die Endrunde dadurch leichter wird. Das Vehikel ist ein **synthetisches zweistufiges Turnier**: eine Gruppe aus vier Mannschaften, danach eine Endrunde
(keine realen Vereine, keine Felddaten). Die Rechnung ist **exakt** (Aufzählung aller Ergebnisse, keine Simulation); gewürfelt werden nur die Lagen, in denen die Frage gestellt wird, und die Probe.

## Kernfrage

Wann ist es für eine bereits sichere Mannschaft besser, ein Spiel zu verlieren als es zu gewinnen, und was ändert die **Mitnahme von Punkten** in die zweite Stufe? In diesem Modell (Elo-Streuung 100, Schwelle ein Prozentpunkt) ist das Ergebnis ein **Anreiz, der selten ist und mit der Mitnahme des direkten Spiels fast ganz verschwindet**:
ohne Mitnahme lohnt Verlieren in 2,09 % der gewürfelten Lagen, ab einer Mitnahme von 0,4 in keiner der 20.000 gewürfelten Lagen (bei Streuung 150 bei einer Mitnahme von 0,4 bis 0,6 noch in 0,0625 %, 5 von 8.000); wer das Ergebnis des Parallelspiels kennt, behält den Anreiz in einzelnen Paaren (2 von 59.675) auch bei voller Mitnahme.

## Ergebnis in Kürze

Alle Zahlen gelten für **Elo-Stärken Normal(0, 100)**, Remisanteil höchstens 25 %, eine Gruppe aus vier Mannschaften und eine Endrunde mit zwei Mannschaften einer anderen Gruppe, soweit nicht anders genannt. Sie stammen aus dem vorgerechneten Raster `data/lagen.npz`:
**20.000 gewürfelte Lagen** (fünf feste Zufalls-Seeds zu je 4.000 Lagen, für alle Mitnahme-Werte dieselben Lagen). „Verlieren lohnt“ heißt: P(T gewinnt die Endrunde) ist beim Verlieren um mindestens einen Prozentpunkt höher als beim Siegen; T kennt V–W nicht (Mittel über dessen drei Ergebnisse).

- **Sichere Lagen:** T kommt auch bei einer Niederlage gegen U in jedem möglichen Ergebnis von V–W sicher weiter (auch wenn das Los an der Grenze gegen T entscheidet) in **11,8 % der Lagen (2.358 von 20.000)**. Nur dort ist das Weiterkommen auch nach einer Niederlage gesichert (bei aussichtslosem T kostet Verlieren ebenfalls nichts, es nützt aber auch nichts).
- **Ohne Mitnahme (c = 0)** lohnt Verlieren in **2,09 % aller Lagen (418 von 20.000; Standardfehler 0,10 Prozentpunkte; zwischen den fünf Zufalls-Seeds 1,73 bis 2,48 %)**, unter den sicheren Lagen in **15,1 % (355 von 2.358)**; die übrigen 63 Lagen sind nicht sicher. Ein Remis lohnt in 2,865 % aller Lagen (573).
  Im Mittel über die sicheren Lagen ändert Verlieren P(T gewinnt) um +0,02 Prozentpunkte, der größte Gewinn einer Lage ist +22,86 Prozentpunkte.
- **Mit Mitnahme fällt der Anteil stark:** bei c = 0,2 lohnt Verlieren in 0,16 % aller Lagen (32 von 20.000; unter den sicheren Lagen 1,31 %, 31 von 2.358), der größte Gewinn ist +12,56 Prozentpunkte; **ab c = 0,4 in keiner der 20.000 Lagen** (c = 0,4, 0,5, 0,6, 0,8 und 1,0 je 0 Lagen mit mindestens einem Prozentpunkt;
  Obergrenze für den Anteil bei 95 % Sicherheit nach der Dreierregel 0,015 %, nur für diese Verteilung von Lagen). Der größte Gewinn einer einzelnen Lage ist bei c = 0,4, 0,5 und 0,6 +0,44 Prozentpunkte (eine Lage); bei c = 0,8 und 1,0 gibt es keine Lage mit positiver Änderung.
  Die mittlere Änderung in den sicheren Lagen: −6,25 (c = 0,2), −12,11 (0,4), −12,48 (0,5), −12,86 (0,6), −18,20 (0,8), −23,40 Prozentpunkte (1,0).
- **Ein Remis lohnt auch mit Mitnahme in wenigen Lagen:** 0,865 % (c = 0,2; 173 Lagen), 0,535 % (0,4; 107), 0,415 % (0,5; 83), 0,330 % (0,6; 66), 0,305 % (0,8; 61), 0,270 % (1,0; 54).
- **Die Wahrscheinlichkeiten hängen von c nur stufenweise ab.** Sie ändern sich nur an den Sprungstellen 1/3, 1/2, 2/3 und 1 (Beweis im 📐-Expander); auf jeder der vier Stufen (0, 1/3), (1/3, 1/2), (1/2, 2/3), (2/3, 1) sind sie in 50 geprüften Lagen gleich (Band 10⁻¹²). Die Reglerwerte 0,05 bis 0,3,
  0,35 bis 0,45, 0,55 bis 0,65 und 0,7 bis 0,95 geben also je dasselbe Ergebnis; c = 0,5 und c = 1 liegen auf Sprungstellen und haben eigene Werte.
- **T kennt V–W (Gijón-Konstellation):** Jedes Paar aus Lage und Ergebnis von V–W zählt mit der Wahrscheinlichkeit des Ergebnisses (59.675 mögliche Paare; 325 von 60.000 sind unmöglich, siehe „Befunde und Korrekturen“). Verlieren lohnt dann in
  2,40 % (c = 0), 0,35 % (0,2), 0,03 % (0,4), 0,04 % (0,5), 0,05 % (0,6), 0,003 % (0,8), 0,001 % (1,0) der gewichteten Paare (1.479, 216, 21, 26, 38, 4 bzw. 2 Paare); selbst bei c = 1,0 gibt es 2 Paare, der größte Gewinn unter den sicheren Paaren ist dort +6,06 Prozentpunkte.
  Der **Wert des Wissens** um V–W (Erwartung der besten Option je Ergebnis minus die beste Option ohne Kenntnis) ist im Mittel 0,02 Prozentpunkte bei c = 0 und 0,01 bei c ≥ 0,2; in 0,67 % der Lagen bringt das Wissen bei c = 0 mindestens einen Prozentpunkt, bei c = 0,8 in 0,22 %.
- **Streuung der Stärken (Experiment 3):** mit Normal(0, 50) sind 10,0 % der Lagen sicher, Verlieren lohnt bei c = 0 in 1,25 % (100 von 8.000 Lagen) und für c ≥ 0,2 in keiner; mit Normal(0, 150) sind es 13,0 % sichere Lagen, 2,025 % (162) bei c = 0, 0,425 % (34) bei c = 0,2, 0,0625 % (5) bei c = 0,4, 0,5 und 0,6 und 0 bei c ≥ 0,8
  (je 8.000 Lagen, ein Zufalls-Seed).
- **Beispiel (Lage mit dem Zufalls-Seed 1462, Voreinstellung):** nach zwei Spieltagen haben T 6, U 2, V und W je 1 Punkt; V ist mit 232 Elo die stärkste Mannschaft. Bei c = 0 gewinnt T die Endrunde beim Siegen mit **27,99 %, Remis 30,47 %, Verlieren 45,98 %**. Beim Siegen wird V mit 69,1 % der Begleiter von T
  (P(T gewinnt | Begleiter V) 21,8 %), beim Verlieren ist U mit 100 % der Begleiter (P(T gewinnt | Begleiter U) 46,0 %): bei c = 0 hängt P(T gewinnt | Begleiter) nicht von der Option ab (`test_eigenschaften_mitnahme_punkte.py::test_at_c_zero_the_final_does_not_depend_on_the_option`), die Differenz kommt in dieser Lage also vollständig aus der Wahl des Begleiters. Verlieren minus Siegen: **+18,0** (c = 0), **+4,1** (c = 0,2), **−7,9** (c = 0,5), **−32,4 Prozentpunkte** (c = 1).
- **Probe:** 20.000 gewürfelte Turniere je Option (Lage 1462, c = 0, Zufalls-Seed 1462) ergeben 28,0 %, 30,7 % und 46,1 % (Standardfehler 0,32, 0,33 und 0,35 Prozentpunkte) gegen exakt 27,99 %, 30,47 % und 45,98 %: Abstand höchstens 0,6 Standardfehler; mit den Zufalls-Seeds 1 bis 5 liegen alle 15 Proben innerhalb von höchstens 2,3 Standardfehlern.

## Modell

- **Stufe 1:** Gruppe T, U, V, W, einfache Runde, 3/1/0 Punkte. Spieltag 1: T–V und U–W; Spieltag 2: T–W und U–V; **Spieltag 3 gleichzeitig: T–U und V–W**. Die ersten zwei kommen in die Endrunde, bei Punktgleichheit an der Grenze entscheidet das **Los** (gleiche Anteile aller Gleichauf liegenden Teilmengen).
- **Stärke und Partie:** Elo-Stärken aller sechs Mannschaften ~ Normal(0, 100) (Annahme). Elo-Erwartung e = 1 / (1 + 10^((r_b − r_a) / 400)); Remis mit Wahrscheinlichkeit min(0,25; 2 · min(e, 1 − e)), Sieg e − Remis/2, Niederlage 1 − e − Remis/2 (Annahme, keine Anpassung an Daten). Das Remis ist 25 %, solange der Elo-Abstand höchstens 338,0 beträgt, darüber 2 · min(e, 1 − e); bei gleich starken Mannschaften sind Sieg und Niederlage je 37,5 %.
- **Endrunde:** T, der **Begleiter** X aus der Gruppe (U, V oder W) und zwei Mannschaften Y, Z einer anderen Gruppe spielen eine einfache Runde (sechs Spiele, 3⁶ = 729 Ergebnisse). Startpunkte = c mal die Punkte aus dem Stufe-1-Spiel gegen die andere Mannschaft derselben Gruppe (T und X: ihr Spiel; Y und Z: ihr Spiel; nur dieses eine Spiel
  wird mitgenommen). Die meisten Punkte gewinnen; bei Gleichstand an der Spitze gleiche Anteile (Los).
- **Lage:** sechs Stärken und die fünf Ergebnisse der ersten beiden Spieltage (T–V, U–W, T–W, U–V, Y–Z). Die Lage der Seitenleiste kommt aus dem Zufalls-Seed; das Raster aus festen Seeds.
- **Frage und Option:** T wählt im Spiel T–U Siegen, Remis oder Verlieren (3, 1, 0 Punkte); T kennt V–W nicht (Erwartung über dessen drei Ergebnisse) oder mit dem Schalter doch (dann zählt der Fall je Ergebnis). Gemessen wird **P(T gewinnt die Endrunde)**; U spielt kein eigenes Ziel, es gibt keine Absprache.
- **„Sicher weiter“:** T ist bei einer Niederlage in jedem möglichen Ergebnis von V–W unter den ersten zwei, in jeder Losreihenfolge (höchstens eine andere Mannschaft hat mindestens so viele Punkte). Ein Ergebnis von V–W mit Wahrscheinlichkeit höchstens 10⁻¹² zählt nicht.
- Alle Formeln stehen im 📐-Expander der App.

## Methodik

- **Exakte Rechnung je Lage:** für jede Option von T und jedes der drei Ergebnisse von V–W die Verteilung der zwei Weitergekommenen (Los exakt), für jeden möglichen Begleiter und jede Option die Endrunde durch Aufzählung der 729 Ergebnisse (die Gewichte hängen nur von den Stärken ab und werden je Begleiter einmal gerechnet).
  Die Ergebnisse ohne Kenntnis von V–W sind die Mittel über dessen drei Ergebnisse.
- **Raster über viele Lagen:** `tools/build_grid.py` würfelt die Lagen mit dem Zufallsgenerator der Demo und legt je Lage und Mitnahme-Wert aus `GRID_C` (0, 0,2, 0,4, 0,5, 0,6, 0,8, 1,0: eine Stufe je Wert plus die Sprungstellen 1/2 und 1) die neun Wahrscheinlichkeiten ab (float32, `data/lagen.npz`, 2,8 MB). Alle Anteile der README werden daraus gezählt; `tests/test_grid.py`
  rechnet Stichproben jedes Blocks neu und prüft die Zählung gegen eine Schleife.
- **Experiment 1:** dieselbe Lage der Seitenleiste bei 21 Mitnahme-Werten (0 bis 1 in Schritten von 0,05), exakt und live.
- **Probe:** gewürfelte Turniere ab dem letzten Spieltag (Ergebnis von V–W, Los der Qualifikation, sechs Spiele der Endrunde, Los an der Spitze) mit SplitMix64 (`mit_rng.py`, wortgleiche Kopie der geprüften Vorlage der Website, plattformfest); Partien werden durch Inversion der Ergebnisverteilung gewürfelt.

## Befunde (gemessen, keine Behauptungen)

Zahlen aus der exakten Rechnung bzw. dem Raster (Zählungen), nicht aus Einzelläufen; Zählung heißt hier die Zahl der Lagen unter den 20.000.

| Frage | Befund | Test |
|---|---|---|
| Wie viele Lagen sind sicher? | 11,8 % (2.358 von 20.000), unabhängig von c | `test_claims.py::test_sure_lagen` |
| Verlieren lohnt ohne Mitnahme | 2,09 % aller Lagen (418), 15,1 % der sicheren Lagen (355 von 2.358), 63 Lagen unsicher; Remis 2,865 % (573); größter Gewinn +22,86 Prozentpunkte | `test_claims.py::test_without_mitnahme` |
| Kleine Mitnahme (c = 0,2) | 0,16 % (32), 1,31 % der sicheren Lagen; größter Gewinn +12,56 | `test_claims.py::test_small_mitnahme` |
| Ab c = 0,4 | 0 von 20.000 Lagen bei c = 0,4, 0,5, 0,6, 0,8, 1,0; größter Gewinn +0,44 (eine Lage, c = 0,4 bis 0,6), keine positive Änderung bei c = 0,8 und 1,0 | `test_claims.py::test_larger_mitnahme_never_pays_in_these_lagen` |
| Mittlere Änderung in sicheren Lagen | −6,25 / −12,11 / −12,48 / −12,86 / −18,20 / −23,40 Prozentpunkte (c = 0,2 bis 1,0) | `test_claims.py::test_mean_change_in_sure_lagen` |
| Remis mit Mitnahme | 173 / 107 / 83 / 66 / 61 / 54 Lagen (0,865 bis 0,270 %) | `test_claims.py::test_draw_pays_with_mitnahme_too` |
| Kenntnis von V–W | 2,40 % bis 0,001 % der gewichteten Paare; 2 Paare bei c = 1,0 mit bis zu +6,06 Prozentpunkten | `test_claims.py::test_with_knowledge_of_the_parallel_game` |
| Wert des Wissens | 0,02 Prozentpunkte (c = 0), 0,01 (c ≥ 0,2) im Mittel | `test_claims.py::test_value_of_knowing` |
| Streuung der Stärken | σ = 50: 1,25 % bei c = 0, sonst 0; σ = 150: 2,025 %, 0,425 %, 0,0625 %, 0 | `test_claims.py::test_sigma_table` |
| Beispiel-Lage 1462 | 27,99 / 30,47 / 45,98 %; +18,0 / +4,1 / −7,9 / −32,4 Prozentpunkte bei c = 0 / 0,2 / 0,5 / 1 | `test_claims.py::test_the_example_lage` |
| Stufen von c | auf jeder der vier Stufen gleiche Werte in 50 Lagen, jeder Übergang zwischen benachbarten Rasterwerten von c ändert sich in mindestens einer von 300 Lagen | `test_eigenschaften_mitnahme_punkte.py::test_values_are_constant_on_each_step_of_c`, `::test_every_jump_point_and_step_differs_from_its_neighbour_on_some_lage` |
| Probe | 28,0 / 30,7 / 46,1 % gegen exakt 27,99 / 30,47 / 45,98 %; höchstens 0,6 bzw. 2,3 Standardfehler | `test_claims.py::test_probe_agrees_with_the_exact_value` |
| Unmögliche Ergebnisse von V–W | 325 von 60.000 Paaren (0,54 %), ab 338,0 Elo Abstand | `test_claims.py::test_impossible_results`, `test_algorithm.py::test_the_underdog_never_wins_beyond_338_0_elo_and_the_unknown_sure_flag_ignores_impossible_results` |

Zusätzlich, **Messung dieser README, nicht im Test:** ein Scratch-Lauf verglich den Kern mit dem Orakel (Aufzählung mit Losreihenfolgen, siehe „Verifikation“) auf 250 gewürfelten Lagen mit Stärkestreuungen 50, 100, 150 und 300 und je fünf Mitnahme-Werten (0, 0,2, 0,35, 0,5, 1,0): 1.250 Vergleiche aller neun Fälle,
größter Abstand 1,1 · 10⁻¹⁵.

## Befunde und Korrekturen gegenüber dem Plan

- **Die Vormessung hat den Anteil bei Mitnahme überschätzt.** Der Plan (Vormessung M11, Simulation mit 2.000 Läufen je Bewertung und gewürfeltem Los der Qualifikation, 6.000 Lagen) meldete „Verlieren lohnt“ in 3,1 % aller Lagen bei c = 0 und 0,3 % bei c = 0,5 und 1,0, mit sicherem Weiterkommen in 17,8 % der Lagen und mit dem Schluss, der Anreiz verschwinde nicht.
  Die exakte Rechnung gibt **2,09 % bei c = 0 und 0 von 20.000 Lagen ab c = 0,4**, sichere Lagen 11,8 %. Ursache (Messung dieser README, nicht im Test): Die Vormessung würfelte das Los der Qualifikation je Auswertung neu, also verschieden für Siegen und Verlieren; in Lagen mit Gleichstand an der Grenze entschied dann Losglück über „Verlieren lohnt“ und „sicher“.
  Das Vormessungsskript mit einem Los, das je Lage einmal gezogen und für alle Optionen gleich verwendet wird, ergibt bei 1.500 Lagen 2,3 % (c = 0) und 0,0 % (c = 0,5 und 1,0); mit dem Original-Skript und denselben 1.500 Lagen 3,1 % / 0,3 % / 0,3 %. Der Schluss „verschwindet nicht“ gilt nur mit Kenntnis von V–W (siehe oben), nicht ohne.
- **Neu gegenüber dem Plan: die Stufenstruktur in c.** Die Wahrscheinlichkeiten ändern sich nur an den Sprungstellen 1/3, 1/2, 2/3 und 1; dazwischen ist c wirkungslos. Für 0 < c < 1/3 entscheiden die mitgenommenen Punkte nur zwischen Mannschaften, die in den sechs Spielen der Endrunde gleich viele Punkte geholt haben (statt des Loses); erst ab c > 1/3 kann ein Unterschied von drei mitgenommenen Punkten einen Punkt aus den Spielen überwiegen. Der Plan führte c wie einen stetigen Regler.
  Die Werte 0,5 und 1,0 liegen auf Sprungstellen. In dieser Messung ist c = 0,5 nicht besonders gegenüber 0,4 und 0,6: der Anteil ist bei allen dreien 0 von 20.000, die mittlere Änderung in sicheren Lagen −12,11, −12,48 und −12,86 Prozentpunkte. Für oder gegen eine halbe Mitnahme in echten Turnieren sagt das nichts.
- **Neu: Remis-Formel mit Folge.** Aus „Erwartung e, Remis höchstens 25 % und höchstens 2 · min(e, 1 − e)“ folgt: bei einem Elo-Abstand über 400 · log₁₀(7) = 338,0 Elo hat der Schwächere keinen Sieg (Wahrscheinlichkeit genau 0). In 325 der 60.000 (Lage, Ergebnis von V–W)-Paare ist das Ergebnis von V–W deshalb unmöglich (0,54 %, in 1,6 % der Lagen
  mindestens eines). Solche Ergebnisse zählen weder für „sicher“ noch für die gewichteten Paare.
- **Neu: Gijón-Schalter und Wert des Wissens** (im Plan nur als Schalter genannt): mit Kenntnis von V–W bleibt der Anreiz in einzelnen Paaren auch bei c = 1 (2 von 59.675), der Wert des Wissens ist im Mittel klein (0,02 Prozentpunkte bei c = 0).
- **Fehler im Bau gefunden und behoben:** (1) Der erste Aufbau des Rasters zählte ein unmögliches Ergebnis von V–W als „nicht sicher“; aufgefallen am Test, dass die Wahrscheinlichkeiten positiv sind; seither zählen nur mögliche Ergebnisse (2.355 statt 2.358 sichere Lagen, `test_grid.py::test_impossible_parallel_results_exist_and_do_not_count`).
  (2) Das Raster war zuerst in 16 Bit gespeichert; Gewinne von 10⁻⁶ Abstand zur Schwelle verschoben eine Zählung (31 statt 32 Lagen bei c = 0,2). Seither float32, und ein Test hält fest, dass kein Gewinn näher als 5 · 10⁻⁷ an der Schwelle liegt (`test_grid.py::test_no_gain_lies_within_the_float32_error_of_the_threshold`).

## Abgrenzung

- [`group-knockout-demo`](https://sebastianhanisch-group-knockout-demo.streamlit.app/) (Turnierplanung) rechnet die „Schande von Gijón“: wie oft der letzte Spieltag einer Vierergruppe einen Informationsvorteil durch das Parallelergebnis oder eine Absprache zweier Mannschaften möglich macht (theoretisch und simuliert), und wie gut eine Vierergruppe das stärkste Team filtert. Hier ist es der **Anreiz einer einzelnen Mannschaft**, bei sicherem Weiterkommen zu verlieren,
  gemessen an der Chance auf den Titel der Endrunde, und die Wirkung mitgenommener Punkte; die Absprache zweier Mannschaften (Kollusion) bleibt dort. `group-knockout-demo` setzt das Remis bei jedem Stärkeabstand auf 25 % (`gko_group.py`), diese Demo auf höchstens 25 % (ab 338,0 Elo Abstand weniger); diese Demo übernimmt keinen Code von dort.
- Andere Stücke der Linie „Wettbewerbsverzerrung erklärt“ behandeln, was hier als Annahme steht (Zustand und Form, Rauschen gegen Verzerrung, absichtliches Verlieren im Schweizer System, die Draft-Lotterie): sie stehen in der Tabelle „Wer setzt an“ der App.

## Ehrliche Grenzen

- **Eine Gruppe, eine Endrunde mit zwei zufälligen Mannschaften:** Y und Z sind aus der Verteilung aller Stärken gezogen, nicht die Besten ihrer Gruppe; sind sie stärker, ändert sich die Endrunde. Wie viele Gruppen und Mannschaften es gibt, ist nicht variiert.
- **Nur das Spiel gegen die andere Mannschaft derselben Gruppe wird mitgenommen**, mit dem Anteil c. Andere Mitnahmeregeln (halbe Tabelle, Bonuspunkte, Rangpunkte) sind nicht gerechnet; die Ergebnisse sagen nichts darüber, ob ein bestimmter Wert von c in einem echten Turnier gut oder schlecht ist.
- **Annahmen zu den Stärken:** Normal(0, 100) für alle sechs Mannschaften, Remis höchstens 25 %. Die Streuung ist in Experiment 3 variiert (50, 100, 150), der Remisanteil nicht; die Remis-Formel macht Siege des Schwächeren ab 338,0 Elo unmöglich.
- **Kein Zustand, keine Absprache, keine Kosten:** keine Form nach Sieg oder Niederlage, keine Absprache von T und U, keine Prämien, kein Ruf, keine Strafen für absichtliches Verlieren. Gemessen wird der **Gewinn** (die Chance auf den Titel der Endrunde), nicht, was Verlieren kostet.
- **Stichproben seltener Lagen:** die Anteile in den Experimenten 2 und 3 sind Stichproben gewürfelter Lagen; Anteile unter einem Zehntelprozent (zum Beispiel 0,0625 % bei σ = 150: 5 von 8.000) sind mit diesen Stichproben nur grob getroffen. „In keiner der 20.000 Lagen“ ist eine Zählung dieser Stichprobe, kein Beweis.
- **Zustand der Gruppe vor dem letzten Spieltag ist gewürfelt, nicht gewählt:** die Lagen kommen aus der Verteilung, sie sind kein Wettbewerb mit Geschichte.
- **Keine Aussage zur Anreizverträglichkeit einer Regel:** die Demo sagt nichts darüber, ob eine bestimmte Mitnahme (etwa die Hälfte) besonders anreizverträglich ist; sie rechnet ein Modell mit den Werten 0 bis 1 und misst die Chance auf den Titel, nicht den Vorteil in Punkten oder Tordifferenz der nächsten Runde, den Csató (2022, siehe „Literatur“) betrachtet.
- **Nicht im Browser mit echten Klicks geprüft**, nur mit Streamlits AppTest; die Tests laufen in der CI unter Linux.

## Bewusst nicht umgesetzt

- **Andere Mitnahmeregeln und größere Turniere:** mehrere Gruppen, mehr als vier Mannschaften je Gruppe, Mitnahme der ganzen Tabelle, nur Bonuspunkte.
- **Optimale Strategie beider Mannschaften (Spiel zwischen T und U)** und Absprache: T wählt, U nicht; ein Gleichgewicht ist nicht gerechnet.
- **Kosten des Verlierens** (Prämien, Ruf, Strafen) und Zustand (Form).
- **Mehr als einen Remisanteil:** die Remis-Formel ist fest.
- **PDF-Export.**

## Literatur

- Csató, L. (2022): How to design a multistage tournament when some results are carried over? *OR Spectrum*, [doi:10.1007/s00291-022-00671-2](https://doi.org/10.1007/s00291-022-00671-2) (frei lesbar, Open Access). Werden in einer Gruppenphase mit Mitnahme die Ergebnisse gegen mit weiterkommende Mannschaften übernommen und die übrigen gestrichen, kann eine Mannschaft durch ein schwächeres Spiel echt besser dastehen (mehr Punkte oder bei gleichen Punkten die bessere Tordifferenz in der nächsten Runde; Proposition 1). Anreizverträglich ist es, alle Vorrundenergebnisse oder keine zu übernehmen (Proposition 2); vorgeschlagen wird die Hälfte der Punkte aus allen Vorrundenspielen. Die Demo misst etwas anderes (die Chance auf den Titel der Endrunde) und nimmt nur das direkte Spiel mit.

## Verifikation

- **Kern:** Elo-Erwartung und Ergebniswahrscheinlichkeiten, Tabelle, Qualifikation mit Los und die „sicher“-Regel, die Endrunde und der Zusammenbau gegen Handrechnung auf Mini-Lagen (alles gleich stark und alle Spiele Remis; ein überlegenes T; zwei starke Mannschaften in der Endrunde mit 0,5 und 0,8125); Randfälle (aussichtsloses T, c an beiden Enden, extreme Stärken ohne Überlauf, Gleichstand mit Toleranz).
- **Orakel** (`tests/test_oracle_mitnahme_punkte.py`): ein unabhängiger zweiter Rechenweg: das Los wörtlich als alle 24 Losreihenfolgen, Punkte als ganze Zahlen (mal 20), die Endrunde als Schleife über alle 729 Ergebnisse mit eigener Schreibweise der Elo-Erwartung, „sicher“ als „in jeder Losreihenfolge unter den ersten zwei“. Verglichen werden Qualifikation, Begleiter, P(T gewinnt) und Sicherheit der neun Fälle
  auf gewürfelten Lagen, Randlagen und allen Punktetupeln. Beim Bau: 250 Lagen im Scratch-Lauf (siehe oben).
- **Eigenschaften** (`tests/test_eigenschaften_mitnahme_punkte.py`): Stufen von c, bei c = 0 hängt die Endrunde nicht von der Option ab, Umbenennen von V und W (spiegelt das Parallelergebnis), Umbenennen von Y und Z, gemeinsame Verschiebung aller Stärken, stärkeres T gewinnt öfter, Summen der Wahrscheinlichkeiten, „sicher“ gleich „in jeder Losreihenfolge“, gleicher Zufalls-Seed gleiche Lage.
- **Raster** (`tests/test_grid.py`): Form der Datei, Neurechnung der ersten Lagen jedes Blocks aus dem Zufalls-Seed, Zählung gegen eine Schleife (ohne und mit Kenntnis), Wert des Wissens gegen die Definition, Abstand der Gewinne von der Schwelle, unmögliche Ergebnisse.
- **Zahlen und Verdikte:** `tests/test_claims.py` (alle Zahlen dieser README, die der Test nennt), `tests/test_verdicts.py` (Schwellen und Zahlen der Verdikte), `tests/test_presets.py` (Lage und Eigenschaft jedes Presets), `tests/test_layout.py`, `tests/test_app.py` (jedes Preset, jeder Regler und Schalter an beiden Grenzen, Probe-Knopf), Footer und Laufzeit-Importe.

## Tests

170 Tests, rund 51 Sekunden (`-n 8`). Ein serieller Lauf von 165 Tests (vor dem Hinzufügen der fünf Abbildungstests) brauchte 107 Sekunden.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App: Lage Schritt für Schritt, exaktes Ergebnis, Kernfrage, drei Experimente, Probe |
| `mit_algorithm.py` | Kern: Elo-Erwartung, Qualifikation mit Los, Endrunde (729 Ergebnisse), Zusammenbau je Option und Parallelergebnis |
| `mit_scenario.py` | gewürfelte Lagen und gewürfelte Turniere (Probe), SplitMix64 |
| `mit_grid.py` | Raster über viele Lagen: Neurechnung, Laden, Kennzahlen (ohne und mit Kenntnis), Wert des Wissens |
| `mit_rng.py` | SplitMix64, wörtliche Kopie der Vorlage der Website |
| `mit_evaluation.py` | Einstellungen, Beispiel-Tabellen, Sweep, Verdikte |
| `mit_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `mit_presets.py`, `mit_constants.py` | Permalink, Presets, Reglergrenzen und Annahmen |
| `mit_layout.py` | fester Kopf |
| `data/lagen.npz` | vorgerechnetes Raster (20.000 Lagen und zwei Streuungen zu je 8.000) |
| `tools/build_grid.py` | rechnet das Raster neu |
| `tests/` | Einheiten-, Orakel-, Eigenschafts-, Raster-, Claims-, Verdikt-, Layout- und App-Tests |
| `.github/workflows/tests.yml`, `.streamlit/config.toml`, `requirements*.txt` | CI, Streamlit-Einstellungen, Bibliotheken |

## Lokal ausführen

```bash
pip install -r requirements.txt
streamlit run app.py
```

Das Raster neu rechnen (rund vier Minuten): `python tools/build_grid.py`. Tests: `pip install -r requirements-dev.txt` und `python -m pytest tests -q` (CI: Python 3.12).

Gebaut mit Streamlit, Plotly, NumPy und pandas.

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Wettbewerbsverzerrung: Reihenfolge und Anreize](https://sebastianhanisch.net/konzepte-wettbewerbsverzerrung.html).
