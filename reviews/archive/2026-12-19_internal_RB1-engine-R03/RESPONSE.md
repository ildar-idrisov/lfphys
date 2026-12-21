# Response to review R-E3 (RB1 build): R03's engine — `core.quantum.sorkin`, `core.quantum.line_spectrum` and F3's far-field floor

**Processed 2026-12-19** by step P-E3 of the RB1 build (a subagent that wrote neither the review nor the reviewed
modules; `reviews/README.md` rule 3). The review's text, scripts and outputs are unchanged; after the move to
`archive/` only the root paths of `scripts/run.sh` and `scripts/heavy.sh` were fixed (marked by a comment).

Code state: HEAD 6f39e5a + the uncommitted R03 engine files (the integrator commits): `lfphys/lfphys/core/quantum/
sorkin.py`, `line_spectrum.py`, `lfphys/tests/test_sorkin.py`, `test_line_spectrum.py`, `lfphys/lfphys/codes.py`,
`lfphys/tests/test_codes.py`, `lfphys/lfphys/locales/ru.json`, and the kept measurements
`lfphys/sources/explore_RB1_2026-12-14/r03_pe3_{runs,resolution,pad}.py` with their outputs `r03_pe3_*.txt`.
The checks of this response: `response_checks/` (scripts and their outputs; `run.sh` runs them).

## How it was checked

- Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`, `OMP_NUM_THREADS=1`), run as the user, `--cpus 4 --cpuset-cpus
  12-15`, `--memory 6g` (8g for the suite), containers `lf-rb1-pe3-*` stopped by name; the eight new families and the
  whole suite in one session of the host's heavy lock with its gate (MemAvailable ≥ 20 GB, load < 10, io < 20); no
  external request (the papers were re-read in step E3's downloaded copies).
- The review's own scripts, unchanged, re-run on the processed tree (`response_checks/*_rerun.txt`): `re3_mutants.py`
  (11 of 11 caught), `re3_line_checks.py`, `re3_sorkin_checks.py`. The response's own: `pe3_mutants_new.py` (11
  mutants of the new code, all caught), `w3_lines.py` (the world's 52 set-ups, every closure, through the new
  `check_free`); `run.sh` runs them (a repository root and this folder mounted).
- The new kept measurements: `lfphys/sources/explore_RB1_2026-12-14/r03_pe3_runs.py` (8 families: E₀Δt 0.2, 0.1, 0.05,
  0.025, 0.0125; the window X = 40; the low face moved by λ/8; h = λ/16; E 0.6–1.4 E₀, 161 energies),
  `r03_pe3_resolution.py` (the budget), `r03_pe3_pad.py` (the padding and the band limit), each with its `.txt`.
- Tests: the engine's whole suite `lfphys/tests` under the heavy lock (21:52–22:40) on a snapshot of HEAD 6f39e5a + the
  R03 engine files: **3885 passed, 23 skipped**, 4 warnings (the pre-existing ones), 47:03 (`response_checks/
  tests_summary.txt`; after it only docstrings changed, the code compared identical by its syntax tree); the related
  tests on the final tree (`test_line_spectrum` 19, `test_sorkin` 24, `test_codes`, `test_i18n_engine`, `test_layers`,
  `test_boundary`, `test_licences`, `test_run_family`): 543 passed. The world's null test needs one added line (E3-4 (b)).

## Summary

| # | severity | decision | where | verified by |
|---|---|---|---|---|
| E3-1 | error | **fixed** | `test_line_spectrum.py` (+11 tests), both docstrings | the review's 11 mutants: all caught (`response_checks/re3_mutants_rerun.txt`); 11 mutants of the new code: all caught (`pe3_mutants_new.txt`) |
| E3-2 | error | **fixed** [error in earlier] | `line_spectrum.py` docstring; resolution measured (`r03_pe3_resolution.txt`); threshold for the world (P-E3 `final.md` «For W3») | 8 new eight-closure families (`r03_pe3_runs.txt`): E₀Δt 0.2 … 0.0125, second order (p = 1.97–2.00) |
| E3-3 | should-fix | **fixed** | `test_sorkin.py` | mutants S1, S2, S3 caught |
| E3-4 | should-fix | **fixed** | `LineRecorder.check_free`, `_require`; codes `line.unchecked`, `line.face_reflects` | tests; the review's cases re-run (`re3_line_checks_rerun.txt`); W3's 52 set-ups × 8 closures pass (`w3_lines.txt`) |
| E3-5 | should-fix | **fixed** | `line_spectrum.PAD` = 64 (default of every padded function) | `r03_pe3_pad.txt` |
| E3-6 | should-fix | **fixed** (module); design §3.4 (3) → the integrator [error in earlier] | `sorkin.py` docstring; a design §6 note (P-E3 `final.md`) | `test_incoherent_backgrounds_of_at_most_two_apertures_cancel` |
| E3-7 | nit | **fixed** | `sorkin._check_form`, docstrings | `test_a_form_that_is_not_sesquilinear_is_refused`; `re3_sorkin_checks_rerun.txt` |
| E3-8 | nit | **fixed** | `sorkin.py` `ABOUT["basis"]`, docstrings, `kappa_sawant` | Sawant et al.'s Eq. 2 and 3 re-read in arXiv:1308.2022v2 |
| E3-9 | nit | **fixed** | `test_sorkin.py` docstrings | — |
| E3-10 | nit | **fixed** (a, b, d, e); **partly** (c): the copy pinned by a test, the hook → STATUS | `line_spectrum.py`, `test_line_spectrum.py` | tests; `r03_pe3_pad.txt` |
| E3-11 | nit | **fixed** | `codes.py` (own group), `test_codes.py` (`test_line_codes`) | `test_codes` |


## Findings

### E3-1 [error] — fixed: every verification the docstrings claim is now a test, and every mutant of the review is caught

The module's claim («Parseval in time ties the routes together … the second route that the tests compare with the
run's own flux record») and the test module's («… and Parseval», «the far field with the derivative per angle too»)
are now true. New tests in `lfphys/tests/test_line_spectrum.py` (the review's templates, reduced to run in seconds):

* `test_parseval_flux_equals_the_runs_own_time_integrated_flux` — a free packet on a window periodic in x (pad 1: the
  exact continuation), the run's own time-integrated flux 2λ beyond the line against `parseval_flux` (240 energies):
  1.3×10⁻⁷ of the peak measured, asserted < 10⁻⁵ (without 1/2πħ: 5.3 off);
* `test_the_far_field_with_the_derivative_and_a_taper_against_a_closed_form` — an outgoing (20°) and a returning
  (−35°) Gaussian beam: `far_field` with dF equals the outgoing beam's closed form, without dF both beams', with a 6λ
  taper the same (≤ 10⁻⁹ asserted; 1.3×10⁻¹⁴ measured); positions that are not uniform refused;
* `test_the_raised_cosine_taper` (values at the ends, half a width in, the plateau, symmetry, the hard cut);
* `test_energy_weights_are_the_trapezoid_rule` (a non-uniform grid, exact for a linear function, refusals);
* `test_outgoing_leaves_the_grazing_components_unsplit` (`kz_min`: a component at k_z = 0.176 k unsplit, one at
  0.94 k split; a lower cut splits both);
* `test_the_recorders_derived_quantities_need_the_check_and_equal_the_free_functions` (`LineRecorder.far_field`,
  `flux_at`, `parseval_flux` against the free functions with the recorder's taper; a taper changes a far field whose
  line is not zero at its ends; refused before the check; the check travels with `state()`);
* `test_check_free_covers_the_whole_width_and_the_face_layers_shape` and
  `test_the_faces_reflection_is_reported_and_can_be_limited` (E3-4), `test_a_line_run_without_lines_is_a_wave_run`,
  `test_refusals_of_the_inputs`, `test_fast_sizes_and_wavenumbers` (E3-10).

Verified: the review's `scripts/re3_mutants.py`, unchanged, against the new tests: **11 of 11 mutants caught**
(S1–S3, L1–L8; `response_checks/re3_mutants_rerun.txt`; each row ends in a pytest failure, not a patch error). The
same harness with 11 mutants of the code this response added (`response_checks/pe3_mutants_new.py`): 11 of 11 caught
(`pe3_mutants_new.txt`). The review's own second routes re-run on the new code (`re3_line_checks_rerun.txt`): Parseval
1.25×10⁻⁷, the outgoing far field 5.8×10⁻¹⁴, as before [useful].

### E3-2 [error] — fixed [error in earlier]: the time step is in the far field's resolution, measured to its order

**(a) The time step, measured to its order.** Eight-closure families of F3's G0 (S1 at h = λ/8 with the smooth faces,
W₀(s/w)⁴ over 8λ at 4E₀; the window −27.5…18.5; lines w/2 + 1.5 and w/2 + 4 over the free width) at E₀Δt = 0.2, 0.1,
0.05, 0.025, 0.0125, recorded over E 0.6–1.4 E₀ (161 energies; `lfphys/sources/explore_RB1_2026-12-14/r03_pe3_runs.py`,
`.txt`; under the heavy lock 21:30–21:49). The run at 0.1 reproduces F3's G0 on its 81 energies to 1.7×10⁻¹⁵ and the
one at 0.05 the review's s4_dt05 to 2.0×10⁻¹⁵ [useful: both reproduced]. The successive differences of κ_far fall by
4.01, 3.91, 3.99: **second order** (p = 2.00, 1.97, 2.00, E 0.8–1.2 E₀, |θ| ≤ 60°). The review's halving is
reproduced (2.9×10⁻⁶) and its estimate confirmed: against the Richardson limit of the two finest steps the run at
E₀Δt = 0.1 errs by **3.8×10⁻⁶ over |θ| ≤ 30° (also ≤ 60°)** and by **5.3×10⁻⁷ at θ = 0** (the κ_far(0, E) curve)
over E 0.8–1.2 E₀; at 0.05 by 9.2×10⁻⁷ / 1.3×10⁻⁷, at 0.025 by 2.4×10⁻⁷ / 3.3×10⁻⁸. κ_near(0) moves by 4×10⁻⁸
from 0.1 to the limit (the design's §3.2 near-field budget holds).

**(b) The full resolution**, the sum of the measured contributions (an upper bound: they are not assumed to cancel),
for S1 over E 0.8–1.2 E₀ (a long packet's curve band; the world's axis band 0.85–1.15 lies within it, its numbers are
equal or smaller; `r03_pe3_resolution.txt` (5)):

| contribution (max \|Δκ_far\|) | θ = 0 | \|θ\| ≤ 30° | ≤ 45° | ≤ 60° | measured by |
|---|---|---|---|---|---|
| the time step at E₀Δt = 0.1 | 5.3×10⁻⁷ | 3.8×10⁻⁶ | 3.8×10⁻⁶ | 3.8×10⁻⁶ | five steps, Richardson (p = 2) |
| the line's truncation (span ±18, taper 4λ) | 3.9×10⁻⁷ | 1.2×10⁻⁶ | 3.1×10⁻⁶ | 7.1×10⁻⁶ | one run at X = 40: span 18 against 34, + span 30 against 34 and taper 8 against 4 (the reference's own) |
| the grid | 1.3×10⁻⁷ | 2.6×10⁻⁷ | 4.4×10⁻⁷ | 8.3×10⁻⁷ | h = 1/10, 1/12, 1/16 against 1/8 (F3's and H16w) |
| the faces | 1.7×10⁻⁷ | 1.8×10⁻⁷ | 1.8×10⁻⁷ | 1.8×10⁻⁷ | faces moved by λ/8, λ/4 (F3's G1–G4, G1w) |
| the run's length | 6×10⁻⁹ | 1.3×10⁻⁷ | 1.3×10⁻⁷ | 1.3×10⁻⁷ | F3's T15 (1.5×) |
| the x layers; the packet's start (clear) | 7×10⁻⁸ | 8×10⁻⁸ | 8×10⁻⁸ | 8×10⁻⁸ | F3's XW1/XW4; B7 against B5 |
| **total at E₀Δt = 0.1** | **1.3×10⁻⁶** | **5.7×10⁻⁶** | **7.7×10⁻⁶** | **1.2×10⁻⁵** | |
| total at 0.05 / 0.025 | 9.0 / 8.0×10⁻⁷ | 2.8 / 2.1×10⁻⁶ | 4.8 / 4.1×10⁻⁶ | 9.3 / 8.6×10⁻⁶ | |

The span's share grows with the angle (the review's (b) confirmed at a fixed window: span 18 against 34 gives
8.6×10⁻⁷, 2.3×10⁻⁶, 3.9×10⁻⁶ at 30°, 45°, 60°, like F3's X32 against G0), and from E₀Δt = 0.05 down it dominates. Over a
short packet's bands (0.65–1.35) S1's long packet (σz = 2λ) is in its spectral tails, where the run's length and the
record's window add up to 2×10⁻⁵ at 0.6–1.4: those columns of the output are S1's, not a short packet's, and the world
measures its own short-packet screens [neutral].

**(c) The threshold, with its margin (10×), for S1 at E₀Δt = 0.1** (the world's step): **1.3×10⁻⁵ for κ_far(0, E)**,
**5.7×10⁻⁵ for the largest |κ_far| over |θ| ≤ 30°**, 1.2×10⁻⁴ for κ_far(θ) out to 60°. A smaller step buys little:
E₀Δt = 0.05 (twice the cost: 43 s against 23 s a closure run of S1 on 4 CPUs) gives 9×10⁻⁶ / 2.8×10⁻⁵ / 9.3×10⁻⁵,
0.025 (four times: 82 s) 8×10⁻⁶ / 2.1×10⁻⁵ / 8.6×10⁻⁵ — the line's truncation then dominates (a window X = 40
instead of 24 halves it at 2.2× the cost: 50.5 s). F3's threshold 5×10⁻⁶ and the world's current per-screen 5×10⁻⁶
are 2.6× (θ = 0) and 11× (|θ| ≤ 30°) below the margin [error in earlier]; in S1, 8.6 % of the (E, |θ| ≤ 30°) points
lie below 3×10⁻⁵. What the world must change is in P-E3's notes («For W3»), relayed by the integrator; the world's
per-screen measurement (faces moved by λ/8, the time step halved) must add the terms it does not vary (the line, the
grid, the run's length, the layers, the start: 6×10⁻⁷ at θ = 0, 1.7×10⁻⁶ over |θ| ≤ 30° in S1).

**(d) Where it is stated.** `line_spectrum.py`'s docstring (the paragraph on the faces and the time step) gives these
totals with the band and the angles they were measured over, and marks F3's «≤ 5×10⁻⁷» [error in earlier]. F3's
`final.md` §4 and `api.md` are notes outside the repository; the texts for STATUS and the design's §6 that replace
their sentences are in P-E3's notes.

### E3-3 [should-fix] — fixed

`test_a_hand_computed_decomposition_with_every_group_non_zero`: c₀ = 0.1, c_A = c_B = c_C = 1, c_AB = 0.1, c_AC = 0.2,
c_BC = 0, c_ABC = 0.05 (the review's case with a leak added so that the term 0·ABC is non-zero too): triple 0.0025,
triple_cross 0.34, looped_pairs 0.6, pair_pairs 0.04 — four different values —, ε = 0.9825 by the groups and by the
intensities (11.9025 − 4.84 − 5.29 − 4.41 + 3.63 − 0.01, recomputed by hand), single terms, I_AB = 2.43,
I_AC = 2.88, I_BC = 2, the quality ratios. `test_the_flags_follow_the_floor_relative_to_the_triple_pattern`: a slit's
own amplitude at 10⁻⁹ of the row's scale (not exactly 0) is NaN at the default floor and finite at 10⁻¹²; and the
documented choice for Sinha's flag (δ against the row's largest |P_ABC|, not the largest δ) is pinned. Mutants S1, S2,
S3 are caught.

### E3-4 [should-fix] — fixed

(a) `check_free` checks the whole width of the window from the line to the face (or to the target): V and A must be
zero everywhere there, and beside the span W may only be a side layer (not decreasing outwards from the span's ends,
on every plane). The review's block beside the span (x 12…15, span ±10) is refused (`re3_line_checks_rerun.txt` 4 (a);
test with V and with W); a strip, a slab followed by free space and a vector potential in the face layer are refused
as before, the last now labelled "A" (E3-10 (a)).
(b) **Decided: the recorder's derived quantities require a passed check** (`LineRecorder.far_field`, `.flux_at`, and
so `parseval_flux`; code `line.unchecked`): the far field needs a check with `to` None, a flux at dz one that reaches
z + dz. Why: the failure it prevents — a far field computed from a line that is not in free space — is silent and
was made once (D-R03's «void far field» of a line inside a back mask, design §3.2), the check costs one pass over the
potentials per run, and the only production caller (the world's `Bench.member`) already calls it. The free functions
on arrays (`far_field`, `line_flux`, `angular_propagate`) have no Hamiltonian and stay the caller's (documented). The
passed check is part of the recorder's `state()`, so a resume keeps it. One caller needed a change: W3's null test
builds recorders without the check (a one-line fix, verified on a patched copy; relayed to W3 through the integrator).
(c) The result now holds the normal-incidence amplitude reflection, at every recorded energy, of the face layer
beyond the line and of the layer at the other end of the axis (behind the scatterer: F3's larger share), from their
sampled profiles (`layer_reflection_sampled`: Bremmer's first order integrated by parts, no derivative of the
samples, equal to `schrodinger_nd.layer_reflection`'s transfer matrices within 2.5 % at λ/16 over 0.4–1.6 E₀ (0.3 % for
the quadratic layer) and within 7 % at λ/8, where the sampled face itself differs; equal to a run's measured |a₋/a₊| within 2 %), and what crosses the face
layer; `max_reflection` with an optional energy `band` refuses a face above the caller's limit (code
`line.face_reflects`). The quadratic 6λ, 2E₀ face (1.8×10⁻⁴ at E₀) is refused at the limit 10⁻⁶ the review proposes;
the world's faces (power 4, 8λ, 4E₀) give 4.6×10⁻⁷ over 0.8–1.2 E₀ and 8.3×10⁻⁷ over a short packet's 0.65–1.35 E₀:
all 52 of the world's Explore set-ups pass with every closure (`response_checks/w3_lines.txt`, W3's tree read-only).
The limit is the caller's (default None: reported, not refused) because the reflection grows fast below the band a
world shows (up to 2.4×10⁻³ at a short packet's lowest recorded energy) where a fixed default would refuse sound runs.

### E3-5 [should-fix] — fixed

`line_spectrum.PAD = 64` is the default of `angular_propagate`, `outgoing`, `line_flux`, `LineRecorder.line`,
`.flux_at` and `parseval_flux`; pad 1 stays the explicit periodic option; a pad below 1 is refused. Measured on the
family D10 (S1, smooth faces, E 0.6–1.4 E₀; `r03_pe3_pad.txt`): pad 2 erred up to **8.6×10⁻⁵** in κ at the screen (L = 8, 5.75λ beyond the line) over E 0.8–1.2 E₀ (the review's
3.6–8.6×10⁻⁵ reproduced), pad 4 4.4×10⁻⁵, pad 16 4.0×10⁻⁶, **pad 64 3.8×10⁻⁷** (≤ 2.0×10⁻⁶ over 0.6–1.4 E₀, where
|κ| reaches 10⁻² at the band's ends: 3.5×10⁻⁴ of it), pad 256 8.1×10⁻⁸, against pad 1024; against the line recorded
2.5λ further, pad 64 agrees to ≤ 4.7×10⁻⁷ over 0.8–1.2 E₀ (pad 256 gives the same: the rest is the two lines' own).
Cost: one FFT of ~64 n samples per energy and closure (n ≈ 290), negligible next to a run. The world already passes
pad 64 (no change for it).

### E3-6 [should-fix] — fixed in the module; the design's §3.4 (3) [error in earlier] is the integrator's

`sorkin.py`'s docstring now says that an incoherent background cancels in ε whenever it depends on the states of at
most two of the three apertures (one, a pair, or sums of such), only one that depends on all three jointly survives,
a two-aperture one changes I_jk and so Sinha et al.'s δ, and any background changes Sawant et al.'s normaliser.
`test_incoherent_backgrounds_of_at_most_two_apertures_cancel` checks one-aperture, one-pair, all-pairs and mixed
backgrounds (ε ≤ 10⁻¹³ of the peak), the three-aperture one (ε = its own third-order term), and that a pair
background changes I_AB. The text of a design §6 note correcting §3.4 (3) is in P-E3's notes for the integrator
(the design file is shared; the world's README must not copy §3.4 (3)).

### E3-7 [nit] — fixed

Docstrings say «sesquilinear Hermitian form» and why (the identity needs Q additive in each argument); `intensities`,
`decompose` and `from_connected` check the polarisation identity on the two largest given arrays and refuse a form
that fails it (`sorkin.bad_input`); Q(a, b) = |a||b| is refused, a real symmetric bilinear form Re(a* b) (additive,
Hermitian) passes and decomposes ε exactly (test). The review's script now stops at the refusal
(`re3_sorkin_checks_rerun.txt`).

### E3-8 [nit] — fixed

`ABOUT["basis"]` and the docstrings cite the equation numbers «as numbered in arXiv:1007.4193v1 / arXiv:1308.2022v2,
where they were read» (the journals' typeset numbering not checked); `kappa_sawant`'s docstring: «Sinha et al.'s ε
(2010, Eq. 4, with P_0) over Sawant et al.'s normaliser (2014, Eq. 3); their own ε, Eq. 2, has no P_0 and exceeds this
one by P_0». Re-read in E3's downloaded arXiv:1308.2022v2 text: Eq. (2) «= pABC − (pAB + pBC + pCA) + (pA + pB + pC)»,
«δ = Imax, where Imax is the intensity at the central maximum of the triple slit interference pattern», Eq. (3)
«κ = ε/δ» [useful: the review's reading confirmed].

### E3-9 [nit] — fixed

The test module's docstring: «37 times or more below the limit (Sinha's κ: 2.7×10⁻¹⁴ against 10⁻¹²)»; the leaky-closure
test's: «≤ 3×10⁻¹³ in Sawant et al.'s normalisation and ≤ 10⁻¹² in Sinha et al.'s».

### E3-10 [nit] — (a), (b), (d), (e) fixed; (c) partly

(a) The label is the field's name ("A" for a vector potential). (b) The unreachable branch is gone (the face-layer
loop was rewritten for E3-4). (c) `LineRun.restore` refuses a saved state with another number of line records. The
copy of `WaveRun.advance` stays — a per-step hook belongs in `run_family` (not this step's file) — but it is pinned:
`test_a_line_run_without_lines_is_a_wave_run` requires a `LineRun` without lines to equal `WaveRun` bit for bit (wave,
plane flux, history) with a static and with a driven Hamiltonian (a flux switched on during the run), so a change of
`WaveRun.advance` fails the test until `LineRun` follows; the hook → STATUS (text in P-E3's notes). (d) `far_field`
refuses positions that are not uniform; a pad below 1 is refused; a recorder of order 0 on the grid's first or last
plane is refused at construction. (e) The band-limit statement now has a kept output and its numbers
(`r03_pe3_pad.txt`): at R03's screen over 0.8–1.2 E₀ the band limit gives 9.1×10⁻⁶ at pad 16 (4.0×10⁻⁶ without it) and 1.0×10⁻⁶
at pad 64 (3.8×10⁻⁷ without): worse at the pads that matter (slightly better at pads 2–4, 8.2 and 3.2×10⁻⁵ against
8.6 and 4.4×10⁻⁵, both far above pad 64). The docstring now quotes these numbers and the kept output; F3's own numbers
(a Parseval comparison of the pattern, in F3's notes) were another quantity and are not quoted.

### E3-11 [nit] — fixed

The R03 codes (`sorkin.bad_input`, `sorkin.dark_centre`, `line.not_free`, and the new `line.unchecked`,
`line.face_reflects`) are in their own group with a comment after the `quantum.*`/hydrogen run; `test_codes.py` has
`test_line_codes` (one condition each for the three `line.*` codes) and the new codes in FROZEN.

## Found while processing

* [neutral] `check_free`'s target-plane mode (`to`) leaves the region beyond the target to the caller; the field at
  the target is the line's field continued as outgoing, so a wave sent back from beyond the target (it crosses the
  line too) must be negligible there — now stated in the docstring.
* [useful] The face reflections the module quotes (1.8×10⁻⁴ at E₀ for the quadratic 6λ, 2E₀ face; 2.3×10⁻⁷ for
  power 4, 8λ, 4E₀) are reproduced by a third route (the sampled Bremmer sum) besides F3's three.

## Archive

Moved to `reviews/archive/2026-12-19_internal_RB1-engine-R03/` with this response; the registry row added in
`reviews/README.md`.
