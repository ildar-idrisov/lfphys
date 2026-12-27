# Review of AB3's school world `s30_ampere_force` (S30: the force on a current, the motor, the beam, two wires), half R1 «numbers»

**Status: awaiting processing.** Internal review by a subagent (Claude) that wrote none of the reviewed code; begun and
delivered 2026-12-27. Rules: `../README.md`. Not processed, not archived by the reviewer; no `RESPONSE.md`. The other half
(«screens») is a separate file by another reviewer.

## Scope

Only the difference between the step's base and its snapshot: the new world `visualizations/s30_ampere_force/` (below: `W/`),
its registry entries, and the small changes to shared code (`instruments_electric.py`, `schematic.js`). Against: the design
`lfphys/sources/explore_AB3_2026-12-25_design.md`, Part C, and the step's own report `final.md`. This half: the numbers, the
labs' wrong ways, the texts that carry numbers, the Python tests.

Environment: the project's Docker image; my programs import nothing of the project unless said. They and their outputs are kept
outside the repository, in the step's folder `rw30/`. The built files read are those of the step's last build.

## Summary

The physics holds. Forces, torques, runs, efficiencies, circles, wires and bows, computed again by my own programs (finite
volumes for the magnets, Runge–Kutta and elliptic integrals for the beam, a heat balance and a Galerkin beam for the thin wire),
agree with the world within 0.1–1 % (the hot wire's warming within 2 %), and every direction and sign I checked is right. What
does not hold is what some texts and labels say about these numbers: one screen gives a false reason, one readout names a place
it does not belong to, the README turns one relation of the motor round, and the report declares an error in the design that is
not there. The tests without a build hold the engine well and the readouts' wiring badly.

**Two errors, ten should-fix, four nits.**

| # | severity | where | finding |
|---|---|---|---|
| F-1 | error | `W/worlds.py` `CoilSimulation.frame` | «does not run: to and fro» is shown for a coil that never moves, because the friction exceeds its greatest torque |
| F-2 | error | `W/worlds.py` `ForceSimulation`, `W/web/view.js` | for the thin wire «B at the wire's middle» is the field where the wire no longer is: 63.3 mT shown, 59.8 mT there |
| F-3 | should-fix | `W/worlds.py` `s1`, `s2`, `s4`, `W/engine/motor.py` `dead_angle`, both READMEs | «Starts by itself from …°» stands where the motor starts to move and stops within a turn |
| F-4 | should-fix | both READMEs, §1 «Motor lifts a weight» | «the speed does the opposite» is false: the speed depends on the weight as well |
| F-5 | should-fix | `final.md` §2, (s2), the design's note | the tag «error in earlier» for ∫B dl is wrong: the design's values are the nearer ones |
| F-6 | should-fix | `final.md` §1.1, §8.4, the RULES text | «a refinement is stored and tested»: neither the table nor the tests hold one |
| F-7 | should-fix | both READMEs, §2 | «an exact curl- and divergence-free interpolation»: the maps are splines of the components and are not |
| F-8 | should-fix | `W/lab.py` part 3, both READMEs | «60°, brushes 45°» stands exactly on the edge of the commutator's gap; «by 180° the other way» is true of three of the eight motions |
| F-9 | should-fix | `W/worlds.py` `COIL_APPROX`, both READMEs, `final.md` (s3), a test | the coil's ends take a ninth off the torque, not an eighth |
| F-10 | should-fix | both READMEs, Lab part 5 | the coils' sheet comes nearer because its radius is right, not because «two errors cancel» |
| F-11 | should-fix | `W/lab.py` part 1, both READMEs | the bench's balance cannot tell the loops from the sine, and nothing says so |
| F-12 | should-fix | `W/tests/test_s30_ampere_force.py` | 63 of 84 wrong Python codes pass without a build, most of them wrong readouts |
| F-13 | nit | `README.md`, Lab part 1 | «its force is −0.1 … −4.6 % of the straight wire's» |
| F-14 | nit | `W/viz.py`, «start», 6.0 s | the caption reports two times before they have passed on the picture |
| F-15 | nit | `README.ru.md` | the table of sizes calls the screen by another name |
| F-16 | nit | `final.md` §2 | the coil in a uniform field at 90°: 0.938, the world gives 0.936 |

## Findings

### F-1 (error): «to and fro» for a coil that does not move
**Where.** `W/worlds.py`, `CoilSimulation.frame`: `why = {…}.get(self.feed, T("does not run: to and fro"))`. The reason is
chosen by the feed alone.
**Evidence.** Explore «Coil between poles», the build, 1 A, the commutator with its brushes right or turned by 45°, both magnets
(4 of the 24 points): «Starts by itself from, friction 0.4 mN·m» is empty with the note «does not run: to and fro». The greatest
torque there is 0.385 mN·m (magnets 40 mm) and 0.278 mN·m (25 mm), below the friction of 0.4 mN·m. The coil moves from no angle,
neither to nor fro; the brushes are right and the mean torque is forward. A student who reads the note looks for the fault in
the commutator.
**Fix.** A reason of its own when the peak is below the friction («the friction is larger than the torque at every angle»), and
«to and fro» only for the brushes at 90°. A test for each reason.

### F-2 (error): the thin wire's «B at the wire's middle»
**Where.** `W/worlds.py`, `ForceSimulation`: `"B0": 1e3 * self.B0`, label «B at the wire's middle», also in Lab part 1's
readouts; `"Leff": S / B0`; `W/web/view.js`, the rectangle «the same area».
**Evidence.** Set-up «the thin 28 swg wire», 6 A out of the screen: the wire's middle stands 4.77 mm above the middle of the
gap. The field there is 59.84 mT; the readout says 63.29 mT, which is the field of the place it has left (and of 0 A). For the
thick wire at a height of 5 mm the same label gives the field at the wire (59.5 mT), so one label has two meanings on one bench.
The effective length follows: 41.9 mm shown, 44.3 mm with the field at the wire. The picture draws the profile along the bowed
wire, 59.84 mT high, and beside it a rectangle of «the same area» 59.84 mT × 41.9 mm = 2.51 mT·m; the area under the profile is
2.65.
**Fix.** The field at the wire's own middle for `B0` (then the effective length and the rectangle agree with the curve), or a
label that says «in the middle of the gap» together with a rectangle of that height.

### F-3 (should-fix): «Starts by itself from …°» where the motor does not run
**Where.** `W/engine/motor.py`, `dead_angle`: refuses only a mean torque that is not forward, not one below the friction.
`W/worlds.py`: `s1`, `s2`, `s4`. Both READMEs, §1: «the motor starts by itself only from 30°, 37° and 48° on».
**Evidence** (the world's own `run`, 2 s; my integration of J dω/dt, done for 3 A and the right brushes, agrees: against 0.4
mN·m from 90° it stops at 193°).

| commutator right, magnets 40 mm | mean torque, mN·m | friction | the screen | what happens |
|---|---|---|---|---|
| 1 A | 0.152 | 0.2 | from 56.4° | stops after 0.19–0.33 of a turn, from 57, 60, 75, 90° |
| 2 A | 0.303 | 0.4 | from 56.4° | the same |
| 3 A, brushes 45° | 0.387 | 0.4 | from 60.0° | stops after 0.28–0.48 of a turn |
| 3 A | 0.455 | 0.4 | from 47.7° | runs from 49, 60, 75°; let go at 90° it stops after 0.28 of a turn |

With the magnets at 25 mm the first two read 59.7° and behave alike; at 3 A and 0.4 mN·m that coil runs from 46° and stops from
60, 75 and 90°. With the brushes at 45° the same happens at 1 A and 0.2 and at 2 A and 0.4 mN·m. The label is true of the first
movement only, and the README says «the motor starts».
**Fix.** Let `run` decide (the mean torque alone does not: 0.455 is above 0.4) and say «moves, but stops»; in the README give
the third angle with the sentence that against 0.4 mN·m a coil let go at 90° does not get through the next dead point.

### F-4 (should-fix): «the speed does the opposite»
**Where.** `W/README.md`, «The current of steady motion depends on the weight and not on the voltage; the speed does the
opposite.»; `W/README.ru.md`, «скорость — наоборот».
**Evidence.** The opposite would be: on the voltage and not on the weight. On the motor's line ω = (V − R·I)/k, and I grows with
the weight. At 6 V the thread runs at 1.80 m/s with 20 g, 0.97 m/s with 100 g and 0.44 m/s with 150 g. The table of efficiencies
just above rests on this.
**Fix.** «the speed depends on both».

### F-5 (should-fix): the design's ∫B dl is not «an error in earlier»
**Where.** `final.md` §2 (first row, and «same cause» in two more), (s2), the text for the design's note.
**Evidence.** My finite volumes come from above, the engine's solver from below. 2×40 mm, mT·m: mine 2.8008, 2.7959, 2.7938
(cells of 1.5, 1, 0.75 mm); the engine's solver, integrated from its own solution, 2.7817 and 2.7841 (1.5, 1 mm). Both tend to
2.788 ± 0.003.

| ∫B dl, mT·m | 2×40 | 2×25 | 1×40 | 1×25 |
|---|---|---|---|---|
| the design | 2.788 | 2.071 | 1.311 | 1.002 |
| the world | 2.782 | 2.067 | 1.306 | 0.999 |
| both solvers extrapolated | 2.788 | 2.070 | 1.310 | 1.001 |

The world is the one that is 0.2–0.3 % low, for 2×40 a good third of it from the stored map (2.7817 where its solver has 2.7841;
in the middle 63.29 against 63.40 mT). The difference is harmless beside the balance's 2 %; the entry in the project's list of
errors is not, since it withdraws the better numbers. The entry for 3B's B_r stands: my solution tends to 1.11 T, so 1.12 is
nearer than 1.13.
**Fix.** Withdraw the tag for ∫B dl, the effective lengths and slope/L; say that both sets are known to 0.3 %.

### F-6 (should-fix): the «stored refinement»
**Where.** `final.md` §1.1 («a refinement (0.8 / 0.4 mm, growth 1.10) is stored and tested»), §8.4 («the stored refinement»),
and the text proposed for the rules («a finer solution stored beside them is a test»).
**Evidence.** `W/engine/table_data.py` holds one grid, `{"h": 0.001, "h_edge": 0.0005, "growth": 1.12, "box": 0.5}`. The test
beside it is `test_the_stored_fields_against_a_coarser_solve` (1.6 mm, to 1.5 %). The finer comparison is a log of one run,
outside the repository; nothing in the repository repeats it or fails when it is no longer true.
**Fix.** Store the refinement's few integrals (∫B dl, B₀, the coil's peak) with its grid and test against them, or say in all
three places that the finer solution was one run and give its numbers as such.

### F-7 (should-fix): the interpolation is not curl- and divergence-free
**Where.** `W/README.md` §2, «as a `FieldMap` with an exact curl- and divergence-free interpolation»; `W/README.ru.md` §2,
«ротор и дивергенция поля точно равны нулю».
**Evidence.** `K.yoke_map` builds `FieldMap(…, method="cubic")`, by its docstring «a tensor spline through the table», each
component by itself. At 3000 random points of each stored box, central differences: r.m.s. |div B| is 0.1–0.2 % of r.m.s. |∇B|
in the wire's boxes, 0.8 % in the coil's, 0.9 % in the loop's of 2×25 mm; the worst point has div B = 0.44 T/m where the
gradient reaches 15 T/m.
**Fix.** «a cubic spline of the components; its divergence is below 1 % of the gradient (r.m.s.)».

### F-8 (should-fix): Lab part 3 has a point on a knife's edge, and one sentence for eight motions
**Where.** `W/lab.py` part 3 (32 points), both READMEs: «Brushes turned by 90° drive it to and fro, by 180° the other way».
**Evidence.** (1) With the brushes turned by 45° the commutator's gap lies from 30° to 60° (45° ± the 15° of the dead arc,
itself assumed). Let go at 60.000° at rest the coil makes 6.53 turns in 0.6 s; at 59.999° it has no current and stands. The
bench's protractor for the brushes is good to ±1° («by hand to a degree»), so the result a student gets is the rounding of an
edge, and nothing says so. (2) Brushes at 180°: the coil runs the other way in three of the eight motions, from 90° and,
flicked, from 60°. At rest from 60° it swings back by 0.16 of a turn and stands; from 30° and 0° it does not move, flicked it
swings once and stands. Brushes at 90°, let go at 90° at rest: it does not move at all, for it stands in the gap.
**Fix.** Another angle in place of 60° (55° or 75°), or a sentence in the hint that 60° is the gap's edge at 45°; the
README's sentence with its angles.

### F-9 (should-fix): the coil's ends take a ninth, not an eighth
**Where.** `W/worlds.py` `COIL_APPROX` («they take about an eighth off the torque at 90°»), both READMEs («1/8»), `final.md` §2
and (s3) (12.5 % and 11.9 %), `test_the_coil_s_ends`, which pins the words.
**Evidence.** By my own I dl × B: of the net torque the sides give 1.125 and the ends −0.125 (magnets 40 mm; 25 mm: 1.118 and
−0.118). What is taken off is a share of what was there before: 0.125/1.125 = 11.1 %, and 10.6 %. The world's 12.5 % and 11.9 %
are the ends over the torque that is left.
**Fix.** «about a ninth», 11.1 and 10.6 %; or «the ends' torque is an eighth of what is left».

### F-10 (should-fix): Lab part 5's «two errors that cancel»
**Where.** Both READMEs, Lab part 5: «That the coils' sheet comes nearer rests on two errors that cancel (its radius, and the
field that falls off over the circle)».
**Evidence.** By my own coil field the middle's constant is 0.7442 mT/A. The coils' sheet gives 0.7433, 0.12 % low: +0.25 % in
e/m. The field's fall over the circles gives −1.0 %, and averaging e/m over north and south +0.34 %. The total is −0.43 %; with
the true constant it would be −0.68 %. The tube's sheet, 0.7559, is 1.6 % high: −3.1 %, and with the rest −3.7 %. So the coils'
sheet comes nearer because its constant is right to 0.12 %, while the tube's is wrong by 1.6 %; the error of the radius takes
off only a quarter of the field's fall.
**Fix.** Say that.

### F-11 (should-fix): the loops against the sine, by this balance
**Where.** `W/lab.py` part 1 (set-ups `l90`, `l30`, `s90`, `s30`; the column F/(I·L·sin)), both READMEs: «The loops divided by
the sine read 17 % too much at 30°».
**Evidence.** The lab's balance is good to ±0.035 g. At its greatest current, 6 A, the 2 cm loop at 30° reads 0.19 g, ± 18 %,
and the 1 cm loop 0.09 g, ± 39 %; at 1 A 0.03 and 0.01 g. The effect to be seen is 17 % (2 cm) and 4 % (1 cm). One reading at 6
A cannot show it, and the hint, the task sheet and the README do not say so. The README's 17 % is the 2 cm loop's; the 1 cm
loop's is 4 %.
**Fix.** Say in the hint that at 30° the balance is the limit and how many readings or turns it takes, or give the loop more
turns; in the README name the loop.

### F-12 (should-fix): the readouts are hardly tested without a build
**Where.** `W/tests/test_s30_ampere_force.py`; `worlds.py` and `lab.py` are the files hit.
**Evidence.** 84 mutants of my own, none from the author's list, one at a time in a copy, the 55 tests that need no build (table
below): 21 killed, 63 survived; one survivor (a text, «or so») changes no meaning. In the engine's modules 9 of 14 are killed,
of the captions' numbers in `viz.py` all five; of 44 changes in `worlds.py` between a computed value and the screen 3. Alive
are: the mean and the peak torque exchanged; the magnets' torque curve exchanged with the uniform field's; the start's motion
interpolated backwards between its steps; the efficiency's band upside down; the turn time of the electron halved; the thin
wire's temperature 20 K too high; the Earth's force with the wrong sign in the sensor; the loops of the lab turned to 60°
instead of 30°, and both of one side. Of the author's own 55 mutants, all killed, 40 are in the engine and 10 in `worlds.py` and
`lab.py`.
**Fix.** One table test over the presets: for each a point, its readouts' values from the engine's functions, and signs (`meas`,
`curve`, `bodies`); the lab's set-ups and columns from the README's numbers. Then these mutants again.

### F-13 (nit): −4.6 % «of the straight wire's»
`W/README.md`, Lab part 1: «its force is −0.1, −0.4, −1.0 and −4.6 % of the straight wire's». Read as written the force has
turned round. The Russian text is right. The four numbers are those of a force up; into the screen, down, the build has −0.2,
−0.7, −1.4 and −5.4 %. **Fix.** «differs from the straight wire's by … (force up; down by …)».

### F-14 (nit): the start's caption at 6.0 s
`W/viz.py`: «The first half turn took 134 ms, the first turn 204 ms». The recording is 50 times slower than the motion, so these
moments come at 6.7 and 10.2 s; the readouts beside the caption still say «not yet». **Fix.** «will take», or the caption later.

### F-15 (nit): a screen's name
`W/README.ru.md`, the table of sizes: «Подъём груза»; the page and the README's own heading say «Подъёмник».

### F-16 (nit): 0.938
`final.md` §2, «the same coil in a uniform field, 90°»: 0.938 mN·m. The world's `uniform` gives 0.936 (B₀ = 28.18 mT, the stored
map); 0.938 is with the solver's 28.23 mT. The README's 0.94 is right either way.

## What was computed again and agrees

| what | how | mine | the world |
|---|---|---|---|
| ∫B dl over the wire, 2×40, 2×25, 1×40, 1×25 mm | finite volumes, cells 0.75 mm | 2.794, 2.072, 1.314, 1.002 mT·m | 2.782, 2.067, 1.306, 0.999 |
| the wire 5 and 10 mm above the middle | the same | 2.638, 2.164 | 2.625, 2.150 |
| the loops at 30°, share of 90°, 2 and 1 cm | the same | 0.586, 0.521 | 0.587, 0.521 |
| the coil's torque at 90, 75, 60, 45, 30, 15°, mN·m | I dl × B on four sides of five layers | 1.159, 1.015, 0.689, 0.347, 0.105, 0.012 | 1.154, 1.009, 0.685, 0.343, 0.103, 0.012 |
| its mean; brushes turned by 45, 90, 180° | the same | 0.458; 0.850, 0, −1 | 0.455; 0.850, 0, −1 |
| starts by itself, 0.1, 0.2, 0.4 mN·m | the same | 29.6, 37.1, 47.6° | 29.7, 37.2, 47.7° |
| first half turn, first turn from 90° | J dω/dt, own step | 133.4, 202.4 ms | 134, 204 ms |
| the winding held still at 3 A | heat balance | 27.2 s to 70 °C | 27 s |
| hoist: 25 efficiencies, weights held, drum 9 and 5 mm | the motor's line from the sheet | all | the same as printed |
| the band at 4, 5, 6 V and 100 g | own enumeration of the rounded sheet, 81 shares of open loss | 7.2–21.4, 22.0–34.3, 31.9–42.7 % | 7–21, 22–34, 32–43 % |
| the lift at 6 V and 100 g | own integration | 0.956 s, 27.85 % | the same |
| two wires at 4, 5, 10, 20 mm, 20 A | quadrature over a wire of finite length | 5.92, 4.72, 2.32, 1.12 mN | the same |
| k by the four ways of Lab part 6 | my forces | 1.96, 1.13, 1.57, 1.88 | the same |
| the coils' constant | elliptic integrals | 0.7442 mT/A | 0.744 |
| the currents for the marks, three voltages, north and south | Runge–Kutta in the real field with the Earth's | 2.602, 1.946, 1.555 A … | the same to 1 mA |
| the circle closes from | the same | 1.13 A north, 1.18 A south, 139 mm | the same |
| e/m by the two sheets | the same | 1.693, 1.751 | the same |
| 3B's swing: B_r, 20 mm pole pieces | finite volumes | 1.11 T, 3.99 mN/A | 1.123 T, 3.99 |
| its rests at 0.5, 1, 2, 6 A | force against the thread's | 10.0, 13.5, 17.0, 23.6 mm | 10.1, 13.6, 17.0, 23.5 |
| the thin wire at 6 A, force up | heat balance, Galerkin beam | 83.5 K, 4.81 mm, −4.66 % | 81.8 K, 4.77 mm, −4.61 % |

Signs: I × B and the balance's reaction for both ways of the current; the coil's two sides at 60°; the electrons (up) against a
positive charge (down); the reversed current (into the glass) and one coil the wrong way round (almost straight); like currents
attract; the Earth's 0.1 mN on the lower wire (up for a current to the east). All right.

Clocks, from the built files: `swing` in real time, `start` 50 times slower, `sweep` in real time; in `start` the worlds change
at 13.0 and 17.0 s; the captions stand at their times. The sizes, points and counts in the READMEs and in `final.md` are those
of the build. The two READMEs carry the same numbers, section by section. The log of the refinement supports the percentages in
`final.md` §1.1.

Shared code: `LabSupply.display`, 176 readings of four supplies before and after: only `ld_726890` differs (an error where there
was none, 0.2 % + 0.3 A), as intended. In `schematic.js`, `values: false` for a section conductor and a loop from above is used
by no other world, and `hh = Math.max(1, …)` changes only parts shorter than 6 px. The world's tests in my copy: 55 passed, 13
skipped without a build.

## Mutants

Tests without a build; a mutant counts as killed when a test fails.

| group | mutants | killed | what survived |
|---|---|---|---|
| the wire on the balance (`worlds.py`) | 14 | 1 | effective length × 0.98; the loop's share against the wrong loop; cos for sin; +20 K; the lost force's sign; the profile halved; the turn curve as a sine; the profile along the straight wire; the wire's height; the magnets' sense, gap and the arrow's scale (drawing data); the force at the wire's height |
| the coil | 6 | 0 | mean and peak; the uniform torque's sign; the two curves; 50 °C for 70; two starts exchanged; the reason at 90° |
| the start | 5 | 0 | turns from 0° instead of the release; the speed's unit; the half turn shown before it happens; interpolation; the torque's sign |
| the hoist | 7 | 0 | speed ÷ 10; both bands upside down; the drum's and the weight's sense; efficiency as a fraction; the wrong band drawn |
| the beam | 6 | 1 | half a turn time; the field without the Earth's; north and south; the coil's radius drawn; the sign of «off» |
| two wires, the swing | 6 | 1 | B × 2; F(I₁, I₁); the Earth's sign in the sensor; the swing's field and arrow |
| numbers in the drawer's texts | 5 | 1 | 20° for 15°; 160 mm for 150; 4570 for 4750 turns a minute; 30 cm for 20 |
| the labs | 13 | 3 | k's column ÷ 10; 10 K for 20; 60° for 30°; one loop for two; three instruments' errors or their texts; the reference's B at the wrong height; the task's 10 A for 20 A; a text (no change of meaning) |
| `viz.py` | 8 | 5 | the start 2 times faster than said; two angles exchanged; «up» for «down» in a caption |
| the engine | 14 | 9 | the length of the leads that warm with the winding; one weight's composition; the speed without the radius; where the opposed beam passes; the swing's rise time |

The 13 tests on the last build pass (I ran them); whether they would kill more of these after a new build was not tried. By
reading, the force at the wire's height would fall there, for the lab's slopes at 5 and 10 mm are compared.

## Not checked

* The screens, the drawings, the phone, the browser tests, live runs, the style of the Russian texts: the other half.
* The makers' documents themselves: quotations were not compared with the downloads. PHYWE's «otherwise the weight plate is
  pulled up too quickly» is not in the step's own list of checked quotations.
* The engine steps under this world (E-MAG, E-LOR, F-S6), the engine's whole suite, the other worlds' tests, the site's build
  and its check, the Node tests.
* The Python mutants against a build; the drawing mutants.
* The field lines drawn in the sections; the 87V's accuracy figures against its manual.
