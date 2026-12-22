# Review R-GR (AB4-b): the engine step E-GR — `core.optics.gratings` (RCWA) and `theories.approx.thin_gratings`

**Status: awaiting processing.** Internal review (a subagent that wrote none of the reviewed code), begun and delivered
2026-12-22. Rules: `../README.md` («Rules for reviewers»). Not processed, not archived by the reviewer; no
`RESPONSE.md`.

## Scope (only what is new, owner 2026-11-28)

New or changed against commit 5005638 (a pristine `git archive 5005638`, compared with `diff -rq` and `diff` per file):
`lfphys/lfphys/core/optics/gratings.py`, `lfphys/lfphys/theories/approx/thin_gratings.py`,
`lfphys/tests/test_gratings.py`, `lfphys/sources/gratings_2026-12-22.md` and `lfphys/sources/gratings_2026-12-22/`
(`benchmarks`, `fdtd_rcwa`, `s38_gratings` `.py`/`.txt`), the code `gratings.rayleigh_anomaly` in
`lfphys/lfphys/codes.py` and `FROZEN` of `lfphys/tests/test_codes.py`, the 32 new msgids of
`lfphys/lfphys/locales/ru.json`. Against the AB4 design (`lfphys/sources/explore_AB4_2026-12-19_design.md` §3.1
«Gratings», §3.4), `AGENTS.md` §1, §3, `lfphys/LAYERS.md`, `reviews/README.md`. The builder's notes (`final.md` of
E-GR, outside the repository) were read only after the checks below had formed this review's view; its texts for the
shared documents (STATUS, LAYERS, README, PLAN, the design's note) are not in the snapshot and are reviewed only where
they repeat a claim found wrong here (S1, S2). sha256 of every reviewed file: `reviewed_files.sha256`.

## Environment

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), `--cpus 2`, `--cpuset-cpus` within 4-7, `--memory 4g`, containers
`lf-ab4-rgr-*`, the snapshot mounted read-only at `/lf` (only this folder writable); mutants on a copy of the snapshot
without `reviews/` (`scripts/mutants.py` refuses a root that holds `reviews/`). Every run was in the small class (gates
checked: MemAvailable ≥ 22 GB, load < 6, io full avg60 < 2). Sources downloaded for this review (generic client name,
no e-mail or personal identifier; kept outside the repository): arXiv:1406.0313 (Maystre & Popov, ch. 4, 2nd ed.
2014) and arXiv:1302.1032 (Demésy et al., ch. 5, 1st ed. 2012), read as text (`pdftotext -layout`).

Scripts (each with SPDX lines and `--help`) and their outputs:

| script | output | what |
|---|---|---|
| `scripts/indep_rcwa.py` | `out/indep_rcwa.txt` | an independent RCWA written for this review (own Fourier coefficients, own slicing, the enhanced-transmittance-matrix recursion bottom-up instead of the engine's top-down S-matrix) against the engine |
| `scripts/al_sinusoid_p.py` | `out/al_sinusoid_p.txt` | Table 4.4's aluminium sinusoid in p light: slices 10–80 × N 201–1001 |
| `scripts/granet_orders.py` | `out/granet_orders.txt` | Table 5.1's lamellar metal: every reflected order, s and p, ±30°, N up to 801 |
| `scripts/edges.py` | `out/edges.txt` | eleven edge cases the tests do not run |
| `scripts/mutants.py` | `out/mutants.txt` | 30 mutants against `tests/test_gratings.py` |
| the builder's three scripts, rerun | `out/fdtd_rcwa_rerun.txt`, `out/benchmarks_rerun.txt`, `out/s38_gratings_rerun.txt` | reproduction of the committed outputs |

## Summary

0 error, 6 should-fix, 7 nit. The implementation is correct as far as every check here reaches: the engine equals an
independently written RCWA with a different layer recursion to **3.4e-15** in r, t, R, T on random lossy multilayer
gratings (both polarisations, oblique incidence, asymmetric windows, absorbing exit media), so the eigenproblems, the
inverse rule, the S-matrix bookkeeping, the order indexing and the efficiency normalisation (oblique incidence, unequal
and absorbing media, p light's 1/ε) are confirmed. The findings are about two published-benchmark statements that are
wrong in the documentation (S1, S2), two singular cases (S3, S4), a silent truncation trap of the API (S5) and one
untested branch (S6).

## What was confirmed (with numbers)

* [useful] **Independent RCWA = engine.** `out/indep_rcwa.txt` D: six random lossy structures (1–3 layers, blocks with
  Im n up to 4, absorbing exit, θ from −1.14 to +0.95 rad, windows like (−11, 4)), s and p: max |difference| over r,
  t, R, T **3.4e-15**. Granet's grating (A): identical to 2e-12 at N = 41–241 in both polarisations; the Al sinusoid
  in p light (B): identical at N = 81, 121, 201, 301 for 20–160 slices; the elliptic rods (C): 0.20693 (s, 640
  slices) / 0.81815 (p, N = 81), energy to 8e-14.
* [useful] **Quotations and numbers of the sources** (sources §3, the module's `basis`, the tests' docstrings): every
  quoted phrase and number of Tables 4.4 (p. 4.31), 4.6 (p. 4.33) and 5.1 (p. 5.13), ε = −44.9757 + 2.9524i (n = 0.22 +
  6.71i), the time convention «exp ( −iωt )», «In TE polarization, it stays for the y-component E y …», «for P = 100
  and M = 90, it reaches 0.0004», and Demésy et al.'s definitions (§5.2.1: «electric field (TM case) (resp. magnetic
  field (TE case)) is linearly polarized along the z–axis», the grooves along z) are in the downloaded texts as
  quoted. The «TE» label issue is real, and it resolves numerically: S2.
* [useful] **The FDTD agreement**: `fdtd_rcwa.py` rerun → `out/fdtd_rcwa_rerun.txt` equals the committed
  `fdtd_rcwa.txt` in every number (only the timings differ); `benchmarks.py` and `s38_gratings.py` reruns are
  identical to their committed outputs (`s38_gratings.py` is newer than its `.txt`; the rerun shows the edit did not
  change the output).
* [useful] **Energy and reciprocity**: the tests' lossless cases plus, here, reciprocity **with absorption** (a lossy
  blazed profile on a lossy film, s and p, six reflection/transmission pairs): 5.2e-16 (`out/edges.txt` 8); a lossless
  grating on an aluminium substrate: 1 − ΣR − ΣT = 6e-14 although 0.13–0.15 of the light enters the metal in
  evanescent orders only (edges 11), i.e. T of evanescent orders into an absorbing exit is right.
* [useful] **Orientation conventions**: a glass sawtooth (apex 1, a 2π step) at d = 20.13 λ sends 0.919 of the light
  into m = +1 (−1: 0.0009), as `thin_gratings.sawtooth_phase` (sinc²(m − 1)) says; the aluminium sawtooth reflects
  into −1 (0.857), as the sign of the reflected phase −2k₀h(u) requires (indep E, edges 7).
* [useful] **The scalar module**: the four closed forms re-derived here (|1 − q + q e^{iφ}|², 4q² sin²(φ/2) sinc²(mq),
  J_m(φ)², sinc²(m − φ/2π)) agree with `thin_gratings.py:57-85`.
* [useful] **Tests**: `test_gratings.py` + `test_codes.py` 47 passed (33 s); `test_i18n_engine`, `test_layers`,
  `test_boundary`, `test_licences` 491 passed. **Mutants: 28 of 30 killed** (`out/mutants.txt`): every change to the
  factorisation, the eigenproblem, the S-matrix, the normalisations, the window's index, the slicings, the refusals and
  the four closed forms is caught. Survivors: M23 (T of evanescent orders into an absorbing exit dropped: S6) and M30
  (the exit grazing threshold scaled by |n| instead of |n|²: equivalent in practice).
* [useful] Texts: SPDX lines in all new files; the three source scripts answer `--help` without running; no private
  path; the RU msgids are complete (the i18n test) and read well. Layer placement as `LAYERS.md` asks (the scalar
  approximation in `theories.approx` with `conflicts` naming the core).

## Findings

### S1 (should-fix) — the [weakens] «a metal relief sliced into layers does not converge in p light» is the truncation in N, not the staircase

**Where.** `gratings.py:58-61` (docstring), `gratings.py:89-91` (`validity`; the same in `ru.json:1294`),
`sources/gratings_2026-12-22.md:77-81` (§4.1 last row and its paragraph) and `:153-154` (§5), `test_gratings.py:203-204`
(docstring), and the builder's texts for STATUS V59 (a·GR), LAYERS, README and the design's note (`final.md` §7).

**Evidence.** The builder refined the slices (40–320) but held N at 81 and 121. At fixed slices the engine's values
rise steadily with N toward Maystre & Popov's (`out/al_sinusoid_p.txt`; ρ−1 / Σρ, published 0.4320 / 0.9518):

| slices | N = 121 (builder) | 201 | 401 | 601 | 801 | 1001 |
|---|---|---|---|---|---|---|
| 10 | — | 0.4238 / 0.9297 | 0.4265 / 0.9394 | 0.4269 / 0.9407 | 0.4271 / 0.9413 | 0.4271 / 0.9415 |
| 20 | 0.4197 / 0.8844 | 0.4235 / 0.9155 | 0.4290 / 0.9403 | 0.4304 / 0.9444 | 0.4306 / 0.9451 | 0.4307 / 0.9455 |
| 40 | 0.4187 / 0.8902 | 0.4266 / 0.9200 | 0.4281 / 0.9324 | 0.4300 / 0.9428 | 0.4312 / 0.9462 | 0.4316 / 0.9477 |
| 80 | 0.4161 / 0.8903 | 0.4237 / 0.9135 | 0.4288 / 0.9341 | 0.4295 / 0.9392 | 0.4303 / 0.9424 | 0.4309 / 0.9453 |

With 10 slices the values settle (0.4271 / 0.9415: that is the 10-step staircase's own error, −0.005 / −0.010); with
more slices they keep rising at N = 1001 (40 slices: 0.4316 / 0.9477, 4e-4 and 4e-3 from the published values). At the
builder's N = 121 the truncation error (0.013 in ρ−1, 0.06 in the sum) dominates. The independent solver gives the
same staircase numbers to 1e-12 at N ≤ 301 (indep B), so this is not a bug, and the engine's own `estimate=True` flags
it at N = 121 (2.2e-2: edges 10). Conclusion: the staircase converges (Popov et al. 2002's slow TM convergence of
metallic staircases: more slices need more orders), but a metal relief in p light needs N of several hundred to a
thousand (seconds to minutes per point) to reach 1e-3 in an order and ~5e-3 in the sum. «Not converging», «0.06–0.09
in the reflected sum» and «not for metal reliefs in p light» are wrong; the suggested remedy (C method, adaptive
spatial resolution) is not the only one.

**Fix.** Rewrite the statement (EN and RU, docstring, `validity`, record §4.1/§5, the test's docstring, the integrator's
STATUS/LAYERS/README/design texts) as «converges slowly in N for a metal relief in p light: N ≈ 1000 for 4e-4 in an
order, 4e-3 in the sum on Table 4.4's aluminium sinusoid with 40 slices; at N = 121 off by 0.013 / 0.06», tagged
[error in earlier] where the old claim was recorded; optionally add the 10/20-slice row (N = 601) as a slow test or a
record entry.

### S2 (should-fix) — Table 5.1's «TE» 0.7342789 is reproduced: it is R₋₁ in s light (Littrow), not «not reproduced by either polarisation»

**Where.** `sources/gratings_2026-12-22.md:58-64` (§3.2), `:74` (§4.1 row «same, s»), `:152` (§5); the module's
`basis` keeps the benchmark; `test_gratings.py:18-20`; the builder's STATUS text (b·GR).

**Evidence.** At 30°, d = λ the mounting is Littrow's (k_x of order −1 = −k_x of order 0); two orders are reflected.
`out/granet_orders.txt`: s light (E along the grooves) **R₋₁ = 0.7343008, 0.7342836, 0.7342803, 0.7342794 at N = 241,
401, 601, 801** against the published 0.7342789 (5e-7 at N = 801, converging monotonically), R₀ = 0.13171; p light
R₀ = 0.848389 at N = 801 (1/N extrapolation 0.84851) against 0.8484781, R₋₁ = 0.1015. So the column headed TE holds
the s-polarised −1st (retro-reflected) order, and the column headed TM the p-polarised specular order: the chapter's
labels follow the usual convention (TE = E along the grooves), contrary to its §5.2.1 definitions, and its «R0» heading
does not fit the TE column. Which of Granet's printed quantities the FEM chapter copied cannot be checked (Granet 1999
not obtained): a hypothesis, but a 7-digit coincidence with a quantity the engine computes is strong.

**Fix.** Record the match (s, R₋₁, 5e-7 at 801 orders) with the labelling caveat in §3.2/§4.1/§5 and the integrator's
STATUS text; it gives the s polarisation a metal lamellar benchmark it lacks today — add e.g.
`abs(G.order(G.solve(lay, 1, 1, 1, n, 30*DEG, "s", 120), -1, "R") - 0.7342789) < 5e-5` (N = 241: 2.2e-5).

### S3 (should-fix) — the Rayleigh-anomaly refusal says the efficiencies are «not defined»; they are continuous there

**Where.** `gratings.py:91-93` (`validity`), `:108-109`, `:373-376` (the message), `codes.py:76-77` (the code's
description), `ru.json` (the message and the validity), `sources …md` §1.

**Evidence.** `out/edges.txt` 9: order −2 grazing in air (λ = d(1 + sin θ)/2), λ moved by ±1e-8, ±1e-6, ±1e-4: R₀ and
T₀ continuous (s: 0.0120659 / 0.0120660, T₀ 0.3151528 / 0.3151533 at ∓1e-8; p alike), the grazing order's efficiency
→ 0 as √Δλ (2.0e-6 at −1e-8, 0 above). Edges 2: 1e-9 from grazing in the exit medium the run is finite and conserves
energy to 1e-15. The efficiencies have finite limits at a Rayleigh anomaly (a square-root cusp, Wood's anomaly); only
the method's outer-medium basis degenerates (β = 0).

**Fix.** Keep the frozen code name, but word its description and the message as a limitation of the method («the
method's plane-wave basis degenerates when an order grazes exactly; the efficiencies are continuous there — move the
wavelength or angle by 1e-9»), or return the limit (e.g. solve at λ(1 ± 1e-9) and average, the grazing order 0).

### S4 (should-fix) — an order grazing exactly inside a homogeneous layer raises numpy's «Singular matrix»; the docstring says it is regular

**Where.** `gratings.py:36-38` («a grazing order, beta = 0, is then regular inside the structure»), `_modes` homogeneous
branch `:281-285`, the interface solve `:388-391`.

**Evidence.** `out/edges.txt` 1: a lamellar grating over a 0.4-thick film n = 1.3 on n = 2, λ = n_f d so that order +1
grazes inside the film: s and p both raise `LinAlgError: Singular matrix` (a `ValueError` subclass: uncoded,
untranslated), while λ(1 ± 1e-7) give T₀ 0.95390554 / 0.95390555, i.e. the physics is regular. With β = 0 the forward and
backward modes coincide (V's column vanishes) and the linear-in-z solution is missing. Layers from `relief` (flat tops
or bottoms) and `lamellar(fill=1)` are homogeneous, so this can occur inside a structure.

**Fix.** In a homogeneous interior layer with |β| below a threshold, replace β by a tiny complex value (the result is
continuous: the two neighbours above agree to 1e-8) or build that order's transfer exactly (the field a + b z);
otherwise refuse with a code; correct the docstring.

### S5 (should-fix) — a window that leaves out propagating orders is silent: energy still balances and `order()` returns 0

**Where.** `gratings.py:303` (`orders=20` default), `:410-416`, `:424-427` (`order` returns 0.0 outside the window),
docstring `:46-47` (ΣR + ΣT = 1 «at any truncation»).

**Evidence.** `out/edges.txt` 3: a sinusoidal glass relief, d = 10 µm, λ = 632.8 nm (47 transmitted orders
propagate): with `orders=3` (40 propagating orders outside), ΣR + ΣT − 1 = 2e-16, the low orders are off by 7.8e-3 and
`order(r, 5)` = 0 for a propagating order. The energy balance cannot reveal truncation (it holds exactly for the
truncated system); only `estimate=True` does (1.9e-2). The default 20 is far too small for S38's LD 469 98 (±299
propagating orders in glass); the S38 script sizes the window itself, but nothing stops a caller.

**Fix.** Flag it in the result (`all_propagating: bool`, or the list of propagating orders outside the window) and
make `order()` raise (or return nan) for an order outside the window that propagates; or size the default window from
the propagating orders (e.g. M = ⌈(n_max d/λ)⌉ + 10); state in the docstring that the energy balance is not a
truncation check.

### S6 (should-fix) — T of evanescent orders into an absorbing exit is untested (mutant M23 survives)

**Where.** `gratings.py:413` (`Tt = np.where(b_out.real > 0, Tt, 0.0)`), `test_gratings.py` (no lossless grating on an
absorbing substrate).

**Evidence.** Mutant M23 (`np.where(prop_t, …)`: drop the flux of the orders that do not propagate) passes all 29
tests. It matters for every metal substrate (Table 4.4's aluminium, Table 5.1's gold-like metal: all transmitted
orders are evanescent, so T is the substrate's absorption): edges 11 shows 0.13–0.15 of the light there, with
1 − ΣR − ΣT = 6e-14 for lossless ridges on aluminium in the correct code.

**Fix.** Add that case as a test: a lossless grating on `al_rakic`, s and p, `abs(r["A"]) < 1e-11` and `r["sum_T"] >
0.05`.

### N1 (nit) — `estimate=True` on fewer than five orders reports a truncation of 0.0

`gratings.py:341-344`: `span < 4` keeps the window, so `truncation` = 0.0 with `truncation_window` = the window
(`out/edges.txt` 4, `orders=1`). Report nan or refuse the estimate there.

### N2 (nit) — a negative real index is accepted

`gratings.py:137-139` and `:331-333` accept n = −1.5 (Im n = 0) for a block and for the exit: the fields use n² (as
+1.5) while `prop_t`/`angle_t` use Re n and report no propagating order (edges 5). Require Re n > 0 where Im n = 0.

### N3 (nit) — numbers in docstrings and the record that do not match the outputs

* `test_gratings.py:213`: Laurent «0.4460» at 21 orders; `benchmarks.txt`: 0.446512 (the record says 0.4465).
* `test_gratings.py:193-194`: «s 0.20693 (640 slices, 61 orders), p 0.81834» — 0.20692 at 61 orders, 0.20693 and
  0.81834 at 121.
* `gratings.py:55` and `:87` (`validity`): «a lamellar dielectric grating to 2e-5 at 41 orders» / «3e-6 at 81» hold
  for s; p is 3.6e-5 and 7.2e-6 (`benchmarks.txt` (4)).
* `sources …md:121` and `final.md`: the FDTD difference «falls by 3–4.5 per halving»; measured 2.5–4.5 (s, f = 1.9:
  3.6e-4 → 1.4e-4; s, f = 1.6, 40 → 80 cells: 2.6); the test's own docstring says 2.5–4.0. At 320 cells the
  differences (4e-5–2.6e-4) are of the size of the FDTD's own energy defect (|Σ − 1| up to 5e-4), so the finest column
  is near the comparison's floor; say so.

### N4 (nit) — `s38_gratings.py` lists only the orders that propagate in air, though T is into the glass

`s38_gratings.py:63`: `ms` keeps |mλ/d| < 1, while the transmitted orders are those in N-BK7: at 600 lines/mm order ±3
propagates in the glass (T₃ = 0.0094 s, 0.0009 p for the sinusoid; computed here) and is not shown, so the printed
orders of a row do not add up to ΣT. For W38: decide whether the world shows the orders in the glass or after the back
face (where ±3 are trapped), and say which.

### N5 (nit) — the second refusal for non-finite amplitudes is labelled a Rayleigh anomaly

`gratings.py:398-401`: amplitudes that are not finite after the recursion are refused as `gratings.rayleigh_anomaly`,
whatever the cause (an overflow, a singular layer). Its message and code should not assert the cause; a singular
interface solve escapes as a raw `LinAlgError` anyway (S4).

### N6 (nit) — dead condition in `Layer`

`gratings.py:128`: `if e - a > 0` is always true after the check on line 126.

### N7 (nit) — the FDTD comparison uses a mirror-symmetric grating

`fdtd_rcwa.py` and `test_gratings.py:257-319`: the ridge is centred, so a common flip of the angle's and the orders'
signs between the two methods would pass. The orientation is right (confirmed here by the sawtooth's scalar limit and
the metal blaze: indep E, edges 7); a test of the sawtooth's scalar limit (the brightest order +1 at d ≫ λ) would pin
it in the suite.

## Not findings (checked, nothing to report)

The derivation of the p eigenproblem (D_x continuous → inverse rule, E_z continuous → Laurent; U'' = −A⁻¹(1 − Kx E⁻¹ Kx)U,
E_x = −iAU′) and the s one; the forward branch `_forward`; the S-matrix recursion (re-derived: `p = p1 + P2 b`, `b = q1
+ Q2 b`, the updates of `rdu`, `Tdd`, `tuu`, `Rud` are right, and only decaying exponentials appear); the efficiency
normalisations for oblique incidence and unequal or absorbing media (p: |t_H|² Re(β/ε_out)/(β₀/ε_in), `t` reported as
the E ratio); the Toeplitz index (ε_{m−n}); `Layer.coefficients`; the exact slicings of the sinusoid, the triangle and
`relief`; Laurent's rule as the comparison; the reciprocity test's mirrored windows; the design's requirements of §3.1
(energy, reciprocity, scalar limit, a published benchmark — Moharam et al. 1995 replaced, stated —, the FDTD with Bloch
sides); RU translations of all 32 msgids.
