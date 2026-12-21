# Review R-E3 (RB1 build): R03's engine — `core.quantum.sorkin` (step E3), `core.quantum.line_spectrum` (step F3, C3) and F3's far-field floor finding

**Status: awaiting processing.** Internal review (a subagent that wrote none of the reviewed code), delivered
2026-12-19. Rules: `../README.md` («Rules for reviewers»), `../../AGENTS.md` §3 rule 6. Not processed, not archived by
the reviewer; no `RESPONSE.md` is written here.

## Scope (only what is new, owner 2026-11-28)

1. `lfphys/lfphys/core/quantum/sorkin.py`, `lfphys/tests/test_sorkin.py` (step E3; its notes
   `lfphys-work/rb1/e3/final.md`, outside the repository);
2. `lfphys/lfphys/core/quantum/line_spectrum.py`, `lfphys/tests/test_line_spectrum.py` (step F3, the shared extension
   C3) and F3's finding on R03's far-field floor: `lfphys/sources/explore_RB1_2026-12-14/r03_floor_*.py` with their
   outputs `r03_floor_*.txt`; F3's notes `lfphys-work/rb1/f3/final.md`, `api.md`;
3. both steps' additions to `lfphys/lfphys/codes.py`, `lfphys/tests/test_codes.py`, `lfphys/lfphys/locales/ru.json`
   (the uncommitted diff against HEAD 6f39e5a).

Context read, not reviewed: the design `lfphys/sources/explore_RB1_2026-12-14_design.md` §3 (R03) and §4 (C3, C4),
`AGENTS.md` §1 and §3, the prototype `kappa_tdse.py` / `kappa_convergence.py` (the bench builds S1 through them),
`schrodinger_nd.py` (`plane_values`, `absorbing_layer`, `layer_reflection`), `run_family.WaveRun`. The world
`visualizations/r03_sorkin_plate_2d/` (step W3, in progress) is not reviewed; F3's notes' statements about the
design's §3.3 numbers are not re-checked.

## Environment

* Code: the live working tree (HEAD 6f39e5a + the uncommitted files above); the sha256 of every reviewed file in
  `reviewed_files.sha256`, taken at the start and re-checked at the end (unchanged).
* Docker image `lfphys-viz` (CPU, `LFPHYS_NO_GPU=1`, `OMP_NUM_THREADS=1`), `--cpus 4 --cpuset-cpus 12-15 --memory 6g`,
  containers `lf-rb1-re3-*`, the repository read-only at `/lf`, F3's stored run data (`lfphys-work/rb1/f3/runs/`)
  read-only at `/f3runs`, the review's run data in the reviewer's scratch folder (`lfphys-work/rb1/re3/runs/`, not in
  the repository). Runs over 2 min under the host's shared lock with its gate (MemAvailable ≥ 20 GB, load < 10,
  io full avg60 < 20; `scripts/heavy.sh`, runner `scripts/run.sh <name> <command>`, both with the host's absolute
  paths). The papers were downloaded (generic client name, no personal data) to the scratch folder only.

| script | output | what |
|---|---|---|
| `scripts/re3_line_checks.py` | `out/re3_line_checks.txt` | second routes for what the unit tests leave out: `parseval_flux` against a run's own time-integrated flux (exact periodic continuation); `far_field` with `dF` and with a taper against a closed form; `raised_cosine`; `check_free` on obstacles beside the span, a non-planar absorber, a vector potential, W1's back mask; the sign conventions |
| `scripts/re3_mutants.py` | `out/re3_mutants_S.txt`, `out/re3_mutants_L.txt` | 11 one-line mutants of the two modules (edited in memory only) against the two new test files |
| `scripts/re3_sorkin_checks.py` | `out/re3_sorkin_checks.txt` | incoherent backgrounds of one, two and three apertures; a Hermitian-symmetric non-sesquilinear form; the four groups from their definition |
| `scripts/re3_floor_runs.py` | `out/re3_floor_runs.txt` | eight-closure families with F3's own bench (imported, unchanged): the dose test (faces of half the reflection), the world's smooth faces on front1, the time step halved (a quartered step is in the script, not run), a reproduction of F3's W1/F1; 28 CPU-min under the lock |
| `scripts/re3_floor_compare.py` | `out/re3_floor_compare.txt` | κ_far by the script's own few lines (no engine function) on F3's stored runs and the review's: consistency with F3's numbers, F3's resolution over wider bands, the dose test, front1, dt, the distance route at one energy against a recorded line, the default pad |
| F3's `r03_floor_parseval.py` (unchanged) | `out/r03_floor_parseval_pads.txt` | F3's Parseval case (smooth faces, packet clear) re-run with pads 4, 64, 256, 1024 |
| `pytest` of the new and related tests | `out/t_units.txt` | `test_sorkin`, `test_line_spectrum`, `test_codes`, `test_i18n_engine`, `test_layers`, `test_boundary`: 484 passed |

## Summary

| # | severity | where | finding |
|---|---|---|---|
| E3-1 | error | `line_spectrum.py` docstring; `test_line_spectrum.py` docstrings | «the tests compare» `parseval_flux` with the run's flux, «and Parseval», «the far field with the derivative per angle too»: no test does; 7 of 8 one-line mutants of `line_spectrum` pass (parseval's 1/2πħ, far_field's dF sign, the taper inverted or ignored, check_free's layer test removed, kz_min). The code is right where checked by second routes (Parseval 1.25×10⁻⁷, outgoing far field 5.8×10⁻¹⁴) |
| E3-2 | error | `line_spectrum.py` docstring l. 58–63; F3 `final.md` §4, `api.md` | the far field's resolution «≤ 5×10⁻⁷» omits the time step: E₀Δt 0.1 → 0.05 moves κ_far by 2.9×10⁻⁶ (2.6×10⁻⁶ where \|κ_far\| < 10⁻⁴); over E 0.8–1.2 / \|θ\| ≤ 60° the span's share is 8.3×10⁻⁷ / 4.8×10⁻⁶: the threshold 5×10⁻⁶ has no 10× margin |
| E3-3 | should-fix | `test_sorkin.py` | `decompose`'s groups «triple_cross» ↔ «pair_pairs» exchanged and `closure_quality`'s floor removed both pass the 20 tests (the hand case has three zero groups; the near-zero test uses an exact 0) |
| E3-4 | should-fix | `LineRecorder.check_free` | checks only the span (a reflecting block beyond the line beside the span is accepted, contrary to the docstring); opt-in (derived quantities never require it); certifies any planar face layer, including the quadratic one F3 found to be the floor |
| E3-5 | should-fix | `angular_propagate`, `line_flux`, `flux_at`, `parseval_flux`, `outgoing` | default pad = 2: κ at R03's screen (L = 8) from S1's line errs 3.6–8.6×10⁻⁵ (1.6–2.7 % of max\|κ\|); pad 64 ≤ 4.7×10⁻⁷ |
| E3-6 | should-fix | `sorkin.py` docstring; design §3.4 (3) | backgrounds set by two apertures cancel in ε too (3.8×10⁻¹⁶); the design says they would not [error in earlier, design] |
| E3-7 | nit | `sorkin.py` `intensities`, `decompose` | «Hermitian form» must be sesquilinear: Q(a, b) = \|a\|\|b\| is accepted and decomposed 3.3× off without a refusal |
| E3-8 | nit | `sorkin.py` `ABOUT["basis"]`, `kappa_sawant` | equation numbers cited for Science/PRL were read in the arXiv versions; «Sawant's κ» is Sinha's ε (with P_0) over Sawant's normaliser, not their Eq. 3's ε |
| E3-9 | nit | `test_sorkin.py` | two docstring bounds tighter than the assertions (Sinha's κ 3×10⁻¹³ vs 10⁻¹²; «80 times» vs 37×) |
| E3-10 | nit | `line_spectrum.py` | A labelled «V» in the layer; an unreachable branch; `LineRun.advance` copies `WaveRun.advance`; `restore` zips silently; no uniformity check of `x`; pad < 1; a docstring claim without a kept output |
| E3-11 | nit | `codes.py`, `test_codes.py` | the new codes inside the `quantum.*` run, no group comment; `line.not_free` has no `test_codes` test |

**Counts: 2 errors, 4 should-fix, 5 nits.**

**F3's floor finding** [useful, reproduced]: the cause — the normal-incidence reflection of the window's z faces — is
shown by intervention, not only correlation, and this review's own dose test confirms it quantitatively: faces of
exactly half the Born reflection give exactly half the change (s = 0.500, correlation 1.0000); F3's W1 and F1 re-ran
bit for bit. The smooth faces' share stays ≤ 2×10⁻⁷ also on a mask geometry (front1, κ ~ 3×10⁻²). What is not right is
the resolution built on it (E3-2). **E3's `sorkin`** is correct in everything checked (the identity, the groups, both
normalisations against the papers' texts, refusals); its findings are about the tests and one docstring.

## Findings

### E3-1 [error] `line_spectrum`: three verification claims that no test makes; 7 of 8 one-line mutants pass the tests

**Where.** `lfphys/lfphys/core/quantum/line_spectrum.py` module docstring l. 33–35 («Parseval in time ties the routes
together: … (``parseval_flux``), the second route that the tests compare with the run's own flux record»);
`lfphys/tests/test_line_spectrum.py` module docstring l. 3–7 («… and Parseval: the time-integrated flux through a plane
against the energy integral of the propagated stationary fluxes»); `test_the_outgoing_part_removes_a_returning_wave`
(l. 137–138: «… the far field with the derivative per angle too»).

**Evidence.** No test calls `parseval_flux`, `energy_weights`, `raised_cosine`, `fast_size`, `LineRecorder.weights`,
`.line`, `.flux_at`, `.far_field`, nor `far_field` with `weights` or `dF`, nor `outgoing` with its `kz_min` cut (grep
of the test file); the outgoing test's body checks `outgoing` only. `check_free`'s face-layer branch is reached only by
a planar layer that passes. One-line mutants (`out/re3_mutants_L.txt`), each run against both new test files:

| mutant | effect | tests |
|---|---|---|
| L1 | `parseval_flux` without its 1/(2πħ) | pass |
| L2 | `far_field`'s outgoing part per angle with the sign of dF flipped (returns the incoming wave) | pass |
| L3 | `raised_cosine` inverted (1 at the span's ends, 0 inside) | pass |
| L4 | `LineRecorder.far_field` ignores its taper | pass |
| L5 | `check_free` accepts any W once a layer begins (no planarity, no monotony) | pass |
| L6 | `outgoing` splits the grazing components too (`kz_min` ignored) | pass |
| L7 | `line_flux` with the wrong sign | **caught** |
| L8 | energy weights by the left rectangle rule (harmless where the band's ends hold nothing) | pass |

Where I checked the code by second routes it is right (`out/re3_line_checks.txt`): `parseval_flux` against a run's
own time-integrated flux through a plane 2λ beyond the line (a free packet, a window periodic in x, the line spanning
it, pad 1 = the exact periodic continuation; 800 energies) agrees to **1.25×10⁻⁷ of the peak** (the order-16 difference
of the run's flux at λ/8), while dropping 1/(2πħ) is 5.3 off and dropping the weights 15 off; `far_field` with `dF` on an
outgoing (20°) plus a returning (−35°) Gaussian beam equals the outgoing beam's closed form √(ħ/2πm) k cosθ a₊(k sinθ)
to **5.8×10⁻¹⁴**, with a 6λ taper too; the flipped sign would be 100 % off. So the defect is the verification and its
stated claims (AGENTS.md §3 rule 5: every function tested against a closed form or a second method; rule 11: no claim
without its check), not — as far as checked — the results.

**Fix.** Add unit tests (templates: `scripts/re3_line_checks.py` §1 — about 10 s; §2; §3; §4 (b), (b′)):
`parseval_flux` on a free packet in a periodic window against `LineRun`'s plane flux (tolerance 10⁻⁵ of the peak
catches both factors); `far_field` with `dF` and with `weights` against the closed form (10⁻¹⁰); `raised_cosine`'s values;
`LineRecorder.far_field` / `flux_at` against the free functions with the recorder's taper; `check_free` refusing a
non-planar absorber beyond the line and a slab followed by free space. Or reduce the three docstrings to what is tested.

### E3-2 [error] The far field's stated resolution (≤ 5×10⁻⁷) leaves out the time step, which moves κ_far by 2.9×10⁻⁶; the threshold 5×10⁻⁶ has no 10× margin

**Where.** `line_spectrum.py` module docstring l. 58–63 («Faces whose profile is smoother at the face … bring that to
≤ 1.6×10⁻⁷; what is left there is the line's span (≤ 5×10⁻⁷) and, for a packet started overlapping the scatterer, its
start (≤ 2.5×10⁻⁷ …)»); F3's `final.md` §4 («the far field's numerical resolution is ≤ 5×10⁻⁷ (max over |θ| ≤ 30°, E
0.9–1.1 E0); the world may show far-field κ where |κ| ≥ 5×10⁻⁶ (10×)») and `api.md` («For R03's world»: «Resolution
measured for S1 at λ/8: ≤ 5e-7 over |θ| ≤ 30°, E 0.9–1.1 E0 → show far-field κ only where |κ| ≥ 5e-6», next to «Record
many energies (κ_far(0, E) swings ±1.2e-3 over 0.8–1.2 E0 …)»).

**Evidence.** (a) **The time step was not in F3's decision-rule set** (h, z faces, z and x layers, window, run
length). This review ran F3's G0 (S1, the smooth faces, the same bench and knobs) at E₀Δt = 0.05 instead of 0.1
(`out/re3_floor_runs.txt`, `out/re3_floor_compare.txt` (7)): κ_far changes by up to **2.9×10⁻⁶** over |θ| ≤ 30°, E
0.9–1.1 (at E 1.085 E₀, θ = −17°, where |κ_far| = 3.1×10⁻⁴), and by up to **2.6×10⁻⁶ at the points where |κ_far| <
10⁻⁴** (698 of them), so it is not only a relative error of large κ; at (0, E₀), on κ_far's zero crossing, by
1.6×10⁻⁷. With a second-order error (Strang; the design's §3.2 measured second order for the near field) the run at
E₀Δt = 0.1 is off by about 2.9×10⁻⁶ / (1 − 1/4) ≈ 3.8×10⁻⁶ (the order itself was not measured here: a third run at
E₀Δt = 0.025, `s4_dt025` in the scripts, waited for the host's lock behind two full engine suites and was cancelled
before it started). That is ~7× the stated resolution and ~0.8 of the threshold 5×10⁻⁶. The near field moves by
4.6×10⁻⁷ (the design's §3.2 budget, «time step 4.4×10⁻⁷»; at x = 0 3.1×10⁻⁸ against its «4×10⁻⁸ at the centre»): at
one energy the far field is again more sensitive than the energy-integrated near field, as with the faces. The
design's own `r03_conv_S1.txt` (old faces, whose share does not depend on the step) already showed it: max|κ_far(E₀)|
over |θ| ≤ 30° = 1.86, 1.90, 1.91, 1.92×10⁻⁴ for E₀Δt = 0.2, 0.1, 0.05, 0.025, and κ_far(0, E₀) moving by 1.5×10⁻⁷
from 0.1 to 0.05 as here (1.6×10⁻⁷).
(b) **The band.** F3's own stored runs (κ_far recomputed by this review's own lines, equal to F3's printed values to
≤ 5×10⁻¹¹, `out/re3_floor_compare.txt` (1)), the largest change against G0 over wider bands ((2)):

| change | E 0.9–1.1, \|θ\| ≤ 30° (F3's band) | E 0.8–1.2, ≤ 30° | E 0.8–1.2, ≤ 45° | E 0.8–1.2, ≤ 60° |
|---|---|---|---|---|
| faces moved (G1–G4) | 1.6×10⁻⁷ | 1.8×10⁻⁷ | 1.8×10⁻⁷ | 1.8×10⁻⁷ |
| h 1/10, 1/12, 1/16 | 2.0×10⁻⁷ | 2.6×10⁻⁷ | 4.4×10⁻⁷ | 8.3×10⁻⁷ |
| the line's span 26 vs 18 (X32) | 4.8×10⁻⁷ | **8.3×10⁻⁷** | **1.7×10⁻⁶** | **4.8×10⁻⁶** |
| the time step 0.1 → 0.05 (this review) | **2.9×10⁻⁶** | **2.9×10⁻⁶** | **2.9×10⁻⁶** | **2.9×10⁻⁶** |

Over the band F3 tells the world to show the span's share alone exceeds 5×10⁻⁷, and at |θ| ≤ 60° it equals the threshold.
(c) What does hold [useful]: the faces' share is small also where κ is large — on W1's front1 geometry (a mask 1λ before
the closed slit, κ_far(0, E₀) = −3.39×10⁻², the world's «Closing a slit» point) the world's smooth faces moved by λ/8
change κ_far by ≤ 7.3×10⁻⁸ (E 0.9–1.1) and ≤ 2.0×10⁻⁷ (E 0.8–1.2) at any |θ| ≤ 60° ((5)); the face's share does not grow
with κ.

**Fix.** Add the time step to the far field's floor (E₀Δt = 0.05 and 0.025 against 0.1, or Richardson on the
second-order error), and either run R03's far field at a smaller step or set the threshold ≥ 10× the measured total
(≈ 4×10⁻⁵ at E₀Δt = 0.1 by this measurement); state the resolution with the band and the angles it was measured over
(the span's share grows with the angle) in the docstring, `api.md` and STATUS; the per-geometry re-measurement (F3's
open item (b), step W3's `r03_w_floor.py`) must include the time step, not only the faces.

### E3-3 [should-fix] `test_sorkin`: the decomposition's groups and the quality floor are not pinned

**Where.** `lfphys/tests/test_sorkin.py`: `test_a_hand_computed_decomposition` (the only test that checks a group),
`test_near_zero_denominators_are_flagged_without_warnings`.

**Evidence.** Mutants (`out/re3_mutants_S.txt`): S1 — `decompose`'s groups «triple_cross» and «pair_pairs» exchanged —
passes all 20 tests (the random tests check only the total; in the hand case c_ABC = 0 and no pair–pair product, so
three of the four groups are 0 and the exchange is invisible); S3 — `closure_quality` never flags (`mag[j] > 0`) —
passes, because the near-zero test puts slit A's amplitude at **exactly** 0 (x − 0.5 = 0 in floating point at
x[25]), where any floor gives NaN. (S2, Sinha's flag relative to max δ instead of max P_ABC, also passes; that is a
choice, listed for completeness.) The world shows the groups («Where κ comes from», design §3.6) and the quality ratios
with every κ. The code is right: the four groups recomputed from their definition (the 27 ordered pairs) equal
`decompose`'s bit for bit on random amplitudes (`out/re3_sorkin_checks.txt` §3).

**Fix.** A hand case with every group non-zero, e.g. c₀ = 0, c_A = c_B = c_C = 1, c_AB = 0.1, c_AC = 0.2, c_BC = 0,
c_ABC = 0.05: A_AB = 2.1, A_AC = 2.2, A_BC = 2.0, A_ABC = 3.35; triple 0.0025, triple_cross 0.33, looped_pairs 0.6,
pair_pairs 0.04, ε = 0.9725 (computed by hand and by the identity). And a quality case with |c_j| = 10⁻⁹ of the row's
scale: NaN at the default floor, finite at floor 10⁻¹².

### E3-4 [should-fix] `check_free` checks only the span, is opt-in, and certifies a reflecting face

**Where.** `line_spectrum.py` `LineRecorder.check_free` (l. 303–356) and its docstring («… with ``to`` None, anywhere
beyond the line up to the window's face, where only a planar absorbing layer at the face is allowed»), the module
docstring l. 37–40.

**Evidence.** (a) Only the span's samples are tested (`cut(a, i)` takes `[sel]`): a reflecting block 3E₀ high beyond the
line at x 12…15, z 4…6, with the span ±10, is **accepted**; with the span ±15.5 it is refused (`out/re3_line_checks.txt`
4 (a), (a′)). Waves leaving the span's right end at about 25°–70° from the normal reach such a block and come back
through the line, which the angular continuation takes as outgoing. (b) Nothing calls the check: `far_field`, `flux_at`, `line`, `parseval_flux`
compute from a line that was never checked (the D-R03 «void far field» of a line inside a mask, design §3.2, recurs if
a caller forgets; the bench calls it, `api.md` asks for it). (c) A planar face layer is accepted whatever it reflects:
the quadratic 6λ, 2E₀ face that F3 found to be R03's far-field floor (|r| = 1.8×10⁻⁴) passes the same as the smooth one
(2.3×10⁻⁷); r12's apparatus still builds power-2 faces (F3's open item (g)). Correct refusals were confirmed: a non-planar
absorbing strip, a slab followed by free space, and W1's back mask for the closures that have it (lines 1.5–3λ behind
the exit face refused, 4λ accepted, ABC accepted at every gap: 4 (b), (b′), 4d).

**Fix.** (a) Test the whole width beyond the line, allowing outside the span only the side layers (W only, V = A = 0,
W not decreasing outwards), or state that the check covers the span only. (b) Keep the check's result in the recorder
(e.g. `checked`) and refuse the derived quantities until it passed. (c) Return the face layer's normal-incidence
reflection at the recorded energies (the sampled profile through `schrodinger_nd.layer_reflection`, or the Born face
term p!(W₀/w^p)m/(ħ²k(2k)^{p+1})), and let the caller set a limit (R03: ≤ 10⁻⁶).

### E3-5 [should-fix] The propagation's default zero padding (pad = 2) is far below what the module's own measurements need behind a plate

**Where.** `angular_propagate`, `outgoing`, `line_flux`, `LineRecorder.line`, `.flux_at`, `parseval_flux`: `pad = 2.0`
(l. 139, 165, 178, 395, 414, 420); the docstring of `angular_propagate` and `api.md` (pad ≥ 64 for the distance route).

**Evidence.** On F3's G0 (S1, smooth faces) κ(x, L = 8) from the line 1.5λ behind the exit face at the default pad 2
errs **3.6–8.6×10⁻⁵ over |x| ≤ 6 (1.6–2.7 % of max|κ|)** for E 0.8–1.2 against pad 512; against the line recorded 2.5λ
further (its own F and order-16 derivative), the propagated κ errs 3.2×10⁻⁵ at pad 2, 9.6×10⁻⁶ at pad 4, ≤ 4.7×10⁻⁷ at
pad 64 (`out/re3_floor_compare.txt` (6)). A caller who takes the default gets κ at a screen ~100× worse than the
module can give, without a sign.

**Fix.** Default pad = 64 for these functions (1-D FFTs of a few hundred samples × 64: negligible next to a run), or no
default; keep pad = 1 as the explicit periodic option.

### E3-6 [should-fix] Incoherent backgrounds: the docstring names one-aperture backgrounds only; the design's §3.4 (3) says a two-aperture one would not cancel — it does

**Where.** `sorkin.py` module docstring l. 43–45 («an incoherent background, the same in every closure or set by one
aperture's state alone, cancels in the alternating sum»); design §3.4 (3) («incoherent backgrounds per aperture cancel
exactly, one depending on two apertures would not and is not modelled»), which the world's README is to state.

**Evidence.** `out/re3_sorkin_checks.txt` §1, on affine amplitudes: max|ε|/max P with a background set by one aperture
5.7×10⁻¹⁶, by two apertures (A, B) 3.8×10⁻¹⁶, by each pair 5.7×10⁻¹⁶, by all three 5.7×10⁻². ε is the third-order
inclusion–exclusion sum: grouping the eight closures by their intersection with {j, k}, each group is a ± pair, so every
function of the closure that does not depend on all three apertures cancels.

**Fix.** Docstring: «an incoherent background that depends on the states of at most two apertures cancels in ε (one
that depends on both j and k changes I_jk, hence Sinha's δ; any background changes Sawant's normaliser); only one that
depends on all three survives». The design's §3.4 (3) is an [error in earlier] for the integrator to correct before
the world's README copies it.

### E3-7 [nit] `sorkin`: «Hermitian form» should be «sesquilinear Hermitian form»; a non-sesquilinear one is accepted and decomposed wrongly

**Where.** `sorkin.py` docstring l. 23–24, `intensities`, `decompose`, `from_connected`.

**Evidence.** Q(a, b) = |a||b| has Q(b, a) = Q(a, b)* and gives the Born intensities, so `intensities(form=…)` accepts
it; `decompose(c, form=…)["total"]` then differs from ε by 3.3 × max|ε|, without a refusal (`out/re3_sorkin_checks.txt`
§2). The identity needs Q(Σ c_T, Σ c_U) = Σ Q(c_T, c_U).

**Fix.** Say «sesquilinear» in the docstrings; optionally a polarisation check in `decompose`/`from_connected`
(Q(a + b, a + b) − Q(a, a) − Q(b, b) = 2 Re Q(a, b) on two of the given c_T).

### E3-8 [nit] Citations: equation numbers read in the arXiv versions; «Sawant's κ» uses Sinha's ε

**Where.** `sorkin.py` `ABOUT["basis"]`, the module docstring and `kappa_sawant`: «Science 329, 418 (2010), Eqs. 4–6 … checked against
arXiv:1007.4193v1», «PRL 113, 120406 (2014), Eq. 3 … checked against arXiv:1308.2022v2».

**Evidence.** The equations and quoted sentences are in the arXiv texts as quoted (verified here, see below); the
journals' typeset numbering was not checked (paywalled) by E3 nor here. Also, `kappa_sawant`'s docstring «κ = ε /
P_ABC(centre) (Sawant et al. 2014, Eq. 3)»: Sawant's Eq. 3 is κ = ε/δ with their own ε (Eq. 2: «ε = p_ABC − (p_AB + p_BC
+ p_CA) + (p_A + p_B + p_C)», no p_0); the module divides Sinha's ε (with −P_0) by Sawant's normaliser. With a leaking
closed plate (W1's black wall: c₀/c_A = 1.8×10⁻²) the two differ by P_0/P_ABC(centre). The module docstring says it
right («κ normalised by the triple pattern at the centre»); the function's does not.

**Fix.** Cite the numbering as the arXiv versions' («arXiv:1007.4193v1, Eqs. 4–6»), or check the journal pages; in
`kappa_sawant`: «Sinha et al.'s ε (Eq. 4, with P_0) over Sawant et al.'s normaliser (their Eq. 3)».

### E3-9 [nit] `test_sorkin` docstrings promise tighter bounds than two assertions test

**Where.** `test_leaky_closures_with_backgrounds_give_no_kappa` docstring («|κ| ≤ 3×10⁻¹³ in both normalisations»)
against `worst["sinha"] <= 1e-12`; the module docstring («the round-off measured on the development host is 80 times or
more below the limit») against E3's measured 2.7×10⁻¹⁴ for Sinha's κ (37×).

**Fix.** Say 10⁻¹² for Sinha's κ and «37 times or more».

### E3-10 [nit] `line_spectrum` details

**Where / evidence / fix.** (a) A vector potential inside the face layer is refused with `what = "V"`
(`out/re3_line_checks.txt` 4c; l. 349–350): report the field's name. (b) l. 334–336 (`if not bad: if layer is not
None: refuse(...)`) is unreachable — the loop breaks at the layer's first plane; remove it. (c) `LineRun.advance` copies
`WaveRun.advance`'s body: a later change of that body (e.g. C2's flux with the drive's A at the step's time) would not
reach `LineRun`; a per-step hook in `WaveRun` avoids the copy. `LineRun.restore` zips the recorders with the saved
states, so a count mismatch passes silently: refuse it. (d) `far_field` takes dx from the first two samples without
checking that `x` is uniform; `_spectrum` treats pad < 1 as 1 silently; a recorder with `order = 0` on the grid's first
or last plane is not refused at construction (it is at the first sample). (e) `angular_propagate`'s docstring states
that Matsushima & Shimobaba's band limit «made it worse»; its only record is a line of F3's private `progress.md`
(«1.4e-3..3.9e-5: removed again»), no kept output in the repository: give it one, or mark it a hypothesis (rule 11).

### E3-11 [nit] `codes.py`: the new codes sit inside the `quantum.*` run

**Where.** `lfphys/lfphys/codes.py` (diff): `sorkin.bad_input`, `sorkin.dark_centre` between
`quantum.negative_probability` and `quantum.bad_profile`; `line.not_free` between `quantum.state_mismatch` and
`hydrogen.level`; no group comment as the file's other groups have. `test_codes.py`'s docstring says a code is «raised
by its condition (one test each)»: `line.not_free` has no test there (its condition is tested in
`test_line_spectrum.py`).

**Fix.** A group comment and the codes in their own place; a one-line `_raises("line.not_free", …)` in
`test_codes.py` if the file's rule is meant literally.

## Checked and found correct [useful]

Each item: what was checked, how, the result. All [useful] unless marked.

* **Quotations, re-read in the sources** (downloaded to the reviewer's scratch folder, not the repository).
  Sinha et al., arXiv:1007.4193v1 (sha256 58f81564…, the same file E3 read), page 5 rendered and read (the equations
  are typeset as images): Eq. (4) «ε = p_ABC − p_AB − p_AC − p_BC + p_A + p_B + p_C − p_0», Eq. (5) «κ ≡ ε/δ», Eq. (6)
  «δ = |I_AB| + |I_BC| + |I_CA| = |p_AB − p_A − p_B + p_0| + |p_BC − p_B − p_C + p_0| + |p_CA − p_A − p_C + p_0|», and
  «Here, δ is the sum of the absolute values of the double slit interference terms»; Eq. (2) «I_AB := P_AB − (P_A +
  P_B)» (no p_0), as the module says. Sawant et al., arXiv:1308.2022v2 (sha256 8b8282d7…): «This choice of
  normalization can sometimes lead to false peaks in the κ as a function of detector position due to the denominator
  becoming very small at certain positions. We use a somewhat different normalization, δ = Imax, where Imax is the
  intensity at the central maximum of the triple slit interference pattern to avoid this problem. Then the normalized
  quantity κ is given by: κ = ε/δ (3)», and «the normalization δ is given by δ = |K ABC (0)|²»; their own ε (Eq. 2) and
  I_AB have no p_0. Crossref: Science 329, 418–421 (2010-07-23), PRL 113, 120406 (2014-09-19), Mod. Phys. Lett. A 9 (33),
  3119–3127 (1994). The module's quotations and attributions are faithful (the equation numbers: E3-8).
* **The algebra of `sorkin`.** ε = Σ_{T∪U=ABC} Q(c_T, c_U) re-derived (the inner sum over S ⊇ T ∪ U is (1 − 1)^{3−|T∪U|});
  27 ordered pairs (3³), 14 unordered, groups 1 + 7 + 3 + 3; I_jk = 2 Re Q(c_j, c_k) + Q(c_jk, c_jk) + 2 Re Q(c_jk, c₀ +
  c_j + c_k); ε ≡ 0 for affine amplitudes (leaks, coherent background). The in-place fast Möbius transform is valid in
  any order within a pass (S∖{j} is not changed in pass j). The four groups from their definition equal `decompose`'s
  bit for bit; the total equals ε of the intensities to 3.9×10⁻¹⁵ (`out/re3_sorkin_checks.txt` §3). The two
  normalisations are the papers' (Sinha: point by point, with p_0; Sawant: one central value per row). Flags without
  floating-point warnings, the dark-centre refusal and the malformed-input refusals behave as documented (unit tests).
* **`line_spectrum`'s conventions and formulas.** ψ = ∫dE/(2πħ) ψ_E e^{−iEt/ħ} ⇔ F_E = ∫ψ e^{+iEt/ħ}dt (the code's
  phase e^{+iEt/ħ}); a packet of mean energy E₀ gives |F_E| largest at E₀ (`out/re3_line_checks.txt` 5b); e^{+ik_z z},
  Im k_z ≥ 0 outgoing and decaying; θ > 0 towards +x (a beam built at +20° peaks at +20°, 5a). The far field
  A(θ) = √(ħ/2πm) k cosθ F̂(k sinθ) re-derived two ways (Parseval in x with q = k sinθ, dq = k cosθ dθ, k_z = k cosθ;
  and the stationary-phase radial flux (ħk/m)|ψ|² r): |A|² is the stationary flux per radian; the outgoing split per
  angle is exact (5.8×10⁻¹⁴) and well conditioned at grazing (A ∝ k cosθ F̂ + D̂/i). The energy route ∫dE/(2πħ) j_E
  (`parseval_flux`) equals a run's time-integrated flux to 1.25×10⁻⁷ of the peak (E3-1).
* **The trapezoid in time and aliasing.** In free space the split operator's kinetic step is exact, so the recorder's
  sum over the run's own steps is the discrete scheme's stationary response, a solution of the (spectral) Helmholtz
  equation at k = √(2mE)/ħ, not an approximation of it; the only aliases are energies E ± 2πħm/Δt (62.8 E₀ at E₀Δt =
  0.1). At λ/8 no grid mode can alias (the largest kinetic energy is 2 × (π/h)²/2m = 32 E₀ < 62.8 E₀); at λ/16 such modes
  exist (up to 128 E₀), but a static potential conserves the scheme's quasi-energy and the packet holds nothing there
  (its spectrum e^{−σ²Δk²} at Δk ≈ 7k₀). The docstring's «exact up to aliasing … far outside a resolved band» holds; F3's
  «E − D 7.1×10⁻¹²» (the same plane's spectrum against the run's flux, `r03_floor_parseval.txt`) shows it.
* **The padded angular spectrum.** F3's Parseval case (smooth faces, packet started clear) re-run with F3's script
  unchanged reproduces its pad 4 and pad 64 numbers to every printed digit (2.39×10⁻⁵, 3.57×10⁻⁶) and continues: pad 256
  2.66×10⁻⁷, pad 1024 1.34×10⁻⁷ of the peak (`out/r03_floor_parseval_pads.txt`): the residual is the wrap, as
  `angular_propagate`'s docstring says, and it converges. The distance route at one energy against a line recorded 2.5λ
  further: ≤ 4.7×10⁻⁷ in κ at pad 64 over E 0.8–1.2, consistent with F3's «pad 64 ≤ 4×10⁻⁷» at L = 8.
* **The face reflection.** |r| = W₀/(4w²k⁴) for the quadratic layer re-derived (Born, integration by parts: the first
  surviving end term is W''s jump, f''(0)/(2ik)³), 1.76×10⁻⁴ at E₀ for 2E₀ over 6λ; power 4: |r| = ¾W₀/(w⁴k⁶) = 2.35×10⁻⁷
  for 4E₀ over 8λ — both as `r03_floor_layers.txt`'s three routes.
* **F3's floor: the cause is shown, not only correlated.** The chain is interventional: the faces moved at a fixed
  window change κ_far(0, E₀) by 4.5×10⁻⁵; the window moved at fixed faces by ≤ 4×10⁻¹¹; the differences oscillate in E
  with path lengths 36–37λ and 18.4λ, the round trips plate → low face (−19) and exit face → high face (10); faces of
  1000× smaller reflection reduce the face-move effect to ≤ 1.6×10⁻⁷ and the h-scatter to ≤ 2×10⁻⁷; the design's
  candidates (side layers ≤ 2×10⁻⁸, taper ≤ 3.3×10⁻⁷) do not move it. κ_far recomputed from F3's stored runs by this
  review's own lines equals F3's printed numbers to ≤ 5×10⁻¹¹ (`out/re3_floor_compare.txt` (1)). **This review's dose
  test** [useful]: quadratic faces of exactly half the Born reflection (4E₀ over 12λ against 2E₀ over 6λ: W₀/w² halved,
  the same face positions, the same phase i of r) moved by λ/8 like F3's F1: the change of κ_far(θ, E) is s times F3's
  with **s = 0.500** (least squares over E 0.8–1.2, |θ| ≤ 60°; correlation 1.0000, residual 0.2 % rms), at (0, E₀)
  2.234×10⁻⁵ against 4.466×10⁻⁵ (`out/re3_floor_compare.txt` (4)): the effect is linear in the face's reflection
  amplitude, as a once-reflected wave must be. F3's W1 and F1 re-run on this host (CPUs 12–15) are F3's arrays bit for
  bit ((3)).
* **RU and codes (rule 13).** Every msgid of both modules is in `ru.json` (`test_i18n_engine` passes); the 36 added
  entries read as correct Russian, consistent within themselves («конфигурация» for a closure, «качество закрытия»,
  «запись на линии»), with no English left and every placeholder kept. `CODES`' descriptions are developer texts
  («English: for developers», `codes.py`), not shown to users. `test_codes.py`: the frozen list and `test_sorkin_codes`
  pass.
* **Tests run.** `test_sorkin` (20), `test_line_spectrum` (8), `test_codes`, `test_i18n_engine`, `test_layers`,
  `test_boundary`: 484 passed in 31 s (`out/t_units.txt`). The sorkin tests' tolerances are 37× (Sinha's κ) to ~1500×
  above the round-off E3 measured (`e3/final.md` §4); the line tests' 53× to ~4500× above F3's measured values
  (`r03_floor_c3_checks.txt`): margins enough for other CPUs.

## Not checked

* The world `visualizations/r03_sorkin_plate_2d/` (step W3) and its use of the modules, including W3's per-screen floor
  `r03_w_floor.py` (running during this review).
* `LineRecorder` on a GPU (`op.plane` on a device): the review ran on CPUs only.
* The design's §3.3 far-field numbers that F3 says carry the old floor; D-R03's prototype beyond what the bench imports.
* The journals' typeset equation numbers (E3-8).
* The order of the far field's time-step error (E3-2: one halving measured, the second cancelled).
