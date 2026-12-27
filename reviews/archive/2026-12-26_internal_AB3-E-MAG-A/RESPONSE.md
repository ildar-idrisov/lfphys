# Response to review AB3-E-MAG-A: `core.em.magnetic_field`, `core.em.geomagnetic`, B in closed form in `core.em.induction`

**Processed 2026-12-26** by a subagent that wrote neither the step nor the review (`../README.md`, rule 1 for responding).
Worked in the step's snapshot; the integrator merges it, moves this folder to `archive/` and adds the registry's row. The
review's text is kept as delivered.

**Decisions: all 12 findings (E1, E2, S1–S4, N1–N6) reproduced, accepted and fixed; none rejected; nothing deferred but the
limits named under S1 and S3, which go to `STATUS.md` V61 (m1), (m3).** No formula of B and no number of the record's §2, §4
and §6 changed. Four more defects were found by this processing (X1–X4) and fixed too.

Corrections tagged [error in earlier]: E1, E2, S1, S2, S3, N2–N6, X1–X4.

## Checks

Docker image `lfphys-viz`, CPU, 2 CPUs and 3–4 GB a container, `lf-ab3-p-emaga-*`, at most two at a time; mutants on copies.
«Reviewed code»: `magnetic_field.py`, sha256 d68448ca…, `geomagnetic.py` (`reviewed_files.sha256`).

| script (`response_checks/`) | output (`response_checks/out/`) | what |
|---|---|---|
| `r0_repro.py` | `r0_before.txt`, `r0_after.txt` | every finding reproduced on the reviewed code, and the same calls now |
| `r1_seeds.py` | `r1_seeds.txt` | `flux_seeds`, reviewed code against new: smooth lines equal to the bit |
| `r2_overlap.py` | `r2_overlap.txt` | overlaps against a dense sampling, 14 400 random pairs of twelve kinds |
| `r4_common.py` | `r4_common.txt` | two convex magnets, reviewed code and new, against a linear program |
| `r11_bits.py` | `r11_bits.txt` | B at 300 places, a force and two lines for 19 sources, reviewed code against new: the same bits |
| `r12_wound.py` | `r12_wound.txt` | X4: memory and time of a thick «wound» winding |
| `r6_segment.py` | `r6_segment.txt` | N4: the segment's B and `reciprocal_linkage`, base against snapshot |
| `mutants_p.py` | `mutants_p.txt` | the review's 62 mutants (5 strings follow changed lines) and 47 of the new code |
| `mutants_b.py` | `mutants_b.txt` | the step's own mutants that lie in changed lines |
| the step's fuzz script | `fuzz.txt` | N5: junk into every argument |
| pytest | `tests_final.txt`, `tests.txt` | the touched modules and what imports them |
| the review's `t5b`, `t5c`, `t7`, `t9` | `reviewers_scripts_before.txt`, `reviewers_scripts.txt` | on the reviewed code (without `t5b`) and on the fixed one |
| the new tests on the reviewed code | `new_tests_on_the_reviewed_code.txt` | 21 of 35 fail, and one old test with new lines; the others hold what only a mutant could break |

On the final code: `test_magnetic_field`, `test_geomagnetic`, `test_codes`, `test_i18n_engine`, `test_layers`, `test_boundary`,
`test_licences` 703 passed (668 before; 159 and 9 in the two new
files, 125 and 8 before; no old test was weakened); `test_induction` 63 passed;
`test_circuit_devices`, `test_iron_core`, `test_magnetostatics` 124 passed; `visualizations/tests/test_site_registry.py` 157 passed.
The 86 design numbers (`emaga_design_numbers.txt`): the same digits. The whole engine suite is the integrator's. E-MAG-C's three test files with the new modules (a private copy): 59
passed. The new tests on the reviewed code: 21 of 35 fail, and `test_refusals` with its new lines.

## Findings

### E1 (error) — a line that meets a magnet's side at a small angle stalls — **fixed** [error in earlier]
**Verified:** the review's seed ends «steps» on the reviewed code, and `t5c` gives the review's counts. **Change:** the review's fix, in
`_trace_lines`: a hop across the surface that lands inside ends the line there, «magnet», at however small an angle. For less
than 10⁻³ rad see X2. **Tests:** `test_lines_that_meet_a_side_at_a_small_angle_end_at_the_magnet` (78 seeds beside the
middle of a cylinder's and a bar's side, the review's own seed, given angles 3·10⁻³, 9·10⁻⁴, 3·10⁻⁵ rad); fails on the reviewed code.
**After:** `t5b`, `t5c`: 0 stalled lines everywhere, the ring's picture in 2 s instead of 100 s.

### E2 (error) — `near` crashes at zero current — **fixed** [error in earlier]
**Verified:** IndexError for I = 0, `0 * coil`, I = 0 with the Earth's field, two opposed coils. **Change:** no coefficient
above the threshold → `[0.0]` and the uniform part; `Near` refuses an empty or non-finite series; the sum no longer divides by
the radius, so that a series in a tiny ball does not overflow (values move by round-off). **Test:** `test_near_without_a_current`; fails on the reviewed code.

### S1 (should-fix) — overlaps that are to be refused are accepted — **fixed**, with two limits stated [error in earlier]
**Verified:** `t7` and `t9` on the reviewed code give the review's counts; in some other places it did refuse, but only after 55
and 99 s of integration (`no_convergence`). **Change:** every force function first asks `_meet` for each source of the field, by one of
these, in either order:
- a wire (or a turn without a section) against a magnet, a winding or turns: halving of the wire by the signed distance, which changes no faster
  than the way along it: exact to 10⁻⁵ of the size, the radii counted (`_run`); two wires: segment against segment (`_wires`);
- a winding against a cylinder, a sphere, a cuboid: the magnet's hull is convex and so is the distance outwards of the innermost
  turn, which decides it to 10⁻⁵ (`_in_section`): the review's proposal (b) without a sampled outline;
- two convex magnets: the projections, accelerated (X3).

The limits, stated in the docstrings of `_meet` and `force_on_current`, in the record §8 and in STATUS (m3): a ring magnet against an extended body and two windings are still looked
at in some 10⁴ places; a wire without a radius may cross a layer without thickness (it passes between the turns, and both forces exist
and are opposite, tested). **Tests:** a wire through plates down to 1 µm; magnets of 3 mm in the copper, across a layer, a flat winding and a
turn, for the three shapes; a ball and a wedge in the mouth of a bore, a plate aslant with one edge in the copper, a small coil in a ring's wall; bodies that
touch are not refused; a magnet of another module by its outline. All but the ring's wall fail on the reviewed code.
**After:** missed 0 of the overlaps that the sampling saw, no false alarm, 0.3–1.6 ms a pair; the review's `t7`, `t9`: 0 accepted, 0 not seen, in every row.

### S2 (should-fix) — `flux_seeds` gives meaningless seeds across a wire — **fixed** [error in earlier]
**Verified:** the review's nine seeds to the digit. **Change:** only the panels that still change are halved, up to 40 times; if
some have not settled by then (10⁻¹⁴ of the line) the call is refused with `magnetics.no_convergence` and the place. A jump of B
settles: across a magnet's side the seeds move by 3·10⁻⁹ m against before, on smooth lines not by a bit. A
quadrature's place that falls on a magnet's side takes the B beside it instead of a refusal. The number of seeds is
limited to 100 000 (10¹⁸ gave a MemoryError). **Test:** `test_seeds_across_a_wire_and_across_a_jump`; fails on the reviewed code.

### S3 (should-fix) — M5's verdict is stated for «the gap's volume» — **fixed** [error in earlier]
**Verified** with the step's own script, extended by the regions (`emaga_map_refinement.py`, part (d)): two slabs a side, the
whole gap 13 % at most, r.m.s. 0.79 %; 0.8–2 mm off the faces 13 %, 2–4 mm 4.6 %, 4–6 mm 1.3 %, farther 1.1 %: the review's
numbers. The motor: r.m.s. 1.4 %, on the coil's sides 1.6 % and 0.51 %, the same; the largest in its whole gap is 37 % here, 31 %
in the review: the largest of a random sample depends on the sample. **Change:** the record §5 (a table by region, linear and cubic), `final.md` §3,
the text for STATUS (m1). The code is unchanged; a finer or gentler grid is the world's choice, so (m1) stays open.

### S4 (should-fix) — half of the reviewer's mutants live — **fixed**
**Change:** a test for each of the places named: the `side` of a square coil and of a cuboid, a stored map's `scale`, `near`
with a reversed and shifted coil and with uneven turns and at 0.7 of the distance, the default point of the torque, a ring's bore, the skin of a sum, two rods on one axis, a
dipole or an off-centre wire in a magnet, `Load.error`, a false closure, `max_turn` and the default `max_step`, the refinement and the skew
line of `flux_seeds`, the far side of `from_solution`'s box, thick windings below two thicknesses, a wound corner, `SIGMA`, the range of heights. **After:** **59 of the 62 mutants killed** (29 before). The three left cost digits only: 5 (a segment's far-field switch at 10⁵
instead of 100 lengths: 2·10⁻¹² of B), 12 (the last level of the thick windings' rule: 6·10⁻¹¹ instead of 5·10⁻¹² beside a corner in the
copper), 55 (which of the places 4·10⁻⁹ of the size beside an edge `_beside` takes). Of 47 mutants of the new code 45 are killed; the two
left change no result beyond round-off (71: `flux_seeds` halves more often for the same seeds; 106: two lines without a radius cross within 3·10⁻⁹ of their size instead
of 10⁻⁹). Of the step's own mutants the 17 in changed lines were run again: 16 killed; one (96) changes nothing now, since the hop itself ends the line.

### N1 (nit) — `force_on_current` ignores the path's own radius — **fixed**
Both radii count (S1's `_run`, `_wires`): 2 + 2 mm at 3 mm is refused, at 4 mm it is not. Wires joined at their ends, two parts of one circuit, may
overlap within four such distances of the joint. **Test:** `test_the_radii_of_wires_count`; fails on the reviewed code.

### N2 (nit) — a line into a thick wire ends as «map» — **fixed** [error in earlier]
A word of its own, «wire» (`Line`'s docstring). **Test:** `test_a_line_that_runs_into_a_thick_wire_ends_at_the_wire`; fails on the reviewed code.

### N3 (nit) — `from_solution`'s docstring — **fixed** [error in earlier]
The docstring now says that the table ends at the outermost cells' centres within the box, up to a cell short of it. **Test:**
`test_a_solutions_box_holds_the_cells_whose_centres_lie_in_it`.

### N4 (nit) — «no old output changed» — **fixed** [error in earlier]
**Verified:** 1029 of 2.4 million components of the segment's B differ, by up to 1.1·10⁻¹² of |B| in this processing's norm (1.3·10⁻¹² in the
review), and 2 of 120 values of `reciprocal_linkage` by 8·10⁻¹⁶. The sentence is corrected in the record §1 and `final.md` §1, §7 (m4); the code
stays: the new digits are the better ones.

### N5 (nit) — junk without a code — **fixed** [error in earlier]
`source(d)` with a missing, unknown or unfit field → `magnetics.bad_input`; `lab_vector` of junk → `geomagnetic.bad_input`; `force_parallel` refuses a
negative diameter; `0 * Magnet(…)` works for every body and can be stored. The step's fuzz script: 20 kinds of an uncoded answer before, 6 now: an array where a word or a flag is
expected gives numpy's ValueError, and a line 10³⁰⁰ m long only takes long. `final.md` §2 no longer says «everything». **Tests:** `test_junk_in_a_stored_source_and_in_the_wires_diameter`,
`test_a_source_times_zero`, `test_geomagnetic.py::test_refusals`; fail on the reviewed code.

### N6 (nit) — the rule by which a line closes — **fixed** [error in earlier]
Stated in `field_line`'s docstring, and bounded: within 1000 `tol` of its seed, but no farther off than a thousandth of the
line's length. The review's helix now runs on at `tol` = 10⁻⁵ too. **Test:** `test_a_narrow_helix_is_not_a_closed_line`; fails on the reviewed code.

## Found by this processing

- **X1** [error in earlier] Beside another body more than ten times smaller, or with a length asked far below the
  magnet's size, lines ended at a magnet as «source» or «map», with `through=True` too. What counts as «on the surface» was 10⁻⁸ of the
  *smallest* body, less than the 10⁻⁹ of the *largest* within which that one gives no B. Now the larger of the two. Test:
  `test_lines_beside_bodies_of_very_different_sizes`; fails on the reviewed code.
- **X2** [error in earlier] A line that meets a side at less than 10⁻³ rad ended «map» (no step was short enough): «magnet». Tested with E1.
- **X3** [error in earlier] Two convex magnets: the alternating projections creep between nearly parallel faces and gave up. 338 of 3164
  overlapping pairs of cuboids passed for a touch, up to 1.0 % of their size deep, where the docstring promised 10⁻⁴. With
  every second step to the edge in which the two tangent planes meet: 1 of 3164, 1.2·10⁻⁵ deep, no false alarm, and
  0.15 ms a pair against 8 ms. Test: `test_magnets_that_overlap_at_a_small_angle_or_along_their_axis`; fails on the reviewed code.
- **X4** [error in earlier] The memory of a thick «wound» winding (LD's coils): beside its corners and in its copper each place takes some 10⁵–10⁶ nodes, but
  the batches were cut by the nodes across the layers only, so that 120 places took 0.3 GB, 300 took 0.8 GB and 6000 were killed at 4 GB.
  The review's picture (0.23 GB) lay in the plane y = 0, away from the corners. The corner is now summed in batches of its own (`_corner`): 0.13 GB for
  the 6000 places, the same bits. Test: `test_the_memory_beside_a_wound_winding`; fails on the reviewed code.

## Left open (→ `STATUS.md` V61)
- (m1) M5's map: 0.3 % of B₀ on the wire's line only (S3).
- (m3) Overlaps with a ring magnet or between two windings are sampled (S1).

