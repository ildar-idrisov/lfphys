# Response to review AB4-FS5: the schematic's bodies for S31 and S08 (step F-S5 of AB4-c)

**Processed 2026-12-23** by step P-FS5, a subagent that wrote neither the review nor the code under review
(`../../README.md`, rule 1 for responding), under the integrator's brief for AB4-c and the owner's delegation of
2026-12-19 (`AGENTS.md` §1). Worked in a copy of the reviewer's snapshot (the repository at d81c221 plus F-S5's patch
plus this folder); the integrator merges it. The review's text, scripts and outputs are kept as delivered; the
processing's scripts and outputs are in `response_checks/`.

**Decisions: all 19 findings accepted and fixed.** Nothing rejected or deferred; of the alternatives the review offered,
F-5's magnified inset (`window_m`) was not built (the walls drawn at least 4 px wide made the tubes readable at the
scale a 1 m tube needs, `response_checks/shots/pipesP_en_dark_360.png`). Corrections tagged [error in earlier]: F-1 (a
body that moves leaves the canvas), F-2 (the drawing's decisions untested), F-4 (a ring's current without its
direction), F-6 («F 4 N» read as a force), F-13 (a full loop round a sheave passed by; a frame could throw inside
`draw()`), F-15 (the coil's leads by round-off), F-16 (RULES' regression scope and «the list says each body»). Status
per item as `AGENTS.md` §3.11.

## Environment and checks

Docker, CPU only, one container at a time, `--cpus 2 --memory 4g --cpuset-cpus 12-13`, `--user` the host's,
containers `lf-ab4-pfs5-*`: Node tests and mutants in `node:24` (mutants on a separate copy of `player/`), the browser
in `mcr.microsoft.com/playwright:v1.58.2-jammy` (Chromium, the scripts' own static server, no lfphys server), the
Python tests in `lfphys-viz`.

| script (`response_checks/`) | output (`response_checks/out/`) | what |
|---|---|---|
| the review's `scripts/mutants.mjs`, unchanged | `mutants_review_rerun.txt` | the review's 71 mutants on the processed code |
| `mutants_processing.mjs` | `mutants_processing.txt` | s13 … s70: the successors of the review's mutants whose text the processing replaced; p01 … p42: mutants that undo or bend the processing's fixes |
| `mutants_author_rerun.py` | `mutants_author_rerun.txt` | F-S5's own 42 mutants (its `mutate.py`, read by `ast`), six of them as successors |
| `regress.mjs` (the review's `rfs5_regress.mjs` with the author's worlds added) | `regress.txt`, `regress_negative_control.txt` | the existing worlds drawn by HEAD's and the processed `schematic.js` |
| `bodies.mjs` + `benches_p.mjs` | `bodies.txt`, `shots/` (8 of the 64 images) | 16 benches × (EN light, RU dark at 720 × 480; RU light, EN dark at 360 × 420) |
| Node, pytest | `node_suite.txt`, `pytest_i18n.txt`, `pytest_i18n_guard.txt`, `pytest_licences_boundary.txt` | the player's Node suite; `test_i18n.py` (static) and with four new msgids removed; the licences and the boundary |

Results in brief:
- **Node:** `schematic.test.mjs` 36 tests (F-S5's 9 kept, one assert rewritten for quadrilateral discs; 10 new),
  the whole player suite **126 / 126**.
- **Mutants:** the review's **50 / 50 killed** of the 50 that still apply; the 21 whose text the processing replaced
  (r13, r16, r17, r25, r39, r40, r46, r47, r58 … r70) run as **23 successors (r59 and r60 two each: the view and the
  painter), 23 / 23 killed** — the review's 40 / 71 is now 73 / 73. F-S5's own **42 / 42**. The processing's **42 / 42**.
- **The existing worlds:** s24 (`LAYOUT`, `LAYOUT_RHEO`), s25, s26, s27, s32 (`LAYOUT`, `LAYOUT_RC`), s46 (4 layouts),
  u45 (4) and s96, every slot combination, with no state, with currents on every element and pin and with node
  voltages, at 720 × 480 (DPR 2) and 390 × 500 (DPR 1): **2778 drawings pixel- and record-identical** to HEAD's, and
  the 212 combinations `compose` refuses refused alike (s25 98, s46 8, at each size). Negative control: the junction
  dot's radius changed by 0.1 px makes 2562 of the 2990 entries differ, so the comparison sees a change.
- **Browser:** 64 images, 0 page errors, 0 drawing problems, every body point inside the canvas, except the bench
  `noTravel` (a magnet dropped from 40 cm with no travel stated): its one expected problem «M lies partly outside the
  drawing (its travel_m or travel_rad not stated)», said under the drawing in both languages. I looked at every bench in
  both languages and both themes, and at the phone's width; what I changed after looking is under «Found by the
  processing».
- **i18n:** `test_i18n.py -k "not every_text_a_world_sends"` **89 passed**; with «rope, {length} long», «felt», «{I}, on
  the ring's top toward the pivot» and «The bodies cannot be drawn as computed: {what}» removed from the shared
  catalogue, `test_every_msgid_of_the_code_is_translated` fails on exactly those four. `test_licences.py` and
  `test_boundary.py`: 42 passed.

## Findings

### F-1 (error) — a body that moves draws off the canvas — **fixed** [error in earlier]

**Verified first.** The review's three benches with F-S5's code: the load on a hand-held dynamometer, the dropped magnet
and the block near the top of its board leave the canvas (`out/rfs5_bodies.txt`), and `info.problems` stays empty.

**Change** (`schematic.js`):
- `bodyPoses(L)`: the poses the placement takes — at rest, every dynamometer at 0 and at its full range, every stated
  travel at its two ends (`travel_m`: a magnet's z, a block's s, a displacement d of a tube, a pulley, masses at a
  point or a dynamometer held by its handle) and every turn at its ends and every 5° between them (`travel_rad`: a
  lever's or a ring bar's theta, a magnet's phi, a dynamometer's `axis_rad`), all their combinations up to 4096 poses
  (beyond: every body runs through its own values at once). A travel on a kind that has none, or of the wrong shape, is
  refused.
- `bodyExtent(L)`: the box over every pose, kept per composed layout (a WeakMap: the poses are computed once, not per
  frame); `compose` calls it, so a layout one of whose poses cannot be drawn is refused with the pose named («… they
  overlap (in the pose {"Mv":{"d":[0.02,0.15]}} of the bodies' travels)»). `placement` takes it in place of the bodies
  at rest.
- `frameBodies(L, bodies, {X, pxPerM, W, H})` (pure, called by `draw()`): a body whose bounding points fall outside the
  canvas is listed («M lies partly outside the drawing (its travel_m or travel_rad not stated)»), with the other bodies'
  problems (F-13, F-14), in `info.problems` and under the drawing with the new text «The bodies cannot be drawn as
  computed: {what}» (RU «Тела нельзя нарисовать так, как рассчитано: {what}»); a drawing without bodies shows its
  warning exactly as before.
- `RULES.md` «AB4-c's bodies»: the sentence «the drawing's placement takes the bodies at rest» replaced by the
  placement over the travels, and «A world states the travel of each body that moves».

**Verification.** `P-FS5 F-1` test: the 500 g load on a dynamometer held by its handle: at rest the box ends at 200 mm,
over the poses at 280 mm (the 80 mm scale), 3 poses; a magnet's travel −0.1 … 0.2 m in its coil gives the box
[−115, −45, 215, 45] mm; a lever's ±0.3 rad gives 9 poses and its far corner at −(500 sin 0.3 + 10 cos 0.3) mm; a
block's travel with a dynamometer gives 5 poses (3 under a cap of 3), one of them the block at its top with the
dynamometer at its stop; the three refusals; `frameBodies` flags the load at 330 px and not at 360 px. Mutants p01–p05,
p39, p40 killed. Browser: the review's dropA, hangB and inclI and F-S5's six benches, with their travels, keep every
body point inside the canvas at both sizes (`out/bodies.txt`; `shots/dropA_en_light_720.png`,
`shots/hangB_ru_dark_720.png`, `shots/inclI_en_light_720.png`).

### F-2 (should-fix) — the drawing functions untested — **fixed** [error in earlier]

**Change.** The decisions left the canvas code:
- `bodyView(p, G, ctx)` (pure, exported) turns a body's geometry into a list of items (shape, line, circle, arc,
  sector, arrow with its style, mark ⊗/⊙, spin, text with its size) with colour roles (ink, muted, accent, bad, canvas,
  panel, the materials, the poles' greys), and its records for the accessible list;
- `paintItems(g, items, o)` (exported) only paints them, with the label and arrow functions of `createSchematic` passed
  in;
- `drawOrder(parts)` (exported) is the layers' order; `frameBodies` (F-1) the frame's geometry and problems.

The ten drawing functions of F-S5 (`drawMagnet` … `drawDynamometer`, `BODY_DRAW`, `LAYER` inside `createSchematic`)
are gone; `drawScaled` calls `bodyView` and `paintItems`.

**Verification.** `P-FS5 F-2` tests: the drawing order; the coil's ⊗/⊙ per side for both signs of the current and the
current's arrow from the terminal toward the winding; the north half dark; the velocity a muted open arrow along the
motion; the units in the records («z = 1 cm, v = −0.3 m/s», «30 cm along the board, moving at 0.05 m/s», «160 g on its
hanger»); «turned by 5.73°» for θ 0.1 rad; the rings' arrows and their sense in words; the over-range pointer's role
`bad`; the incline's arc spanning the angle the short way above the table; the rope's quarter turn drawn the short way.
A recording 2-D context pins the painter: ⊗ as a cross and ⊙ as a dot, the arcs' `anticlockwise` flag passed through,
the colour roles to colours, a current's arrow the filled glyph and a velocity's muted, a text's colour. The review's
r58–r70 run as successors s58–s70 (r59 and r60 each in the view and in the painter): 15 / 15 killed.

### F-3 (should-fix) — 18 geometry mutants alive — **fixed**

**Change.** `P-FS5 F-3` test, one assert or more for each survivor:
- the ring bar at `angle: 30` (r07) and its bar ending at arm − D (r03);
- a dynamometer without `axis` hanging (handle 160 mm above the hook at 1 N: r40) and with the frame's `axis_rad`
  π/3 (r39);
- `d: [0.02, 0.01]` moving a handle (r43, r55) and a pulley right and up;
- every anchor the review named against a hand value: the lever's `centre` (r11), the block's `top` and `back` (r30,
  r31), the tube's `tail` and `head` (r53), the dynamometer's `handle` (r36);
- `frame_m: 0.05` (r18); the lever's 20 mm height (r09); a magnet's bounds (r57);
- a block on a lever and a magnet in a lever, each refused by its kind's check (r32, r48);
- a 90° incline refused (r27);
- LD's precision scale 1 N by 0.02 N numbered 0, 0.2 … 1 (r37), its numbers drawn «0.6», not «0.6000000000000001».

**Verification.** All 18 of the review's geometry survivors are killed (r39 and r40 as successors s39, s40: the
dynamometer's state angle is now `axis_rad`, F-17).

### F-4 (should-fix) — the accessible list without a ring's direction and without four kinds — **fixed** [error in earlier]

**Change.** A ring's current says where it flows on the ring's top, which is what its arrow shows: «{I}, on the ring's
top away from the pivot» / «{I}, по верху кольца от точки опоры» and «… toward the pivot» / «… к точке опоры» (the
record's `flow` +1 / −1; 0 A without a direction). The rule behind it (a positive current, right-handed about the
ring's axis = the bar turned by +90°, flows on the top along the bar toward ring 0's end: away from the pivot on ring
0, toward it on ring 1) is in the code's header and in RULES. «Ahead of the ring», the review's wording, was not taken:
it is +a only for ring 0, the opposite side for ring 1. New texts: the tube «tube (copper), 1 m long, bore 13 mm», the
incline «board 80 cm at 30° to the table, its surface wood», the pulley «fixed pulley, radius 2.5 cm» / «movable …» (and
for a block of sheaves «fixed block, pulleys: 2, radius 2 cm»), the rope «rope, 57.1 cm long», a dimension its length.
RULES lists them.

**Verification.** `P-FS5 F-2` and `F-4` tests (the texts in English with the no-break space); the Russian lists in
`out/bodies.txt` («Lenz (1): 900 мА, по верху кольца к точке опоры», «Cu: труба (медь), длина 1 м, внутренний диаметр
13 мм», «board: доска 80 см под углом 20° к столу, поверхность: войлок», «R: нить, длина 84 см»). Mutant p07 killed.

### F-5 (should-fix) — the tubes unreadable at the scale of a 1 m tube — **fixed**

**Change.** Each wall is stroked at least 4 px wide (its scale's width when wider) in its material's opaque colour
(`MATERIAL_INK`: copper #c06a2b, aluminium #9aa5b1, plastic #5b9bd5) outside the bore drawn to scale, its edges inked;
the bore and the magnet keep their scale. A tube's name and material are on two lines above its upper end. A magnet's
velocity value is beside its tube or coil while its arrow lies within it, beside the arrow outside it (on the axis it
was printed across the walls). The magnified window was not built (above).

**Verification.** Test: two copper lines 4 px wide 8.5 px off the axis for a 1 px wall, the labels above the upper end.
`shots/pipesP_en_dark_360.png`: copper and aluminium told apart in the dark theme at a phone's width, «Cu / copper» and
«Al / aluminium» apart. Mutants p08, p09 killed.

### F-6 (should-fix) — «F 4 N» beside a reading of 0.92 N — **fixed** [error in earlier]

**Change.** The label is «{name}, scale 0 … {max}» / «{name}, шкала 0 … {max}» («scale 0 … {max}» without a name).

**Verification.** Test («F, scale 0 … 4 N»); every dynamometer image; mutant p10 killed.

### F-7 (should-fix) — the generator's magnet cannot turn — **fixed**

**Change.** A magnet's frame state `phi` (rad, counterclockwise as seen) turns it about its centre (its spin axis
normal to the screen, drawn as a muted axle end-on at its centre; `spin: true` draws it without a turn); its velocity
stays along the motion's axis; a magnet in a tube or a coil that is given a turn is refused. Its record adds «; turned
by {angle}». `travel_rad: [0, 2π]` places the drawing over a full turn. The mapping from E-IND's `rotation_table` θ is in
RULES' table (F-12).

**Verification.** `P-FS5 F-7` test: after +π/2 the N end is straight up; `turn` agrees with `dirOf`; the spin mark only
with a turn; a full turn is 74 poses and its box the corners' circle within 2·10⁻³; the turn in a coil refused.
`shots/generatorG_en_light_720.png`. Mutants p11, p12 killed.

### F-8 (should-fix) — the 2 + 2 block and tackle — **fixed**

**Change.** A pulley takes `sheaves_m` (each sheave's axle from `at`, horizontally, in metres): one frame across the
axles, one hook under its middle (a movable block) or one bracket to its mount (a fixed one); its state `d` moves every
sheave; `phi` may be one per sheave; anchors `axle` (the frame's middle), `axle0`, `axle1`, …, `hook`. A rope goes round
`{pulley, sheave, turn}`. Overlapping sheaves and a sheave the pulley has not are refused.

**Verification.** `P-FS5 F-8` test on E-RIG's order m1, f1, m2, f2 with every piece vertical: the rope's length 4 × 200
+ 300 + 4π·20 mm within 10⁻⁹, each sweep π, the senses ccw, cw, ccw, cw; the block lifted 50 mm moves both sheaves and
the load, and shortens the rope by 4 × 50 mm (E-RIG's n = 2·n_m = 4); the record «movable block, pulleys: 2, radius
2 cm». `shots/tackleC_en_light_720.png`. Mutants p13–p15 killed.

### F-9 (should-fix) — nothing to draw the measured lengths with — **fixed**

**Change.** A body kind `dimension`: `from`, `to` (a point or an anchor), `along` ("line", "x": the horizontal
distance, "y": the vertical one), `offset_m` (positive to the left of from → to as seen), `text` (the world's, as
written; by default the length drawn, from the world's sizes, in mm, cm or m), drawn as a measured line with end ticks
and extension lines, its name and value («h = 27.4 cm»). The lever's holes are numbered on request (`numbers: true`:
outward from the pivot on each side, 0 at the pivot) or labelled as written (`hole_labels`).

**Verification.** `P-FS5 F-9` test: 0.3 m along x, 0.1 m along y, √(0.3² + 0.1²) along the line; the offset's side for
x and for y; the text by default and as written; «along z» refused; the holes [−0.4, −0.1, 0.1, 0.4] m with the pivot
at 0.05 m numbered 2, 1, 1, 2 and a hole at the pivot 0; the labels as written and refused when not one per hole.
`shots/feltF_ru_dark_720.png` (h and l of the board), F-S5's lever bench (l₁ = 25 cm, the holes numbered). Mutants
p16–p18, p36, p37 killed.

### F-10 (should-fix) — a ring's current and the magnet's velocity on one spot; velocities look like currents — **fixed**

**Change.** A ring's arrow lies beyond the ring's outer end along the bar (R + out·(D + 12 px)), its value beside it on
the side away from the bar's name; a velocity is a muted arrow with an open head (the magnet's, the block's), a current
the filled accent arrow. A magnet in the open (the rings, the generator) has its name above it, or below when its
velocity's arrow is above it, clear of the ring around it.

**Verification.** Test: ring 0's arrow at (162, 0) mm for a 60 mm ring on a 120 mm arm, off its axis; the painter's
velocity strokes muted, a current's the filled glyph. `shots/ringsF_en_dark_360.png` (the review's case at the phone's
width: the two arrows apart, «900 mA» and «0.5 m/s» apart). Mutants p06, p32, p34 killed.

### F-11 (nit) — a ring seen from above is a solid bar — **fixed**

**Change.** The bore's hidden edges are dashed across the band at ±(D − wall) along the bar; `wall_m` is used (and
refused when it leaves no bore).

**Verification.** Test (`inner` 28 mm for a 60 mm ring with a 2 mm wall; four dashed lines for two rings); mutant p19.

### F-12 (nit) — the engine's angles not mapped — **fixed**

**Change.** RULES «AB4-c's bodies» carries the table «The engine's conventions mapped onto the schematic's» (the review's
three rows, plus θ of `rigid.Lever`, `Weight.x` / `Pull.x` against `holes_m` (x + `pivot_m`), `Bar.com`, the tackle's
order and the rope's turns, `induction.rotation_table`'s θ against the magnet's `phi`, and the ring's current). The
lever takes `com_m: [along, across]` from the bar's middle for a centre of mass off its line (`com_m` = (along +
`pivot_m`, across) of E-RIG's `Bar.com`). E-RIG's and E-IND's modules are being built in their own snapshots; the table
quotes their docstrings at the time of this processing, and the world steps map them.

**Verification.** Test: `com_m [0.1, 0.01]` puts the mark 100 mm along and 10 mm up from the bar's middle; mutant p31.

### F-13 (nit) — a near-straight pass wraps a full turn; a frame can make `draw()` throw — **fixed** [error in earlier]

**Change.** `ropeGeometry`: a sweep within 10⁻⁶ rad of 2π takes no arc (`touch: false`), and the drawing says «rope R
passes P by: the turn given would wrap it once round, drawn without it». `frameBodies` catches a frame the bodies cannot
take: they are left out, the circuit and the coil drawn, and the reason said (F-1's list).

**Verification.** Test: the review's 20.000001 px case gives no arc, a length of 200 px within 10⁻⁶, the problem's text
in a layout; an exact grazing keeps its arc; a magnet turned in its coil by a frame leaves the coil drawn and the
magnet out with «M is in L: it cannot turn (phi 1 rad)». Mutants p20, p41, p42 killed.

### F-14 (nit) — impossible set-ups drawn silently — **fixed**

**Change.** Slotted masses whose base plate (half a disc thick) and n discs exceed their rod are refused in `compose`;
a block off its board in a frame is drawn where the frame puts it and listed («B at 0.7 m is off its board I (0 … 0.4
m)»).

**Verification.** Test: the review's ten 8 mm discs on a 60 mm rod refused, seven accepted; s 0.7 m on a 0.5 m board
listed, 0.4 m not. Mutants p21, p22 killed.

### F-15 (nit) — the coil's leads by round-off — **fixed** [error in earlier]

**Change.** When the terminals' middle lies on the axis's line (within 10⁻⁹ of its distance), the leads go to the from
terminal's side; the layout's `side` (±1) overrides both, other values refused.

**Verification.** Test: the review's vertical coil with its terminals straight below now has its leads on the left
(the from terminal's side), from's lead from the bottom left corner to t1; `side: −1` honoured; `side: 2` refused.
F-S5's «coil side» mutant (as a successor) and p23, p24 killed. The other lead still crosses the coil when the to
terminal lies below the tail end (`shots/dropA_en_light_720.png`): straight leads cannot avoid it; RULES and the open
items say where a layout puts the terminals.

### F-16 (nit) — RULES' regression scope and the list's content — **fixed** [error in earlier]

**Change.** RULES names the eight worlds and this processing's numbers (2778 drawings at two sizes) and lists what the
accessible list says of every kind (F-4).

### F-17 (nit) — two angle units in `state.bodies` — **fixed**

**Change.** The frame's angles are radians (`theta`, `phi`, `axis_rad`); the layout's are degrees (`angle`, `axis`,
`angle_deg`). A dynamometer's frame state `axis` is refused («a frame's angle is axis_rad (radians)»), not read in
either unit. Said in the code's header and in RULES.

**Verification.** Test (`axis_rad` π/3 → 60°; a state `axis` refused); mutants s39, p25 killed.

### F-18 (nit) — small drawing details — **fixed**

**Change.** At v = 0 a block or a magnet draws no arrow and no value (the list says «0 m/s»); the coil's current value
is on the side of its lead away from the coil; a rope's end at a named point is drawn fixed (a short bar across the
rope, hatched on its far side; an end on a body's anchor is not); a board's angle whose value would stand more than 2.2
arc radii away is written just below the table at the arc's end (at 5°: 64 px from the lower end, not 217 px); every
quantity of the bodies joins its number and unit with a no-break space (`qtyText`, as `siText`).

**Verification.** Tests (no arrow or value at rest; the coil's value below a lead along the coil's bottom; two fixings
for a rope between two points, one for a rope ending on a hook; «5°» at (64, 4); «1.5 N» with U+00A0). Mutants p26–p28,
p33, p38 killed. `shots/inclI_en_light_720.png`, `shots/tackleC_en_light_720.png`.

### F-19 (nit) — felt, and masses on the block — **fixed**

**Change.** An incline's `surface: "felt"` with its `felt_m` (refused without it) lays a felt strip on the board: the
block slides on its top, and it is drawn at least 3 px thick and named «felt» / «войлок» under the board. `masses` take
`on: {part, anchor}`: they stand on it, stacked along the anchor's normal (a block's `top`: the board's normal), and the
block's name and velocity go above the stack; `hang`, `on` and `at` are one of three.

**Verification.** `P-FS5 F-19` test: the block 4 mm higher on 4 mm felt, the felt's outline, the surface's name; the
masses' base on the block's top, stacked along the surface's normal, the stack's top at the base plate and two discs.
`shots/feltF_ru_dark_720.png`. Mutants p29, p30 killed.

## Found by the processing (looking at the images)

- [neutral] A magnet's velocity value beside its coil (F-5's rule) stood far from an arrow that lay outside the coil:
  the value is beside the coil only while the arrow lies within the coil's length, beside the arrow otherwise.
- [neutral] On an incline the block's velocity value ran into the dynamometer's label, and with masses on the block its
  name and velocity ran into the stack: the velocity is drawn behind the block's back face along the board, the name
  above whatever stands on the block.
- [neutral] At 360 px a dynamometer's label can be pushed onto its own scale by the canvas's edge
  (`tackleC_ru_light_360`): `side: −1` puts it on the other side; the world's phone layout chooses.
- [neutral] The bodies' problems are developer texts, like the circuit's (both are shown inside a translated sentence);
  a world whose bodies all have their travels never shows one.

## Open items

- [useful] W31 and W08 state each moving body's travel (`travel_m`, `travel_rad`) and pass the frame's angles in
  radians (`axis_rad`), mapping the engine's conventions by RULES' table; their browser tests then fail on any body
  outside the canvas (`demo_screens.mjs` requires no problems).
- [neutral] A coil's straight leads cross the coil when a terminal lies beyond the other end of the winding: the layout
  puts the from terminal by the tail and the to terminal by the head.
- [neutral] The magnified window on a tube (F-5's alternative) is not built; the 4 px walls suffice for the benches drawn.
- [neutral] `test_every_text_a_world_sends_is_translated` was not run: no world uses the bodies yet.
