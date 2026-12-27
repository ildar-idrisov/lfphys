# Response to the review AB3-S30: the school world `s30_ampere_force`

**Processed 2026-12-27** by a subagent (Claude) that wrote neither half of the review nor the world (`../README.md`, rule 1 for
responding). Worked in the step's snapshot; the integrator merges it, archives this folder and makes the registry's row. The two
review files are unchanged. `W/` below is `visualizations/s30_ampere_force/`. Scripts and outputs of the processing are kept outside
the repository, in the step's folder (`proc/`, `out/`).

**Decisions: all 34 findings (F-1 … F-16, S-1 … S-18) confirmed and fixed; nothing rejected or deferred.** Each was computed or looked
at again first. In five of them the review's own proposal was not taken as written, with the reason: F-3 (the work along the way in
place of the run in time), F-6 (the finer solve was made again and stored), F-8 (50° in place of 55 or 75°), S-9 (both arrows to scale),
S-11 (a path of its own in place of the mirrored one). One of the review's numbers is a little too low: the divergence of F-7
reaches 1.6 % of the gradient over a whole box, not 1 %. Found here besides: P-1 to P-9, at the end.

Corrections of what the world said tagged [error in earlier]: F-1, F-2, F-3, F-4, F-7, F-9, F-10, S-1, S-2, S-3, S-5, S-8, S-11, P-1; of the
step's report: F-5, F-6, F-16.

**Mutants after the processing.** Python, without a build: the reviewer's 84: 82 killed, 2 change nothing that is computed (P-6); the step's: 56 still apply, 55 killed, 1 the same text; 36 of my own for the code
changed here: 35 killed, 1 changes only the size of a sum whose sign alone is used. The drawing: the reviewer's 62: all killed (run in RU); the step's 47: all (EN); 38 of my own: 37 at first (RU), the last after a point was added to the test.

## Half 1: the numbers

### F-1 (error): «to and fro» for a coil that does not move: **fixed** [error in earlier]
**Checked.** The greatest torque at 1 A is 0.385 and 0.278 mN·m, below the friction of 0.4 mN·m, at the four points named.
**Changed.** `W/engine/motor.py` `starting` gives the reason with the angle: the friction is larger than the torque at every angle; the coil moves but
stops before a whole turn; it turns back (a constant current); to and fro (brushes at 90°); the other way (180°). In place of the angle the screen says it in a word («does not move», «moves, then stops», «turns back», «to and fro»); the whole reason, with the friction, is a line of the panel
«How we know this is right» (`W/worlds.py` `SAY`, `WHY`).
**Test.** `test_what_the_screen_says_of_starting`: all 24 points of the screen and the brushes at 180°, three frictions, every reason met and its words.

### F-2 (error): the thin wire's «B at the wire's middle»: **fixed** [error in earlier]
**Checked.** 59.84 mT at 4.77 mm over the gap's middle; 63.29 mT was the field of the place left. **Changed.** `ForceSimulation.B0` is the field where the wire's middle
is; with it the effective length (44.3 mm) and the rectangle of the same area agree with the curve; Lab part 1's steps carry B₀ with the current. READMEs.
**Tests.** `test_the_thin_wire_s_readouts` (B₀ is the profile's own middle; L·B₀ is the profile's area); the browser test reads the curve, the rectangle and both numbers.

### F-3 (should-fix): «Starts by itself from …°» where the motor does not run: **fixed** [error in earlier]
**Checked** with the world's `run`: as the review says, against 0.4 mN·m at 3 A the coil let go at 90° stands after 0.284 of a turn.
**Not taken as proposed**: a run in time for each angle, friction and point is slow, and «does it go on for ever» is not seen in a finite one. Torque and friction depend on the
place alone, so the coil stands where the work of both is spent, whatever its inertia: `reach` sums it over the turn; `run` gives the same places to 3·10⁻⁴ of a turn.
**Changed.** The readout is the angle from which the coil let go **runs on**, else a word and the reason (F-1). There is also a last angle: let go too late the coil has gained too little
for the next dead point. 3 A, magnets 40 mm: from 29.7, 37.2, 47.7° up to 126, 110, 77° for 0.1, 0.2, 0.4 mN·m; at 1 A 42.8–95°, «stops», «the friction is larger». The upper angles stand in the drawer and in both READMEs.
**Tests.** `test_how_far_a_coil_let_go_gets` (`reach` against `run`), `test_what_the_screen_says_of_starting`, `test_where_the_motor_starts…`.

### F-4 (should-fix): «the speed does the opposite»: **fixed** [error in earlier]
**Checked**: 1.80, 0.97 and 0.44 m/s with 20, 100 and 150 g at 6 V. Both READMEs say that the speed depends on both, with these numbers; a test reads them there.

### F-5 (should-fix): the design's ∫B dl is not an error: **fixed** (`final.md`)
**Checked** against the finer solve made for F-6 (2.783 / 2.068 / 1.307 / 1.000 mT·m) and the review's extrapolation (2.788 / 2.070 / 1.310 / 1.001): the design's numbers are the nearer ones. The tag is withdrawn for ∫B dl, the effective
lengths and slope/L in §2, in (s2) and in the design's note: both sets are known to about 0.3 %. The entry for 3B's B_r (1.12 for 1.13 T) stands, as the review says.

### F-6 (should-fix): the «stored refinement»: **fixed**
**Checked.** Nothing finer was stored. **Changed.** The fields were solved again at 0.8 mm (0.4 mm at the edges, growth 1.10), and what the benches take from them (B₀, ∫B dl at three heights, the
loops, the coil's torque, the swing's force) stands in `W/engine/table_fine.py`, written by `engine/tables.py --fine`. **Test.** `test_the_stored_fields_against_a_finer_solve`: 0.15 % for the wire, 0.2 % for
the swing, 1.2 % at the coil's worst place. The three passages of `final.md` say what it is: the difference of two grids, not a bound on the error.

### F-7 (should-fix): the interpolation is not curl- and divergence-free: **fixed** [error in earlier]
**Checked** with central differences over every stored box: r.m.s. |div B| is 0.1–1.6 % of r.m.s. |∇B|; the largest over the whole box of a loop, where the review's sample gave 0.9 %; below 0.5 % where the conductors are.
READMEs and docstring say that. **Test.** `test_the_interpolation_s_divergence`.

### F-8 (should-fix): Lab part 3's edge, and one sentence for eight motions: **fixed**
**Checked**: 60° is the edge of the gap at 45° (30–60°). 55° lies in the gap at 45° and 75° shows nothing that 90° does not; **50°** starts with the brushes in their place, stands in the gap at 45° and is no edge of any of
the four settings. Lab 3 now has 90, 50, 30, 0°; the READMEs say for the brushes at 90 and 180° what happens at which angle, and that a degree of the protractor changes no result.
**Test.** `test_lab_3_the_motor`: the 32 motions by their turns, each again with the angle and the brushes one degree off.

### F-9 (should-fix): a ninth, not an eighth: **fixed** [error in earlier]
**Checked**: the ends' share of the sides' torque is 11.1 % (40 mm) and 10.65 % (25 mm). Drawer, READMEs, `final.md`, `test_the_coil_s_ends`.

### F-10 (should-fix): Lab 5's «two errors that cancel»: **fixed** [error in earlier]
**Checked**: the coils' sheet is 0.12 % low, the tube's 1.6 % high (−3.1 % in e/m); with the true constant the readings would give −0.68 %. Both READMEs say so. **Test.** `test_lab_5_the_charge`.

### F-11 (should-fix): the loops and this balance: **fixed**
**Checked**: 0.19 and 0.09 g against ±0.035 g, for effects of 17 and 4 %. The hint gives the two readings and the balance's error and asks what they can tell of the sine;
the READMEs name the loop each percentage belongs to and say that one reading tells neither from the sine. More turns were not given to the loop: the bench is the school's. **Test.** `test_the_lab_s_set_ups`.

### F-12 (should-fix): the readouts hardly tested: **fixed**
**Changed.** 91 tests now (78 need no build). Twenty-three are new; for every bench one of them compares every readout, body and curve of the frame with the engine's functions and its sign (`test_the_wire_s_readouts`, `…_loop_s_…`,
`…_thin_wire_s_…`, `…_coil_s_…`, `…_start_s_…`, `…_hoist_s_…`, `…_beam_s_…`, `…_wires_…`, `…_swing_s_…`), and `test_the_lab_s_set_ups`, `…_instruments_errors`, `…_references_words`, `…_task_sheet`, `…_names_of_the_controls`, `…_drawer_s_figures`
hold the labs and the texts. Of the 84: 21 killed before; now 82, and the other two change nothing (P-6).

### F-13, F-14, F-15, F-16 (nits): **fixed**
F-13: «differs from the straight wire's by», for the force up and for the force down. F-14: «will take». F-15: «Подъёмник». F-16: 0.936 in `final.md`.

## Half 2: the screens

### S-1 (error): the drum turns the unwinding way: **fixed** [error in earlier]
**Checked** on the frames: + is counterclockwise and the thread hangs at the left edge. **Changed.** φ = −x/r for both drums; the enlarged one shows its thread at the left edge, as the review proposes.
**Tests.** `test_the_hoist_s_readouts` (φ·r is the way of the weight); the browser test looks for the spoke at −x/r, the thread from the drum's left edge to the weight, and the enlarged drum's thread.

### S-2 (error): the swing's iron: **fixed** [error in earlier]
**Changed.** The iron, the bolts to the discs and the pole pieces are drawn from the bench's numbers, which are those of the solve (−110 to +20 mm). **Tests.** `test_the_swing_s_readouts` (the numbers); the browser test measures the outline in millimetres, reads
the iron's and the bolts' pixels, the discs' dark halves and letters, and the field's lines at the places the run gives. The poster was made again.

### S-3 (error): «Щётки: справа»: **fixed** [error in earlier]
«in their place» / «на месте». **Test.** `test_the_names_of_the_controls`.

### S-4 (should-fix): the browser test holds little: **fixed**
`W/tests/s30_screens.mjs` now reads by the drawing's own numbers and scales, with rules of its own: the poles' halves and letters for one and two magnets; the field's lines at the run's points; the wire's height and bow, up or down; the side view with its magnet, current
and scale; every curve at 80 places against the bench's data, solid or dashed; every number written beside a drawing; the brushes' signs against the current of the coil's side, the commutator's gaps; drum, thread, meters' letters, supply, height, the efficiency's
curve, point and band, nothing beyond the present moment; the beam's arrows by the scales printed, the marks, ring, gun and words; the wires' names from both sides; the swing's magnet in millimetres; every tick of «Show» takes off what it names and brings it back;
a live run of the motor with its chart; no two texts over one another on any canvas. The reviewer's 62: 4 killed before; now all 62.

### S-5 (should-fix): the sign of N·I·A·B·sin θ: **fixed** [error in earlier]
−N·I·A·B·sin θ on the readout, the chart and in both READMEs, with the sentence that the torque turns the normal towards the field. **Test.** `test_the_coil_s_readouts`; the browser test's own sign with the leads.

### S-6 (should-fix): the names in the Russian README: **fixed**
All the names of the list, and «сильно нагревается».

### S-7 (should-fix): «0.00000000»: **fixed**
A residue below 10⁻⁹ of the bench's largest value is 0 (`W/worlds.py` `_nil`). The column sin θ of Lab 2 needed the shared expressions: `sind` is now exactly 0 at the multiples of 180° (`player/js/expr.js`, `server/lfviz/expr.py`, both with tests); every other
value is unchanged to the bit. **Tests.** `test_the_loop_s_readouts`, `test_the_coil_s_readouts`, `test_expr.py`, `expr.test.mjs`.

### S-8 (should-fix): one coil the wrong way round: **fixed** [error in earlier]
**Checked**: 17.0 mm towards the viewer at 200 V, 3 A; 8.4 mm at 300 V, 1.5 A. **Changed.** The sentence on the picture with the frame's own millimetres, a readout «where it meets the glass the beam has left the picture's plane by», the mark ⊙ or ⊗ for a force along the line of
sight, the drawer, Lab 5's hint, READMEs. **Tests.** `test_one_coil_the_wrong_way_round`; the browser test (mark, side, millimetres).

### S-9 (should-fix): arrows that do not measure: **fixed**
v and F of the electron are both to scale, their scales printed in the corner; so are the stretches' arrows («2 mN on a centimetre of wire»). **Tests.** `test_the_beam_s_readouts`; the browser test measures every arrow by the printed one.

### S-10 (should-fix): a tick without effect: **fixed**
Taken out of Lab 2. **Tests.** `test_the_names_of_the_controls`; every tick of Explore in the browser.

### S-11 (should-fix): the positive charge behind the glass: **fixed** [error in earlier]
**Changed.** Its path is computed as the electrons' (the field above the gun is not that below it, so it is not their mirror image) and ends where it meets the glass, with a ring. The words say it, clear of the line.
**Tests.** `test_the_positive_charge`; the browser test at five settings.

### S-12 (should-fix): the enlarged mark on Explore: **fixed**
No mark and no frame on Explore; in Lab 5 as before.

### S-13 … S-18 (nits): **fixed**
S-13: «метка», «время после включения», «к вам / от вас», «компенсируют друг друга». S-14: a dimension of the schematic takes a fixed unit (`unit`, `schematic.js`): x and r in mm, h in cm; the caption says «it comes to rest … out». S-15: the magnets' letters below them where the loop's legs stand
(`letters: "below"`, `schematic.js`); the magnet's length on the side without arrows; «B at the middle of the loop's side»; the sentence over the side view in two lines. S-16: «both meters: Fluke 87V; GS: the supply» once, the meters marked A and V. S-17: the sentence on the commutator also in Watch.
S-18: the sheet says how many readings a part needs and how many rows it has, with the angles to take; the column is «угол отпускания, °»; the maker's sentence in Russian.

## What the reviewers left unchecked, done here
* **The panel read on the page**, RU and EN, every screen: it did not show what the READMEs say stands there (P-8).
* **Every point of Explore** (the reviewer looked at 27 states): each of the 661 drawn and read by the browser test, on the final build in EN at 1280x800 and 390x844 and in RU at 390x844, all passed; and the shown states at 768x1024, 360x740, 1024x768, 1920x1080 (P-9). At the last two sizes four of the test's own measures
  do not hold (a caption over the empty part of the drawing's canvas; the arms of ⊗ and the band's height read at another scale); looked at: nothing lies over anything.
* **The static site**: 12 screens from `site/build.py`'s output, EN 1280 px light and RU 390 px dark: no page error, no request outside, nothing scrolls sideways; `site/check.py` 0 failures.
* **«Compute live»** on all 14 screens, recordings and lab parts: the first picture after 1.2 to 3.0 s, no error.
* **The mutants in Russian**: the reviewer's 62 and my own run in RU on the final build, the step's in EN.
* **The field lines drawn in the sections** against the solved field (P-7). **PHYWE's sentence** against its document (P-5).
* The site's build and check, the Node tests, the shared Python tests: `final.md`, §4.

Still not done: browsers other than Chromium, a real phone, a screen reader; the makers' other documents were not compared with the downloads anew; the Fluke 87V's accuracy is the engine's `Multimeter`, reviewed with it, and was not compared with the manual again;
the Python mutants against a build; the engine's whole suite and the other worlds' tests.

## Found besides
* **P-1** [error in earlier]: the caption and the drawer named the starting angles as if every later angle ran too; there is an upper one (F-3).
* **P-2**: dead code: `engine/motor.py` `LEADS`, `resistance`; `engine/beam.py` `above_z`, `home`; `engine/force.py` `loop_force`; the wires' reading `B` that nothing showed. Taken out.
* **P-3**: on a phone, after the changes above: the note on the meters over the schematic's legend, «meets the glass» over the arrows' scales, the side view's scale over the magnet, the swing's «F = … mN» over the iron. Seen on the pictures, moved; `overText` now looks at both canvases of a drawing together.
* **P-4**: `demo_screens.mjs` on the first build after the changes: the task sheet's first page was 22 px (RU) and 9 px (EN) too long, and on a phone the coil's reasons, three sentences in the readouts, pushed the
  current's slider under the time bar. The sheet's texts were shortened, the reasons moved to the panel (F-1); both languages passed on the next build. The world's own check of the swing's bolts read a point that the hanging thread crosses in one frame; it reads beside it now.
* **P-5**: PHYWE's «otherwise the weight plate is pulled up too quickly», which the reviewer did not find on the step's list of checked quotations, stands in P9501400 as quoted.
* **P-6**: two of the reviewer's Python mutants change nothing that is computed: «or so» in a text, and a factor in `loop_force`, which nothing called (P-2); one of the step's (the same text) and one of mine (the size of a sum whose sign alone is used) likewise.
* **P-7**: `test_the_drawn_lines_of_the_magnets` (new): the stored field lines run along the field within 1.2° and carry equal flux between neighbours.
* **P-8** [error in earlier]: on Explore, in Lab work and in Watch the panel «How we know this is right» did not show what a bench leaves out, though both READMEs sent the reader there, and said «The visualization reported no engine modules».
  Seen on the page itself (the reviewer had read these texts in the catalogue only). The header's `approximations` reach only the full player's top bar; the world now hands them over as a panel of its view (`rightPanels`), and every bench names the
  engine's modules it is computed with (`engine_modules`). With the texts in sight one was put right: how far a coil let go runs has a line for each friction (it read «up to 95°, — and —»).
  **Tests.** `test_the_physics_of_this_world` (the modules exist, and are all that the bench's file takes from the engine); the browser test counts the lines of the panel on every screen of Explore. The other worlds: an open item for the integrator, `final.md` (s3c).
* **P-9**: every point of Explore was drawn once and read by the browser test (661 points), and four more sizes. Found and put right: F and F′ of a short arrow over the magnets' letters; the letter F of the beam over a mark's
  number; the words on the positive charge over the tube; the side view out of its strip on a tablet; an arc of a negative radius, a page error, while a canvas is a few pixels high for a moment.
