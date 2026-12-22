# Response to review R-GR (AB4-b): the engine step E-GR — `core.optics.gratings` and `theories.approx.thin_gratings`

**Processed 2026-12-22** by step P-GR, a subagent that wrote neither the review nor the reviewed code (`../../README.md`,
rule 1 for responding). Worked in the snapshot of the step (5005638 + E-GR + this processing); the integrator merges
it. The review's text, scripts and outputs are kept as delivered; its scripts needed no path change after the move
(they take the repository's root `/lf` or a copy of it as an argument and write next to themselves). After the
processing the review's `scripts/edges.py` stops at its case 3, because the engine now refuses the windows of orders
that case asks for (S5); its cases are rerun by `response_checks/edges_after.py`.

**Decisions: all 13 findings fixed (S1–S6, N1–N7); none rejected.** N4 is fixed in the engine's record and script; the
choice it asks of the world (W38: the orders in the glass or behind a plate's back face) is left to W38 and recorded
as an open item for the integrator's `STATUS.md` text. Three earlier statements are withdrawn and tagged
[error in earlier] wherever they stood: «a metal relief sliced into layers does not converge in p light» (S1),
«Table 5.1's 0.7342789 is not reproduced by either polarisation» (S2), «at a Rayleigh anomaly the efficiencies are not
defined» (S3); also the docstring's «a grazing order is regular inside the structure» (S4). Numbers the review gave
were recomputed before use (rule 5): Table 5.1 and Table 4.4 read again in the downloaded chapters (0.7342789 /
0.8484781 under «Result given by [17]»; 0.4320 / 0.9518 at «100,45»), every engine number rerun here. Status per item
as `AGENTS.md` §3.11.

## Environment and checks

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), `--cpus 2`, `--cpuset-cpus` 4-5 or 6-7, `--memory 4g` (the small
class; gates checked: MemAvailable ≥ 21 GB, load < 6, io full avg60 < 1), containers `lf-ab4-pgr-*`; mutants on a copy
of the processed `lfphys/` without `reviews/`. Checks in `response_checks/` (each script with SPDX lines and `--help`;
outputs in `response_checks/out/`):

| script | output | what |
|---|---|---|
| `singular_points.py` | `out/singular_points.txt` | S3–S6, N7: Rayleigh anomalies in the incidence and the exit medium and the old refusal's case (the limit, its spread, its energy defect, the neighbours 1e-12 … 1e-6 away); an order grazing inside a homogeneous film and a `lamellar(fill = 1)` layer; the windows refused and the default windows; lossless ridges on aluminium; the blaze's side |
| `edges_after.py` | `out/edges_after.txt` | the review's `edges.py` cases 2–10 on the processed engine (that script stops at case 3: `out/edges_review_after.log`) |
| the review's `scripts/indep_rcwa.py` | `out/indep_rcwa_after.txt` | the independent RCWA against the processed engine: identical to the review's `out/indep_rcwa.txt` in every line |
| the review's `scripts/mutants.py` | `out/mutants_review_after.txt` | the review's 30 mutants on the processed code |
| `mutants_after.py` | `out/mutants_after.txt` | 13 mutants of the processing's own changes (and the successors of the review's M07 and M12, whose lines changed) |
| the step's `sources/gratings_2026-12-22/benchmarks.py`, `s38_gratings.py` (rerun) | their `.txt` beside them | every number printed before is unchanged; added: Table 5.1's s-light R₋₁ (S2), the aluminium sinusoid in p light at N = 121, 401, 1001 (S1), the orders in the glass (N4) |
| pytest | `out/tests_related.txt`, `out/tests_suite.txt` | `test_gratings`, `test_codes`, `test_i18n_engine`, `test_layers`, `test_boundary`, `test_licences`; the whole engine suite |

Results in brief: related tests **550 passed** (`test_gratings.py` 41 tests, was 29); the whole engine suite **4044
passed, 23 skipped, 0 failed**; mutants: the review's **27 of the 28 that still apply killed** (M30 survives, the review's own
«equivalent in practice»; M07 and M12 no longer apply, their successors P12, P13 and P01 are killed), the processing's
**12 of 13 killed** (P03, the limit taken from one side only, survives: both sides tend to the same limit and differ by
the limit's stated error, 1.7e-7; equivalent within it). Behaviour away from the singular points is bit-identical: the
independent RCWA comparison, `benchmarks.txt` and `s38_gratings.txt` reproduce every earlier number exactly.

## Findings

### S1 (should-fix) A metal relief in p light converges, slowly in N — **fixed** [error in earlier]

The statement is rewritten wherever it stood: `gratings.py` (the docstring's «Error» paragraph; `validity`, EN and
RU), `sources/gratings_2026-12-22.md` (§4.1's row and its paragraph, §5), the test's docstring, and the integrator's
texts (STATUS V59 (a·GR), LAYERS, README, the design's note; `final.md` of P-GR). It now reads: a metal profile in p
light converges slowly in N, the more slowly the more slices; Maystre & Popov's aluminium sinusoid with 40 slices is
off by 0.013 in ρ₋₁ and 0.06 in the reflected sum at 121 orders and by 4e-4 / 4e-3 at 1001; `estimate` flags it
(2.2e-2 at 121). The remedy named before (C method, adaptive spatial resolution) stays as «a faster remedy, not
built». The citation the review offered for the mechanism (Popov et al. 2002) was not obtained here and is not cited.

Verified (`benchmarks.txt` (3b), rerun here): ρ₋₁ / ∑ at N = 121, 401, 1001: 10 slices 0.41396 / 0.89849, 0.42653 /
0.93938, 0.42710 / 0.94153 (settled: the 10-step staircase's own error); 20 slices 0.41970 / 0.88437, 0.42903 /
0.94025, 0.43069 / 0.94551; 40 slices 0.41871 / 0.89019, 0.42808 / 0.93240, 0.43162 / 0.94774 (the review's
`out/al_sinusoid_p.txt` reproduced). New test `test_benchmark_aluminium_sinusoid_p_converges_slowly_in_n` (20 slices,
N = 121 and 401: ρ₋₁ rises by > 5e-3 to within 4e-3 of 0.4320, the sum by > 0.04 to within 1.5e-2 of 0.9518; 5 s).

### S2 (should-fix) Table 5.1's «TE» 0.7342789 is R₋₁ in s light — **fixed** [error in earlier]

Verified: the chapter's table (arXiv:1302.1032, p. 5.13) prints 0.7342789 and 0.8484781 under «Result given by [17]»
in the columns headed «R0» TE and TM; at 30° and d = λ the −1st order leaves along −k_x0 (Littrow). The engine gives
R₋₁ in s light 0.7343008, 0.7342836, 0.7342803, 0.7342794 at N = 241, 401, 601, 801 (`benchmarks.txt` (1), now
printing R0 / R₋₁ for s up to N = 801): 5e-7 from the published value. Recorded in the record's §3.2, §4.1 and §5
with the labelling caveat (the reading is a hypothesis until Granet 1999 is read), in the test module's docstring and
the integrator's STATUS text (b·GR, now [useful]). New test `test_benchmark_metal_lamellar_s_littrow` (N = 241:
|R₋₁ − 0.7342789| < 5e-5, measured 2.19e-5; the Littrow k_x checked to 1e-15).

### S3 (should-fix) The Rayleigh-anomaly refusal said «not defined» — **fixed by returning the limit** [error in earlier]

Chosen by physics: the efficiencies are continuous through a Rayleigh anomaly (a square-root cusp), so a refusal of a
well-defined state is wrong for a world that scans the wavelength (500 lines/mm at 400 or 500 nm at normal incidence
is exactly such a point). `solve` now returns the limit: the mean of the solutions at λ(1 ∓ 1e-12)
(`ANOMALY_STEP`), the grazing order's efficiency 0 (its flux along z vanishes), with `rayleigh` (the grazing orders,
(side, m)) and `anomaly_spread` (the largest difference between the two sides) in the result. The refusal and its
message are gone; the code `gratings.rayleigh_anomaly` (new in this step, never merged) is replaced by
`gratings.singular_system` (N5).

Verified (`out/singular_points.txt`): order −2 grazing in air (θ = 0.2 rad) and in the exit medium, s and p: rayleigh
[(R, −2)] / [(T, −2)], spread 5.6e-8 … 2.4e-7, energy defect A ≤ 8.5e-8; the neighbours 1e-12 / 1e-10 / 1e-8 / 1e-6
away differ from the limit by up to 1.7e-7 / 1.7e-6 / 1.7e-5 / 1.7e-4 (∝ √Δλ: the cusp, not an error of the limit);
the review's edge 9 now has its middle point (s: R0 0.0120658, T0 0.3151556, the cusp's peak: 0.3151528 and 0.3151533
at ∓1e-8, 0.3151261 and 0.3151324 at ∓1e-6, the distance falling as √Δλ); the old refusal's case (d = 2λ, normal) gives four grazing orders (±2 in air, ±3 in the glass) with spread
7.5e-8 (s) and 9.0e-8 (p). Test `test_a_rayleigh_anomaly_returns_the_continuous_limit` (incidence and exit, s and p;
the neighbours at 1e-10 within 5e-6, at 1e-8 within 5e-5; the old case's four orders); mutants P01, P02, P13 killed.

### S4 (should-fix) An order grazing exactly inside a layer raised numpy's «Singular matrix» — **fixed** [error in earlier]

Inside a layer (homogeneous or not) |β| is raised to `BETA_FLOOR` = 1e-5 (units of k0): a layer's transfer is an even
analytic function of β, so the result moves by about BETA_FLOOR² (k0 h)² (no cusp inside a layer, unlike the outer
media) plus a round-off of about 1e-16 / BETA_FLOOR. The floor was chosen by measurement (1e-4 … 1e-7 tried: 1e-4 also
floors the neighbours 1e-9 away; 1e-6 and 1e-7 gain nothing). The docstring's «regular inside the structure» is
replaced by this description. A singular interface solve that still occurs is caught and refused with the code
`gratings.singular_system` (N5), never numpy's uncoded error.

Verified (`out/singular_points.txt`): the review's case (order +1 grazing in a 0.4-thick film n = 1.3) and a
`lamellar(fill = 1)` layer over a block layer, s and p: the result lies on the line through its neighbours 1e-9 away
to 5.1e-12 … 1.1e-11 (the neighbours are 4.1e-10 … 1.9e-9 apart), A ≤ 1.8e-13. Test
`test_an_order_grazing_inside_a_layer_is_continuous`; mutant P04 (no floor) killed.

### S5 (should-fix) A window that leaves out propagating orders was silent — **fixed**

The default `orders=None` (was 20) holds every order that propagates in the incidence medium, the exit medium or a
layer's media (by the largest Re n) and `MARGIN` = 20 more on each side; an explicit window that leaves out an order
propagating in the incidence or the exit medium is refused (a translated `ValueError` naming the window and the orders
needed, like the existing «the window must contain order 0»), so `order()` is 0 outside the window only for orders
that do not propagate there. The docstring now says that the energy balance is no check of the truncation.

Verified: the review's 10 µm sinusoid: orders = 3, 8, 20 and (−30, 20) refused (−23…23 propagate in the glass);
orders = 30 accepted; the default window (−43, 43) within 7.9e-8 of N = 121 in |m| ≤ 3 (`out/edges_after.txt` 3) and
5.7e-6 of N = 161 over all propagating orders (`out/singular_points.txt`); LD 469 98 on N-BK7: (−319, 319), 599
propagating transmitted orders; a film of n = 2 between air and glass widens it to (−51, 51). Test
`test_the_window_holds_every_propagating_order`; mutants P05, P06, P07, P11 killed. The step's scripts and the
existing tests pass explicit windows that already held every propagating order: no number moved.

### S6 (should-fix) T of evanescent orders into an absorbing exit was untested — **fixed**

Test `test_a_lossless_grating_on_a_metal_loses_light_only_into_the_metal` (the review's case, lossless glass ridges on
`al_rakic`, s and p: no propagating transmitted order, |A| < 1e-11, ∑T > 0.05). Measured A −1.9e-16 (s), 6.3e-14 (p),
∑T 0.1259 / 0.1457. The review's mutant M23 is now killed by it.

### N1 (nit) `estimate=True` on fewer than five orders reported 0.0 — **fixed**

It now reports `truncation` nan and `truncation_window` None (docstring and test; mutant P08 killed). With the
default window this happens only for a deliberately small explicit window (`out/edges_after.txt` 4).

### N2 (nit) A negative real index was accepted — **fixed**

Every index (blocks, backgrounds, the exit) must be passive and finite: Re n ≥ 0, Im n ≥ 0, n ≠ 0, n² finite (a
negative Re n with Im n > 0 also gave Im n² < 0, a gain, which the review's wording did not cover); the incidence index
must also be finite. One message replaces the old «an index must have Im n ≥ 0 and n ≠ 0». Test: −1.5, −0.1 + 3i, nan
and 1e200 refused as the exit and as a block; mutant P09 killed.

### N3 (nit) Numbers in docstrings and the record — **fixed**

Laurent's 21 orders 0.4465 (test docstring); the rods 0.20692 at 61 orders, 0.20693 / 0.81834 at 121 (test
docstring); the lamellar dielectric grating 2.1e-5 (s) / 3.6e-5 (p) at 41 orders and 2.6e-6 / 7.2e-6 at 81
(`gratings.py` docstring; `validity` «2e-5 in s and 4e-5 in p light»); the FDTD's fall per halving 2.5–4.7 from 40 to
160 cells, irregular 2.6–9.5 from 160 to 320 where the differences (4e-5–2.6e-4) are of the size of the FDTD's own
energy defect (|∑ − 1| up to 2.3e-4 at 320 cells; up to 6e-4 overall), so the finest column is near the comparison's
floor (record §4.5, the test module's docstring, the integrator's design note) [error in earlier: «3–4.5»]. Every
number read off `benchmarks.txt` and `fdtd_rcwa.txt`.

### N4 (nit) `s38_gratings.py` listed only the orders that propagate in air — **fixed**; the world's choice open

The script lists orders 0–3 where they propagate in the glass, with their angles there, marks those trapped behind a
parallel back face (|mλ/d| ≥ 1) and prints each row's ∑T. Rerun: every earlier number unchanged; added at 632.8 nm
and 600 lines/mm T₃ 0.0094 (s) / 0.0009 (p) for the sinusoid (the review's numbers), 0.0183 / 0.0300 for the lamellar
phase grating, 0.0127 / 0.0262 for the amplitude grating, at 48.7° in the glass. Record §4.6 says so. Which orders W38
shows (in the glass or after a plate's back face) is the world's decision: an open item in the integrator's STATUS
text (d·GR) [neutral].

### N5 (nit) The second refusal asserted a Rayleigh anomaly — **fixed**

Non-finite amplitudes and a singular interface solve (now caught) are refused as `gratings.singular_system`, whose
description and message do not assert a cause («the method's linear system is singular or its amplitudes are not
finite at λ = … and θ = …; change the wavelength or the angle slightly»). Test with a forced singular solve; mutant P10
killed.

### N6 (nit) Dead condition in `Layer` — **fixed** (removed).

### N7 (nit) The FDTD comparison's grating is mirror-symmetric — **fixed**

Test `test_the_blaze_sends_light_to_the_side_of_the_scalar_sawtooth`: a glass sawtooth of a 2π step at d = 20.13 λ
sends 0.9193 of the light into order +1 (−1: 0.0009), as the scalar sinc²(m − 1); an aluminium sawtooth at d = 4.026 λ
reflects 0.8573 into −1 (+1: 0.0053), as the reflected phase −2k₀h(u) requires (the review's indep E and edge 7
reproduced). The review's M07 successors (P12, P13) are killed.

## Suite

Whole `lfphys/tests` once, after every change, in the small class (`lf-ab4-pgr-suite`, 2 CPUs, 4 GB, cpuset 4-5):
**4044 passed, 23 skipped, 0 failed in 2702 s (45 min)** (E-GR's run: 4032 passed; +12 the new cases of
`test_gratings.py`); 4 warnings, all in pre-existing tests (`test_circuit_devices` ×3, `test_kerr_newman` ×1), as in
E-GR's run (`response_checks/out/tests_suite.txt`).

## Files changed by this processing (paths from the repository root)

* `lfphys/lfphys/core/optics/gratings.py` — the Rayleigh limit (`_limit`, `ANOMALY_STEP`), the floor of β inside
  layers (`BETA_FLOOR`, `_floor`), the default window and the window refusal (`MARGIN`, `_span`), the passive-index
  check (`_check_index`), the estimate's nan, the coded singular refusal; docstring and `validity`.
* `lfphys/tests/test_gratings.py` — 7 new tests (12 cases), 3 changed (refusals, estimate, docstrings).
* `lfphys/lfphys/codes.py`, `lfphys/tests/test_codes.py` (`FROZEN`) — `gratings.rayleigh_anomaly` replaced by
  `gratings.singular_system`.
* `lfphys/lfphys/locales/ru.json` — 3 msgids removed, 4 added (the message of the indices, the window, the singular
  system; the new `validity`).
* `lfphys/sources/gratings_2026-12-22.md` (§1, §3.2, §4.1, §4.5, §4.6, new §4.7, §5),
  `lfphys/sources/gratings_2026-12-22/benchmarks.py`, `benchmarks.txt`, `s38_gratings.py`, `s38_gratings.txt`.
* This folder: `RESPONSE.md`, `response_checks/`; `../README.md`'s registry row.
