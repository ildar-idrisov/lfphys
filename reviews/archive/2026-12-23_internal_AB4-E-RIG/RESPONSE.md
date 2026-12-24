# Response to review R-RIG: the engine step E-RIG (`core.mechanics.rigid`, `core.data_friction`, `theories.models.instruments_mechanical`)

**Processed 2026-12-23** by step P-RIG, a subagent that wrote neither the code nor the review (`../../README.md`, rules for
responding; relative paths here as after the move to `reviews/archive/`), under the owner's delegation of 2026-12-19 (`AGENTS.md` §1). Worked in a copy of the review's snapshot (the
repository at d81c221 plus E-RIG); the integrator merges it and moves this folder to `reviews/archive/`. The review's
text, scripts and outputs are kept as delivered; where its scripts meet the processed API, adapted copies are in
`response_checks/` with the changes named.

**Decisions: all 16 findings accepted and fixed** (E-1, S-1 … S-8, N-1 … N-7); none rejected or deferred. S-5's
retagging is accepted (no evidence against it was found). S-4: both nominal pairs now come from the one measurement of
both surfaces; that measurement is weak (no method, no spread), which is said, and the bands stay wide. Corrections
tagged [error in earlier]: E-1, S-1, S-2, S-3, S-4 (the felt source called «unsourced», the inverted ordering), S-6 (the
stated size), N-1; and one found by this processing: **`Lever.band(..., "force")` refused every lever that also holds
with no pull** (its search asked a `Pull` for a negative force, which the `Pull` refuses with `rigid.bad_input`; the
clipping at 0 that the review's M09 mutated could not be reached; confirmed on E-RIG's code). Status per item as
`AGENTS.md` §3.11.

## Environment and checks

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), `--cpus 2 --memory 4g --cpuset-cpus 8-11` (the small class: the
gates only), containers `lf-ab4-prig-*`; mutants on copies of the tree inside the container. Elert's page was downloaded
again with a generic client (no e-mail, no personal identifier): the same file (sha256 28ebc1522f2788af…), kept outside
the repository.

| script | output (`response_checks/out/`) | what |
|---|---|---|
| the review's `scripts/start_roundoff.py`, unchanged | `start_roundoff_rerun.txt` | E-1: the sweep of 1884 set-ups |
| the review's `scripts/unstable_lever.py`, unchanged | `unstable_lever_rerun.txt` | S-1 |
| the review's `scripts/w08_probe.py`, unchanged | `w08_probe_rerun.txt` | S-8, N-2: W08's ways |
| `response_checks/indep_checks_adapted.py` | `indep_checks_rerun.txt` | the review's A–J; part G accepts `steady_pull`'s per-key None (N-6), part I's held block takes the thread's tension with the engine's new weight share and LD zeroed hanging as the chain's reference (N-3); nothing else changed |
| the review's `scripts/mutants.py`, unchanged | `mutants_review_rerun.txt` | its 50 mutants on the processed code |
| `response_checks/mutants_processing.py` | `mutants_processing.txt` | 17 successors of the review's mutants whose text changed, 12 successors of the builder's, 27 that undo the processing's fixes |
| the builder's `mutate.py` (kept with the step's notes), run on a copy | `mutate_author_rerun.txt` | its 37 mutants |
| `lfphys/sources/rigid_2026-12-23/s08_numbers.py` | `s08_numbers_diff.txt` | every number that moved (S-4, S-6, N-3) |
| pytest | `tests_step.txt`, `tests_shared.txt`, `tests_i18n_static.txt`, `fullsuite.txt` | the step's tests, the shared ones, the static i18n test, the whole engine suite |

Results in brief: the review's mutants **33 killed of the 33 that still apply** (17 not applicable: their text changed;
each has a successor); the processing's **56 of 56 killed**; the builder's **25 killed of the 26 that apply** (11 not
applicable, each with a successor A01–A12; the survivor, `self.M` without the wheels' inertia, is equivalent now: `M`
only scales an integration tolerance since the slip's mass is computed per sign, `Ms`; its successor A05 on `Ms` is
killed). The step's tests (`test_rigid.py`, `test_instruments_mechanical.py`, `test_codes.py`) 73 passed;
`test_i18n_engine.py`, `test_layers.py`, `test_licences.py`, `test_boundary.py` 503 passed;
`visualizations/tests/test_i18n.py -k "not every_text_a_world_sends"` 89 passed; the whole engine suite **4224 passed,
23 skipped, 0 failed** (E-RIG's run: 4205 passed; the 19 more are the processing's tests). The review's independent checks A–F, H and J give the
same numbers as before to the last printed digit (the drag along the board is unchanged).

## Findings

### E-1 (error) — the default start slid the block down at t = 0 by round-off — **fixed** [error in earlier]

**Verified first:** the review's sweep on E-RIG's code: 409 of 1884 set-ups start with `("slip", 0.0)` downwards.

**Change** (`rigid.py`, `Slide`): the rest test is one function, `_holds(q)`: |F_net| ≤ μ_s N + 10⁻¹² (|q| + |W_t| +
μ_s N) and N ≥ 0, used at the start, at every `v = 0` event and for a static spring (V = 0 or k = 0), so a block set at
the edge of its band — the default start, or an extension a world computes itself — is not moved by one unit in the
last place. The tolerance is 10⁻¹² of the forces, far below any reading.

**Verification.** The review's sweep: **0 of 1884** (`start_roundoff_rerun.txt`); the same 36.43° and 45° runs as
before give identical event times (the runs that were not hit are unchanged). `test_default_start_rests_on_planes_where_
the_block_slides_by_itself` (two pairs, 22–80° every 1.37°, three masses, two springs: 258 runs per pair): no event before the
first upward slip, which comes at 2μ_s N/(kV) (10⁻⁹), x = 0 until then, the ledger with the spring's initial energy
(the review's M29) within 10⁻⁹; an `extension0` computed by the caller at the band's edge stays at rest. Mutant P01
(the tolerance removed) is killed.

### S-1 (should-fix) — `Lever.release` stopped the bar at ±π and lost its energy — **fixed** [error in earlier]

**Change:** `stops=None` means no stops (no stop events; θ unbounded). At a real stop the bar rests and its kinetic
energy is the impact's: `LeverRun.impact = (t, ½Iω²)`, and `ledger()` has the term `impact` (counted after the stop's
instant), so E_k + ΔE_p + Q + E_impact − W_pull − E_k0 = 0 holds through a stop. The docstring states the inelastic stop.

**Verification.** `unstable_lever_rerun.txt`: LD 342 60 with the weights 3 cm above the centre line now swings over the
top (turns at 5.654, 0.869, 5.233 … rad) and the ledger closes (−0.000 mJ; before −111.4 mJ).
`test_unstable_lever_turns_over_without_stops_and_a_stop_takes_the_kinetic_energy`: no stop event, a turn beyond π,
the ledger within 10⁻⁹ of m g d; with stops (−0.5, 0.5) and a frictionless pin the impact equals E_p(θ₀) − E_p(0.5) (the
energy equation, 10⁻⁹) and the ledger closes after the stop (10⁻¹¹). Mutants P02 (the old ±π stops) and P03 (the impact
out of the ledger) are killed.

### S-2 (should-fix) — «the peak lies kA above the slip's start» — **fixed** [error in earlier]

The peak lies k(A − Δ) above the slip's start and kA above W_t + μ_k N. Corrected in the record
(`lfphys/sources/rigid_2026-12-23.md` §5), in the module docstring (which now states both, and no longer says that «the
peak reading» gives the efficiency with μ_s: the reading at the slip's start does), and in the texts for STATUS and the
design's note (`final.md` of this step). `s08_numbers.txt` (5) now prints peak − start = k(A − Δ) for every row. With
the processed friction data (S-4) the review's example becomes: 110 g on wood through the school 4 N at 5 cm/s, the
start's reading 0.233 N, the peak 0.275 N, peak − start 0.042 N = k(A − Δ), 18 % of the start's reading (14 % of μ_s N).

### S-3 (should-fix) — «the two (line, run-in) bound a real pin» — **fixed** [error in earlier]

**Change:** `Pivot(contact="fitted")`: a fitted pin's uniform pressure over the half circle, ρ = (π/2) r μ/√(1+μ²) (its
normal resultant 2pr, friction resultant 2μpr, moment πμpr²). The module docstring, `Pivot`'s docstring, `ABOUT
['validity']` (EN and RU) and the record (§5, §6) call line, run-in and fitted **three idealisations, none a bound of a
real pin**; a pin with interference adds a load-independent torque (the `threshold`); the upper end of a real pin's band
is a world's assumption.

**Verification.** `test_friction_circle_fitted_pin_by_quadrature`: the uniform pressure's moment over its resultant by
quadrature (10⁻⁹), the ratio π/2 to the line contact, above 4/π; §4.3's lever band 0.981 / 1.249 / 1.540 mm (the
review's J). Mutant P04 (π/2 → 4/π) is killed.

### S-4 (should-fix) — wood and felt from two classrooms; the felt source is named — **fixed** [error in earlier]

**The source re-read** (`physics.info/friction/`, the page's HTML, sha256 28ebc1522f2788af…, downloaded again: the same
file). Verbatim: the table «Coefficients of friction for selected interfaces (in order of generally decreasing value)»,
the rows `0.29 | 0.22 | wood - felt` and `0.28 | 0.17 | wood - wood`, each of the four cells with
`title="average value measured by spx-02, October 2003"`; the other rows name «CRC 75th edition unless otherwise noted»,
Rankine's «A Manual of Applied Mechanics … (1858)», the Physics Teacher and others. **Licence:** «©1998–2026 Glenn
Elert» (all rights reserved by default): four numbers taken as facts, no text, as the brief allows («factual data
only»). The page gives no method, number of trials, spread, or kind of wood and felt; «spx-02» is, by the site's
context, a class of its author. This is a weak measurement, and the processing says so.

**Change** (`core/data_friction.py`): both nominal pairs from that one measurement, **wood on wood μ_s 0.28, μ_k 0.17,
wood on felt 0.29, 0.22** (felt the rougher, as measured), each a declared value of one bench with its source; the wood
band stays every value read (μ_s 0.25–0.62, μ_k 0.17–0.48; the class's values lie at its low end, so the band is wide on
the high side); the felt band of read values is a single point (read once), and the bench's assumed band for felt is in
the model (N-5). The «no source named» texts are gone (docstring, `ABOUT['statement']` and `['validity']` EN and RU, the
record §1, the STATUS text). The reviewer's alternative (wood 0.40/0.30, felt scaled by the class's ratios) was not
taken: the brief asks for one measurement, and the scaling would add an assumption to both values.

**Numbers that moved** (`s08_numbers_diff.txt`; together with S-6's weight share and N-3's zero, which move some rows of
(5) as well):

| quantity (`s08_numbers.txt`) | E-RIG | processed |
|---|---|---|
| (4) η wood on wood, μ_k, at 10 / 20 / 30 / 45° | 37.0 / 54.8 / 65.8 / 76.9 % | 50.9 / 68.2 / 77.3 / 85.5 % |
| (4) η wood on wood read at the start (μ_s) | 30.6 / 47.6 / 59.1 / 71.4 % | 38.6 / 56.5 / 67.3 / 78.1 % |
| (4) wood: slides by itself | from 30° | from 20° (atan 0.28 = 15.6°) |
| (4) η wood on felt | 44.5 / 62.3 / 72.4 / 82.0 % | unchanged |
| (4) felt's band of η (assumed band of μ_k) | 38.1–53.4 / 56.0–70.3 / 66.9–78.9 / 77.8–86.7 % (±30 %) | 22.1–44.5 / 36.9–62.3 / 48.2–72.4 / 61.7–82.0 % (μ_k 0.22–0.62) |
| (4) wood's band of η | 26.9–50.9 … 67.6–85.5 % | unchanged (the nominal now at its high end) |
| (5) school 4 N, 110 g wood, 0°: first slip; start reading; peak; trough; period; mean; swing | 0.216 s; 0.363; 0.408; 0.102 N; 0.3625 s; 0.255 N; 3.1 div | 0.151 s; 0.233; 0.275; −0.046 N (below the zero mark: on the stop); 0.3681 s; 0.115 N; 3.2 div |
| (5) school 4 N, 250 g wood, 0° | 0.490 s; 0.912; 0.960; 0.374; 0.5896 s; 0.667 N | 0.343 s; 0.618; 0.662; 0.034; 0.6073 s; 0.348 N |
| (5) school 4 N, 250 g wood, 20° | 0.892 s; 1.714; 1.765; 1.203; 0.5794 s; 1.484 N | 0.645 s; 1.439; 1.485; 0.886; 0.5955 s; 1.185 N |
| (5) school 4 N, 110 g wood, 30° | 0.374 s; 0.877; 0.927; 0.641; 0.3557 s; 0.784 N | 0.262 s; 0.767; 0.813; 0.515; 0.3600 s; 0.664 N |
| (5) school 4 N, 110 g felt, 0° | 0.244; 0.301; 0.037 N; 0.3489 s; 0.169 N | unchanged |
| (5) LD 314 161, 110 g wood, 0° | 0.173 s; 0.324; 0.379; 0.052; 0.3242 s; 0.216 N | 0.121 s; 0.302; 0.354; 0.013; 0.3281 s; 0.183 N |
| (5) LD 314 161, 110 g felt, 0° (only N-3's zero) | 0.205; 0.274; −0.015; 0.129 N | 0.313; 0.382; 0.093; 0.237 N (+w = 0.108 N) |
| (5) LD 314 161, 250 g wood, 0° / 20°; 110 g wood 30° | 0.873 / 1.689 / 0.858 N at the start; means 0.628 / 1.458 / 0.764 | 0.687 / 1.484 / 0.801; means 0.417 / 1.231 / 0.698 |
| (5) peak − start, school 4 N, 110 g wood | 0.045 N (+12 %) | 0.042 N (+18 % of the reading) |

[weakens] The wood on wood nominal values now sit at the low end of everything read (Morin's 0.25–0.50, a classroom's
0.4/0.3, oak 0.54–0.62): a W08 world should show the band, not only the nominal pair; the ordering of wood and felt
rests on this one class alone. [useful] Both surfaces now slide by themselves from 20° on the design's Explore
«Incline» angles (E-RIG's mixed pair: from 30° on wood).

### S-5 (should-fix) — two [error in earlier] tags were overclaims; the journal is an assumption — **fixed** (retagged)

Accepted without counter-evidence: LD 340 911's page prints «Plug and socket diameter: 4 mm each» and «friction
bearing», not the journal. The record's §5 table and the shared texts now tag both items [neutral] («the design's
estimate refined with stated assumptions»): the axle's cost **+1.05 to +2.52 % at 50 g, +1.31 to +3.15 % at 20 g** (μ
0.2–0.4 ASSUMED, the 4 mm plug pin taken as the journal, r 2 mm, ASSUMED; per pulley mass, from the review's E and
`s08_numbers.txt` (2), which now prints the range per mass); the lever's ±1.00 mm lies inside the contacts' range
0.981 (line) – 1.249 (run-in) – 1.540 mm (fitted).

### S-6 (should-fix) — the drag's weight share; «below a hundredth of a division» — **fixed** [error in earlier]

**Change:** `Incline.drag(..., moving_mass, moving_weight=None)`: the inertia and the weight of the dynamometer's moving
parts apart (None: equal, so the core's other callers are unchanged); `Dynamometer.drag` passes m_h + m_s/3 (Rayleigh)
and m_h + m_s/2 (the static share). The weight's component along the dynamometer's axis loads the spring, so a block
held at rest reads exactly as `read`'s static chain. The texts that said «below a hundredth of a division» (the
instruments' docstring, the record §6) now state the model; `ABOUT['validity']` of both modules (EN and RU) too.

**Verification.** The review's part I (adapted copy): LD 314 141 along a 45° board, block held: **0.000 division**
(before −0.116). `test_drag_reading_at_the_start_is_the_static_reading` (LD 314 141 at 45°, the school 4 N at 30°, and
two slanted pulls): the trace at the first slip equals `read(T_up, 90° − α − β).value` within 10⁻¹². Mutants P09 (m_s/3
for the weight) and A10 (m_s/2 for the inertia) are killed.

### S-7 (should-fix) — 10 of 50 mutants survived — **fixed**

One assertion (or test) each; the review's script, unchanged, now kills every mutant whose text still exists (33 of 33),
and the successors of the 17 others are killed (S01–S17 in `mutants_processing.txt`):

| mutant | the assertion that kills it (or its successor) |
|---|---|
| M09 force band not clipped | `test_lever_force_band_clipped_at_zero` (a lever that holds with no pull: lo = 0); this test found the refusal described above |
| M19 Atwood start with μ_k | `test_atwood_between_the_kinetic_and_the_static_threshold_does_not_start` (thresholds by hand) |
| M23 the normal force's sign | `test_steady_pull_normal_and_guards` (N = W cos α − F sin β) |
| M27 the stick test after a slip with μ_k | `test_stick_after_a_slip_ending_between_the_kinetic_and_the_static_limit` (μ 0.6/0.15 on 30°: each slip ends at \|F_net\| between μ_k N and μ_s N; sticks, never turns; period as the closed form) |
| M29 the ledger without the initial spring energy | the E-1 sweep's ledger with u₀ > 0 |
| M33 the cycle's `advance` | `advance` = V × period in the M27 test |
| M36 an angle on a movable pull admitted | a slanted pull on 2 movable + 1 fixed refused (`test_slanted_movable_pulley_against_the_general_sheave`); a single movable pulley now takes the angle (S-8) |
| M40 the overload stop 10 % late | `test_overload_flag_and_trace_zero_angle` (4.04 N on 4 N flagged) |
| M43 `trace` ignoring `zero_tilt` | the same test (zeroed horizontally: the trace is the spring's force exactly) |
| M47 PASCO's mass | `test_parts_as_printed`: every printed number of `PARTS` |

The builder's `mutate.py` run again: 25 killed of its 26 that apply; the survivor is equivalent (above); its 11 whose
text changed have successors A01–A12, all killed. A further survivor of the builder's script's first rerun here, «the offset's sign of
LD's zero slide» (its mutant on `offset`), had become unreachable through N-3's default (LD zeroed as used); a
test of the slide with an explicit zero angle now kills it.

### S-8 (should-fix) — two of W08's slanted ways could not be computed — **fixed**

**(a) A movable pulley pulled at an angle.** `Tackle(moving=[sheave], pull_angle=φ)` (one movable pulley, no fixed one,
0 ≤ φ < 90° from the upward vertical): the pulley hangs where its segments and the load balance; the bearing carries the
load and the frame, W_b (exact for this geometry), so (T₁ − T₀)R = s(τ₀ + ρW_b), and with T₀ sin φ₀ = T₁ sin φ,
T₀ cos φ₀ + T₁ cos φ = W, T₀ = (W² + D² − 2WD cos φ)/(2(W cos φ − D)), D = s(τ₀ + ρW_b)/R, closed form; `pull()` gives
the dead end's angle φ₀, `ideal` W/(2 cos φ), `efficiency` W/(2F) (the lab's ratio, stated); `band()` works;
`lift_ledger()` refuses (the rope taken per rise depends on where the hand and the dead end are). A block and tackle
still takes its angle only at its last fixed pulley (refused otherwise, `rigid.bad_input`). **Verification:**
`test_slanted_movable_pulley_against_the_general_sheave`: four set-ups (lifting and lowering, μ_s and μ_k, thresholds)
against `fsolve` of the block's two balances with the general `Sheave.tension_out` in the segments' own directions
(10⁻¹⁰), the bearing W_b (10⁻¹²); frictionless and massless F = W/(2 cos φ), both segments at φ; φ → 0 gives the
vertical form. `s08_numbers.txt` (7): with LD 340 911 (50 g, μ 0.3 ASSUMED) and 100 g, F cos φ is 0.7470 / 0.7474 /
0.7488 / 0.7519 N at 0 / 15 / 30 / 45° — the lab's «F cos φ» holds to 0.7 % here, while F grows 0.747 → 1.063 N.

**(b) The block dragged at an angle above the board.** `Incline.drag(..., pull_angle=β)` (0 ≤ β < 90°, the hand moving
parallel to the board at V, the spring held at β, its change over the slide neglected, stated): the thread pulls with T
= q − P_w − m_i x″ cos β (q the spring's force, P_w = m_w g sin(α + β) the moving parts' weight along the axis), F_net =
q cos β − W_t, N = m g cos α − T sin β; at rest the same tolerant band; sliding, (m + m_extra + m_i cos β (cos β + s μ_k
sin β)) x″ = F_net − s μ_k (m g cos α − (q − P_w) sin β); the extension's rate V cos β; the ledger with the kinetic mass
m + m_extra + m_i cos² β and the heat μ_k N_real |v|; a pull that would lift the block ends the run with «lift» (at
rest, before the slip — whenever α + β ≥ 90°, since N at the static limit is m g cos(α + β)/(cos β + μ_s sin β) —, or
during a slip's overshoot); `Slide.normal(t)`; `Dynamometer.drag(..., pull_angle)` and `trace` (the axis at 90° − α − β).
At β = 0 the run is the former one (the review's H gives the same numbers). **Verification:**
`test_drag_at_an_angle_above_the_board_against_its_closed_form` (three set-ups, one sliding by itself): the default
start, the first slip at (q_up − q₀)/(kV cos β) (10⁻¹²), the slip's start and end forces, the period from a closed form
written in the test (10⁻⁸), the normal force, the ledger (10⁻⁹); `test_a_slanted_pull_that_lifts_the_block` (at the
start, before the slip at the closed-form time, during a slip with N(t) → 0); the start's reading against `read`
(S-6's test). Mutants P10–P16 and P22–P26 are killed. `w08_probe_rerun.txt`: both ways «available».

### N-1 (nit) — two sha256 prefixes — **fixed** [error in earlier]

FIPI 2015 a5e6c3702e39313d…, the textbook a65afd22fccba569… (checked on the builder's downloads), in
`instruments_mechanical.py` (four places) and the record §2 (two).

### N-2 (nit) — `PARTS`' titles and notes were plain strings — **fixed**

The titles, `pivot`, `bearing`, `material` and `note` texts are `T(...)` with their 26 Russian entries (28 calls, two texts repeated); the surfaces stay
keys (`wood`, `felt`, …) that a world labels in its own catalogue (the docstring says so). `test_parts_as_printed`
asserts the type; `w08_probe_rerun.txt`: «PARTS titles translatable (T): True».

### N-3 (nit) — LD's dynamometers defaulted to «zeroed hanging» — **fixed**

`Dynamometer(..., zero_tilt=MAKER)` takes each instrument's own default from `INSTRUMENTS[key]["data"]["zero_tilt"]`:
LD's `None` («zeroed as it is used», the sheet's instruction: the reading is the force at any angle, less the slide's
offset), the school ones 0 (hanging; no instruction read: an assumed habit, stated). A number or None may still be
given. `trace` uses the drag's own axis angle for «as used». `s08_numbers.txt` (5) and (6) say which zeroing each row
uses; LD's rows of (5) moved accordingly (+w, the table of S-4). `test_ld_is_zeroed_as_used_and_the_school_dynamometer_
hanging`; mutant P17 killed.

### N-4 (nit) — a slack thread leaves the moving parts on the block — **fixed** (stated)

Stated in the module docstring, `Slide`'s docstring and `ABOUT['validity']` (EN and RU): the parts stay on the block
while the thread is slack (the hook would hang on the spring; negligible for 7 g on 110 g).

### N-5 (nit) — hypotheses in a core data module — **fixed**

`core.data_friction` now holds only read values: each nominal pair is «a declared value of one bench with its source»,
each band «the spread of the values read» (`ABOUT['validity']` EN and RU say so; no «hypotheses until measured»). The
felt band, which no source gives (read once), is the bench's assumption in the theories layer:
`instruments_mechanical.ASSUMED_FRICTION` (the read wood spread about the same class's wood value carried over: μ_s ×
0.893–2.214 → 0.259–0.642, μ_k × 1–2.824 → 0.22–0.621; wide on purpose) and `friction_band(name, which)`, which returns
the core's band where two or more values were read and the assumption otherwise. `LAYERS.md`'s row is rewritten
(`final.md`). Mutants P18, P19 killed.

### N-6 (nit) — `steady_pull` refused all four pulls when only the start lifts — **fixed**

Each key is None where no pull along β does it: N < 0, or, for `hold` and `lower`, cos β ∓ μ sin β ≤ 0; `hold` and
`lower` are 0 where the block holds (does not slide) by itself; `normal` is None with the drag. A finding of the
processing [neutral]: any nonzero pull F = W (sin α ± μ cos α)/(cos β ± μ sin β) leaves N = W cos(α + β)/(cos β ± μ
sin β), so every nonzero pull lifts the block exactly when α + β > 90°; the per-key answer differs from the earlier
refusal of the whole call only where `hold` (or `lower`) is 0 — the review's α 10°, β 85° case, now `hold` 0, `start`
None. `test_rigid_refusals`, `test_steady_pull_normal_and_guards` (the identity on a grid); the review's G (adapted):
the 12 None returned are all justified; mutants S04, S05, P08, A08 killed.

### N-7 (nit) — `pair()` raised an uncoded KeyError — **fixed**

`pair()` refuses an unknown pair or band end with `rigid.bad_input`, naming the admissible ones;
`test_friction_data_as_read`; mutant P20 killed.

## Found by the processing

- [error in earlier] `Lever.band(..., "force")` on a lever that also holds with no pull raised `rigid.bad_input` («a pull
  needs … a force ≥ 0») instead of returning the band from 0: the bracket search stepped below 0. Fixed: if the lever
  holds at F = 0 the band's low end is 0, else the search stays in [0, F*]. Confirmed on E-RIG's code with the new
  test's lever (refused) and kept by mutant S02.
- [error in earlier, own] The first version of the slanted drag's default start took a negative «least extension» when
  the block holds by itself and cos β < μ_s sin β (both factors negative): caught by `test_a_slanted_pull_that_lifts_the_
  block` before delivery; the default is 0 whenever the block holds by itself.
- [neutral] N-6's identity N = W cos(α + β)/(cos β ± μ sin β) (above).

## The whole engine suite

`pytest lfphys/tests` on the processed snapshot (2 CPUs, 4 GB, `LFPHYS_NO_GPU=1`): **4224 passed, 23 skipped, 0 failed
in 42 min 35 s** (`response_checks/out/fullsuite.txt`).
