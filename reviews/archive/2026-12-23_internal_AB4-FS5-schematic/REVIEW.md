# Review AB4-FS5: the schematic's bodies for S31 and S08 (step F-S5 of AB4-c)

**Status: awaiting processing.**

- **Reviewer:** internal (Claude subagent, R-FS5). I wrote none of the code under review.
- **Date:** 2026-12-23.
- **Under review:** F-S5's patch against HEAD d81c221, and only it:
  - `visualizations/player/js/schematic.js` (the `coil` element, the ten `BODY_KINDS`, `bodyGeometry`, `ropeGeometry`,
    `circulationMark`, `topFlow`, `majorStep`, the drawing functions, the layers, the placement's bounding box);
  - `visualizations/player/js/tests/schematic.test.mjs` (the nine F-S5 tests);
  - `visualizations/tests/browser/demo_screens.mjs` (the body records left out of the circuit checks);
  - `visualizations/locales/ru.json` (14 msgids);
  - `visualizations/RULES.md` (the paragraph «AB4-c's bodies» and the tests list).

  The file hashes are in `reviewed_files.sha256`. The author's notes (`final.md`, `progress.md`) were read as claims
  to check.
- **Not reviewed:** older schematic code (F-S, F-S4), the engine steps E-IND and E-RIG (I read their snapshots only to
  compare conventions, F-7 and F-12).
- **Environment:** CPU only, one container at a time, 2 CPUs, 4 GB.
  - Node tests and mutants: `node:24`.
  - Browser: `mcr.microsoft.com/playwright:v1.58.2-jammy` (Chromium), pages served by the scripts' own static server,
    no lfphys server.
  - i18n: `lfphys-viz`, `pytest visualizations/tests/test_i18n.py -k "not every_text_a_world_sends"`.
  - Mutants ran on a copy of `player/`, never on the snapshot.
- **Scripts and outputs** in this folder: `scripts/` (`rfs5_regress.mjs`, `rfs5_bodies.mjs` + `benches_r.mjs`,
  `mutants.mjs`, `hand.mjs`, `edge.mjs`), `out/` (their outputs), `shots/` (six of the 28 images I rendered).

## Summary

| severity | count | ids |
|---|---|---|
| error | 1 | F-1 |
| should-fix | 9 | F-2 … F-10 |
| nit | 9 | F-11 … F-19 |

**Mutant score of the repository's tests on F-S5's code** (my 71 mutants, none of them among the author's 42):
**40 / 71 killed**. Geometry (exported, Node-reachable) 40 / 58; the layers and the drawing (inside `createSchematic`) 0 / 13. See F-2,
F-3 and the table at the end.

**Confirmed by my own code** (`out/hand.txt`, `out/edge.txt`, `out/rfs5_regress.txt`; no use of F-S5's tests):

- **Right-hand rules, by hand.**
  - The screen frame (x right, y down, z into the screen) is right-handed.
  - A current right-handed about u crosses the section point r̂ along u × r̂. So ⊗ is sign((u × r̂)·ẑ), which is
    `circulationMark`.
  - Axis up: the left side gives ⊙ (−1). Axis left: the top side gives ⊗ (+1).
  - Seen from above, a ring with its axis east carries a positive current south on its top
    (x̂ × (toward the viewer) = +y_screen). This is `topFlow`.
  - Drawn: a vertical coil with sense +1 and i < 0 shows ⊗ on the left and ⊙ on the right (`shots/dropA_en_light_720.png`).
    That is right.
- **Ropes, against closed forms** (`ropeGeometry` alone):
  - the outer tangent of two pulleys is √(d² − (r₂ − r₁)²), the crossed one √(d² − (r₁ + r₂)²);
  - the tangent from a point is √(D² − r²);
  - a quarter turn gives 200 + 10π.

  All agree within 1·10⁻⁹ px. In a 2 + 2 tackle, the fixed sheave's sweep agrees with my crossed-tangent hand formula
  (176.494°) to 1·10⁻⁹ rad. The length equals the sum of the pieces and the arcs, and every arc's ends lie on the rim.
- **Dynamometers.**
  - Scales: 1 N by 0.02 N numbers 0 … 1 every 0.2. Also checked: 2 N by 0.05, 3 N by 0.1, 5 N by 0.1, 10 N by 0.2 and
    0.5 N by 0.01. Every scale has the right count of marks and of numbers, and no label shows a round-off tail
    (0.6, not 0.6000000000000001).
  - Reading 0.37 N on a 150 mm scale: the pointer is 55.5 mm from the zero mark.
  - The zero mark lies at the handle's end, and the pointer moves toward the hook as the reading grows. This is how a
    spring dynamometer works.
- **Lever and incline.**
  - Tilted 0.2 rad, the horizontal arms are 0.15 cos 0.2 and −0.30 cos 0.2 m, with the pivot 5 cm off the middle.
  - A block 0.3 m up a 20° board has its lower back corner at t cos α + 0.3 sin α above the table.
  - The support is L sin α high.
- **Conventions against the engine snapshots.**
  - E-RIG's `Lever`: θ is counterclockwise with 0 level, which is the schematic's `theta`.
  - E-IND's 15 × 2 tube finding ([error in earlier]: bore 11 mm, a Ø12 magnet does not fit) is reproduced by the
    schematic's refusal: «M (diameter 0.012 m) does not fit T's bore 0.011 m».
  - The pull directions differ (F-12).
- **Existing worlds unchanged.** I checked independently and on the worlds the author left out.
  - Layouts: s46 (`LAYOUT_RING`, `_SERIES`, `_XFMR`, `_LINE`), u45 (`LAYOUTS.transformer`, `lcr`, `inverter`,
    `psfb`), s96 and s32 (both).
  - Each drawn with HEAD's and F-S5's `schematic.js`, every slot combination, in three states: none, negative
    currents on every element and pin, and node voltages shown. Two canvas sizes: 720 × 480 at DPR 2 and 390 × 500 at
    DPR 1.
  - Result: 1264 drawings, 0 differ in pixels or records (`out/rfs5_regress.txt`). The author's 572 cover s24–s32.
    s46, u45 and s96 also import `schematic.js` (F-16).
- **Tests run:**
  - Node suite: 116 / 116.
  - `test_i18n.py` (static): 89 passed (`out/pytest_i18n.txt`).
  - With «reads {F}», «plastic» and «{s} along the board, moving at {v}» removed from the shared catalogue, the static
    test fails on exactly those, so it guards the new texts.

---

## Findings

### F-1 (error) — a body that moves draws off the canvas: the placement takes the bodies at rest only, even the dynamometer's known extension

**Where:** `schematic.js:741-746` (`bboxOf`: `bodyGeometry(L)` without state), `:698-718` (`dynamometer`: `ext: [H,
…quad(Bh …)]` at the reading 0). `RULES.md` «AB4-c's bodies»: «the drawing's placement takes the bodies at rest, so the
frame's motion never rescales the drawing».

**Evidence** (`scripts/benches_r.mjs`, `out/rfs5_bodies.txt`, `shots/`). These are ordinary states of the design's
screens:

| bench | state | body points outside the canvas (720 × 480; the same at 360 × 420) |
|---|---|---|
| a load on a dynamometer held by its handle (S08 Lab parts 1–2: weighing a load) | 500 g, F 4.905 N | the whole load: W [340, 540], [380, 540], [360, 481] (canvas height 480): `shots/hangB_ru_dark_720.png` shows the dynamometer and an empty hook |
| magnet dropped from 20 cm above coil 562 15 (S31 Explore «Magnet and coil», «dropped from 10, 20 cm») | z 0.2 m | the whole magnet: M [348…372, −176…−128]: `shots/dropA_en_light_720.png` shows the coil alone |
| block pulled up a board (S08 Explore «Incline», time 0–10 s) | s 0.65 m | the dynamometer's far end: `shots/inclI_en_light_720.png` |

The dynamometer's case is F-S5's own geometry: the hook's travel is bounded by the scale length `sc`, which the code
knows. Everything that hangs on the hook (masses, a rope) moves with it, so at any reading above zero the load drops
by up to `sc`. In hangB that is 37 % of the drawing's height. For the magnet and the block the travel is the world's.
The layout has no field for it, though, only the workaround of invisible extra `points`, which RULES does not
mention. Nothing reports the clipped body: `info.problems` stays empty.

**Fix:**
- Make the placement the union of two geometries: the bodies at rest, and the bodies with every dynamometer at its
  full range (`bodyGeometry(L, {D: {F: range_N}})`). Every dependant (masses, ropes) follows.
- Add an optional travel to the layout's bodies (a magnet's `travel_m: [z0, z1]`, a block's `travel_m: [s0, s1]`, a
  pulley's `travel_m` for `d`, a lever's `theta_max`). Take the union at its ends.
- Flag in `info.problems` a body point that falls outside the canvas.
- Correct the RULES sentence.
- Add a Node test: `placement` of a hanging dynamometer with a load includes the load at full range.

### F-2 (should-fix) — the drawing functions are untested: every mutant of them survives

**Where:** `schematic.js` `drawMagnet` … `drawDynamometer`, `BODY_DRAW`, `LAYER` (`:1240-1470`). The only check of
them is the author's headless script, outside the repository (`final.md` x5). `demo_screens.mjs` now skips the body
records.

**Evidence** (`out/mutants.txt`, r58–r70). All of these survive the repository's tests:
- r59: ⊗ and ⊙ swapped in the coil's drawing. The records keep `into: s > 0`, so nothing sees it.
- r60: the rope's arcs drawn the long way round.
- r61: the ring current's arrow flipped. This is Lenz's rule itself on that screen.
- r67: the magnet's velocity arrow flipped.
- r62: the over-range pointer never red.
- r63: the poles' greys swapped.
- r64, r65: z and s in metres printed as «cm».
- r66: the hanger's mass dropped from the list.
- r68: the coil's current arrow pointing toward its terminal.
- r69: the ring bar's angle in radians printed as degrees.
- r70: the incline's arc drawn outside the angle.
- r58: the layers ignored.

Several of these change a sign or a unit a student reads. The brief asks for tests that fail on exactly those.

**Fix:** keep the decisions out of the canvas code and test them in Node:
- a pure `bodyRecords(G, p, t, fmt)` returning each record's text, direction vector, glyph (⊗/⊙) and colour class;
- the drawing then only paints those records.

Alternatively, record the canvas calls with a minimal fake 2-D context in Node: `arc` anticlockwise flags, the
pointer's `strokeStyle`, the glyph per mark. Either way, pin r59–r70.

### F-3 (should-fix) — the geometry tests leave 18 of my 58 geometry mutants alive: whole parameters are never exercised

**Where:** `schematic.test.mjs` F-S5 tests. **Evidence** (`out/mutants.txt`): survivors among the exported geometry,
each a parameter or branch no test reaches:

| mutant | what no test pins |
|---|---|
| r07 ring bar `angle` read as radians | every test has `angle` 0; S31's layout will set it |
| r39, r40 dynamometer state `axis` ignored; default axis 90 → −90 | every test passes `axis`; S08's «dynamometer held at an angle» changes it per frame |
| r43 handle placement ignores state `d` | |
| r55 the x sign of a displacement `d` | tests move only along y (`[0, 0.05]`) |
| r36 the dynamometer's `handle` anchor; r11 the lever's `centre`; r30, r31 the block's `top`, `back`; r53 the tube's `tail`, `head` | documented anchors that are never read |
| r18 pulley `frame_m` ignored; r09 lever height ×2; r03 the ring bar's bar running into the rings | |
| r32 a block on a non-incline accepted; r48 a magnet `in` a lever accepted | the refusal tests use an unknown id, so the kind check is never reached |
| r57 a magnet's `ext` reduced to its centre | only the lever's `ext` is tested in `placement` |
| r37 the major marks found by exact equality | survives for 4 N / 0.1 N; add a 1 N / 0.02 N scale (LD's precision type) |
| r27 incline 90° accepted | boundary |

**Fix:** one assert each, for example:
- the ring bar at `angle: 30`: ring 0 at (arm cos 30°, −arm sin 30°);
- a dynamometer without `axis`, hanging (handle above the hook), and with `{axis: 60}` in its state;
- `d: [0.02, 0]` moving a pulley right;
- every anchor of every kind compared with a hand value;
- `frame_m: 0.05`;
- the two kind refusals;
- a 1 N / 0.02 N scale with numbers 0, 0.2 … 1.

### F-4 (should-fix) — the accessible list gives a ring's current without its direction, and leaves out the tube, the incline, the pulley and the rope

**Where:** `drawRingBar` (`:1338`: `rec.text = siText(|i|, "A")`, `dir: 0`), `bodyRec` (`text: ""` for tube, incline,
pulley, rope). `RULES.md`: «The accessible list says each body's state».

**Evidence** (`out/rfs5_bodies.txt`):
- The rings read «Lenz (1): 900 mA», «Lenz (2): 0 A», in either sign. The direction is the point of Lenz's rule and the
  only thing the arrow shows.
- A coil's current reads «from … to …», so the list is not consistent across the kinds.
- The tubes' materials, the incline's angle and the rope never reach the list. A screen reader does not learn that a
  copper and a plastic tube are on the screen.

**Fix:**
- Give the ring's sense in words, in EN and RU. Example: «{I}, counterclockwise as seen from ahead of the ring» /
  «{I}, против часовой стрелки, если смотреть спереди по ходу кольца». «Ahead» is the +a side, where the ring moves
  when the bar turns counterclockwise; RULES states it. Add `dir` / `sense` to the record and test it.
- Add a short text for the tube («copper, 1 m»), the incline («30°»), the rope (its length) and the pulley (fixed or
  movable).
- Correct RULES's sentence.

### F-5 (should-fix) — the tubes of «The slow fall» and «Pipe» are unreadable at the scale a 1 m tube needs; materials indistinguishable, labels collide

**Where:** `drawTube` (`:1284`: the walls stroked in `ink`, filled with `MATERIALS` at 0.3–0.65 alpha), `drawMagnet`
(letters beside a magnet smaller than its font; the velocity label at `C − (half + 16 + 18)·u`).

**Evidence:**
- `shots/pipesP_en_dark_360.png` and F-S5's own `s31_pipes_ru_dark.png`. At 8 grid units per metre a 1 mm wall is
  under 1 px.
- The fill colour cannot show there, so copper, aluminium and plastic are the same two ink lines. In the dark theme
  they are identical white lines.
- The Ø12 × 12 magnet is 3–5 px. Its «S»/«N» sit outside the tube, and the velocity arrow covers it.
- «0.1 m/s» is printed across the tube's walls.
- The two tubes' labels run together: «Cu copper  Al aluminium».

The design's S31 Watch «The slow fall» and Explore «Pipe» (8 points) are this picture. `final.md` records it as
[neutral] x4. I think it is the main readability risk of S31.

**Fix:**
- Stroke each wall in its material's colour, at least 3 px wide, beside the to-scale bore, and say so in RULES. The
  bore and the magnet keep their scale.
- Alternatively, an optional magnified window (`window_m`) around the magnet drawn as an inset, or a break symbol on
  the tube.
- Put the velocity's value beside the tube (on n), not on its axis.
- Label a tube at its top end, not at its middle.

### F-6 (should-fix) — the dynamometer's label reads as a force: «F 4 N» beside a reading of 0.92 N

**Where:** `drawDynamometer` (`:1457`: `[name, qty(range_N, "N", "")].join(" ")`).

**Evidence:** F-S5's `s08_lever_en_light.png` («F 4 N» with the pointer at 0.92). The same in `s08_pulleys`,
`tackleC`, `hangB` («F 4 Н»). A school student reads «F = 4 N».

**Fix:** a msgid naming the range: «{name}, 0 … {max}» / «{name}, 0 … {max}», or «{name} (range {max})» / «{name}
(предел {max})», in EN and RU.

### F-7 (should-fix) — S31's generator cannot be drawn: a magnet cannot turn

**Where:** `magnet` (`:605`): the axis comes only from the layout (`p.axis` or the host's), and the state has `z`, `v`.

**Evidence:**
- Design §4.2: Explore «Generator» (18 points, «the magnet spinning about a diameter before a coil», with the motor's
  torque).
- E-IND's engine has `rotation_table` (kind "theta": «a magnet turned about a line normal to the axis»).
- The dynamometer already takes `axis` from the state. The magnet does not, so the generator's magnet stands still.

**Fix:**
- A magnet's state `phi` (rad, counterclockwise as seen, about its centre: the spin axis normal to the screen), or a
  state `axis`.
- Its spin axis drawn as a ⊙ at the centre.
- A test that the N end turns counterclockwise for positive `phi`.

### F-8 (should-fix) — S08's 2 + 2 block and tackle cannot be drawn as one movable block

**Where:** `pulley` (`:670`): a pulley stands at `at` + `d`. It cannot hang on another body's anchor, and there is no
block of several sheaves.

**Evidence:**
- `shots/tackleC_en_light_720.png`: the two movable sheaves are separate wheels. The load hangs on one, and the
  other's hook dangles empty.
- E-RIG's `Tackle` has one movable block with its frame and hook (`block_mass`) that carries all the moving sheaves.
- Design §4.3: Explore «Pulleys» {fixed, movable, block-and-tackle 2 + 2}.

**Fix:**
- A pulley `on: {part, anchor}` (its axle at another pulley's axle or hook, with an offset), or a `sheaves` list on
  one pulley body, drawn with one frame and one hook.
- The rope addressing `{pulley, sheave, turn}`.
- A test of the 2 + 2 rope's length, and of a common `d` moving the whole block.

### F-9 (should-fix) — S08's Lab ways about lengths have nothing to draw them with

**Evidence:** two of the design's §4.3 Lab ways are about what is measured:
- «the incline's height and length taken from the board's ends rather than the block's path»;
- the lever's arms in Lab part 1.

The kinds have no dimension line or ruler. The lever's holes are unnumbered circles, so the arm is counted by eye.

**Fix:**
- A `dimension` body: two anchors or points, an offset, the world's text. Drawn as a measured line with end ticks,
  for h and l of the path or of the board.
- Optional hole numbers (or a printed scale) on the lever, as school levers carry.

### F-10 (should-fix) — on Lenz's rings the ring's current arrow and the magnet's velocity arrow fall on the same spot; velocities look like currents

**Where:** `drawRingBar` (`:1336`: the arrow at `r.C + a·(w + 10)`, on the ring's axis), `drawMagnet` (`:1274`: the
velocity on the magnet's axis). Both use `arrowGlyph` in `--accent`.

**Evidence:** `shots/ringsF_en_dark_360.png`, with the magnet in ring 0, the configuration of «Lenz's rings: magnet
{in, out}». The two blue arrows cross, and «900 mA» overlaps «0.5 m/s». In every S31 picture a velocity and a current
are the same blue arrow, told apart only by their unit.

**Fix:**
- Put the ring's arrow at the ring's outer end along the bar (`R + b·(D + 10)`), off its axis.
- Draw velocities in another style: `muted`, an open head.

### F-11 (nit) — a ring seen from above is a solid bar; `wall_m` is required but never used

**Where:** `ring_bar` (`need(… "wall_m")`, `:635`), `drawRingBar`.

**Evidence:** `s31_rings_*`, `ringsF_*`: the closed ring is a plain rectangle like the bar's end.

**Fix:** draw the bore's hidden edges (dashed, at ±(D − wall) across the band) so it reads as a ring and `wall_m`
earns its place. Or drop `wall_m` from `need`.

### F-12 (nit) — the engine's angles are not the schematic's; the mapping is written nowhere

**Evidence** (E-RIG snapshot):

| engine | its convention | the schematic's dynamometer `axis` (deg, counterclockwise, from the hook to the handle) |
|---|---|---|
| `rigid.Pull.direction` | degrees from the upward vertical, positive toward +x | axis = 90° − direction |
| `Tackle.pull_angle` | degrees from the downward vertical | axis = pull_angle − 90° |
| `Incline.steady_pull(pull_angle)` | degrees above the plane | axis = α + β (rising right), 180° − α − β (rising left) |

Two more differences:
- `Weight.x` is measured from the pivot, the schematic's `holes_m` from the bar's middle.
- `Bar.com` is (along, across), while the schematic puts the centre of mass at the bar's middle on its centre line.

`final.md`'s open item names θ and the ring's `i` only.

**Fix:**
- Write the table into RULES «AB4-c's bodies» (or F-S5's open items for W08).
- Add `com_m: [along, across]` to the lever if W08 uses a bar whose centre of mass is off its line.

### F-13 (nit) — a rope near a straight pass wraps a full turn; a state can make `draw()` throw

**Where:** `ropeGeometry` (`:566`), `draw()` (`:813`).

**Evidence** (`out/edge.txt`):
- A pulley 10⁻⁶ px past grazing a straight rope, turned the stated way, gives a sweep of 2π − 3·10⁻⁸. That draws a
  full loop and adds 2πr to the length.
- A frame that moves a pulley into another's reach makes `ropeGeometry` throw inside `draw()`. The canvas is left
  half-drawn and the caller gets a page error.

**Fix:**
- Treat a sweep within 10⁻⁶ of 2π as 0 and report «the rope does not touch {pulley}».
- Catch body errors in `draw()` and add them to `info.problems`.

### F-14 (nit) — impossible set-ups drawn silently

**Evidence** (`out/edge.txt`):
- A block at s 0.7 m on a 0.5 m board is drawn in the air.
- Ten 8 mm discs on a 60 mm hanger rod stack 24 px above the hanger's loop. They are accepted.

**Fix:**
- Refuse n·disc_t + base > rod in `compose`.
- Flag a block beyond its board in `info.problems`.

### F-15 (nit) — the coil's leads pick their side by round-off when the terminals lie on the axis's line

**Where:** `coil` (`:629`: `side = mid·n < 0 ? −1 : 1`).

**Evidence:** axis 90 with both terminals straight below: mid·n = 1.2·(−6·10⁻¹⁷) < 0, so the leads attach on the
right (`shots/dropA_en_light_720.png`). With the terminals' midpoint at the centre, side is +1. The «from» lead then
runs under the bore, where a dropped magnet leaves the coil.

**Fix:** treat |mid·n| < ε·|mid| as no preference, or let the layout give `side`. Pin it in a test.

### F-16 (nit) — RULES and final.md: the regression's scope and the list's content

**Evidence:**
- RULES: «572 drawings of the layouts of s24, s25, s26, s27 and s32». s46, u45 and s96 also use `schematic.js`. My run
  covers them: 1264 drawings, 0 differ.
- RULES: «The accessible list says each body's state». See F-4.

**Fix:** name s46, u45 and s96 with my run's numbers (or rerun the author's script with them), and correct the second
sentence.

### F-17 (nit) — two angle units in `state.bodies`

**Where:** `theta` and `phi` are radians, the dynamometer's state `axis` is degrees, and the layout's `angle`, `axis`
and `angle_deg` are degrees.

**Evidence:** a world mapping the engine's angles (radians) into `axis` will pass radians somewhere. Nothing refuses
it (mutant r07 shows the same confusion goes unseen for the ring bar's `angle`).

**Fix:** use one unit in the state (radians, `axis_rad`), or name it `axis_deg`.

### F-18 (nit) — small drawing details

**Evidence:**
- At v = 0 the block's «0 m/s» stands without an arrow (`inclI`).
- The coil's «20 mA» lies on the winding's corner (`dropA`).
- A rope's end at a point has no fixing: no ceiling or clamp glyph (`tackleC`, `s08_pulleys`).
- At 5° the angle's value is 217 px from its 60 px arc (`inclI`).
- `qty` joins number and unit with a plain space, while `siText` uses a no-break space.

**Fix:**
- Omit the value at v = 0, or show «0 m/s» only in the list.
- Offset the current's label from the winding.
- Draw a short hatch at a rope's point end.
- Cap the angle label's distance, or place it beyond the arc with a leader.
- Use U+00A0 in `qty`.

### F-19 (nit) — S08 needs two more things drawn

**Evidence:**
- Design §4.3 Explore «Incline»: surface {wood, felt}, load {3}. The board has no felt strip.
- Slotted masses can only hang (`down = [0, 1]`). They cannot stand on the block's `top` anchor.

**Fix:** an incline `surface: "felt"` drawn as a strip, and `masses` with `on: {part, anchor}` stacking upward.

---

## Can S31 and S08 be drawn with these kinds?

| screen (design §4.2–4.3) | drawable | missing |
|---|---|---|
| S31 Watch «Faraday's experiment», Explore «Magnet and coil» (60) | yes: `coil` in the circuit, `magnet` `in` it, `north` ±1, `z`, `v`; the scope and the 87V as before | the dropped magnet's start off the canvas (F-1) |
| S31 Watch «The slow fall», Explore «Pipe» (8) | geometry yes; the Ø12 in 15 × 2 is rightly refused (E-IND's finding) | readability (F-5) |
| S31 Explore «Lenz's rings» (8) | yes: `ring_bar` + a magnet at a point on ring 0's axis, `theta`, `i` | direction in words (F-4); arrows colliding (F-10); rings reading as bars (F-11) |
| S31 Explore «Generator» (18) | no | a turning magnet (F-7) |
| S31 Lab parts 1–3 | as the above | as the above |
| S08 Explore «Lever» (24), Lab part 1 | yes: holes, off-centre pivot, centre of mass, masses on holes, dynamometer at an angle | hole numbers or a scale (F-9); the pull's angle mapping (F-12) |
| S08 Explore «Pulleys» (24), Lab part 2 | fixed and movable yes | 2 + 2 as one block (F-8); a load on a hand-held dynamometer leaves the canvas (F-1) |
| S08 Watch «Pulled up the incline», Explore «Incline» (24), Lab part 3 | block and cart, dynamometer along the board, its reading, over-range red | felt and the load on the block (F-19); h and l (F-9); the block's travel (F-1) |

---

## The mutants (`scripts/mutants.mjs`, `out/mutants.txt`)

Each mutant was applied alone to a copy of `player/` and `node --test player/js/tests/schematic.test.mjs` was run. 71
valid mutants, none of them among `fs5/mut`'s 42. **40 killed, 31 survived.**

| group | killed / valid | survivors |
|---|---|---|
| ring bar | 6 / 8 | r03 bar into rings, r07 `angle` as radians |
| lever | 3 / 5 | r09 height ×2, r11 `centre` anchor |
| masses | 4 / 4 | |
| pulley | 1 / 2 | r18 `frame_m` |
| rope | 6 / 6 | |
| incline | 3 / 4 | r27 90° accepted |
| block | 1 / 4 | r30 `top`, r31 `back`, r32 non-incline host |
| dynamometer | 7 / 12 | r36 `handle` anchor, r37 exact major test, r39 state `axis`, r40 default axis, r43 handle + `d` |
| magnet | 3 / 4 | r48 host kind check |
| coil | 4 / 4 | |
| tube, shift, need, bbox | 2 / 5 | r53 anchors, r55 x of `d`, r57 magnet `ext` |
| layers + drawing | 0 / 13 | r58–r70 (F-2) |

(r52 was rewritten once to make its search text unique; the counts are of the final run.)

## Browser checks (`scripts/rfs5_bodies.mjs` + `benches_r.mjs`, `out/rfs5_bodies.txt`)

**What I drew:** seven benches F-S5 did not draw.
- dropA: a dropped magnet over a vertical coil.
- hangB: a load on a hand-held dynamometer, over its range.
- tackleC: a 2 + 2 tackle.
- leverD: a lever at 0.3 rad with a dynamometer at 30° from the vertical.
- ringsF: a magnet inside ring 0.
- inclI: a 5° incline with the block near its top.
- pipesP: copper and aluminium tubes.

Each was drawn four ways: EN light and RU dark at 720 × 480, and RU light and EN dark at 360 × 420. That makes 28
images. I also looked at F-S5's 12.

**Results:**
- 0 page errors, 0 drawing problems.
- Body points outside the canvas: dropA 4, hangB 3, inclI 2 (F-1).
- Russian texts and decimal commas are right throughout («показывает 1,53 Н», «4,91 Н: за пределом шкалы 0 … 4 Н»,
  «наклон 17,2°», «210 г на подвесе»).
- Both themes keep their contrast, except the tubes' materials (F-5).
- The lever's masses hang vertically at any tilt, and the dynamometer's pointer sits on its reading's mark in every
  image.

## Not checked

- `test_every_text_a_world_sends_is_translated`: no world uses the bodies yet.
- A CI run.
- Performance: `bodyGeometry` runs twice per draw (in `placement` and in `draw`) and once per `compose`. It is cheap
  for these benches, and I did not measure it.
