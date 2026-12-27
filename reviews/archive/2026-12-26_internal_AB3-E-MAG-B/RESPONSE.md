# Response to review AB3-E-MAG-B: iron, the magnets' and irons' data, the instruments of S29 and S30

**Processed 2026-12-26** by a subagent that wrote neither the code nor the review (`../README.md`, rule 1 for
responding), in the reviewed snapshot; the integrator merges it. `REVIEW.md` is kept as delivered. Every finding was first
checked with a script or a reading of the source, then changed. The builder's `sources/magnets_2026-12-26.md` is
corrected in place, the corrections marked.

**Decisions: all 14 findings accepted.** E1, E2, S1–S5, N1, N3–N5 and N7 changed in code, data and tests; N2 and N6 changed
in the texts (their numbers confirmed, no code wrong). Nothing was rejected. In two places the remedy is not the review's first one:
E1 (its flux over the dual face alone cures the column but leaves the round iron body as it was, up to 209–232 times 3 T; the
edges in the air beside the iron had to be weighted as well) and N7 (the line that was to prevent «-0.00» did nothing and is gone; the
display is held by a test). Status per item as `AGENTS.md` §3.11.

## Environment and checks

Docker image `lfphys-viz`, CPU, at most 2 CPUs and 4 GB a container, two at a time, containers `lf-ab3-p-emagb-*`. Scripts and
outputs are kept with the step's notes, outside the repository (`emagb/p/scripts/`, `emagb/p/out/`):

| script | output | what |
|---|---|---|
| `bat_proto.py` | `bat_proto.txt`, `bat_built.txt` | E1: the review's three cases again, six ways to answer in a divided cell, the built one |
| `cmp_old.py` | `cmp_old.txt` | E1: the processed B_at against the reviewed one where all faces are grid planes, and with a round magnet |
| `iron_claims.py` | `iron_claims.txt` | S3, N2: the bands of the pull and of the releasing current; gaps opened at 875–1250 A |
| `emagb_read_eclipse.py` (in the repository, `lfphys/sources/explore_AB3_2026-12-25/`) | its `.txt` | E2: both example figures read again from 600 dpi, by the processor's own script |
| `last2.sh` with the builder's `bitid.py` | `bitid.txt` | the old results, bit for bit, against the base and the reviewed code |
| `mutants.py` | `mut_ms.txt`, `mut_ms2.txt`, `mut_rest.txt`, `mut_rest2.txt` | the review's 52 mutants (patterns adapted where the code changed) and 26 of the repairs |
| `mutants_builder.py` | `mut_builder.txt` | the builder's own list on the processed code |
| `join.py` | `t_joined.txt` | E-MAG-C's tests on a joined tree |
| `oldnew.sh` | `t_oldnew.txt` | the processed tests on the reviewed modules |
| pytest | `t_mag.txt`, `t_imp1.txt` … | §Tests |

## Errors

### E1 — `B_at` in a cell that a body's face divides — **fixed** [error in earlier]
**Verified** (`bat_proto.txt`): the column 1.79–2.10 and 0.007–0.32 of the exact B on the two sides, the ball up to 209 and 232
times 3 T (h 2 mm), a magnet's pole face in the middle of a cell −0.14. No refusal, no word in the docstring.

**Change.** Where a cell, or the neighbour used with it, holds more than one material, the component is computed as B and not as µH. An edge that
the face crosses gives its flux over its dual face (`Solution._dual_B`), the other edges µH + B_r with the µ on the point's side; in iron an edge that runs
through the air counts only by the ratio of the permeabilities. Cells of one material keep the old formula. The flux alone, without that weight (the review's
remedy as far as it is described), cures the column but not the ball (`faceplain`: 209 and 232 times 3 T at worst, as before: an undivided edge in the air was still multiplied by the iron's µ); a refusal would have refused every round body's surface.

**After it:** the column has one B along it, 1.0553 of the exact one: the solver's own; the disc with its pole face in mid-cell 0.992–0.996 of the closed form on its axis, before and behind the face (µ_rec 1; with the face on a
grid plane 0.995–1.000); the ball at worst 1.2–1.4 times 3 T off inside, median 13–19 % in the outermost 1.5 h, 10–16 % too much in the
middle at h 1 and 2 mm. That rest is the staircase's: iron that fills half a cell acts across its face as if it filled the whole. It
is in the docstring with its size, in `ABOUT` in words, and as (l8) in the step's list for `STATUS.md`. S30's yoke, with all faces on grid planes, is
unchanged to 10⁻¹⁶ T. **Tests:** `test_b_at_interpolates_a_linear_field_exactly_and_takes_the_flux_beside_a_divided_cell`,
`test_b_at_where_a_face_divides_a_cell` (the column, the pole face, faces along the field, the ball: no reading beyond 7.5 T).

### E2 — both Eclipse sheets do print a curve — **fixed** [error in earlier]
**Verified** by an own reading (another script than the review's, grid lines fitted to 0.4 px): ferrite B_r 0.3804 T, H_cB 196.1, H_cJ 201.6 kA/m, µ_rec **1.0595** from the
normal line and **1.0597** from the intrinsic one (the review: 1.060, 1.065); the rows' B_r²/(4µ₀(BH)max) 1.064, 1.048, 1.061 as the review has them. Alnico: 1.243 T (the review 1.237),
51.8 kA/m, 36.4 kJ/m³; scaled to the sintered row 31.2 kJ/m³ (the review 31.4; the differences are of the two readings).

**Change.** Ferrite: µ_rec 1.06, band 1.05–1.1, the figure as its source, its points stored (`example`, `example_row`); the knees move to 171.9, 186.8, 205.4 kA/m, the curves'
energy products to 25.7, 27.1, 30.0 kJ/m³ (printed 26.0, 27.0, 30.0). Alnico: `ALNICO5_EXAMPLE` (21 points) and a second lower shape, `magnet_curve("alnico5_sintered_low")`: the two
scaled shapes bracket the printed 34 (31.2 and 37.7). Comments, docstrings, `DATASETS`, both languages, the record, the script that reads the figures. [neutral] The example's corner is rounder than
`ferrite_curve`'s: 26 mT below it at −191 kA/m, within 5 mT down to −180; the form stays the assumption it was, now with its size. **Tests:** `test_the_ferrites_recoil_permeability_and_its_makers_example`, `test_the_ferrites_curve_meets_its_coercivities`
(printed energy products to 1.3 % instead of 5), `test_sintered_alnico_5_between_two_scaled_shapes`.

## Should-fix

### S1 — overlapping magnets — **fixed** [error in earlier]
Refused (`magnetostatics.bad_input`) as soon as a magnet's octant already belongs to another; magnets that touch are accepted. Test: `test_magnets_that_are_refused` (half over the other, the same place, a pair that only touches accepted).

### S2 — the probe after «Compensation» — **fixed** [error in earlier]
The code is brought to its docstring: `compensate` takes the whole reading off, the zero error too, so the same field reads exactly 0. The maker's ±0.5 % of the range stays in the *band* (what of it is left after the button is not printed: said in the
docstring, `ABOUT` and (l5)). Tests: `test_a_compensated_probe_shows_zero` (five ranges, eight devices), the band's test.

### S3 — a band for the current that lets go — **fixed** [weakens the design's «60 and 22 mA»]
`GappedCore.release_band(weight)`: the same history on both paths of `LD_PATH_BAND`; where one end no longer holds the weight, that end is the present current. Contact −51.55 … −70.51 mA, through 0.1 mm −12.42 … −31.30 mA: the review's numbers to all its digits.
The docstring of `pull_band` says that its closing at contact is no certainty about the release. In the record, (l1), and the notes for S29. Test: `test_the_current_that_lets_go_has_a_band` (both signs, a weight one end has lost).

### S4 — the tests' holes — **fixed**
All 25 survivors looked at: 23 are killed, 43 did nothing in the code (N7), 26 is equivalent (the present core's pull always lies between the two ends, B being monotone in the path). New tests, beside those named above: `test_the_recoil_permeability_in_a_closed_column`
(µ_rec 1.05, 1.1, 3.7 against B_r/(1 + µ_rec L_air/L_m), 10⁻¹²), `test_a_cylinder_off_the_axis`, `test_the_bands_replay_the_changes_of_the_gap`, `test_the_factor_belongs_to_the_frame_and_to_the_magnitude`,
`test_the_drawn_alnico_curves_bend_one_way`, `test_the_temperature_coefficients_and_the_bars_sides`; extended: the column on a grid plane, mirror planes (upper, and not at 0), the refusals, the default grid of the gap, the balance's tare under a force, the supply.

### S5 — N42's line — **fixed** [error in earlier]
The line ends at −860 kA/m, the least H_cB printed (supermagnete; Eclipse 870). The sentence is corrected (the knee lies *before* −H_cJ) and says what the sheets do guarantee at −860: J ≥ 1.08 T, against the line's 1.25. S29's lowest field, −852 kA/m, is inside.
E-MAG-C: see below. Test: `test_ndfeb_and_refusals`.

## Nits
- **N1 fixed.** `pull_band` and `release_band` of another section or path: `device.bad_parameter`. Test: `test_the_factor_belongs_to_the_frame_and_to_the_magnitude`.
- **N2 confirmed, stated.** Opened at 1250 A: +0.27, +10.7, +5.9, +4.2, +4.3 % beyond the table; opened at 1000 A every gap answers. In the docstring and the notes for S29, held by `test_a_gap_opened_at_the_full_current_leaves_the_table`. No new row: 3-D runs at up to 11 % more flux
  would lie further in the extrapolated part of the curve (above 0.99 T at 0.1 and 0.5 mm), and the refusal is loud.
- **N3 fixed.** `demagnetise(gap)` checks as the constructor does; `gap_factor` refuses with `gapped_core.no_factor`, takes a gap to rounding and gives read-only arrays; `Cylinder` checks its axis, centre, span and radius; `serial` must be a whole number ≥ 0 (`instrument.bad_setting`).
- **N4 fixed.** 50 mV over 18 A, 2.8 mΩ (27.944 V at 20 A from 28 V); the current's 100 mA and the displays' ±(0.2 % + 3 counts) are in the data, marked as assumed, and named in the text the user reads. `LabSupply` does not model these two; the notes for S30 say so.
- **N5 fixed** (`ALNICO5_CAST["demag"]`).
- **N6 stated** [weakens]: final.md §3 and (l7), the record: ∫B dy of 3B's swing 8.223 and 8.264 mT m against the design's 8.281 and 8.310, still rising; the 1 % more in the limit is an extrapolation.
- **N7.** 43: the line `shown = 0.0 if abs(shown) < …` never acted (`math.floor` gives an integer 0, which has no sign); removed, and the text «0.00» for −4 mg is held by a test that a sign-keeping rounding fails. 26: equivalent, see S4.

## Tests
- `test_magnetostatics` **40 passed** (31 test functions before, 35 now); one run of the other touched files with the engine tests of what imports them (15 files, `t_imp1.txt`) **1006 passed**; the server's three registry tests **314 passed**; s31, s08 and the benches of s24, s25, s26, s27, s32, s46 **651 passed, 10 skipped**. No failure.
- **18 of the processed tests fail on the modules as reviewed** (`t_oldnew.txt`).
- Old results: 28 arrays of four field problems equal to the base's and to the reviewed code's bit for bit (`bitid.txt`). `emagb_magnet_grid.py`, parts 3 and 4, again: every printed number as stored.
- Joined with E-MAG-C as its processing stood on 2026-12-26, 16:25: `test_permanent_magnet` and four shared files **556 passed** (`t_joined.txt`).
- Not run: the whole engine suite (the integrator's), the browser tests.

## Mutants

| set | killed | notes |
|---|---|---|
| the review's 52 | **51 of 52** (27 before) | the patterns of 5, 7, 9, 24, 26, 33, 35, 40, 43 adapted to the processed text (40 turned round: the compensation leaves the zero error in; 43: a rounding that keeps the sign); alive: 26, equivalent |
| the processing's 26 (60–85), of the repairs | **25 of 26** | 64 and 65 (what is continued across a slit; the half of a divided neighbour) survived at first, killed after two cases were added to the linear-field test; alive: 71, `release_band` without the present core, equivalent as 26 |
| the builder's own list, the 47 patterns that still apply | **47 of 47** | seven adapted; the other two are entries of an older table, held by `test_the_factors_as_made` |

## Left open (in final.md §7 for `STATUS.md`, V61)
- The path length of LD's frame (l1): the bands of the pull and of the releasing current stand until a pull or a falling current is measured.
- Which curve the school bar has (l4); N42's line to −860 kA/m is the grade's usual shape, not a guarantee.
- What of the Hall probe's 0.5 % of the range is left after the compensation; whether LD 726 890 is Manson's supply (l5).
- 3B's swing on refined edges, B_r fitted there (l7).
- Round iron in the solver is a first-order staircase (l8).
- For E-MAG-C: nothing left; its processing uses the corrected curves.

## Files changed by the processing
`lfphys/lfphys/core/em/magnetostatics.py`, `lfphys/lfphys/core/data_alloys.py`, `lfphys/lfphys/theories/models/iron_core.py`, `instruments_magnetic.py`, `instruments_mechanical.py` (one dead line), `instruments_electric.py`,
`lfphys/lfphys/locales/ru.json`; `lfphys/tests/test_magnetostatics.py`, `test_iron_core.py`, `test_magnet_data.py`, `test_instruments_magnetic.py`, `test_instruments_mechanical.py`, `test_instruments_electric.py`;
`lfphys/sources/magnets_2026-12-26.md`, `lfphys/sources/explore_AB3_2026-12-25/emagb_read_eclipse.py/.txt` (new), `emagb_read_alnico.py` (docstring); this `RESPONSE.md`.
