# Response to the review AB3-S35: the school world `s35_refraction`

**Processed 2026-12-26/27** by a subagent (Claude) that wrote neither the review nor the world (`../README.md`, rule 1 for responding).
Worked in the step's snapshot; the integrator merges it, archives this folder and makes the registry's row. The review's text is
unchanged. `W/` below is `visualizations/s35_refraction/`. Scripts and outputs of the processing are kept outside the repository, in the
step's folder (`proc/`, `out/`).

**Decisions: all 13 findings confirmed and fixed; nothing rejected or deferred.** In two of them the review's own proposal was not taken
as written, with the reason (F-2's header, F-12's names). No file of `lfphys/` changed. Seven more defects were found here (P-1 to P-7): five fixed (one of them, P-7, by a small change of
the player), two in shared code left open for the integrator; and one statement of `final.md` corrected (every world's build becomes stale, not five).

Corrections tagged [error in earlier]: F-1, F-2, F-3, F-5, F-9, F-10, and P-1, P-3, P-7.

## The findings

### F-1 (error): the arrival times in the bar: **fixed** [error in earlier]
**Checked.** In a straight bar the closed form is known: light at θ outside needs the group path n_g L / cos θ′ along the bar, whatever the point it
enters at. With `+ P · D` the trace meets it at every angle, with the old minus it misses it by 10–24 mm of path. So the reviewer is right, and the
world's own trace with the sign put right gives the review's table to the last digit.
**Changed.** `W/engine/bar.py` `point` (the sign; what the time counts from is said), `W/worlds.py` (the correction by `B.BEFORE` that hid it is gone from
`_arrival` and from the flash's `arrives`), `W/viz.py` (`FACTS`, the caption at 11.1 s, the check's note), READMEs, EN and RU.

| | before | now |
|---|---|---|
| wall to wall, 5–95 % of the light, 0°, air | 1.35–1.39 ns | **1.33–1.37 ns** (1.335–1.372) |
| longer than along the axis (1.274 ns) | 6–9 % | **5–8 %** |
| spread in the air at 0 / 10 / 20 / 30 / 45 / 60° | 37.5 / 20.8 / 32.1 / 125.5 / 236.4 / 183.3 ps | **37.5 / 30.8 / 41.2 / 79.8 / 198.4 / 159.4 ps** |
| in water | 21.7 / 20.1 / 222.5 / 225.8 / 208.5 / 47.7 ps | **21.7 / 29.0 / 237.3 / 238.0 / 260.0 / 39.0 ps** |

**Tests.** `test_the_arrival_times_in_a_straight_bar` (the closed form at five angles, both surroundings), `test_the_flash_s_spread_in_the_bar` (the spreads, and
that no light is faster than along the axis), `test_the_flash_s_front`, `test_the_captions_numbers`; the browser test reads the flash's clock against the light's
front in the pixels. The old sign and no term at all are both killed.

### F-2 (error): "at the first bend most of the light goes out": **fixed** [error in earlier]
**Checked.** 39.7 % at the first bend, 47.8 % at the second (0°, whole end, water).
**Not taken as proposed.** The review's header "the light leaves the bar at the bends" would again be wrong for a part of the screen: beyond 42° (the largest
angle a straight bar in water keeps) the light leaves before the first bend, 63.8 % of it at 45° and 88.9 % at 60°. The header now says: "most of the light goes out
through the sides: up to 42° in the two bends, at larger angles before the first one already", the angle from the engine's `acceptance`.
**Changed.** The caption at 17.0 s ("… 40 % of it at the first, 48 % at the second"), the header, both READMEs, `ru.json`; the design's line 171 by the note in
`final.md`. **Test.** `test_where_the_light_leaves_the_bar_in_water` (the shares by the place where a ray leaves, at 0, 20, 45 and 60°; the caption's numbers).

### F-3 (error): the refracted light named «sent back by the round face»: **fixed** [error in earlier]
**Checked** at the positions named; the label stood on the refracted light. **Changed.** The run now says of every drawn way what its light is
(`W/engine/disc.py`: refracted, reflected, sent back by the round face; `kit.Drawn` refuses two kinds on one way), the second of the review's two ways, and the view no longer
guesses from angles. With that the comparison with the coloured stretches had no effect left (tried over every position of the disc, of Lab 1 and Lab 3 and every frame of
Watch: not one name changes), so it was taken out. **Tests.** `test_every_drawn_way_says_what_its_light_is`; the browser test looks at the positions just before the critical
angle of every block, way and light, and at Watch: the name never lies on the refracted light's side.

### F-4 (should-fix): the fibre's picture bends the light the wrong way: **fixed**
**Changed.** The first 8 mm (5 mm on a phone) of the fibre drawn **to scale**, in place of 20 mm with the width stretched: before the end and inside every angle is
the true one. **Test.** From the pixels: outside the light comes at θ, in the core it runs at Snell's angle, the cone lies before the end.

### F-5 (should-fix): one readout, two quantities: **fixed** [error in earlier]
The bar: "A short flash comes out spread over", with its definition (from 5 % to 95 % of the light at the one angle set) in the drawer. The fibre: "Later than light along the axis
by", with the sentence that light at one angle comes out all at once and that a flash filling every angle up to 30° would come out spread over 310 ps per metre.
**Test.** `test_the_straight_fibre_and_the_ways_of_part_4`, `test_the_flash_s_spread_in_the_bar`.

### F-6 (should-fix): the browser test does not hold the drawing: **fixed**
`W/tests/s35_screens.mjs` now reads the canvas's pixels: "the picture is the reading's …", a check of its own for every screen (its header lists what each looks at). It
also looks at more positions. **The review's 35 drawing mutants: 35 of 35 killed** at 1280x800 in EN (3 before). In RU at 390x844 34 of 35: the disc has no chart at that size, so
the mutant that exchanges the chart's two curves draws nothing wrong there (that run was on build 20, before the last small changes of the view). With the author's 39 (one adapted to the
changed line; one replaced, its line is gone) and 14 of the processing's own: **88 of 88 killed** on the final build. Writing these checks found P-2.

### F-7 (should-fix): holes in the Python tests: **fixed**
New: `test_the_lab_s_own_formulas` (every part's `expr` over its own rows: the slope or the mean against the READMEs), `test_the_readings_of_a_misplaced_light_on_the_scale`,
`test_the_readings_of_the_two_prisms`, `test_the_readings_of_the_images`, `test_the_plate_s_second_face`; asserts added to the bar's, the fibre's and the bend's. **All 55
mutants of the review are killed, without a build** (38 before), the retro prism's sign among them, and so are 21 of the processing's own.

### F-8 (nit): images at 45°: **fixed**
45° is among the positions looking down; the numbers of the READMEs stay. A built test reads them at that position.

### F-9 (nit): "66 %" beside 60.9 %: **fixed** [error in earlier]
The caption: "Of a parallel ray the flat face still lets out 66 % at 1° before the critical angle, 30 % at 0.1° before it." The first wording tried was longer and covered a label in RU
at 1280 px; the browser test found it.

### F-10 (nit): the edge that cannot be read: **fixed** [error in earlier]
Lab 1 has the second edge as an instrument («Scale: the refracted light's other edge»), its column γ and sin γ. The slope by it is 1.467, as the README says. Test: `test_the_lab_s_own_formulas`.

### F-11 (nit): what turns: **fixed**
The axis and the readout: "Angle of incidence (on the first face)". "The light turned by" has no value, and says why, when less than 0.1 % goes that way (the retro prism in water).

### F-12 (nit): Russian texts: **fixed**
«Алюминиевое зеркало без покрытия», «формула» or «формула в явном виде», «свет, прошедший сердцевину при 0°», «неповёрнутая призма», «изгиб на 30° забирает больше света, чем изгиб на 90°». The names
of the screens: the page's short ones are kept, since «Пластина и призма» and the like do not fit the folding list on a phone (measured), and the README's table now uses the page's names.

### F-13 (nit): the phone: **fixed**
«ещё допустимо» in place of «предел изготовителя»; the dashed curves have their legend in a line of its own; the clock says "ns from the near end", and the picture's label
and the clock now agree (F-1's sign had parted them).

## Found by the processing

* **P-1** [error in earlier] **the measured points' error.** Losada et al. (2016), Fig. 7, was looked at pixel by pixel (101 pixels to 1 dB): the values 1.95 / 1.08 / 0.28 / 0.06 dB hold
  to 0.01 dB, but the figure shows its own standard deviations as bars, **±0.28, ±0.16 and ±0.10 dB** at 3, 6 and 13 mm. The world (and the design) stood them at ±0.05 dB, an
  error of reading. Now the paper's are drawn, read and written; at 25 mm no bar stands out of the marker and ±0.05 dB is taken, which is said. What follows: a fibre «bare in the
  bend» lies within two standard deviations of every point for both wide launches (even 1.0 / 0.3 / 0.5 / 1.4, 30° 0.0 / 1.8 / 1.5 / 0.6 at 3 / 6 / 13 / 25 mm). Still a hypothesis: the
  paper gives neither the launch nor the surroundings, and its loss against the light's angle is not reproduced.
* **P-2** **the eye above the water left the picture** at 80°. Fixed; the browser test looks at the eye at every position it visits.
* **P-3** **«Compute live» of the bend showed an empty chart**: the curves were sent, but their axis was taken from the atlas. The bench now carries its angles. The browser test starts a
  live run and looks for the curve.
* **P-4** the label «±30.0° is guided» lay on the rays on a phone: it has its dark ground now.
* **P-7** [error in earlier] **Lab part 3 laid a straight line through the light against the angle.** Its plot names no fit (nothing linear is there), and the player then fell back on
  `line`: after three measurements it drew one and wrote "a = 90.0 ± 1.4, b = −3.33 ± 0.11", beside an empty list of fits. Neither the step nor the review saw it. Fixed in
  `player/js/lab.js` (five places, the difference is in `final.md` §6): a plot that names no fit gets none, no list and no text. It reaches this part only: the other 72 lab parts of the 43
  worlds name a fit. `s35_screens.mjs` measures four times in every part and looks for a fit where one is named and for none here; it fails with the player as it was.
* **P-5** (shared, **open**) **a task sheet printed from a window narrower than 600 px**: the player's `worksheet.js` lays out its hidden copy by the phone's one-column rule, finds that a wide
  table fits, and the print, 186 mm wide, then runs the table over the plot frame (parts 1–3 of this world, EN and RU). From a wide window all is right. One line in
  `PRINT_RULES` puts it right (tried on this world): `${S} .mgrid { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }` before the `.stack` line.
* **P-6** (shared, **open**) **the task sheet writes the error's reason twice** for an instrument with `sigma` and `error_note` (here part 4's "±5 % of the reading …"): `instrumentText` gives it
  already, `worksheet.js` line 181 adds it again; `instr.sigma ||` there is one too many.

## What the review left unchecked, taken over

| | |
|---|---|
| «Compute live» in the browser | from all six screens and the four lab parts, EN at both sizes and RU at 1280 px: the run opens, draws the world's view, plays, no page error, every check holds. P-3 (`s35_screens.mjs` starts one on the final build) |
| the task sheet | read in EN and RU, on the screen and as an A4 PDF. P-5, P-6 |
| player and built site | `demo_screens.mjs`, `site/build.py`, `site/check.py` (below) |
| `related` and other worlds' builds | **confirmed, and more than those five: all 42 other worlds' builds become stale.** A world's key covers the whole `server/lfviz` package, and `optical_disc.py` is new in it (compared key by key). AB3's engine steps change every key anyway: one recording of all worlds after the last merge |
| controls and drawing mutants at 390 px and in RU | done (F-6; `s35_screens.mjs` and `demo_screens.mjs` in RU at both sizes) |
| Python mutants with a build made again for each | not needed: every one is killed without a build |
| Losada et al.'s plot | P-1 |
| the makers' sheets | read again from the design's copies: the fibre (n 1.49, NA 0.5, core 980 µm, cladding 1000 µm, at most 200 dB/km, no bend under 25 mm), the disc 250 mm and its half-cylinder 90 mm, 635 nm, the water cell's radius 30 mm, the prism's 40 mm legs, the glass block 75 × 50 mm: as the world says |
| CPU time and size | measured on the final build (below) |
| the design, E-OPT | outside the difference, not reviewed here either |

## Checks on the final build
| check | result |
|---|---|
| the build (22; Docker, `--jobs 2`, 2 CPUs) | 78 points and 2 recordings, 0 refused; **2.09 MB** of 12, the largest point 128.5 kB of 150; 130 s of CPU, 101 s of wall |
| the world's tests with `LFVIZ_S35_ATLAS` | **82 passed** (72 before the processing) |
| `demo_screens.mjs`, 1280x800 and 390x844 | EN **all passed** (823 checks, 78 skipped as not applicable), RU **all passed** (867, 78 skipped) |
| `s35_screens.mjs`, both sizes | EN and RU **all passed**, 81 checks each |
| `test_site_registry.py` | **160 passed** |
| `test_i18n.py -k "s35 or s34 or not test_every_text_a_world_sends"` | **94 passed**, 43 deselected; 503 texts of the world, 0 without RU |
| `test_checkpoint.py`, `test_restore.py -k s35` | **3 passed** |
| `s34_mirrors/tests` (S34's scale reading is shared) | 54 passed, 11 skipped (they need S34's build) |
| `site/readme.py --check` | rc 0 |
| `site/build.py` + `site/check.py --allow-missing` | **0 failures**, 202 warnings (the other worlds' recordings are not here; news.json's date is empty) |
| the player's own tests, `node --test player/js/tests/*.test.mjs` | **161 passed** (`lab.js` changed: P-7) |
| Python mutants, without a build | **76 of 76 killed**: the review's 55 (its 17 survivors among them) and 21 of the processing |
| drawing mutants, EN at 1280x800 or at the size a mutant names | **88 of 88 killed**: the review's 35, the author's 39, 14 of the processing |
| pictures | every screen, both sizes, light and dark, EN and RU, taken from the final build (464) and looked at on contact sheets: the dark theme in both languages at both sizes and the light one in EN at 1280x800 whole, the rest of the light theme in part (whole on builds 17 and 21) |
| poster | made again from the final build |

After the last build only the READMEs, `player/js/lab.js` (P-7; the player is in no world's key) and `s35_screens.mjs` changed; everything above but the build, the mutants and the pictures ran after that. The
mutants ran before the check of P-7 was added to `s35_screens.mjs`; nothing was taken out of it. Not run: S34's 11 tests that need its build and its points of `plane`, `curved`, `plate`, `focal`; the
other worlds' own tests; the engine's suite (no engine file changed). Chromium crashed at its start (SIGSEGV) twice in the processing's several hundred starts and passed when repeated; the cause is not known.
