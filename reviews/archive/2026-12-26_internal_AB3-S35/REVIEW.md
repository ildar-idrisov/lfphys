# Review of AB3's school world `s35_refraction` (S35: refraction, total internal reflection, the light guide)

**Status: awaiting processing.** Internal review by a subagent (Claude) that wrote none of the reviewed code; begun and delivered
2026-12-26. Rules: `../README.md`. Not processed, not archived by the reviewer; no `RESPONSE.md`.

## Scope

Only the difference between the step's base and its snapshot: the new world `visualizations/s35_refraction/` (below: `W/`), the
shared `visualizations/server/lfviz/optical_disc.py` taken out of S34, and the registry entries (`plan.py`, `pages.yml`, both
top READMEs, `news.json`, `related` of five worlds, three test files, the poster). Against: the design
`lfphys/sources/explore_AB3_2026-12-25_design.md`, Part A, and the step's own report. No file of `lfphys/` changed.

Not reviewed: the design itself, the engine step E-OPT, the older code of the changed files. What else was not checked: at the end.

Environment: the project's Docker image, numpy 2.4.6; Playwright 1.58.2, Chromium. The scripts named below and their outputs are
kept outside the repository, in the step's folder `review/`.

## Summary

The optics holds. Snell's and Fresnel's numbers at every face, the labs' tables with their misses and averages, the images in
water, the bar's shares, all 120 losses of the bend and the straight fibre agree with my own programs, which import nothing of
the project. What does not hold: the arrival times in the bar (a wrong sign), one sentence about the bar in water, and one label
on the disc just before the critical angle. The tests hold the engine's numbers well, the readouts' wiring partly, the drawing
hardly.

**Three errors, four should-fix, six nits.**

| # | severity | where | finding |
|---|---|---|---|
| F-1 | error | `W/engine/bar.py` `point`, `W/worlds.py`, `W/viz.py`, both READMEs, two tests | the light's arrival times have the wrong sign of the wavefront term: 1.33–1.37 ns, not 1.35–1.39; the pulse's spread at an angle is wrong by up to 57 % |
| F-2 | error | `W/viz.py` caption 17.0 s, `W/worlds.py`, READMEs, `ru.json` | "at the first bend most of the light … goes out" is false at the angle shown: 40 % at the first bend, 48 % at the second |
| F-3 | error | `W/web/view.js` `sentBack` | just before the critical angle the refracted light itself is labelled «sent back by the round face», also at a caption's moment in Watch |
| F-4 | should-fix | `W/web/view.js` `drawFibre` | at the fibre's end the picture shows light bending away from the normal on entering the plastic |
| F-5 | should-fix | `W/worlds.py` `MEAS_GUIDE` | one readout, «The end of a short flash arrives later by», is two different quantities for the bar and for the fibre |
| F-6 | should-fix | `W/tests/s35_screens.mjs` | 32 of 35 wrong drawings pass |
| F-7 | should-fix | `W/tests/test_s35_refraction.py` | 17 of 55 wrong Python codes pass, among them the lab's formulas and six readouts |
| F-8 | nit | READMEs | images at 45°: the axis has no 45° |
| F-9 | nit | `W/viz.py` caption 19.8 s | "66 %" beside a readout of 60.9 % |
| F-10 | nit | READMEs, Lab 1 | "an edge: 1.515 or 1.467", but only one edge has an instrument |
| F-11 | nit | `W/viz.py`, «Plate and prism» | the axis says the piece turns, the picture turns the light |
| F-12 | nit | `ru.json`, `README.ru.md` | Russian wording; screens' names differ between the page and the README's table |
| F-13 | nit | `W/web/view.js` | phone: «предел изготовителя» is cut off, the dashed curves have no legend |

## Findings

### F-1 (error): the arrival times in the bar have the wrong sign of the wavefront term
**Where.** `W/engine/bar.py`, `point`: `t = r.gpl0[k] - (P · D)`. The rays start at P = (0, 0, z) − 5 mm·D; the plane wave passes such a
point at P·D (= z sin θ − 5 mm) relative to the middle of the end, so the arrival is `gpl0 + P · D`. Then `W/worlds.py`
`FlashSimulation._arrival` and `after_header` take 5 mm off once where the wrong sign had added them twice.
**Evidence** (`c_bar.py`: my own 2-D tracer; `right_sign.py`: the world's own trace with the sign changed in a copy; both give the same
values to the last digit below; the minus sign in my program gives the world's values).

| the bar in the air at 0° | the world | right |
|---|---|---|
| wall to wall, 5–95 % of the light | 1.35–1.39 ns | **1.335–1.372 ns** |
| longer than along the axis (1.274 ns) | 6–9 % | **5–8 %** |

| spread, ps (Explore «Light guide», whole end) | 5° | 10° | 20° | 30° | 45° | 60° |
|---|---|---|---|---|---|---|
| air: the world | 31.3 | 20.8 | 32.1 | 125.5 | 236.4 | 183.3 |
| air: right | 29.0 | 30.8 | 41.2 | 79.8 | 198.4 | 159.4 |
| water: the world | 21.0 | 20.1 | 222.5 | 225.8 | 208.5 | 47.7 |
| water: right | 23.5 | 29.0 | 237.3 | 238.0 | 260.0 | 39.0 |

At 0° the spread is right (37.5 and 21.7 ps): there the term is the same for all rays. The recording contradicts its own caption: on the
picture's clock the 11 drawn rays reach the far end at 1.335–1.381 ns, the label «out of the far end» comes at 1.389 ns.
Touched: the caption at 11.1 s (EN, RU), `viz.FACTS` `early_ns`, `late_ns`, the check's note «6–9 % farther», both READMEs, `arrives` in the
recording. `test_the_flash_s_front` (12 mm + 1.389 ns) and `test_the_captions_numbers` pin the wrong value: they are the only two that
fail when the sign is put right. No test reads `spread`.
**Fix.** `+` in `point`; no `B.BEFORE` in `_arrival` and in `after_header` (`FLASH_BEFORE + late`); the numbers 1.33–1.37 ns and 5–8 %;
the flash and the guide's points built again. A test: at 20–45° the spread against a direct count from the wavefront, and light through a
straight bar at an angle against n_g L / cos θ'.

### F-2 (error): "at the first bend most of the light … goes out" is not so in the recording
**Where.** `W/viz.py`, caption at 17.0 s ("at the first bend most of the light meets the wall more steeply and goes out"); `W/worlds.py`,
`BarSimulation.header` ("most of the light leaves the bar at the first bend, and some comes back into it further on"); `W/README.md` line 34,
`W/README.ru.md`; `W/locales/ru.json` lines 31, 190; the design's line 171.
**Evidence** (`c_where.py` my tracer, `c_where_engine.py` the world's own trace), water, share of the light sent in:

| | leaves at the first bend | at the second |
|---|---|---|
| 0°, whole end (the recording): mine / the world's | **39.6 / 39.7 %** | **47.6 / 47.9 %** |
| 0°, 2 mm of light: mine / the world's | 6.2 / 6.6 % | 58.0 / 58.6 % |
| 20°, whole end: mine / the world's | 85.9 / 86.1 % | 2.1 / 2.2 % |

At 0° 47 % of the light meets the wall of the first bend more steeply than the critical angle (63.29°). At 0° nothing comes back into the bar
from the water. The text is true of light at 20°, and it stands over all angles of both water benches.
**Fix.** For the caption: "at the two bends almost all of the light meets the wall more steeply and goes out: 40 % at the first, 48 % at the
second". For the header: "the light leaves the bar at the bends; at larger angles some comes back into it further on". A test of the two
shares.

### F-3 (error): the refracted light is labelled «sent back by the round face» just before the critical angle
**Where.** `W/web/view.js`, `sentBack`: a beam counts as the refracted light if all its ends lie within `half + 1°` of `at[q].mid`. `mid` is the
light's weighted middle, not the middle of [lo, hi]. Near the critical angle the colours spread unevenly, the faint end lies farther from
`mid` than half the stretch, and the refracted beam itself passes for a beam "that is neither".
**Evidence** (`sentback.py`: the function ported and run over every built position; checked in the pictures, EN and RU, 1280 and 390):
* Watch «The disc turns»: 33 frames between 40.76° and 41.8°, among them the moment of the caption at 19.8 s;
* «On the disc», out of the block: acrylic, lamp 41.1, 41.2, 41.3, 41.8°, laser 41.9°; crown, lamp 40.3, 40.4, 40.6°, laser 41.1°; water,
  lamp 47.6, 47.7, 47.8, 48.1°;
* Lab 3: acrylic ±41.2, ±41.3, ±41.8° (lamp), ±41.9° (laser); the exam block ±41.7° (laser); water ±47.6, ±47.7° (lamp); 1 mm off −41.4,
  41.5, 41.6, −41.6, 41.6, 42.3, 47.7–48.1°; Lab 1, round side, 2 mm off, −40°.

These are the positions the lesson is about: the last refracted light, which the student is told to look for, carries another ray's name.
**Fix.** Test the ends against [lo, hi] with a margin, or send with each way whether it crossed the flat face once. A check in
`s35_screens.mjs`: the labelled beam never lies on the coloured refracted stretch.

### F-4 (should-fix): the straight fibre's picture shows the refraction at its end the wrong way
**Where.** `W/web/view.js`, `drawFibre`: the light before the end and the acceptance cone stand at their true angle; inside the fibre the width is
stretched 3.2 times (1280 px), 5.6 times (phone), 9.2 times (Lab 4 on the phone).
**Evidence.** The angle drawn inside is atan(stretch · tan θ'). Light at 30° outside goes on at 49° in the picture, at 40° at 57° (phone: 70°); in
the lab on the phone 35.5° goes on at 76°. Truly it is 19.6° for 30°. So on entering the plastic the light seems to turn away from the normal,
in the world whose first lesson is the opposite. The label says only that the width is drawn wider.
**Fix.** Stretch the light and the cone before the end in the same way, or write at the picture "before the end the angle is true, inside the
fibre the width is stretched".

### F-5 (should-fix): one readout, two quantities
**Where.** `W/worlds.py`, `MEAS_GUIDE` `spread`, «The end of a short flash arrives later by», used by `BarSimulation` and by the straight fibre.
**Evidence.** For the bar it is the time between 5 % and 95 % of the light that came in at one angle. For the fibre it is the delay of light at θ
against light along the axis: 138 ps at 20°, 310.1 ps at 30°, 685.6 ps at 45° for 1 m (right numbers). But a flash of parallel light at 30° does
not end 310 ps later: all of it is late by 310 ps. On one screen, switching bar to fibre changes the meaning, and no text says so.
**Fix.** An own readout for the fibre, "later than light along the axis by", or a note with the definition at each.

### F-6 (should-fix): the browser test does not hold the drawing
**Where.** `W/tests/s35_screens.mjs`.
**Evidence** (`draw_mutants.mjs`: one edit of `view.js` each, served to the test, 1280x800, EN; two of the survivors looked at in pictures to be sure
that the edited file was drawn). **3 of 35 killed.** Among the 32 that pass:
* the disc: the scale's numerals read 90° − α (this is Lab 1's and Lab 3's instrument); the critical mark on the wrong side; the shares of the
  refracted and the reflected light swapped; the normal drawn along the face; the block mirrored;
* plate, prism: the normal elsewhere; the share labels 100 − share;
* water: the eye looks away; the refracted ray at the angle of incidence; the reflected ray on the incident one; the names of the two images
  swapped;
* the guide: the bar upside down; water and air swapped; the cone inside the fibre; the light from the wrong side; the chart plotting the lost
  light; the chart's cursor at half the angle;
* the bend: launches' names swapped; "air" and "jacket" swapped; the colours of lost and kept light swapped; half the turn drawn;
* Lab 2: the turned and the moved block drawn the other way; the α arc and the γ label.

The step's report has 39 of 39 killed: its mutants follow what the test looks at.
**Fix.** Check at least: a numeral's place against its angle, the block's side, the normal, each share label against its ray, the eye and the
reflected ray, the cone's side, each chart's data against the frames.

### F-7 (should-fix): holes in the Python tests
**Where.** `W/tests/test_s35_refraction.py`.
**Evidence** (`mutants.py`: 55 edits, the whole file without a build, i.e. 59 tests run and 13 «built» ones skipped). **38 killed, 17 survived:**

| what passes when wrong | |
|---|---|
| lab formulas (`lab.py`) | n by the shift; light in dB; sin γ from the face; the ±2° of the turned outline's sign |
| readouts (`worlds.py`) | the fibre's delay not relative to the axis (5000 ps more); `P_rel`; the prism's «turned by»; the depths of the two images swapped; the bend's kept and lost light swapped; Lab 1's near and far edge swapped |
| engine | `set_on_scale` on the wrong side (180° − α: the test takes only its sine); the retro prism's smaller angle of incidence; the plate's «Reflected by the second face» always empty; the bar's mean number of reflections + 1; the eye under water at 200 mm while the text says 300; the fibre's stretch twice as large |
| harmless | the sign of the retro prism's turn (a convention) |

By reading: after a rebuild the built tests or the browser test would find the two edges, the bend's swap and the two depths; the others nothing
finds. The formulas themselves are right: I ran the labs' tables in the browser, and the values agree with the READMEs'.
**Fix.** One test that runs each part's `expr` over its built points and compares the slope or the mean with the README; asserts on the readouts
named above.

### F-8 (nit): images at 45°
**Where.** `W/README.md` line 59, `W/README.ru.md`: 62.6 / 43.5 / 19 mm in water, 26.3 / 16.8 mm under glass "at 45°". The numbers are right (mine:
the same), but the axis goes in steps of 2°; at 46° the screen shows 61.9 / 42.1 / 20.5. **Fix.** 45° among the positions, or the numbers of 46°.

### F-9 (nit): "66 %" beside 60.9 %
**Where.** Caption at 19.8 s: "A single parallel ray still sends out 66 % of its light one degree before the critical angle". The readout at that
moment (41.12°) says 60.9 %: the lamp's white light, and less the round face's reflection. The README says what 66 % is a share of ("of the
light that reached the flat face"), the caption does not. **Fix.** "of the light that reaches the flat face", or the readout's own number.

### F-10 (nit): the edge that cannot be read
**Where.** `W/README.md` line 104: "an edge of the light instead of its middle: 1.515 or 1.467". The bench has an instrument for the edge nearer the
normal only (`lab.py`, `reads: refr_near`), so 1.467 cannot be had in the lab. **Fix.** The second edge as an instrument, or a note.

### F-11 (nit): what turns
**Where.** «Plate and prism»: the axis reads "Turned by 60°", while the drawing keeps the block still and turns the light, next to the readout "The light
turned by 0.000°". With the retro prism in water "The light turned by 180°" stands beside a share under 0.1 %. **Fix.** "Angle of incidence" for the
plate; no value for the turn when almost nothing goes that way.

### F-12 (nit): Russian texts
* «Зеркало из чистого алюминия» (also `README.ru.md` line 53): "bare" is «без покрытия»; «чистый» reads as pure.
* «замкнутая формула» for "closed form": «формула в явном виде» or just «формула».
* «свет, оставленный сердцевиной при 0°»: «свет, прошедший сердцевину при 0°».
* `README.ru.md`: «прямая призма» for a prism that is not turned reads as a right prism; «30° витка стоят дороже 90°» is a calque.
* The screens are named «Призма», «Под водой», «Изгиб», the README's table says «Пластина и призма», «В воду и в стекло», «Изогнутое волокно».
  «Призма» opens with a plate, «Под водой» also holds the mark under glass.

### F-13 (nit): the phone
* «Изгиб», R = 25 mm, 390 px, RU: «предел изготовителя» runs out of the coil's panel (`drawBend`, `put(… "the maker's limit" …)`).
* The dashed curves (the other limit) have no legend in the chart at 390 px.
* Watch, flash: the clock says 1.443 ns, the picture 1.40 ns (counted from the near end); neither says from where it counts.

## Confirmed by my own programs (nothing of the project imported unless said)

* **Media.** Refractive indices relative to air and critical angles at 435.8, 587.6, 635 and 650 nm: water 48.258–48.697°, acrylic
  41.705–42.153°, N-BK7 40.921–41.327°.
* **Fresnel.** Acrylic 3.88 / 4.89 / 8.76 / 25.1 / 38.6 %; at 60° s 17.34, p 0.19 %.
* **Lab 1.** 1.4907; the light 1, 2, 5 mm off: 1.480, 1.470, 1.444 on one side and 1.501, 1.512, 1.540 on the other, so the signs and the
  averages (1.4907 to the fourth digit) hold; read on the scale 1.468 / 1.446 / 1.3835 and 1.513 / 1.535 / 1.598; edges 1.515 / 1.467; the round
  side 1/n; both reading errors.
* **Lab 2.** Every wrong outline: 0.5 and 1 mm wide, ±2° turned, moved, both glasses.
* **Lab 3.** All 1 % angles, their bands, the 1 mm misses and the mean of the two sides; the light sent back by the round face.
* **Water and glass.** Both images at 0, 45, 46, 60 and 80°, side by side and one above the other; the window 48.607°; 30.0 % at 48.5°.
* **Plate and prism.** Shifts, shares, 90° and 180°; aluminium 90.33 %.
* **The bar.** Shares in air 92.39 / 73.22 / 81.49 %, in water 8.49 / 18.75 / 6.64 % (at 20° 7.76 of it all the way inside, 10.99 come back);
  mean reflections; the radii that keep all light, 50.75 and 177.4 mm; the axis 252.61 mm and 1.274 ns; the assumed arcs of 60–120 mm.
* **The bend.** My own Monte Carlo in C on tori, 100 000 rays a case: all 120 losses (4 radii, jacket and bare, 5 turns, 3 launches) within 1.7
  standard errors, among them the unexpected one: at 3 mm bare 30° of turn cost more (2.78 dB) than 90° (1.84 dB).
* **Lab 4.** Half the light at 31.92°, 31.11° for 50 m, 30.11° for the spot; the ends 7.6 %, 343 dB/km from them; ±307 / 34.1 / 6.3 dB/km.
* **The recordings' clocks.** «The disc turns»: every caption at its moment; the refracted light is gone from 23.35 s, 42.54°. The flash: F-1.
* **READMEs.** All 46 paragraphs carry the same numbers in EN and RU (compared by a script).
* **S34.** `rim_angle` old against new: 0 different bits over 200 000 random lines. The registry's difference read: nothing wrong found.

## Pictures and controls

448 pictures: every screen and lab part, 1280x800 and 390x844, light and dark, EN and RU. Read as a student and as a teacher: EN light 1280
nearly all, RU light 390 all, of the others a selection. Beside F-3, F-4, F-11 and F-13: the sides of the normal, the directions and the numbers
agree with the readouts. No page error, no console error. Every value of every control and every overlay changes the picture (EN, 1280). The
student's own tables in the browser, read to 1° and 1 mm, give 1.488 ± 0.008 (Lab 1) and 1.508 ± 0.014 (Lab 2), with the misses where the READMEs
put them.

## Not checked

* «Compute live» in the browser; the printed task sheet; the player and the built site; whether changed `related` lists make other worlds' builds
  stale.
* The control run in RU; the drawing's mutants at 390 px and in RU; the Python mutants with a build made again for each (the 13 «built» tests were
  skipped).
* The sources behind assumed values: Losada et al.'s plot, the makers' sheets of the lab sets and of the fibre.
* Not each of the 448 pictures singly.
* The step's CPU times and sizes: taken from its log.

## Verdict

Not acceptable as it stands: F-1, F-2 and F-3 put wrong statements on the screen. All three are small to put right; F-1 needs the flash and the
light guide's points built again. The physics under them is sound and independently confirmed.

## Files under review (sha256, first 12 digits)

`engine/bar.py` d0b243d47d0a · `engine/disc.py` 555b31cd190c · `engine/fibre.py` 2e5301926ccd · `engine/glass.py` a63fcec7a450 · `engine/kit.py`
d8b1104bfc9f · `engine/water.py` 086ec69eea08 · `lab.py` c1a678e8f4bc · `locales/ru.json` 3dcd093c29ce · `README.md` 191382fc1418 ·
`README.ru.md` 30735ab5e6cb · `tests/s35_screens.mjs` 6af6b7895424 · `tests/test_s35_refraction.py` 93b066f48db7 · `viz.py` 896eedbbbdf5 ·
`web/view.js` ec17aeaf1678 · `worlds.py` 90ad2047f156 · `server/lfviz/optical_disc.py` 9f3b0d82d40d
