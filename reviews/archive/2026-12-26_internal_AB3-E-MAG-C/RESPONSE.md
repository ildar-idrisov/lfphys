# Response to review AB3-E-MAG-C: `theories.models.permanent_magnet`, `magnetic_needle`, `iron_filings`

**Processed 2026-12-26** by a subagent that wrote neither the step nor the review (`../README.md`, rule 1 for responding).
Worked in the step's snapshot; the integrator merges it, moves this folder to `archive/` and adds the registry's row. The
review's text is kept as delivered (sha256 b78815fffdfb259b…).

**Decisions: all 10 findings (E1, E2, S1–S3, N1–N5) reproduced, accepted and fixed; none rejected, none deferred.** What stays
open goes to `STATUS.md` V61: (n3) the filings' share on the screen, (n6), (n7) below. Two findings are heavier than the review says: E2 at the
place where the far sum took over (a factor of about 30 for a 40 × 40 × 2 mm plate, not 4), and N1, which happens with the
default cells too: there one sentence of the review does not hold (under N1).

Corrections tagged [error in earlier]: E1, E2, S2, S3, N1–N5.

## Checks

Docker image `lfphys-viz`, CPU, 2 CPUs and 3 GB a container, `lf-ab3-p-emagc-*`, at most two at a time; mutants on copies.
E-MAG-B's curves: `core/data_alloys.py` of its snapshot as processed (sha256 2a72f634a8347598…; the finished one), merged into a copy of the tree
(«the merged tree»). «Reviewed code»: `permanent_magnet.py`, `magnetic_needle.py`, `iron_filings.py` as the review had them.

| script (`response_checks/`) | output (`response_checks/out/`) | what |
|---|---|---|
| `e2_far.py` | `e2_far.txt` | the far sum of 13 shapes × 5 sets of cells and states: the reviewed rule, the review's repair, the same with 5 Gauss nodes, the rule taken |
| `n1_load.py` | `n1_load.txt` | what Gauss's rule gives, and says of its own error, against the closed form: school's bars and 14 unlike pairs in contact |
| `all_calls.py` | `all_calls.txt` | the fixed code: E1 against `force_on_magnet` at 12 places, S2's and N2–N5's calls |
| `h_by_gap.py` | `h_by_gap.txt` | the lowest and highest H in every arrangement by the gap: where NdFeB is refused, where H turns along J |
| `mutants.py`, `mutants_list.json` | `mutants_review.txt`, `mutants_processing.txt`, `mutants_step.txt` | the review's 78 mutants (11 strings follow changed lines), 40 of the new code, the step's own 84 |
| the new tests on the reviewed code | `new_tests_on_the_reviewed_code.txt` | 19 of 78 fail; three of them only because the reviewed `named` refuses E-MAG-B's new NdFeB line |
| pytest | `tests.txt` | the touched modules and what imports them |

On the final code, in the merged tree: the step's three files 78 passed (59 before); with `test_codes`, `test_i18n_engine`, `test_layers`, `test_boundary`, `test_licences`, `test_magnetic_field`, `test_geomagnetic`,
`test_magnet_data` 769 passed. In the snapshot alone 750 passed, 6 skipped (they wait for E-MAG-B's curves). With A's `magnetic_field.py`, `geomagnetic.py`, `induction.py` as processed: 78 passed. No test was weakened; one was
replaced (the NdFeB line's end moved). The numbers of `emagc_needle.txt` did not move; `emagc_magnets.txt`, `_mesh.txt`, `emagc_filings.txt` are made again. The whole engine suite is the integrator's.

Mutants, all on the final code: the review's 76 of 78 killed, the processing's 40 of 40, the step's own 83 of 84 (the one left turns the far sum off: slower, not wrong).

## Findings

### E1 (error) — `pull` is wrong by newtons for bars side by side — **fixed** [error in earlier]
**Verified:** the review's numbers come out (AlNiCo alike 17.77 N at 1 mm for 4.75). **Change** (`_sheets_on_sheets`): the review's
fix for the two logarithms, `lu = log(r + u) − ½ log(v² + w²)`, 0 where v = w = 0 (its factor is 0 there), `lv` likewise; the arctangent as
sign(w)·arctan2(uv, r|w|), so that w = 0 needs no guard either; the filter that threw whole terms away is gone, and with it every way for a
NaN to pass as a 0. **After:** twelve arrangements of rigid bars (level, flat, corner to corner, touching, shifted along one edge) equal A's
`force_on_magnet` to 10⁻⁷; the school's bars side by side equal `load` to 5·10⁻⁴ in contact, 5·10⁻⁷ from 0.1 mm on (`load`'s own error). **Tests:** `test_the_pull_where_edges_lie_in_one_line`,
`test_the_pull_of_a_level_pair` (against −dE/dg too, as the review asks), `test_the_school_bars_side_by_side`; all fail on the reviewed code. The forces
side by side, which no document gave, are now in the record (§3), in `final.md` and in `emagc_magnets.txt`, with their cell errors (`--mesh`).

### E2 (error) — B of a bar wider than long is wrong near it — **fixed**, by a rule of its own [error in earlier]
**Verified** with places where the far sum begins, where it is worst: 2 % (6 × 60 × 15 mm), 5 % (19 × 50 × 10), 78 % (20 × 20 × 3), a factor of 28 (40 × 40 × 2; in random
states 35). **Change** (`_far_nodes`, `_far_charges`, `_H_own`): the far sum begins at 0.8 of the *largest* side; the number of Chebyshev nodes a direction comes
from the ellipse in which the point's 1/r is analytic, n = 16·arsinh 1.6 / arsinh(1.6·largest/size), 6 at least, in place of the review's 16·√(size/largest); a cell's
charge goes to the nodes by as many Gauss points as integrate their polynomials exactly, ⌊(n + 1)/2⌋, not a fixed 5 or 8. **After:** 1.5·10⁻⁸ at most for the school's bar, its
pieces, slabs, rods and a cube, 5·10⁻⁸ for the plate, 8·10⁻⁸ for a 0.1 mm sheet, whatever the cells and the state. The school's whole bar keeps its (6, 8, 16) nodes. **Test:**
`test_the_far_sum_whatever_the_bars_shape` (six shapes; one cell and few cells in a random state, from 0.4 to 1.2 of the border); four of the six fail on the reviewed code.
The review's repair is as good (1.4·10⁻⁸ at most; and it is right that five Gauss nodes a cell are too few: 2·10⁻⁵ to 10⁻⁴ is left for a bar of one cell); the rule taken was preferred because its node numbers and its Gauss points follow from the error asked, not from trials.

### S1 (should-fix) — the tests let 26 real mutants live — **fixed**
**Change:** tests for every one the review names: unlike and unequal bars in mirror places, an outer field that is nearly symmetric, a stored bar that goes on with what it
has lost, `stands` and `drag` against sums of their own, the default `hop` and the streams of spins, the sign after `settle`, `B(H)` off H = 0, J for H > 0, `low` beyond the curve,
bars turned by small and right angles, a coil's pull to 10⁻⁴, overlaps that only an edge-by-edge axis finds, bands that pass ±π, `largest`. **After:** 76 of its 78 are killed (48 before). The two that live: the opposite of the last direction after a stop in place of the pull's (the same: a needle that friction has stopped can only turn back), and
`max_step=inf` in `swing`, a safeguard only (the error control alone finds the same swings in every test). The processing's own first run left two of its 40 alive, one of them E2 itself with the new nodes; both are killed now.

### S2 (should-fix) — a magnet or a wire inside a bar is accepted as the outer field — **fixed** [error in earlier]
**Verified:** as the review says. **Change:** one check, `_clear`, for `equilibrate`, `pull` and `load`: another bar by its faces, a magnet, wire, winding or dipole of `core.em.magnetic_field` by A's
`_meet` with the bar's outline, anything else by its `inside` at the bar's cells or nodes; `magnetics.inside_magnet`. A touch, a wire along a side, a bar in a coil's or a ring's bore pass.
**Test:** `test_what_lies_inside_a_bar_is_refused`, `test_when_two_bars_overlap`. It runs on A's code as built and as processed.

### S3 (should-fix) — how many filings stand or slide is said for a stand-in — **fixed** [error in earlier] [weakens]
**Verified:** the review's shares come out for its four sets. **Change:** `emagc_filings.py` takes the bars of the bench themselves: each material alone and in pairs, pole to pole and side by side, at
1–100 mm, on both cards, 51 sets of bars. One bar: 36, 16, 41 % of the rods would stand up or slide (AlNiCo, ferrite, NdFeB; 18 cm along the bar), two bars 10–74 %, as far as
5 cm from the nearest bar. The table is in the record (§5); the module's text, `final.md` §3, §7 (n3), §8 follow; W29 is to take the share from `stands` and `drag` of its own point.

### N1 (nit) — `pull` keeps quiet when its quadrature has not settled — **fixed**, and more than a nit [error in earlier] [weakens]
**Verified**, and worse: the review finds the default cells fine; for unlike bars in contact and turned a little about their axis they are not (0.3–2 % of the forces' sum off, 0.85 N of 45 N, up to 27 CPU s; `n1_load.txt`), and
`load`'s stated error, 6·10⁻³ of the sum or more in every such case, shows it. **Change:** `pull` refuses with `permanent_magnet.no_convergence`
where that error is above 10⁻³ of Σ|qB| (the school's bars: 5·10⁻⁴ at most in contact, 10⁻⁵ from 0.1 mm on); `load` gives its value and error as before. **Test:** `test_a_pull_that_does_not_settle_is_refused`. A closed form
for tilted rectangles would end it: V61 (n7); no world of AB3 needs one.

### N2 (nit) — `source` breaks without a code — **fixed**
**Change:** a missing, unknown or unfit field, a state of the wrong shape, NaN, `low` above 0, J without H: `permanent_magnet.bad_input`; a line without an end is written as `"H_min": null` and read back. **Test:**
`test_a_broken_description_is_refused`, `test_a_bars_state_is_stored_to_the_bit`.

### N3 (nit) — `Swing.margin` is infinite at an exact tie — **fixed**
**Change:** 0 where the needle is left at rest and the slope there is not restoring; ∞ stays for a field of 0, where nothing is decided. **Test:** `test_the_margin_of_a_tie`.

### N4 (nit) — `g` is not checked, `drag` without friction — **fixed**
**Change:** `g` a finite number, 0 or more, in `threshold`, `stands`, `settle`, `drag`; `drag` is 0 where nothing pulls and ∞ where a pull meets no friction or a rod is lifted. **Test:** `test_refusals`, `test_what_the_rods_leave_out`.

### N5 (nit) — three sentences — **fixed**
(a), (b), (c) as the review asks, in the passport, `ru.json` and `pull`'s docstring. The numbers behind them come out: J at +36 kA/m 1.000 (AlNiCo), 1.007 (ferrite, µ_rec 1.06; 1.012 with 1.1), 1.002 (NdFeB) of B_r; +48.1 % N to S, +98.4 % N to N.

## Found by the processing
- **E-MAG-B's curves moved while this review was processed** [neutral]: ferrite µ_rec 1.06 for 1.1, NdFeB's line only to −860 kA/m, a second shape for sintered AlNiCo. `MagnetMaterial.named` would have refused B's new NdFeB line
  (its end lay above the −955 kA/m set here); it takes the nearer of the two ends now. The ferrite's numbers moved by 1 %, everywhere they stand. Ferrite's cell error for like poles at 1 mm is 0.2 %, not 0.05 (passport).
- **Like NdFeB poles 1 mm apart lie at the end of that line** [weakens]: −846 of −860 kA/m with the default cells, refused at 0.8 mm, and with `cells=(6, 12, 72)` already at 1 mm. For W29: `final.md` §8; V61 (n6).
