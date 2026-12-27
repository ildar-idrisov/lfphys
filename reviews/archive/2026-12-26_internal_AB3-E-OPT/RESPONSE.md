# Response to review AB3-E-OPT: the optics for S35 (sectors, the torus, the light guide, acrylic, two closed forms)

**Processed 2026-12-26** by step P-EOPT, a subagent that wrote neither the code nor the review (`../README.md`, rule 1 for
responding), under the integrator's brief for AB3. Worked in the step's snapshot; the integrator merges it. The review's
text is kept as delivered.

**Decisions:** all ten findings hold; each was reproduced first. O1 … O10 fixed. O1's suggested fix, the stream `[1, seed]`, was not
taken: it would only have moved the fault to other pairs of seeds. Four faults more were found on the way (at the end).
[error in earlier]: O1 (a biased share with the default seeds), O2, O3 and the round-off start (light reported in the guide that had
left it, or lost where it stands), O6, O9. No number that the step reported changes beyond its stated error.

## Environment and checks

Docker image `lfphys-viz`, CPU only, at most two containers at a time, 2 CPUs and 3 GB each, `--user` the host's. Mutants on a
copy inside the container. Scripts and outputs are in the step's work folder, `process/`, outside the repository.

| script | output | what |
|---|---|---|
| `scripts/probe.py` | `out/probe_before.txt`, `out/probe_after.txt` | every finding's cases, on the reviewed and on the final code |
| `scripts/legs.py` | `out/legs_before.txt`, `out/legs_after.txt` | the bias of equal seeds, 60 pairs of runs, also for light that goes on |
| `scripts/tangent.py`, `top.py`, `creep.py` | printed | tangent starts at 24 places around each wall against the wall's curvature, at the top of a bend; rays that come to creep |
| `scripts/same.py` | `out/same.txt` | the reviewed and the final `light_guide.py` side by side with the same random numbers |
| `scripts/mutants.py` | `out/mutants_*.txt` | own mutants that undo or bend the fixes; the reviewer's and the author's lists read from their own files |
| `scripts/guard.py` | `out/guard.txt` | what single lines of the wall rule decide on rays on and near the walls |
| the review's and the step's scripts, unchanged | `out/*_after.txt` | on the final code (`edges.py` ends at the fan, which is refused now; its other cases are in `probe.py`) |
| the new tests on the reviewed code | `out/neg_control.log` | negative control |

Results in brief:

- **The physics did not move.** With the same random numbers 28 096 arrays of 96 runs (57 944 130 wall hits), reviewed against final
  code, are the same bit for bit. Control, the new streams: 11 752 of them differ.
- **Tests:** the touched modules and those around them **1062 passed** (977 before), the modules that import
  `rays`, `numerics` and `ray_optics` **324 passed**. 21 test functions, 85 cases added.
- **Negative control:** 65 of the 85 added cases fail on the reviewed code. The other 20 pin what was right and
  untested: O5's gaps, O7, and the starts on a wall that were followed rightly before.
- **Mutants:** the review's 56: **54 killed** (43 before; no. 17 on its line's successor), 34 and 44 left, round-off only, as the review says. The author's 55: all killed. Own
  63, which undo or bend each fix: **61 killed**; the two left change no share and no place on 80 000 rays on and near the walls
  (`scripts/guard.py`, `out/guard.txt`: only after how many reflections a ray along a wall is given up).
- **Independent tracer** (the review's `indep_guide.py`, new streams): twelve guides, differences of −0.62 to +0.59 points, χ² = 8.8 for 12 (13 before)
- **The design's bend table** (the step's `repro_guide.py`, new streams): 144 comparisons, rms 0.90 of the joint error, none above 3 (0.91 before)
- **Translations of the pages** (`visualizations/tests/test_i18n.py`): 91 passed; the 44 cases that run every world were stopped after 26 minutes, without a
  failure until then → STATUS (o7).
- Not run: the whole engine suite (the integrator's), the browser (nothing is drawn here), the worlds' tests again (no world
  uses the changed lines; `rays.py`, `materials.py` and `codes.py` are as reviewed, `numerics.py` and `core/data.py` changed in
  texts only).

## Findings

### O1 (should-fix): `launch` and `trace_guide` share their random numbers when their seeds are equal — **fixed** [error in earlier]

**Checked:** `seeds.py` as delivered gives the review's table. In 60 pairs of my own the turn of 6 mm in a jacket keeps
+0.232 ± 0.033 points too much with equal seeds (7.0 σ; control with two different pairs +0.004 ± 0.028).

**The suggested fix is not enough.** NumPy fills a short seed up with zeros, so `default_rng([1, 0])` and `default_rng(1)` are the
same stream (checked, NumPy 2.4.6): with `[1, seed]` in `launch`, `launch(seed=0)` and `trace_guide(seed=1)` would share one.
Light that goes on (`trace_guide(guide, lam, light)`) with the seed of the first trace also met the first trace's chances again.

**Change** (`light_guide._random`): an integer seed with a spawn key, `SeedSequence(seed, spawn_key=(leg,))`; `launch` has none (its
rays are the same as before), every trace in a row its own `leg`, which `GuideLight.legs` counts. A `Generator` is used as it is.
Anything else than an integer ≥ 0 or a `Generator` is refused.

**Verified:** `test_equal_seeds_give_launch_and_trace_streams_of_their_own` (seeds 0, 1, 2 against 0, 1, 2),
`test_light_that_goes_on_meets_new_chances`, `test_seeds`; the bias is gone: −0.020 ± 0.026 points in my pairs, −0.026 ± 0.034 in the
review's script. The mutant `[1, seed]` is killed.

### O2 (should-fix): a ray along a straight wall walks out of the guide — **fixed**, in bends too [error in earlier]

**Checked:** the 6.02 and 9.01 mm come out. The same happens **in a bend**, which the review did not look at: a core ray tangent to the
wall at 137° or 180° around it with a transverse part of 0.2 ended 157 mm to 3·10¹⁷ mm from the axis, power 1, "guided"; a
cladding ray tangent to the core's wall on the bend's inner side went through the core as if it were cladding.

**Change** (`_Tube.wall`, `_Ring.wall`, `_walls`): a ray "runs along" a wall when its way to the next meeting stays within
`ALONG` = 10⁻⁹ of the wall's radius of it. A start of that kind is refused (`guide.bad_input`, with the ray's number and what to
do); a ray that comes to run so later is given up at once and counted as `unfinished`. In a bend, where every line meets a wall, a
ray for which no wall is found is given up too, never let through as light in the guide.

**Verified:** `test_a_tangent_start_on_a_wall` (two straight parts, two bends, three walls, 24 places, three directions, drawn and
not: refused exactly where the wall's curvature, written in the test, runs into the way),
`test_no_ray_near_a_wall_leaves_the_guide_unseen`, `test_a_ray_that_only_touches_a_wall_goes_on`,
`test_parallel_to_the_axis_at_the_top_and_the_bottom_of_a_bend`, `test_a_wall_that_is_not_found_is_no_way_out`.

### O3 (should-fix): the outermost ray of a fan stands still in a bend — **fixed** [error in earlier]

**Checked:** 20 000 reflections of length 0; in the review's scan 1.4 to 16.5 s of CPU for 2000 of them.

**Change:** the same rule. A fan `np.linspace(-a, a, 9)` that starts in the bend is refused at its ray 8 (sense −1: 0); behind a
straight part the ray is given up at its first wall in the bend. The module's docstring gives the numbers for rays just inside. A
ray 10⁻⁵ a inside makes the turn, as the review found.

**Verified:** `test_a_fan_across_the_end_with_its_edges`, `test_how_near_a_wall_a_start_may_be` (10⁻¹⁰ a inside refused, 10⁻⁸
unfinished, 10⁻⁵ with the number of chords the bend's geometry gives); the review's scan (`scripts/edge_scan.py`, a refusal counted as an answer): on the wall and 10⁻⁹ a inside refused, the
others with the review's numbers of reflections.

### O4 (should-fix): light that goes on is not checked against the new guide — **fixed**

**Checked:** all 2000 rays "guided" in the core of half the radius; 650 nm goes on at 500 nm.

**Change** (`_goes_on`): refused (`guide.bad_input`) unless the wavelength, both radii, both indices, absorptions and group indices
are the same (to 10⁻⁹). The same fibre made anew is the same fibre: media are compared by their numbers. The docstring offers "the end
or a station of another trace" and says that a joint of two fibres is a new start with P, D and `core`.

**Verified:** `test_light_goes_on_only_in_its_own_fibre`, twelve other guides, each number alone among them.

### O5 (should-fix): wrong codes that the tests let pass — **fixed**

**Checked:** the 13 survivors survive. The table's nine rows are ten mutants.

**Change:** a test for each row, each with a second method: the jacket's share against a walk from circle to circle (5), the
cladding's own κ (1, 2), a bend of 3 mm in water against `trace_scene` and a straight part in water against Fresnel (0, 21), light
lost in an earlier section (23), a station in a bend of sense −1 against the mirrored light (28), `straight_transmission` from
water against launched rays (10, 11), the block's top and bottom (38). Mutant 1, which the review counted as harmless, is killed
as well.

**Verified:** the ten and mutant 1 are killed. 31, 34 and 44 change round-off only, as the review says: 31 is killed now by the start-on-a-wall tests, 34 and 44 stay.

### O6 (nit): decimal points in the Russian texts — **fixed** [error in earlier]

**Change:** commas in the five texts (`locales/ru.json`, `ru_additions.json`). **Verified:** `test_the_texts_of_the_acrylic_and_of_the_fibre`
finds no digit, point, digit in them but the licence's «CC0 1.0».

### O7 (nit): the interval and the double root of `real_roots` — **fixed**

**Checked:** t² − 1 and t² as the review has them. **Change** (docstrings of `numerics`): rising roots in [lo, hi), falling ones in
(lo, hi]; a double root is left out or comes out as a close pair. No code changed. **Verified:**
`test_roots_at_the_interval_s_ends_and_double_roots`.

### O8 (nit): inputs that slip through — **fixed**

**Change:** finite and > 0 checks: the wavelength, `n0`, `na`, the loss, the length, the weights' sum; `lateral_shift` a finite t ≥ 0;
`apparent_depth` a finite depth; both indices finite. From the critical angle on (to round-off) `refraction.total_reflection`, also in
`straight_transmission` from a denser medium. No new code. **Verified:** 17 new cases in `test_refusals`, 7 in
`test_flat_boundary_refusals`; a point seen 10⁻¹⁰ (in sin² α) below the critical angle still has its place.

### O9 (nit): five samples at 589 nm — **fixed** [error in earlier]

**Checked** in the step's record: four tables hold 589 nm (1.4851, 1.4867, 1.4918, 1.4928), the fifth begins at 600 nm (1.4868).
**Change:** the validity of `pmma_beadie2015` says so, EN and RU. **Verified:** the test of O6.

### O10 (nit): the growth of round-off belongs in the docstring — **fixed**

**Change** (`light_guide`'s docstring): at most 10⁻¹¹ mm after 90°, 10⁻⁸ after 180°, 2·10⁻² after 360° at 25 mm, and what follows: no
point-by-point comparison of single rays after a whole turn. **Verified:** `quarter.py` on the final code: the review's figures to the digit (1.2·10⁻¹¹, 7.6·10⁻⁹, 2.2·10⁻² mm).

## Found beyond the review

1. **A start on a wall that round-off puts outside it** [error in earlier], fixed. P = (a cos φ, 0, a sin φ) lies outside r = a by
   10⁻¹⁶ mm for 40 % of the angles at a = 0.49 mm. On a bend's inner side a core ray going outwards from there was followed *outside* the
   core to the wall's next crossing (`_Ring.wall` looked for the first way out and found the second). Such a ray now stands on the
   wall: `test_a_start_on_a_wall_is_the_start_just_inside_it`. `launch` makes none.
2. **`launch` from a medium denser than the core** gave rays without a direction (NaN): with n = 1.6 outside and `na=1.6` 114 of 1000,
   at 80° all. Refused: the aperture is at most the smaller of the two indices.
3. **λ = NaN** gave shares of zero without a word. Refused (O8's check).
4. **Light that goes on with the first trace's seed** met the same chances again (O1). In 60 pairs no bias of the share was seen
   (−0.068 ± 0.037 points at most), but the numbers were the same.

## Left as it is

- Rays just inside a wall (10⁻⁷ a and nearer, not yet "along" it) still run out of `max_hits` and count as `unfinished`: they do creep.
  Stated in the docstring; no launched ray of the runs above did.
- At the top of a bend a cladding ray on the core's wall, tilted by 10⁻¹⁵ against it, may be refused though it would just leave.
  The text says how to start; no other answer than the refusal or the right one was seen.
- A single ray after a whole turn stays irreproducible between machines (O10). That is the bend's geometry, not a fault.
