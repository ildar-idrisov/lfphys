# Internal review EX3 — lines and fields (the lines part of R-E2, and R-R)

**Status: awaiting processing.** Reviewer: an internal subagent that wrote none of the reviewed code. Delivered
2026-12-06. Not to be processed or archived by its author (`reviews/README.md`).

## Scope

Only what is new in commit `7eaa6d6` against `9f60408`, the lines-and-fields part of EX3. The working tree was
identical to `7eaa6d6` for every file below.

- `lfphys/lfphys/theories/approx/tline.py`, `lfphys/lfphys/theories/approx/thin_wires.py`,
  `lfphys/lfphys/core/em/fdtd_lumped.py`, the thin-wire and lumped hooks in `lfphys/lfphys/core/em/fdtd.py` and the
  current/voltage monitors in `fdtd_monitors.py`, and their tests `lfphys/tests/test_tline.py`, `test_thin_wires.py`,
  `test_fdtd_lumped.py`;
- `visualizations/r14_long_circuit/` (viz.py, engine/bench.py, web/view.js, locales/ru.json, README.md,
  README.ru.md, tests).

Context read: `AGENTS.md` §1 and §3; `reviews/README.md`; the electricity design's §2.5, §5 and §11 («Notes after
the implementation»); `STATUS.md` V55 (a) and (e). Nothing outside the diff was re-reviewed: not the circuit solver
`circuits.py`, not `circuit_devices`, not the older FDTD core or its flux monitor. Finding W1 meets the flux monitor
only through r14's use of it.

## Environment and what was run

- **Image and limits.** Docker image `lfphys-viz` (5 weeks old), `--memory 8g --cpus 4`, `LFPHYS_NO_GPU=1`.
- **Repository.** Mounted at `/lf`; written only in this folder. `git status` is clean apart from the review folders.
- **Runner.** `run.sh <n> <script>`, containers `lf-ex3-rvl-<n>`.
- **AVX-512.** This host's CPU has none; CI's runner has. So robustness to another libm, BLAS or SIMD path was tested
  by perturbing the computed samples or matrices at the 1e-15 level (c03, c10, c16).
- **Files.** Every script is in this folder and its output is in `out/`.

| script | what | wall time | result |
|---|---|---|---|
| `c02_line_history_tolerance.py` | the lossless light-second loop driven by r14's rise table: the circuit solver against the exact round-trip recursion, across the returning ramps | 1 min | E1 |
| `c03_thin_wire_bench.py` | infinite thin wires: causality before (D−2a)/c; de Hoog M = 20, 26, 32; ulp perturbation; gap width and rise; ζ quadrature at 4, 8, 16 per decade | 2 min | [useful] |
| `c04_mom_lowfreq_and_singular.py` | the finite loop at real s = 1e-3 … 1e-9 against the line theory and the DC limit, with cond(Z) and three meshes; `parallel_static` against mpmath | 5 min | E3; [useful] for the singular part |
| `c05_fdtd_thin_wire.py` | 20 000-step closed-box runs with thin wires (m = 0.23, 0.41, 2.09; S = 0.5, 0.57; with and without a resistor); the Lanczos estimate; Z0 at r14's own dx | 2 min | [useful] |
| `c06_history_copper.py`, `c06b_late.py` | r14's main preset run by the world's own `bench.History.compute()`: the lamp's energy integral, the first samples, the README table, the late agreement | 25 min | W6; [useful] for the table |
| `c07_filament_vs_characteristics.py` | the lossless loop with the filament against `test_tline.py`'s method-of-characteristics reference, at reltol 1e-7, 1e-8 and 1e-9, with an ideal step and with r14's rise table | 2.5 min | [useful] |
| `c08_field_poynting_box.py`, `c12_field_poynting_balance.py`, `c13_flux_near_thin_wire.py`, `c14_tem_power_outside_window.py` | r14's field run with flux boxes round the lamp: Poynting's theorem integrated in time; the flux monitor against V·I on a matched line; the TEM power that falls outside the window | 8 min | W1, W2 |
| `c09_mom_mesh_time_domain.py` | the finite loop in time with n_per_length 8, 16, 32, from 3 s to 10⁴ s (the 64 run was stopped by name after 37 min, not completed) | 37 min | E4 |
| `c10_test_margins.py` | the margins of `test_tline.py`'s tightest assertions; Talbot's sensitivity to 1e-15 perturbations | 10 s | [useful] |
| `c11_z0_radii.py` | the two-wire Z0 error for the radii the tests quote | 15 s | E5 |
| `c15_run_tests.sh` | the diff's own test files on this host, with durations | 5.5 min | 73 + 5 passed, 3 skipped |
| `c16_mom_rounding.py` | the finite loop's Z(s) perturbed at 1e-15: change in the lamp's current; cond(Z) | 1 min | E3, E4 |
| `lit_check.md` | the literature check (sources fetched with a generic client and no identifier; quotations grepped) | — | L1–L6 |

**Not run:**
- the opt-in slow r14 tests (`LFVIZ_R14_SLOW=1`); c06 runs the copper history instead, and c08 and c12 run the field run;
- the atlas build and `tests/r14_screens.mjs` (no browser here);
- the lossless-wire history to 10⁴ s (c07 covers its accuracy to 50 s);
- the «Gap and wire» points;
- any GPU run.

The UI and i18n were reviewed by reading `view.js`, `viz.py` and `ru.json` only.

## Findings

Severity: **error** (a shown or stated result is wrong), **should-fix**, **nit**. Prefixes: E for the engine, W for the
world r14, L for the literature (details in `lit_check.md`), T for the tests.

### E1 (should-fix) — tline: on a long line the time tolerance of 1e-9 τ drops and snaps the source's corners

**Locations:**
- `lfphys/lfphys/theories/approx/tline.py:791-792` (`_tol` = 1e-9 τ);
- `:849-852` (`_record`: no break is queued within `_tol` of one already queued);
- `:724-727` (`_History.at` returns the first or last sample within ±tol instead of interpolating).

**Evidence** (`c02`, `out/c02_line_history_tolerance.txt`):
- For the light-second line, τ = 0.5 s, so the tolerance is 0.5 ns. r14's source (`bench.rise_waveform`) rises over
  1.67 ns as 32 linear pieces of 52 ps, which is ten pieces per tolerance.
- The lossless loop with a fixed load, driven by that table, at r14's reltol 1e-8 (also at 1e-6). Against the exact
  recursion J(t)(Z₀ + R/2) = (V(t) + V(t−T))/2 + (Z₀ − R/2) J(t−T), T = 2τ:
  - exact to 1e-14 at every sampled time outside the 1.67 ns after each round trip;
  - inside those windows the current is a coarse staircase that runs ahead of the true ramp, wrong by up to
    **1.96 × V/(2Z₀ + R)**. Example: 93.47 mA against 79.31 mA at 6 s + 0.1 ns.
- This contradicts the module docstring's «exact for any waveform» (`tline.py:37-40`).
- **Impact on r14: none on what is shown.**
  - The history's samples at n·1 s fall just before the corners (the line's 2τ is 1 + 6e-13 s), and between corners
    the solution is exact.
  - The filament's temperature is unaffected: within 0.012 K of the reference at 50 s (c07).
  - It does affect any long line driven by features shorter than 1e-9 τ.

**Fix:**
- Tie the tolerance to the time's floating resolution (some tens of ulp(t)), not to τ.
- Keep every corner. Deduplicate breaks only at ulp level.
- In `_History.at`, interpolate between the samples on either side of a non-corner time instead of returning the
  first or last sample within the window.
- Add c02 as a test.

### E2 (nit) — tline: `mu_r` is ignored where the signature accepts it

**Location:** `tline.py:379, 383` and `:389-408`.
- `Line.two_wire(..., mu_r)` passes `mu_r` to the wires' internal impedance but not to `two_wire_lc`, so the external
  L′ ignores it.
- `Line.coax(..., mu_r)` uses `mu_r` nowhere.
- Neither docstring says which permeability `mu_r` is.

**Fix:** name the two permeabilities (the medium's and the metal's) and use them, or refuse values other than 1.

### E3 (should-fix) — thin_wires: the moments' system has the EFIE's low-frequency breakdown, and the docstring blames the mesh

**Locations:**
- `lfphys/lfphys/theories/approx/thin_wires.py:700` (Z = sµ₀A + P/(sε₀) + Z_int G);
- `:856-864` (the `LongCircuit` docstring: «[error in earlier] That late loss was put on the inversion at small |s|;
  it is the mesh's»).

**Evidence:**
- **cond(Z) grows as 1/s²** (`c04`, `c16`): 4e10 at s = 0.1, 8.9e11 at 1e-3, 8.3e12 at 1e-4, 1.9e17 at 1e-9.
- **The error below |s| = 1e-5 is rounding, not mesh.** The finite loop's s·I(s) against the line theory's (the
  physical difference falls as s):

  | s | difference from the line theory |
  |---|---|
  | 1e-3 | −1.2e-1 |
  | 1e-4 | −1.6e-2 |
  | 1e-5 | −1.6e-3 |
  | 1e-6 | **+9.7e-4** (sign changed) |
  | 1e-7 | −5.8e-3 |
  | 1e-8 | +2.5e-2 |
  | 1e-9 | −0.62 |

  These numbers are identical for n_per_length 8, 16 and 32, because at these |s| the cap is L/4 and the mesh is the
  same 762 nodes.
- **Measured sensitivity** (`c16`): a random 1e-15 relative perturbation of Z changes the lamp's current by
  - 1.3e-6 at s = 0.1, 1.25e-5 at s = 1e-3;
  - 1.5e-4 at s = 1e-4, 6e-4 at s = 1e-5.
- So the «late loss» at 10⁵–10⁶ s that the docstring now assigns to the mesh is the rounding of the 1/(sε₀) term. A
  constant loop current lies in that term's null space, so it is fixed only by the terms that the scalar part's
  rounding swamps. **The [error in earlier] correction is itself wrong.**
- **r14 stops at 10⁴ s** (|s| ≥ ~6e-4 on its windows), where this noise is about 1e-5. It is then host-dependent: a
  different BLAS or LAPACK (CI's AVX-512 runner) gives other digits at that level. See E4.

**Fix:**
- A loop–star (loop–tree) split of the rooftop basis, or at least scaling the charge rows by s.
- Until then, refuse windows below a measured |s| (about 1e-4 for 1 mm copper).
- Correct the docstring. Put the measured rounding floor into the «Measured» paragraph.

### E4 (should-fix) — thin_wires/r14: the late-time precision stated for the finite loop is below its rounding floor

**Locations:**
- `thin_wires.py:856-864` («the loop's mesh converged to 1e-5 (n_per_length 8 → 16)», «2.3e-6 … with 16»);
- `visualizations/r14_long_circuit/engine/bench.py:51-53`;
- `README.md:127`, `README.ru.md:126` («2.9·10⁻⁵ for 1 mm»);
- `viz.py:476` (the «late» note's 2.3·10⁻⁶).

**Evidence** (`c06b`, `c09`, `c16`):
- The world's own run on this host gives the thin wires against the line theory at rest as:

  | t (s) | difference |
  |---|---|
  | 1334 | 8.1e-6 |
  | 1778 | −2.0e-6 |
  | 4217 | 2.6e-5 |
  | 5623 | 3.2e-6 |
  | 7499 | 1.8e-5 |
  | 10⁴ | **5.8e-5** |

  These are non-monotone. The largest is 2× the README's 2.9e-5 and 25× the engine's 2.3e-6.
- In time (c09), against the line theory at 1000 s, 3162 s and 10⁴ s:

  | n_per_length | 1000 s | 3162 s | 10⁴ s |
  |---|---|---|---|
  | 8 | −1.0e-5 | +2.8e-6 | +1.7e-5 |
  | 16 (r14) | +8.3e-6 | −1.4e-5 | +5.8e-5 |
  | 32 | −4.7e-6 | −9.5e-7 | −3.2e-5 |

  The values scatter with sign changes rather than converge. The 16 → 32 change at 10⁴ s is −9.1e-5.
- In the Laplace domain at s = 1e-3 (c04), 8 → 16 changes the result by 7.2e-5 and 16 → 32 by 1.0e-4. That is not
  convergence.
- All of these are at the rounding floor of E3 (1e-6–1e-5 per sample, amplified by the inversion).
- Nothing shown at 3–4 digits is affected.
- The checks keep a margin of about 10×: «dc» at 1e-4 measured 8e-6, «handover» at 1e-4 measured 5.4e-6 (as in the
  README).
- The «late» information value (5.8e-5 here) will differ between hosts.

**Fix:**
- State the late agreement as «≲ 1e-4, limited by rounding (E3)».
- Do not quote 2.3e-6 or 2.9e-5.
- Note that `n_per_length` does not refine the gap's mesh (`d0`, `d1`, `ratio` are fixed), which dominates at the
  latest windows (c04: the same 762 nodes for 8, 16 and 32).

### E5 (nit) — fdtd_lumped: the quoted Z0 errors are not reproduced (the code is better than stated)

**Locations:**
- `lfphys/lfphys/core/em/fdtd_lumped.py:54-56` («to -0.04...-0.05 % for a = 0.01...0.3 dx»);
- `lfphys/tests/test_fdtd_lumped.py:73-75` («lattice −0.040…−0.048 %»), `:117-118` («−0.040 % at 10 cells»).

**Evidence** (`c11`, `c05`), the tests' own `line()` set-up:

| radius | constant | Z0 error |
|---|---|---|
| one-cell wire | lattice | −0.019 % |
| 1 mm | lattice | −0.0063 % |
| 5 mm | lattice | −0.0072 % |
| 3 cm | lattice | −0.027 % |
| 1 mm | Railton | +0.66 % (stated +0.63 %) |
| r14's dx = 5 cm, a = 1 mm | lattice | **−0.0017 %** |

[useful] for the model. The stated numbers are stale.

**Fix:** update them. The tests' bound of 1e-3 could then be tightened to about 5e-4.

### W1 (should-fix) — r14: the Poynting picture is drawn but never checked, and on a box round the lamp the engine's flux does not balance

**Locations:**
- `visualizations/r14_long_circuit/engine/bench.py:365-367` (the only flux monitor: the mid-plane), `:385-391`
  (the |S| slice);
- `viz.py:114, 511, 587` (the readout «Power crossing between the wires»), `:287-289` («the colour is the energy flux
  |S|»);
- the design's §2.5 planned «the energy flux into a box around the lamp»; it was not built.

**Evidence:**
- **The lamp box (c12).** Poynting's theorem integrated in time on closed boxes round the lamp (half-widths 3 and 7
  cells, faces on node planes): E_in = E_lamp + U_box, where U_box is the box's field energy with the thin wire's
  modified ε and µ. It fails: (E_in − E_lamp − U_box)/E_in = 0.09/0.03 at 2 m/c, rising to **0.64/0.62 at 16 m/c**.
- **The flux monitor against V·I (c13a).** On the tests' matched two-wire line, the monitor's flux through the whole
  cross-section (both wires cross it) is 11–24 % below V·I on the TEM plateau:

  | wire | flux / V·I − 1 |
  |---|---|
  | one-cell wire | −14 % |
  | a = 1 mm | −24 % |
  | a = 5 mm | −20 % |
  | a = 3 cm | −11 % |

  The window should miss only 1.0–2.0 % (c14: the exact two-line-charge field).
- **A free-space box (c13b).** A closed box between the wires that touches neither: the monitor reports a growing net
  inflow (E_in − U_box)/U_box = +2 % → +18 % from 2 to 16 m/c, while U_box falls.
- **Wire-adjacent cells (c08).** On the lamp's box the per-face flows are large and opposite: x± (along the wire)
  −1.06 each and z− (gap side) +1.32 of the net. So the net inflow is a small difference of near-wire terms, exactly
  where the monitor is worst. The map's cells next to a thin wire carry the sub-cell model's radial E (the potential
  difference across the cell, `fdtd_monitors.py:34-36`), not the physical field there.

**So:**
- «Power crossing between the wires» and the |S| map near the wires are qualitative.
- The world's central statement, that the energy reaches the lamp across the gap, rests on the causal current
  (sound: see «What was checked and holds»), not on a computed energy path.
- The monitor predates the diff, but its use near thin wires is new here.

**Fix:**
- Compute the flux with the scheme's own discrete Poynting sum (tangential E^n with (H^{n−½} + H^{n+½})/2 at their
  own staggered positions on node-plane faces), which closes Poynting's theorem to round-off.
- Add the design's box check round the lamp as a check in the drawer: inflow = v·i + dU/dt.
- Until then, label the readout and the map as qualitative and mask the cells adjacent to the wires.
- Refer the monitor's behaviour near wires to R-E2's other half (`fdtd_monitors`).

### W2 (should-fix) — r14: the caption and the READMEs explain the 3.67 ns start with wrong arithmetic; the grid's precursor is not mentioned

**Locations:**
- `viz.py:639-640`;
- `locales/ru.json:19`;
- `README.md:84-85`, `README.ru.md:83-84`;
- the teaser `viz.py:683-684`.

**Evidence:**
- **The arithmetic.** «At 3.67 ns the lamp's current starts: the light's time across the 1 m gap (3.34 ns) plus the
  source's 1.67 ns rise». But 3.34 + 1.67 = 5.01.
- **What 3.67 ns is.** It is the first Watch sample (every 0.334 ns) above 10⁻³ of the line theory. The raised-cosine
  rise starts at t = 0, so the field arrives at (D−2a)/c = 3.33 ns, and the current is a thousandth of its value
  0.2–0.3 ns later (thin wires, c03: 3.3e-3 of the line theory at 3.67 ns).
- **The grid's precursor** (c08). The grid's lamp voltage before the light time is
  - 2.0e-6 of its 53 ns value at 2.63 ns;
  - 8.1e-5 at 2.96 ns;
  - 6.9e-4 at 3.21 ns.

  This is the Yee stencil's precursor, not physics. The thin-wire solution is causal to 1e-11 there (c03, c06 (b)).

**Fix:**
- «… at the light's time across the gap, 3.34 ns, the field arrives; with the source's 1.67 ns rise the current
  passes a thousandth of the line theory's value at 3.67 ns» (EN and RU).
- In the README, note the grid's small precursor and that causality is shown by the thin-wire solution.

### W3 (should-fix) — r14 README: a stale hand-over rule contradicts the code

**Location:** `README.md:128-129`, `README.ru.md:127-128`. They say «the infinite wires are used while the far ends'
effect … is below e^(−25): to 1 s for 0.5 and 1 mm wires, to 0.24 s for 5 mm wires 0.5 m apart».

**Evidence:** the code hands over at 2L/c = 1 s for every wire.
- `bench.py:146-151` (with its own «[error in earlier] … 0.244 s for 5 mm wires … fixed in the engine, step I-E»);
- `thin_wires.LongCircuit.t_switch`;
- the header's text `viz.py:240-242`;
- the README's own hand-over line 95-96 («at 0.5 and 1 s … 1.4·10⁻⁵ (5 mm, 0.5 m apart)»).

**Fix:** replace the item with the 2L/c rule (causality), in both languages.

### W4 (should-fix) — r14: the hypothesis depends on «isolated in vacuum, no ground», which is not stated

**Locations:**
- `viz.py:231-233` (the approximation «straight in vacuum»);
- `README.md:140-141`, `README.ru.md:138-139`;
- `STATUS.md:66` item (a);
- the design's §5.6, which offers a 1 km bench as the measurable next step.

**Evidence:**
- **The mechanism.** The long-lived common current that is the hypothesis is the quasi-static charging of each
  half-loop against the rest of space. In the DC state each half of the loop sits at about ±V/4 (bench sketch: the
  potential falls linearly along the wires, which hold almost all the loop's resistance). That charge is delivered
  through the wires' resistance with the capacitance per length of the wire pair to infinity,
  C′_c = 2πε₀/ln(2L/√(aD)) ≈ 2.4 pF/m (1.21 pF/m per wire). The time is L²R′C′_c ≈ 149 s for 1 mm copper, which is
  `thin_wires.LongCircuit.common_far_end_exponent`'s numerator and agrees with «within 1 % only from about 420 s».
- **The effect of ground.**
  - Over ground at a height h ≈ 1.5 m, the same pair has C′_c ≈ 2πε₀/ln(2h/√(aD)), with ln 95 = 4.6 in place of 23.
    That is about **5× the capacitance**, a correspondingly longer and larger common current, and the common mode
    becomes a TEM mode of the pair over ground.
  - So the quantitative hypothesis holds only for an isolated circuit, and a laboratory version would not test it
    as stated.
- **The word «antenna».** From about a microsecond on, the common current is charging, not radiation. The README
  never says that.

**Fix:**
- State «isolated in vacuum: no ground, no other conductors» among the idealisations and in STATUS (a)'s hypothesis.
- Explain the mechanism and its time scale L²R′C′_c in the README (both languages).
- In the design's 1 km bench, say that ground changes the common mode.

### W5 (nit) — r14 README (EN): «nothing earlier» for Kirchhoff's loop

**Location:** `README.md:93`.
- The RL loop gives (V/R)(1 − e^(−t/τ)), τ = 0.25 ms, for example 0.14 µA at 10 µs.
- The Russian text says «и меньше раньше», which is right.

**Fix:** «and less before», as in RU.

### W6 (should-fix) — r14: the lamp's energy is integrated with a rule that is 0.58 % high, and STATUS quotes it to four digits

**Locations:**
- `visualizations/r14_long_circuit/engine/bench.py:107-112` (`_trapz_log`, the trapezoid in ln t at 8 per decade),
  `:239-244`;
- `README.md:92`, `README.ru.md:90`;
- `STATUS.md:66` (a) and (e) («0.2946 µJ», «the line theory 0.375 µJ», «≤ 2.48 mK»);
- the design's §11 table.

**Evidence** (`c06`):
- The 10⁴ s energy is dominated by the DC tail: 0.224 µJ from 10³ to 10⁴ s of 0.293 µJ. For a constant power the
  trapezoid in ln t at 8 per decade is **+0.69 %** high.
- **Recomputed from the same samples, exactly for a piecewise power law** (exact for the DC tail and for t^(−1/2)):

  | quantity | shown | piecewise power law |
  |---|---|---|
  | lamp energy | 0.294621 µJ | **0.292916 µJ** (−0.58 %) |
  | line theory's energy | 0.375214 µJ | **0.373512 µJ** |
  | warming bound | 2.476 mK | 2.461 mK |

- The line theory's 0.373512 µJ agrees with the design's own «with E-D's lamp 3.735·10⁻⁷ J», obtained by Simpson. So
  STATUS's «0.375 µJ» contradicts the design's 3.735·10⁻⁷ J.
- The slow test asserts 0.2946 at rel 1 %, so it cannot see this.

**Fix:**
- Integrate between samples as a power law (or linearly in t).
- Restate 0.2929 µJ, 0.3735 µJ and 2.46 mK (each [error in earlier]).

### L1 (should-fix) — the prior art of the hypothesis misses the resistively loaded infinite antenna

**Locations:**
- `STATUS.md:66` (a);
- the design `…_design.md:1014-1019`;
- `viz.py:688-698` (`prior_art`);
- `README.md:153-167`, `README.ru.md:150-164`.

**Evidence** (`lit_check.md` §3):
- The antenna-theory literature on resistively loaded and finitely conducting infinite wires:
  - Latham & Lee, SSN 83 (1969);
  - Marin, SSN 101 (1970), open, in the same archive as the notes `thin_wires` already cites;
  - Wu & King 1965;
  - Liu & Sengupta 1974;
  - Richmond 1979.
- Olsen's «bigcircuit» slides already state that the antenna current persists and decays «slowly».
- None of these gives r14's time course. They are the prior art of the mechanism.

**Fix:**
- Cite them.
- Narrow STATUS (a) to «the time course of the common mode in the two-wire light-second loop with copper's
  frequency-dependent impedance was not found».
- Use SSN 83 or 101's late-time behaviour as a second check of `y_c` at a constant R′. Today the lossy common mode has
  no independent check beyond the grid's first 53 ns.

### L2 (should-fix) — Veritasium's 2022 follow-up (HFSS simulations) is missing from the world's prior art

**Locations:** `viz.py:689-698`, `README.md:155`, `README.ru.md:153`. It is in the design's §5.1 but not in the world.

**Fix:** add it, with «numbers in the video only; none taken».

### L3 (nit) — Pejović's set-up is not «the same loop»

**Location:** `README.md:158-159`, `README.ru.md:156-157`.
- Pejović's set-up: d = 1.382 mm, a 12 V 21 W lamp (0.5 Ω cold), a constant R′ = 22.4 mΩ/m (no skin effect), and
  an FFT.

**Fix:** say so.

### L4 (nit) — a misquotation from text extraction

**Location:** the design `…_design.md:1012`. «not 1cm» should read «not 1 m/c»: pdftotext renders the slide's stacked
fraction 1m/c as «1cm».

### L5 (nit) — Olsen's ~400 Ω is compared with a different quantity

**Locations:** design `:627`, `:994`, `STATUS.md:66` (e).
- Olsen's figure is the common mode's V/I of one equivalent wire of radius √(aD) driven by V/2, after Landt & Miller.
- The design compares it with the source's V/I at 0.5 m/c.
- «Olsen's ~400 Ω was the 9.9 mm wire» credits Olsen with a radius he never used.

**Fix:** compare with the computed common-mode V/2 ÷ I_c, or state that the two are different quantities.

### L6 (nit) — the «not read in full» list

**Locations:** design `:1016-1018`, `STATUS.md:66` (a).
- Add Lu & Litchfield, IEEE JMMCT 2026 (doi 10.1109/jmmct.2026.3751247).
- Liu & Chen (LNEE 2024) could not be identified anywhere.
- MacIsaac 2022 is a one-page column.

### T1 (should-fix) — the README's and STATUS's r14 numbers are asserted only by opt-in tests that CI never runs

**Locations:**
- `visualizations/r14_long_circuit/tests/test_r14_long_circuit.py:170-231` (the whole history) and `:233-245`
  (the field run and the captions), both skipped unless `LFVIZ_R14_SLOW=1`;
- `.github/workflows/pages.yml` sets no such variable.

**Evidence:**
- The fast tests check Lenz, the lossless line before the round trip, and the 10 ns and 100 ns ratios to ±0.002.
  Those are the engine step's own values, not an independent reference.
- The hypothesis's numbers (the 0.715 maximum, the 0.50 minimum, «within 1 % from ~420 s», 0.2946 µJ, the caption's
  45.6 % and 0.16 %) are re-asserted nowhere in CI.
- The atlas build runs the world's checks, but none of those checks fixes these numbers. W6's 0.58 % slipped through
  the 1 % tolerance.
- No test asserts any energy balance in the field run (W1).

**Fix:**
- Assert the README's table and the caption numbers in the atlas or record step of CI. The built atlases contain the
  samples, and `test_built_recording_captions` already decodes them; extend it to the history atlases and run it in
  CI.
- Tighten the energy tolerance once W6 is fixed.

## What was checked and holds (status per item)

### Engine

- **[useful] tline's conductors and the line theory's numbers.**
  - The design table, the 1 ms value and the light-second loop against mpmath reproduce.
  - The tightest assertion margin is 9.8e-9 mA (t = 1.5 s), against a rounding sensitivity of 2.5e-12 mA (c10). These
    tests are ulp-robust; an AVX-512 runner will not break them.
- **[useful] The filament on the lossless loop** (c07). Against the independent method of characteristics to 50 s:

  | reltol | ideal step | r14's rise table |
  |---|---|---|
  | 1e-7 | 0.199 K | — |
  | 1e-8 | **0.027 K** | 0.012 K |
  | 1e-9 | 0.004 K | — |

  The current is within 1e-5 at reltol 1e-8. The «0.03 K at reltol 1e-8» is reproduced and holds for the world's rise
  table too.
- **[useful] The thin-wire spectral bench.**
  - Causal: 2e-10 mA (relative ~3e-11) before (D−2a)/c = 3.329 ns; the front is resolved by M = 20, 26 and 32 to about
    1e-4 of the current from 3.4 ns on (c03, c06).
  - The ζ quadrature at 4 per decade is within 2e-7 of 16 per decade (c03).
  - de Hoog is insensitive to 1e-15 perturbations: 1.4e-9 at 10 ns, ≤ 1.3e-12 later (c03).
  - The gap's width (2–10 cm) changes nothing at 1e-5.
  - The rise changes the 10 ns ratio from 0.260 to 0.269 at a 0.5 ns rise (stated in the world).
- **[useful] The moments' static part.** `parallel_static` (the exact overlap-density integration) equals mpmath's
  double integral to 2–7e-16 for self pairs (d = a, segments of 8a and 50a), adjacent and reversed pairs, and the
  other wire (c04).
- **[useful] FDTD thin wires.**
  - Stable over 20 000 steps for m = 0.23, 0.41 and 2.09 at S = 0.5 and 0.57: the discrete energy is constant to 12
    digits, and falls with a resistor.
  - The Lanczos estimate is reproduced by 400 and 1000 iterations and other seeds to 1e-10 (c05).
  - Z0 at r14's discretisation is within 1.7e-5 (c05). See E5 for the stale numbers.

### World r14

- **[useful] The README table and the hand-over** are reproduced by the world's own code to every printed digit (c06):
  - 1.878 mA, 0.260, 5.359 mA at 10 ns;
  - 4.844 mA at 13.3 µs;
  - 0.715 at 56.2 µs;
  - 0.494 at 2.37 ms;
  - 0.582 at 1 s;
  - 0.761 and 1.083 µA at 100 s;
  - 0.986 and 3.332 µA at 316 s;
  - hand-over 5.4e-6;
  - Euler 4e-8 at 1 µs;
  - Talbot 5e-7 at 1 ms.
- **[useful] Novelty and quotations.** The world's «claims no novelty» and `status: "hypothesis"` are honest.
  - Every quotation was found verbatim, except L4.
  - The published numbers agree: Frei's 3.33 ns and «quite small effect» of finite conductivity against r14's −0.34 %;
    Pejović's line-theory start against r14's 7.235 mA.
- **[neutral] The UI** (`view.js`).
  - Values are drawn from the run's samples, the scales are fixed per run, values below the log scale are not pinned,
    and the lossless after-1 s note is shown.
  - The sketch's far-end label shows the line theory's current before 1 s without saying so; it is below 1 pA there.
- **[neutral] i18n.** The Russian catalogue reads correctly and consistently (the terms синфазный, дифференциальный and
  теория линий are used throughout). W2's sentence is wrong in both languages; W5 is an English-only slip.

## Tests

`c15_run_tests.sh` (`out/c15_run_tests.txt`) ran the diff's test files on this host:
- `test_tline.py`, `test_thin_wires.py` and `test_fdtd_lumped.py`: **73 passed** in 320 s (the longest
  `test_hand_over_is_causal_for_thick_wires`, 66 s);
- r14's tests: **5 passed, 3 skipped** (the opt-in slow and atlas tests, T1) in 10 s.

The engine's tests are of good quality: closed forms or second methods, mpmath, the method of characteristics, the
recorded FDTD, and Hallén's equation. The tightest margins are ulp-robust (c10). Their gaps are E1 (no test of a line
driven by features shorter than its tolerance), E3 (no test below |s| = 1e-4) and W1 (no energy balance near thin
wires).
