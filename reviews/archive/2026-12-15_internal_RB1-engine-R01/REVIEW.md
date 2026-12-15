# Review R-E1 (RB1 build): the engine for R01 — time-dependent A(t), V(t), the current with A(t), the common end time, Bohm with A(t), the line-integral reference

**Status: awaiting processing.** Internal review (a subagent that did not write the code), delivered 2026-12-15.
Rules: `../README.md` («Rules for reviewers»). Not processed, not archived by the reviewer.

## Scope (only what is new, owner 2026-11-28)

Step E of the RB1 build (its notes: `lfphys-work/rb1/e/final.md`, the files before it: `lfphys-work/rb1/e/orig/`)
and step F1's docstrings and two tests (notes `lfphys-work/rb1/f1/final.md`), on the working tree of 2026-12-15
(HEAD 63f6e46 plus the uncommitted files listed in «Environment»):

* `lfphys/lfphys/core/quantum/schrodinger_nd.py` — the diff against `e/orig` (profiles, `DrivenHamiltonian`, the driven
  split operator with knots that split a step, `chebyshev_midpoint`, the current/flux/energy with `t=`,
  `state()`/`set_state()`), and F1's docstrings (the two routes close the periodic window differently);
* `lfphys/lfphys/core/quantum/run_family.py` (new); `lfphys/lfphys/theories/interpretations/bohm.py` (the diff);
  `lfphys/lfphys/theories/approx/ab_line_integral.py` (new);
* tests `test_schrodinger_nd_driven.py`, `test_bohm_driven.py`, `test_run_family.py`, `test_ab_line_integral.py`, F1's
  two tests in `test_schrodinger_nd.py`, `test_codes.py` (`quantum.bad_profile`), the new `ru.json` entries.

Against: the RB1 design `lfphys/sources/explore_RB1_2026-12-14_design.md` §1.3–§1.8, §4 and Appendix B (no paper
was fetched for this review: the literal readings are checked against the design's own table §1.1 and the prototype
`explore_RB1_2026-12-14/r01_analyse.py`, which the design built them from).

## Summary

| # | severity | where | finding |
|---|---|---|---|
| E1-1 | error | `ab_line_integral.reading("no_change")` | ignores `t_emit`: a flux changed before the emission (static through the whole flight) gives F = 0 for a switch on and 1 for a switch off; the reading (and its prototype) give 1 and 0; the world's planned points at −4 and −2 d/v are such points |
| E1-2 | error | `ab_line_integral` `path_phase`/`shift`/`pattern` (`bench_paths`) | no emission time: a change before the emission is weighted by the paths' winding before the source existed: F = 0.9604 / 0.9220 instead of 1 at the world's planned −4 d/v (σz 2.5, 5) and −2 d/v (σz 2.5) points — a spurious deficit 3–6 × the TDSE − LI departure the world is to show |
| E1-3 | should-fix | `bohm.advance_ensemble` with a `DrivenHamiltonian` | a sudden switch inside a guidance interval: the Dormand–Prince step straddling the velocity's jump is accepted with an error its 5(4) estimate misses: 2.7–3.4×10⁻⁵ at every dt (no convergence), against 3×10⁻⁷ when the interval is split at the switch |
| E1-4 | should-fix | `run_family.common_end` | t_end = factor × the absolute time, not 1.1 × the duration from the start: the same family from t0 = 0, 40, −3 gets margins 4.06, 8.06, 3.76 (design: 4.06 each) |
| E1-5 | should-fix | `bohm` / r12's `_bohm` (the world's base) | `advance_ensemble(…, H=op.H)` with a driven operator silently guides with A frozen at the interval's end (first order); r12's viz passes `self.prop.H` today: a refusal instead of a silent error |
| E1-6 | should-fix | `ab_line_integral.ABOUT["conflicts"]` (user text, EN/RU) | states as fact what the design §1.8 lists as «not yet attributed» (diffraction, channel transit, speed spread) |
| E1-7 | nit | `ab_line_integral._phi_integral`, docstrings, E's notes | the tail's error «~ v ε²/(ω h)» is wrong for profiles slow against the passage: measured up to 6.4×10⁻⁵ of the amplitude (ω d/2v ≤ 10⁻⁵), not ≤ 1.2×10⁻⁸ |
| E1-8 | nit | `SplitOperator.state()` | carries no fingerprint of the Hamiltonian / drive: a restore into a member with another schedule continues silently |
| E1-9 | nit | `SplitOperator.rebuild(drive=…)` | a wrong message for a non-driven argument; no check that the drive is on the operator's grid |
| E1-10 | nit | `test_ab_line_integral.test_far_switches_and_pulses` | compares with the 4-digit 4.258×10⁻⁵ to 10⁻⁸ (passes by 10⁻¹⁰): tests the rounding, not the formula |
| E1-11 | nit | tests | missing: a break of a V term inside a step against composed static operators; a switch inside a Bohm interval; any change before the emission (E1-1, E1-2) |
| E1-12 | nit | `ab_line_integral` docstring | the phase drops sign(q) without saying so |

**Counts: 2 errors, 4 should-fix, 6 nits.** Verified and correct (no finding): the minimal coupling and its
conventions, the induced field, the gauge transformation with −qΛ̇ in V, the midpoint rule's order and the exact
switch time (a knot splits the step), the current j = Re(ψ†(p − qA)ψ)/m, Bohm's A at every stage's time, the
Lorentzian and the corrected d/(2πD) (the design's d/(πD) is wrong, independently confirmed), C4's bit-identical
resume, layer placement, i18n completeness, and — on r12's own runs, two processes, HEAD vs step E — the static paths
bit for bit (§«Verified»).

## Environment

Docker image `lfphys-viz` (CPU, `LFPHYS_NO_GPU=1`, `OMP_NUM_THREADS=1`), cpuset 8–11, `--memory 8g`, containers
`lf-rb1-re1-*`; the repository read-only from two snapshots outside it: `snap/` = `git archive HEAD` (63f6e46) plus
every uncommitted file of 2026-12-15 14:20 (`codes.py`, `schrodinger_nd.py`, `ru.json`, `bohm.py`, `test_codes.py`,
`test_schrodinger_nd.py`, r12's README/README.ru/test, and the new `run_family.py`, `ab_line_integral.py`,
`test_ab_line_integral.py`, `test_bohm_driven.py`, `test_bohm_mark_axis.py`, `test_run_family.py`,
`test_schrodinger_nd_driven.py`), and `head/` = `git archive HEAD` alone. Runner: `scripts/run.sh`. Every number
below is from `out/`. Heavy runs under the shared lock (`flock …/ex4/heavy.lock`).

| script | output | what |
|---|---|---|
| `scripts/checks_li.py` | `out/checks_li.txt` | L1–L6: the switch deficit by geometry, the Lorentzian by `quad`, the literal readings and the line integral for a change before the emission, the bench paths against the geometric winding, slow sinusoids |
| `scripts/checks_bohm_switch.py` | `out/checks_bohm_switch.txt` | B1: Bohm trajectories against the closed form with a sudden switch on / inside a guidance interval |
| `scripts/checks_bohm_switch_diag.py` | `out/checks_bohm_switch_diag.txt` | B1's diagnosis: tolerances, max_sub, the interval split at the switch |
| `scripts/checks_run_family.py` | `out/checks_run_family.txt` | F1: `common_end` with members starting at t0 = 0, 40, −3 |
| `scripts/checks_v_break.py` | `out/checks_v_break.txt` | V1: a V term's breaks inside steps against composed static operators (scalar, spinor, absorbers) |
| `scripts/r12_static_same.py`, `scripts/r12_static_same.sh` | `out/r12_static_same.txt` | S1: r12's runs (presets ab, mark90, narrow; small geometry) with HEAD's engine and with step E's, two processes, compared bit for bit |
| `scripts/run.sh` + pytest | `out/tests_new.txt` | the new tests, F1's two tests, `test_codes`, `test_i18n_engine`, `test_layers` |

---

## Findings

### E1-1 [error] `reading("no_change")` ignores the emission time

**Where.** `lfphys/lfphys/theories/approx/ab_line_integral.py`, `reading()`: `if name == "no_change": val = p.before`
(also `readings_pattern`, which passes `t_emit` but `no_change` never uses it).

**What the reading is.** The design's table §1.1: Singleton & Vagenas / Macdougall & Singleton give **1 in regime (i)**
and 0 in (ii), (iii); the prototype the design computed it with (`explore_RB1_2026-12-14/r01_analyse.py`, docstring):
«SV/MS …: only the flux static before any change: **F = 0 for a flux switched on after the emission**». The flux that
counts is the one static during the flight.

**Evidence** (`out/checks_li.txt`, L3; t_emit = 0, t_arr = 9, s₁ = 0.25):

```
t_s = -1.20: no_change 0.0000, detection 1.0000, emission 1.0000, flight_average 1.0000
switch OFF at -1.2 (no flux during the flight): no_change 1.0000, detection 0.0000, emission 0.0000, flight_average 0.0000
```

A flux switched on before the emission is static through the whole flight: every reading must give the static shift,
F = 1 (the other three do); `no_change` gives 0. Switched off before the emission (no flux during the flight) it gives
1. **The world's planned points hit this:** with r12's source (z_src = −(4.5σz + w/2 + 1), the packet prepared at t = 0,
t_p = −z_src/v), (t_s − t_p) v/d = −4 is before the emission for σz = 2.5 and 5, and −2 for σz = 2.5 (L5: t_s = −2.98,
−1.19, −0.44). On the «Switch time» screen the SV/MS curve would show 0 there and «exclude» the reading where it agrees
with the run.

Also (fidelity, should-fix level): the label «no time-dependent shift» is Macdougall & Singleton 2014's regime (iv)
(«no time dependence at all»); the design's table gives Singleton & Vagenas 2013 «follows Φ(t) when slow» in (iv).
For a slow sinusoid `no_change` returns the offset for both, citing 2013 for what 2013 does not say.

**Fix.** `no_change` = the static flux the particle starts in: the value of the profile's last constant stretch that
contains t_emit or ends there (a switch, ramp or pulse completed before the emission: its value then, right-continuous
as the run prepares the packet; a change after the emission: the value before it, as now); for a profile still
varying at t_emit (a sinusoid running, a ramp in progress) its static part as now (`before`; a sinusoid's offset) —
MS 2014's regime (iv); cite SV 2013 there only with the design's caveat, or split the reading. For step-like profiles
this makes `no_change` equal to `emission`, as the design's computed table §1.3 has it (its SV/MS and Gao columns are
identical). Tests: a switch on and off before the emission (expected 1 and 0), at the emission (1).

### E1-2 [error] The line integral has no emission time: a change before the emission is counted on paths the particle never ran

**Where.** `ab_line_integral.path_phase`, `line_integral_phase`, `shift`, `pattern`, `bench_paths` (each path an
incoming ray from z = −∞), likewise `shift_straight` (straight paths through the whole flight). Step E's usage notes
for the world: `li = LI.pattern(sched, t_bins, w_bins, LI.bench_paths(d, L), v0, s1)` with `sched = S.switch(t_p + dts,
0.0, s1)`.

**Physics.** The run prepares the packet at t = 0 *in the flux of that time* (`psi … * exp(1j * s0 * A1.gauge(…))`,
`s0 = sched(0.0)`): a flux changed before the emission is a static flux for the run, F_TDSE = the static value. To first
order the same holds: every point of the real path (source → detector) is passed after the emission, all at s(t_emit),
and the winding difference of two paths from one source is the whole 2π. The module instead takes every point of the
ray at the time the particle *would have* passed it had it flown since −∞, so a switch before the emission still
leaves the deficit d/(2πD), D the distance «flown» since the switch.

**Evidence** (`out/checks_li.txt`, L3, L5; d = 8, L = 30, v = 2π, w = 2, the detection on the axis):

```
sigma_z  2.5: … (t_s - t_p) v/d = -4: t_s =  -2.984 (BEFORE the emission …); module F = 0.96042, spurious deficit 0.0396
sigma_z  2.5: … (t_s - t_p) v/d = -2: t_s =  -0.438 (BEFORE the emission …); module F = 0.92202, spurious deficit 0.0780
sigma_z  5.0: … (t_s - t_p) v/d = -4: t_s =  -1.194 (BEFORE the emission …); module F = 0.96042, spurious deficit 0.0396
line integral (bench paths), switch at -1.2, arrival 9: F = 0.962530
```

The design's computed points (§1.3: t_s − t_p ≥ −3.0, i.e. t_s ≥ 0.9 > 0) never met this; the world's axis of §1.7
(down to −4 d/v) does, for 3 of its 33 (σz, switch time) pairs, each at both fluxes (σz 2.5: −4, −2; σz 5: −4). The spurious deficits (0.040, 0.078) are 3–6 times
the TDSE − LI departure the world is to show as its one number «beyond the formulas» (−0.012 at d = 8λ, §1.3): the
reference curve would invent a disagreement exactly where the run is the static one.

**Fix.** Give the line integral the emission time: `t_emit` in `path_phase` … `pattern` (and `shift_straight`), the
profile evaluated at max(t, t_emit) (a small `Clamped(p, t_emit)` profile: knots of p after t_emit, value p(t_emit)
before it; or cut each path at its point at t_emit and close it at the source). A test: any change before the emission
gives F = s(t_emit)/s_ref exactly; a change after it gives today's result (to round-off: only a knot at t_emit is
added).

### E1-3 [should-fix] Bohm guidance across a sudden switch inside an interval: the error control fails at the jump

**Where.** `lfphys/lfphys/theories/interpretations/bohm.py`, `advance_ensemble(…, H=D, t0=…)`: the stages take A at
their own times (correct), but nothing stops a Dormand–Prince sub-step from straddling a profile's break, where the
guidance velocity jumps by −qΔA/m. The 5(4) error estimate of a step whose right-hand side is discontinuous can be
small while the 5th-order solution is not: such a step is accepted.

**Evidence.** Closed form (as step E's own test, `test_trajectories_in_a_uniform_vector_potential…`, but with a
sudden switch): a uniform A = 1.5·switch(t_s) e_x on a free Gaussian; the trajectories are the free ones moved by
−(q/m)·1.5·(T − t_s). The split operator itself is exact here (the knot splits its step: density 5.7×10⁻¹⁴ …
2.3×10⁻¹³ of the peak off the closed form). Trajectories, max | mean error over 200 particles (`out/checks_bohm_switch.txt`):

| dt (interval 2 dt) | t_s on an interval boundary | t_s at 0.37 of an interval | t_s on the middle snapshot |
|---|---|---|---|
| 0.01 | 2.0×10⁻⁶ | 3.0×10⁻⁵ | 3.4×10⁻⁵ |
| 0.005 | 5.5×10⁻⁷ | 2.8×10⁻⁵ | 2.9×10⁻⁵ |
| 0.0025 | 3.2×10⁻⁷ | 2.7×10⁻⁵ | 2.6×10⁻⁵ |

Inside an interval the error does not fall with dt. Diagnosis (`out/checks_bohm_switch_diag.txt`, dt 0.005, t_s at
0.37): defaults 2.8×10⁻⁵; rtol 10⁻⁸, atol 10⁻¹⁰: 1.3×10⁻⁶; plus max_sub 65 536: 3.7×10⁻⁷; the interval split at the
switch (each piece its own three snapshots), defaults: **3.8×10⁻⁷**. So it is the integrator straddling the jump, not
the quadratic interpolation of ψ in time across the kink (for this case). The error, ~3×10⁻⁵ λ, is ~70 × the
step's own tolerance (rtol 10⁻⁵ of a displacement 0.04): small against what the world draws, but the world's main Watch
recording (`quantum_switched`, a whole quantum switched as the packet crosses the slits) is exactly this case and
the module's docstring promises the error control covers the time integration.

**Fix.** With a `DrivenHamiltonian`, take its breaks (and knots) inside (t0, t0 + h) as fractions f_k = (k − t0)/h and
clip every particle's sub-step at the next one (`ha = min(ha, f_k − s)` while s < f_k), so no step straddles a jump;
the stage at the knot itself then belongs to the step after it (right-continuous), as the wave's. Test: the closed
form above with t_s inside an interval, error ≤ the boundary case's ×3 and falling with dt.

### E1-4 [should-fix] `common_end`: the margin is a fraction of the absolute time, not of the run's duration

**Where.** `lfphys/lfphys/core/quantum/run_family.py`, `common_end`: `t_end = factor * max([i["t_tol"] …] + [0.0])`.
The design (§4 C4): «1.1 × the slowest member's time to norm < tol» — a duration from the start.

**Evidence** (`out/checks_run_family.txt`; the same two static runs, only the clock's origin differs):

```
t0 =   +0.0: slowest t_tol =   40.600 (duration 40.600), t_end =   44.660, margin after the slowest =  +4.060 (design: … 4.060)
t0 =  +40.0: slowest t_tol =   80.600 (duration 40.600), t_end =   88.660, margin after the slowest =  +8.060 (design: … 4.060)
t0 =   -3.0: slowest t_tol =   37.600 (duration 40.600), t_end =   41.360, margin after the slowest =  +3.760 (design: … 4.060)
```

and with every t_tol < 0 the `+ [0.0]` sets t_end = 0, whatever the durations. R01 as planned (t0 = 0 at the packet's
preparation) is not affected; members built with `SplitOperator(…, t0=…)` (which step E added), clocks set with
`op.t = …`, and R02's continuations (design §4: «R02's base against its continuations») are.

**Fix.** t_start = the family's common start (the members' `t` on entry; refuse unequal starts or take the earliest),
t_end = t_start + factor (max t_tol − t_start); say so in the module docstring and test it with t0 ≠ 0.

### E1-5 [should-fix] A driven operator's `H` passed to the guidance freezes A silently

**Where.** `SplitOperator.H` is now a property: a driven operator returns `drive.at(t)`, a `_FrozenHamiltonian` (a
static `Hamiltonian` with A at the operator's present time). `bohm.advance_ensemble(g, snaps, X, h, op.H)` accepts it
and guides the whole interval with A at its end. Step E's notes point (2) warns the world, but r12's viz — the world's
base — does exactly this (`visualizations/r12_double_slit_2d/viz.py` lines 557 and 595: `self.prop.H`). Step E's own
test measures the cost: A frozen at the interval's start errs at first order (4.3×10⁻³ at dt 0.01 vs 4.6×10⁻⁶).

**Fix.** In `bohm._A_points` (or at the top of `advance_ensemble`/`velocity_nd`), refuse a `_FrozenHamiltonian` whose
drive varies or has a knot over [t0, t0 + h] (it carries `.drive`), with a message naming `D, t0=`; or accept it only
with `t0` and use its `.drive`. A one-line test.

### E1-6 [should-fix] An unattributed departure stated as fact in user-facing text

**Where.** `ab_line_integral.ABOUT["conflicts"][0]` (EN and its `ru.json` entry): «it departs from the line integral by
diffraction at the slits, the transit through the slits' channels and the packet's spread of speeds — measured by the
world against its own runs». The design §1.8: «[neutral] The TDSE − LI departure at d ≤ 8λ (0.01–0.04) is **not yet
attributed** (channel transit, speed spread, finite d/λ)»; `AGENTS.md` rule 11 and the owner's Q3 (2026-12-15: every
claim a hypothesis).

**Fix.** «… departs from the line integral by a few per cent at d ≤ 8λ (design §1.3), not yet attributed (candidates:
diffraction at the slits, the transit through the channels, the speed spread; STATUS …)», in EN and RU.

### E1-7 [nit] The tail's error bound is wrong for slow profiles

**Where.** `ab_line_integral` module docstring («an error of order v eps^2 / (omega h) of its amplitude»),
`_phi_integral`, step E's notes («measured ≤ 1.2×10⁻⁸»), `test_a_sinusoid_is_followed…`'s docstring.

**Evidence** (`out/checks_li.txt`, L6; max over 8 phases of |F − e^{−ωd/2v} sin(ωt_p + φ)|):

```
omega d/2v = 1e-01: 5.179e-08    1e-03: 2.320e-06    1e-04: 5.374e-06    1e-05: 5.398e-05    1e-07: 6.356e-05
```

The bound ε²/(ωh/v) holds where the profile oscillates many times in the tail (ω h/(vε) ≫ 1); for a profile slow
against the passage the tail's error is ~ε of its amplitude (6×10⁻⁵ at ε = 10⁻⁴). The tests use ω d/2v ≥ 0.32 only.
Harmless for the world's numbers (a 1 GHz drive at the biprism: ω d/2v = 8×10⁻⁴, error ~2×10⁻⁶), but the stated bound
is wrong by orders of magnitude in that regime. **Fix:** state min(ε, ε²v/(ωh)), or take ε ≤ 0.1·ωh/v when that is
smaller (the tail then starts many periods out; few extra panels), and add a slow case to the test.

### E1-8 [nit] `state()` does not identify the Hamiltonian

`SplitOperator.state()` holds `t0`, `n`, `acc`; `set_state()` into an operator with another drive (a member rebuilt
without a live `rebuild(drive=…)` that happened before the checkpoint, or a wrong family member) continues silently.
`run_family` restores into the same objects, so C4 is not affected today. **Fix:** store a fingerprint (the drive's
profiles' `params()`, dt, the grid's shape and step) and refuse a mismatch in `set_state`.

### E1-9 [nit] `rebuild(drive=…)` checks

`rebuild(drive=x)` with x not a `DrivenHamiltonian` raises «a driven Hamiltonian is built on a static Hamiltonian»
(the message of the other case); a drive on another grid (`drive.grid is not self.grid`) is not refused and fails later
in a broadcast. **Fix:** own message; refuse another grid.

### E1-10 [nit] A test against a rounded number

`test_far_switches_and_pulses`: `abs(1 - F - 4.258e-5) < 1e-8`; the exact 1 − F = arctan(Th/1 ns)/π = 4.25899×10⁻⁵, so
the assertion passes by 10⁻¹⁰ and cannot see an error below 2×10⁻⁴ relative. **Fix:** compare with
`math.atan(Th / 1e-9) / math.pi` to 10⁻¹⁴ (keep 4.258×10⁻⁵ of `r01_scales.txt` in a comment or a 4-digit check).

### E1-11 [nit] Missing tests

(a) a break of a V term (a rectangular pulse) inside a step against static operators of the two lengths composed (only
A's knot is tested bit for bit; V's breaks are exercised only by the norm test). The behaviour is right — check V1
(`scripts/checks_v_break.py`, `out/checks_v_break.txt`): a pulse of a potential bump with ends at 0.3 of step 11 and
0.8 of step 26, absorbers on, scalar and spinor: the wave bit for bit equal to the seven static pieces composed, the
absorbed record to 6×10⁻²⁵ (summation order) — so it only needs to become a test; (b) a switch inside a Bohm interval
(E1-3); (c) any change before the emission for the line integral and the readings (E1-1, E1-2).

### E1-12 [nit] The sign of q in the line integral's docstring

`ab_line_integral` docstring: «(q/hbar)[∫₁A·dr − ∫₂A·dr] … so phase = ∫₁ s dθ − ∫₂ s dθ» drops sign(q) (Φ₀ = h/|q|
gives sign(q)·s dθ); F is a ratio and unaffected — say so. (Checked in passing: `Profile` arithmetic accepts Python and
NumPy scalars alike, `np.int64(2) * p` included.)

---

## Verified (no finding)

* [useful] **Minimal coupling and conventions.** X_i = e^{iqχ_i/ħ} e^{−iτp_i²/2mħ} e^{−iqχ_i/ħ} implements (p_i − qA_i)
  (e^{iqχ} p e^{−iqχ} = p − q∂χ), as the static operator; the driven operator forms χ = χ₀ + Σ s_k χ_k (the line
  integral is linear in A), with A vanishing the free kinetic factor over all axes; nothing else of the scheme changed.
* [useful] **The induced field.** A changed between steps changes the kinetic momentum, not ψ: the kick −qΔA of
  E = −∂A/∂t. Checked independently with a sudden switch inside a step (`out/checks_bohm_switch.txt`, «the wave»): a
  free packet in a uniform A switched at 0.74 of a step lands at −(q/m)·a·(T − t_s) to 5.7×10⁻¹⁴ … 2.3×10⁻¹³ of the
  peak density, i.e. the switch acts at its exact time (a misplacement δt would show as a·δt).
* [useful] **Gauge transformation.** ψ' = e^{iqgΛ/ħ}ψ solves the equation with A + g∇Λ and V − qġΛ (derived; the test's
  V term −2cos 2t Λ for g = sin 2t, q = 1, is −qġΛ). Its dt² convergence (step E: 1.84, 0.461, 0.115 ×10⁻⁵) also rules
  out a sign error of the V term (O(1)) and a V frozen at the step's start (first order).
* [useful] **The midpoint rule and the knots.** Each step (or each part of a split step) is the Strang step of H at its
  midpoint: second order; a knot splits the step, a knot within 10⁻⁹ dt of a boundary is on it. The tests' ratios
  (4.00, 4.01; Chebyshev midpoint 4.02, 4.01 with the wave off the faces as F1 requires) are sound evidence:
  successive differences and a Richardson-extrapolated second route.
* [useful] **The current.** j = (ħ/m) Im(ψ*∇ψ) − (q/m)A|ψ|² = Re(ψ†(p − qA)ψ)/m with A at the time asked;
  `SplitOperator.flux` at the operator's time, right-continuous at a switch (ψ continuous, j jumps by −(q/m)ΔA|ψ|²).
* [useful] **Bohm.** Every stage evaluates A at t0 + f h with its own per-particle fraction f (also the FSAL stage);
  the static path is unchanged (step E's `static_same` and S1 below).
* [useful] **The design's formula.** For two paths at ±d/2 the winding still to come at a switch a distance D before
  the passage is 2(π/2 + arctan(2D/d)) of 2π: 1 − F = arctan(d/2D)/π ≈ d/(2πD); after the passage F = d/(2πD)
  (`out/checks_li.txt` L1: 1.5902×10⁻² at D = 10d, d/(2πD) 1.5915×10⁻², the design's d/(πD) 3.18×10⁻²). **The
  design's §1.3 («d/(πD)», «d/(πz)») and §1.4 item 1 («to within d/(πD) — 4×10⁻⁵») are off by 2 in the formula;
  its number 4.26×10⁻⁵ is d/(2πD)** — step E's [error in earlier] is confirmed.
* [useful] **The line integral itself** (for changes after the emission): the Lorentzian by `quad` (normalisation 1 to
  4×10⁻¹⁵, half-width d/2v, switches at t_p − 3, t_p, t_p + 0.75 equal to 10⁻¹⁵), the bench paths against the
  geometric winding still to come (L4, five switch times, ≤ 3.3×10⁻¹⁶).
* [useful] **C4's resume.** A resumed member is the uninterrupted run bit for bit (step E's test, which also restores
  into a fresh member); the operator's state is complete for that (`t0`, `n` — not t, which would round differently —,
  `acc`; the driven factors rebuilt from the profiles' values deterministically).
* [useful] **Static paths unchanged — r12's own runs, two processes** (S1, `out/r12_static_same.txt`): r12 through
  its test harness, small test geometry, presets `ab` (a static tube: gauge phases, the current with A, Bohm with A;
  run to its end, τ 7.09), `mark90` (a spinor) and `narrow` (to τ 6.99), once with the engine of HEAD 63f6e46 and once
  with step E's, in separate containers: the wave, the absorbed record, the screen's time-integrated current, the 300
  Bohm positions and every check's value — **all 18 arrays bit for bit equal**. (The script's live flux change came
  after `ab` had ended and took no steps; `rebuild` with steps is covered by step E's `static_same.py` and the
  driven tests.) The two saved runs (8.9 MB) are not kept in the repository; the script recreates them.
* [neutral] **Tolerances vs round-off / CI.** The bit-for-bit tests compare two computations made of the same
  operations on the same machine (same factor expressions, `1.0 * x` and the power-of-two flux factors exact), so they
  hold on any CPU; the order tests assert ratios in [3.6, 4.4] (measured 4.00–4.02); the closed-form bounds sit 2.6–400×
  above the measured values; nothing is tuned to a round-off level. F1's tests likewise (8.1×10⁻⁶ < 3×10⁻⁵ etc.).
* [neutral] **Layers.** `core.quantum.run_family` (core, numerics: no physics, imports only the core integrator) and
  `theories.approx.ab_line_integral` (theories, approximation, its conflict with the exact TDSE stated) fit
  `lfphys/LAYERS.md`; `bohm` stays an interpretation. LAYERS.md itself is not yet updated (step E's text is in its notes
  for the integrator).
* [neutral] **i18n.** Every new `T(…)` (ABOUT texts, refusals, the readings' labels) has its `ru.json` entry
  (`test_i18n_engine` passes, below); the Russian reads correctly; citations stay untranslated as elsewhere.
* [neutral] **F1's docstrings and tests**: the two closures (χ_i from the first sample jumps at the wrap; the
  spectral (p − qA)² keeps the holonomy) are described correctly; the tests check the split against the expansion of
  its own operator at dt², the operators on bulk vs face packets, and the open-plane reference — what they claim.
* [neutral] Not checked: the driven operator's GPU path (written with `xp` throughout; not run, as in step E).

## Test run (`out/tests_new.txt`)

`test_schrodinger_nd_driven.py`, `test_bohm_driven.py`, `test_run_family.py`, `test_ab_line_integral.py`,
`test_codes.py`, `test_i18n_engine.py`, `test_layers.py` and F1's two tests in `test_schrodinger_nd.py`, on the snapshot
(Docker, CPU, cpuset 8–11, one thread): **484 passed** in 124 s (the slowest: Bohm equivariance 33 s, the two C4 tests
15 s and 12 s). They pass; the findings above are about what they do not cover (E1-1 … E1-4, E1-11) and one assertion's
form (E1-10).
