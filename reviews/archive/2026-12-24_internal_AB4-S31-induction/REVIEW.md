# Review AB4-S31: the school world `s31_induction` («Electromagnetic induction: Faraday's experiments»)

**Status: awaiting processing.**

- **Reviewer:** internal (Claude subagent, step R-W31). I wrote none of the code under review.
- **Date:** 2026-12-24.
- **Under review:** what W31 added or changed (`diff -ruN` base → snapshot):
  - `visualizations/s31_induction/` (every file);
  - `docs/images/s31_induction.jpg` and its entry in `docs/images/posters.json`;
  - the S31 lines in `news.json`, `test_site_registry.py` (`RATE_KB`), `test_checkpoint.py` (`PLAN`), `pages.yml`, the
    regenerated root READMEs and `lfphys/lfphys/locales/ru.json` («plastic»).

  The file hashes are in `reviewed_files.sha256`.
- **Not reviewed:** the engine (E-IND: `core.em.induction`) and the schematic's bodies (F-S5); both were reviewed and
  processed. I checked that the world uses them within their stated limits.
- **Environment:** Docker, CPU only, cpuset 4-7, at most two containers of 2 CPUs and 4 GB at a time; the browser alone,
  with 4 CPUs, against my private server (port 18761) that served my own build. No file of the snapshot was changed.

## Summary

| class | count | ids |
|---|---|---|
| error | 4 | F-1 … F-4 |
| should-fix | 8 | F-5 … F-12 |
| nit | 9 | F-13 … F-21 |

Mutants of my own: **Python 12 of 41 killed; drawing 1 of 16** (tables at the end).

The physics of the coil, pipe and generator benches is right to the printed digits. The weak bench is «Lenz's rings»:
its text describes the motion wrongly (F-1) and its geometry is not the cited device's (F-2). The tests pin the worlds'
internal arrays well, but almost nothing of what the student reads (F-9).

## Confirmed by my own code

`scripts/indep.py` imports nothing of lfphys and uses none of the engine's formulas: the magnet is a pair of charged
discs (the diametric one a charged side), the flux through a loop is the line integral of the monopole potential, the wall
drag comes from the charged ring's B_r, the motion from my own integration (`out/indep.json`).

- **Coil bench** [useful]:
  - Ψ₀ 17.993 / 36.302 / 72.706 mWb for 562 13 / 14 / 15; the steepest slope 0.33478 / 0.68244 / 1.36909 Wb/m at 36.2 mm;
    the lobe's area 17.936 / 36.193 / 72.489 mV·s;
  - EMF 0.1369 / 0.4107 / 1.3691 V at 0.1 / 0.3 / 1.0 m/s (562 15);
  - closed through the mA input: 13.95 / 15.87 / 12.11 mA at 0.1 m/s, 41.84 / 47.59 / 36.31 mA at 0.3 m/s, forces
    4.67 / 10.83 / 16.58 mN, the hand's work 3.560 mJ;
  - drop from 10 cm: 1.5506 / −2.2444 V, ratio 1.4474, areas 69.06 / 72.49 mV·s, closed 1.853 m/s against 1.981 m/s;
  - the signs: the north pole first gives a negative first lobe; the south pole, the pull-out and the ground swap invert it.
- **Generator** [useful]: Ψ₀ 13.6654 / 3.46006 mWb, Ψ an exact cosine, 632.0 / 162.8 mA into the A input, 1.001 / 1.005
  mN·m, the 10 Ω currents; R–L phase lag as drawn.
- **Pipe** [useful]: K/σ 4.0963·10⁻⁸ / 2.0962·10⁻⁸ / 3.5197·10⁻⁸; 5.302 / 11.99 / 7.142 / 7.805 / 17.65 cm/s; gate times
  18.689 / 8.218 / 13.816 / 12.684 / 5.579 s; acrylic 0.401 / 0.409 s; the dipole formula ×1.4 / ×3.7 / ×3.9; R_m ≤ 0.018.
- **Rings, for the geometry the world assumes** [neutral]: R 0.28925 mΩ, the currents, energies and angles agree; L by
  filaments 68.6 nH against the world's first-order 67.3 nH (+1.9 %, no effect at these digits, and said in the text).
- **The offline tables** [useful]: `engine/tables.py` rerun gives `table_data.py` byte for byte. The largest interpolation
  error is 4.8·10⁻⁵ of Φ's largest (rings), within the stated tolerance.
- **The build** [useful]: my build has the same nine recording and atlas keys as the author's. In no built point is a check
  not ok (`out/scan.txt`; worst: peak 6.9·10⁻⁵ of 10⁻⁴, hand's ledger 5.6·10⁻⁴ of 10⁻³). 3.36 MB, largest point 23.4 kB,
  141 s of wall on 2 CPUs: within the budgets.
- **Lab work** [useful]: `out/ways.txt`. The wrong ways are computed, not refused or hidden: the ground on the other
  terminal inverts and exchanges the scope's Max and Min and leaves the 87V unchanged; the 87V's MIN MAX reads 49 % of the
  peak at 1 m/s and 96 % at 0.1 m/s; the dipole formula is ×3.7 off. Nothing is graded.
- **Sources** [useful]: ALB-D8X0DIA, Labbox's text, schools.ru's 7 mm gap: every quotation is in the saved page and the hash
  matches. The RS and Lemvigh titles I could only confirm in a search listing (see F-7).
- **CI** [neutral]: no risk found. `demo_screens.mjs` runs in CI only for the toy worlds and `s31_screens.mjs` not at all.
  For S31, CI plays the recordings and opens the screens (`site_smoke.mjs`, waits of 60–120 s).
- **Tests run**, all passing: the world's tests with my build 17; registry and i18n 245; checkpoint and restore 3;
  `site/readme.py --check`.
- **Browser** (my build, `out/demo_*.txt`, `out/s31_*.txt`): `demo_screens.mjs` for S31 passes to the end in EN and RU at
  1280×800 and 390×844; `s31_screens.mjs` passes in EN and RU at both sizes. I looked at the screens of Watch, Explore, the drawers,
  the four Lab parts, their tables and the task sheet. Horizontal benches are clear at 1280 px; the phone layout holds
  (no horizontal scroll, the controls reachable, the refused set-up explained), apart from the labels of F-5.

## Findings

### F-1 (error) — Lenz's rings: the bar does not stop when the hand stops; 18.9° / 18.7° is where the run is cut

- **Where:** README.md, «Explore «Lenz's rings»» («the bar turns by 18.9° (0.2 m/s) or 18.7° (1.0 m/s) and stops once the
  hand stops»); README.ru.md, the same sentence; the check «the bar's largest turn» and the readout «Bar's largest turn so
  far» (`engine/worlds.py`, `RingWorld`); the texts prepared for STATUS and the knowledge base.
- **Evidence** (`out/rings.txt`, and the world's own readouts on screen): when the hand stops, the bar has turned by 2.448°
  (0.2 m/s) or 0.513° (1.0 m/s). About 87 % and 97 % of the turn comes afterwards, by coasting. At the end of the run
  (`RING_AFTER` = 2 s later) the bar still turns at 0.045 / 0.047 rad/s, about 2.6 °/s. My integration of the same bench
  reaches 26.7° / 26.6° after 10 s. So 18.9° and 18.7° are set by the constant 2 s, not by the physics.
- **Fix:** say what happens: «the hand's stop leaves the bar at 2.4° (0.5°) and turning; the current of its own motion
  brakes it; 2 s later it has turned 18.9° (18.7°) and still turns slowly». Rename the check to «the bar's turn 2 s after
  the hand stops», or run until the bar is nearly at rest. Pin `a_stop`, the final angle and the final ω in a test.

### F-2 (error) — The rings bench is not the cited device: the seller's photo contradicts the arm, the inertia and the drawing

- **Where:** `engine/kit.py`, `BAR`, `ARM`, `ARM_BAND`, `bar_inertia`; `engine/table_data.py`, the ring's flux table;
  `web/view.js`, the rings layout; README «Labbox's device … on a 160 mm bar».
- **Evidence:** the product page the world cites links a photo (image 1330.970; sha256 91a40f4b1600764e…). It shows one
  strip, as wide as the rings, whose two ends are curled into the rings *under* the bar. The whole device is about 947 px
  long and a ring about 310 px across: 3.05 ring diameters, against 160 / 55 = 2.91. So 160 mm fits the overall length, and
  the rings' centres are then (160 − 55)/2 = **52.5 mm** from the needle. That the printed 160 mm is the overall length is
  my reading of the proportions; that the rings lie inside the bar's ends is plain in the photo.

  | | arm | I, g·cm² | turn at +2 s (0.2 / 1.0 m/s) |
  |---|---|---|---|
  | the world | 107.5 mm | 2045 | 18.9° / 18.7° |
  | its stated band | 80–107.5 mm | 1196–2138 | — |
  | the photo (`scripts/ring_photo.py`) | 52.5 mm | 535 | 36.4° / 35.9° |
  | skale.ru's device («Расстояние между центрами колец - 15 см») | 75 mm | 1067 | 26.3° / 25.9° |

  Both real devices are outside the stated band, and the angle doubles. The schematic draws the rings beyond the bar's
  ends, a device 270 mm long. The signs, the cut ring and the energy balance do not depend on this.
- **Fix:** take the geometry from the photo (one 17 × 1 mm strip, arm 52.5 mm), recompute the flux table and every ring
  number, draw the rings inside the bar's ends, and restate the band so that it holds the devices read (52.5–75 mm).

### F-3 (error) — Two notes reach the screen with their placeholders unfilled, and one of them is untrue

- **Where:** `engine/worlds.py`, `CoilWorld` check `fuse`: `T("the largest current {i:.4g} mA stays far below …")`;
  `RingWorld` check `swing`: `T("… I = {I:.4g} g·cm² … arm {a:.1f} mm …")`. Both are called without arguments.
- **Evidence:** the drawer «How we know this is right» shows literally «the largest current {i:.4g} mA stays far below the
  mA input's 440 mA fuse» and «I = {I:.4g} g·cm² …: arm {a:.1f} mm», in EN and RU, at 1280 and 390 px
  (`out/look_en.txt`, `out/look_ru.txt`): every closed-coil point and every closed-ring point. Also «far below» is not
  true everywhere: 562 14 dropped from 20 cm drives 316.5 mA, 72 % of the fuse.
- **Fix:** pass `i=imax`, and `I=1e7 * kit.bar_inertia(), a=1e3 * kit.ARM`; write «is below». Add a test that no message of
  any built point holds an unfilled `{name…}` (`scripts/scan.py` does it).

### F-4 (error) — The skin-depth check gives metres with the unit «mm»

- **Where:** `engine/worlds.py`, `RingWorld`, `self._check(out, "skin", …, delta, None, "mm", …)`.
- **Evidence:** `delta` is in metres: the value sent is 0.0445 «mm», beside a note that says 44.5 mm. A skin depth of
  0.0445 mm would refute the note's own conclusion. The live player prints the value with its unit (`player.js`, the
  checks' table); the demo's drawer prints only the note. The test pins the mistake:
  `_checks(ma)["skin"]["value"] > 10 * kit.RING["wall"]` compares metres.
- **Fix:** send `1e3 * delta`; compare with `10 * 1e3 * kit.RING["wall"]` in the test.

### F-5 (should-fix) — The upright bench (every drop) prints labels over each other; the 87V's reading cannot be read

- **Where:** `web/view.js`, `circuitAbove` / `coilLayout` with `vertical`: the meter's label is on the side of the probe's
  box, and the box's label «CH1» is on the side of the meter.
- **Evidence:** at 1280×800, EN and RU, closed circuit, 562 14 dropped from 20 cm: «87V mA [−42.64 mA]» is overprinted by
  «CH1», so its last digits and unit are lost. At 390×844 it is worse: «CH1» covers «87V m», the coil's name runs into the
  current's value, the poles' letters fall on other labels, and at the end «N» is printed over the wire-width legend. In the
  pipe on a phone the letters S and N sit on the tube's wall and touch the speed arrow; in the rings on a phone «M» and «N»
  are printed on the ring and «S» on the title. No test looks for overlapping labels.
- **Fix:** on the upright bench put «CH1» to the right of its box and widen the gap between `qa` and `pa`; on a phone drop
  the currents' values (they are in the readouts) and the «M»; add the label boxes' overlap to `s31_screens.mjs`.

### F-6 (should-fix) — The generator's 87V readings are outside the range for which the manual gives an accuracy, and nothing says so

- **Where:** `engine/worlds.py`, `GeneratorWorld`: `self.rd = METER.read_ac(…)`; the result's `note` and flag are dropped.
- **Evidence:** the motor gives 5, 10 and 20 Hz. The manual's AC accuracy starts at 30 Hz for volts and 45 Hz for amperes.
  The engine says so (`outside_band`), and all 18 points have an empty `D_err`. The student sees «87V display (AC) 0.1150»
  with no band and no reason; README and the approximations list call it only a «true-rms» reading.
- **Fix:** show the engine's note beside the reading, and add one line to `APPROX_GEN` and both READMEs. The value itself
  (the rms) is then an assumption: the meter's real response at these frequencies is not known from the manual.

### F-7 (should-fix) — The hash cited for the aluminium tube belongs to a bot-check page, not to the product page

- **Where:** `engine/kit.py`, header; README.md and README.ru.md, sources: «Lemvigh-Müller, LM no. ARR51510 (lemu.dk, sha256
  1d441760cb660310…)».
- **Evidence:** the saved file with that hash has the title «Vercel Security Checkpoint» and holds none of «ARR51510»,
  «6060» or «Lemvigh». I found the product's title in a search listing, but not «EN AW-6060/6063», «Extruded» or
  «0.119 kg/m». Where those words came from is not recorded.
- **Fix:** remove the hash; say «read in a search listing, the page refused the automated client», as is done for the RS
  tube; keep only the fields that were really read there, or cite another seller's readable sheet.

### F-8 (should-fix) — «Constant speed within a few millimetres of its entry» and «within milliseconds» are not what the world computes

- **Where:** `viz.py`, the hint of Lab part 4; `engine/worlds.py`, `PipeWorld`, notes «reached within milliseconds» and «braked
  within milliseconds».
- **Evidence** (`out/term.txt`): the speed is within 1 % of the constant one only when the magnet's centre is 13–29 mm below
  the top (its lower face 19–39 mm), 123–210 ms after the top gate; within 10 %, 8–22 mm and 76–146 ms.
- **Fix:** «within two or three centimetres (0.1–0.2 s)» in the hint and in both notes, EN and RU.

### F-9 (should-fix) — The tests do not look at what the student reads: 29 of my 41 Python mutants and 15 of my 16 drawing mutants survive

- **Where:** `tests/test_s31_induction.py`.
- **Evidence** (`out/mutants_rw31.txt`; the only test skipped in these runs checks the points' `ok` flags): the tests read
  the worlds' internal arrays (`a.r["alpha"]`), not the frames. Survivors include:
  - readouts with a wrong unit or a wrong quantity: the force in N as mN, z in mm as cm, the pipe's speed, the heat, both
    torques, the heat showing the hand's work;
  - signs in the frame: the ring's current, the bar, the pipe's magnet rising, the generator's magnet turning backwards, the
    meter's current;
  - causality: areas, MIN MAX and the gate time shown before they happen;
  - Lab work: the ratio of part 3 inverted in sign, the share of part 2 inverted, instruments reading another quantity, the
    ground clip's labels swapped, the dipole column's radius;
  - Explore's speeds swapped against their labels; the generator's load 100 Ω instead of 10 Ω.

  Only two README numbers are compared with the worlds (49 % and ×3.7); the way of Lab part 3 has no test, though the README
  prints five numbers for it. The report's «README numbers EN and RU» holds for those two only.
  The drawing is watched even less (`out/drawmut_rw31.txt`): of 16 mutants of `web/view.js` the world's `s31_screens.mjs` kills 1
  (the mA meter's leads swapped). It passes with the magnet's poles drawn swapped (coil and generator), the scope's trace
  inverted or its time stretched, the 87V's reading multiplied by 10, copper and aluminium exchanged, the ring's magnet
  coming from the other side, and the closed ring drawn where the cut one was chosen. The framework's `demo_screens.mjs`
  leaves the bodies and an instrument's scope to «the world's own test» in so many words, so nothing covers them.
- **Fix:** in `s31_screens.mjs`, compare the drawing with the frame: the leading pole, the material, the lengths, which ring is
  at the magnet, the sign and time of the scope's largest sample, the meter's text. In Python, one table-driven test that reads the last frame's `meas` of about ten chosen points against the README's printed
  numbers in both languages; one test that a value is null before its event; one that evaluates each Lab column on a built
  point.

### F-10 (should-fix) — The 87V's reading is printed without a unit, and its unit changes from bench to bench

- **Where:** `engine/worlds.py`, readouts `D`, `Dmax`, `Dmin` («87V display», «87V display (AC)») and the instrument `am_now` in
  `viz.py` (`"unit": ""`).
- **Evidence:** the coil bench shows «−42.64 ± 0.13» (mA) when closed and volts when open; the generator shows «0.1150» for
  amperes, and with 10 Ω «0.01423» (A) while the drawn meter says 14.23 mA. In the Lab the student writes a bare number.
- **Fix:** send the unit of the input in use with the reading (the drawn meter already has it), mA on the mA input everywhere.

### F-11 (should-fix) — Lab part 1 opens on a set-up in which its plot and three of its five readouts show zero

- **Where:** `viz.py`, step `direction`: the default is the north pole pushed in; the plot is Pmax against N; the readouts are
  I, D, Dmax, Pmax, Vmax.
- **Evidence** (`out/ways.txt`): for that set-up the current is negative throughout: Dmax 0, Pmax −0.0008 mA, Vmax 0, while
  Dmin is −11.6 mA, Pmin −12.1 mA and Vmin −21.8 mV. The first plot a student makes over the three coils is a row of zeros.
- **Fix:** show Dmin, Pmin and Vmin beside their partners. Do not replace them with |values|: the sign is this part's subject.

### F-12 (should-fix) — The scope's ground clip and the light gates are not drawn, though the Lab asks the student to use them

- **Where:** `web/view.js`, `circuitAbove` (the probe is a plain `box` between `pa` and `pb`); the pipe's layout.
- **Evidence:** in Lab part 1 I moved «Scope's ground clip» from terminal 1 to terminal 2: 234 of 353 280 pixels of the
  schematic change, and all that moves is the label «CH1», from above its box to below it (`out/look_lab_en.txt`). The coil's
  terminals carry no numbers, and nothing marks the ground or the probe's tip. The trace then turns over, and the drawing
  gives no cause for it. In part 4 the time is read «between the light gates at its ends», but no gate is drawn.
- **Fix:** number the terminals 1 and 2, draw a ground mark (or «tip» and «ground») at the probe's two ends, and two gates at
  the tube's ends. If the schematic has no such marks, use the points' labels.

### F-13 (nit) — Watch: «the hand's work, 3.560 mJ, becomes the heat of the coil»

16 % of it (1.8 Ω of 11.3 Ω) is the 87V's heat. The README and the readout say «the coil and the meter». **Fix:** the same
words in the caption, EN and RU (`viz.py`, `WATCH` captions).

### F-14 (nit) — Two ring currents in the texts are not the largest

README: «At 1.0 m/s the ring carries 10.1 A at most»; pulled out it is 10.19 A. The report's «≤ 1.82 A» at 0.2 m/s: pulled
out 1.91 A (`out/rings.txt`). **Fix:** «10.2 A», or «pushed in».

### F-15 (nit) — The tube's end profile is interpolated linearly, and the text calls the drag «exact»

`tube_drag` uses `np.interp` on a 2 mm grid: the Ø12 magnet's gate time is 18.6882 s, with a cubic spline 18.6889 s, and
18.6891 s by my own code. The README's 18.688 s should be 18.689 s; the error is that of one count of the drawn timer.
**Fix:** a cubic interpolation, or «to 1 ms» instead of «exact» (README «The tubes», `APPROX` of the pipe).

### F-16 (nit) — Russian texts

- «точность» for a ± value (`locales/ru.json`: «its accuracy», «the manual's accuracy» …): the term is «погрешность» or
  «предел погрешности».
- «0,25 с разгона» for a motor that turns at a constant rate from the start: «после первых 0,25 с (переходный процесс)».
- «со скоростью 0.1 м/с» and the drawn tube's «15 × 1.5» keep the decimal point beside «15 × 1,5» in the control: the speed
  is passed as the string `"0.1"`, the tube's name is not localised.

### F-17 (nit) — English texts

Watch, `slow_fall`: «The same magnet … is released above a copper tube and an acrylic tube»: there are two equal magnets
(the Russian says so).

### F-18 (nit) — The passport of a dropped magnet lists «Hand's speed 0.3 m/s»

`_MOTION` sets `v` = 0.3 for both drops, and the drawer prints it. **Fix:** hide the parameter when the motion is a drop.

### F-19 (nit) — Leftovers

- `pages.yml`: the shard's comment ends «see its final measurement» (about 0.7 min of one CPU).
- `test_site_registry.py`: the comment says about 51 kB, the final build has 58 kB; the margin of 0.16 is 9 %.
- `engine/worlds.py`: `heat` in `CoilWorld._push`, and `i_m`, `div` (computed, then deleted), are dead code.
- The peak check's reference is the largest node of Ψ′ (1.36904), not the interpolant's maximum (1.36909). This uses up to
  7·10⁻⁵ of its own 10⁻⁴ tolerance.

### F-20 (nit) — The instruments' notes say «error» twice

Lab and task sheet: «Scope: Max of CH1 — division 0.0001 V; error: error: ±(3 % of the reading …)»; in Russian «погрешность —
погрешность: ±(3 % …)». The framework already writes «error:», and S31's `error_note` texts begin with it or contain it
(`viz.py`, instruments `sc_*`, `am_*`, `pk_*`, `sheet_s`). **Fix:** take the word out of the notes.

### F-21 (nit) — `s31_screens.mjs` counts the Lab's parts before they are on the page

`nSteps` is read as soon as `window.__lfLab` exists. With `view.js` served through the browser's request interception the count was 0 in 7 of 17
runs, also for the unmutated file; with a wait for the buttons the two repeated runs passed. The plain runs (EN and RU, both sizes)
passed. So the check can fail with nothing wrong.
**Fix:** wait for the first `.dm-steps button` before counting.

## My mutants

None of them is among the author's 32. Python: the world's tests on a mutated copy of the world folder (no built atlas, so
the test of the built points' `ok` flags is skipped; the ways' tests compute their points anew). **12 of 41 killed.** The framework's tests were not run on the mutants;
they might catch some of them (number 40, for example).

| # | result | mutant |
|---|---|---|
| 0 | killed | `engine/worlds.py`: pulled out through the far side |
| 1 | killed | `engine/worlds.py`: coil's force: sign (pushes) |
| 2 | SURVIVED | `engine/worlds.py`: hold: decay time x4 |
| 3 | killed | `engine/worlds.py`: display shows its input |
| 4 | killed | `engine/worlds.py`: scope Min = -Max |
| 5 | killed | `engine/worlds.py`: negative area = -positive area |
| 6 | SURVIVED | `engine/worlds.py`: V/div by the positive lobe only |
| 7 | killed | `engine/worlds.py`: time base cuts the run |
| 8 | SURVIVED | `engine/worlds.py`: readout F: unit |
| 9 | SURVIVED | `engine/worlds.py`: readout Q shows W |
| 10 | SURVIVED | `engine/worlds.py`: readout z: mm as cm |
| 11 | SURVIVED | `engine/worlds.py`: areas shown before they are recorded (causality) |
| 12 | SURVIVED | `engine/worlds.py`: MIN MAX shown before it happens (causality) |
| 13 | SURVIVED | `engine/worlds.py`: meter's current arrow reversed |
| 14 | SURVIVED | `engine/worlds.py`: terminal voltage sign in the frame |
| 15 | killed | `engine/worlds.py`: the hand stops 3 cm short of the ring |
| 16 | killed | `engine/worlds.py`: ring's run ends 0.5 s after the hand |
| 17 | SURVIVED | `engine/worlds.py`: ring current readout: sign |
| 18 | SURVIVED | `engine/worlds.py`: bar drawn turning the other way |
| 19 | SURVIVED | `engine/worlds.py`: ring torque unit |
| 20 | SURVIVED | `engine/worlds.py`: Rm: the entry left out |
| 21 | killed | `engine/worlds.py`: gates triggered by the upper face |
| 22 | SURVIVED | `engine/worlds.py`: pipe: magnet drawn rising |
| 23 | SURVIVED | `engine/worlds.py`: pipe: speed unit |
| 24 | SURVIVED | `engine/worlds.py`: pipe: gate time shown at the top gate (causality) |
| 25 | SURVIVED | `engine/worlds.py`: pipe: heat unit |
| 26 | killed | `engine/worlds.py`: generator: no run-in |
| 27 | SURVIVED | `engine/worlds.py`: generator: torque unit |
| 28 | SURVIVED | `engine/worlds.py`: generator: magnet drawn turning backwards |
| 29 | SURVIVED | `engine/worlds.py`: generator: the meter's inputs swapped in the reading |
| 30 | killed | `engine/kit.py`: tube 0.9 m |
| 31 | killed | `engine/kit.py`: aluminium at its band's top |
| 32 | SURVIVED | `engine/kit.py`: generator load 100 ohm |
| 33 | SURVIVED | `viz.py`: Lab part 4: mean radius in the student's dipole column |
| 34 | SURVIVED | `viz.py`: Lab part 3: ratio's sign |
| 35 | SURVIVED | `viz.py`: Lab part 2: share inverted |
| 36 | SURVIVED | `viz.py`: Lab: the negative area's instrument reads the positive one |
| 37 | SURVIVED | `viz.py`: Lab: Peak MIN reads MIN MAX |
| 38 | SURVIVED | `viz.py`: Lab: ground clip labels swapped |
| 39 | SURVIVED | `viz.py`: Explore: speeds swapped against their labels |
| 40 | SURVIVED | `viz.py`: curriculum grade |

Drawing: `s31_screens.mjs`, EN, 1280×800, the mutated `view.js` served by interception. A failure of the Lab check that only
says «nSteps 0» is the race of F-21, not a kill. **1 of 16 killed.** I did not run `demo_screens.mjs` to the end on the mutants; on
number 12 it passed its first 70 lines.

| # | result | mutant |
|---|---|---|
| 0 | SURVIVED | coil bench: the magnet's poles drawn swapped |
| 1 | SURVIVED | rings: the closed ring drawn at the magnet when the cut one is chosen |
| 2 | killed | coil bench: the mA meter's leads swapped |
| 3 | SURVIVED | the ground clip drawn on terminal 1 always |
| 4 | SURVIVED | the coil's winding sense reversed |
| 5 | SURVIVED | generator: poles swapped |
| 6 | SURVIVED | pipe: materials swapped |
| 7 | SURVIVED | rings: the magnet comes from the other side |
| 8 | SURVIVED | generator: the magnet drawn 3 cm further |
| 9 | SURVIVED | coil drawn as long as its casing |
| 10 | SURVIVED | pipe: the magnet's length and diameter swapped |
| 11 | SURVIVED | drop: the upright coil's axis upside down (the magnet drawn rising) |
| 12 | SURVIVED | the scope's time stretched |
| 13 | SURVIVED | the scope's trace inverted |
| 14 | SURVIVED | the meter's reading x10 |
| 15 | SURVIVED | pipe: every tube labelled as the first |

## What I did not check

- The author's own 32 mutants were not run again.
- That Labbox's 160 mm is the overall length is read from the photo's proportions (F-2), not from a dimensioned drawing.
- The air's drag in the acrylic tube: my estimate of its effect on the gate time is 1.6–2.4 %, in line with the world's 2 %. It
  is an estimate (a hypothesis), not a check.

