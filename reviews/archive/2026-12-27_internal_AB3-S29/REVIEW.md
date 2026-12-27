# Review of AB3's school world `s29_magnetic_field`, half R1 «numbers» (S29: the magnetic field of magnets and currents)

**Status: awaiting processing.** Internal review by a subagent (Claude) that wrote none of the reviewed code; begun and delivered
2026-12-27. Rules: `../README.md`. Not processed, not archived by the reviewer; no `RESPONSE.md`. The other half, R2 «screens» (the
drawings, the browser, the phone, the wording of the Russian), is another reviewer's.

## Scope

Only the difference between the step's base and its snapshot: the new world `visualizations/s29_magnetic_field/` (below: `W/`) and the
registry entries. Against: the design `lfphys/sources/explore_AB3_2026-12-25_design.md`, Part B, and the step's own final report.
Reviewed as built: the private build of 2026-12-27 that the report names (1048 points and 2 recordings; the readings of every point
were read out of the packed files; of a needle's run its first, middle and last frames).

Environment: the project's Docker image for the mutants; numpy for my own programs, which import nothing of the project but
the reader of the packed files and, for F-1, the player's `computedFor`. The scripts named below and their outputs are kept outside the repository, in the reviewer's folder of the step.

## Summary

The physics holds. The needle's side and angles, the wire's, loop's and coil's fields, the cards' maps at every node, the magnets'
forces with their histories, the pieces, the balance's signs and grams, the coil over the magnet, the iron bar's gain and the
electromagnet all agree with my own programs. The faults are in what is said beside right numbers: two sentences of the lab's drawer
name the student's set-up but give another one's value, and the card without taps states a distance that lies inside the wire.

**Two errors, five should-fix, five nits.**

| # | severity | where | finding |
|---|---|---|---|
| F-1 | error | `W/lab.py` `lab_reference` (parts 2, 5) | «Computed for this bench» says «under this coil», «for this pair», but always gives the default set-up's value: 0.366 N/A also beside the coils of 250 and 1000 turns (0.182, 0.732) |
| F-2 | error | `W/b_card.py` `frame`, `measurables` | the card without taps: «up to this far from the wire» 0.663 mm at 5 A, 1.33 mm at 10 A, inside the wire, whose radius is 2 mm; there no filing turns at all |
| F-3 | should-fix | `W/README.md`, `README.ru.md`, «Field pictures» | "only above 1.14 mT: within 2.65 mm": 1.14 mT is reached at 3.50 mm; 2.65 mm belongs to 1.51 mT |
| F-4 | should-fix | `W/viz.py`, Oersted's caption at 22.5 s | «It rests at 45.4° to the east» stands for six seconds over a needle that swings between −0.1 and 81° |
| F-5 | should-fix | `W/b_core.py` `band`, `lo`/`hi` | «computed to within ±» is no error bound: my converged solution lies 2.1–2.4 bands away; at one current the band is 0.00006 N of 0.7; at contact «at least 200, at most 200 N» |
| F-6 | should-fix | `W/b_magnets.py` `BalanceBench`, `W/b_core.py` `CoilMagnetBench` | «Force» goes on after the magnet has jumped: 5.02 N beside a display of −37.0 g (56 readings) |
| F-7 | should-fix | `W/tests/test_s29_magnetic_field.py` | 26 of 94 wrong Python codes pass, among them wrong pictures, laws, a variant and the error of an instrument |
| F-8 | nit | `W/b_magnets.py` `NO_EARTH` | "out to 20 cm the bar's own field is the stronger one" is false for a quarter, for a ferrite half and for pairs with opposite poles |
| F-9 | nit | `W/lab.py`, `W/b_needle.py` | the return lead «under the needle» lies 55 mm below it: said nowhere, though the 58.3° hang on it |
| F-10 | nit | `W/b_magnets.py`, part 2 | a bar that only stands on the block, like poles facing: the readings of a fastened one; a real bar would tip |
| F-11 | nit | `W/viz.py` caption 12.6 s, READMEs; the final report | "about 164 N after 0.94 A, where LD's measured loop ends" is the fitted model's; LD's drawn loop gives 160 N. The report calls the wire of the card 1 m long; it is 40 cm |
| F-12 | nit | `W/tests/test_s29_magnetic_field.py` | two asserts that cannot fail |

## Findings

### F-1 (error): «Computed for this bench» names the student's set-up and gives the default one's value
**Where.** `W/lab.py` `lab_reference`, the laws `ampere`, `turn` (part 5) and `power` (part 2). The site computes a law's value once per
step, with the controls' defaults (`site/atlas.py` `reference`: the grid's lists go in, `_defaults` lets the default stand); the player
shows it whatever the controls are (`player/js/lab.js` `computedFor(step, manifest.references)`, the task sheet's `&computed=1` alike).
**Evidence** (`computed.mjs`: the player's own `computedFor` on the built manifests; the slopes from the built points).

| the student's set-up | what the drawer says | the slope of the built readings |
|---|---|---|
| 500 turns (default) | 0.366 N/A; «the N42 cylinder under this coil» | 0.366 |
| 250 turns | the same 0.366, «this coil» | **0.182** |
| 1000 turns (the variant «The coil of 1000 turns») | the same 0.366, «this coil» | **0.732** |
| 500 turns, the coil 10 mm higher | the same | **0.226** |
| the south pole up | the same, > 0 | **−0.366** |
| part 2, ferrite, N to S (the variant «Ferrite bars») | slope −1.61, «computed for this pair»; −1.1 between 5 and 6 mm | **−1.77** |
| part 2, AlNiCo, N to N for the first time | the same | **−1.36**; **−0.57** between 5 and 6 mm |

A student who has measured 0.732 N/A right reads that this coil should give half of it. The other laws name their own set-up ("at 3 cm",
"15 cm long") and are right. `test_lab_references` asks with single values (`{"set_material": "ferrite"}`), which the site never does.
**Fix.** Name the set-up in the label and the text («the coil of 500 turns, the cylinder's north pole up, the centres 60 mm apart; 250 and
1000 turns: 0.182 and 0.732 N/A»; «AlNiCo, N to S»), or give all three coils and all pairs. The value per ampere-turn is nearly the
same for the three coils (7.29–7.32·10⁻⁴) and can stay with its set-up named. A test that asks as the site asks, with whole lists, and looks for the
set-up's name.

### F-2 (error): the card without taps gives a distance inside the wire
**Where.** `W/b_card.py` `frame`: `meas["reach"] = r_(1e3 * C.reach(self.I, half), 3)`; label «… that is, up to this far from the wire»
(RU «… то есть до такого расстояния от провода»).
**Evidence.** `reach` uses the field of a line current and does not ask where the wire's surface is. A straight wire, 0 taps, half of the
full order at 1.51 mT: 0.663 mm at 5 A and 1.33 mm at ±10 A (6 of the 120 points). The wire is 4 mm thick. At its surface B is 0.50 and 1.00 mT,
below even the 1.14 mT at which a rod begins to turn: no filing turns anywhere on these cards. The built rods say so: 11.2–12.5 % of them lie within
10° of the field, 11.1 % would by chance. In all points the distance is counted from the wire's middle, while the label says «from the wire»: at
20 A without taps 2.65 mm is 0.65 mm from its surface.
**Fix.** No value where the distance is less than the wire's radius, with the note «nowhere: at the wire's surface B is only {b} mT»; the
label «… from the middle of the wire»; a test for 5 A without taps.

### F-3 (should-fix): the README joins two thresholds
**Where.** `W/README.md`, «Field pictures»: "Without a tap a filing turns only above 1.14 mT: within 2.65 mm of the wire's middle at 20 A"; the
same in `README.ru.md`.
**Evidence.** At 20 A B = 1.14 mT at 3.50 mm, 1.51 mT at 2.65 mm. 1.14 mT is where a single rod begins to turn (the drawer's sentence), 1.51 mT where rods
thrown at random reach half of the full order (the readout «They turn where B is above»). On the screen the two stand side by side as well, with
nearly the same words: the readout 1.51 mT, the drawer 1.14 mT.
**Fix.** "begins to turn above 1.14 mT, within 3.5 mm of the wire's middle at 20 A; half of the full order is reached above 1.51 mT, within
2.65 mm". The readout's label: «Half of the full order where B is above».

### F-4 (should-fix): «It rests at 45.4° to the east» while the needle swings
**Where.** `W/viz.py`, recording `oersted`, the caption at `_at(2, 16.0)`.
**Evidence.** The caption stands from 22.47 to 28.80 s of the playback (world time 49.9 to 88.0 s). The needle comes to rest at 85.56 s, which is 28.39 s of the
playback: 0.4 s before the caption goes. Until then the recorded frames give 53° (22.45 s), −0.1° (23.25), 81° (24.85), 23° (26.05), 56° (27.25). The Russian
text says «Она остановилась» (it has stopped). `test_the_captions_stand_where_the_run_is` leaves this caption out. The first caption of this kind
is right: it says "stops it after 28.6 s".
**Fix.** The caption at the event `rest`, with a part of the speed table after it in which the needle is seen at rest for 2–3 s; or the words of the
first one: "the friction stops it after {s} s at {a}° to the east". A test: every caption that says «rests» stands after its `rest`.

### F-5 (should-fix): the bands are shown as error bounds and are none
**Where.** `W/engine/core.py` `_iron`, `W/b_core.py` label «… computed to within ±» (RU «вычислена с точностью ±»); the readouts «… at least», «… at most»
of the electromagnet.
**Evidence.** The band is half the difference of two readings of the force in one solution on one grid; both share that grid's error. My own boundary-element solution of the bar
over the cylinder (first-kind equations, the bar one magnetic potential, refined until the force moved by less than 1 %; the correction for µ = 1500 is 0.2–0.4 %), no
current:

| the bar's end above the magnet | the world | mine | off, in bands |
|---|---|---|---|
| 10 mm | 4.344 ± 0.057 N | 4.46 N | 2.1 |
| 20 mm | 0.7973 ± 0.0088 N | 0.818 N | 2.4 |
| 30 mm | 0.2417 ± 0.0024 N | 0.247 N | 2.2 |

Where the two readings cross, the band all but vanishes: at 20 mm and −1.5 A (500 turns) −0.700 N «to within ± 0.00006 N», one part in ten thousand. The numbers themselves are good to 2–3 %.
At contact with the current off the electromagnet says «at least 200, at most 200 N», though the same model misses LD's own drawn loop by 2.7 % (F-11) and a rough joint takes away far more.
**Fix.** «… the two ways to read the force differ by ±», or a stated 3 % (the grid's error) in place of the difference; at contact with the current off no «at least / at most», with a note.

### F-6 (should-fix): the force after the jump
**Where.** `BalanceBench` and `CoilMagnetBench`: `"force"` in the states «jumped». The step's report leaves it to the review (its open item 9).
**Evidence.** 38 readings of part 2 and 18 of part 5. AlNiCo, the bar only stood on the block, 5 mm on the spacers: «Force 5.02 N», the balance −37.0 g; the picture, by
the step's report, draws no force. The magnets touch: the force between them is not 5.02 N, and the world elsewhere says that it is not computed.
**Fix.** No value, with the note «the magnet has jumped up; at this gap {F} N lifted it». If a new build of two atlases is unwanted, the label «Force at this gap, the magnet held in place» is true in every state.

### F-7 (should-fix): 26 of 94 wrong Python codes pass the world's tests
**Evidence.** 94 mutants of my own, none of the step's 81 (one line each in a copy: signs, factors, units, indices, texts' numbers); the world's test file without a build; every survivor was run again with
the whole file. 68 killed (one of them by the registry, at the import), 26 passed. The step's report says 81 of 81.

| what was broken and nobody noticed | mutant |
|---|---|
| the graph of the iron bar's screen draws the coil alone (0.527 for 6.68 mT) | `CoreBench.header` `curve`: `r["alone"]` for `r["B10"]` |
| two bars flat on flat: the card, the filings and the map lie on the upper bar's face, not 3 mm above it | `card_height` → `CARD_Z` |
| the magnets' filings after 60 taps, the drawer says 30 | `TAPS` |
| «Computed for this bench», part 2: like poles after the push get the law of the first time | `lab_reference` `nn_after` → `nn` |
| the same text: "between 5 and 6 mm" with the slope of 40–50 mm | `near=k[-1]` |
| the variant «The coil of 1000 turns» sets 250 turns | `variants` |
| "with the current off only 34 N are left" stands 3 s too early, over a running current | the caption's `at` 38.1 → 35.1 |
| the balance's error is 0.55 g, not 0.055; the gap's label says 25 mm where 20 is set | `INSTRUMENTS`; `SCREENS` |
| the lines round the loop's wire are drawn twice round | `once_round` |
| texts: "up to this far from the wire", in cm for mm; the shares that stand up and that slide exchanged; the yoke weighs 1.9 N; 1 g is 98.1 mN (twice); the remanence of 0.5–2 mT; "the end keeps about a quarter"; −660 kA/m; 40 cm; 1 %; the band's rule; a cylinder of 25 mm; "more than twenty times its weight" (10.9) | 13 mutants |

Three of the 26 are no faults: the return lead on the wire's other side, −π for π, another speed of the playback. A changed English text alone would fail in `test_i18n.py` for want of its Russian; a wrong number written in both languages would not. The browser tests were not run on
these mutants. **Fix.** Tests for the header's `curve` against the readings, for the card's height over every set, for `variants` and for `lab_reference` as the site asks (F-1); the drawer's numbers read from the texts against the engine, as is done for «10 % smaller or 8 % larger».

### Nits
* **F-8.** `NO_EARTH`: "out to 20 cm from a bar's middle the bar's own field is the stronger one" stands on every point of «Magnets» and of parts 2 and 3. It holds for a whole bar (ferrite, the weakest: 20 µT at 20 cm
  to the side, the Earth's 16.65). An AlNiCo quarter has 4–9 µT at 20 cm and equals the Earth's field at 12.8 cm to its side, a ferrite quarter at 13.4 cm, a ferrite half at 16.9 cm; pairs with opposite poles have no moment at all.
  On the cards themselves (up to 14 cm) the sentence does no harm: at most 2 of 2501 nodes of a map lie below 16.65 µT. *Fix:* "on this card … nearly everywhere", or the piece's own distance.
* **F-9.** Part 1, «the return lead under the needle»: 55 mm below it (`UNDER`). The drawing is to scale, but neither the control, nor the drawer ("its return lead where it is drawn"), nor the READMEs give the number, while the wire's distance and
  the other lead's 1 cm are given. By my estimate the angle changes by about 2° per 10 mm. *Fix:* "5.5 cm under the needle".
* **F-10.** Part 2, `hold` = «the bar only stood on the block» with N to N: the same grams as a fastened bar. A bar 60 mm high on a foot of 6 mm, pushed at its top by a like pole, stands only while the poles are in line to within about a millimetre
  (a rough estimate); then it falls over or turns round. "The bars stand exactly over one another" is said, this is not. *Fix:* one sentence in the drawer.
* **F-11.** 164 N after 0.94 A is what the engine's fitted model gives; by the points of LD's drawn loop, B = 0.354 T at zero current, B²A/µ₀ = 159.9 N. The caption and both READMEs tie the number to "LD's measured loop", and the final
  report calls the design's 160 N an error. *Fix:* "about 160 N", or "the model gives 164 N, LD's own loop 160". In the report, the row on the reach: "the wire here is 1 m long"; `kit.WIRE` has 0.40 m, and the 42.1 mm at 20 A are for 40 cm (an endless one: 43.0).
* **F-12.** `test_a_probe_inside_the_wire_has_no_value` ends in `== 0 or True`; in `test_ways_of_part_4` the line `round(…, 2) == 0.98 or slope0(raw) > slope0(base)` is met by any probe that reads too much.

## Confirmed by my own computations
What was compared, by what method, and how well it agrees.

* **The needle's side** (all 544 points and the stages): I dl × r by hand, over 3 cm at +3 A B points west (−19.75 µT), under the wire east, reversed with the current; the tapped side agrees everywhere. In 24 points
  («beside», weak fields) the pivot holds the needle at 0.0° after the swing: right, the taps move it by 0.2–1.1°.
* **The angles** (torque summed over the rhombus in my program): all 544 tapped angles to 0.06° (the wire 3 cm above, 1, 2, 3, 5 A: 20.75, 35.38, 45.41, 57.99°; Nicosia 12.92, 32.51, 44.99°), the bands to 1.6 % of the pivot's torque, the rest always inside its band;
  H·tan φ low by 4.2, 10.2, 14.5, 19.1 % (50 mm) and 12.6, 25.1, 32.6, 40.8 % (100 mm); the wire of 40 cm with its leads over an endless one 0.994, 0.988, 0.967, 0.880 at 2, 3, 5, 10 cm.
* **The swing** (my own Runge–Kutta with dry friction): −92.2° at 1.06 s, back to −3.6°, rest at −45.85° after 28.57 s; the whole Oersted story, its rests and the last turn of 1.25°; the longest rest 107 s in Explore, 117 s in the lab («up to two minutes»).
* **The card's map** (all 120 points, every node outside the wires): |B| to 0.09 %, the direction to 0.013° against my own wire, loop and 30 turns. With the Earth's field the zero of B lies 57.7 mm **west** of the wire at 5 A (40 cm of wire; 60 mm would be an
  endless one), none to the east. The filings: my own equation of motion gives 1.143 mT for the threshold (0.38–2.64 over the shapes), 1.51, 0.161, 0.0931, 0.0509 mT for half of the order after 0, 10, 30, 100 taps, 10.7, 21.4, 42.1 mm.
* **Loop and coil**: all 50 points of Explore and all of part 4 (5·10⁻⁵, or half of the probe's digit); 0.781, 0.882, 0.929, 0.966, 0.981; at the end 59 and 51 %; the turned, the not zeroed and the tangential probe give what is said.
* **The magnets** (my own cell solver, 4 × 8 × 48): the forces end to end at every gap and side by side at 1, 10 and 50 mm to 0.6 %, first and after; Newton's third law; 0.0207 N at 100 mm against 0.0170 N of point dipoles (the bars are not short there);
  93.3 % kept after N to N, 92.3 % after side by side, 97.3 % first at 10 mm. NdFeB and ferrite forget nothing or 0.1 %. The maps of 36 points with ferrite and neodymium against charged end faces: 0.1 % and 1.3 % in the median. The share of rods that would stand up
  or slide, six ferrite cards: to 0.1 of a per cent.
* **The pieces**: all 27; moment and B along the axis at 50 mm to 1–2 % for AlNiCo's short pieces (they tend to the world's values with finer cells), to the last digit for the others. (The readout is the part of B along the axis; that its label says «B», and that beside a pair with opposite poles B across the axis is not zero, is S-1 of the other half. By my charged faces it is 0.43 mT for ferrite 10 mm apart: S-1 is right.)
* **The balance**: all 27 points of part 2 and 48 of part 5: a pull is −, a push +, grams = F/g, the lifts at 8 mm and 12 mm without the ballast and at 25, 30 mm for a loose bar, the overloads.
* **The coil over the magnet**: my own flux derivative with square turns 0.1820, 0.3654, 0.7311 N/A (0.182, 0.366, 0.732); 60 and 78 mm: −10 %, +8 %; 1 mm lower +4.6 %; the jump above 1.07 A; the AlNiCo bar 98.1 %, 30.6 g/A after −2.5 A; the sign turns with the current and with the pole.
* **The iron**: the bar in the coil makes 12.70 times B (12.7) by my boundary elements for µ → ∞; the coil alone 0.529 mT (0.527). The bar over the magnet: no force at −0.81 and −0.33 A (−0.80, −0.33), at 10 mm nowhere within 2.5 A; its force at no current: F-5.
* **The electromagnet**: the pull is k·B²A/µ₀ in every row, k = 1 at contact, 0.87–1.18 through the gaps; by the points of LD's drawn loop alone the yoke lets go at −57 mA (contact), −17 mA (paper), +140 mA (0.5 mm), B = 0 at −77 mA; the world −60 (−71…−52), −21, +137, −79.
* **The clocks**: 64.0 and 62.0 s; every caption's moment against the events (the yoke falls at 22.55, 44.18, 59.41 s); one is wrong: F-4.
* **The texts**: the tables and numbers of `README.md`, the captions, hints, drawer texts and the final report against the build, but for F-1 to F-11; `README.ru.md` and all 502 Russian texts carry the same numbers and placeholders as the English ones (compared by a program).
* **Sums**: 288 + 120 + 126 + 50 + 8 + 256 + 27 + 27 + 100 + 48 = 1050 points, 5 415 kB. **Shared code**: no file of `lfphys/` changed; in `s31` and `s46` only `related`; the other changes add S29 to lists. So nothing that existed is computed otherwise.

## The mutants
The baseline passes in the same set-up (70 passed, 15 skipped, twice). First run with the tests of the mutant's own group, then the survivors with the whole file: **68 of 94 killed**, 26 passed (F-7). Killed at once were all changes of the kit's data, of the needle's geometry and
currents, of the magnets' arrangements, of the iron's table and distances, of the lab's column formulas and of the captions' numbers.

## Not checked
* The drawings, the browser tests, the phone, the wording of the Russian: the other half. F-2, F-3 and F-6 were found there too (S-2, S-10).
* The design's sources: makers' sheets, the grades' curves, LD's loop as drawn (its points were taken from the engine), the World Magnetic Model's coefficients. The Earth's field was taken from the engine's value.
* The engine modules themselves: no file of them changed; they have reviews of their own.
* The field of 0.05–0.2 mT that the iron bar keeps with the current off; how the filings of a real card chain; the end of the maker's curve for neodymium (−846 of −860 kA/m at 1 mm).
* The maps and lines of AlNiCo's points against my own solver (only their forces, moments and B on the axis); the field lines' courses.
* The factor of leakage through the gaps by a 3-D solution of my own: only that the pull is k·B²A/µ₀ with the k the engine gives. The electromagnet's bands.
* A new build: the readings are those of the step's build; that a build gives the same files again was not tested.
