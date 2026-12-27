# Response to review AB3-S29: the school world `s29_magnetic_field`

**Processed 2026-12-27** by step P-W29, a subagent that wrote neither the two halves of the review nor the world (`../README.md`, rule 1 for
responding), under the integrator's brief for AB3. Done in the step's snapshot; the integrator merges it. The text of both halves is kept as
delivered. F-… are the findings of `REVIEW.md` (the numbers), S-… those of `REVIEW_screens.md` (the screens).

**Decisions:** all 33 findings hold; every one was checked first. All are fixed; none was rejected and none put off. Two were fixed otherwise than the review
proposes, because the proposal would not have held: F-5 (no error bound is claimed at all, and the 3 % are named as what they are) and S-3 (the lines are
followed until they meet themselves, the copper or the card's edge). Three of the reviewers' surviving Python mutants are no faults, as the review
itself says. Corrections tagged [error in earlier]: F-1, F-2, F-3, F-4, F-11, S-1, S-2. One fault of the drawing was found besides, by the new browser
test (below, «Found while processing»). No file of `lfphys/` and none of the player changed.

## Environment and checks

Docker, 2 CPUs and 4 GB for each container, a private server on 127.0.0.1; the final build is `w29/out/recp`, the outputs named here are in `w29/out/`.

| check on the final build | result |
|---|---|
| the build | 1114 points (2 refused with their reason), 2 recordings; 5.77 MB of 12; 1347 s of CPU (`recp.log`) |
| the world's tests with the build | 108 passed (`pdone2.log`) |
| site build and check; `readme.py --check` | 0 failures, 213 warnings (the other worlds' recordings); clean |
| registry; translations; checkpoint and restore | 163; 98; 3 passed |
| `demo_screens.mjs`, both sizes | EN 1024, RU 1084 checks passed, 72 skipped as not applicable in each |
| `s29_screens.mjs`, both sizes | EN and RU, 58 checks each, all passed (`pscr_en.log`, `pscr_ru.log`) |
| the same screens computed live | EN and RU, 19 checks each, all passed |
| the new tests on the code that was reviewed | 21 fail, 72 pass, 15 are skipped, since they need the new build (`ptk_old.log`) |
| wrong Python codes | the reviewers' 94: 91 killed, 3 that are no faults; the step's 81: all killed; the processing's 32: all killed |
| wrong drawings | the reviewers' 72 and the step's 48: all killed; the processing's 28: 27 killed, one changes no pixel |
| pictures | 27 views, two sizes, light and dark, EN and RU, looked at |

## The numbers (`REVIEW.md`)

### F-1 (error) — «Computed for this bench» gives the default set-up's value under the student's set-up — **fixed** [error in earlier]
**Checked:** the player shows one text per step whatever the controls are; the slopes of the built readings are the review's: 0.182, 0.366 and 0.732 N/A for
250, 500 and 1000 turns, 0.226 N/A with the coil 10 mm higher; ln F against ln gap (5–50 mm) −1.61, −1.36, −1.38 for AlNiCo (N to S, N to N first, after), −1.76, −1.76, −1.75 for ferrite,
−1.77, −1.76, −1.76 for neodymium.
**Change** (`lab.py`, `lab_reference`): the laws of part 5 name their set-up («500 turns, the N42 cylinder with its pole N up, the centres 60 mm apart, no iron») and give the
slopes of all three coils and of the coil 10 mm higher; "with the other pole up the sign turns"; the law of part 2 names the material and the poles it was computed for and gives the slope of every other material and pair; the
slopes between the nearest and the farthest gaps are of the same pair. The other laws name theirs as before.
**Tests:** `test_lab_references_name_their_set_up` asks as the site does, with the grid's whole lists, looks for the set-up's name in every law and compares every
number with the built readings' slopes. It fails on the reviewed `lab.py`. The review's mutants `nn_after` → `nn` and `near = k[-1]` are killed by it.

### F-2 (error), S-2 (error) — without taps the filings «turn» inside the copper — **fixed** [error in earlier]
**Checked:** B at the surface of the 4 mm wire is 0.50 mT at 5 A and 1.00 mT at 10 A, below both thresholds; 0.663 and 1.325 mm lie inside the wire.
**Change** (`b_card.py`): where the distance is less than the wire's radius there is no number and the words «nowhere: at the wire's surface B is only 0.50 mT»; the label is «… that is, up to this far from the
middle of the wire»; the readout beside it «Half of the full order where B is above», so that the drawer's 1.14 mT («a rod begins to turn») and the readout's 1.51 mT are two named things.
**Tests:** `test_what_a_tap_does`: 5 and 10 A without taps give no number and the note, 20 A gives 2.65 mm; the threshold and its place from the test's own equation of a rod.

### F-3 (should-fix) — the README joins two thresholds — **fixed** [error in earlier]
Both READMEs: «begins to turn above 1.14 mT, within 3.5 mm of the wire's middle at 20 A; half of the full order above 1.51 mT, within 2.65 mm». The four numbers are read from the README by a test and compared with the engine.

### F-4 (should-fix) — «It rests at 45.4°» over a needle that swings — **fixed** [error in earlier]
**Checked:** the needle rests at 85.56 s of the world's time, the caption stood from 49.9 s on.
**Change** (`viz.py`): while the needle swings the caption says «The swings die away in the pivot's friction (shown six times faster)»; «It rests, 51.6 s after the reversal, at 45.4° to the east» comes at the event `rest`,
and the speed goes back to real time there, so that the needle is seen at rest. The recording is 67 s instead of 64.
**Tests:** `test_the_captions_stand_where_the_run_is`: every caption that says «rests» stands after its `rest`, and the needle's angle does not change while it stands.

### F-5 (should-fix) — bands shown as error bounds — **fixed, otherwise than proposed**
**Checked** with a third solution, written for the test: charges on the surface of an iron bar of infinite permeability. Its force on the magnet with no current is 4.50, 0.822 and
0.248 N at 10, 20 and 30 mm, the world's 4.344, 0.797 and 0.242 N: 2.4 to 3.5 % more, as the review's own solution says.
**Change** (`b_core.py`): the label is «… its two readings lie off it by ±»; the drawer says that this is no bound of the error, since both readings share the grid's, and that charges on
the iron's surface give about 3 % more. For the electromagnet: «… by the length of the iron's path from», «… to», which is what the band is; at contact with the current off there is no such band but the note that the joint decides.
**Tests:** `test_the_iron_bar_s_table_by_charges_on_its_surface` (the third solution, the 3 % in the text and in both READMEs), `test_the_iron_bar_left_in_the_coil`, `test_the_electromagnet_s_branches`.

### F-6 (should-fix), S-10 (should-fix) — the force goes on after the jump — **fixed**
**Change:** in the state «jumped» the force has no value (56 readings: 38 of part 2, 18 of part 5) and the words «not computed after the jump; at this place 0.506 N lifted it» stand in its place; the picture's note gives the same number («The lower magnet has jumped to the upper one (0.506 N lifted it): the balance
shows its weight less»). The balance keeps its display, and the table's column gives what a wrong way gives.
**Tests:** `test_ways_of_part_2`, `test_ways_of_part_5`; every built point: `test_built_ways_of_the_lab`; the browser test reads the note and that no arrow stands at the magnet.

### F-7 (should-fix) — 26 of 94 wrong codes pass — **fixed**
**Checked:** the 94 were run on this processing's tree, a changed line with the same fault on the new line. 91 are killed now. Three survive and are no faults, as the review says (`n2_beside_left`: the lead on the other side is the mirror image; `n7_wrapped`: ±180° are one direction; `v3_table`: a choice of the playback's speed). One of the 91 (`v6_card_screen`) is stopped by the registry before any test runs. Three survived their own group of tests and are killed by the others (`c7_maps_low`, `i12_mean_text`, `v5_ten_times`). The processing's own 32 wrong codes for the new parts are all killed; three of them survived first, and the tests were made stricter (no part of the card's edges without a line; one unit for a reading and for what it is compared with; the third was a choice of the playback's speed and was replaced by a wrong one).
**Tests** added or made stricter: the header's `curve` and `alone` against the readings; the card's height over every set; the number of taps behind the magnets' filings; the variants' parameters; the instruments' errors and the gap labels; the captions' moments; the numbers in the drawer read from the texts and compared with the engine (`test_the_drawer_s_numbers`); every node of the map down to 0.5 A.

### F-8 (nit) — «out to 20 cm» — **fixed**
The sentence now speaks of the card: «nearly everywhere on this card the magnets' own field is the stronger one». `test_where_the_earth_s_field_is_left_out` counts the nodes: at most 0.08 % of a map lie below the Earth's 16.65 µT, over all arrangements, pieces and materials.

### F-9 (nit) — the return lead's depth — **fixed**
«5.5 cm under the needle» in the control, the drawer and both READMEs, and in the note over the picture; a test compares the words with `UNDER`.

### F-10 (nit) — a bar that only stands, pushed by a like pole — **fixed**
The drawer says that a bar that only stands on the block would tip over or turn round under a like pole and that it is taken to stand here (part 2, loose, like poles); both READMEs say it too.

### F-11 (nit) — 164 N by the model, 160 N by LD's loop — **fixed** [error in earlier]
**Checked:** by the points of LD's drawn loop B = 0.354 T at zero current gives 159.9 N; the fitted model 164 N.
The caption says about 160 N (the loop's), the READMEs give both numbers and where each comes from; the final report no longer calls the design's 160 N an error, and its row on the reach says 40 cm of wire (an endless one 43.0 mm).
**Tests:** `test_what_ld_s_own_loop_leaves` computes both, and compares the caption and `LOOP_END` with the loop's points.

### F-12 (nit) — two asserts that cannot fail — **fixed**
The probe inside the wire must have no value; the probe that was not zeroed must give the slope of the zeroed one and an intercept of its own.

## The screens (`REVIEW_screens.md`)

### S-1 (error) — «B» 0.000 mT where the field is 1.07 mT — **fixed** [error in earlier]
**Checked:** 1.07, 0.43 and 1.47 mT across the axis for AlNiCo, ferrite and neodymium, gap 10 mm; 0.685 mT for two AlNiCo bars that touch.
**Change** (`b_magnets.py`): the readout is «B … along the axis»; for a pair with opposite poles the same readout is «… across the axis (along it 0)» with its size, and Lab part 3 has it as a second reading beside the probe's, which is an axial one and says so. The tables of both READMEs carry both columns.
**Tests:** `test_b_beyond_a_pair_with_opposite_poles` against charged end faces summed in the test; the browser test compares the readout with the probe's text.

### S-3 (should-fix) — field lines that end in empty space — **fixed, otherwise than proposed**
**Checked:** the lines of a loop and a coil in the Earth's field do not come back to where they began after one turn, and the reviewed code cut them there.
**Change** (`engine/card.py`, `followed`): a line is followed both ways until it leaves the card, meets a conductor or comes back to itself within 1.2 mm; a line that winds inwards is therefore no longer cut after one turn. No line fades and none is left out.
**Tests:** `test_no_line_ends_in_empty_space` (loop and coil, 5 to 20 A, both signs, with the Earth's field and without): every end lies at the edge, in copper or on its own line. It fails on the reviewed code in every case with the Earth's field.

### S-4 (should-fix) — the way of the current in the stretched coil — **fixed**
One large mark over the first turn and one under it, with the words «towards you» and «away from you»; the browser test reads both marks from the pixels and turns the current.

### S-5 (should-fix) — two labels on each other — **fixed**
Two arrows that point the same way stand side by side, each with its name on its own side. With the wire across the needle, in Explore and in the lab, the arrows have half the scale (stated by the picture) and begin 4 mm from the pivot, clear of the wire and of the letters N and S.
The name «wire» carries its value only where the arrow is longer than both; elsewhere the end of «wire = 19.8 µT» lay on the wire and on the needle's light half. The value is among the readings.
**Tests:** the browser test takes the box of every text drawn in both canvases and lets no two overlap, and no field's arrow strike a letter of the resting needle: all 64 points with the wire across, and every other set-up it visits, EN and RU, both sizes.

### S-6 (should-fix) — the return lead in the view from above — **fixed**
The lead 1 cm beside the wire is drawn there too; the one straight under the wire is hidden by it, and the note says so with its depth. The arrow is «wire and lead» in both positions (on a phone, where that name does not fit, «wire»: the lead is the same wire).

### S-7 (should-fix) — the sheet asks for the wire under the needle — **fixed**
Lab part 1 has the wire «under the needle» (64 points more: 320 in the part, 1114 in the world), tested against dl × r like the others; `lab.needle` grew by 322 kB.

### S-8 (should-fix) — arrows to no scale — **fixed**
The coil's arrow is in proportion to B with its scale beside it (1 mT); the side view's arrow has one length and the words «B: only its direction», the forces between magnets «the forces' arrows: only the direction». B is green in every view, the current blue; the tick «the fields' arrows» takes both green arrows away.

### S-9 (should-fix) — «5.020 A» at −0.020 A — **fixed**
The slider's words give the current itself: «The current: up, back to 0, then backwards −0.4000 A» at the end of the way, over a coil with the same current.

### S-11 (should-fix) — 53 of 72 wrong drawings pass — **fixed**
The test reads every text of both canvases with its box and colour, the shade of each half and under each letter, the marks of the windings, the bodies' places against the frame's readings, the lines' and graphs' places. **All 72 are killed now**, and the step's own 48; of the processing's 28 for the new drawing 27. The one left (`q27_force_after`) asks for a force's arrow after a jump, where the picture has none to draw: no pixel changes. Six others survived a first run: for five a check was added (the name of the bar's line, the dashes of the coil's own, the probe's height, all of the needle's other places, the legend on a phone); the sixth changed nothing that one can see and was replaced by a wrong place that does.

### S-12 (should-fix) — the Russian — **fixed**
«Вид проводника»; «одноимённые», «разноимённые»; the page's own names in `README.ru.md` («Наблюдение», «Исследование», «Объединение и разделение магнитов», «ярмо»); «снимите показания», «измерьте угол»; «погрешность»; «постукивания» in both places; «направление тока изменили»; «весы показывают меньше на его вес»; «растёт», «убывает», «идёт обратно». What one reads on a scale is no longer «читайте» anywhere in the texts of the page.

### Nits — all **fixed**
* **S-13:** a stem of 3.5 cm and a thin cable that leaves through the coil's end.
* **S-14:** a small arrow at the probe's tip shows the direction it feels, along the stem or across it, and the words under the display say so.
* **S-15:** «50 mm» at the cross; the probe's text gives its height over the bars' middle; it goes to the readout's place when another set of bars is chosen, until it is moved by hand.
* **S-16:** the legend stands over the graph, clear of the curves; the iron bar's graph has two named lines, solid and dashed; the readouts of the bar's screen are its own.
* **S-17:** «×2» on two bars flat on flat.
* **S-18:** the drawer says that the lines go on inside a bar from its south pole to its north pole.
* **S-19:** «500 turns»; «the return lead» clear of the circle; the wire's arrow clear of «view from above».
* **S-20:** once the needle rests, a note gives the places where it would settle without friction.
* **S-21:** the Russian texts carry no quotation marks of their own on the English task sheet.

## Found while processing (in no finding)

* **A page error on a phone** [error in earlier]: when the page is laid out and the canvas has no height yet, the side view drew a circle of negative radius. Nothing is drawn then now; the new browser test, which visits more set-ups, showed it.
* **On a phone in Russian** the note after a jump takes three lines and lay on the bench: it has the room that it needs.
* **The wire's arrow ran through the needle's letters** N or S with the wire across: moved.

## What the reviewers left unchecked, taken over

* **A new build gives the same files**: the atlases that the processing left alone (`needle`, `coil`, `lab.coil`: 438 points) are in the new build the same byte for byte as in the reviewed one [useful].
* **AlNiCo's maps and lines** against a field summed in the test from the bars' cells: `test_the_magnets_picture`, now for AlNiCo too (N to S and N to N).
* **The field the iron bar keeps without a current**: the world leaves it out and says so; by the test's own estimate 0.17 mT at the magnet's place, 0.05–0.2 mT in the review.
* **Live runs in Russian**: all screens computed live in Russian, 1280x800: all passed, as in English.
* **The poster and the entries in the two top READMEs**: the poster made again from the final build and looked at; `site/readme.py --check` is clean.
* Not taken over: the makers' curves and LD's drawn loop at their sources (the design's review compared them); chains of real filings; the leakage factor by a second 3-D program.

## Left open

* Laws beside a lab are computed once per step, for the controls' defaults, in the site itself: S29 now names the set-up, but the older worlds were not read for the same fault (`final.md`, (m10)).
* The 3-D table of the iron bar over a magnet is 2–4 % low. It could be made anew on a finer grid (49 minutes of CPU for the present one); the statement in the world is cheaper and true. [neutral]
* Chromium crashed at its start (SIGSEGV) in some of the step's runs before the review and passed when repeated; it did not in the processing's final runs. The cause is not known. [neutral]
