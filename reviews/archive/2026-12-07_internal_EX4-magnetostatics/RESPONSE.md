# Response to internal review R-E4b — EX4 step E-B: the 3-D nonlinear magnetostatic solver

**Processed 2026-12-08** by an agent that wrote neither the reviewed code nor the review (`reviews/README.md`,
AGENTS.md §3 rule 6). Every finding was first reproduced from the review's own outputs or scripts, then fixed with a
test that fails on the module as reviewed and passes now, or answered with evidence. Status tags as AGENTS.md §3
rule 11: [useful] / [neutral] / [weakens] / [error in earlier].

## How it was checked

- Docker image `lfphys-viz`, `--memory 8g --cpus 4`, `LFPHYS_NO_GPU=1`, the repository mounted read-only, containers
  `lf-ex4-pb-*` removed on exit. Runner: `sh reviews/archive/2026-12-07_internal_EX4-magnetostatics/response_checks/run.sh
  <script | tests | before>` from the repository root; outputs in `response_checks/out/`.
- `run.sh before` rebuilds the module as the review read it (`before.diff`, applied in reverse to a copy inside the
  container by `apply_diff.py`) and runs the **new** test file against it: the tests that fail there are the
  regression tests of the findings (`out/before.out.txt`). `run.sh tests` runs the same file against the fixed module
  (`out/tests.out.txt`).
- `r01_after.py` (N2, N3, T1, T2, V3, L4), `r02_far_grid_and_mutual.py` (N1, V1), `r03_ld_sensitivities.py` (L1, L5,
  L6), `r04_memory.py` (N6; one process per case, peak RSS).
- Files changed: `lfphys/lfphys/core/em/magnetostatics.py`, `lfphys/tests/test_magnetostatics.py`,
  `lfphys/lfphys/locales/ru.json` (add only: 4 new msgids with Russian). No new code (the refusals reuse
  `magnetostatics.bad_input` and `magnetostatics.grid_too_large`). Not edited: `iron_core.py` (R-E4a is open on it;
  the diff it needs is under «For the integrator»), the design, STATUS/PLAN/LAYERS/READMEs, any world.

## Findings

| ID | summary | decision | files | verified by |
|---|---|---|---|---|
| N1 | the graded far grid's floor; «order 2.35» not an order | fixed (floor stated and tested, order dropped) [error in earlier] | module (`axis`, docstring), tests | r02; `test_air_solenoid_against_lorenz`, `test_air_square_winding_against_neumann` |
| N2 | NaN/inf currents reach SuperLU, uncoded | fixed | module (`source`, `solve`), tests, ru.json | r01 (1); `test_refusals` (fails before) |
| N3 | a falling user curve accepted | fixed | module (`_eval_nl`, `Magnetostatics`), tests, ru.json | r01 (2); `test_refusals_of_a_falling_curve` (fails before) |
| N4 | the box bracket's 2 : 1 weight is a sphere's | fixed (docstrings) | module (`bracket`, docstring), test docstring | review c06 (3) |
| N5 | «cells' centres» where the code uses octants' | fixed (docstrings) | module | read against the code |
| N6 | memory per node grows; 2 M nodes near 8 GB | fixed (measured model, refusal before assembly) [error in earlier] | module (`memory_estimate`, `MAX_BYTES`), tests, ru.json | r04; `test_memory_estimate_and_refusal` (fails before) |
| V1 | the mutual inductance never tested against a closed form | partly fixed: Neumann test added; the 2-D leakage test open → STATUS | module (`square_mutual`), tests | r02 (3); `test_mutual_inductance_against_neumann` (fails before) |
| V2 | the design's «0.5 %, second order» not what is tested | fixed in the tests (third grid, 0.5 %); the design's text → I4 | tests | `test_sphere_in_uniform_field`, `test_toroid_linear` |
| V3 | `square_coil` integrates across the log kink | fixed | module (`square_mutual`, `square_coil`, `_square_axial`), tests | r01 (5); `test_square_turns_closed_forms` (fails before) |
| L1 | «9–25 % more flux» is the frame's effective path | fixed in this module's docstrings; `iron_core.py` diff and W46/STATUS texts → I4 | module docstring | r03 (3) |
| L2 | leakage verified per section; no hand formula gives it | accepted, no code change; open → STATUS (text below) | — | review c07–c11 |
| L3 | the design's loaded-ratio numbers obsolete | accepted; open → design/STATUS via I4 and W46 | — | E-B notes `ratio.txt`, review c14 |
| L4 | the quoted k is the 3-D model's | fixed (`coupling`); W46 text | module, tests | r01 (6); `test_leakage_and_coupling_are_inverse` (fails before) |
| L5 | the bore's sensitivity not stated | accepted, measured; open → STATUS (text below) | — | r03 (1) |
| L6 | isotropy and the leakage | fixed (stated idealisation with a measured bound) | module docstring | r03 (2) |
| L7 | the tip locus gives secant, not small-signal | fixed (docstrings); W46 text | module (`LangevinCurve`, `Solution.inductance`) | — |
| T1 | 4e-15 fails with a libm 1 ulp off | fixed (tolerance 8 ε κ from the cancellation) | tests | r01 (4) |
| T2 | `W + W' = Σ Ψ I` was a definition | fixed (W from the field; the identity checks the solve) | module (`Solution.W`), tests | r01 (3); `test_energy_coenergy_and_secant` (fails before) |
| T3 | an «order» asserted from two grids | fixed with N1 | tests | as N1 |
| T4 | the gapped frame only qualitative | fixed (bound against the textbook fringing factor) | tests | `test_gapped_core_against_the_magnetic_circuit` |
| X1 | registration in LAYERS/README/PLAN | open → I4 (texts below) | — | — |
| X2 | cost claims | fixed in the module's «Cost» (N6's table); README/PLAN → I4 | module docstring | r04 |
| X3 | LD P3.4.5.2 as a lead for a measured loaded ratio | open → STATUS (text below) | — | — |

**Before → after** (`out/before.out.txt`, the new tests on the module as reviewed): 8 failed, 16 passed —
`test_square_turns_closed_forms` (n = 8 → 12 differ by 1.1e-3 on the unsplit rule),
`test_air_square_winding_against_neumann` (the unsplit n = 8 reference lies above the Richardson value),
`test_mutual_inductance_against_neumann`, `test_leakage_and_coupling_are_inverse`, `test_memory_estimate_and_refusal`
(the functions do not exist), `test_energy_coenergy_and_secant` (the potential scaled by 1.001 leaves W + W' = Σ Ψ I
exact: 0.0), `test_refusals` («Factor is exactly singular»), `test_refusals_of_a_falling_curve` (the old code needs a
`linear` attribute; with it, the review's c04 showed the falling curve solved). Among the 16 that pass there are the tests
whose claims, not the code, were at fault (N1/T3, T1, T4, V2). After: `out/tests.out.txt`, 24 passed.

### N1 — the graded far grid's floor; «order 2.35» [error in earlier]

*Reproduced* (r02 (1), (2)): the circular sheet −6.99 % / −1.367 % at a/5, a/10 with growth 1.3, −1.573 % at a/10
with growth 1.15 (the review's c06 values to the digit). For LD's 562 15 with sharp-cornered square turns (a conforming
grid), Richardson (p = 2) from 5 and 3.33 mm against Neumann's formula: **+9.24e-4 at growth 1.3, +2.07e-4 at 1.15,
+4.8e-5 at 1.08**, i.e. what Richardson leaves is the far grid's floor, falling as about (growth − 1)^2.2 and independent of
h (the wound shape: 33.601, 33.577, 33.572 mH). So the module's «8e-4 against Neumann» was the far grid, and the
circle's «order 2.35» was two errors of opposite sign. [error in earlier]

*Fix.* The floor is stated where it arises and tested, the order dropped:
- `axis` docstring: «The far grid's floor» with the measured numbers and the rule (quote it from one more solve with
  growth 1.15); module docstring: a paragraph «The far grid's floor», «Verified» rewritten (no order for the circle,
  second order for the conforming winding with its three-grid orders 2.04, 1.81 from the review's c02).
- `test_air_solenoid_against_lorenz`: asserts the error at a/10 within 2 %, its fall from a/5 (more than fourfold),
  and the floor at a/10 (growth 1.3 against 1.15) between 0.1 % and 0.4 % — no order (also T3).
- `test_air_square_winding_against_neumann`: Richardson against Neumann at growth 1.3 (1.5e-3) **and at 1.15 (4e-4)**,
  so the residual's cause is tested; `test_ld_air_inductances_as_computed` and `test_box_bracket_and_size` docstrings
  give the floor (about 33.57 mH open-space for the wound 562 15, 9e-4 below the default grid's value).
- I did not make the far spacing shrink with h (the review's first option): it multiplies the node count of every
  refined grid (562 15 at 2.5 mm: 294 030 → 566 440 nodes at growth 1.15) for an error of 1e-3, below the LD
  inputs' uncertainty (L5: ±9 % from the bore alone). `u_core_problem(growth=…)` already lets a world measure it.
*Before → after:* the Lorenz test's new assertions pass on the old module (the finding was the claim, not the code);
`test_air_square_winding_against_neumann` fails there through V3's reference.

### N2 — non-finite inputs

*Reproduced* (review c04 (3)): `solve([nan])`, `solve([inf])` raised `RuntimeError: Factor is exactly singular`,
uncoded. *Fix:* `Magnetostatics.source` refuses non-finite currents and field factors, `solve` a starting potential
that is not one finite value per node, both with `magnetostatics.bad_input` (two new msgids with Russian).
*Verified* (r01 (1)): `ValueError magnetostatics.bad_input` for NaN, +inf and a NaN φ₀; `test_refusals` asserts NaN,
±inf and two bad φ₀ — fails on the old module (`out/before.out.txt`).

### N3 — a falling curve accepted

*Reproduced* (review c04 (3)): the review's curve with dB/dH < 0 above 500 A/m was «solved» in 2 Newton steps.
*Fix:* `_eval_nl` refuses, where the field goes, a non-finite B or w′, B/H ≤ 0 or dB/dH ≤ 0 (the convexity of W′
and Newton's global convergence need an increasing curve), `magnetostatics.bad_input`; a user material without the
`linear` attribute no longer raises AttributeError (`getattr(m, "linear", False)`); the class docstring says what a
material must be. *Verified* (r01 (2)): refused at 3 A (H above 500 A/m), solved at 1 mA (4 Newton steps);
`test_refusals_of_a_falling_curve` (fails before, on the missing `linear` attribute; the review's c04 gave its
curve that attribute and saw it solved).

### N4 — the box bracket's weight

*Accepted* from the review's c06 (3) (the two boxes' error ratio 1.28, 0.74, −0.29 against a sphere's 2). *Fix*
(docstrings): `bracket` says the 2 : 1 weight is a dipole's in a sphere and not verified for a box, the half-width
bounds the box's error only, the far grid's floor is apart; the module's «open boundary» paragraph and
`test_box_bracket_and_size` say the same.

### N5 — octants, not cells

*Fix:* `Magnetostatics`, `Sphere`, `Ring`, the regions' section comment and the module's «material» paragraph now say
the material is assigned by the octants' centres (a half-cell staircase), as the code does.

### N6 — memory per node

*Reproduced and extended* (r04, one container per case, `--memory 8g`, a nonlinear solve and both inductance
matrices of 562 14 + 562 15 on LD's core; air and linear µr 2500 for comparison; other jobs ran on the host, so the
times are upper values):

| case | nodes | nonlinear octants | peak | estimate | solve + matrices |
|---|---|---|---|---|---|
| LD curve 5 mm | 87 230 | 25 600 | 0.256 GB | 0.281 GB | 8 s |
| LD curve 3.33 mm | 174 798 | 85 248 | 0.466 | 0.516 | 20 s |
| LD curve 2.5 mm | 325 314 | 202 752 | 0.878 | 0.945 | 57 s |
| air / linear 2.5 mm | 325 314 | 0 | 0.585 / 0.596 | 0.621 | 36 / 32 s |
| LD curve 2 mm | 516 460 | 393 600 | 1.505 | 1.556 | 153 s |
| air / linear 1.6 mm | 791 856 | 0 | 1.315 / 1.340 | 1.367 | 190 / 113 s |
| LD curve 1.6 mm | 791 856 | 795 600 | 2.543 | 2.640 | 238 s |
| air 1.3 mm | 1 359 714 | 0 | 2.209 | 2.276 | 340 s |
| LD curve 1.3 mm | 1 359 714 | 1 507 840 | 4.463 | 4.688 | 475 s |
| LD curve 1.15 mm | 1 696 080 | 2 147 040 | 6.009 | 6.249 | 636 s |

The review's kB/node rose with the grid because the far grid's node count is fixed while the iron's octants grow as
h⁻³: the memory is ~1.6 kB per node (the octants' set-up, which is also the whole peak for air and linear iron) plus
~1.5 kB per octant of nonlinear iron (the tangent's off-diagonal terms, the 27-point operator and its multigrid).
Least squares over the 12 cases: 77 MB + 1572 B/node + 1514 B/nonlinear octant, residuals −1.4 … +3.3 %.
*Fix:* `memory_estimate(n_nodes, n_nonlinear_octants)` = 100 MB + 1600 B/node + 1600 B/nonlinear octant, the upper
envelope of the measurements (1.02–1.11 × every peak), stored per problem as `Magnetostatics.memory_bytes`; a
problem above `MAX_BYTES` = 6 GB (2 GB under the container) is refused right after the materials are assigned,
before G, the tangent and the multigrid are built, with `magnetostatics.grid_too_large` (new msgid with Russian).
`MAX_NODES` stays 2 000 000 (its set-up, 3.3 GB by the model, is below `MAX_BYTES`), the comment's wrong «2.6 kB per
node, 5.3 GB» replaced [error in earlier]. For LD's two-coil core the limit falls at cells of about 1.2 mm (1.15 mm:
6.25 GB estimate, refused; it ran at 6.01 GB). The time per operating point is stated in the module's «Cost».
*Verified:* `test_memory_estimate_and_refusal` (the 12 measured peaks within 1–1.15 of the estimate; `MAX_NODES`
below and the 1.15 mm case above the limit; a refusal with the limit lowered); fails before (no `memory_estimate`).
The JSON lines in `out/r04_memory.jsonl` were produced by the same `--one` code run from the processing notes
before the refusal was added (the refusal changes no allocation); `out/r04_memory.out.txt` is the fit run here.

### V1 — the mutual inductance against a closed form

*Fix:* a new closed form `square_mutual(p1, t1, span1, N1, p2, t2, span2, N2, n)`: two coaxial thick windings of
sharp-cornered square turns by Neumann's formula, the offsets by Gauss–Legendre split at the kink, the axial double
integral as one integral over the trapezoidal overlap weight (`_square_axial`); `square_coil` is now this function
with the same winding twice. New test `test_mutual_inductance_against_neumann`: two 562 14 sections 1.5 cm apart in
air, the solver's M at 5 mm against Neumann (0.782466 mH; the review's independent quadrature 0.782466 mH):
**−6.8e-4** (tolerance 3e-3), r02 (3): −1.38e-3 at 3.33 mm, +6.7e-4 at 5 mm with growth 1.15 (the far grid moves M
by 1.3e-3 here — N1 again). The kernel `square_loops_general` is now also tested against Neumann's double line
integral by Gauss–Legendre written in the test (no parallel-filament formula; ≤ 1e-12).
The review's second proposal, a leakage test in a 2-D limit, is not added: it needs an independent 2-D reference
solver in the repository (the review's c07 is one, 2-D finite differences of A_z); the review's c09/c11 agreement
(1.00–1.05 per metre) stands as recorded evidence. [neutral] Proposed for a later step (STATUS text below).

### V2 — the design's «0.5 %, second order»

*Fix:* the sphere and the µr = 1000 toroid now run three grids (R/8, 16, 24; 8, 16, 24 per unit): observed orders
asserted within 0.8–1.2 (sphere; measured 0.95, 1.00), Richardson (p = 1) of the two finest within **0.5 %**
(measured 1.00023 and 1.00297, the review's c03 numbers, reproduced by the passing tests). The design's «second order
in the grid» cannot hold for staircased bodies; the design text change is under «For the integrator». The air toroid
stays at two grids, 1.2 %; the nonlinear ring at two grids, 1.5 % (three grids give 1.0063, review c03).

### V3 — `square_coil` across the kink

*Fix:* the inner offset integral split at d₂ = d₁ (two Gauss panels). r01 (5): 31.5289718, 31.5289836, 31.5289849,
31.5289851, 31.5289852 mH at n = 4, 6, 8, 12, 16 (the review's independent value 31.5289852 mH); default n = 12;
`test_square_turns_closed_forms` asserts the convergence (n = 8 → 12 below 2e-8, 12 → 16 below 3e-9) and the value
to 1e-8; the old n-convergence discussion is gone. The tests' Neumann references now use the converged value, so
«8e-4» became 9.2e-4 (N1).

### T1 — the Langevin test's fixed 4e-15

*Reproduced:* the review's c13 (L 5.33e-15, G 1.32e-14 with libm results moved by 2 ulp, against 4e-15). *Fix:* the
tolerance is 8 ε κ(x), κ the condition number of the branch's sum computed by mpmath from the exact terms
((coth x + 1/x)/L for L and L/x, (1/x² + 1/sinh²x)/L′, (x + ln 2 + |ln x| + |ln(1 − e^{−2x})|)/G; 1 for the series),
sampled densely on 0.45–2. r01 (4): as computed 1.00 / 1.01 / 1.50 ε κ (L, L′, G), with every exp/log/log1p moved by
1 ulp 1.02 / 1.59 / 0.99, by 2 ulp 1.26 / 2.54 / 1.15 — all under 8 with a margin of three or more. The numerics
are unchanged.

### T2 — `W + W' = Σ Ψ I` could not fail

*Fix:* `Solution.W` is now the field's own energy, W = Σ_octants (V/8)(B·H − w′) = hᵀb̃ − W′ (b̃ is the octants' flux,
so hᵀb̃ = Σ (V/8) B·H exactly), no longer Σ Ψ I − W′. Then W + W′ − Σ Ψ I = −φᵀGᵀb̃, the residual of div B = 0: the
identity checks the solve. `test_energy_coenergy_and_secant` sums B·H − w′ over all octants explicitly (`octant_B`,
the edges' h/l, the materials' w′) against `Solution.W` (6.7e-16 measured, tolerance 1e-12), asserts the identity to
1e-11 (measured 4.4e-16; 9e-16 … 1.1e-15 on the gapped column at 0.02–1.9 T, r01 (3)) and that a potential scaled by
1.001 breaks it (1.2e-3; the column 8.6e-5 … 8e-3). The column test's W against the exact 1-D energy and the ramp
test now test this W. `Solution.W` is also defined for a `UniformField` (the energy in the box).

### T3 — the «order» assertion

Fixed with N1.

### T4 — the gapped frame only qualitative

*Fix:* `test_gapped_core_against_the_magnetic_circuit` also asserts 1 < (L/L_c)/F < 1.1 with the textbook fringing
factor F = 1 + (g/√A) ln(2G/g) (McLyman; named, not read: a rough estimate, as the review says), measured 1.034,
1.044, 1.040 at g = 4, 1, 0.5 mm; a fringing permeance wrong by a factor of two now fails.

### L1 — the 1-D model's path length

*Accepted.* The module's «Idealisations» paragraph now says it the review's way: the published loop's H axis is
N i/l_e with an unprinted l_e; the same curve as a local law in 3-D gives the frame's effective path (about 0.41 m
against 0.48 m, +17–19 % flux linear, 9–25 % nonlinear), so a 3-D magnetising inductance is not the circuit's. r03
(3): in the 1-D model on a stiff source the flux (hence H(t) and the losses per volume) is fixed by the voltage, and
the magnetising current i = H l_e/N and the core's volume scale with l_e: **× 0.854 / 1 / × 1.167 for l_e = 0.41 /
0.48 / 0.56 m** (L_m × 1.171 / 1 / × 0.857). `ld_field_problem`'s docstring in `iron_core.py` states «9–25 % more flux»
as a property of the published loop; the diff for it is below (not my file). What W46 must show: below.

### L2 — the leakage per section

*Accepted, no code change.* The text for STATUS is below («the textbook window formula underestimates this kit's
leakage 13-fold … a computed hypothesis until a loaded ratio of the kit is measured»).

### L3 — the design's transformer numbers

*Accepted.* With the leakage (L_σ = 15.8 mH per 250-turn side, X_σ = 4.96 Ω at 50 Hz) the E-B notes' phasor
estimate gives U2/U1 = 0.941 / 0.648 / 0.097 at 100 / 10 / 1 Ω for 562 13 → 13 and 1.96 for 562 13 → 15 at 100 Ω
(review c14: 0.653–0.661 at 10 Ω, 0.097 at 1 Ω for L_m 0.5–1 H), against the design's 0.893 / 0.455 and 3.36. The
design §3.1 `transformer` row and §3.3 way 8 must take W46's computed values (text below).

### L4 — the circuit's k

*Fix:* `leakage`'s docstring says its k is the matrix's; new `coupling(L_σ1, L_σ2, L_m1, turns)` =
L_m1/√((L_σ1 + L_m1)(a²L_σ2 + L_m1)), the inverse of `leakage` (r01 (6): equal to the last digit;
`test_leakage_and_coupling_are_inverse`). With LD's 562 14 → 14 at N I = 20 A (L_σ 63.69 / 63.62 mH; L_m1 2.708 H from
3-D, 2.708/1.243 = 2.18 H from the 1-D model with the same curve, E-B notes §4.3): k = 0.977 (3-D) against 0.971
(the circuit's).

### L5 — the bore's sensitivity

*Measured* (r03 (1)): R = 9.025 / 9.5 / 9.975 Ω (±5 %) → p = 2.158 / 2.291 / 2.423 cm (clearance 1.6 / 2.9 / 4.2 mm
round the 4 cm leg); the air inductance of 562 15 30.69 / 33.60 / 36.60 mH (**−8.7 % / +8.9 %**); the leakage of 562
14 → 14 L_σ1 64.73 / 63.99 / 63.16 mH (**+1.2 % / −1.3 %**), k 0.9793 / 0.9795 / 0.9798. [weakens] the air
inductances' comparison with the printed values: the bore alone moves them by ±9 %, more than their 2–7 % deviation
(the printed 36 mH lies inside the band; it is not fitted). The leakage is robust. STATUS text below.

### L6 — isotropy and the leakage

*Measured* (r03 (2), 562 14 → 14, linear, 3.33 mm): L_σ1 = 63.99 mH at µr 2500, 61.26 at 270 (−4.3 %), 56.71 at 100
(−11 %), 44.87 at 30 (−30 %: the stack's normal permeability everywhere, an extreme lower bound). The module's
«Idealisations» states the bound; the anisotropy is then a −4 % effect at the review's √(µ_xy µ_z) scaling, bounded
by −30 %; the leakage stays a hypothesis (L2).

### L7 — secant against small-signal

*Fix (docstrings):* `LangevinCurve` and `Solution.inductance` say the secant matrix on the tips' locus is the
amplitude's, the incremental one is the locus's slope, not the reversible (small-signal) permeability at a point of a
loop (where only the κ = 0 cells move for a small reversal); W46 text below.

### X1–X3

For the integrator: the registration of `core.em.magnetostatics` (X1) and the cost claim (X2, with N6's numbers) are
in the texts below; X3 (LD P3.4.5.2, a page that returned 404) stays a lead in STATUS.

## For the integrator (I4) and the world W46

### W46 must

1. **Magnetising branch (L1):** take it from the 1-D model (`iron_core`), never from a 3-D solve; show l_e ∈ {0.41,
   0.48, 0.56 m} as one sensitivity of the magnetising current (× 0.854 / 1 / × 1.167 at a stiff source, r03 (3)):
   e.g. the design's no-load 73 mA (562 13 on the supply) → about 62 / 73 / 85 mA; way 9's 1.17 A (106 % of the
   supply's 1.11 A) → about 1.00 / 1.17 / 1.37 A, i.e. **below the supply's rating with l_e = 0.41 m**: the way's
   text must carry that dependence, W46's own runs giving the numbers.
2. **Leakage (L2, L5, L6):** L_σ from the 3-D model per pair (E-B notes §4.5), stated as a computed hypothesis, with
   its bands: bore ±1.3 % (R ±5 %), winding length 6.3 cm +2.3 %, fill 0.5 −0.7 % (review c08 (3)), isotropy −4 %
   (bound −30 %), grid and far grid ≤ 1 %.
3. **k (L4):** wherever a coupling is shown, `ms.coupling(L_σ1, L_σ2, L_m1(1-D, at the operating point), turns)`, not
   `leakage(...)["k"]` (0.971 against 0.977 for 562 14 → 14 at 20 A-turns), and say it moves with the operating point.
4. **Secant only (L7):** inductances from the 3-D model enter as secant values for an amplitude; no 3-D incremental
   value as a small-signal AC inductance of the iron core (the leakage is µ-insensitive, so this concerns only the
   open-core and gapped set-ups and the magnetising branch).
5. **Loaded ratio (L3):** compute U2/U1 and the currents of the §3.1 `transformer` recording and §3.3 way 8 with the
   leakage, the supply's impedance and the hysteretic core, and write those numbers into the captions and the way's
   outcome; the way's «why» names the leakage reactance first (X_σ ≈ 5 Ω per 250-turn side at 50 Hz against a 10 Ω
   load), the windings' resistance second.
6. **Numerics:** quote the far grid's floor (one more solve with growth 1.15) beside every Richardson value (N1);
   stay within `MAX_BYTES` (N6: LD's two-coil core down to cells of about 1.2 mm, ~1.6 M nodes, 8–11 min per
   operating point; 2.5 mm: 1 min, 0.9 GB).

### Design `lfphys/sources/explore_EX4_2026-12-07_design.md` (I4 edits)

- §2.7, the «magnetostatics» row, tolerance column → «staircased bodies (sphere, toroid) first order in the cell,
  Richardson (p = 1) of the two finest of three grids within 0.5 % (measured 2e-4, 3e-3); conforming air coils second
  order, Richardson within 1e-3 of Neumann's formula, the remaining 9e-4 the graded far grid's floor (2e-4 at growth
  1.15); two coaxial windings' mutual inductance (Neumann's formula for square turns, as LD's coils are; not Maxwell's
  circles) within 0.3 % at 5 mm cells; the gapped frame within 1–1.1 of the textbook fringing factor; the printed air
  inductances within their «approx.» and the bore's ±9 % band» (review R-E4b V2, V1, T4, L5).
- §3.1 `transformer` row and §3.3 way 8: the numbers 0.893 / 0.455 / 3.36 and the currents 0.84 A / 2.62 A replaced
  by W46's computed values (leakage-aware phasor estimate meanwhile: 0.65 at 10 Ω, 0.10 at 1 Ω; 250 : 1000 at 100 Ω
  1.96), way 8's «why» as in W46 item 5; §7 row 3 («without the magnetostatic step: no leakage flux») → «the leakage
  from the 3-D magnetostatics (`core.em.magnetostatics`), a computed hypothesis (no measured loaded ratio of the kit
  found)».
- «After the implementation»: the far grid's floor (N1), the memory model (N6).

### STATUS (the EX4 V-item; proposed wording, replacing the E-B notes' §7 items 1, 5, 6)

1. [weakens] **The published loop's path length.** LD's loop gives H = N i/l_e with an unprinted l_e. With the centre
   line (0.48 m) the 1-D model reproduces the loop by construction; a 3-D model with the same curve as the local law
   gives the frame's effective path (about 0.41 m: +17–19 % flux in linear iron, 9–25 % with the nonlinear curve),
   so the magnetising branch comes from the 1-D model, with l_e ∈ {0.41, 0.48, 0.56 m} shown as a sensitivity
   (magnetising current × 0.854 / 1 / × 1.167); «de-embedding a local curve» reduces to choosing l_e (review R-E4b L1).
2. **The leakage** L_σ ≈ 2.55·10⁻⁷ H × N² per winding is the solver's (verified per section against 2-D estimates in
   the review's c07–c11, mutual inductance against Neumann's formula); the textbook window formula gives 13 times
   less (most of the leakage is outside the window: the outer, front and back sides). A computed hypothesis until a
   loaded ratio of LD's kit is measured (none found; LD P3.4.5.2's page, said to compare a «hard» and a «soft»
   transformer, returned 404: a lead, review R-E4b X3). Bands: bore ±1.3 %, isotropy −4 % (bound −30 %), winding
   length and fill +2.3 / −0.7 %.
3. **The coils' bore** comes from 562 15's «9.5 Ω approx.»: ±5 % in R gives p = 2.16–2.42 cm (clearance 1.6–4.2 mm
   round the leg), the air inductance of 562 15 30.7–36.6 mH (±9 %), the leakage ±1.3 %.
4. **The loaded ratio** of §3.1/§3.3 is W46's computation with the leakage (L2), not the design's estimate.
5. **Numerics** (replacing the notes' item 5): air coils on conforming grids second order, staircased bodies and gap
   fringing first order; the graded far grid adds a floor of ~1e-3 at growth 1.3 that refining h does not remove
   (measured per result with growth 1.15); the box bracket's half-width is the box's error only; memory as N6.
6. **Not yet tested:** a leakage test in a 2-D limit against an independent 2-D solver (review R-E4b V1, second
   half).

### LAYERS.md §3, the engine README, PLAN.md (X1, X2)

The E-B notes' §8 rows, with these changes: in the LAYERS row add «`square_mutual` (Neumann's formula for coaxial
square windings), `coupling`, `memory_estimate` / `MAX_BYTES`» to the closed forms and the refusals; PLAN EX4 «E-B
done, reviewed (R-E4b processed 2026-12-08)». The cost line (X2) → N6's table.

### `iron_core.py` (R-E4a's file; apply after R-E4a's processing)

```diff
@@ def ld_field_problem(windings, h: float = 0.0025, yoke: bool = True, gap: float = 0.0, material=None,
     """LD's U-core 562 11 with ``windings`` (``ld_winding`` dicts) as a 3-D magnetostatic problem: the U 15 cm wide and
     ``height`` high (the sheet's 13 cm), 4 cm × 4 cm limbs, the 4 cm yoke (``yoke``; lifted by ``gap``); the material,
     by default, the fitted model's initial curve (which is also its normal curve, the tips of symmetric loops) as an
-    isotropic law B = f(|H|) H/|H| — an idealisation: the laminations are anisotropic and the published loop is the
-    assembled core's apparent curve (measured in EX4 step E-B: the 3-D closed core then carries 9–25 % more flux than
-    the 1-D model with the same curve; STATUS)."""
+    isotropic law B = f(|H|) H/|H| — an idealisation: the laminations are anisotropic, and the published loop's H axis
+    is N i/l_e with a path length LD does not print. The 1-D model with the centre line (0.48 m) reproduces the loop
+    by construction; this 3-D model with the same curve as the local law gives the frame's effective path instead
+    (about 0.41 m: +17–19 % flux in linear iron, 9–25 % with the curve; review R-E4b L1). So take the leakage, open-core
+    and gapped inductances from here (insensitive to µ) as secant values, and the magnetising branch from the 1-D model
+    with l_e ∈ {0.41, 0.48, 0.56 m} as its sensitivity; the incremental matrix on this curve is the tips' locus slope,
+    not a small-signal inductance (L7; STATUS)."""
```

The E-B notes' `hook_iron_core.py` and `tests/test_magnetostatics.py::_ld_coil` are unaffected.

## Final runs (2026-12-08, Docker, after the move to `archive/`)

`tests/test_magnetostatics.py` 24 passed in 128 s (`response_checks/out/tests.out.txt`; the same file on the module as
reviewed: 8 failed, 16 passed, `out/before.out.txt`); `tests/test_codes.py`, `tests/test_i18n_engine.py`,
`tests/test_iron_core.py` 192 passed. No new code; four msgids added to `lfphys/lfphys/locales/ru.json` (load-merge-write,
the old file reproduced byte for byte before writing).
