# Response to review R-ELOR: the engine step E-LOR (`core.em.charge_orbit`, `theories.approx.dc_motor`, `theories.approx.clamped_wire`, copper wires, 3B's two supplies)

**Processed 2026-12-26** by step P-ELOR, a subagent that wrote neither the code nor the review (`../README.md`, rules for
responding), under the owner's delegation of 2026-12-25 (`AGENTS.md` §1). Worked in the review's snapshot (commit ec1dd6c plus
E-LOR); the integrator merges it and moves this folder to `reviews/archive/`. The review's text, scripts and outputs are
kept as delivered.

**Decisions: all 12 findings are right and fixed** (S-1 … S-7, N-1 … N-5); none rejected or deferred. Each was first reproduced on the
code as reviewed. In four of them the check changed the remedy or a number:

* S-1: the largest viscous share is 0.782 (0.78 in the review, from a grid of shares), and the exact ends of the band are given;
* S-5: the same rule also refused a path that starts on a coil's surface, 10⁻¹⁵ m inside by round-off, and goes *away* from it;
* S-6: the proposed threshold, 10⁻¹² Σ|w q φ₁|, would not have caught the review's own cases: the round-off sits in the eigenvector and is
  5·10⁻¹² of the load at the default 80 elements and 5·10⁻⁹ at 400. The mode is now made even, and then the threshold holds;
* N-1: the sheet's resistivity at 300 °C is contradicted by two independent sources, so the line is kept and the sheet's value named.

Corrections tagged [error in earlier]: S-1, S-2, S-3, S-4, S-5, S-6, N-1, N-5. Status per item as `AGENTS.md` §3.11.

## Environment and checks

Docker image `lfphys-viz`, CPU, 2 CPUs, 3–4 GB, low priority, containers `lf-ab3-p-elor-*`; mutants on copies outside the snapshot. Scripts
and outputs: `ab3/elor/proc/scripts/` and `ab3/elor/proc/out/` in the working folder (kept with the step's notes).

| script | output | what |
|---|---|---|
| `probe.py` | `probe_before.txt`, `probe_after.txt` | every finding's case on the code as reviewed and as processed |
| `loss_band.py`, `loss_band_ends.py` | `loss_band.txt`, `loss_band_ends.txt` | S-1: the band over the open shares on the engine's grid, and its exact ends by an optimisation with own formulas |
| `mode_noise.py`, `odd_load.py` | `mode_noise_*.txt` | S-6: the round-off of the first mode against the number of elements; odd loads of growing size |
| `diode_back.py` | `diode_back.txt` | N-4: the current back through a diode in series |
| the new tests on the code as reviewed | `new_tests_on_old_code.txt` | they fail there |
| `mutants_proc.py` | `mut_R_*.txt`, `mut_F_*.txt`, `mut_B_*.txt`, `mut_last.txt` | the review's 65 mutants (3 through a successor, their text changed), 49 that undo or bend the fixes, the builder's |
| the review's scripts, unchanged; two copies without the start that is refused now | `rev_*.txt`, `rev_*_adapted.txt` | what moved |
| the builder's `elor_numbers.py`, `bitident.py` | `elor_numbers.txt`, `bitident.txt` | the design's numbers; the old behaviour |
| pytest | `tests_step.txt`, `tests_dep.txt`, `tests_viz.txt` | below |

Results in brief:

* **Tests.** The step's ten files **793 passed** (776 before); the eleven other engine files that use a changed module 624 passed; the benches of s24, s25, s26, s27,
  s32, s46: 545 passed, 1 skipped (a slow solve, on request only); `test_engine_modules`, `test_registry_measurables` and `test_i18n`'s static checks 387 passed. On the code as reviewed 19 of the
  new or changed tests fail, at least one for each of S-1 … S-6, N-1 … N-3.
* **Mutants.** The review's: **57 of 65 killed** (36 before), among them all nineteen of S-7; the 8 left (`SAMPLES`, `reach`, two scales of the tolerance, two of the series, the
  restart after "top", a Jacobian entry) are of the review's ten that change no result. The fixes': **47 of 49 killed**; one of the other two finds the rest at the edge one swing later (10⁻⁹ rad), one leaves the last
  10⁻⁹ of the energy unbooked. The builder's: 71 of the 71 that apply.
* **Nothing else moved.** The review's independent comparisons give the same engine numbers (orbits, 3000 steady states, the lifts, the circuit's runs, the coil, eight wires, copper above 20 °C); its scripts
  `orbit_checks`, `motor_checks`, `rotor_checks`, `more_probes` and `loss_model` now stop where they meet a new refusal, which is the finding they show. The design's numbers (`elor_numbers.txt`) are identical, the old behaviour is bit for bit the
  base's (`bitident.txt`: 2831 numbers, one hash; `old_outputs.py` too).
* `locales/ru.json`: 17 entries new, 7 of the step's own replaced; no code added (two descriptions in `codes.py` say more).

## Findings

### S-1 — PHYWE's sheet decides against a purely viscous loss — **fixed** [error in earlier]

**Verified:** `rounding_band(sheet, loss="viscous")` gave 0 sets, the constant loss 4561; the viscous line's torque is 5.115–5.556 mN m within the
rounding, the sheet prints 5.0 (4.95–5.05).

**Change** (`dc_motor.py`): `loss` may be a number from 0 to 1, the viscous share of the no-load torque, M_loss = k I₀[(1 − share) sgn ω + share ω/ω₀]; the two
names are its ends and give the same bits as before. `rounding_band` refuses a model that no set fits (`motor.sheet_inconsistent`, with
the torque's range) instead of returning an empty list. New `open_shares(sheet)` → (least, largest) share the printed torque and power
leave open: **0 to 0.782** for PHYWE's motor. The module's text, `ABOUT` (validity, conflicts), `MOTORS`' comment and the shared texts in the step's `final.md`
(§3, STATUS (o1), the note for S30) say so; «cannot decide» and «12 or 28 %» are gone.

**The band** over the rounding and all open shares, 100 g by 0.80 m (exact ends; constant loss alone in brackets): 4 V 7.2–21.5 % (7.2–15.1), 5 V 22.0–34.4 % (22.0–28.6), 6 V
31.9–42.8 % (31.9–37.6), R 7.35–8.21 Ω. It takes the digits as one motor's rounded readings; the spread between motors is not in it.

**Verification.** `test_the_printed_torque_bounds_the_loss_model` (the sets against loops written in the test, the limits against `rounding_band` on either side,
a sheet that excludes the constant loss instead); the closed-form lift, the operating point and the ledger with shares 0.4–0.6 against integrations.

### S-2 — «CLASS 2.5» on the 1003308's dials, its limits and scale ends printed — **fixed** [error in earlier]

**Verified** by rendering the sheet's pages: «CLASS 2.5» on all four dials in Figs. 1 and 2, scales to 500, 50, 8 and 12 V with five divisions between two
numbers, lamps labelled 50 mA, 50 mA, 3 A, 4 A; «Displays: analogue, class 2» in the technical data.

**Change** (`instruments_electric.py`): taken **2.5**, the mark on the instrument itself and the wider band; the other is kept beside it
(`class_in_text`) and in the catalogue's text. `display` gives ±12.5 V on 500 V and the scale's division (20, 2, 0.4, 0.6 V) as `step`. The docstrings
and STATUS (o4) no longer call the limits and the scale ends unprinted. For S30's lab 4: 4.2 % at 300 V in U and in e/m, 2.1 % in the radius (was 3.3 and 1.7 %).

### S-3 — a commutator without a dead arc never came to rest — **fixed** [error in earlier]

**Verified:** −90° from 80° and 90°, −135° from 80°: `motor.max_events`.

**Change:** `rotor_run` ends at an edge towards which the current turns the coil from both sides by more than the friction, once the next swing would be
smaller than `EDGE_SWING` = 10⁻⁹ rad: rest with `why: "edge"`, the last 10⁻⁹ of the energy booked as friction. The swings are a
geometric series, so the end is the limit of the motion and not a cut of it.

**Verification.** 139.1 ms after 62 events and 285.4 ms after 46, the ledger's residual 10⁻⁹ of the work.
`test_a_coil_held_at_the_commutator_s_edge`: the time against the series summed in the test, the friction's work against ΔΨ, a coil set down on the edge,
friction above the torque, brushes turned forward (not held), the edges of a dead arc (rest in the arc).

### S-4 — `Weight(start=...)` ignored by `start="zero"` — **fixed** [error in earlier]

**Change:** `MotorElement.at_rest(circuit)` returns the first state at rest with the weight at its height: `circuit.transient(t, start=element.at_rest(circuit))`. A
run whose first state has the weight on the table although its `start` is above it is refused (`motor.bad_input`, with the height). The docstring
of `Weight` names the ways to begin, `start="dc"` included (already moving at the steady speed: that is what an operating point is).

**Verification.** `test_the_three_starts_of_a_weight_in_the_air`: refused; from rest against the closed form ω∞(1 − e^{−t/T}) and its height; "dc"
at ω∞; a weight the friction carries; a weight that stands on the table still starts from "zero".

### S-5 — a path that starts on a winding's surface went through the winding — **fixed** [error in earlier]

**Verified**, with one more case: from 10⁻¹² m inside r_in *away* from the coil (into the bore) the path was refused as a start inside.

**Change** (`charge_orbit.trace`): a surface the path starts on (to 10⁻⁹ of the path's scale, on either side) stays «on» until the path has left it, and the side
it leaves to decides: into a solid, refused (`charge_orbit.start_inside`); out through a terminal sphere (or in, for `direction` −1), a crossing
and the end of the path at t = 0; anything else is no crossing, as before.

**Verification.** `test_a_start_on_a_solid_body_s_surface_and_on_the_bulb_s_wall`: five distances from −10⁻¹² to 10⁻¹² m on all four faces, both ways; the
bulb's wall both ways; a sphere that is not terminal. A plane 10⁻⁶ and 10⁻⁷ of the path ahead still stops it.

### S-6 — a buckled wire under a load without a side — **fixed** [error in earlier]

**Verified:** −4.0087 mm at n = 40 and +4.0087 mm at n = 80 for sign(x). The part of an odd load in the first mode is not the quadrature's round-off but the
eigenvector's asymmetry, 5·10⁻¹² of Σ|w q φ₁| at n = 80 and 5·10⁻⁹ at 400 (`mode_noise_before.txt`).

**Change** (`clamped_wire.py`): the first buckling mode is made exactly even; then the rest is ≤ 2·10⁻¹⁶ at every n from 4 to 600, and a part below 10⁻¹² Σ|w q φ₁|
counts as none: refused as without a load («give it a load that pushes it to one side»).

**Verification.** `test_a_load_that_pushes_a_buckled_wire_to_neither_side`: sign(x), a sine and a linear load at n = 4 to 400; 10⁻⁸ of the load to one side
chooses it. Below the buckling strain, and under an odd load so strong that its own bow takes up the strain, the answer is unique and is given.

### S-7 — nineteen mutants that change a result survive — **fixed**

One assertion or more each (`test_dc_motor`, `test_charge_orbit`, `test_resistance_wire`, `test_instruments_electric`): the largest step and its default; two terminal
surfaces in one step listed in either order; a surface just ahead; `rtol`'s lower bound; the ledger with a brake and a mixed loss; `loss_torque` at rest;
`rounding_band` at other losses than the constant one; the 10 % bound from both sides; the lift-off time among `hoist`'s times; the commutator's sign on both sides of every edge and the step back across one; `tcr` as a number,
`beyond_data` at 299 and 301 °C, k(T) through the wire, all three mean expansions; the 8 V output's regulation; a small value on the
three-digit display. All nineteen are killed, and two of the ten that the review counted as harmless (a plane's normal of any length, the highest
harmonic kept).

### N-1 — cold copper — **fixed** [error in earlier]

The sheet's rows are in: c_p 0.282 and 0.361 J/(g K) at −150 and −50 °C, k 435 W/(m K) at −100 °C (before: 0.380 and 394 by extrapolation). Nothing at or above 20 °C moved.
The sheet's 0.042 µΩ m at 300 °C is named in the comment and in the data set's validity and not used: the IACS line gives 0.0362, Roeser's
measurements (`COPPER_ROESER_R_OVER_R0`) 0.0365, Matula's recommended values (J. Phys. Chem. Ref. Data 8, 1147 (1979), Table 2, read in NIST's copy) 0.0360. A test holds the
three together within 1.2 % and the sheet 16 % above.

### N-2 — inputs that are not checked — **fixed**

Coded refusals: `best` of a motor without losses, voltages, currents, angles and speeds that are not finite (`steady`, `stall`, `mean_torque`, `self_start`, `flick_speed`, `rotor_run`, a
commutator's brushes), `buckling_strain` without a length, a surface's `direction` other than −1, 0, 1. `MotorLine(I0=0)` stays allowed (an ideal motor).

### N-3 — `RotorRun.at` outside the run — **fixed**

Refused (`motor.bad_input`) before 0 and after the end, unless the coil has come to rest, when its last state holds for good.

### N-4 — a supply takes the motor's current back — **fixed** (documented)

Said in `MotorElement`'s docstring with the way out, a diode in series (−0.31 A = (3 V − kω)/R at the switch). `test_a_supply_turned_down_…`: the current back, and
with a 1N4007 none beyond its own stored charge (0.27 µC, 0.9 µs), the motor running down on its friction. The supply's element itself is older and unchanged: a one-way output is an open item for STATUS (o8).

### N-5 — a number for the other emittance; the 1003312's digits — **fixed** [error in earlier]

`final.md`: 1 mm at 20 A 125 K with the default surface, 121 K with ε = 0.22; both asserted in `test_a_copper_wire_heated_by_its_current`. `display`'s docstring and STATUS (o4) call the 0.1 V and 0.01 A over the whole
range an assumption («2 x 3 digit LED» is all the sheet says).

## Not done

* The whole engine suite: the integrator's, on the merged tree.
* [neutral] What the review left unchecked stays so, except the two sheets read again here (3B's pages rendered, the DKI's rows) and Matula's tables.
