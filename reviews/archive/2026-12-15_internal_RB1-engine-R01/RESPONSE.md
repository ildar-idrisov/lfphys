# Response to internal review R-E1: the engine for R01 (A(t), V(t), the current with A(t), the common end time, Bohm with A(t), the line-integral reference)

**Processed 2026-12-15** by step P-E1 of the RB1 build, which wrote neither the review nor the code it reviews
(`reviews/README.md`, `AGENTS.md` §3 rule 6). The review text and its scripts are kept as delivered; the processing's
checks are in `response_checks/` (scripts with `--help`, their outputs). Paths below are from the repository root;
«engine» is `lfphys/lfphys/`. Status tags as `AGENTS.md` §3 rule 11: [useful] / [neutral] / [weakens] /
[error in earlier]. The integrator's direction during the processing (E1-4): members of a family may enter
`common_end` at different times on purpose (R01's world branches each switched run from the no-flux run's state at
the last step boundary before its switch); unequal starts are not refused, each member may declare its start, and
R01's numbers with t0 = 0 must not change.

## How it was checked

- Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), run as the user, cpuset 8–11, `--memory 8g`, containers
  `lf-rb1-pe1-*` stopped by name; the long runs under the shared heavy lock with its gate; no request carrying a
  personal identifier.
- The review's own scripts, unchanged, re-run on the processed tree (outputs `response_checks/*_after.txt`):
  `checks_li.py`, `checks_bohm_switch.py`, `checks_bohm_switch_diag.py`, `checks_run_family.py`, `checks_v_break.py`.
  Note: `checks_li.py` L5 calls the line integral without an emission time (it shows the module's behaviour for a
  source that has existed forever, unchanged by design); the emission time's effect is in `response_checks/probe_li.py`
  (`probe_li.txt`).
- The new and changed tests: `test_ab_line_integral.py` 26 passed, `test_run_family.py` 4, `test_bohm_driven.py` 4,
  `test_schrodinger_nd_driven.py` 14, `test_codes.py` 15, `test_i18n_engine.py`, `test_layers.py`, `test_licences.py`,
  `test_boundary.py` 473 (in Docker, on the live tree).
- Under the heavy lock (15:45–16:43), on a snapshot of HEAD 63f6e46 plus every uncommitted file of 15:10 except the
  world `r01_ab_switch_2d` being built and `news.json` (`response_checks/tests_summary.txt`):
  - **the whole `lfphys/tests`: 3834 passed, 23 skipped**, 4 warnings (the pre-existing quadrature warnings), 39:10;
    step E's run had 3822 passed, the 12 more are this processing's tests;
  - **r12's and r13's tests: 47 passed, 2 skipped** (14:53), as in step E's run;
  - **r12's own runs, the review's S1 unchanged** (`scripts/r12_static_same.py`; presets `ab`, `mark90`, `narrow`, two
    processes, HEAD's engine against the processed one): **all 18 arrays bit for bit equal** (the wave, the absorbed
    record, the screen's time-integrated current, the 300 Bohm positions, every check's value;
    `response_checks/r12_static_same.txt`). r12 and r13 use only the static paths, whose arithmetic this processing
    did not change.

## Findings

| ID | sev. | decision | files | verified by |
|---|---|---|---|---|
| E1-1 | error | fixed [error in earlier]: "no_change" is the static flux the particle starts in; the citation of Singleton & Vagenas 2013 restricted to what it says (checked against the paper's text) | engine `theories/approx/ab_line_integral.py` (`static_part`, `reading`, `READINGS`, docstring), `locales/ru.json` | `test_the_readings_for_a_change_before_or_at_the_emission`; `checks_li_after.txt` L3 |
| E1-2 | error | fixed [error in earlier]: an emission time `t_emit` in the line integral, the profile taken at max(t, t_emit) | engine `ab_line_integral.py` (`_FromEmission`, `path_phase`, `line_integral_phase`, `shift`, `shift_straight`, `pattern`), `ru.json` (validity) | `test_a_change_before_the_emission_is_a_static_flux`; `probe_li.txt` |
| E1-3 | should-fix | fixed: no Runge–Kutta sub-step straddles a knot of the drive; the stages at a sub-step's end take A just before it | engine `theories/interpretations/bohm.py` (`advance_ensemble`) | `test_a_sudden_switch_inside_a_guidance_interval_converges_as_on_a_boundary`; `checks_bohm_switch_after.txt`, `checks_bohm_switch_diag_after.txt`, `probe_equiv.txt` |
| E1-4 | should-fix | fixed: t_end = t_start + factor (max t_tol − t_start), t_start the family's start (with the integrator's direction) | engine `core/quantum/run_family.py` (`start_of`, `WaveRun.t_start`, `common_end`), `ru.json` | `test_the_margin_is_a_tenth_of_the_duration_whatever_the_clock`, `test_members_that_enter_later_keep_the_familys_start`; `checks_run_family_after.txt` |
| E1-5 | should-fix | fixed: a driven operator's `H` is refused by `advance_ensemble` while the drive changes, code `quantum.frozen_drive` | engine `bohm.py` (`_refuse_frozen`), `core/quantum/schrodinger_nd.py` (`DrivenHamiltonian.time_dependent`), `codes.py`, `ru.json` | `test_frozen_drive_and_state_mismatch_codes`, `test_trajectories_in_a_uniform_vector_potential_are_the_free_ones_moved`; r12's and r13's tests and runs (above) |
| E1-6 | should-fix | fixed [error in earlier]: the departure stated with its size and «not yet attributed», EN and RU | engine `ab_line_integral.py` (`ABOUT["conflicts"]`), `ru.json` | `test_i18n_engine.py`; text below |
| E1-7 | nit | fixed [error in earlier]: the tail's eps ≤ 10⁻³ ω h/v; the bound stated as measured | engine `ab_line_integral.py` (`_phi_integral`, `TAIL_PHASE`, docstring) | `test_a_sinusoid_is_followed_with_the_lorentzians_factor` (4 slow cases added); `checks_li_after.txt` L6 |
| E1-8 | nit | partly fixed: the state carries the operator's frame and `set_state` refuses a mismatch (code `quantum.state_mismatch`); the schedule is deliberately not part of it (reason below) | engine `schrodinger_nd.py` (`state`, `set_state`, `_frame`), `codes.py`, `ru.json` | `test_a_saved_state_is_checked_against_the_frame_and_a_run_can_branch`, `test_frozen_drive_and_state_mismatch_codes` |
| E1-9 | nit | fixed: own message for a non-driven argument; a drive on another lattice refused (an equal grid object accepted) | engine `schrodinger_nd.py` (`rebuild`, `same_grid`), `ru.json` | `test_a_saved_state_is_checked_against_the_frame_and_a_run_can_branch` |
| E1-10 | nit | fixed: compared with arctan(Th/1 ns)/π to 10⁻¹⁴; the 4-digit number kept as a loose check | `lfphys/tests/test_ab_line_integral.py` | the test |
| E1-11 | nit | fixed: (a) a V term's breaks inside steps, (b) a switch inside a Bohm interval, (c) changes before the emission — each a test | `test_schrodinger_nd_driven.py`, `test_bohm_driven.py`, `test_ab_line_integral.py` | the tests |
| E1-12 | nit | fixed: the docstring states sign(q) and why F does not depend on it | engine `ab_line_integral.py` (module docstring) | — |

### E1-1 — "no_change" and the emission time [error in earlier]

- `reading("no_change", p, t_emit, …)` is now `static_part(p, t_emit)`: the value of the profile's constant stretch
  that contains the emission (right-continuous, so a change exactly at the emission counts, as the runs prepare their
  packet in the flux of t = 0); where the profile is still changing at the emission (a ramp in progress, a sin² pulse,
  a running sinusoid) the value of that part before its change (a sinusoid's offset), sums and multiples part by part.
  For switches and rectangular pulses it equals "emission", as the design's table §1.3 has it.
- Re-run of the review's L3 (`checks_li_after.txt`): a switch on at −1.2, −0.01 and 0.00 (emission at 0): all four
  readings 1.0000 (before: "no_change" 0.0000); a switch off at −1.2: all four 0.0000 (before: "no_change" 1.0000); a
  switch at +0.01 (after the emission): "no_change" 0, as before.
- The citation (fidelity): checked against the text of Singleton & Vagenas 2013 (arXiv:1305.1498, the copy D-R01
  downloaded for the design): for a change on the time scale of the flight «One would only have whatever static
  AB-phase shift existed before the start of any time variation of the magnetic flux»; for a change slow against the
  flight «then one will get the phase shift of the static situation since the electrons move through the field much
  faster than it changes so that the field is effectively static» — the flux of the moment, not the offset; and
  Macdougall & Singleton 2014 (arXiv:1312.1405): «the AB phase shift does not inherit the time dependence of the
  magnetic flux». This agrees with the design's table §1.1 (2013: follows Φ(t) when slow; 2014: no time dependence at
  all). The reading keeps one definition (its value for a profile changing at the emission is MS 2014's); its basis
  entry for SV 2013 now says «for a flux that changes on the time scale of the flight; for a change slow against the
  flight they give the shift of the flux of the moment, which this reading does not represent» (EN/RU). The label:
  «no time-dependent shift: only the static flux the particle starts in (before any change during its flight)».

### E1-2 — the line integral's emission time [error in earlier]

- `path_phase`, `line_integral_phase`, `shift`, `shift_straight` and `pattern` take `t_emit=None`; with a number the
  profile is taken at max(t, t_emit) (`_FromEmission`: constant before t_emit at its value then, right-continuous;
  knots: t_emit and the profile's knots after it). `None` keeps a source that has existed forever (the closed forms of
  the module's note). The validity text says so (EN/RU). **The world must pass `t_emit=0.0`** (its packet is prepared at
  t = 0 in the flux of that time).
- `probe_li.txt`: the review's three planned points before the emission (σz 2.5 at −4 and −2 d/v, σz 5 at −4) give
  F = 1.000000000000000 with `t_emit=0` (without it 0.96042, 0.92202, 0.96042, as the review found); a switch at
  −1.2, −10⁻⁹ or 0: F = 1 on, 0 off; every change after the emission gives the same F as without `t_emit` (difference
  0.0 at the six planned points after it; ≤ 10⁻¹³ in the test for switches, pulses, a sinusoid switched on and a sin²
  rise). A ramp in progress at the emission equals the ramp from its value then (10⁻¹² in the test).

### E1-3 — Bohm guidance across a switch

- `advance_ensemble` with a `DrivenHamiltonian` takes the drive's knots strictly inside (t0, t0 + h); a particle's
  sub-step that would reach its next knot ends exactly there; the stages at the end of every sub-step (c = 1: the
  fifth-order solution's sixth stage and the FSAL stage) take A at the time just before the sub-step's end
  (`nextafter`), and after a knot the next sub-step's first stage is recomputed with A at the knot itself
  (right-continuous, as the wave's step). A sub-step cut short by a knot does not shrink the next one. The static path
  (no drive) is the same arithmetic as before.
- `checks_bohm_switch_after.txt` (the review's script unchanged; max error over 200 trajectories, the closed form):

  | dt (interval 2 dt) | on an interval boundary | at 0.37 of an interval | on the middle snapshot |
  |---|---|---|---|
  | 0.01 | 1.2×10⁻⁶ (was 2.0×10⁻⁶) | 2.2×10⁻⁶ (was 3.0×10⁻⁵) | 6.5×10⁻⁶ (was 3.4×10⁻⁵) |
  | 0.005 | 8.1×10⁻⁸ (was 5.5×10⁻⁷) | 3.1×10⁻⁷ (was 2.8×10⁻⁵) | 1.4×10⁻⁶ (was 2.9×10⁻⁵) |
  | 0.0025 | 1.6×10⁻⁸ (was 3.2×10⁻⁷) | 6.6×10⁻⁸ (was 2.7×10⁻⁵) | 3.2×10⁻⁷ (was 2.6×10⁻⁵) |

  Every case now falls with dt (inside: ratios 7.2, 4.6; middle snapshot 4.8, 4.2), with 1–2 sub-steps per interval
  (was up to 18; 10 000–10 200 sub-steps in all at dt 0.01, was 11 700–13 400).
- [useful] The boundary case improved too: before, the last sub-step of the interval ending at the switch took A at
  t0 + h, which rounds onto or past the knot, so its end stages saw A after the switch (the error estimate then forced
  up to 18 sub-steps and the error fell slowly); the left limit fixes that.
- [neutral] What remains inside an interval (3.1×10⁻⁷ at dt 0.005, ×3.8 the boundary case) is the wave's quadratic
  interpolation in time through the three snapshots across the kink of ψ(t) at the switch: the review's diagnosis with
  the interval split at the switch (each piece its own snapshots) gives 8.1×10⁻⁸ (`checks_bohm_switch_diag_after.txt`),
  and tighter tolerances no longer change anything (the integrator is converged). It is second order in dt; a world that
  needs it smaller can put a snapshot at the switch.
- The equivariance scenario of `test_bohm_driven.py` (a flux ramped to a whole quantum during the passage) is
  unchanged: KS 0.0135, 0.0212, ⟨x⟩ −0.2759 against the wave's −0.2910, before and after; guidance time 18.3 s →
  17.9 s (`probe_equiv.txt`).

### E1-4 — the common end from the family's start

- `common_end` computes t_end = t_start + factor (max t_tol − t_start), t_start the earliest member's start
  (`start_of`): a member's `t_start` attribute if it has one; else its operator's `t0` (which `set_state` restores, so a
  run branched from another's state at a later step keeps that run's start — R01's world's members get t_start = 0 with
  no change on their side); else its time on entry. A declared start after the time on entry is refused; unequal
  starts are not (the integrator's direction). `WaveRun.t_start` is its operator's `t0`. The result carries
  `"t_start"` (family and per run). With t0 = 0 the expression is the old one bit for bit (0 + f (x − 0) = f x).
- `checks_run_family_after.txt`: t0 = 0, 40, −3 → margins 4.060, 4.060, 4.060 (were 4.06, 8.06, 3.76).
  `test_the_margin_is_a_tenth_of_the_duration_whatever_the_clock`: the same durations, margins and step counts from the
  three origins. `test_members_that_enter_later_keep_the_familys_start`: a switched run branched from the no-flux run at
  step 50, the no-flux run itself entering at step 53 and a duck-typed member (no operator) declaring t_start = 0 at step
  21 end at the unbranched family's t_end, every wave, absorbed record and plane flux bit for bit equal to it.

### E1-5 — a driven operator's `H` refused for an interval

- `DrivenHamiltonian.time_dependent` (any knot, or a profile that varies somewhere). `advance_ensemble` refuses a
  Hamiltonian that carries a time-dependent `drive` (a driven `SplitOperator`'s `H`, `drive.at(t)`), with or without
  `t0`, by a coded `ValueError` (`quantum.frozen_drive`) whose text names `advance_ensemble(…, D, t0=…)`; a drive with
  constant profiles only is accepted (its `H` is exact at every t). `velocity_nd` (one time) still accepts it.
- Callers: r12 (`viz.py` lines 557, 595) and every other caller in the repository pass a static `Hamiltonian` (the
  static `SplitOperator.H`), which is not affected: r12's and r13's tests pass and r12's runs are bit for bit HEAD's
  (above); R01's world passes the drive with `t0`. Step E's test that measured the frozen-A error now builds the static
  Hamiltonian with the A of `D.at(t0)` explicitly, and asserts the refusal.

### E1-6 — the departure is not attributed [error in earlier]

`ABOUT["conflicts"][0]` (EN; RU alike): «lfphys.core.quantum.schrodinger_nd with a flux that changes in time (the exact
time-dependent Schrödinger equation): on the RB1 design's double slit it departs from the line integral by 1–4 % of the
static shift at d = 8λ–4λ and by 0.2 % at d = 16λ (design §1.3); the cause is not yet attributed (candidates:
diffraction at the slits, the transit through the slits' channels, the packet's spread of speeds) — a hypothesis
until the world's own runs». The numbers are the design's (§1.3: −0.042, −0.012, −0.0016 at d = 4, 8, 16 λ for a switch
at the passage). The open item belongs in `STATUS.md` V57 (text for the integrator in the P-E1 notes).

### E1-7 — the tail's bound [error in earlier]

The far end of an infinite path where a varying profile takes its mean value is now eps = min(10⁻⁴, 10⁻³ ω h/v)
(ω = 1/the profile's time scale; a larger eps only where the panels would exceed `MAX_PANELS`): the tail starts at
least 10³ radians of the profile's phase out, its error ~eps² v/(ω h) of the amplitude, ≤ ~10⁻⁷. The module docstring
and the test's docstring say so (step E's «v ε²/(ω h)» with a fixed ε and «measured ≤ 1.2×10⁻⁸» were wrong for slow
profiles, as the review found; step E's notes are outside the repository and are superseded by this response).
`checks_li_after.txt` L6, ω d/2v = 10⁻¹, 10⁻³, 10⁻⁴, 10⁻⁵, 10⁻⁷: 5.2×10⁻⁸, 5.3×10⁻¹⁰, 5.3×10⁻¹¹, 5.3×10⁻¹², 5.2×10⁻¹⁴
(were 5.2×10⁻⁸, 2.3×10⁻⁶, 5.4×10⁻⁶, 5.4×10⁻⁵, 6.4×10⁻⁵); for ω d/2v ≥ 0.1 nothing changed. The test adds ω d/2v = 0.1,
10⁻³, 10⁻⁵, 10⁻⁷ (bound 10⁻⁷). Cost: ~2 ms a call for a slow sinusoid.

### E1-8 — the state's fingerprint: partly fixed

`state()` adds `"frame"`: the grid's shape, steps and centre, m, ħ, dt, scalar or spinor, and whether absorption is
recorded; `set_state` refuses a state whose frame differs (`quantum.state_mismatch`, the differing keys in
`exc.data["keys"]`), the failure the review describes as a silent continuation with another dt or grid. **Not
included, by design: the Hamiltonian and its schedule.** Continuing a state under another schedule is the branch R01's
world uses for its family (each switched run from the no-flux run's state before its first knot: the same as a live
`rebuild(drive=…)` there), tested bit for bit against the run made in one go; a check of the schedules' agreement up to
the state's time cannot be made from the restoring operator alone (it does not know the past schedule, and a live
`rebuild` changes it mid-run). The docstrings say that this agreement is the caller's. [neutral]

### E1-9 — `rebuild(drive=…)`

`rebuild(drive=x)` with x not a `DrivenHamiltonian`: «rebuild(drive=...) takes a DrivenHamiltonian»; a drive on another
lattice (`same_grid`: the same object, or equal shape, steps, centre, m and ħ): «the new drive is on another grid than
the operator»; a drive on an equal grid object is accepted. EN/RU.

### E1-10 — the far-switch test

`1 − F` is compared with `math.atan(Th / 1e-9) / math.pi` to 10⁻¹⁴ (passes); `r01_scales.txt`'s 4.258×10⁻⁵ (computed
there from the unrounded d/2v) stays as a check to 3×10⁻⁴ relative, since the test's Th = 0.1338 ps is rounded to four
digits (its exact deficit 4.25899×10⁻⁵).

### E1-11 — the missing tests

(a) `test_a_potential_pulse_inside_steps_splits_them` (the review's V1 as a test: scalar and spinor, absorbers, the
wave bit for bit, the record to 10⁻¹² relative, measured 6.2×10⁻²⁵ against 1.5×10⁻⁹); (b)
`test_a_sudden_switch_inside_a_guidance_interval_converges_as_on_a_boundary` (bounds 3×10⁻⁷, 10⁻⁶, 4×10⁻⁶ at dt 0.005 and
ratios > 3); (c) `test_a_change_before_the_emission_is_a_static_flux`, `test_the_readings_for_a_change_before_or_at_the_emission`.

### E1-12 — sign(q)

The module docstring: (q/ħ)∫A·dr = sign(q)∫s dθ with Φ₀ = h/|q|; the module returns the phase of a positive charge (a
negative one's is its negative) and F, a ratio of two phases of the same charge, does not depend on the sign.

## Documents and open items

- The module passports (docstrings, `ABOUT`, the Russian catalogue) are updated in the files above. `STATUS.md`,
  `lfphys/LAYERS.md` and `lfphys/README.md` are shared files the integrator writes in the same commit: their texts
  (step E's rows amended for the emission time and the family's start; `STATUS.md` V57 (e) with this processing's
  [error in earlier] items, and a new V57 (f) for the not yet attributed TDSE − line-integral departure of E1-6) were
  handed over with the processing.
- Open, tracked: V57 (f) [neutral] the departure's attribution (E1-6); [neutral] the remaining Bohm error inside an
  interval at a switch is the wave's interpolation in time (E1-3, second order); [neutral] the schedules' agreement
  across a branched state is the caller's (E1-8). Nothing is dropped.

## The API after the processing (for the world)

- `LI.path_phase(p, path, t_arr, v, centre=(0, 0), t_emit=None)`, `LI.line_integral_phase(p, paths, t_arr, v,
  centre=(0, 0), t_emit=None)`, `LI.shift(p, paths, t_arr, v, s_ref=1.0, centre=(0, 0), t_emit=None)`,
  `LI.shift_straight(p, t_p, d, v, s_ref=1.0, t_emit=None)`, `LI.pattern(p, t_arr, weights, paths, v, s_ref=1.0,
  centre=(0, 0), t_emit=None)`; `LI.static_part(p, t)`; `LI.reading` / `LI.readings_pattern` unchanged in signature
  ("no_change" now uses `t_emit`).
- `RF.common_end(...)` returns `"t_start"`; members may have `t_start`; `RF.start_of(run)`; `WaveRun.t_start`.
- `bohm.advance_ensemble(..., D, t0=...)` as before; a driven `op.H` raises `quantum.frozen_drive`.
- `SplitOperator.state()` adds `"frame"`; `set_state` may raise `quantum.state_mismatch`; `S.same_grid(a, b)`;
  `DrivenHamiltonian.time_dependent`.
