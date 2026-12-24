# Response to review AB4-S31: the school world `s31_induction`

**Processed 2026-12-24** by step P-31, a subagent that wrote neither the review nor the world (`../../README.md`, rule 1
for responding), under the owner's delegation of 2026-12-19 (`AGENTS.md` §1). Worked in a copy of the review's snapshot;
the integrator merges it. The review's text, scripts and outputs are kept as delivered.

**Decisions: all 21 findings accepted and fixed; nothing rejected or deferred. No engine change.** Also closed: W31's
open item «the generator's magnet drawn as a square» (it is now seen along its spin axis, a disc with two poles).
Status per item as `AGENTS.md` §3.11.

Corrections tagged [error in earlier]: F-1 (the bar does not stop with the hand), F-2 (the device's geometry, and with it
every number of the rings), F-3, F-4, F-7 (the hash of a bot-check page cited as a product page), F-8 (the braking length),
and four found by this processing:

- **Lab part 2 quoted the wrong lobe**: the README said the 87V's MIN MAX reads 81 % and 49 % of the scope's Max at 0.3
  and 1.0 m/s. Those are its MIN, on the first (negative) lobe; the column the student fills is MAX, on the second lobe,
  while the slow display is still returning from the first: **76 % and 30 %**. The README is corrected, the numbers pinned.
- **Lab part 3**: the README's ratios for the five heights are recomputed from the Lab's rows (×2.17 / 1.45 / 1.28 /
  1.20 / 1.16, the areas ×1.54 / 1.05 / 1.01 / 1.00 / 1.00), and pinned.
- **The magnetic Reynolds number at the tube's entry** was taken on the solver's 10 ms steps and missed the largest speed
  (Ø12 × 12 in copper: 0.0086, now 0.0090); resampled every 0.2 ms. The largest over all points 0.0176; «≤ 0.02» stands.
- **On a phone, Lab work: going from part 1 to part 2 left the schematic drawn stretched** until the first frame moved
  (the last bench's currents, checked for one drawing against the new circuit, raised the schematic's warning line, and
  that drawing was made at the smaller canvas). The view now drops the old state first. The new check of the Lab's
  drawings found it. The shared `schematic.js` has the same weakness for any world that changes its layout; left open.

## Environment and checks

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), `--cpus 2 --memory 4g --cpuset-cpus 4-9`, containers `lf-ab4-p31-*`,
at most two at a time; mutants on copies of the world folder; the browser in `mcr.microsoft.com/playwright:v1.58.2-jammy`
(4 CPUs, alone) against a private server on port 18771 holding this processing's build.

**3.46 MB** (3 460 553 B); W31's build 3 361 096 B (the rings' runs are 10 s longer: 34 → 90 kB): Watch `faraday` 58
kB (400 frames), `slow_fall` 27 kB (480 frames); Explore «Magnet and coil» 60 points 1.24 MB, «Lenz's rings» 8 points
90 kB, «Pipe» 7 + 1 refused 32 kB, «Generator» 18 points 344 kB; Lab `lab.direction` 48 points 1.02 MB, `lab.rate` 18
points 377 kB, `lab.drop` 15 points 252 kB; the largest point 26.3 kB. CPU 295 s for the recordings and atlases (165 s
of wall, `--jobs 2`; W31 249 s), plus the tables made once offline (about 6 min of one core). Budgets: a world 12 MB,
an atlas 6 MB, a point 150 kB.

| script (`response_checks/`) | output (`response_checks/out/`) | what |
|---|---|---|
| `mutate_p31.py` (the review's `scripts/mutants_rw31.py`, 4 search strings adapted, marked «P-31:»; + 34 own) | `mutants_p31.txt` | Python mutants, the world's tests without a build |
| `drawmut_p31.py` (the review's `scripts/drawmut.py`, 6 search strings adapted, marked «P-31:»; + 19 own, of the view and of the new kinds) | `drawmut_p31.txt` | drawing mutants against `s31_screens.mjs`, EN |
| `rings31.py` | `rings31.txt` | every number of the rings bench quoted below, from the worlds |
| `regress.mjs` (P-FS5's, comments adapted) | `regress.txt` | the other worlds' schematics before and after the change of `schematic.js` |
| pytest, Node, site, browser | `tests_*.txt`, `node_suite.txt`, `i18n.txt`, `registry.txt`, `site.txt`, `browser_*.txt`, `poster.txt`, `record.txt`, `tables.txt` | the «done» checks on the final build |

Python mutants **75 of 75 killed** (the review's 41, of which 12 were killed before, and 34 own); drawing mutants **35
of 35 killed** (the review's 16, 1 killed before, and 19 own: 33 by the browser test, two of the end-on
magnet by the Node test). The world's tests: 38 passed with the build, 37 passed, 1 skipped without.
`demo_screens.mjs` and `s31_screens.mjs`: all passed, EN and RU, 1280×800 and 390×844.

## Findings

### F-1 (error) — the bar does not stop when the hand stops — **fixed** [error in earlier]

**Verified first**: W31's run gave 2.45° (0.51°) at the hand's stop and 18.9° (18.7°) 2 s later, still turning; the review's
integration agrees.

**Change** (`engine/worlds.py`, `RingWorld`): the run goes on for 10 s after the hand stops (`RING_AFTER`), the bar then
at 1.9 % (1.8 %) of its largest rate; the flux table reaches from −0.55 to 1.2 rad, so that a bar pulled after the magnet
also reaches the hand's stop inside the table, and the run is cut where the table ends, which is said. The readout «Bar's
largest turn so far» is replaced by «Bar's turn when the hand stops» (absent before the stop) and the bar's angular velocity;
the check is «the bar's turn 10 s after the hand stops» or «… where the computed table ends» and says the rate left; the
event says that the bar «turns on». The README tells the hand's stop, the coasting and the braking by the ring's own current.

| processed geometry (F-2) | at the hand's stop | +2 s | end of the run | rate then |
|---|---|---|---|---|
| pushed in, 0.2 m/s | 4.594° | 36.44° | 51.08° (+10 s) | 0.0137 rad/s |
| pushed in, 1.0 m/s | 0.959° | 35.90° | 50.60° (+10 s) | 0.0132 rad/s |
| pulled out, 0.2 m/s | −26.78° | — | −31.47° (0.86 s, the table's end) | −0.744 rad/s |
| pulled out, 1.0 m/s | −5.38° | — | −31.48° (0.765 s, the table's end) | −0.741 rad/s |

(`out/rings31.txt`; the review's independent `ring_photo.py` gives 36.4° / 35.9° at +2 s for this geometry.) The size of
the turn is labelled a hypothesis until a real bar is weighed: in the check's note, the approximations, both READMEs.

**Tests**: `test_the_bar_coasts_after_the_hand_s_stop` (all four runs: the angle at the stop, at the end, ω, causality,
the check, the event), `test_the_rings_frames_balance_in_their_units`.

### F-2 (error) — the rings bench was not the cited device — **fixed** [error in earlier]

**The photograph, looked at first**: I read it as the reviewer does. One aluminium strip as wide as the rings, its ends
curled into the rings under it; one ring closed (its end overlapped and riveted), the other ending short of the strip. My
own measures on the picture: overall about 950 px, a ring about 318 px, so 2.99 ring diameters (160/55 = 2.91); the rings'
centres about 2.0 ring diameters apart (110 mm against 105). «160 mm is the overall length» stays a stated assumption.

**Change**: `engine/kit.py`: a 17 × 1 mm strip, arm (160 − 55)/2 = 52.5 mm, I = 535 g·cm² (the strip between the rings'
centres and two whole rings), band 52.5–75 mm (535–1067 g·cm²), which holds both devices read. The riveted overlap, the
needle's cap and the slit's missing 7 mm are left out and named. The ring's flux table recomputed by `engine/tables.py`;
the other tables unchanged; a second run gives `table_data.py` byte for byte (`out/tables.txt`). The schematic's `ring_bar`
got `strip` and `slit_deg`: the bar drawn 160 mm long with the rings inside its ends, the slit on the cut ring's outer upper
side. Numbers that moved: arm 107.5 → 52.5 mm, I 2045 → 535 g·cm², +2 s 18.9° / 18.7° → 36.4° / 35.9°; the ring's largest
current 1.85 / 10.13 A pushed in, 1.93 / 10.21 A pulled out at 0.2 / 1.0 m/s; the hand's 149.4 / 754.4 µJ.

**Tests**: `test_the_kit_s_printed_and_assumed_values` (arm, band, the inertia written out in the test),
`test_the_tables_are_the_engine_s_at_their_nodes`; the browser test measures the strip's length, the arm and the rings in
metres on the screen; a Node test of the `strip` kind.

### F-3 (error) — two notes with unfilled placeholders — **fixed** [error in earlier]

Both get their arguments; «stays far below» is «is below», with an `ok` flag; the largest value, 562 14 from 20 cm, is
316.5 mA of 440. `test_no_text_has_an_unfilled_place` looks through every message, header and frame of eleven kinds of run
and pins that value; the test of the built points looks through every one of them.

### F-4 (error) — the skin depth in metres under «mm» — **fixed** [error in earlier]

The value sent is in mm: 44.5 (0.2 m/s) and 19.9 (1.0 m/s). The test compares with the formula in mm.

### F-5 (should-fix) — labels over each other — **fixed**

On the upright bench the coil's name stands between its leads, the meter's between the loops, the probe's to the right of
its box; the falling magnet's speed on the free side. A magnet too small for its letters has them outside the wall; the
speed's value clears the coil's name, a gate's housing and the letters; two tubes stand farther apart; on a phone the currents'
values and the «M» are dropped and the canvases have room for the wires' legend. `s31_screens.mjs` now records the box of every
text drawn and fails on a text over another, over a winding, a wall, the strip, a gate or an instrument, or past the edge
(`overlaps`): every built point of the four Explore screens at ten moments, both recordings, all four Lab parts, EN and RU, both sizes.
I looked at the phone layout of all four benches and the Lab in both languages. The taller phone drawings left no room under
the scope for «Clear cursors» (`demo_screens.mjs` found it): on a phone the button now stands in the screen's corner, and
`s31_screens.mjs` sets two cursors and clears them on both benches with a scope.
Left as it is: on a phone the generator's longest meter text («87V A [0,115 A ~]») just touches the leads on both sides of it,
readable; `overlaps` compares texts with texts and bodies, not with wires.

### F-6 (should-fix) — the generator's 87V outside its specified range — **fixed**

The engine's own note («no specified accuracy …», with the frequency and the 30 or 45 Hz it starts from) stands in the
accuracy's place, in a readout of its own («87V display's accuracy») and in the drawer's checks; the reading has no ±. The readout is «87V display (AC): the rms»; the
approximations and both READMEs say that what a real 87V would show there is not known from its manual. Test:
`test_the_generator_s_reading_says_it_has_no_accuracy`.

### F-7 (should-fix) — the bot check's hash cited as the tube's page — **fixed** [error in earlier]

The hash is removed. What is kept is what I read in a web search's listing of the page on 2026-12-24: the title, the LM
number, extruded, 6000 mm, 1 mm wall, 13 and 15 mm; the mass is dropped, not found there. The text says that the page itself
answers an automated client with a bot check and that no copy was kept. (`engine/kit.py`, both READMEs.)

### F-8 (should-fix) — «within a few millimetres», «within milliseconds» — **fixed** [error in earlier]

The hint: «from about 3 cm below its top (0.1–0.2 s)»; both notes likewise, EN and RU. The pipe's frame test measures it: the
speed within 1 % of the constant one 0.1–0.22 s after the top gate, 1–3.5 cm down.

### F-9 (should-fix) — the tests did not look at what the student reads — **fixed**

**Scores.** Python mutants **75 of 75 killed** (the review's 41, of which 12 were killed before, and 34 own); drawing
mutants **35 of 35 killed** (the review's 16, 1 killed before, and 19 own: 33 by the browser test, two of the end-on magnet by the Node test). The first round left six of the own Python mutants alive: 45 (a tube's trade
size), 52 (the share of the largest rate), 62 (the generator's trace off the screen), 69 (the areas' error), 70 (the
rings' default speed), 73 (σ·w). Each now has its assertion and was run again. Three of the six (69, 70, 73) had first
counted as killed: an assertion written for 52 was wrong for the pulled magnet and failed on the correct code too. It
was corrected, and all mutants it had stopped (62, 65, 68–74) were run again.

New Python tests: for the coil (three runs), the rings, the pipe (three) and the generator (three), the frames alone are
balanced against each other in the units their header prints (the slope of z is v, L di/dt + Ri = the EMF, the work and the
heat, Kirchhoff at the terminals, the display as a lag, the causality of every running extreme); the hold's decay; the scope's
screen; the controls' labels against what they set; the curriculum's grades; the Lab's columns evaluated on rows made as the
player makes them. **Every number of the README's section 1, EN and RU, is checked**:
`test_every_number_of_the_readmes_section_1` computes each phrase from the built points and compares it to its printed
digits; what is left must be in a list of set-up numbers, so a new unchecked number fails the test. The captions likewise.

`s31_screens.mjs`: `compareDrawing` compares the drawing with the frame and the header at the same points and moments as F-5's:
sizes and places in metres, the leading pole, the currents' marks by the right-hand rule, the netlist at every part's ends,
the terminals, tip and ground, the material, the gates, the chosen ring, the 87V's text and unit, the scope's screen, cursor and value.

### F-10 (should-fix) — the 87V's reading without a unit — **fixed**

The header gives the unit of the input in use per point (coil: mA closed, V open; generator: V, mA with 10 Ω, A shorted),
the Lab's instruments mA in part 1 and V in part 2 (an instrument of its own, `vm_max`); the readout and the drawn meter
agree, which the browser test checks.

### F-11 (should-fix) — Lab part 1 opened on zeros — **fixed**

The readouts are I, D, Dmax, Dmin, Pmax, Pmin, Vmax, Vmin; the plot opens on Peak MIN against the turns, the reading of the
set-up it opens on. No |values|.

### F-12 (should-fix) — the ground clip, the terminals and the gates not drawn — **fixed**

The coil's terminals are drawn as rings numbered 1 and 2; the probe's ends say «tip» and «ground» and change places with the
control (checked in the Lab for both choices); a light gate with its beam stands across each end of every tube. New in
`schematic.js`: the kind `gate`, a coil's `ends`. In Russian the gates are «световые ворота», as in `s04_circular_motion` and
`s12_oscillations`; the world's texts said «датчики».

### F-13 (nit) — **fixed**: «becomes heat in the coil and the meter», EN and RU.

### F-14 (nit) — **fixed**: with the new geometry 10.1 A pushed in and 10.2 A pulled out, both printed and pinned.

### F-15 (nit) — **fixed**

A cubic spline between the end profile's 2 mm nodes: 18.689 s (the review's own code 18.6891 s; now 18.6889 s). «Exact» is
gone from the texts: «the profile every 2 mm, a cubic spline between».

### F-16 (nit) — **fixed**

«Погрешность» for every ± value; «после первых 0,25 с»; the speeds passed as numbers and the tubes' sizes written with the
viewer's decimal sign, on the drawing too.

### F-17 (nit) — **fixed**: «Two equal magnets Ø12 × 12 mm are released, one above a copper tube, the other above an acrylic tube».

### F-18 (nit) — **fixed**

The hand's speed belongs to the hand's motions only and the height to the drop only (`show_if`); the rings have their own
parameter `ring_v`, since a parameter shown by two benches would have needed both conditions.

### F-19 (nit) — **fixed**

`pages.yml`: the measured time (about 4.5 min on two CPUs: the tests are longer than the review's 0.7 min); `RATE_KB`
0.16 → 0.2 with 58 469 B / 400 frames in its comment; the dead code removed; the peak check's reference is the interpolant's own
largest slope (`steepest`: 1.36909 Wb/m), so is the Lab's reference slope.

### F-20 (nit) — **fixed**: the word taken out of the instruments' notes, EN and RU.

### F-21 (nit) — **fixed**: the test waits for the Lab's first part button before it counts them.

## `schematic.js` (shared)

New: `magnet` `end_on`; `gate`; `coil` `ends`, `name_side`; `ring_bar` `strip`, `slit_deg`; `tube` `label_side`; the
letters and the speed's value placed clear of a wall; `info.pxPerM`. Described in `visualizations/RULES.md` «AB4-c's
bodies». The player's Node suite: 130 passed, 0 failed. The drawings of the worlds that existed before: 2778 drawings
(s24, s25, s26, s27, s32, s46, u45, s96; every slot combination, three states, two sizes) pixel for pixel the same,
their records too but for the new field `info.pxPerM`; the 212 refusals the same.

## Browser and shared checks

| check | result |
|---|---|
| the world's tests with `LFVIZ_S31_ATLAS` | **38 passed** |
| the world's tests without a build | **37 passed, 1 skipped** (the built points' test) |
| `demo_screens.mjs`, EN 1280×800 / EN 390×844 / RU 1280×800 / RU 390×844 | **all passed**: 670 / 629 / 689 / 648 checks |
| `s31_screens.mjs`, the same four | **all passed**: 21 / 21 / 21 / 21 checks |
| `test_i18n.py` static + `lfphys/tests/test_i18n_engine.py` | **263 passed** |
| `test_i18n.py` dynamic, s31 | **1 passed** |
| `test_site_registry.py` | **154 passed** |
| `test_checkpoint.py` + `test_restore.py`, `-k s31` | **3 passed** |
| the player's Node suite | **130 passed**, 0 failed |
| the other worlds' schematics before and after | 2778 drawings the same, 0 differ |
| `engine/tables.py` run again | `table_data.py` byte for byte |
| `site/readme.py --check` | exit 0 |
| `site/build.py` + `site/check.py --allow-missing` | 0 failures, 185 warnings (the other worlds' recordings absent; news.json's null dates) |
| the poster (`site/posters.mjs`) | made again: 36525 B, 1200 × 635, key 4cfa63fa796057b4 |
| mutants | Python mutants 75 of 75 killed (the review's 41, of which 12 were killed before, and 34 own); drawing mutants 35 of 35 killed (the review's 16, 1 killed before, and 19 own: 33 by the browser test, two of the end-on magnet by the Node test) |
| the whole engine suite | not run: no engine file changed by this step |
