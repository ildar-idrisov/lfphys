# Review R-RIG (AB4-c): the engine step E-RIG — `core.mechanics.rigid`, `core.data_friction`, `theories.models.instruments_mechanical`

**Status: awaiting processing.** Internal review (a subagent that wrote none of the reviewed code), begun and delivered
2026-12-23. Rules: `../README.md` («Rules for reviewers»). Not processed, not archived by the reviewer; no `RESPONSE.md`.

## Scope (only what is new, owner 2026-11-28)

New or changed against commit d81c221 (a pristine `git archive d81c221` compared with `diff -rq`; nothing else differs):
`lfphys/lfphys/core/mechanics/rigid.py`, `lfphys/lfphys/core/data_friction.py`,
`lfphys/lfphys/theories/models/instruments_mechanical.py`, `lfphys/tests/test_rigid.py`,
`lfphys/tests/test_instruments_mechanical.py`, `lfphys/sources/rigid_2026-12-23.md`,
`lfphys/sources/rigid_2026-12-23/s08_numbers.py` and `.txt`; the codes `rigid.*` in `lfphys/lfphys/codes.py` and
`FROZEN`/`test_rigid_codes` of `lfphys/tests/test_codes.py`; the 59 new msgids of `lfphys/lfphys/locales/ru.json`;
the docstring of `lfphys/lfphys/core/mechanics/__init__.py`. Against the AB4 design
(`lfphys/sources/explore_AB4_2026-12-19_design.md` §4.1 second bullet, «Instruments», «Data», §4.3), `AGENTS.md` §1,
§3, `lfphys/LAYERS.md`. The builder's notes (`final.md`, `progress.md`, outside the repository) were read as claims to
check; its texts for the shared documents (STATUS, LAYERS, README, PLAN, the design's note) are reviewed where they
repeat a claim found wrong here (S-2, S-3, S-4, S-5). sha256 of every reviewed file: `reviewed_files.sha256`.

## Environment

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), `--cpus 2 --cpuset-cpus 8-11 --memory 4g`, containers
`lf-ab4-rrig-*`, the snapshot mounted read-only at `/lf`, only this folder writable; the mutants on a copy inside the
container. Every run in the small class after the brief's gates (MemAvailable ≥ 20 GB, load < 10, io full avg60 < 20).
Sources downloaded again for this review (generic client name, no e-mail or personal identifier; kept outside the
repository): the Smithsonian Physical Tables 1910 scan (sha256 857d5569df13dbd4, p. 124 read on the rendered page), LD's
lever sheet 342 60 (4c93f3c4aab584e0, both pages read as images), the archived LD 314 141 / 314 161 pages
(339b6e727eba84e5, c4259e62f235e2de), LD's shop pages 340 911, 342 60, 342 23, 337 00, 337 110, 340 831, 340 841, the
PASCO ME-9807 manual, FIPI 2015 (a5e6c3702e39313d) and 2026 (3fd53d5827125435), the textbook (Барьяхтар и др. 2018,
a65afd22fccba569), The Physics Hypertextbook (28ebc1522f2788af, its HTML), HyperPhysics (607fb7ca554ff70f), the
Engineering ToolBox.

Scripts (each with SPDX lines and `--help`; run from this folder as `/rev` with the snapshot at `/lf`):

| script | output | what |
|---|---|---|
| `scripts/indep_checks.py` | `out/indep_checks.txt` | A–J: second methods written for this review (below) |
| `scripts/start_roundoff.py` | `out/start_roundoff.txt` | E-1: the default start of `Incline.drag` on planes where the block slides by itself |
| `scripts/unstable_lever.py` | `out/unstable_lever.txt` | S-1: `Lever.release` with its default stops |
| `scripts/mutants.py` | `out/mutants.txt` | 50 single mutants, none of them the builder's 37 |
| `scripts/w08_probe.py` | `out/w08_probe.txt` | W08's screens and ways through the API |
| the builder's `s08_numbers.py`, rerun | `out/s08_numbers_rerun.txt` | identical to the committed `s08_numbers.txt` |

Tests: `test_rigid.py`, `test_instruments_mechanical.py`, `test_codes.py` 54 passed; `test_i18n_engine.py`,
`test_layers.py`, `test_licences.py`, `test_boundary.py` 503 passed. The whole engine suite was not rerun (the change
touches no shared module's code; the builder's log: 4205 passed, 23 skipped).

## Summary

**1 error, 8 should-fix, 7 nits. Mutants: 40 of 50 killed.**

The mechanics is right wherever a second method reaches it, to round-off: the band of a lever, its motion, the sheave
in any rope geometry, tackles, Atwood, the incline's pulls, the stick–slip with slack threads and slides back, the
dynamometer's static reading. The findings are one round-off defect in the default start of the spring drag that makes a
block slide down at t = 0 (E-1), a hidden end stop in a lever's release (S-1), wrong texts and status tags in the record
and the shared-document texts (S-2 … S-5), a friction data set that mixes two classrooms and so inverts the only
measured wood/felt ordering (S-4), a stated error size that is ten times too small for LD's 1 N dynamometer (S-6), test
gaps (S-7) and two API gaps for W08 (S-8).

## What was confirmed (with numbers)

* [useful] **Pivot friction.** By vector quadrature of the contact's pressure (`out/indep_checks.txt` A), the friction
  circle of a single line of contact is r μ/√(1+μ²) (engine identical) and the run-in pin's cosine pressure gives
  exactly 4/π times it (engine within 2·10⁻¹¹ at μ 0.1–0.8). Derived here independently: normal resultant p₀rπ/2,
  friction resultant μp₀rπ/2 at right angles, moment 2μp₀r², so ρ = (4/π) r μ/√(1+μ²). The builder's own
  correction of a first formula (μ inside the root scaled by 4/π) is right.
* [useful] **Lever band.** 452 band edges of 300 random levers (weights off the axis, pulls at ±60°, both «x» and
  «force», θ ≠ 0, threshold torques, both contacts) against an own torque/reaction and a bisection on «holds»: worst
  3.8·10⁻¹² of the half-band (B).
* [useful] **Lever motion.** An own ODE (the angular acceleration from Brent's method on I α − τ + s(τ₀ + ρ|R(α)|),
  LSODA) on a stable bar with a line pin and on a run-in pin with a threshold and weights hung below the line: the same
  5 events, times within 3.8·10⁻¹¹ s, angles 9.4·10⁻¹¹ rad, the same rest angle; ledger 10⁻¹³ J (C).
* [useful] **Sheave.** The moment balance (T_out − T_in)R − s(τ₀ + ρ|A|) = I a/R written as a quadratic in T_out
  (with the sign condition) against `tension_out` on 2000 random sheaves (any rope directions, both senses, μ_s and μ_k,
  rope and axle accelerations): worst 1.1·10⁻¹¹ N (D).
* [useful] **Tackles** 0+1, 1+0, 1+1, 2+1, 2+2, 3+3 (pull angles, block masses, both contacts), every sheave and the
  block solved at once by `fsolve`: worst 6.2·10⁻¹⁶ of F (E). **Atwood** by `fsolve` of its three equations, 300 random
  machines: 2.2·10⁻¹³, and the start condition (m_h − m_l) g R > τ₀ + ρ_s (m_h + m_l + m_p) g agrees everywhere (F).
  **Incline pulls** by a 2 × 2 force balance: 2·10⁻¹⁶ of W (G).
* [useful] **Spring drag.** An own piecewise-analytic simulator (harmonic taut slips, parabolic slack phases, linear
  sticks, events by root finding) against `Incline.drag`: horizontal and 20° with moving parts, the slack thread (μ
  0.6/0.2), a 45° fast pull, 30° held at the start, and a constructed run with five slides back after slack slips:
  identical event sequences, event times within 4·10⁻¹¹ s (1.6·10⁻⁹ s in the constructed run), positions within
  2·10⁻¹¹ m (H). The closed form of the cycle re-derived here (z = Δ cos ωt + (V/ω) sin ωt about W_t + μ_k N; the slip
  (π + 2 atan(V/ωΔ))/ω, the stick 2Δ/V, F_end = W_t + (2μ_k − μ_s)N, the mean W_t + μ_k N) is the engine's.
* [useful] **Dynamometer reading.** A chain of 400 masses in static equilibrium (hook mass, spring mass, any holding and
  zeroing angle, forces 0–0.9 N, four instruments): within 7·10⁻¹⁵ N of F + w(cos ψ − cos ψ₀), w = (m_h + m_s/2)g (I).
* [useful] **Design numbers** recomputed by hand (J): 0.73575 N / 66.67 %, 96.15 %, 0.7745 N for «5 %», 41.36 / 80.00 /
  33.50 / 74.07 %, the lever band 1.000 (μrN) / 0.981 (line) / 1.249 (run-in) mm and 1.400 / 1.373 / 1.748 mm: the
  builder's table reproduced. `s08_numbers.py` rerun: identical output.
* [useful] **Quotations** checked against the downloads: Smithsonian Table 106 (the heading, «Wood on wood, dry .25–.50 |
  4.00–2.00 | 14.0–26.5», «soapy .20», «Leather on oak .27–.38»), LD's sheet («It only reacts at a torque of approx.
  0.2 N/cm», the zero-slider sentence, «will not be completely regained»), LD 314 141/161's technical data, LD 340 911
  / 342 23 / 337 00 («Weight: 85 g ± 1 g» in the sheet) / 337 110 / 340 841 / 340 831 («Bore diameter: 15 mm each»),
  PASCO («felt on two sides»), FIPI 2015 and 2026 (ranges, divisions, «±0,02 Н … ±0,1 Н», «0,2», «0,6», «(50 ± 5) г»),
  the textbook's «Динамометр учебный 0,1 Н ±0,05 Н» and its rule ∆x = ∆x_приб + ∆x_сл with the random part half a
  division (which supports the engine's band «error + half a division»), HyperPhysics' «0.4 … 0.3», the Engineering
  ToolBox rows. Licences: public domain (Smithsonian), makers' and secondary tables used for numbers only; nothing
  copyleft.
* [neutral] **Layers, codes, texts.** `rigid` and `data_friction` import nothing from `theories`; the model names a
  conflict; `ABOUT` complete; three new codes frozen and each raised by a test; 59 msgids, every `T()` text of the three
  modules translated, none clashes with an existing msgid (the diff only adds keys); SPDX lines on every new .py;
  `s08_numbers.py --help` works; no private path in the new files.

## Findings

### E-1 (error) `Incline.drag`'s default start lets the block slide down at t = 0 by round-off

`rigid.py:838` sets the default extension to the least that holds, u₀ = (W_t − F_s)/k, and `_run` (`rigid.py:870-875`)
starts a slip when `Fnet < -self.Fs` with Fnet = k·u₀ − W_t computed again. On a plane where the block slides by itself
(tan α > μ_s) the two sides differ by one ulp in about a fifth of the cases, and the block starts sliding **down** at
t = 0 with μ_k, until the spring stops it. `out/start_roundoff.txt`: 409 of 1884 runs (22–80°, 50–333 g, k 10–50 N/m,
μ 0.40/0.30) start with `("slip", 0.0)` and slide back by 0.4–27.5 mm (k u₀ − W_t + F_s = −5.6·10⁻¹⁷ N); with u₀ one
ulp larger the same runs stay at rest. These are exactly the design's Explore «Incline» set-ups at 30° and 45° on wood
and 20°–45° on felt (the record's [useful] «the bench holds it by the dynamometer's spring (`Incline.drag`'s default
start)»): a world would show a spurious backward jerk and a spurious first reading (the 24 Explore points of
`out/w08_probe.txt` through the school 5 N happen to miss it: whether a set-up is hit depends on its last bit). Fix: give the rest test a relative
tolerance (`Fnet > self.Fs * (1 + 1e-12)` / `Fnet < -self.Fs * (1 + 1e-12)`, the same in the test after a `v = 0`
event), or set the default u₀ by `np.nextafter` upwards until k u₀ − W_t ≥ −F_s holds in floating point; add a test that
sweeps angles above atan μ_s and asserts no event at t = 0 and x = 0 until the first upward slip.

### S-1 (should-fix) `Lever.release` without stops stops the bar at ±π and loses its energy from the ledger

`rigid.py:423`: `stops=None` becomes `(-math.pi, math.pi)`, and `ev_lo`/`ev_hi` end the run with a «stop» event and
ω = 0. The docstring says `stops` are the bar's end stops; with none given there should be none. `out/unstable_lever.txt`:
a lever like LD 342 60 (its threshold 2 mN·m, 1.04 m, the bar's 0.2 kg assumed) with two 100 g weights hung 3 cm
above the centre line (the sheet's «unstable equilibrium … rotation by
180°») released at 0.05 rad ends with `('stop', 4.1534, 3.1416)` at 2.92 rad/s, and `ledger(20)['balance']` is
−111.4 mJ (the kinetic energy at the stop is in no term). With stops (−10, 10) the bar swings through π and turns back
as it should. Fix: no stop events when `stops is None` (θ unbounded); at a real stop, record the impact's loss
(½ I ω²) in the ledger as its own term; a test with the unstable lever (no stop event, the ledger within tolerance).

### S-2 (should-fix) «The peak lies kA above the slip's start» is wrong; it lies k(A − Δ) above it

`lfphys/sources/rigid_2026-12-23.md:146` («The peak lies k A above the slip's start»), `final.md` STATUS (by) («its
peak lies kA higher») and the design's note («the dynamometer's peak at the start lies kA above μ_s N»). The cycle swings
about the kinetic level: peak = W_t + μ_k N + kA, start = W_t + μ_s N = W_t + μ_k N + kΔ, so the peak is k(A − Δ)
above the start (kA above W_t + μ_k N). The numbers are the engine's and right: 110 g on wood through the school 4 N at
5 cm/s, kA = 0.153 N, kΔ = 0.108 N, peak − start = 0.045 N (0.408 − 0.363), +12 %. Fix the three texts (the module
docstring, `rigid.py:76-77`, says it correctly).

### S-3 (should-fix) «The two (line, run-in) bound a real pin» is false

`rigid.py:21-22` («the two bound the bands of real pins, a factor 4/π apart»), `ABOUT['validity']` (EN and RU:
«the two bound a real pin, a factor up to 4/π apart»), the record §6 and the shared texts (STATUS (bv), LAYERS row). A
fitted pin with uniform pressure over the half circle has ρ = (π/2) r μ/√(1+μ²), 1.571 times the line contact and above
the run-in 1.273 (`out/indep_checks.txt` A, by quadrature; the lever band of §4.3 then ±1.540 mm, J); a pin with
interference adds a load-independent torque on top. Fix: call line and run-in «two idealisations», say that a fitted
pin gives π/2 and a tight one more (a threshold), and let the band's upper end be an assumption of the world, not a
bound; optionally a third `contact="fitted"` (π/2).

### S-4 (should-fix) The felt and wood coefficients come from two classrooms, and the engine inverts the only measured ordering; the felt source is named

The Physics Hypertextbook's rows carry their source in the cells' `title` attribute: «average value measured by
spx-02, October 2003» on both «0.29 | 0.22 | wood – felt» and «0.28 | 0.17 | wood – wood» (`physics.info/friction/`,
sha256 28ebc1522f2788af, the HTML; the other rows name the CRC, Rankine, the Physics Teacher). So the felt value is a
class measurement, not «a table that names no source» (`data_friction.py:22-23` «(no source named)», ABOUT `validity`
EN/RU «every felt value come from tables that name no primary source», record §1 «SECONDARY (unsourced …)», STATUS (bw)).
In the same measurement felt was the rougher surface (μ_s 0.29 > 0.28, μ_k 0.22 > 0.17); the engine takes wood from
HyperPhysics' other classroom (0.40/0.30) and felt from this one, so its felt is the smoother surface, and the
consequences the record tags [useful] — felt's η above wood's at every angle (44.5 vs 37.0 % at 10°), «the block slides
by itself from 20° on felt» but holds on wood — invert the only source that measured both on one bench. The design's
Explore «Incline» axis is exactly «surface {wood, felt}». Fix: take both nominal pairs from one measurement (Elert's
class: 0.28/0.17 and 0.29/0.22) and keep the other values as the band, or keep 0.40/0.30 for wood and scale felt by the
same class's ratios (felt/wood 1.04 and 1.29: 0.41/0.39, with the band), and say in the record and the README that the ordering rests on one
class measurement; correct the «no source» texts (EN, RU) and STATUS (bw), (ca).

### S-5 (should-fix) Two [error in earlier] tags on the design's estimates are overclaims; one premise is an assumption

`final.md` (bu), (bv), the record §5 table, the design's note. (i) §4.3 gave the axle loss as an *estimate* «0–5 %»;
«63.3 % with 5 % axle loss» is the end of that band, not an error. The engine's 1.0–2.5 % (50 g pulley; 1.3–3.2 % at
20 g) rests on two assumptions: μ 0.2–0.4 and the journal's radius. LD 340 911 prints «Plug and socket diameter: 4 mm
each» and «friction bearing, axial plug-in pin and socket», not the bearing's journal; taking the sheave to turn on the
4 mm plug pin is an assumption (STATUS (bu) writes «LD 340 911's 4 mm pin» as if printed). (ii) The lever's ±1.00 mm
(μrN) lies inside the engine's own band of contacts, 0.981 (line) to 1.249 mm (run-in), 1.540 mm for a fitted pin
(S-3). Also (bu)'s «adds 1.0–3.2 % (66.0–65.0 % at 50 g + 100 g)» mixes the 20 g and 50 g pulleys (at 50 g: +1.05 to
+2.52 %, `out/indep_checks.txt` E). Fix: tag both [neutral] («the estimate refined with stated assumptions»), write
«the 4 mm plug pin taken as the journal (ASSUMED)», and give the range per pulley mass.

### S-6 (should-fix) The drag's weight of the moving parts: «below a hundredth of a division» is false for LD 1 N; the fix is one parameter

`instruments_mechanical.py:37-38` and the record §6 state that taking the spring's weight along the plane with m_s/3
(the inertia's share) instead of m_s/2 (the static share) errs by m_s/6 g sin α, «below a hundredth of a division
here». `out/indep_checks.txt` I (by the chain of masses and by the engine's own trace with the block held on a 45°
board): LD 314 141 (division 10 mN, assumed m_s 1 g) −0.116 division at 45° (0.23 at the band's 2 g), 0.03–0.08 at
10–30°; the school 4 N 0.006–0.023 (to 0.046 at 4 g). Small, but the stated size is wrong by up to 20 times, and it
is avoidable: let `Incline.drag` take the moving parts' weight and inertia separately (`moving_mass` for M,
`moving_weight` for W_t; the dynamometer passes m_h + m_s/3 and m_h + m_s/2), which makes the static reading exact
(the chain's) and leaves only the dynamic Rayleigh approximation. Otherwise state the real size.

### S-7 (should-fix) Test gaps: 10 of 50 mutants survive

`out/mutants.txt` (none of these is among the builder's 37): M09 the force band not clipped at 0; M19 the Atwood
machine's start tested with μ_k (the test's non-starting pair, 150.5 g against 150 g, lies below both thresholds); M23 the `normal` key's sign; M27 the stick test
after a slip with μ_k instead of μ_s (with 0.4/0.3 and slack at 0° both stick either way); M29 the ledger without the
initial spring energy (every ledger test starts at u₀ = 0); M33 the cycle's `advance`; M36 an angle on a movable pull
admitted (it would then be ignored silently: `_directions` returns up for a moving sheave); M40 the overload stop 10 %
late (the test reads far beyond the range); M43 `trace` ignoring `zero_tilt`; M47 PASCO's mass. Fix: one assertion
each — an Atwood pair between the μ_k and the μ_s thresholds (it must not start); a slip ending with |F_net| between μ_k N and μ_s N (a turn case:
`extension0` large on a steep plane); a ledger on a plane with tan α > μ_s (u₀ > 0); `advance` = V·period; the
refusal of `pull_angle` with n moving and n − 1 fixed; a reading at 1.01 × range flagged; `trace` with `zero_tilt=90`;
every printed `PARTS` number against the record.

### S-8 (should-fix) Two of W08's «held at an angle» ways cannot be computed

The design's ways include «the dynamometer held at an angle (F cos φ)» across the bench. `out/w08_probe.txt`: Explore
«Lever» (24 points, bands), «Pulleys» (24, with the reading as held: hook up when pulled down) and «Incline» (24 runs of
10 s, the slowest 0.11 s), the lever's angled dynamometer, the start's jerk (events + `trace`), the pulley's work
(`lift_ledger`) and the lever's own weight off centre are all available. Missing: (a) a movable pulley whose free end is
pulled at an angle (`Tackle` refuses `pull_angle` unless the last sheave is fixed; FRP 9's movable-pulley lab with a
slanted dynamometer is the classic case: the two segments are no longer parallel); (b) the block dragged through the
dynamometer at an angle β above the board (`Incline.drag` has no angle; `steady_pull` has one, so only the steady
values, not the start's jerk or the wavering trace, exist for it). Fix: a `pull_angle` for the last moving sheave
(e_out at the angle, the bearing and the block's balance in 2-D: the block then tilts its segments, or state them
vertical as an idealisation) and a `pull_angle` in `Incline.drag` (N = W cos α − F sin β, the spring along β);
otherwise W08 must leave these ways out and say so.

### N-1 (nit) Two sha256 prefixes are wrong

FIPI 2015 is a5e6c3702e39313d…, not «a5e6c3702e393133» (`instruments_mechanical.py:108,115`, record §2); the textbook is
a65afd22fccba569…, not «a65afd22fccba547» (`instruments_mechanical.py:111,117`, record §2). Both files are the
builder's own downloads (same full hashes as this review's). Fix the four places.

### N-2 (nit) `PARTS`' titles and notes are plain strings

`instruments_mechanical.py:263-294`: unlike `INSTRUMENTS` (titles in `T()`), the parts' titles («LD 342 60 Lever, 1 m»,
«Friction block» …), `pivot`, `bearing` and `note` texts are English literals; W08 will show the kit's parts. Fix: wrap
the user-facing strings in `T()` and add their RU entries, or say in the docstring that a world translates them.

### N-3 (nit) LD's dynamometers default to «zeroed hanging», against LD's instruction

`Dynamometer(..., zero_tilt=0.0)` for every key, while `INSTRUMENTS['ld_314141'/'ld_314161']['values']` says «zeroed
as it is used» (LD's sheet: «set to "zero" … while the spring balance is suspended for use»). `s08_numbers.txt` (5)
and (6) give LD's rows «zeroed hanging, held along the board» (mean 0.216 N = μ_k N − w) without saying this is the
misuse of LD's instrument. Fix: for LD keys default the zero to the working angle (e.g. `zero_tilt=None` meaning «as
held»), or state in the record that those rows show the wrong zeroing.

### N-4 (nit) A slack thread leaves the moving parts on the block

`Slide` keeps m_mov in M and its weight in W_t while the thread is slack (`rigid.py:833-834`), though the hook then hangs
on the spring, not on the block, and the spring's force is set to 0 (the hook's weight would still stretch it).
Negligible for 7 g on 110 g; state it with the other idealisations (docstring, validity).

### N-5 (nit) Hypotheses in a core data module

`core.data_friction`'s validity calls its static/kinetic split and its felt values «hypotheses until measured», and the
felt band is assumed. `LAYERS.md` §1 admits numbers into the core «only with their source» and the core for accepted
physics. Either name them «declared values of a bench with their sources and bands» (which they are, after S-4), or put
the felt pair and the assumed band with the bench's other assumptions (`instruments_mechanical.ASSUMED`).

### N-6 (nit) `steady_pull` refuses all four pulls when only the start lifts the block

`rigid.py:777-778` raises for the whole call if any of «start», «drag», «hold», «lower» would lift the block. At a
steep pull (α + β > 90°) the start lifts it while «hold» is still a valid question. Return None (or a flag) per key
instead; note that «hold» then needs its own guard where cos β − μ sin β ≤ 0 (no pull at that angle holds the block;
now unreachable, `out/indep_checks.txt` G).

### N-7 (nit) `pair()` raises an uncoded KeyError

`data_friction.py:75`: `pair("wood_wood", "mid")` or an unknown surface raises a bare `KeyError`; the other refusals of
the step are coded. Refuse with `rigid.bad_input` (or a data code) and the admissible names.

## Not checked

The dynamic share m_s/3 of a dynamometer's spring in the stick–slip (a chain-of-masses dynamic model) — 2 g against
110 g, below the resolution of any reading here. The builder's whole-suite run was not repeated.
