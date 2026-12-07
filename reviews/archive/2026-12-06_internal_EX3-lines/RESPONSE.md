# Response to the internal review EX3-lines (2026-12-06)

Processed 2026-12-06 by an agent that wrote neither the reviewed code nor the review. Every finding was reproduced
first (the review's scripts and outputs read, the key ones re-run or re-measured here), then fixed, rejected or
deferred. The response's own checks are in `response_checks/` (scripts `p01`–`p07`, outputs in `response_checks/out/`;
`run.sh` runs them in `lfphys-viz` with `--memory 8g --cpus 4`, containers `lf-ex3-pl-<n>`). No file outside the
review folder was written by the checks; nothing was committed or re-recorded (the integrator does both).

## Summary

| ID | summary | decision | files | verified by |
|---|---|---|---|---|
| E1 | tline's time tolerance 1e-9 τ merged r14's 52 ps rise corners | **fixed** [error in earlier] | `lfphys/lfphys/theories/approx/tline.py` | `test_tline.py::test_a_long_line_keeps_corners_shorter_than_a_billionth_of_its_delay` (fails before: 1.96 V/(2Z₀+R); after: 9e-8) |
| E2 | `mu_r` ignored by `Line.two_wire`'s L′ and by `Line.coax` | **fixed** [error in earlier] | `tline.py` | `test_tline.py::test_the_two_permeabilities_of_a_line` |
| E3 | the method of moments' low-frequency breakdown; the docstring blamed the mesh | **fixed** (loop–charge split) [error in earlier] | `lfphys/lfphys/theories/approx/thin_wires.py` | `test_thin_wires.py::test_the_loop_has_no_low_frequency_breakdown` (fails before: 0.62 off at s = 10⁻⁹); `p01` |
| E4 | the late-time precision stated for the finite loop is below its rounding floor | **fixed** (claims corrected to the measured floor) [error in earlier]; the floor itself **stated** → STATUS V55 (ag) | `thin_wires.py`, `visualizations/r14_long_circuit/engine/bench.py`, `viz.py`, `README.md`, `README.ru.md`, `locales/ru.json`, `test_thin_wires.py` | `p02` (meshes 8/16/32, ratio 1.1, d0 2.5 cm, a 10⁻¹⁵ perturbation), `p02c`; `test_thin_wires.py::test_light_second_late_time_is_the_line_and_the_dc_limit` |
| E5 | fdtd_lumped's quoted Z₀ errors stale (the code is better) | **fixed** | `lfphys/lfphys/core/em/fdtd_lumped.py`, `lfphys/tests/test_fdtd_lumped.py` (bound 1e-3 → 5e-4) | `p03` reproduces the review's c11 to every digit |
| W1 | the Poynting picture never checked; the flux monitor 11–24 % below V·I | **fixed** (engine and world) [error in earlier] | `lfphys/lfphys/core/em/fdtd_monitors.py`, `fdtd.py` (`add_flux(exact=True)`, `box_energy`, refusal `fdtd.flux_near_wire`), `codes.py`, `tests/test_codes.py`, `lfphys/locales/ru.json`, `bench.py`, `viz.py`, READMEs, `locales/ru.json` | `test_fdtd_lumped.py::test_poynting_theorem_on_a_box_round_a_lumped_resistor` (6e-15), `::test_exact_flux_through_a_line_is_v_times_i`; `p05`, `p07` (r14's boxes to 4e-16) |
| W2 | caption arithmetic (3.34 + 1.67 ≠ 3.67); the grid's precursor unmentioned | **fixed** [error in earlier] | `viz.py` (caption, teaser, two checks, a drawer line), READMEs, `locales/ru.json` | `p05`: start 3.669 ns; precursor 3.7·10⁻⁵, thin wires 2.7·10⁻⁹ |
| W3 | README's stale hand-over rule (e^(−25), 0.24 s) | **fixed** [error in earlier] | `README.md`, `README.ru.md` | read against `bench.py`, `LongCircuit.t_switch` |
| W4 | the hypothesis needs «isolated in vacuum, no ground» | **fixed** (stated everywhere; STATUS (a) narrowed) | `viz.py` (drawer), READMEs, `locales/ru.json`, design §11, STATUS V55 (a), (ae) | the estimate L²R′C′_c = 149.3 s recomputed |
| W5 | EN «nothing earlier» for the RL loop | **fixed** | `README.md` | — |
| W6 | the lamp's energy 0.58 % high (trapezoid in ln t) | **fixed** [error in earlier] | `bench.py` (`power_law_integral`), READMEs, design §11, STATUS V55 (a), (e), (ae) | `test_r14_long_circuit.py::test_the_energy_integral_is_exact_for_power_laws`; `p06` |
| L1 | prior art of the mechanism missing (resistively loaded infinite antennas) | **fixed** (cited, novelty narrowed); the second check of y_c **open → STATUS V55 (a)** | `viz.py` (`prior_art`), READMEs, design §11, STATUS V55 (a) | SSN 83 and 101 downloaded and grepped; Crossref for the IEEE papers |
| L2 | Veritasium's 2022 follow-up not in the world's prior art | **fixed** | `viz.py`, READMEs | the video page grepped |
| L3 | Pejović's set-up is not «the same loop» | **fixed** | READMEs | the slides grepped (d = 1.382 mm, 21 W, 0.5 Ω, 22.4 mΩ/m, FFT) |
| L4 | «not 1cm» is pdftotext's 1m/c | **fixed** [error in earlier] | design §11 | the slides grepped (also «after 1cm ≈ 3.33 ns») |
| L5 | Olsen's ~400 Ω compared with a different quantity | **fixed** [error in earlier]: Olsen's quantity computed | design §0, §5.1, §11, STATUS V55 (e), READMEs | `p04`: 404 Ω at 1 m/c for 1 mm wires, growing to 755 Ω at 15 m/c |
| L6 | the «not read in full» list | **fixed** | design §11, STATUS V55 (a) | Crossref (JMMCT 2026, MacIsaac p. 80); Liu & Chen not found again |
| T1 | README/STATUS numbers only in opt-in tests | **fixed** (a fast test of the table to 1 s and of the integrator; the slow and atlas tests extended); running the atlas test in CI **left to the integrator** | `visualizations/r14_long_circuit/tests/test_r14_long_circuit.py`, READMEs | the fast tests: 15 s |
| (as) | `tline`'s docstring «his eq. (65)», «his eq. (75)» | **done** (STATUS V55 (as)) | `tline.py` | — |

## Numbers that change (old → new, why)

Measured by the world's own `Simulation` after the fixes (`response_checks/out/p05_field_run_checks.txt`,
`p06_history_copper.txt`, `p06_history_lossless.txt`; the integrator's rebuild re-measures them in the atlases):

| where | old | new | why |
|---|---|---|---|
| r14, the copper loop's lamp energy over 10⁴ s (README EN+RU, STATUS V55 (a), (e), (v), design §11) | 0.2946 µJ | **0.2929 µJ** (0.292908) | W6: the trapezoid in ln t was 0.58 % high [error in earlier] |
| its warming bound (drawer, README, STATUS (a), (ae)) | ≤ 2.48 mK | **≤ 2.461 mK** | W6 |
| the line theory's lamp energy (STATUS (a), design §11) | 0.375 µJ | **0.3735 µJ** (0.373512; the design's Simpson 3.735·10⁻⁷ J) | W6 |
| the «late» check (information), 1 mm | 2.9·10⁻⁵ (README), 2.3·10⁻⁶ (engine) | 5.0·10⁻⁶ on this host; stated as «about 10⁻⁴, the rounding floor» | E3, E4 [error in earlier] |
| the «dc» check at 1334 s | 8·10⁻⁶ | 4.4·10⁻⁶ (3.646784 against 3.646768 µA) | E3 (rounding) |
| lamp ÷ line theory at 1000 s (README) | 0.99998 | 1.00001 | E3, E4: both at the floor |
| the finite loop against the DC limit at 10⁵ and 10⁶ s (engine docstring) | 2·10⁻⁴, 5·10⁻³ | 3·10⁻⁷, 9·10⁻⁸ | E3 |
| the Watch's «Power crossing between the wires» | the face-centred monitor's | the exact sum (10.91 mW at 53 ns); label «(3 × 3 m of the mid-plane)» | W1 |
| the Watch: new readout and checks | — | «Power into the box round the lamp» (0.0295 mW at 53 ns); checks «Poynting's theorem on a box round the lamp» 2.6·10⁻¹⁶, «thin wires: … before the light's time» 2.7·10⁻⁹, «grid: … before the light's time» 3.7·10⁻⁵ | W1, W2 |
| fdtd_lumped's Z₀ errors (docstring, tests) | −0.04…−0.05 %, Railton +0.6…+1.3 % | −0.006…−0.027 %, one-cell −0.019 %, Railton +0.66 % at 1 mm, −0.0017 % at 20 cells | E5 |
| «Gap and wire»: the 5 mm loop's lamp energy (README) | 158 µJ | **157 µJ** (157.37; the late value 5.4·10⁻⁴ → 1.5·10⁻⁵, E3; `p06_history_copper_5mm_0.5m.txt`) | W6 |
| r14 lossless, the filament and the lamp (README, STATUS (v)) | 2293.26 K at 31.6 s, 13.35 lm, 2699 K at 133 s, 2700 K, 0.4167 A, 69.39 lm | unchanged (`p06`) | E1 changes only the 1.67 ns after each round trip |
Unchanged to every printed digit (checked): the README's whole table from 10 ns to 10⁴ s, «within 1 % only from about
420 s» (421.7 s), the far ends' 1.08 and 3.33 µA, the hand-over 5.4·10⁻⁶, Euler and Talbot checks, the Watch's
captions (3.67 ns, 7.67 ns, 0.16 %, 0.34 %, 3.30 mA, 45.6 %, 7.24 mA).

## E1 — the line's time tolerance (fixed) [error in earlier]

Reproduced: `c02`'s set-up (the lossless light-second loop with 28.8 Ω, r14's rise table of 32 pieces of 52 ps,
reltol 1e-8) is now a test; before the fix it fails with the review's numbers (the current runs ahead of the ramp after
every round trip, by up to 1.96 V/(2Z₀ + R)).

The fix: `_LineElement._tol(t)` is `TOL_ULP` = 8 units in the last place of max(|t|, τ), not 1e-9 τ. Every use takes the
time it compares at: the deduplication of queued corners (`_record`), the popping of reached corners (`next_break`),
the history's lookup (`delayed` → `_History.at`) and `LineTransient._next_stop`. Two corners merge only when they are
closer than the double's resolution of the time; every feature of the circuit longer than that is kept (at 10⁴ s,
8 ulp is 1.5·10⁻¹¹ s, against 5.2·10⁻¹¹ s for a piece of the rise). After the fix the test agrees with the exact
recursion to 9·10⁻⁸ of the step, which is the rounding of the corners' times (an ulp of 3 s, 4.4·10⁻¹⁶ s, on the ramp's
1.1·10¹⁰ V/s is 4·10⁻⁷ of the step); the bound is 10⁻⁶, robust to another libm. The earlier corner test
(`test_a_reported_time_just_before_a_line_corner`, eps up to 9·10⁻¹⁶ s at 2 µs) still passes: such a time is now
stepped to the corner (it is above the circuit solver's sliver floor) instead of being taken as the corner.

r14: the history's samples fall between corners, where the old solution was already exact; the lossless filament's
temperature is unchanged to its printed digits (`p06`: 2293.26 K at 31.6 s, 2699.27 K at 133 s, 2700 K and 0.41667 A
from 10³ s; `p08`: within 10⁻⁴ K of the old tolerance's to 100 s, the current within 4·10⁻⁴ at the samples). The cost
of the lossless stage rises, since every corner of the rise now restarts the solver once a round trip (`p08`, to 100 s:
6600 restarts against 630, 480 s of CPU against 227 s, 2.1 times).

## E2 — the two permeabilities (fixed) [error in earlier]

`Line.two_wire(..., mu_r, mu_r_medium)` and `Line.coax(..., mu_r, mu_r_medium)`: `mu_r` is the metal's (the conductors'
internal impedance, both conductors of a coax), `mu_r_medium` the medium's (L′, Z₀). Before, `two_wire` dropped the
medium's µ and `coax` used `mu_r` nowhere. The test checks L′ ∝ µ_r,medium, Z₀ ∝ its root, and Z_int with the metal's µ
against `wire_internal_impedance` and `tube_internal_impedance` directly. No world passes either argument.

## E3 — the low-frequency breakdown (fixed) [error in earlier]

Reproduced (`p01`, the old solve beside the new): the old solve's lamp current against the line theory is −1.6·10⁻³ at
s = 10⁻⁵, +9.7·10⁻⁴ at 10⁻⁶ (the sign flips), −0.62 at 10⁻⁹ and −1.0 at 10⁻¹²; a random 10⁻¹⁵ change of the
matrices' entries moves it by 7.7·10⁻⁵ at 10⁻⁴ and by 1 at 10⁻⁸ and below. The review's diagnosis holds: a constant loop
current lies in the null space of P/(sε₀), whose rounding swamps the loop's own s µ₀ A + Z_int G.

The fix (a loop–tree split, `WireMoM._solve_loop_charge`): `WireMoM.matrix_parts` returns Z_a = s µ₀ A + Z_int G and
Z_q = P/(sε₀) apart; a closed wire's current is I = c·1 + E y (1 the loop, E = (e₁ … e_{n−1})), tested by 1ᵀD and EᵀD
(D the folded rows' multiplicities, so that the tests are the Galerkin tests of the even currents). Z_q's loop terms
(1ᵀDZ_q, Z_q·1) are exactly zero in theory and are taken as zero, not as Z_q's rounded sums; the charges' block
Z_ss = EᵀD(Z_a + Z_q)E is solved first and the loop current from its Schur complement, in which no 1/s term appears. The
discrete system is unchanged: in exact arithmetic the old and the new solve are the same, and at s ≥ 10⁻³ they agree to
2·10⁻⁷ (`p01`).

Verified (`p01`, the new test): from s = 10⁻⁵ to 10⁻⁹ the lamp's current differs from the line theory's in proportion
to s (−1.61·10⁻³, −1.62·10⁻⁴, −1.62·10⁻⁵, −1.62·10⁻⁶, −1.65·10⁻⁷: the common mode's charging), and at s = 10⁻¹² it is the
DC loop V/(R + R′ × path) with the far ends' 2 × 1 m included (−3.5·10⁻⁹ against the line theory = those 2 m of wire,
3.3·10⁻⁹); the 10⁻¹⁵ change moves it by 1.2·10⁻⁷ at 10⁻⁴, 1.6·10⁻⁹ at 10⁻⁶ and 3·10⁻¹⁵ at 10⁻¹². The docstring's
«[error in earlier] … it is the mesh's» is itself corrected: it was neither the inversion nor the mesh but the whole
matrix's rounding (below |s| ~ 10⁻⁴) and, at 10³–10⁴ s, the rounding floor of E4. The review's «refuse windows below
|s| ~ 10⁻⁴» is not needed: at 10⁵ and 10⁶ s the loop is now the DC limit to 3·10⁻⁷ and 9·10⁻⁸ (were 2·10⁻⁴ and 5·10⁻³;
`p02c`).

## E4 — the late-time precision (fixed: claims corrected; the floor stated)

Reproduced and measured after E3's fix (`p02`): at 10³, 3162 and 10⁴ s the loop against the line theory is still
scattered, not converging: n_per_length 8 +1.3·10⁻⁵, +5.3·10⁻⁵, +3.6·10⁻⁷; 16 −1.4·10⁻⁵, −4.1·10⁻⁵, +1.2·10⁻⁶; 32
+1.7·10⁻⁵, −8.0·10⁻⁶, +8.8·10⁻⁷; ratio 1.1 (16) +6.2·10⁻⁵, +4.1·10⁻⁵, −4.0·10⁻⁷; d0 = 2.5 cm (16) +7.9·10⁻⁶, +1.9·10⁻⁵,
+4.8·10⁻⁶; the 10⁻¹⁵ change of the entries (16) moves them to +1.8·10⁻⁴, +7.4·10⁻⁵, +1.1·10⁻⁴. The cause: at the windows
of these times (|s| from 6·10⁻⁴ to 6·10⁻³) the Laplace samples carry 10⁻⁷–4·10⁻⁶ of rounding (`p01`: the graded mesh's
charges, elements from 5 cm to 10⁷ m; the same for the old and the new solve: it is the discrete problem's own
sensitivity, not the 1/s breakdown), and de Hoog's inversion multiplies it by e^(γt) = tol^(−t/2T), up to 316 at a
window's last time. So the late agreement is stated as «≲ 10⁻⁴, limited by rounding», the quotes 2.3·10⁻⁶ and
2.9·10⁻⁵ are withdrawn [error in earlier] (`thin_wires.LongCircuit`'s docstring, the module's «Measured», `bench.py`'s
`MOM` comment, the «late» check's note, the READMEs, the design's §11, STATUS V55 (ag)), and the module states that
`n_per_length` does not refine the gaps' and corners' mesh. `MOM` stays at 16 so that the earlier times keep their mesh
(its stated reason is corrected). The engine's late-time test bound is 3·10⁻⁴ (it was 10⁻⁴, at the floor; CI's
AVX-512 runner would have had a third of its margin) and a 10⁶ s assertion to 10⁻⁵ is added. Lowering the floor would
need a better-conditioned basis for the graded mesh's charges or wider precision in the assembly: deferred, STATUS V55
(ag) («stated»).

## E5 — the Z₀ errors (fixed)

`p03` reproduces c11 to every digit: −0.0194 % (one-cell wire), −0.0063 % (1 mm), −0.0072 % (5 mm), −0.0266 % (3 cm),
Railton +0.6615 %, −0.0017 % at 20 cells per D. The docstring and the tests' comments now quote these; the tests'
bound for the lattice constant is 5·10⁻⁴ (largest 2.7·10⁻⁴).

## W1 — the Poynting picture (fixed) [error in earlier]

Why the monitor read low: it averages the tangential E and H to its cells' centres (second order where the field is
smooth on the scale of a cell). Next to a thin wire of radius a < dx/2 the grid's fields are the sub-cell model's (the
radial E carries the potential difference across the cell, the circulating H the wire's current over the cell), whose
1/r variation inside the cell the averages miss; a plane crossing a two-wire line carries a large share of its power in
the cells next to the wires (1/r² power density), so the face-centred sum lost 11–24 %. On a box in a line's through-flow
the same second-order errors of the large inflow and outflow do not cancel, so even c13b's box away from the wires
drifted (+18 %).

The engine fix: `add_flux(region, exact=True)` sums the scheme's own Poynting flux (`Face.exact_flux`): the tangential
E edges on the plane at t_{n+1/2} ((E^n + E^{n+1})/2) times the H nodes beside them averaged across the plane only (in
the transverse directions E_t1 and H_t2 share their positions), the face's edge nodes weighted 1/2; `box_energy(region)`
is the discrete energy ½ε E^n·E^n + ½µ H^{n−1/2}·H^{n+1/2} with the same weights and the update's own ε = dt/cb, µ = dt/db
(the thin wire's modified values included). Summation by parts of the Yee curls makes U^{n+1} − U^n = −dt (exact flux
out + the lumped elements' v·i inside) an identity, whatever the field does within a cell. The face-centred monitor is
now refused where a face touches a thin wire's edges or modified nodes (`fdtd.flux_near_wire`, a new code, added to
`codes.py` and the frozen set; also checked when a wire is added after the monitor).

Verified: on a box round a lumped resistor in a thin wire (the test) the balance holds to 6·10⁻¹⁵ of the largest
dt·flux at every step; through a line's cross-section the exact sum is V·I less the window's missing share (the two
line charges' field outside the window by Green's identity on its edge) to 0.2 % (1 mm) and 0.45 % (3 cm), where the
face-centred monitor was 23 % and 10 % low (V and I are measured half a cell and half a step apart). On r14's own field
run (`p07`) the review's three boxes now balance to 4·10⁻¹⁶ (were 0.64, 0.62 and +0.18 at 16 m/c).

The world: the mid-plane readout is now the exact sum (its label says «3 × 3 m of the mid-plane»); a closed box round
the lamp (25 × 30 × 30 cm, its ends crossing the upper wire) gives a new readout «Power into the box round the lamp»
and the drawer's check «Poynting's theorem on a box round the lamp»: the energy in through its faces = the lamp's + the
field's in the box, 2.6·10⁻¹⁶ at the end of the run (`p05`): the lamp's energy is shown to come through the field round
it, the design's §2.5 check. The map's cells next to the wires carry the sub-cell field: stated as qualitative there in
the drawer, the READMEs and STATUS (ae) (masking them would hide where the flux concentrates; the exact sums are the
quantitative statement).

## W2 — the caption and the precursor (fixed) [error in earlier]

The caption, the RU caption, the READMEs and the teaser now say what 3.67 ns is: the field reaches the upper wire at the
light's time across the gap, (D − 2a)/c = 3.33 ns, and the lamp's current passes a thousandth of the line theory's at
3.67 ns with the 1.67 ns rise (the test's caption check keeps `start` = 3.67 against the run: 3.669). Two new checks in
the field run: the thin wires' lamp current before (D − 2a)/c, ≤ 10⁻⁷ of the line theory's (measured 2.7·10⁻⁹: the
inversion near the front; the review's 3·10⁻¹¹ was the copper bench's), and the grid's, ≤ 10⁻³ (measured 3.7·10⁻⁵: the
Yee stencil's precursor), with the drawer's line saying the grid's is numerical and causality is the thin wires'.

## W3 — the hand-over rule (fixed) [error in earlier]

The README item now states the 2L/c rule (causality, every wire) with the old wording marked.

## W4 — isolated in vacuum (fixed)

Stated in the drawer (the thin wires' approximation, EN and RU), the READMEs (a paragraph «Why the common current lasts
so long, and what it assumes» with the mechanism, ±V/4, C′_c = 1.21 pF/m per wire, L²R′C′_c = 149.3 s, and the ground's
≈ 5 times the capacitance at 1.5 m as an estimate), the idealisations, the design's §11 (the 1 km bench: the ground
changes the common mode) and STATUS V55 (a) and (ae). «Antenna» is kept as the mode's name, with the READMEs saying that
from about a microsecond on it is charging, not radiation.

## W5 (fixed), W6 (fixed) [error in earlier]

W5: «and less before», as in RU. W6: `bench.power_law_integral` integrates between samples as the power law through
them (exact for a constant, any power of t; linear where a sample is not positive); the old trapezoid in ln t is
(r + 1) ln r/(2(r − 1)) = 1.00689 of a constant's integral at 8 per decade. The new values are in «Numbers» above; the
test checks the integrator against closed forms (and the old rule's 0.69 %).

## L1–L6 — the literature (verified against the sources)

Every source below was downloaded here (a generic client name, no e-mail or identifier in any request) and grepped;
none is copied into the repository.

| source | how | what was verified |
|---|---|---|
| Latham & Lee, SSN 83 (April 1969), summa.unm.edu/notes/SSN/note83.pdf (sha256 43aa41ce8441d685) | full text, grep | the title «Radiation of an Infinite Cylindrical Antenna With Uniform Resistive Loading»; the abstract «the late time behavior of the radiation field is inversely proportional to the square of time, whereas, in the case of no loading, it varies in inverse proportion to the logarithm of time»; the loading «independent of frequency as well as position» |
| Marin, SSN 101 (March 1970), note101.pdf (416ab3fc0d62b3bb) | full text, grep | «Radiation From a Resistive Tubular Antenna Excited by a Step Voltage»; «The resistive loading along the antenna is taken to be uniform and independent of frequency» |
| Wu & King 1965; Liu & Sengupta 1974; Richmond 1979; Landt & Miller 1976 | Crossref | titles, IEEE TAP 13(3) 369–373, 22(2) 212–220, 27(2) 264–266, 24(2) 246–250 (closed; not read) |
| «bigcircuit» slides (Google Slides export, 67f1f89ad39e1af4) | full text, grep | Olsen: «an equivalent wire with radius equal to the geometric mean radius of the two wires (i.e. square root of (ad) …)», «the applied voltage is a pulse of magnitude V/2», «approximately resistive and in the vicinity of 400 Ohms», «decays slowly away from the source due to radiation» (a decay along the wires, not in time: the review's «persists and decays slowly» reads it as a time course) |
| Veritasium, «How Electricity Actually Works» (2022-05-05) page (b4ada99e2e3b727f) | HTML, grep | «Thanks to Ansys for help with the simulations», «Huge thanks to Richard Abbott from Caltech for all his modeling» |
| Pejović, Zenodo 6087979 (e3ee3f02b89c9427) | full text, grep | «d = 1.382 mm», «PL = 21 W», «Rinitial ≈ 0.5 Ω», «R0 = 22.4 mΩ/m» (constant), «fine print: skin effect … only inductance affected», «using FFT (DFT)», «not enough voltage to make the light bulb shine!», «not 1cm . . . never!» and «after 1cm ≈ 3.33 ns» (the stacked fraction 1m/c) |
| Lu & Litchfield, IEEE JMMCT 2026, doi 10.1109/jmmct.2026.3751247 | Crossref | «Evidencing Electromagnetic Waves in Practical DC Circuits», pp. 1–10 (not read) |
| MacIsaac, Phys. Teach. 60(1), 80 (2022) | Crossref | one page (80–80) |
| Liu & Chen, LNEE 2024 | Crossref search | not found again: kept in the list as «not identified» |

- **L1.** The five papers are cited in `prior_art` (with their DOIs or the archive's URLs) and the READMEs as the prior
  art of the mechanism (single wires; frequency-independent loading or the frequency domain; radiated fields or
  admittances, not a lamp's current in a two-wire loop). STATUS V55 (a) is narrowed to «the time course of the common
  mode in the two-wire light-second loop with copper's frequency-dependent impedance was not found». **Deferred**: the
  second check of `y_c` at a constant R′ against SSN 83/101's late-time behaviour (their results are the radiated far
  field after a delta gap; the spectral solution computes gap currents, so the comparison needs its far field first):
  added to (a)'s closing conditions.
- **L2.** Added to `prior_art` and the READMEs with «numbers in the video only; none taken».
- **L3.** The READMEs now give Pejović's set-up (1.382 mm, 21 W, 0.5 Ω cold, a constant R′, FFT). The optional
  reproduction of his 3.44 mV start was not added (the line module gives it by construction, so it would not be a
  second method).
- **L4.** The design's quotation is «not 1 m/c», marked.
- **L5.** Olsen's quantity computed (`p04`): (V/2)/(I₁ + I₂) with no load, for 1 mm wires 1 m apart (√(aD) = 31.6 mm),
  is 331 Ω at 0.5 m/c, 404 Ω at 1 m/c, 506 Ω at 2 m/c, 623 Ω at 5 m/c, 755 Ω at 15 m/c (50 ns), 897 Ω at 50 m/c and
  1110 Ω at 300 m/c (1 µs; copper the same to 0.4 %): «approximately resistive and in the vicinity of 400 Ohms» holds
  near the light time across the gap and then grows logarithmically. The design's 384 Ω was the source's V/I at
  0.5 m/c, a different quantity; «Olsen's ~400 Ω was the 9.9 mm wire» is withdrawn [error in earlier] (design §0, §5.1,
  §11; STATUS V55 (e)).
- **L6.** The «not read in full» list in the design's §11 and STATUS V55 (a) adds Lu & Litchfield, JMMCT 2026, says
  that Liu & Chen (LNEE 2024) could not be identified and that MacIsaac 2022 is a one-page column.

## T1 — numbers in CI (fixed; one step left to the integrator)

- `test_copper_lamp_to_one_second_reproduces_the_readme_table` (fast, ~15 s): the README's table from 10 ns to 1 s to
  half a unit of every printed digit, and the three extremes (13.3 µs, 56.2 µs, 2.37 ms) — the spectral stage runs to
  1 s without the method of moments.
- `test_the_energy_integral_is_exact_for_power_laws` (fast): the integrator against closed forms.
- The slow test now asserts the whole table, the energy and the warming to their printed digits (it asserted 0.2946 at
  1 %), and a new atlas test (`LFVIZ_R14_ATLAS`) decodes the circuit atlas's copper-and-lamp point and asserts the same.
  **For the integrator**: CI's record job could run `tests/test_r14_long_circuit.py` with `LFVIZ_R14_ATLAS=/rec` after
  the record step (`.github/workflows/pages.yml`, not changed here); the atlas test's reading of the manifest's
  controls (`wire_kind`, `load_kind`) and of frames when samples are dropped has not been run on a built atlas yet.

## Tests run (this processing, in `lfphys-viz`, CPU)

- The engine: `test_fdtd_api.py`, `test_fdtd_boundaries.py`, `test_fdtd_grid.py`, `test_fdtd_lumped.py`,
  `test_fdtd_media.py`, `test_fdtd_scattering.py`, `test_tline.py`, `test_thin_wires.py`, `test_codes.py`,
  `test_i18n_engine.py`: **331 passed, 3 skipped** (18 min on a loaded host). New: `test_tline.py` (2),
  `test_thin_wires.py` (1, and the late-time test changed), `test_fdtd_lumped.py` (3).
- r14: `tests/test_r14_long_circuit.py` with `LFVIZ_R14_SLOW=1`, the whole-history test deselected: **8 passed, 2
  skipped** (the atlas tests, no build here), the field run with every check and the captions in 175 s; the whole copper
  history was run through the world's `Simulation` instead (`p06`, every check passed, the README's table reproduced to
  every printed digit, the energy 0.292908 µJ and 2.461 mK), and the lossless and 5 mm histories (`p06`).
- `visualizations/tests/test_i18n.py` without its per-world runs (`-k "not every_text_a_world_sends"`): **73 passed** (every
  msgid of the code translated with its placeholders, no unused entry, the formats); the per-world test (30 cases, each
  world's short run, r14's being its whole copper history) was stopped unfinished after 1 h 50 min on the loaded host
  (no failure reported until then): to be run by the integrator.
- Before the fixes (on the original code): the E1 test failed (the review's 1.96 V/(2Z₀ + R)); the E3 test's
  assertions fail on the old solve (`p01`: −0.62 at 10⁻⁹, a 10⁻¹⁵ change moving it by 1); the W1 tests need the new
  API, and the review's c12/c13 measured 0.64 and 11–24 % with the old monitor; the W6 test checks the old rule's
  0.69 % explicitly.

## For the integrator

- **Re-record r14** (all its recordings and atlases): the engine (`tline`, `thin_wires`, `fdtd`, `fdtd_monitors`,
  `fdtd_lumped`, `codes`) and the world changed; every world's code hash changes with the engine (STATUS V55 (as): the
  `--jobs` remedy for `site/atlas.py` can go in with this re-record). The Watch gains a readout and three checks; the
  history's energy and its «late» information value change (above). The lossless points (4 of the circuit atlas) cost about twice their CPU (E1).
- **The geometry atlas**: «Gap and wire»'s other points were not recomputed here; their energies fall by about 0.6 %
  with W6 (the README quotes only the largest, recomputed: 157 µJ for 5 mm wires 0.5 m apart); their «late» values are rounding-limited.
- **CI**: consider running `visualizations/r14_long_circuit/tests/test_r14_long_circuit.py` with
  `LFVIZ_R14_ATLAS=/rec` in the record job after `site/record.py` (T1); the new atlas test has not run on a built atlas.
- **Not changed here, stale** (outside the files given to this processing): `lfphys/PLAN.md`'s EX3 row («the lamp
  energy 0.2946 µJ in r14», «the antenna mode not found in the texts read») — 0.2929 µJ, and the novelty narrowed as in
  STATUS V55 (a). `lfphys/README.md` and `lfphys/LAYERS.md` were not checked for the monitors' new `exact` option and
  `box_energy` (the module docstrings and ABOUT are current; the ABOUT texts were not changed, so the engine's catalogue
  needed only the four new refusal texts).
- **Codes added** (add only): `fdtd.exact_flux`, `fdtd.flux_near_wire` (`codes.py` and the FROZEN set).
- **Shared files edited** (re-read right before writing): `STATUS.md` (row V55 only), `lfphys/lfphys/locales/ru.json`
  (four entries added), `visualizations/r14_long_circuit/locales/ru.json` (r14's own), `lfphys/lfphys/codes.py`,
  `lfphys/tests/test_codes.py`, `reviews/README.md` (the registry's row).
