# Review R-ELOR (AB3): the engine step E-LOR — `core.em.charge_orbit`, `theories.approx.dc_motor`, `theories.approx.clamped_wire`, copper wires, 3B's two supplies

**Status: awaiting processing.** Internal review (a subagent that wrote none of the reviewed code and none of the design),
begun and delivered 2026-12-26. Rules: `../README.md` («Rules for reviewers»). Not processed, not archived by the reviewer;
no `RESPONSE.md`.

## Scope (only what is new, owner 2026-11-28)

New or changed against commit ec1dd6c (the unchanged copy compared with `diff -rq`; nothing else differs):
`lfphys/lfphys/core/em/charge_orbit.py`, `lfphys/lfphys/theories/approx/dc_motor.py`,
`lfphys/lfphys/theories/approx/clamped_wire.py` and their tests; copper in `lfphys/lfphys/core/data_alloys.py` and
`lfphys/lfphys/theories/models/resistance_wire.py`; 3B's 1003308 and 1003312 and `LabSupply`'s changes in
`lfphys/lfphys/theories/models/instruments_electric.py`; 11 codes, 111 msgids of `lfphys/lfphys/locales/ru.json` (3 replaced),
the additions to three existing test files. Against the design (`lfphys/sources/explore_AB3_2026-12-25_design.md`, S30 §3, §4.3, §6;
read as the working copy, the integrator places it), `AGENTS.md`, `lfphys/LAYERS.md`. The builder's notes (`final.md`, outside
the repository) were read as claims to check; its texts for the shared documents are reviewed where they repeat a claim found
wrong here (S-1, S-2). sha256 of the reviewed files: `ab3/elor/review/out/reviewed_files.sha256` (working folder).

## Environment

Docker image `lfphys-viz`, CPU, 2 CPUs, 3 GB, low priority (`ab3/run.sh`), containers `lf-ab3-r-elor-*`; the mutants on copies
outside the snapshot. Scripts and outputs: `ab3/elor/review/scripts/` and `ab3/elor/review/out/` in the working folder (each script
with SPDX lines and `--help`):

| script | output | what |
|---|---|---|
| `orbit_checks.py` | `orbit_checks.txt` | 3B's tube with an own field (trapezoidal Biot–Savart) and an own implicit integrator in proper time; 400 random helices; crossings at a step's end; starts on a surface |
| `motor_checks.py` | `motor_checks.txt` | the line, 3000 steady states by root finding, 391 lifts against `expm`, a falling weight in the circuit, the starts of a run |
| `element_fuzz.py` | `element_fuzz.txt` | 300 operating points, 8 random voltages against an own event-driven integration, the sheet's rounding band |
| `loss_model.py` | `loss_model.txt` | which share of a viscous loss PHYWE's sheet admits |
| `rotor_checks.py` | `rotor_checks.txt`, `rotor_checks_DE.txt` | the coil's torque, brushes at every angle, `rotor_run` against RK4, `self_start` against a scan, `flick_speed` against bisection |
| `bow_checks.py` | `bow_checks.txt` | 8 random wires against own finite differences; a buckled wire under loads without a side |
| `copper_checks.py` | `copper_checks.txt` | copper wires against an own correlation and an own boundary-value problem; the DKI's cold values |
| `old_outputs.py` | `old_outputs_base.txt`, `old_outputs_snap.txt` | bit identity of what existed before |
| `mutants.py` | `mutants_0.txt`, `mutants_1.txt` | 65 single mutants, none of them the builder's 68 |
| `more_probes.py` | `more_probes.txt` | small edges |

Tests: the ten files of the builder's `fin.txt` rerun: 776 passed.

## Summary

**0 errors, 7 should-fix, 5 nits. Mutants: 36 of 65 killed; 10 of the 29 survivors change no result (a tolerance, a Jacobian, a
series near a double root); 19 show gaps (S-7).**

The physics is right wherever a second method reaches it: orbits, the motor line, the lift, the motor in a circuit with its
friction states, the coil's torque, the commutated run, the bow, the copper wire. The findings are: a statement about PHYWE's
sheet that the engine's own function contradicts (S-1), a contradiction inside 3B's sheet that was not seen because it stands
in a drawing (S-2), four edges where a wrong or arbitrary result comes silently or a refusal comes after minutes (S-3 … S-6), and
test gaps (S-7).

## What was confirmed (with numbers)

* [useful] **The beam tube.** Own field (96 angles × 5 × 5 filaments a coil, no elliptic integrals) and own 3-stage Gauss
  integrator in proper time: the diameter at eight settings of §6.5 equals the engine's to 10⁻⁶ mm, the half turn to 10⁻⁴ ns;
  0.744234 mT/A. 400 random helices (10 V to 500 kV, any field direction) against the analytic path: all 978 crossings of random
  planes found with their sense, times within 1.9·10⁻¹⁰ of a turn. A plane through the end of an accepted step: 736 of 736 found, none
  twice. The radiated share 1.7·10⁻¹⁴ a turn (the docstring's 2·10⁻¹⁴).
* [useful] **The motor line.** k and R from a 2 × 2 system; 3000 random steady states (both losses, either polarity, hanging or
  standing loads, a series resistance) by root finding: 4·10⁻¹⁴. The rounding band by an own loop: 4561 sets, 7.35–8.07 Ω,
  2.96–5.94 s, 7.3–15.0 %.
* [useful] **The lift.** 391 random lifts against the exponential of the augmented matrix, 100 of them at nearly equal rates:
  3·10⁻¹². The ledger closes to 3·10⁻⁷ at worst (L of 1–100 µH), 5·10⁻¹² for the bench.
* [useful] **The motor in a circuit.** 300 random operating points: 3·10⁻¹⁴. Eight random voltages with a weight in the air (up to nine
  changes of state, a brake, both losses): the same events in the same order, times within 5 µs at `reltol` 10⁻⁷, the ledger
  within 3·10⁻⁶. A weight that lands while its speed still changes: the landing's loss right to 2·10⁻⁵ of itself.
* [useful] **The coil.** The torque's size and sense against m × B in a uniform field and against an own path integral in the field
  of two loops; `rotor_run` against a fixed-step RK4 in eight random runs (V and R with a limit too): the same end, moving or at
  rest; `self_start` on 0.02° scans: no angle differs; `flick_speed` against bisection on the run: 3·10⁻⁵.
* [useful] **The bow.** Eight random wires (pulled, buckled, with a load that depends on place and bow) against own finite
  differences with 1600 intervals: 5·10⁻⁷ to 7·10⁻⁵, the finite differences' own error.
* [useful] **Copper.** The DKI's values as quoted (the sheet read again). Long wires with an own Churchill–Chu correlation and
  Sutherland air: within 0.3 K at 114 K. Short wires resolved by an own boundary-value problem: the lumped mean −0.5 to −1.2 % (claimed:
  within 1.5 %).
* [useful] **Old behaviour is bit-identical**: 1122 rows of constantan and brass wires with every option, a transient, the E3610A's
  elements and refusals with their texts, the catalogue's, codes' and data sets' old entries: equal hashes on the base and the
  snapshot.
* [neutral] Both supplies' technical data as printed; PHYWE's eight printed values; codes frozen and raised; every new text has a
  Russian entry that says the same; SPDX lines; no private path.

## Findings

### S-1 (should-fix) PHYWE's sheet does decide against a purely viscous loss; `rounding_band` answers with an empty list

`final.md` §3 and the STATUS text (o1) say that the sheet «cannot decide» between a constant and a viscous loss and that S30
must show 12 or 28 % at 4 V. Under the rounding the step itself uses (±25 rpm, ±0.005 A, the torque still printing as 5.0 mN m,
the power as 2.5 W), `rounding_band(sheet, loss="viscous")` keeps **0 of 14 641** sets (0 of 194 481 with n = 21): the viscous line
gives at least 5.12 mN m. A mixed loss is admitted up to a viscous share of 0.78; over these shares 100 g at 4 V has 7.3–21 %
(`loss_model.txt`), so 27.9 % lies outside what the sheet allows. The function returns the empty list silently, and a world that
takes `min`/`max` of it fails there. The torque is printed beside the two points: the sentence in `ABOUT["conflicts"]` («the ends
of what two printed points allow») is true only without it. Fix: say in the module and in the shared texts that the printed
torque excludes the purely viscous loss and that a mixed one is open up to about three quarters; give `rounding_band` a share
(or say that an empty list means the sheet excludes the model); let S30's band be the one of `loss_model.txt`.

### S-2 (should-fix) 3B's sheet prints «CLASS 2.5» on the 1003308's dials, and the scale ends and the limits that the step calls not printed

The technical data say «analogue, class 2», but Figs. 1 and 2 of the same sheet (p. 3, vector drawings, absent from the text
extraction) show the four dials marked «CLASS 2.5», with scales ending at 500, 50, 8 and 12 V and lamps labelled «50 mA», «50 mA»,
«3 A», «4 A». So: the class is contradictory (±10 or ±12.5 V on 500 V: 3.3 or 4.2 % at 300 V, in e/m the same); the claims «no
printed value» of the limiter (`instruments_electric.py:63`), «the sheet does not print the scales' ends» (`:1095`) and STATUS (o4) are
wrong, and what they assume is confirmed. The 500 V dial has 20 V divisions, the reading error of a pointer that `display` gives as
`step: None`. Fix: quote both classes and take one with its reason (2.5 is the wider), state the limits and the scale ends as printed,
give the pointer's division, correct (o4).

### S-3 (should-fix) A commutator without a dead arc and with brushes turned back never comes to rest: 20 000 events, then a refusal

`rotor_run` with `Commutator(0.0, brush_angle=-90°)` or −135° (the class's default dead arc is 0) in a uniform field, friction 0.3 of the
peak, from rest at 80°: the current changes its sign at an angle where the torque drives the coil back from both sides. The
coil's real motion ends there at rest; the code follows ever shorter passes through the edge (each 0.73 of the last one's speed)
until `max_events`: `motor.max_events` after 234 s and 81 s. With a dead arc of even 0.01° it rests correctly («dead») after 26
events. S30's arc is 15°, so its benches are not hit, but the default is. Fix: at an edge with the torque towards it on both sides, each
larger than the friction, and a kinetic energy below a small fraction of friction × angle, rest there (`why: "edge"`), or refuse a
dead arc of 0 with friction > 0 at once; a test at −90°.

### S-4 (should-fix) `Weight(start=...)` is ignored by `start="zero"`, and `start="dc"` begins with the weight already falling

The docstring: `start` is the weight's «height above the table at the beginning». With `Weight(0.1, 0.007, start=0.5)` at 0 V
`transient(start="zero")` puts the weight on the table (φ = 0: no fall, no event), and `start="dc"` begins at 0.5 m but
already sinking at the steady 0.82 m/s. Holding a weight up and letting it go, which is the way to show the motor as a generator, needs a
hand-made x with φ = start/radius (the tests do that). Nothing says so and the zero start gives a wrong result silently. Fix: a
method that returns the state at rest (e.g. `element.at_rest()` → {"M.phi": …}, or a circuit start built from it), or refuse a
`Weight.start` > 0 when the first state has φ = 0; say it in the docstring; a test of the three starts.

### S-5 (should-fix) A path that starts on a winding's surface goes through the winding

`trace` treats a start within 10⁻⁹ of the path's scale of a surface as «on it» and not as a crossing. For a solid (`Winding`) moving
inwards from such a start there is then no event at all: from r_in − 10⁻¹² m (or r_in exactly) with the velocity outwards the path
runs 10 cm through the coil to `t_end`, `stopped` None; 10⁻⁶ m earlier it stops at once, 10⁻¹⁵ m later it is refused. The same at the
bulb's wall for a path that leaves. Fix: for a terminal surface started on, look at the sign of the distance's first change: into a
solid refuse (`charge_orbit.start_inside`), out of a terminal sphere stop at t = 0 or refuse; a test.

### S-6 (should-fix) A buckled wire under a load that has no side bows to a side chosen by round-off

`clamped_wire.bow` refuses a buckled wire without a load because it may bow either way. A load whose part in the first buckling
mode vanishes is the same case, and there `f[0]` is a rounding rest of 10⁻¹⁹ that passes the test `lo > 1e-250`. The 0.376 mm wire
of 20 cm with a free strain of 10⁻³ under q = ±1 mN/m · sign(x), 50 mN/m · sin(2πx/L) or 0.1 N/m² · x bows by the full ∓4 mm:
−4.0087 mm with n = 40 and +4.0087 mm with n = 80 for the same load. S30's bench A (a magnet round the middle, the weight) always has a
side. Fix: compare |f₀| with the round-off of its own quadrature (e.g. 10⁻¹² Σ|w q φ₁|) and refuse with the same text; a test with sign(x).

### S-7 (should-fix) Test gaps: nineteen mutants that change a result survive

(`mutants_0.txt`, `mutants_1.txt`; the code is right in all of them where the checks above reach it.)
* `trace`: `max_step` ignored; the events of one step not sorted by time (two terminal surfaces in one step: the wrong one could
  stop the path); the «on the surface» distance 10⁶ times larger; the lower bound of `rtol`.
* `MotorElement.dissipated`: the viscous loss left out, the brake's friction left out (no ledger is checked for either).
* `MotorLine`: `rounding_band` with `loss="viscous"` computing the constant one; the bound of 10 % at 8 or 13 %; `loss_torque(0)` = the dry
  torque; the lift-off time missing among `hoist`'s times.
* The coil: `Commutator.sign` shifted by 0.02 rad (the drawing will use it); the branch for going back across the edge the coil stands on.
* Copper: `tcr` as a number ignored; `beyond_data`'s limit 1000 °C; k(T) taken at kelvins; the mean expansion to 200 °C (the one to 300 °C is asserted nowhere either; the data
  set says «every quoted value» is checked).
* The supplies: the 1003308's 8 V regulation ten times larger; `display`'s digits taken from the value instead of the range.

Fix: one assertion each.

### N-1 (nit) Cold copper: printed values replaced by extrapolation

`CU_ETP["data_range_C"]` starts at −100 °C and the comment quotes the sheet's rows from 20 °C on. The sheet also prints c_p 0.361 at −50 and
0.282 at −150 °C and k 435 at −100 °C; the module gives 0.380 (+5 %) and 394 (−9 %). It also prints 0.042 µΩ m at 300 °C (24 MS/m), 16 % above
the IACS line used (0.036), while saying its coefficient holds to 200 °C; the comment calls the resistivity merely rounded. Fix: add the
cold rows (or start the range at 20 °C) and name the disagreement at 300 °C.

### N-2 (nit) Inputs that are not checked

`MotorLine(I0=0)` is accepted and `best` then divides by zero (`ZeroDivisionError`); `steady(nan)` returns None, which means «stalled»;
`rotor_run(I=nan)` and `theta0=nan` raise uncoded errors; `buckling_strain(d, 0)` divides by zero; a surface with `direction=2` never fires.

### N-3 (nit) `RotorRun.at` outside the run answers silently

A coil still turning when its 0.05 s run ends has at(10 s) = its last state and at(−1 s) = its first; `Orbit.at` and `HoistRun.at` refuse. Fix: refuse
unless the coil has come to rest.

### N-4 (nit) A supply takes the motor's current back in the circuit, not in `rotor_run`

`rotor_run` states that the supply «takes no current back». In the circuit an E3610A turned down from 6 to 3 V under a turning motor absorbs
0.30 A (`more_probes.txt` B); a series-regulated supply does not. The supply's element is older than this step, but the motor is the first
load that drives it so. Fix: one sentence in `MotorElement`'s docstring (or a diode in the circuit where it matters).

### N-5 (nit) A number of `final.md` for the other emittance; the 1003312's digits

1 mm at 20 A is 121 K with the design's 0.22 and 125 K with the step's own default 0.135 (S30's F bench quotes it). That a
«3 digit» display shows 0.1 V and 0.01 A over its whole range is a reading of the sheet, not printed: say so beside the pointer's
assumption.

## Not checked

The whole engine suite (left to the integrator by the brief; the ten test files named above were run). Nothing was rendered: the step has
no drawing code. The sources are the builder's downloads (sha256 compared); no page was fetched again.

## Does it serve S30

Yes. The benches' ways through the interface were walked: the beam with its currents, a reversed coil, the bulb and the tilt
(0.06 s of CPU a turn); the lift at 4, 5 and 6 V read by the Fluke 87V from `hoist`'s own arrays (0.08 s); the motor behind the E3610A;
torque curves, means, starting angles, flicks, with leads, the commutator and the brushes at 45° and 90°; the bow with the strain from
`resistance_wire`. What is missing is S-4's start at rest and, for the drawer, S-1's band.
