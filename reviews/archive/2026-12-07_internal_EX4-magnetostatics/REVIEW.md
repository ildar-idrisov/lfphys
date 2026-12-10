# Internal review R-E4b — EX4 step E-B: the 3-D nonlinear magnetostatic solver

**Status: awaiting processing.** Reviewer: an internal subagent that wrote none of the reviewed code. Delivered
2026-12-07. Not to be processed or archived by its author (`reviews/README.md`).

## Scope

Only what is new since commit `4f0a988`, uncommitted in the working tree, and only the E-B part of it:

- `lfphys/lfphys/core/em/magnetostatics.py` (new, 1130 lines);
- `lfphys/tests/test_magnetostatics.py` (new, 20 tests);
- in `lfphys/lfphys/theories/models/iron_core.py` only `LD_WINDING`, `ld_winding`, `ld_field_problem` (the rest of
  the module is R-E4a's);
- the three new codes in `lfphys/lfphys/codes.py` and the new Russian msgids of the module (read for completeness).

Context read: `AGENTS.md` (all), `lfphys/LAYERS.md`, the EX4 design `lfphys/sources/explore_EX4_2026-12-07_design.md`
§2.1, §2.7, §3, §7, §9. The implementer's notes were read only after the checks below had formed this review's view
of the solver; their numbers were then reproduced (c08) rather than taken.

## Environment and what was run

- Docker image `lfphys-viz`, `--memory 8g --cpus 4`, `LFPHYS_NO_GPU=1`, repository mounted read-only; containers
  `lf-ex4-reb-*`, stopped by name. Runner: `sh reviews/2026-12-07_internal_EX4-magnetostatics/run.sh <script>` from
  the repository root (`run.sh tests` runs the module's test file); every output is in `out/<script>.out.txt`.
- The host CPU (i9-9900K) has no AVX-512; robustness to another libm or SIMD path was tested by moving the libm's
  results by 1–2 ulp (c13) and the currents by one ulp (c05).
- `refs.py` holds this review's own closed forms (Maxwell's circles in mpmath, the on-axis field of a current sheet,
  Neumann's formula for parallel filaments and square loops, a brute-force Neumann line integral, a thick square
  winding with the logarithmic kink split, Wheeler's multilayer formula, the Langevin curve in mpmath). The module's
  own closed forms are not used as references.
- One external lookup (no personal identifier sent): LD's CASSY description P3.4.5.4 «Power transmission of a
  transformer» (labdocs.leylab.de, sha256 `69755dfc…`), for a measured loaded ratio of this kit: it lists two 562 13
  coils on the U-core with yoke and a 0–100 Ω rheostat but prints no measured values. No measured loaded ratio was found.

| script | what | wall | result |
|---|---|---|---|
| `run.sh tests` | the module's test file, with durations | 60 s | 20 passed |
| `c01_discretisation.py` | octant material matrix vs the textbook FIT diagonal; gauge t → t + Gg; the tangent vs differences; W by octants; discrete Ampère on 14 400 faces vs 20 000 sampled turns | 10 s | confirmed |
| `c02_air_coils.py` | circular sheet vs Maxwell's double integral at a/5…a/20, on-axis B; square loops vs a brute-force line integral; 562 15 (rect, wound) at 5…2 mm vs my Neumann; Wheeler | 2 min | N1, V3 |
| `c03_staircased_iron.py` | sphere, toroid, nonlinear ring on three grids, orders | 1 min | V2 |
| `c04_nonlinear_solve.py` | 1-D column vs my own solution from 1e-4 to 1e5 A-turns; Newton on LD's core 1 mA…25 A and from a hostile start; NaN/inf currents; a non-monotone curve | 2 min | N3, N4 |
| `c05_identities_and_ulp.py` | W + W' identity; the incremental matrix vs differences with independent starts; Ψ vs Newton tol; one ulp in I | 1 min | T2 |
| `c06_far_grid_and_box.py` | the far grid's growth at fixed h; the box bracket's weights | 2 min | N1, N5 |
| `c07_two_d_estimates.py` | my own 2-D A_z finite differences: the frame's effective path; the leakage of two 2-D sections (Rogowski's way), grid and box | 3 min | L1, L2 |
| `c08_ld_core_3d.py` | the module on LD's core: L_3D/L_1D (linear), L_sc and k yoke on at 5/3.33/2.5 mm, sensitivity, yoke off and its bracket | 4 min | L1, L2, L8 |
| `c09_leakage_deep_core.py`, `c11_leakage_wide_legs.py` | the module's leakage per metre of the coils' sides against c07's 2-D sections (cores made deep / legs made wide) | 1 min | L2 |
| `c10_mutual_and_gap.py` | the solver's mutual inductance of two coaxial windings vs Neumann; the gapped frame vs a textbook fringing factor | 40 s | V1, T4 |
| `c12_cost_and_limits.py` | peak memory and time at 2.5/2/1.6 mm; small yoke gaps (anisotropic cells) | 15 min | N6 |
| `c13_langevin_ulp_margin.py` | the Langevin test's 4e-15 against a libm one or two ulp off | 5 s | T1 |
| `c14_ratio_and_bore.py` | the loaded ratio recomputed from the leakage; the bore against ±5/10 % of the printed resistance | 5 s | L3, L5 |

## Findings

Severity: **error** (a wrong result or a claim that does not hold), **should-fix**, **nit**. No finding of severity
error: the solver, its verification and the LD results hold where they are claimed, with the qualifications below.

### N — numerics

**N1 (should-fix). The graded far grid sets an error floor that refining h does not remove; the «order 2.35» of the
air solenoid is not an order.**
*Claim* (module docstring «Verified», test `test_air_solenoid_against_lorenz`, notes §3): «a circular current sheet
against Lorenz's formula −1.37 % at a/10 cells, order 2.35»; notes: «second order for smooth fields … (air coils)».
*Evidence.* `axis` grows the spacing as s = h + (growth − 1)·dist away from the parts, so far from them the cells do
not depend on h. c02: the sheet's error is −6.99 %, −1.367 %, −0.292 %, −0.313 % at a/5, a/10, a/15, a/20 (it stops
falling; the observed orders 2.35, 3.81, −0.25); the on-axis B at the centre +2.24 %, +0.73 %, +0.42 %, +0.41 %. c06
at fixed h: a/10 gives −1.367 / −1.573 / −1.640 % for growth 1.3 / 1.15 / 1.08, a/20 −0.313 / −0.499 % for 1.3 / 1.15:
the coarse far grid adds about +0.2…0.3 % to L and cancels part of the near-field error, so the two-grid «2.35» mixes
two errors of opposite sign; with growth 1.15 the a/10 → a/20 order is 1.66 (the sheet cuts the cells: not a conforming
grid). For LD's 562 15 the floor is small: 34.195 / 34.172 mH at 3.33 mm with growth 1.3 / 1.15 (7e-4), and the
three-grid orders of the conforming square windings are 1.8–2.1 (c02), so the LD numbers stand.
*Fix.* Either let the far spacing shrink with h (e.g. growth_eff = 1 + (growth − 1)·h/h_ref, so that refining h refines
the whole grid and Richardson's assumption holds), or keep the grading and measure its floor per problem (one extra
solve with growth 1.15) and report it beside the Richardson value. Replace «order 2.35» by the measured errors and say
that the circle is first-to-second order (non-conforming); the test should assert the error at a/10 and its decrease,
not an order.

**N2 (should-fix). Non-finite currents give an uncoded `RuntimeError` from SuperLU.**
*Evidence.* c04 (3): `solve([nan])` and `solve([inf])` raise `RuntimeError: Factor is exactly singular` with
`code_of(e) is None` (the NaN reaches the tangent and the coarse LU), after `RuntimeWarning`s. `phi0` is not checked
either. *Fix.* In `Magnetostatics.source` (and for `phi0`) refuse non-finite values with
`magnetostatics.bad_input`; a test in `test_refusals`.

**N3 (nit). A user material is not checked for a monotone curve.** `Magnetostatics` accepts any object with `eval`;
the convexity and the «Newton converges from any start» claim need µ_d > 0. c04 (3): a curve with µ_d < 0 above 500
A/m is accepted silently. *Fix.* In `_eval_nl` refuse µ_d ≤ 0 or non-finite B/µ with `magnetostatics.bad_input`
(cheap), or state that only `Linear` and `LangevinCurve` are supported.

**N4 (nit). The box bracket's 2:1 weight is the sphere's, not verified for a box, and below the far grid's floor.**
*Claim* (`bracket`): «(L_D + 2 L_N)/3 cancels the leading term». *Evidence.* c06 (3), 562 15 in air at 5 mm, boxes 0.3,
0.6, 1.2 m beyond: L_D 34.955662, 34.938064, 34.940157 mH, L_N 34.918377, 34.932084, 34.939293 mH; the ratio of the two
boxes' errors c_D/c_N comes out 1.28, 0.74, −0.29 for the three pairs (sphere: 2): beyond 0.6 m the grid's own far error
(1.6e-4, which the test's docstring already names) dominates the box term, and L_D is not monotone in the box. The
consequence is small (the bracket is 1.7e-4 here; 1.5e-3 on L11 and 2.6e-4 on M yoke off, c08 (4)).
*Fix.* Document the half-width as the box's error only, the 2:1 weight as the sphere's, and report the far-grid floor
(N1) beside it.

**N5 (nit). Wording: materials are assigned by the octants' centres, not the cells'.** The class docstring of
`Magnetostatics` («the last region containing a cell's centre wins») and of `Sphere`/`Ring` («staircased by the cells'
centres») contradict the code (`region.contains(Xo, Yo, Zo)` at the octants' centres: a half-cell staircase, as the
notes say). *Fix.* Reword.

**N6 (should-fix). `MAX_NODES` = 2 000 000 is sized from 2.6 kB per node, but the memory per node grows with the
grid.** *Claim:* «2.6 kB per node measured …, 2 million nodes ≈ 5.3 GB». *Evidence* (c12 (1), a nonlinear solve plus
both inductance matrices, two coils, each case in its own process): 0.89 GB at 325 314 nodes (2.74 kB/node), 1.48 GB at
516 460 (2.86), 2.53 GB at 791 856 (3.20); wall 54, 112, 204 s. Extrapolating the trend, 2 M nodes needs ~7 GB, close
to the 8 GB container this project runs in (an OOM kill, not a coded refusal), and ~10 min per operating point.
*Fix.* Measure at ~1.5 M nodes and set the limit (or a `memory_bytes` estimate refused with
`magnetostatics.grid_too_large`) with a margin under the container's memory; state the time per operating point.

Small gaps (c12 (2)): resolving the yoke's gap by two cells puts cells of aspect 10…200 through the whole tensor grid;
the point-Jacobi multigrid slows (the last, 1e-11 CG solve of Newton: 300, 598, 919, 1201 iterations at g = 1, 0.25,
0.1, 0.05 mm, wall 6–22 s at 5 mm) but converges, far from the 5000-iteration cap. Confirmed for the gaps S46 needs;
below ~0.02 mm the cap may be reached (then a coded refusal, as it should be).

### V — verification

**V1 (should-fix). The mutual inductance is never tested against a closed form, though every leakage and coupling
result rests on it.** The tests compare only self-inductances in air (Lorenz, Neumann) and the 1-D column's single
winding; the two-winding tests check identities (symmetry, Ψ = L_sec I, differences). *Evidence that it is right*
(this review): c10, two coaxial windings of 562 14's section 1.5 cm apart in air against Neumann's formula over both
windings (0.782466 mH): −0.07 %, −0.14 %, −0.12 % at 5, 3.33, 2.5 mm. c09 and c11 (below, L2): the leakage per metre
of the coils' sides against my 2-D sections: 1.00–1.01 (front/back sides) and 1.05 (window/outer sides, the 2-D box
not converged: 1.03 against its extrapolation). *Fix.* Add c10's coaxial pair as a test (5 mm, 3 s, tolerance 0.3 %)
and one leakage test in a 2-D limit (c11's wide legs, two runs of 3–5 s, slope against a 2-D reference to 2 %).

**V2 (should-fix). The design's contract for the magnetostatic tests (§2.7: «0.5 %, second order in the grid») is not
what the tests check.** Sphere, toroid and ring are staircased and first order (stated honestly in their docstrings);
their tolerances are 0.8 % and 1 % (sphere), 1 % and 1.2 % (toroid), 1.5 % (ring), 2 % at a/10 (Lorenz); the design's
«gapped toroid, the magnetic-circuit limit as µ → ∞» became a qualitative gapped-frame test (T4). *Evidence that the
claims hold at 0.5 % with a third grid* (c03): sphere B_centre 1.12746, 1.06598, 1.04406 at R/8, R/16, R/24 (orders
0.95, 1.00; Richardson of the last two 1.00023); toroid 0.86483, 0.93095, 0.95496 (Richardson 1.00297); nonlinear ring
0.78485, 0.88860, 0.92783 (Richardson 1.0063; the test's two-grid value 0.9924). *Fix.* Either add the third grid to
the sphere and toroid tests (13 s each) and tighten to 0.5 %, or amend §2.7 to the measured reality (first order for
staircased bodies, Richardson to 0.5–1.5 %) — the owner's contract should say what is tested.

**V3 (nit). `square_coil` converges algebraically because it integrates across the logarithmic kink.** The module's
reference for 562 15 (n = 32: 31.5335 mH) is 1.4e-4 above the limit; splitting the inner offset integral at d₁ (refs.
`square_winding_L`) gives 31.5289849 / 31.5289852 / 31.5289852 mH at n = 8 / 12 / 16 (c02). So the module's «8e-4
against Neumann» for the Richardson value (31.558 mH) is 9.2e-4 against the limit (still within the test's 1.5e-3).
*Fix.* Split at d₁ (two Gauss panels), drop the n-convergence discussion from `test_square_turns_closed_forms`.

### L — LD's model and results

**L1 (should-fix, wording of the STATUS item). The «9–25 % more flux than the 1-D circuit» is the frame's effective
path; the 1-D branch is right only as far as LD's H axis used l_e = 0.48 m.**
*Claim* (notes §4.3, `ld_field_problem` docstring): the 3-D closed core carries 9–25 % more flux than the 1-D model with
the same curve; «the published loop is the assembled core's apparent curve»; keep the 1-D magnetising branch.
*Evidence.* c07 (1), my 2-D finite differences of the frame (exact rectangles, no staircase): the leg's flux is 1.191,
1.175, 1.172 × µA/l_e at µr 500, 2500, 1e4, i.e. an effective path of 0.403–0.409 m against the centre line's 0.48 m
(the flux takes the inner corners). c08 (1), the module, linear µr 2500: L_3D/L_1D = 1.1975, 1.1936, 1.1919 at 5,
3.33, 2.5 mm. So the bulk of the 9–25 % is the classical effective-path correction of a frame with thick limbs
(the 3-D adds ~1.5 % of air flux; the nonlinear spread to 25 % at 50 A/m and 9 % above the knee is the curve's
convexity, as the notes say). The recommendation (magnetising branch from the 1-D model, leakage from the 3-D) is
right, because the 1-D model reproduces the published loop by construction — but only if LD drew H = N i/l_e with the
centre line. If LD's H axis used an effective path near 0.41 m, the 1-D magnetising inductance is ~15 % low; the
choice is the same kind of unprinted datum as the 13/17 cm height (design §2.1).
*Fix.* Word the STATUS item as «the published H axis implies a magnetic path length; with the centre line (0.48 m) the
1-D model reproduces the loop, a 3-D model with the same curve as the local law gives the frame's effective path
(0.41 m, +17–19 % flux in linear iron)», and show l_e ∈ {0.41, 0.48, 0.56 m} as one sensitivity of the magnetising
current in S46. «De-embedding a local curve» then reduces to choosing l_e.

**L2 (nit; the leakage confirmed as the solver's, an absolute hypothesis). L_σ ≈ 2.55·10⁻⁷ N² is verified per
section, and no hand formula reproduces its 3-D part.**
*Claim* (notes §4.5): leakage 63.7 mH per 500-turn winding (L_sc = 126–127 mH for 562 14 → 14), insensitive to µ.
*Evidence.* c08 (2): L_sc 127.51 / 126.67 / 126.12 mH at 5 / 3.33 / 2.5 mm (linear µr 2500), 127.23 / 126.39 mH with
LD's curve (incremental at 20 A-turns), k 0.9794–0.9796 / 0.9769–0.9770: reproduced. The textbook (Rogowski) window
formula, H = NI/h_w across the 9 cm window with (t₁ + t₂)/3, gives only 9.96 mH (c07): the window carries a small part.
My 2-D sections (c07 (2), box 1 m): the core's plane, both coils' window and outer sides, 0.697 H/m × 5.52 cm = 38.5
mH; the plane through a leg's axis, the front and back sides, 0.898 H/m × 5.52 cm = 49.5 mH; sum 88 mH, the same with
µr 1e5 (88.1 mH). The module reproduces each section's per-metre value when the geometry is made 2-D (c09 deep core:
0.734 H/m against 0.697 at a 1 m box and ~0.71 extrapolated, c07 (3); c11 wide legs: 0.911 and 0.896 against 0.898).
So the difference 126 − 88 = 38 mH is the 3-D field at the turns' corners and the sides' ends (5.5 cm sides beside a
7 cm tall winding), which the solver computes and a 2-D estimate cannot. Sensitivity (c08 (3), 3.33 mm): winding 6.3
cm long +2.3 %, fill 0.5 −0.7 %. The loaded-ratio consequence (L3) follows from this number.
*Fix.* None to the code. Record in the notes/STATUS that the textbook window formula underestimates this kit's leakage
13-fold (most of it is outside the window: outer, front and back sides) and that the 3-D value is a computed hypothesis
until a loaded ratio of the kit is measured.

**L3 (should-fix; design consequences). The design's transformer numbers are obsolete, and the change is large.**
The design's §3.1 `transformer` recording (U2/U1 1.000 → 0.893 → 0.455) and §3.3 way 8 («0.893 at 10 Ω, 0.455 at 1
Ω; 250 : 1000 at 100 Ω 3.36 … the leakage makes it lower») were estimates without leakage. With X_σ = 2π·50·15.8 mH =
4.96 Ω per 250-turn side against a 10 Ω load, my phasor recomputation (c14: ideal source, printed resistances, L_m 0.5 /
0.677 / 1.0 H) gives U2/U1 = 0.653 / 0.657 / 0.661 at 10 Ω and 0.097 at 1 Ω, as the notes' 0.648 and 0.097 (at 100 Ω
0.954–0.968 against the notes' 0.941: their smaller secant L_m at N I = 250 A). The bench's
loaded transformer will look very different from the design's table (a tenth of the voltage at 1 Ω).
*Fix.* I4 must replace the design's §3.1/§3.3 numbers by W46's computed ones and put the leakage into way 8's «why»
(it dominates the windings' resistance here); the STATUS item should say the loaded ratio is a hypothesis resting on
L2 and that LD's kit was not found measured.

**L4 (nit). The k quoted is the 3-D model's, not the circuit's.** k ≈ 0.977 combines the 3-D L_m with L_σ; W46 takes
L_m from the 1-D model (L1: ~1/1.19…1.25 of the 3-D), so the circuit's coupling at that point is about 0.972, and
moves with the operating point. *Fix.* Quote k as derived from (L_σ1, L_σ2, 1-D L_m) where it is shown to a user.

**L5 (nit). The bore inferred from «9.5 Ω approx.» is sensitive, and the sensitivity is not stated.** c14, with the
module's formula (ρ₂₀ = 1.7241 µΩ·cm, wound shape, 7 cm, fill 0.6): R = 8.55 / 9.025 / 9.5 / 9.975 / 10.45 Ω gives
p = 2.03 / 2.16 / 2.29 / 2.42 / 2.56 cm, so −10 % in R leaves 0.3 mm round the 4 cm leg. The 562 131 page's «Coil area:
4 cm x 4 cm», as the notes §4.1 quote it (not re-read here), supports a former opening near the leg's size, i.e. p around 2.2–2.35 cm. *Fix.* State the
±5 % band of R as a band of p (2.16–2.42 cm) and its effect on the air inductance and on L_σ in the STATUS item on the
coils' dimensions.

**L6 (nit). Isotropy and the leakage.** Half of the leakage (the front and back sides, L2) enters the leg's faces
normal to the laminations, where µ is that of the stack across its insulation. Scaling the anisotropic leg
(µ_xy ≈ 2500, µ_z of order 30) to an isotropic one gives µ ≈ √(µ_xy µ_z) ≈ 270 over a thicker body, and the notes'
µr sweep (500 → 1e5: 62.4 → 64.1 mH) bounds the effect at a few per cent. *Fix.* Add this bound to the stated
idealisation.

**L7 (confirmed with a qualification). The initial curve is the symmetric-loop tip locus.** For the play model
(h_k = clip(h_prev, H − κ, H + κ)) from h_k = 0: a cell with κ < H_m ends a symmetric cycle at h_k = H_m − κ, the same
as on the initial curve; a cell with κ ≥ H_m never moves in either. So the claim is exact for the model from its
demagnetised state. Qualification: the tip locus gives amplitudes, i.e. the secant inductance; the «incremental»
matrix on it is the slope of the tip locus, not the reversible (small-signal) permeability at a point of a loop. For the
leakage this does not matter (µ-insensitive); W46 should not use 3-D incremental values as small-signal AC inductances.

### T — tests

**T1 (should-fix). `test_langevin_against_mpmath` (tolerance 4e-15) fails with a libm one ulp off.** Near x = 0.5 the
closed forms cancel (L = 2.164 − 2; G from terms ≈ 0.5–0.7 summing to 0.041). c13: on this CPU the worst relative error
on [0.5, 1.5] is 2.89e-15 (L) and 1.55e-15 (G); with every exp/log/log1p moved by one ulp it is 5.33e-15 and 7.33e-15,
with two ulp 5.33e-15 and 1.32e-14. NumPy's SIMD exp/log paths (AVX2, AVX-512) can differ from each other by such amounts;
CI runs on AVX-512. *Fix.* Scale the tolerance by the condition number (e.g. 4e-15·(coth x + 1/x)/L(x) for L, and by
(x + |ln x| + ln 2)/G for G), or move the switch from the closed forms to the series up to x ≈ 1.5 (ratio (x/π)² ≈ 0.23,
about 25 terms), which removes the cancellation.

**T2 (nit). `W + W' = Σ Ψ I` cannot fail.** `Solution.W` is defined as `psi @ currents − Wco`, so the first assertion
of `test_energy_coenergy_and_secant` is a definition (c05: 0.0). The module docstring states W = Σ (V/8)(B·H − w'),
which does hold (c01 (d): 4.4e-16) but is not what the code computes. *Fix.* Compute W from the octants in `Solution`
(or in the test) and assert the identity, which then checks the solve's residual.

**T3 (nit). `test_air_solenoid_against_lorenz` asserts an «order» between 1.4 and 2.6 from two grids** — the quantity
N1 shows is not an order. *Fix* as in N1.

**T4 (nit). The gapped-frame test is only qualitative.** It would pass with a fringing permeance wrong by a factor of
two. A rough size check (c10): McLyman's fringing factor 1 + g/√A ln(2G/g) gives 1.644, 1.230, 1.132 at g = 4, 1, 0.5 mm
against the module's 1.700, 1.284, 1.178 (ratios 1.03–1.04, the rest plausibly the winding's own air flux). *Fix.* Add
a loose quantitative bound (e.g. 1 < L/L_c ÷ F < 1.1) or a 2-D gap reference.

Margins checked and adequate: the incremental matrix against differences (c05: 2.85e-11 as written, 2.43e-11 with
independent starts, against 1e-8; dI 1e-4 and 1e-3 give 8.8e-6 and 8.4e-5, first order because the curve has slope
jumps at every κ — not a defect); one ulp in the currents changes Ψ by ≤ 2.2e-16 and the CG count by 6 (c05); the
orderings and Newton step caps have wide margins (c04: 2–9 steps everywhere, 19 from a hostile start).

### X — other

**X1 (nit). Registration.** `LAYERS.md` §3, the engine README's catalogue and `PLAN.md` do not yet name
`core.em.magnetostatics` (proposed in the notes §8 for I4). AGENTS §3.12 asks for it in the same commit; I4 must not
drop it.

**X2 (nit). Cost claims.** The module's «at 2.5 mm (~330 000 nodes) 20–50 s and ~60 s» holds (c12: 54 s wall for a
solve and both matrices, Newton 6, CG 620); the memory claim does not scale (N6).

**X3 (nit). A lead for a measurement, unverified.** A web search's summary of LD's experiment list described
P3.4.5.2 as comparing a «hard» and a «soft» transformer under load; its page could not be opened (404), so nothing is
quoted. If LD's sheet for it prints measured loaded ratios with the U-core, it is the comparison L2 and L3 need.

## Confirmed

- The discretisation (c01): the octants' linear matrix is the textbook FIT diagonal (6.7e-16); the gauge property
  t → t + Gg (h to 8.7e-11, Ψ to 1.3e-15), so there is no reduced-potential cancellation; the nonlinear tangent equals
  the derivative of the flux (1.3e-10); the discrete Ampère law holds on 14 400 faces against 20 000 sampled turns to the
  sampling error (6.6e-5 A of 0.52 A); W by octants equals Ψ·I − W' (4.4e-16).
- The half model's symmetry (b·n = 0 on the core's mid-plane) is the right one for coils wound round the legs.
- Air coils (c02): the conforming square winding of 562 15 converges at order 1.8–2.1 to my Neumann value
  31.52899 mH (Richardson of 2.5/2 mm: +6.8e-4); the wound shape gives 33.61 mH (Wheeler's formula, independent and
  rough: 33.38 mH); the printed 36 mH is 6.6 % above, within the assumptions' band, as stated. My square-loop formula
  agrees with a brute-force Neumann line integral to 4e-15, the module's to 1e-15.
- Staircased iron and the nonlinear ring (c03): first order, Richardson within 0.03–0.6 % with three grids.
- The nonlinear solve (c04): the 1-D column against my own solution to 2e-15 (Ψ, W) and 1e-10 (L_inc) from 1e-4 to
  1e5 A-turns (B up to 3.08 T, far beyond the fitted range); Newton 2–9 steps, the coenergy never rising, global
  convergence from a random start (19 steps, same Ψ to 2e-14); the stopping rule makes Ψ independent of tol at 1e-16
  (c05).
- The isotropic curve's use (L7) and the half-model symmetry; the T-equivalent formulas in `leakage`.
- Yoke removed (c08 (4)): 562 13 → 13 k = 0.3473 / 0.3472 / 0.3467 at 5 / 3.33 / 2.5 mm, L11 18.99 → 18.73 mH (notes
  18.73); the box bracket 1.5e-3. The size of the open core's inductance (562 15: ~0.30 H, 9× the air coil) is the
  right order: the left leg alone as a prolate ellipsoid of aspect ~3 (N_d ≈ 0.109, apparent µ ≈ 9.2) gives ~0.14 H,
  and the U's second leg and bar add permeance.
- The loaded-ratio arithmetic (L3), reproduced.
- Translations: all 23 msgids of the module and the iron-core helpers are in `lfphys/locales/ru.json`, read; the three
  codes are in `codes.py` and frozen in `test_codes.py`.
