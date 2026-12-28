# Response to review circuit-newton: Newton's tolerance, the restart, u45's inverter

**Processed 2026-12-28** by the integrator, who wrote the code under review and none of the reviews. The review came in
twelve rounds, each only on what was new since the one before; each round's findings were checked by a second reader before
they were processed, those of the short last one by the integrator. The review's texts are kept as delivered.

**Decisions:** every finding was reproduced first; all are accepted, some cured otherwise than proposed, as said
there. Eighteen of the errors were made by versions of the fix, most of them by curing the one before; the first five: R-1 (the ideal source's current wrong at a real gate's edge), F-1 (the threshold
that cured it dropped real small capacitances), S-1 (without a threshold a vanishing capacitance brought the rounding
back), M-1 (Newton stopped after one linearised step, the source's equation gone from its residual), T-1 (a floor raised
at a stall dropped the charges of other elements). After S-1 the approach was given up rather than patched again: singular
vectors of the scaled ∂q/∂x cannot give the weights of Kirchhoff's law of a floating group when its capacitances span more
than sixteen decades, and an ideal source's current has no place among the equations of a restart. The restart now
eliminates the capacitances from the smallest up (`_Split`) and takes an ideal source out together with its node
(`_supernodes`). After T-1 the second idea was given up, that a fast charge is dropped: it goes through two backward Euler
steps, together of the shortest length (`_spans`), every other charge is held. The sixth round found that runs could stall without end
(U-1 and the second reader's find): the reason lay in the error test, older than the change, and was taken out there. After K-1, the
fourth defect of one kind, the third idea was given up, that a fast charge belongs to a node: what is held, fast or gone is a combination of
nodes, as the elimination finds them. V-1, the second reader's own find in the first round,
is older than the change: a restart where a junction without CJO blocks lost Kirchhoff's law of the nodes it joins (a
single MOSFET's turn-off beside a source with a series resistance; a capacitor-coupled node with a clamp diode) [error in
earlier]; no world has such a circuit. What is left open: STATUS V61 (cn).

Names: **N**, **R** the first round (engine; restart and second solver), **V** its second readers' own find, **F**, **W** the
second round (engine; the world), **S** the third, **M**, **L** the fourth (the restart's mathematics; the circuits and
tests), **T** the fifth (stalls), **U** the sixth (the restart's fast charges), **X**, **Y** the seventh (the error test at its
rounding; supplies), **Z**, **P** the eighth and **K**, **Q** the ninth (the fast charges' neighbours; supplies), **A**, **B** the tenth (the
restart by combinations; stalls and supplies), **C** the eleventh (the edits after the tenth), **D** the twelfth (the edits after
the eleventh).

## Checks

Docker, CPU only, one or two CPUs and 3–4 GB each.

| check | result |
|---|---|
| `test_circuit_devices.py`, `test_circuits.py`, `test_tline.py` | 247, 41, 35 passed |
| `test_circuits_ac.py`, `test_circuits_dc_balance.py`, `test_cell.py`, `test_circuit_parts.py` | 123 passed |
| `test_iron_core.py`, `test_clamped_wire.py`, `test_thin_wires.py`; `test_dc_motor.py`, `test_resistance_wire.py`, `test_codes.py`, `test_instruments_electric.py` | 66 passed; 254 passed |
| the worlds with circuits: s24, s25, s27, s30, s31, s46, r14, u45; s26, s32 | 59, 455, 45, 78, 37, 52, 7, 13 passed; the 75 skipped need a built atlas or recordings and run in CI's build; s26 and s32 (up to an hour each): 36 and 34 passed on the ninth round's code, on the last one they run in CI before the deploy |
| the new tests on the code before | the ideal source's five, the single switch's five, the small capacitance's, the line's two and the factored body-diode cases fail there |
| random half bridges with the factored solver (`fs.py`, seed 5), a stage off by 1 % of the load | first reviewed version 10 of 40 at `reltol` 10⁻³, 9 of 21 at 10⁻⁶; now 0 of 40, 0 of 20 |
| the single switch, both edges (`one.py`, seeds 4 and 11, 110 with a DC point) | now 0 restarts wrong; with F-1's version 15 of 19 turn-offs of seed 4 |
| an ideal source across capacitances (`miss.py`) | the case recognised in 120 of 120, the source's current kept to 4·10⁻¹⁵ A |
| u45's inverter, the atlas's eight points, against the second solver | THD within 1 %, V₃ and V₅ within 3 % |

## First round

### N-1 (should-fix) — the factored solver still passes unsolved stages — **fixed**
Two causes, both as found. The rounding test took |J| of the last factorisation, made at an overshot junction: it takes the
present matrix (`_jacobian`). Woodbury's solution was used without a check of its own: `_corrected` tests its residual
(10⁻⁶ of the right-hand side and the rounding of the terms) and refactors otherwise. Four factored cases of
`test_a_body_diodes_stage_is_solved_at_a_loose_step_tolerance`.

### N-2 (should-fix) — 10⁻⁶·|x| is a tolerance on the node's voltage — **fixed**
First only stated; after the fifth round the tolerance on a node got a ceiling of 1 mV (`NEWTON_VSTEP`): 32 random half
bridges at 30 kV with 9 unsolved stages before have none, 8 at 300 kV with 3 have none, in as many steps
(`test_a_body_diodes_stage_is_solved_at_a_high_voltage`). No world is above 400 V, where nothing changes.

### N-3 (nit) — a stalled step behind a line ends in a TypeError — **fixed** [error in earlier]
`LineTransient._restart` takes the stall's time and passes it on; `test_a_diodes_recovery_behind_a_line_ends_with_its_snap`.

### R-1 (error) — the ideal source's current is not kept — **fixed** [error in earlier]
The source's node is taken out with the source, and the current computed afterwards from the node's own row
(`_supernodes`, `_source_currents`). Kept at the left limit's value, as the first versions had it, it was an approximation:
at a gate's edge the capacitances' current belongs to it (−1.8 mA with both switches off). Three gate-edge cases against
the same circuit with 1 µΩ in the bus a picosecond later.

### R-2 (should-fix) — the test covers only a null step — **fixed**: the gate-edge cases above.

### R-3 (should-fix) — series inductors no longer refused beside an ideal source — **fixed**
With the sources' currents out of the equations a singular matrix has only the circuit's own reasons; a test of the refusal's name.

### R-4 (should-fix) — a jump of the ideal source not refused by name — **fixed**: the refusal names the source's current; a test.

### R-5, R-6, R-7 (nits) — the reference's start, its C transcription, its run time — **fixed** in the script's and the tests' texts.

### R-8 (nit) — an SVD at every Newton iteration of a restart — **accepted as it is**
A restart takes about 1.5 to 2 times as long as the published engine's: 1.0 ms with one diode (0.7), 7.8 ms in a half bridge
of two MOSFETs (3.7), 15 ms in u45's converter with 39 unknowns (9.3), on a loaded machine; a run has a few restarts for
thousands of steps.

### V-1 (error, older) — a single switch's turn-off restarts wrong — **fixed** [error in earlier]
A quasi-static row's charge was taken out of its row but not out of the others; both now (`_reinit`). Five closed-form cases
(`test_a_single_switchs_edge…`; two of them replaced after S-2) and the capacitor-coupled node (S-7).

## Second round

### F-1 (should-fix) — the clean-up drops a real small capacitance — **fixed**
First as proposed, by structure and not by size; that version fell to S-1. The elimination has no threshold on the weights.
The review's circuit is a test, against its closed form (relative 10⁻⁶). The second reader's caution (a one-way coupling
inside a block): such blocks (a transformer with leakage in only some windings) still go by singular values; the third
round found no element with which they lose a weight.

### F-2 (nit) — «9 % in the diode's energy» — **fixed**: the text says what was compared and that neither tolerance is better there.

### F-3 (nit) — the present matrix is not guarded by a test — **fixed**: a test follows what `_newton` gives to `_at_roundoff`.

### F-4, F-5, F-6 (nits) — the module's docstring, the gate-edge test's numbers, the reference's start — **fixed**.

### W-1 (should-fix) — «within 1 %» is the THD's only — **fixed**: V₃ and V₅ within 3 % (READMEs, STATUS).

### W-2 (should-fix) — the table's row loses its content at |H| — **fixed**: the bars are escaped in both READMEs [error in earlier].

### W-3, W-4, W-5 (nits) — the test's reason, a comment, the bipolar values — **fixed**.

### W-6 (nit) — STATUS (cl) still open — **done** in the same commit.

### W-7 (nit) — CI's times — **watched**: `MINUTES` of `site/plan.py` is taken from the run after the deployment.

### The second reader's own find (should-fix) — the harmonics' test never runs in CI — **fixed** [error in earlier]
u45 joins the build job's «built worlds' own tests». Run first on the recordings of the site as it was, three tests of the
converter failed there: the peak without the resonant inductor, the refused full load and the count of settled points: they now hold for what is computed (21
points, none refused, 112–183 V without the inductor in two builds)

## Third round

### S-1 (error) — a vanishing junction capacitance brings R-1 back — **fixed** [error in earlier]
The proposed line cures this circuit and not all of its kind (12 and 39 of 1500 in the second reader's scans). A version with
a threshold on the null vectors' weights was tried and did not either. The split is now an elimination and the ideal source
is out of the equations (Decisions above): on the second reader's three scans 1500 of 1500 circuits each are right, where
the published engine is wrong or refuses in 763 to 1500; `test_a_vanishing_junction_capacitance_beside_an_ideal_source…`.

### S-2 (should-fix) — the V-1 test does not guard V-1 — **fixed**: two of its sets replaced by the proposed ones, which fail on the published engine.

### S-3 (should-fix) — 3454 A belongs to a version never published — **fixed**: the texts give the published engine's −5981 A instead of 20.2 A.

### S-4 (nit) — no test needs the split by blocks — **fixed**: the floating pair beside the half bridge is the gate-edge test's third case.

### S-5 (nit) — a stray capacitance refused as a jump — **fixed**: with the source out of the equations nothing is left to refuse; five values of the capacitance are a test.

### S-6 (nit) — «the private build» — **fixed**.

### The second reader's finds
* **error**, the same loss without an ideal source, in one of two orders of the elements — **fixed** [error in earlier] by the
  elimination; `test_a_coupled_node_with_a_blocking_clamp_diode…`, both orders, three circuits. Such a circuit's later steps
  may still be refused as a stall, or end in nonsense with `tellegen_excess` near 1 (2 of 36 full runs; 8 of 36 with the
  published engine), where the clamp has neither RS nor CJO: STATUS V61 (cn).
* **should-fix**, V-1 is not about MOSFETs only — **fixed** in the comment, this circuit is a test.
* **nit**, 10⁸ A in `_split`'s docstring — **fixed**: the published engine's −5·10²⁸ A.

## Fourth round

### M-1, L-1 (error) — a restart accepts one linearised step — **fixed**
With the source's equation out of the residual, a residual at its rounding said nothing about the source's step. It counts
only once the sources have their values and the step is a correction (≤ 10⁻³ of the state). `test_a_clamp_beside_an_ideal_bus…`
(4.9999 V instead of 0.5977 V on the version reviewed), M's case A right as before.

### M-2 (error) — a joined group's own capacitance left as rounding — **fixed**
`_Split` takes the capacitances of the joined matrix from what did not cancel (`own`), a group tied by less than 10⁻¹¹ of
it is let go; the second reader's circuits with one floating source are right too.
`test_the_split_of_a_joined_group_forgets_the_capacitances_inside_it`.

### M-3, L-4 (error / should-fix) — the weights suffer a cancellation — **fixed**
The elimination now carries the capacitances to ground and the couplings apart and only adds (Grassmann, Taksar and Heyman):
the weights of a floating chain are 1 exactly, `test_the_split_of_a_floating_chain_of_capacitances`.

### M-4 (should-fix) — a real impulse passes — **fixed**: `_impulses` compares the charges before and after, not the capacitance at the new state (see T's second find).

### M-5, M-7 (should-fix, nit) and the second reader's find — a supply above its current limit, a small step refused — **fixed**
A supply found above its limit is taken at the limit and the state solved again; an impulse its limit forbids starts it in
constant current: `test_a_supply_with_a_current_limit_charges_a_capacitance_at_its_limit`. A step down is refused by name (it
takes no charge back).

### M-6 (should-fix) — the source's slope over a millionth of the run — **fixed**: `Waveform.slope`, analytic for every waveform the engine has; a test in runs of 2 µs, 1 ms and 10 s.

### L-2 (error) — the «Limit» sentence is false — **rewritten** after the restart's last change, against runs: what is left is a junction with neither RS nor CJO.

### L-3 (should-fix) — no test guards the elimination and the impulse's second condition — **fixed**: the tests of `_Split` and of the diode emptied by an ideal source.

### L-5 (should-fix; a nit for the second reader) — the 10⁻¹¹ is not said — **fixed** in the module's text.

### L-6, L-7, L-8 (should-fix, nits) — numbers in the tests' texts — **fixed**, the published engine's rerun case by case; the stray capacitance's bound is 0.2 mA.

### The second readers' finds
* **error**, NaN from a subnormal ∂q/∂x (a MOSFET on 19.25 V) — **fixed**: the inverse by scaled rows is gone (`_Split.solve`); Tellegen's measure
  of a state that is not finite is infinite instead of 0 [error in earlier].
* **error**, one floating source loses its group — with M-2. **error**, the clamp beside a bus — with M-1. **error**, the supply above its limit — with M-5.
* **should-fix**, older: `Circuit.periodic` by shooting refuses an ideal source across device capacitances (its finite
  differences move the bus) — **open**, a refusal; STATUS V61 (cn).

## Fifth round

### T-1 (error) — the raised floor drops real charges — **fixed**
Reproduced (a 100 pF on 100 V behind 5 mΩ: 0 V after the stall). No charge is dropped any more: see Decisions. Of 784 random
recoveries none is refused, all pass at the first try, the end within 203·reltol of an independent integration;
`test_a_recoverys_end_leaves_the_other_charges_alone`, also with two recoveries.

### T-2, T-3 (nits) — the test's and `_charged`'s numbers — **fixed**: +10.5 A and +0.50 A, the published engine on the test's own circuits.

### T-4 (nit) — texts still say one re-initialisation — **fixed**. ### T-5 (nit) — a pickled transient — **fixed** by class-level defaults.

### The second reader's finds
* **error**, a recovery early in a long run refused — **fixed** with T-1; `test_a_recovery_early_in_a_long_run`.
* **error**, an impulse through an ideal source no longer refused — **fixed** with M-4; `test_an_ideal_source_that_empties_a_diode_at_once…`.

### Found while processing
* A junction that is quasi-static before an edge and conducts after it took its diffusion charge at once from the node beside
  it: a 70 V bus of 16 pF up by 2.16 V, −2156 A in its 1 mΩ, in every version and the published engine [error in earlier] —
  **fixed** by the backward Euler step; `test_a_junction_that_an_edge_turns_on_takes_no_charge_from_the_bus`.
* A step's stage was accepted at 10⁹–10¹⁵ V, where 10⁻⁶·|v| is kilovolts and every residual is rounding (the published
  engine too) [error in earlier] — **fixed**: 1 mV at most on a node, and a residual at its rounding counts only where the
  nodes move by less than 10 mV; `test_a_state_thrown_far_off_is_not_a_solution`. Such circuits (4 mF beside a junction's
  picofarad) stayed slow until the sixth round (U-4).
* Older: `circuit.no_dc` by the rounding of its own check, a leakage current through an ohm at hundreds of volts — **open**, a
  refusal; V61 (cn).

## Sixth round

### U-1 (should-fix; high for the second reader) — a limited supply hangs when it arrives at its voltage — **fixed** [error in earlier]
Reproduced: 200 stalls and more, each 3·10⁻¹⁶ s after the last. The supply's current falls at the arrival from the limit
to what the circuit asks: no step across it passes the default error test, and the step across it that a stall lets pass
left a q̇ (−0.12 A) that threw the next one back to the limit. The arrival is now an event of the supply (`VSource.events`),
located like the others and re-initialised; no stall is left there (14 steps in the reviewer's case 1, 97 instead of 408 with
27 stalls on a MOSFET at 300 V). Of 609 random supplies (`supscan.py`) none is slow or refused. A run that
creeps on without end is refused as well (as a count of stalls close to each other: Y-4, P-1).

### U-2 (should-fix; a nit for the second reader) — the states' error test steps over the constant current — **fixed** by the same event
Both norms now take the same 45 steps for 0 to 10 V, ledger 1.3·10⁻⁵ (0.011 before; 1.5·10⁻⁴ for 0 to 0.5 V, 1.6 before).
Since the seventh round the supply stays at its limit within a step, and no step crosses the arrival at all.

### U-3 (should-fix) — the supply's test does not guard `held_mode` — **fixed**: 0 to 10, 5 to 5.5 and 0 to 0.5 V, both norms, reversed terminals; all nine fail on the version reviewed.

### U-4 (should-fix) — «10 µF is no trouble» is false — **fixed at the cause**, the sentence is gone
The floating node's estimate of the error was the rounding of the large capacitor's charge. The sixth round let such estimates
pass (see the second reader's find); the seventh took the rounding out at its root (X-1).
Now the 108 coupled nodes with 10 µF and 4 mF run right (before 24 of 36 without RS and CJO, the others slow), and the
floating rectifier with 10 µF too: `test_a_large_capacitance_beside_a_junctions_small_one`,
`test_a_floating_rectifier_with_a_large_reservoir`.

### U-5, U-6 (nits) — a slow charge moves by two spans; a small capacitor current dropped — **fixed**, the
first in two attempts (holding such charges in the second step was wrong, the second reader's find of the seventh round: now two
steps of half the span); one test for both (at t = 1 s one span of 10⁻¹² s, Kirchhoff's law to 10⁻⁹ A).

### U-7, U-8 (nits) — 5.04 ns; the published engine with the default test — **fixed** in the tests' texts.

### The second reader's find (high) — an ordinary half bridge on an ideal bus runs without end at the default settings — **fixed** [error in earlier]
Reproduced with both MOSFETs at 12, 48 and 400 V. The cause is not the recovery's flag but the test: the ideal source's
current is C·dv/dt, on a step of 10⁻²⁰ s the rounding of the charge (0.08 A against 10⁻³ asked), and a shorter step makes it
larger. An estimate within its own rounding now refuses no step (`_est_rounding`; as first
written the rule excused real errors, X-1: since the seventh round it is asked of algebraic unknowns only). The half bridges
tried (two parts, 12 to 400 V, `reltol` 10⁻³ to 10⁻⁶) run, 30 of 30 without a stall. The published engine refused these runs. In a period of u45's
converter the rule is never asked.
`test_a_half_bridge_on_an_ideal_bus_runs_with_the_default_error_test`.

## Seventh round

### X-1 (error) and the first second reader's find (error) — the rounding rule excuses real errors — **fixed** [error in the sixth round's fix]
Reproduced: 1 µF behind 5 mΩ discharged through 30 GΩ came out 1300·`reltol` off, a node of a floating 400 V group tied to the
ground by 1 GΩ 32 % off (in the second reader's circuit; 16 % in the test's: Z-3), without a sign. The rule compared the estimate with a bound that takes the rows' errors as
independent, and it was asked of charges, whose error the run carries on. Two changes. (1) The rounding the rule was made for
is gone at its root: the charges enter each step as differences from its start, taken in every element before they are added at
the nodes (`_tr_bdf2`, as SPICE's elements do). Before, the rounding of a large charge (10⁻²¹ C of 10 µF) differed between the
two nodes it joins and stood there as a voltage ε q/(d h G) that grows as the step shortens; that was the cause of the stalls
with 10 µF and 4 mF of U-4 too. (2) The rule is asked only of the unknowns without a charge (an ideal source's current), with
a bound summed element by element, so that what cancels in an element cancels in the bound. The reviewer's discharges are back
at 1.5·10⁻⁵ to 2.4·10⁻⁴ at `reltol` 10⁻⁶; the floating group is right with a tie of 10 pF and refused as a stall with 10 MΩ and
1 GΩ (the common voltage is lost in the matrix at such steps: STATUS V61 (cn)), wrong in none.
`test_the_error_of_a_high_impedance_node_is_tested_beside_a_small_resistance`, `test_a_weakly_tied_group_is_right_or_refused`.

### X-2 (should-fix) — the docstring's reason is false — **fixed**: the sentence went with the rule it explained.

### X-3, X-4 (nits) — −0.018 A, not −0.027 A; two cases ran before — **fixed** in the tests' texts.

### The second reader's find (error) — a capacitor charged through a 1N4007 beside a blocking MOSFET is refused — **fixed** [error in the sixth round's fix]
Reproduced (39 of 84). At a restart the second backward Euler step held the slow charges (U-5), and the fast ones beside them
settled towards nodes that stood still, without their C·dv/dt. Now all of them go through two steps of half the span: 120 of
120 run. `test_a_capacitor_charged_beside_a_blocking_mosfet`.

### The second reader's find (error) — a limited supply with a diode and a series resistance is refused at its arrival — **fixed** [error in the sixth round's fix]
Reproduced (39 of 45 pairs of supplies). The supply changed over within the step whose end was being sought, at a corner where
Newton does not converge. A supply that starts a step at its limit now stays there to the step's end, above its voltage if need
be, and the crossing is the event (`_step`): 74 of 74 pairs run (18 of 42 on the published engine). Found on the way: the row of
an idle ideal source, whose terms are 0, never counted as at its rounding (`_at_roundoff`), and a junction without a series
resistance was not limited in Newton's iteration (`Diode.limit`) [error in earlier].
`test_a_limited_supply_charges_a_capacitor_with_a_series_resistance_through_a_diode`,
`test_a_junction_without_series_resistance_is_limited`.

### Y-1 (error) — a user's action at a limited supply's own falling edge is lost — **fixed** [error in the sixth round's fix]
Two causes, both taken out: the event read the supply's voltage after the edge at a step that ends before it (`_events_at`), and
a step that landed on a breakpoint counted as not landed when an event was located in it. `test_an_action_at_a_limited_supplys_own_edge_is_applied`.

### Y-2 (should-fix) — an arrival in a step that ends at the supply's own rising edge is stepped over — **fixed** by the same left limit
The staircases have their five restarts; the energy is right to 0.37 % at `reltol` 10⁻³ and 0.03 % at 10⁻⁵.
`test_a_limited_supply_that_steps_up_again`.

### Y-3 (should-fix) — the time's own rounding in a sine's value — **fixed**: part of the bound of an algebraic unknown, d h·|dV/dt|·ε|t|
None of the reviewer's sines at 1 ms is refused. `test_an_ideal_sine_across_a_junction_with_the_default_error_test`.

### Y-4 (nit) — 53 recoveries close to each other refused as creeping — **fixed**: what is counted is the time gained
A run that gains no more than 10³ shortest steps in 300 steps is refused, however many stalls it had (that refused too
much: P-1).

## Between the seventh and the eighth round

Random circuits run on the version given to the eighth round, against the published engine and the one before: 479 recoveries, 150
restarts against a step in 50 digits and 144 coupled nodes with real diodes as before; of 240 switching circuits (`rc.py`, four
families) none refused as a stall (38 on the published engine), 17 refused by name as before or rightly (15 ideal sources that jump
across a MOSFET's capacitance, 2 supplies at their limit in series with an inductor), the same number of steps, 1 to 7 % more time a
step in the median. Two finds:

* **error** — a limited supply refused at its arrival late in a run (39 of 1105 random supplies, all at t = 1 s and picofarads)
  [error in the seventh round's fix]: the arrival is located to four shortest steps, at t = 1 s 4 fs, in which a supply held at its
  limit goes past its voltage by 0.1 mV; the restart took that charge for an impulse. It is now allowed for (`_impulses`), for the
  sources beside it too: 1214 of 1214 run. `test_a_limited_supply_arrives_late_in_a_run`.
* three random circuits of the seventh review's `rnd.py` seemed wrong by volts: its reference misses an arrival there and leaves
  the supply above its voltage; the engine's runs agree with each other from `reltol` 10⁻³ to 10⁻⁶.

## Eighth round

### Z-1 (should-fix) — the rounding bound takes a user waveform's slope over a whole period — **fixed** [error in the seventh round's fix]
The slope is taken over the step, not over 10⁻⁶·t: at t = 1 s that was a period of 1 MHz, its mean slope 0, and an ideal source given by
its values only was refused as a stall. `test_a_users_waveform_late_in_a_run`.

### Z-2, Z-3, Z-4 (nits) — `limit` at a terminal; 167 V; one or two steps — **fixed** in the texts: the devices' module names the
anode's terminal; the weakly tied group stood at 235 V (10 MΩ) and 207 V (1 GΩ) instead of 246 V, and 167 V was the second reader's own
circuit; a stall takes the charges over in two backward Euler steps.

### P-1 (error; should-fix for the second reader) and Z's second reader's find (error) — runs that reach their end are refused as creeping — **fixed** [error in the seventh round's fix]
An ordinary switch-off (300 V, 1 mH, 300 Ω, an IPP60R180P7, a 1N4007) at t = 1 s, every setting the default, was refused, and so was a
ring of 160 MHz at t = 100 s: 300 steps within 10³ of the shortest, measured by the time's rounding, are what such circuits need there.
The 4 mF beside a junction without RS and CJO, stated as a limit since the sixth round, was such a run too: it takes 5200 steps and ends
with the right voltages (as 1 and 10 mF did; that this is luck was found in the ninth round). What sets the runs without an end apart is that they stall: on the versions that had them,
every second step or so, 2 to 36 shortest steps apart; the runs above stall 0 to 9 times in all. The refusal now counts that, 30 stalls
within 3000 shortest steps, with a message of its own. The 54 recoveries of Y-4 are 1100 apart. `test_a_run_that_creeps_on_is_refused`,
`test_a_switch_off_late_in_a_run` (1 and 10 s against 1 ms).

### P-2 (should-fix) — rounding turns a supply over that stands at its limit in a restart — **fixed** [error in the fix]
The restart held the supplies it had found above their limit, not those that stood at it before: at a corner where a supply is 10⁻¹³ V
from its voltage the iterate decided, and no equation was left for its current. Now each supply has its mode from its state, and changes
it when the solution is above its limit or above its voltage (once at most, then; see Q-1).
`test_a_supply_at_its_limit_stays_there_while_another_arrives`, `test_a_supply_leaves_its_limit_where_a_nodes_voltage_may_jump`.

### P-3 (should-fix) — a junction's limited Newton step does not reach a state hundreds of volts away — **fixed** [error in the seventh round's fix]
The state a supply would jump to is only looked at (its limit then forbids it), but it has to be solved for: a junction without series
resistance is limited since the seventh round, by some N·V_t an iteration. After half of the iterations the limiting is left out.
`test_a_supply_that_cannot_jump_hundreds_of_volts_goes_to_its_limit`.

### P-4 (nit) — seven of 20 and of 21 points; two peaks moved — **fixed** in both READMEs, STATUS V55 and the test.

### P's second reader's find (should-fix, older than the change) — a floating group's Kirchhoff law is lost at a switch's turn-off — **fixed** [error in earlier]
12 V behind 50 mΩ, 1 µF beside it, a MOSFET to a load, its gate driven against its source: at the gate's edge the drain was wrong for one
step, by up to thousands of volts (8282 V in the second reader's worst run; 31 of 344 such circuits off by more than 1 mV, 2 refused; the
published engine has one of the test's three cases wrong, 12.14 V instead of 11.97). The body diode's fast charge, 10⁻¹⁸ F,
was taken out of its own row, but its share in its neighbour's row stayed on the diagonal, where it reads as a capacitance to the ground.
The proposed fix, to subtract the share there, was not taken: a node that hangs on a fast one by a capacitance only then loses its charge
(1 V of a source's step at t = 10 s through 10 µΩ and 1 pF: 0 V instead of 1 V). The share then went over to the node that the fast one
hangs on by its largest conductance (`_ties`): 360 of 360 right, and that node too; but see K-1.
`test_the_supply_of_a_high_side_switch_at_its_turn_off`, `test_a_node_that_hangs_on_a_fast_one_follows_it`.

## Ninth round

### K-1 (error) — ordinary rectifier bridges are refused at a stall as if no equation fixed their nodes — **fixed at the root** [error in the eighth round's fix]
Four 1N4007 with a floating output, t0 = 1 to 10 s: the share of a fast charge, given to another node, was missing where Kirchhoff's law of
the group was applied to the circuit as it is. This was the fourth defect in one place (V-1, the eighth round's find, K-1, K-2): fast charges
were taken out of ∂q/∂x node by node, and the combinations of equations were made of what was left. The proposed repair (apply the
combinations to merged rows) was not taken, by its own author's measurement it loses Kirchhoff's law at forced stalls. Nor was a fifth rule for
the share written. `_Split` now takes the whole ∂q/∂x, and whether a charge is held, fast or without a rate is decided for each of its
combinations, the charge of a group of nodes towards the rest: a held one is kept, a fast one goes through its backward Euler steps, and
Kirchhoff's law of a floating group contains every node of it. `_held`, `_ties` and `_slow` are deleted. Bridges after a reversal of their
source at 1 ms, 1 s and 10 s (20 and 325 V, 0.5 and 5 A, grounded and floating; `reltol` 10⁻⁴): 72 of 72 run, 52 with the version reviewed, 49 with the one
before, 21 with the published engine. The 359 high-side switches of the eighth round stay right.
`test_a_bridge_rectifier_at_a_reversal_late_in_a_run`.

### K-2 (should-fix, older than the change) — a fast node's tie is followed through a weak path — **fixed** [error in earlier]
1 A stepping into 50 Ω with a snubber beside it at t = 1 s gave 50 V at the edge instead of 33.3 V, and an opened inductor's current up to 10⁶
V instead of 100 V at t ≥ 100 s; the published engine gives the 50 V too and refuses some of the others. With the combinations made of the whole
matrix all 27 of the reviewer's cases are right. `test_a_snubber_takes_a_current_step_late_in_a_run`.

### K-3 (nit) — «8282 V» is not what the test's first case gave — **fixed**: the test's docstring gives its own cases' numbers.

### K-4 (nit) — the threshold in `_ties` — **gone** with the function.

### K's second reader's find (should-fix) — grounded bridges refused at t0 = 10 s that an earlier version ran — **fixed** [error in the fix]
After a stall the next step was shorter than the relaxation time of a blocking diode's own node, and its error test refused 1 µV there: the
displacement current of the moment before. The next step is now as long as the time the stall's re-initialisation took its charges over, and
leaves these charges out of its error test. What is left: with `reltol` 10⁻⁶ at t0 = 10 s some bridges are still refused as a stall.

### Q-1 (error) — «each supply may change once» refuses circuits that have a consistent state — **fixed as proposed** [error in the eighth round's fix]
One supply changes over at a time, may change back, and the circuit is refused when a set of supplies at their limits comes back. The reviewer's
random networks of two and three supplies: 123 of 123 run and agree with those behind 1 µΩ. `test_supplies_go_to_their_limits_and_back_one_at_a_time`.

### Q-2 (weaker), Q-3 (nit) — short steps without a stall are not refused; what «shortest step» means — **fixed** in the texts: the module's docstring says
the first; the bounds are given in time floors, 10⁻¹³ t and at least `hmin`, and the 31st stall is the one refused.

### Found while processing the round — ≥ 1 mF beside an ideal junction does not come to its end — **stated**
The 10 mF case of `test_a_large_capacitance_beside_a_junctions_small_one` ran through some thousands of steps of 10⁻²⁰ s. With the version
reviewed 1, 2, 4, 7 and 10 mF ended after 2500 to 6300 of them; with the new restart none did in 75000 to 90000 attempted steps each. The restart itself is the better one
(Kirchhoff's law at the junction's node holds, where it was 2·10⁻⁵ A off), but in such steps the voltage that two nodes joined by a large
capacitance have in common is lost in the step's own Newton matrix, and it wanders by volts until a stall sets it right. The module's docstring
states the limit, STATUS V61 (cn) has it as open, the test's case is 0.1 mF now. The published engine refused such runs or ended in nonsense.

## Tenth round

No error was found in the restart by combinations. The state after an edge agreed with the reviewer's own integrator, to 5·10⁻⁵ V in the first
nanosecond with the exceptions the reviewer names, for a dozen kinds of circuits at t0 = 0 to 10 s; the split's rates agreed with exact rational
arithmetic in 1447 of 1457 random networks, the other ten within 1.3·10⁻⁴.

### A-1 (should-fix) and the second reader's finds (should-fix) — isolated circuits are refused, or go on without an end — **stated**, not a regression
A circuit that hangs on the ground by a large resistance only: a half bridge on 24 V with 1 µF and 1 kΩ is refused as a stall, an isolated
rectifier with 1 µF and 10 MΩ goes on in steps of 10⁻¹⁵ s at `reltol` 10⁻⁶; of 22 random isolated rectifiers 10 did not finish within 8 s. The
published engine refuses all of the first and all but one of the 22. The cause is the one already stated for a bank of 1 mF at 400 V, but that
example made the limit look far smaller than it is [error in the texts of the fix]: the voltage the group has in common is lost to rounding in the
Newton matrix of a short step. The sixth round's version ran them, by excusing every estimate within its rounding, and excused real errors
with it (X-1). The module's docstring now names these cases and what helps (one node on the ground), the refusals say so (C-3, C-4), and
STATUS V61 (cn) has the cure as open: the group's own Kirchhoff law, which `_Split` finds, as a row of the step's Newton matrix.

### A-2 (should-fix; a nit for the second reader) — a charge's voltage is measured from the ground — **fixed** [error in the ninth round's fix]
A charge was taken for gone by its own node's potential, not by the voltage across it: 1.35 A missing in Kirchhoff's law at one node of the reviewer's circuit (1.24 A in the test's) at the instant
of the edge, without an effect on the run. `_gone` takes the voltage between the nodes the capacitance joins.
`test_a_junctions_displacement_current_at_an_edge_is_kept`.

### A-3, B-2 (nits) — one case of the snubber's test guards nothing — **fixed**: the case is replaced, the docstring says which is fast where.

### B-1 (should-fix) — a run with an end is refused as creeping — **fixed as proposed**
40 diodes recover 33 time floors apart at t = 1 s, each with one stall. The count grows with the number of nonlinear elements, two for each and 30 at
least, and the texts say «taken for one without an end». `test_many_recoveries_one_after_the_other_are_not_a_run_without_an_end`.

### B-3 (nit) — the supplies' order has no guarantee — **fixed as proposed**: the first supply in the circuit's order that stands above its limit or its voltage changes over (Murty's least-index rule).

### B-4 (nit) — the next step is «at least» as long as the stall's time — **fixed** in the docstring.

### The second reader's find (a nit, at most should-fix; older than the change) — a bus that moves within the time floor is refused as a jump — **fixed** [error in earlier]
A stop within 10⁻¹³ t is reached without a step, and a ramping ideal source has moved by then: 16 µV of a 325 V ramp were called an impulse. What the
source does by itself within the floor was allowed (`_impulses`), without a bound: C-1. `test_a_ramping_ideal_bus_at_a_stop_within_the_time_floor`.

## Eleventh round

The reviewer saw only the five edits after the tenth. Four of them held.

### C-1 (error, confirmed; contrived inputs) — a real jump of an ideal source within the time floor is no longer refused — **fixed** [error in the tenth round's fix]
24 V in 5·10⁻¹⁴ s at t = 1 s, or at once in a waveform that knows neither its break nor its left limit, ran with the charge missing in the energy
(relative 1). `_impulses` now counts only the time by which the run has really moved on without a step (`_move_to`), and of a source's movement in it
at most the run's tolerance of its voltage or 10 mV; more is a jump and refused. The bound is wider than the 10 mV proposed, for the reason the second
reader gives: a bus of 325 V/µs moves 32 mV in a floor at t = 1000 s. What is left: at `reltol` 10⁻⁴ such a bus is refused there in the rare case of a
stop within the floor. `test_a_source_that_moves_within_the_time_floor`.

### C-1's second reader's finds (should-fix, both) — the source is asked for a time before the run; a NaN there turns the check off — **fixed** [errors in the same line]
No time before the run's start is asked for any more: at the first re-initialisation nothing has moved. A value that is not finite allows no more than
the bound. `test_a_waveform_is_not_asked_for_a_time_before_the_run`.

### C-2 (weaker, nit) — the creeping rule's span does not grow with its count — **fixed as proposed**
The limit is now 100 time floors for each stall, on the average (`CREEP_GAIN`), whatever their number; the comment gives the measured 2 to 52. The second
reader found no real circuit that escaped the refusal. `test_a_run_that_creeps_on_is_refused` has a circuit with 40 nonlinear elements.

### C-3 (should-fix) — «or tied to it by some ohms, such a circuit runs» is false for the half bridge it names — **fixed** [error in the texts of the fix]
With one node on the ground it runs, with both rails tied by 1 to 10 Ω too, with the lower one alone it is refused. The docstring says this; the
sentence is out of A-1 above and of STATUS.

### C-4 (should-fix) — the creeping run's message lacks the hint — **fixed**, in English and Russian.

### C-5, C-6 (nits) — a number in a test's docstring; a Russian phrase — **fixed**.

## Twelfth round

No error was found in the edits after the eleventh round.

### D-1 (should-fix, older than the change) — what lies between two targets of `advance` within the time floor is lost — **fixed as proposed** [error in earlier]
`advance` moved the time to a target within 10⁻¹³ t at once, over a breakpoint, a user's action or a reported time in between: the action was never done, the
point never given, without a word; with a source's jump there the energy was off by 0.59. The block is gone; the loop below it does the same stop by stop.
Contrived for a run (two targets that close with an event between them), but silent.
`test_nothing_between_two_targets_within_the_time_floor_is_lost`.

### D-2, D-3 (nits) — a real jump below 10 mV goes through; the bound is a sum over the nodes — **fixed** in the comment («about», and what such a jump leaves out).

### D-4 (nit) — ramps above 100 V/ns at 1 s are refused where two edges lie within the floor — **no change**, as the reviewer says: the version before the tenth round refused them too.
