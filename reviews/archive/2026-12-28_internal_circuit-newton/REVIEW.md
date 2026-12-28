# Review circuit-newton: Newton's tolerance, the restart of the circuit engine, u45's inverter

Internal review by subagents (Claude) that wrote none of the reviewed code; delivered on 2026-12-28 in twelve rounds, each only
on what was new since the one before. The texts below are as delivered; only the private paths of the work folder are left out.
**Status: processed** in `RESPONSE.md`. Rules: `../README.md`.

Each round's findings but the short last one's were given to a second reader, who tried to refute them and looked for more; their
verdicts stand under the findings.

## Scope

The change that closes STATUS V61 (cl): `lfphys.theories.approx.circuits` (Newton's tolerance of a stage, the factored solver,
the consistent re-initialisation at breakpoints and stalls), `circuits_elements`, `tline`, their tests, the second solver
`lfphys/sources/explore_u45_inverter_2026-12-28/`, and the world `visualizations/u45_power_electronics/` (its inverter, the
READMEs, the tests of the built atlas). Names of snapshots in the texts: `tree` the published code before the change,
`tree6`, `tree8`, `tree11`, `tree13`, `tree15`, `tree16`, `tree20`, `tree22`, `tree24`, `tree25`, `tree26` the states the second to
twelfth rounds saw. The scripts named in the
texts (`f1.py`, `a7.py` …) are the reviewers' own and are kept outside the repository.

## First round: Newton's tolerance

### N-1 [should-fix] The factored solver (chosen by solver="auto" from 150 unknowns) still passes unsolved stages at 400 V, also at reltol 1e-6: the new tolerance does not reach its two causes

**Where:** lfphys/lfphys/theories/approx/circuits.py:1296-1298 (_newton, absJ from the factorisation), :1258 (_lsolve, refactoring test); the statement at :41-43

Pre-existing code. The new docstring sentence «Every stage is converged by Newton to the same abstol and to a relative tolerance of reltol, at most 10⁻⁶» is false on this path. I ran the new test's half bridge on tree3 with 400 V and random C, I and dead time, recomputing each accepted stage's true residual (review_e/newtol/fact.py, fact2.py, fact3.py, fact4.py).

How often a run has a stage off by more than 1 % of the load current:
- solver="factored", reltol 1e-3: 7/40 runs, worst residual 1.4e3 × I, run Tellegen 0.179.
- solver="factored", reltol 1e-6: 4/11 runs, worst 7.2e5 × I, tellegen_excess 0 (its rounding allowance hides it).
- solver="dense", same draws: 0/40 and 0/17.
- Default solver="auto" with a 150-node RC ladder on the bus (N = 154), reltol 1e-3: 2/10 runs, worst 1.5 × I; dense on the same circuit 0/11.

Cause A: _at_roundoff gets |A| from the last factorisation (fac["absA"]), not from the present Jacobian. If that was made while the junction overshot, the «rounding» scale is huge. Traced stage: |R| = 266.6 A at D.j accepted because 1e-12·scale = 2554 A with the stored |A|; with the present Jacobian it is 7.2e-6 A.

Cause B (seen once A is patched, 2/40 runs left, one with Tellegen 1): the Woodbury correction from a factorisation made at a huge diode conductance loses its accuracy when the conductance falls. It returned max|dx| = 1.0e-6 V where a dense solve of the same system gives 0.0297 V, so the |dx| test accepts a residual of 7.5e5 A. The test max|dW| > 1e6 does not see this.

Extent: I found no world in the repository that puts an exponential junction on this path (lossy lines appear only with resistors and the lamp), and in this bench the midpoint voltages reported 5 µs after turn-on were still right.

**Proposal:** In _newton pass the present |J| to _at_roundoff (absA with E0 replaced by the present block E). In _lsolve check the Woodbury solution's own linear residual and refactor at the present block when it is not small. I tried exactly this as a monkeypatch (fact5.py: refactor if |A y − b| > 1e-6|b| + 1e-13|A||y| in any row): 0/40 bad at reltol 1e-3, 0/15 at 1e-6, 0/8 with solver="auto" and N = 154, for about 30 % more factorisations at 1e-3. A condition-number guard on I + dE·W was not enough (2/40 still bad). Add a test with solver="factored". Until it is fixed, limit the docstring's sentence to the dense solver and record the item in STATUS.

**A second reader (confirmed, should-fix):** Reproduced on tree3 with my own probe and other random draws (review_e/vnewt/vlib.py, v1.py, v2.py, v3.py, v6.py; seed 77, 400 V). A stage counts as bad when its residual exceeds 1 % of the load current AND 1e-10 of its own terms, so it is not rounding.

Bad runs, new tree:
- solver="factored", reltol 1e-3: 5/30, worst 4.9e7 × I, Tellegen 1.
- solver="factored", reltol 1e-6: 10/17, worst 3.6e5 × I, tellegen_excess only 1e-10.
- solver="dense", same draws: 0/30 and 0/23.
- Default solver="auto" with a 150-node ladder (N = 154), reltol 1e-3: 6/21, one of them with Tellegen 1; dense on the same circuit 0/30. That is worse than the finding states.

Both causes confirmed without patching the solver (v3.py):
- A: 6 of 9 bad stages at 1e-3 and 23 of 26 at 1e-6 left through _at_roundoff with the stored |A|. The present |J| would have passed none of them.
- B: 3 of 9 and 3 of 26 left through |dx|. Example: Woodbury max|dx| 1.1e-6 V, dense solve of the same system 0.0297 V, |R| = 2.35e8 A. There max|dW| = 1, so the 1e6 test cannot see it, and cond(I+dW) is only 1e3 to 7e4, so a condition guard would not either.

It also changes a result, which the finding did not show. In four runs with one bad stage each, the diode's dissipated energy was too large by 165 % (1.85e-8 J, +3.06e-8), 121 %, 149 % and 6 %; dense at the same reltol was within 0.1 %. The midpoint voltages stayed right.

The remedy works in my own implementation: 0/30 bad at 1e-3 (factorisations per step 1.18 -> 1.59) and 0/11 at 1e-6 (0.54 -> 0.68). Passing the present |J| alone is not enough (1/30 and 1/8 still bad).

The code defect is pre-existing: the old tree gives 23/30 bad at 1e-3, and at 1e-6 the same picture as the new one. The change improves it. What is new is the docstring sentence «Every stage is converged by Newton to the same abstol and to a relative tolerance of reltol, at most 10⁻⁶», which is false on this path. The only world I found that uses circuit lines (r14) puts the lamp's filament on them, not a junction, so no number shown today is affected.

### N-2 [should-fix] 1e-6·|x| is still a tolerance on the node voltage, not on the junction: from about 10 kV stages pass unsolved again, at the default reltol too, and no limit is stated

**Where:** lfphys/lfphys/theories/approx/circuits.py:887-897 (NEWTON_RELTOL, _tol) and the module docstring :41-43

The tolerance reaches N·V_t = 0.0297 V at |x| = 30 kV, and the error left after the last step, about dx²/(2 N V_t), is already several per cent of the junction's current near 10 kV. Scan on tree3, dense solver, reltol 1e-3, half bridge with random C, I and dead time (review_e/newtol/scan.py). Runs with a stage off by more than 1 % of the load current:
- 400 V: 0/60 (worst 1.3e-4 × I)
- 10 kV: 4/60 (worst 3 %)
- 30 kV: 22/60 (worst 29 %)
- 60 kV: 26/57 (worst 4.8 × I)

Printed stage at 60 kV (hvworst.py): load 0.335 A, residual −1.609 A at the bus, junction corrections −0.02893 and −0.02768 V, tolerance there 0.06 V: the same mechanism as the original defect. At the default reltol 1e-6 the worst I found was smaller: 4 % of the load at 30 and 60 kV.

Tellegen hardly shows it (≤ 2.2e-6), because it is normalised by the run's largest power. vabstol is not capped either: at 400 V with vabstol 0.05 V, 7 of 167 stages were off; at 1e-6 V (s32 and s46's loose setting) none were.

No circuit I found in the repository runs at such voltages, so this is a limit of the engine, not a wrong number shown today.

**Proposal:** Give the test the junction's own scale, as SPICE does by testing device currents: let a device declare the voltage on which its law changes (N·V_t) and hold the nodes it joins to a small fraction of it. Tried as a monkeypatch (resid.py, at most 1e-3·N·V_t on the diode's nodes): 0/38 bad at 30 kV and 0/32 at 60 kV against 15/38 and 16/32 as it is, with the same number of steps and at most 0.1 more Newton iterations per step. At the least, state the limit in _tol and in the module's docstring: valid while 1e-6·|v| + vabstol is far below N·V_t, i.e. node voltages well under 10 kV.

**A second reader (weaker, nit):** The mechanism is real, but «from about 10 kV stages pass unsolved again, at the default reltol too» overstates its effect. Own scan, dense solver, seed 77 (review_e/vnewt/v4.py, v7.py).

Runs with a stage off by more than 1 % of the load, reltol 1e-3:
- 400 V, 1 kV, 3 kV: 0/34, 0/32, 0/20.
- 10 kV: 2/27, worst 5 % of I.
- 30 kV: 9/32, worst 32 %.
- 60 kV: 6/31, worst 2.4 × I.
All of them left through the |dx| test, none is rounding.

Effect on the diode's energy, as is against a tolerance of 1e-3·N·V_t on the junction's nodes:
- 10 kV: at most 3e-4 relative. In that worst case the step error of reltol 1e-3 itself is 21 % (2.449e-6 J against a reference of 3.085e-6 J), so the stage error does not matter there.
- 30 kV: up to 9 %.
- 60 kV: up to 70 % (1.189e-4 J as is, 6.98e-5 J junction-scaled, reference 7.71e-5 J).
- Default reltol 1e-6: stages off by at most 7 % of I at 10, 30 and 60 kV, and the energy changes by at most 3.5e-6. This path is also untouched by the change.

So the limit matters from about 30 kV, and only at a loose reltol. The highest circuit voltage I found in the worlds is u45's 400 V. The change makes this range better than before, not worse.

The vabstol remark is right: at 400 V with vabstol 0.05 V, 12/40 runs had a bad stage (worst 19 % of I, energy off by up to 1.8 %); at 1e-6 V, 0/33. The repository uses at most 1e-6 V.

Worth one sentence in _tol and the module docstring: the test is safe while 1e-6·|v| + vabstol is far below N·V_t. The junction-scaled tolerance is a good later improvement, not needed for this change.

### N-3 [nit] The line's transient crashes with a TypeError where a stall should be re-initialised (pre-existing, found while checking the subclass)

**Where:** lfphys/lfphys/theories/approx/tline.py:1123 (LineTransient._restart(self)) against circuits.py:1622 (_stalled calls self._restart(tau_min=...))

I called _stalled with a circuit.step_too_small error on a LineTransient (review_e/newtol/stall.py). Both trees give: «TypeError LineTransient._restart() got an unexpected keyword argument 'tau_min'». The change did not cause it. I did not find a line circuit that reaches a stall by itself.

**Proposal:** def _restart(self, tau_min=None) in LineTransient, passing it to super()._restart(tau_min); add a test that calls the stall path on a line circuit.

**A second reader (confirmed, should-fix):** The direct call of _stalled gives the TypeError in both trees; tline.py is identical in the two, so it is pre-existing.

The finding says no line circuit was found that reaches a stall by itself. I found one (review_e/vnewt/v5.py): the diode of test_reverse_recovery_ends_with_a_snap_without_junction_capacitance (TT 1 µs, CJO 0, step from +5 V to −5 V through 100 Ω) fed through a LosslessLine of 50 Ω and 5 ns, run by tline.transient at reltol 1e-6. It ends at t = 2.57922e-06 s with «TypeError LineTransient._restart() got an unexpected keyword argument 'tau_min'», with error_norm "all" and with "states", in the old tree and the new. Without the line the same circuit runs through with stall_restarts = 1 at 2.57647e-06 s.

With the proposed signature (tau_min=None passed on to super()._restart) the line circuit finishes: stall_restarts = 1 at 2.579216e-06 s, which is the line-free time plus about 3 ns, and tellegen_excess 7e-9.

Since an ordinary circuit reaches it, I rate it above nit, but it is not a regression of this change and no world uses such a circuit. v5.py's circuit can serve as the test.

**Checked and found right:**

- (1) The claimed mechanism is real. On the old tree, for the new test's first case (400 V, 30 pF, 0.42 A, reltol 1e-3), the junction's correction is −0.02969 V on each of the last iterations, equal to N·V_t = 0.02969 V. The stage is accepted at a tolerance of 0.4 V with a residual of 2.0e11 A at D.j, and the run's Tellegen residual is 1. On the new tree the worst residual of the same run is 8.5e-7 A and Tellegen is 1.1e-8. I did not check the docstring's figures of 5·10⁴ A and 12 µs × 400 V.
- The new test separates the trees: all five parameter sets give Tellegen 8.3e-4 to 1 on the old tree and at most 1.1e-8 on the new one (its limit is 1e-6).
- At 400 V with the dense solver the fix is sufficient. Random scan of 60 half bridges at reltol 1e-3: 45/60 runs with an unsolved stage on the old tree, 0/60 on the new, none refused on either.
- (2) _at_roundoff with the dense solver: |J||x|·1e-12 of a conducting junction is only about 3e-8 of its current, so it cannot accept an unsolved exponential. Replacing 1e-12 by 1e-15 changed the output by at most 6e-14 V (RS from 0.046 Ω down to 1e-5 Ω, load currents 0.4–40 µA, 400 V and 10 kV). The factored solver is the exception (first finding).
- (2) A 3 V rectifier riding on 0.4, 5 and 30 kV of common mode gives the same output with NEWTON_RELTOL 1e-6 and 1e-10. At 100 kV Circuit.dc refuses it (circuit.no_dc); dc() is not part of the change.
- (3) I found no stall or cycling caused by the stricter tolerance. In rectifier (230 V, 1N4007), buck and line runs at reltol 1e-3 to 1e-5 the steps and rejected_newton are nearly unchanged. In the author's logs of the full inverter Newton iterations rise by 29–32 % (unipolar 300 ns: 160977 to 207742; bipolar 100 ns: 115992 to 153070) with nearly the same steps.
- (3) One kind of new refusal exists and is honest: a charge-free diode at 400 V whose current drops from 10 A into 1e12 Ω is now refused at the re-initialisation (30 iterations of N·V_t do not suffice). The old tree returned 0.835 V across a diode carrying nothing. The same circuit is refused by both trees at 12 V and at reltol 1e-6.
- (3) The old tolerance also left _reinit unsolved: 0.77 V across a diode after its current was switched to zero (400 V, reltol 1e-3). The new tree gives 0 V.
- (3) The refusal in the author's log o10/soft_20.log (full load, CFD7 without the resonant inductor) is not a regression: that point is refused in the earlier atlas as well (oldpts/soft_20.json), and u45's README says so.
- (4) «At reltol ≤ 1e-6 nothing changes» holds for the tolerance. Hashes of all states are identical between the trees for the rectifier at 1e-9, 1e-7 and 1e-6 (both error norms), the buck with 10 re-initialisations at 1e-7 and 1e-6, and periodic() at 1e-6. The line's subclass inherits Transient._tol (the _tol in tline.py is the element's time tolerance, unrelated). I ran a lossless line with a diode on the new tree only, dense and factored, and both end on the same voltage; I did not run the lossy line. The other change, _undetermined_source_current, does act at any reltol; the docstring does not claim otherwise.
- (5) Read, not run: no other Newton loop with this defect found. dc() uses 1e-9·|x| + 1e-12 V plus a Kirchhoff balance test at the nodes. fdtd_lumped iterates to 1e-13 relative. s32's static bench iterates to 1e-13 V. iron_core's inversion is bracketed and ends on its residual. The Lambert W iterations go to 1e-16. The searches of tline.py and dc_motor.py showed no Newton loop of their own (dc_motor integrates with solve_ivp).
- Not covered: full runs of the inverter or the phase-shifted bridge of my own, and the physics of _undetermined_source_current. My scripts and outputs are in review_e/newtol.

## First round: the re-initialisation and the second solver

### R-1 [error] _undetermined_source_current does not keep the current: at a real gate edge it returns 1e8 A and a wrong gate voltage, and with both switches off it does not detect the case at all

**Where:** lfphys/lfphys/theories/approx/circuits.py:980-986 (the split, the root cause) and 1054-1081 (_undetermined_source_current)

The code claims «the currents kept»; that holds only when nothing else jumps.

Root cause: the bus row lies wholly in the range of dq/dx, so U2[bus,:] should be 0. The SVD leaves rounding there (|U2[bus]| measured 1e-19 to 1.5e-13, about eps*S0/S_r). P2 = U2^T/rs, with rs ~ 1e-10 F, lifts it to |J[:,VB.i]| ~ 1e-9 to 1e-5, and the column scaling then normalises that noise to 1.
- If the noise column happens to be dependent, the scaled null vector is e.g. {gH: 0.707, VB.i: -0.707} (look.py). The minimum-norm step then shares every gate-voltage change with the current.
- If it is independent, smin/smax is 1e-7 to 1e-5. The function returns None and _solve gives the same garbage as before.

Runs (all in review_e/undet):

(1) gate.py and rec.py: the new test's half bridge with a REAL edge, driver 12 -> -5 V.
- tree3, ideal source: VB.i 38.48 -> -1.274e8 A, gate node jumps by -2.631 V.
- Same circuit with r_out = 1 mOhm: 38.476 A kept, gate node jumps by -5.238 V, which is the divider's value.
- Started at the edge, tree3's first reported sample is v_gs = 9.369 V instead of 6.762 V, i(VB) = 1.27e8 A, per-sample Tellegen 1. The run finishes without a warning.
- The old engine refused this circuit (circuit.stall), so a refusal has become a wrong reported state.
- i_limit = 100 A gives -1.79e8 A.

(2) scan.py 2 40 real: 40 random CFD7/P7 half bridges, 80 re-initialisations. The current moved by >1 % and >1 mA in 49 of them; a voltage was off by >50 mV (up to 6.4 V, against the 1 mOhm twin) in 22.

(3) miss.py: both switches off before the edge, the ordinary state. 120 of 120 calls returned None although the current's column is pure rounding (|J_i| ~ 1e-8). The current moved by up to 52 A.

The damage is mostly confined to the re-initialised state and the first stage. After a step the run recovers: the source's energy over the 2.5 us run is 0.22 % off its value with the fix below.

**Proposal:** Clean the rounding out of the complement right after the SVD in _reinit, before P is formed:
    if 0 < r < N:
        U2 = U[:, r:]
        U2[np.abs(U2) <= min(1e-9, N*np.finfo(float).eps*S[0]/S[r-1])] = 0.0
The current's column is then exactly 0 and the existing function keeps it exactly.

Tried as a shadowed copy (review_e/undet/fix/approx/circuits.py):
- miss.py: 120/120 detected, |dVB.i| <= 5e-15 A.
- scan: 0 of 80 currents moved, 0 voltages off.
- gate jump -5.2381 V, first sample 6.7619 V.
- i_limit and two series sources keep 38.48 A.
- test_circuits.py, test_circuit_devices.py and test_circuit_parts.py: 214 passed. The u45 commutation tests pass too.

A fixed threshold of N*eps alone is not enough: 16 of 80 were still wrong.

**A second reader (confirmed, error):** Reproduced with my own scripts (review_e/refA/hb.py, u2.py, own2.py). CFD7 half bridge, ideal 400 V bus, driver 12 -> -5 V: tree3 gives VB.i 38.4797 -> -1.274e8 A and the gate node jumps by -2.631 V. With r_out = 1 mOhm: 38.4763 A kept, jump -5.2381 V. A run that starts at the edge has v_gs = 9.369 V as its first state instead of 6.762 V. The old engine refused the same circuit (circuit.singular_restart from t0 = 0.5 us, circuit.stall from t0 = 1 us), so a refusal did become a wrong state.

My random set, 60 P7/CFD7 half bridges at 20-60 V: the current moved in 60 of 60 (up to 2.4e8 A) and the gate node was off by more than 50 mV in 34 (up to 4.84 V). With the upper switch off before the edge, 24 of 28 were not detected. Measured |U2[bus]| is 4e-18 to 1e-14 where it should be 0, as claimed.

Two limits. (1) It is not universal: with my own nonlinear capacitances (own2.py) where the noise is exactly 0, 20 of 20 circuits kept the current exactly and hit the closed-form gate voltage. (2) The damage is short-lived: 0.1 us after the edge v_gs is -4.609 V against -4.591 V, and Tellegen is 2e-10. u45's own benches (inverter.device_commutation, psfb) have r_out = R_BUS, not an ideal bus.

The proposed clean-up works for this case: 60 of 60 detected, |dVB.i| <= 7e-15 A, gate error <= 2e-14 V. It does not cure the related case with r_out > 0 (see missed).

### R-2 [should-fix] The new test covers only a null step, so it passes with the defect above

**Where:** lfphys/tests/test_circuit_devices.py:846-865 (the driver at line 857)

The gate source is K.Step(1e-6, 12.0, 12.0), which does not change, and the switch at 2 us closes with no current through it. Nothing algebraic moves at either restart, and that is the only case in which the minimum-norm step leaves the current alone. With K.Step(1e-6, 12.0, -5.0) in the same kind of circuit, tree3 gives VB.i = -1.274e8 A (gate.py). The docstring's general sentence «Now the current stays the left limit's» is therefore not what the code does. The test does fail on the old engine and on the mutant «dx = None» (3.2e12 A), so it guards the null case only.

**Proposal:** Add an edge that really moves the gate, 12 -> -5 V on the high side, and a second case with both switches off before a turn-on. Assert that VB.i is the left limit's to 1e-9 relative, and that the gate node's jump equals that of the same circuit with r_out = 1 mOhm (-5.238 V) to 1 mV. Both assertions fail on tree3 and pass with the cleaned split.

**A second reader (confirmed, should-fix):** The test's driver is K.Step(1e-6, 12.0, 12.0), a null step. I ran the test's own circuit with other end values (review_e/refA/t3.py) on tree3. 12 -> 12: 38.4797 A kept at both restarts. 12 -> 11.99: 38.4797 -> -74903 A, and 127.5 A at the second restart. 12 -> -5: -1.274e8 A. So a 10 mV edge already breaks the docstring's general sentence «Now the current stays the left limit's». The test does fail on the old engine (I ran the new test file against tree: 6 failed, among them this one), so it guards the null case only. With the cleaned split all three end values keep 38.4797 A.

### R-3 [should-fix] Regression: series inductors without a node capacitance are no longer refused when an ideal source sits across capacitances in the same circuit

**Where:** lfphys/lfphys/theories/approx/circuits.py:1076-1078 (the 0.3 test on V0)

ind.py: the half bridge plus L1 (m-b), L2 (b-d) and 10 Ohm.
- With r_out = 1 mOhm on the bus, tree3 refuses: circuit.singular_restart, «no equation fixes b».
- With the ideal source, tree3 RUNS, both without an edge (12 steps) and with the 12 -> -5 V edge (161 steps).
- The old engine refused both, naming VB.i.

The docstring says None is returned when «anything else is undetermined». Here v_b is undetermined too. The null space is two-dimensional, and after division by cols (1e-8 for the noise column) the current's component is ~1e7 times the node's, so every null vector passes the 0.3 test.

The pure inductor test (test_inductors_in_series_without_a_node_capacitance_are_refused_by_name) still passes.

**Proposal:** The cleaned split of the first finding cures this as well: with it all four cases are refused, naming b (run). Add the case «ideal bus + two series inductors» to the inductor test.

**A second reader (confirmed, should-fix):** Reproduced with my own circuit at 48 V, L1 = 0.2 mH, L2 = 0.5 mH (t3.py, part b). Ideal bus, with a low-side switch: tree3 RUNS for the null step (11 steps) and for 12 -> -5 V (130 steps, VB.i -> 1.22e9 A). The old engine refused both as circuit.singular_restart, naming VB.i. With r_out = 1 mOhm tree3 refuses, naming b. The proposed clean-up refuses all of these and names b.

The finding is wider than stated. Without the low-side switch the new engine also accepts the circuit with r_out = 1 mOhm and 10 mOhm (null step runs, the 12 -> -5 V edge ends in circuit.stall), and there the proposed clean-up does not help. The cause is the 0.3 test itself, which compares amperes with volts (see missed).

### R-4 [should-fix] A jump of the ideal source itself is refused, but never by name, contrary to the code's comment; some tiny jumps are accepted with a garbage state

**Where:** lfphys/lfphys/theories/approx/circuits.py:1079-1080 («no solution at all: the refusal names the unknown»)

jump.py: 56 jumps of the bus source, 1e-7 to 100 V, on a 50 V and a 400 V bus, upper switch on or off.

tree3:
- 37 circuit.stall, 9 circuit.no_convergence, 10 accepted, 0 circuit.singular_restart.
- No refusal names the source. circuit.stall blames «the end of a charge-control diode's recovery».
- Cause: after the function returns None, _solve gets the noisy matrix, which is not exactly singular, and returns about 1e37 A.
- Accepted with nonsense: 50 V bus, +1e-5 V: VB.i = -1.8e18 A and gH = 8e13 V. 400 V bus, upper switch off, +1e-6 V: gH -5 -> 550.8 V. 400 V bus, upper switch on, +/-1e-4 V: VB.i -/+3.7e4 A.

The old engine did the same in kind: 49 stalls, 2 named refusals, 5 accepted.

**Proposal:** The same clean-up of U2. With it 49 of 56 are refused as circuit.singular_restart, and the 7 accepted ones (at most 2.5e-7 of the bus) keep the current and the gate voltages. Add one jump case (400 -> 410 V) to the tests with code circuit.singular_restart and VB.i among its unknowns. Until then the comment is false.

**A second reader (confirmed, should-fix):** My own 40 cases (t3.py, part c; 48 and 400 V bus, upper switch on or off, jumps of 1e-7 to 10 V). tree3: 23 circuit.stall, 7 accepted with a garbage state, 0 circuit.singular_restart; 10 had no DC point and say nothing. Examples of accepted states: 48 V + 1e-6 V, upper switch on: VB.i -4.5e18 A, v_gs -6.8e13 V. 400 V + 1e-7 V, upper switch off: v_gs -5 -> -3468 V. So the comment at line 1080 («the refusal names the unknown») was false in every case I ran. With the cleaned split: 28 refusals circuit.singular_restart naming VB.i, 2 accepted (1e-7 V) with the current and gate voltages kept.

The behaviour is not new: the old engine gave the same 23 stalls and 7 garbage states. What the change adds is the false comment and a path that was meant to handle this and does not.

### R-5 [nit] The reference's docstring says it takes nothing from circuits.py, but its start does

**Where:** lfphys/sources/explore_u45_inverter_2026-12-28/inverter_reference.py:6-7 and 74

Line 74, x = b.initial(), calls Circuit.dc. init.py traced the set-up: 83 list comprehensions, 34 _elem_qf, 3 _eval and 3 _solve calls inside circuits.py. The bus and midpoint voltages at -5 ms are thus the engine's DC solution; u and i_L are the phasor's. During the integration there are no calls into circuits.py, so the equations and the method are independent.

The effect is negligible. start.py ran the C twin at 1e-6 for unipolar 100 ns: THD 0.073671 % as given, 0.073658 % from a = c = 200 V, 0.073662 % from bus 390 V and a = c = 0.

**Proposal:** Write: «nothing of circuits.py in its equations or its integration; the bus's and the midpoints' voltages at -5 ms are the engine's DC state (starting them 200 to 400 V away changes the THD by 2e-4 of itself)». Or set them to 400 V in the script.

**A second reader (confirmed, nit):** Traced (review_e/refA/init2.py): building Inverter calls Circuit.dc once, from Bench.initial(), plus 3 Circuit._eval. The start is y0 = [399.99999998666664, 399.9999998286664, 399.9999998286664, -361.44, -7.094]; the first three are the engine's DC state, the last two the phasor's. One call of system() makes no further call into the circuit. So the sentence «nothing of circuits.py» is not literally true, while the equations and the integration are independent. I did not repeat the run with other start voltages; the DC values differ from 400 V by 2e-7 V, so the source's value would serve as well.

### R-6 [nit] INVERTER_REF is attributed to the script, but its 1e-8 values come from a C program that is not in the tree

**Where:** visualizations/u45_power_electronics/tests/test_u45_screens.py:169-175

The comment reads «SDIRK4 at rtol 10⁻⁸ (lfphys/sources/explore_u45_inverter_2026-12-28)». That folder holds only inverter_reference.py. The numbers are those of o9/*.1e-8.txt written by ref.c; I recomputed all 8 pairs from these files and they agree to every printed digit. The Python script's own runs on disk (rp/) are at 1e-6: THD 0.07365 and 0.34065 %, against 0.073739 and 0.340686 %.

**Proposal:** Either add ref.c and its exporter to the source folder, or say in the comment: «by a C transcription of the script at rtol 1e-8; the script at 1e-6 gives the THD within 0.13 %» (the two unipolar points run).

**A second reader (confirmed, nit):** I recomputed V1 and THD from the eight o9/*.1e-8.txt files, which ref.c writes: all 8 pairs equal INVERTER_REF to every printed digit. The source folder holds only inverter_reference.py, while the comment in test_u45_screens.py:169-170 names that folder as the source of values at rtol 1e-8. The script's own runs now on disk cover six of the eight points, all at 1e-6. My own run of unipolar 100 ns gives V1 357.27960 V and THD 0.07365 %, against 0.073739 % in the table (0.12 % apart). The other five agree more closely, for example bipolar 300: 0.29679 against 0.296836 %. The values are right; only the attribution is inexact.

### R-7 [nit] The stated run time of the reference is too short

**Where:** lfphys/sources/explore_u45_inverter_2026-12-28/inverter_reference.py:14

«about three minutes a point at 10⁻⁶». The recorded runs in rp/ print 304 s (unipolar 100 ns) and 311 s (unipolar 300 ns). The machine was shared.

**Proposal:** «about five minutes a point».

**A second reader (confirmed, nit):** The six finished runs in rp/ print 275 to 311 s. My own run of unipolar 100 ns at 1e-6 took 251 s in a one-CPU container on the shared 16-thread machine. «About three minutes» is too short; «four to five minutes» fits.

### R-8 [nit] An SVD in every Newton iteration of every re-initialisation of a nonlinear circuit costs time only in large circuits

**Where:** lfphys/lfphys/theories/approx/circuits.py:1008 and 1067

cost.py: an RC ladder with a diode and 21 restarts, one run each on a shared machine. Per re-initialisation, old -> new:
- N = 14: 3.3 -> 2.4 ms (noise).
- N = 44: 5.8 -> 9.5 ms.
- N = 104: 7.2 -> 24.6 ms.
- N = 304: 55 -> 156 ms, 14 % of the run instead of 4 %.

In the school worlds' tests the function's total was 0.034 s of 34 s (s24) and 0.018 s of 68 s (s27).

**Proposal:** Optional: call it only when the circuit has a VSource with r_out == 0 or an i_limit. With r_out > 0 and no limit the source's own row always contains its current, so it cannot be undetermined.

**A second reader (confirmed, nit):** The cost is reproduced with my own RC ladder with a diode and 15 restarts (cost2.py), timing the function alone. N = 14: 0.13 ms a call. N = 44: 0.36 ms. N = 104: 1.65 ms (3.1 % of the run). N = 304: 20 ms a call, 160 of 224 ms per restart, 11.1 % of the run. So it matters only in large circuits.

The reasoning in the proposal is wrong, though: «With r_out > 0 ... it cannot be undetermined». On tree3 the function returned a step in circuits with r_out from 0.1 mOhm to 1 Ohm, because the source's row also contains the bus voltage, which the noisy matrix leaves free. The restriction to r_out == 0 (or an i_limit) is still worth taking: it would also keep the function out of those circuits, where it does harm.

**Checked and found right:**

- Soundness of the idea itself: right. The current of an ideal source across capacitances only has no algebraic equation at a restart. The old value is a sound choice because TR-BDF2's last stage uses only k1+k2 = Δq/(d h), so a wrong k1 cancels. Checked in ramp.py with a 100 -> 300 V ramp of the ideal source: the kept 1.7e-7 A becomes 4.120 mA after the first step, as with r_out = 1 mOhm (4.120 mA), and the charge agrees to 7e-5.
- Misfires in the worlds: none found. I logged every call while running the bench tests on tree3. Calls / steps returned: s24 189/0, s25 135/0, s26 71/0, s27 181/0, s46 bench 8/0. s31 (3/0) and s32 (23/0) are partial: cut at 170 s. Where None is returned the old _solve path runs unchanged.
- In s24, 21 matrices fall below the 1e-13 threshold (smin/smax 4e-15, the ohmmeter's nearly floating pair o1/oa). The null vector is voltages with the source current at 1e-12, so the 0.3 test rejects them correctly.
- u45's converter (psfb.py): only its first re-initialisation was reached in 170 s (2 calls, 0 returned, smin/smax 4e-12). All its VSources and those of device_commutation have r_out > 0, so the function cannot act there.
- Two ideal sources in series: both currents kept (38.48 A) and the gate jump is right even at a real edge. i_limit in current limit (38 A): regular matrix, unchanged from the old engine. The pure inductor case is still refused naming b.
- Reference, tableau: equal to Hairer & Wanner's SDIRK4 as I know it (no source was opened), with c = row sums. In exact fractions all 8 order conditions to order 4 hold for b. The embedded weights satisfy the 4 conditions to order 3 and fail those of order 4. The error estimate is h Σ(b-b̂)F filtered by (M - hγJ)^-1 with exponent -1/4, consistent with order 3.
- Reference, laws: against the engine's elements at 2 x 4000 random states (bipolar 100 ns, unipolar 300 ns, times within 1 us after the gate edges), F agrees to 1.2e-14 and the charges to 2.2e-12 relative. M agrees with central differences to 3.5e-8, J to 8e-4 (worst on entries of 1e-8 S, at the difference's rounding). The diode was compared with Diode.current.
- Reference, results: V1 and THD recomputed from o9/*.1e-7 and *.1e-8 agree with each other to 3e-5 relative and with INVERTER_REF to every digit. The start and end states of the two commutation tests are those of o9/unipolar100 and unipolar300 at -0.3 and -0.1 ms. The script's --help works by the documented command. It needs only numpy and the repository paths it states.
- New tests on the old engine: all 5 body-diode cases, the ideal-source test and both u45 commutation tests fail (8 failed); the inductor test passes on both.
- Mutants of the new engine: cap 1e-3 fails 7 tests, cap 1e-4 fails 6 (4 of 5 diode cases and both u45 tests), cap 1e-5 fails 1 (Tellegen 1.8e-6 against 1e-6). «dx = None» instead of the new function fails only the ideal-source test.
- test_way_3_the_built_harmonics_against_a_second_solver was SKIPPED in my runs (U45_RECORDINGS is not set), so I did not see it pass. It should fail on the old engine: the recorded old run at reltol 1e-4 (o9/eng_unipolar300_1e-4.log) gives THD 0.410 % against 0.3407 %, 20 % off with a limit of 5 %.
- The new engine at reltol 1e-3 (o10 logs) is off in THD by up to 32 % (unipolar 0 ns: 0.01926 against 0.014584 %), which agrees with the comment at RELTOL_INV in viz.py.
- Not checked: the full u45 periods at 1e-4, the screens tests of the worlds, r14, and error_norm='all' beyond the gate-edge case (there tree3 with the ideal source needs 7 stall restarts, 4 with the proposed fix, 0 with r_out = 1 mOhm).

**The second reader's own finds:**

- [error, a regression; root cause older than the change] The new function also acts on sources WITH a series resistance and returns a wrong bus voltage and current; ordinary turn-ons that ran correctly are now refused. Where: lfphys/lfphys/theories/approx/circuits.py:1076 (the 0.3 test), root cause at 968 with 977-981.

Circuit: VSource with r_out, one CFD7 or P7 MOSFET as a high-side switch, 5 to 300 Ohm to ground (with or without an inductor branch), no capacitance from the midpoint to ground, driver edge at 1 us. The right state is known in closed form (charges held, KCL of bus + midpoint, the source's row).

Example (review_e/refA/ind3.py): 48 V, r_out 1 mOhm, 20 Ohm, 12 -> -5 V.
- Old engine: VB.i 2.37175 A kept, bus 47.9976 V, runs.
- tree3: VB.i -3453.7 A, bus 51.45 V, midpoint 50.89 V, then circuit.stall, whose text blames a diode's recovery.
- r_out = 0.1 Ohm: old right, tree3 bus 51.22 V and a stall.

Scan (one.py, seeds 4, 8, 9; 220 circuits, 196 with a DC point):
- Turn-on: old 107 of 107 right, tree3 102 of 107, the other 5 now circuit.stall.
- Turn-off: old 27 of 89 right, tree3 21 of 89.

The turn-off was therefore already mostly broken before the change.

Cause (diag.py): the 'fast' step zeroes the body diode's row of dq/dx (its charge, 2.7e-26 F) but leaves that charge's entry in the bus row. The column scaling lifts the entry to 1, so the rank comes out as 3 instead of 2 and the KCL equation of bus + midpoint is lost as a 'charge' row. The matrix is then singular in a common shift of bus, midpoint and gate (1 V) with VB.i (-1/r_out A). The function's test compares these amperes with volts: at r_out <= 0.3 Ohm the voltages fall below 0.3 of the maximum, so it reports «only a source's current is undetermined» and returns a step, although the node voltages are undetermined too. That contradicts its docstring.

The clean-up of U2 proposed in finding 0 does not cure this: the scan of seed 4 is identical to tree3 with it.

Proposed fix, tried as review_e/refA/fix4/circuits.py: the clean-up of finding 0, plus after Jq[fast] = 0.0 the lines
    big = np.max(np.abs(Jq), axis=1)
    Jq[np.abs(Jq) <= 1e-10 * big[:, None]] = 0.0
plus 1e-9 in place of 0.3 in the test on V0.

Results with it: 196 of 196 restarts right and run (all three seeds); the ideal-bus set still detected in 40 of 40; jumps of the source still refused by name (28) or taken cleanly (2); two series inductors refused by name in all eight cases, naming b. test_circuits.py, test_circuit_devices.py and test_circuit_parts.py: 213 passed, plus one setup error (test_refusal_codes needs the fixture ru of the tests' conftest, which I had not copied). A cut of 1e-14 instead of 1e-10 was not enough: 3 of 56 were still wrong. With only the threshold changed (fix3) the turn-ons are right again (37 of 37 in seed 4), but the turn-offs stay broken as in the old engine. I did not run the worlds' own tests with fix4.

Test to add: this single-switch circuit with r_out = 1 mOhm, both edges, asserting the closed-form midpoint voltage and VB.i.

## Second round: the fixes made after the first (engine)

### F-1 [should-fix] The clean-up of U2 also zeroes real components: a node with a small capacitance in a floating capacitive group loses its current from Kirchhoff's law at a restart

**Where:** lfphys/lfphys/theories/approx/circuits.py:985-991 (Transient._reinit)

The comment says «a row wholly in the range has no part in the complement», but the code zeroes every small entry, not only rows wholly in the range. For nodes joined only by capacitors (a group that floats in dq/dx) the physical null vector is (1,1,...,1), so the row-scaled entry of a node is about C_node/C_max, and this is real. The threshold N*eps*S0/S[r-1] is taken over the whole circuit: an unrelated weakly grounded capacitor makes S0/S_r = 4e6 and lifts it to the cap of 1e-9.

Run (tree6; review2/w/e2/syn4.py): 10 V step behind 10 Ohm into s; C1 = 1 mF from s to e, Cs = 1 pF from s to a, 10 Ohm from e and from a to ground; beside it 1 mF from x to y with 1 nF from y to ground.
- v_s right after the restart, tree6: 4.99998 V
- exact: 3.33332 V
- without the clean-up (tree3's code): 3.33332 V
A variant with R_source = ESR = 10 mOhm and 1 Ohm from a to ground (syn2.py) leaves a KCL residual of -5 A, the whole of i_a, against -5e-7 A without the clean-up.

Limits of the effect:
- The circuits with an error of volts are refused later by both versions («no step converges»), so they show the wrong x+ only.
- In a random search (find.py, 465 circuits aimed at this case, reltol 1e-3) 178 runs complete with tree6. The worst errors of v_s after the restart are 7.5 mV of 8.4 V, and 0.05558 V against the exact 0.05255 V (6 %; C1 100 uF, Cs 0.064 pF, C2 310 uF, Cw 150 pF). Without the clean-up all six worst cases are exact to 3e-9 V.
- No circuit of the worlds that I ran is affected (see checked).
- No test guards the threshold: the mutants «threshold = eps» and «threshold = 1e-9» both pass the 14 selected tests.

**Proposal:** Decide by structure, not by the size of an entry: split the scaled dq/dx into connected blocks (the bipartite graph of its nonzeros) and zero U2 only in the rows of blocks with full row rank (rank with the same 1e-11*S[0]). Such rows have no complement at all, and no threshold on entries is needed. I tried it (review2/w/e2/blockfix.py):
- it gives the same x+ as the version without the clean-up in all the synthetic circuits above
- it passes the 14 tests selected by «body_diodes_stage or ideal_source or inductors_in_series»
- it agrees with the present clean-up on u45's converter at t = 0 to 4e-5 of the tolerance
- a new split costs 10.8 ms against 9.6 ms
Add the 10 Ohm circuit above as a test of x+ against its closed form.

**A second reader (confirmed, should-fix):** Reproduced with my own script (review2/w/ve2/f0.py). Circuit: 10 V step behind 10 Ohm, C1 1 mF, Cs 1 pF, 10 Ohm to ground twice, beside it 1 mF with 1 nF to ground. v_s right after the restart is 4.999975 V in tree6. The closed form is 3.333322 V, and tree3, the published tree and tree6 without the clean-up line all give 3.333322 V, so the change makes x+ worse than the published code. The entry lost is real: about Cs/C1/sqrt2 = 7e-10, below the 1e-9 cap. With Cs 1.5 pF, or without the unrelated weakly grounded capacitor, tree6 is exact.

The effect is limited, as the finding says. Every circuit with an error of volts is refused later, by the published code too. In my own random search (f0b.py, 654 circuits aimed at this case) 208 have x+ off by more than 1 mV, but only 3 of those complete, the worst by 12 mV of 9.73 V. Small voltages can be off by a large factor: 0.0014 V instead of 0.00058 V.

The mutants 'threshold = eps' and 'threshold = 1e-9' both pass the 14 selected tests; removing the clean-up fails 5. The blockwise variant gives the exact x+ in all my circuits and passes the 14 tests and the 2 line tests.

One caution on the proposal, by algebra and not run: if a grounded block's charge depends one-way on a floating block's voltage, the joint block is not of full rank, although the grounded rows are wholly in the range. The rule would then leave the rounding in those rows.

### F-2 [nit] The «9 % in the diode's energy» at 30 kV is a difference between two Newton tolerances, not the error

**Where:** lfphys/lfphys/theories/approx/circuits.py:896-899 (docstring of _tol)

Docstring: «at 30 kV and reltol 1e-3 9 runs of 32 were, with up to 9 % in the diode's energy». In review_e/vnewt/v4_new_3.txt the number is «diode energy against the junction-scaled tolerance: worst 0.089». The comparison with a reference is in v7_new.txt: «V 30000: worst of 32: as is 3.6723e-05 J, junction-scaled 3.3712e-05 J, reference 3.8526e-05 J». In that case the present tolerance is 4.7 % from the reference and the tighter Newton 12.5 %, so the 9 % lies within the step error at reltol 1e-3. A reader takes it as the error made by Newton's tolerance.

**Proposal:** Say what was compared, e.g. «... 9 runs of 32 were; the diode's energy then differed by up to 9 % from a run with Newton's tolerance scaled to the junction, within the step error at that reltol (5-13 % against a run at 1e-6)».

**A second reader (confirmed, nit):** Re-ran the case (30 kV, 0.328 nF, 0.407 A; ve2/f1.py, f1b.py). At reltol 1e-3 the present tolerance gives 3.6723e-5 J and the junction-scaled one 3.3712e-5 J, which is the 8.9 %. The reference is 3.85258e-5 J at 1e-6 and 3.85258e-5 J at 1e-7; the closed form I*Vf*(dead - C*V/I) gives 3.8537e-5 J. So the present code is 4.7 % low and the tighter Newton 12.5 % low: 9 % is a difference between two Newton tolerances, not the error.

One correction to the proposed wording: these errors do not shrink with reltol. At 3e-4, 1e-4 and 1e-5 they stay at -4.4 to -4.7 % and -12.5 to -13.1 %. 'Within the step error at that reltol' should rather be '5-13 % off a run at 1e-6 at any reltol from 1e-3 to 1e-5, with error_norm="states"'.

### F-3 [nit] The _jacobian half of the N-1 fix is not guarded by any of the new tests

**Where:** lfphys/lfphys/theories/approx/circuits.py:1335 (_newton); lfphys/tests/test_circuit_devices.py, test_a_body_diodes_stage_is_solved_at_a_loose_step_tolerance

Mutant «stale_E0» (review2/w/e2/mutp.py): _at_roundoff again gets the matrix of the last factorisation (lin + E0) in place of self._jacobian(a, stamps). All 14 selected tests pass, and a scan of random half bridges with the factored solver finds no bad stage (0 of 67 at reltol 1e-3, 0 of 11 at 1e-6). The residual test in _corrected alone, by refactoring, covers these cases. The other half is guarded: with the residual test removed 1 test fails and the scan finds 4 bad of 58 and 1 of 9. The present code is right; a later return to the stale matrix would pass unnoticed.

**Proposal:** Add a direct check, e.g. one _newton call whose stored factorisation was made at an overshot junction (large E0), asserting that a residual far above 1e-12 of the present Jacobian's terms is not accepted. Or state in the comment that the residual test alone covers the known cases.

**A second reader (confirmed, nit):** The mutant stale_E0 passes the 14 selected tests in my run, and also the factored-solver test of test_circuits.py and the new recovery-behind-a-line test of test_tline.py (3 passed). Removing the residual test fails 1.

I also probed _newton directly with a factorisation made at an overshot junction (ve2/f2b.py, f2c.py; 360 calls, h 1e-10 to 1e-7 s, overshoot 0.56-0.90 V). With the residual test on, neither the present nor the stale matrix accepts a stage off by more than 1 % of the load. With it off, the stale matrix accepts 222 bad stages and the present one 86. So the _jacobian half does matter by itself, but the residual test covers it in every case I tried. No wrong result follows today; this is only a gap in the tests. A direct test of this half would have to switch the residual test off, or call _at_roundoff with the matrix _newton passes.

### F-4 [nit] The module docstring still gives the old rule for refactoring

**Where:** lfphys/lfphys/theories/approx/circuits.py:77-81

«Z = A^-1 P on the unknowns the nonlinear elements touch, refactored when the correction dominates». Since N-1 the correction is also refused when the solution found leaves more than 1e-6 of a row's right-hand side beyond its rounding (_lsolve, _corrected), and in my runs this is the usual reason to refactor: tree6 makes 1.1-2.4 factorisations a step against 0.6-1.3 in tree3 on the same circuits.

**Proposal:** «... refactored when the correction dominates or its solution does not satisfy the present system (``_lsolve``)».

**A second reader (confirmed, nit):** Lines 77-81 still say 'refactored when the correction dominates'. I counted the reasons for a refusal on 34 random half bridges with the factored solver (ve2/f3.py): 141 by the residual test, 0 by the 1e6 rule. The stated reason therefore never occurred and the real one is missing.

My factorisation counts differ from the quoted ones: 1.50 and 1.38 a step in tree6 against 1.13 and 1.07 in tree3 at reltol 1e-3, and 1.02 and 1.00 against 1.00 and 0.96 at 1e-6.

### F-5 [nit] The gate-edge test's docstring gives the -1.3e8 A and the 2.6 V for both directions; they belong to one

**Where:** lfphys/tests/test_circuit_devices.py:913-916

«The high side's driver steps 12 -> -5 V (it conducts 38 A) or -5 -> 12 V (both switches off): ... the ideal source's current, which came out as -1.3e8 A with the gate 2.6 V off». Run on tree3 (review2/w/e2/edge.py): 12 -> -5 V gives -1.274e8 A and a gate jump of -2.631 V instead of -5.238 V; -5 -> 12 V gives -0.685 A (left limit 6.7e-7 A) and the right gate jump, 5.2381 V.

**Proposal:** «... came out as -1.3e8 A with the gate 2.6 V off in the first case, as -0.69 A instead of 0.7 uA in the second».

**A second reader (confirmed, nit):** Re-ran edge.py on tree3 with the ideal source. 12 -> -5 V gives 38.48 -> -1.274e8 A and a gate jump of -2.631 V instead of -5.238 V. -5 -> 12 V gives 6.67e-7 -> -0.685 A and the right gate jump of 5.2381 V. The docstring attributes -1.3e8 A and 2.6 V to both directions. The published tree gives the same -0.685 A in the second direction and refuses the first as a stall.

### F-6 [nit] The reference script says the bus too was started 200-400 V away; it was moved by 10 V

**Where:** lfphys/sources/explore_u45_inverter_2026-12-28/inverter_reference.py:7-9

«the bus's and the midpoints' voltages at -5 ms are the engine's DC state; starting them 200-400 V away changes the THD of 0-20 ms by 2e-4 of itself». The check (review_e/undet/start.py) starts a = c = 200 V with the bus at 400 V, and a = c = 0 with the bus at 390 V. I re-ran it with the C transcription: THD 0.073671, 0.073658, 0.073662 %, at most 1.8e-4 of itself. The number is right, but only the midpoints were moved by 200-400 V.

**Proposal:** «... starting the midpoints 200 or 400 V away, in the second case the bus 10 V lower, changes the THD ...».

**A second reader (weaker, nit):** It is true that the recorded check moved the bus only to 390 V: start.py gives THD 0.073671, 0.073658 and 0.073662 %, which I reproduced. But the docstring's statement holds as written. With my own build of ref.c (ve2/f5.py), starting bus, a and c all at 200 V, or all at 0 V, changes the THD by 6.3e-5 and 7.3e-5 of itself, and a = c = 0 with the bus at 400 V by 1.1e-4, all below the stated 2e-4. Two builds of the same C file already differ by about 1e-4 (0.073671 against 0.073678 %), so this is the rounding level at rtol 1e-6. The sentence is not false and need not change; at most the wording could say that this is an upper bound.

**Checked and found right:**

- New tests on tree3's engine (the new test files run against it): 9 of the 14 selected device tests fail (the four factored-solver cases, the four ideal-source tests, inductors in series) and both new line tests fail with the TypeError. The five dense body-diode cases pass on tree3, as they should. On tree6 all 14 and both line tests pass.
- Mutants of tree6 on the 14 selected tests. Killed: residual test removed (1 fails), Newton tolerance back to reltol (8), clean-up removed (5), _undetermined_source_current switched off (3), its check of the other unknowns removed (1), its solvability check removed (1). Survive: stale matrix in _at_roundoff, clean-up threshold = eps or 1e-9 (both reported); residual tolerance 0.1 |b| or 0 |b|; the r_out == 0 condition dropped (no wrong result expected: with r_out > 0 the source's own row has a nonzero entry for its current).
- _corrected, the linear-residual test: row-wise and homogeneous in each row's unit, so amperes, volts and webers do not mix; a row with b = 0 is judged by 1e-13 of its own terms; NaN or a singular correction leads to a refactorisation and then _NoConvergence; no endless loop, since the refactored solution is not tested again. Read in the code and run on half bridges, a 150-node ladder beside one, and rectifiers with 4, 204 and 804 unknowns.
- Accuracy of the factored solver on tree6, own seed: 0 bad stages of 35 half bridges at reltol 1e-3, 0 of 7 with a 150-node ladder, 0 of 10 at 1e-6; worst unbalanced current 9e-5 of the load's. Some intermediate Newton steps differ from a dense solve, but no accepted stage was unsolved.
- The error-estimate solve in _step does not refactor at every step: refused 2 of 202 times (204 unknowns), 17 of 210 (804 unknowns), 0 or 1 per run on the ladder bridges. The estimates I compared with a dense solve all agreed. Cost of the whole change: CPU time 6.6 s against 3.9 s at 204 unknowns, 29 s against 21 s at 804, single runs on a busy machine; the step counts are the same.
- Clean-up of U2 on the worlds' circuits, each re-initialisation done with and without it: 7 in the tests of s46, s32, s31 and s24 (the run was cut at 110 s after 16 passed and 1 skipped, so not all of these files ran) and 44 in the first 19 tests of test_circuits.py: nothing zeroed, x the same. u45's converter (psfb.py), only the re-initialisation at t = 0 (the run was cut before a second one): the clean-up removes noise from VB.i (4.3333e-6 A as before the restart, against 1.0e-5 A without it); one real entry of 3.8e-14 in gA is zeroed, harmless beside the row's norm of 1.
- 95 re-initialisations of random RLC circuits with a finite r_out (capacitances 1e-12 to 1e-3 F): entries zeroed in 10, in the five printed all rounding by a refined complement; the largest change of x is 0.003 of the tolerance. The harmful case needs a capacitance ratio below about 1e-9 inside a floating group and was found only by aiming at it.
- «With an output resistance its own equation does»: true. With r_out = 1 mOhm, without a limit and with i_limit above or below the switched load's current, the current after the restart equals the one before (9.999e-6 A, held by the charges). Linear circuits with an ideal source across capacitors are refused beforehand (circuit.loop_of_sources) in all three trees, so the clean-up does not make them newly singular.
- The jump of an ideal bus: circuit.stall on the published tree, as the test's docstring says; circuit.no_convergence on tree3; circuit.singular_restart naming VB.i on tree6.
- Numbers in the docstrings. 86 half bridges = 34 + 32 + 20 runs at 400 V, 1 kV and 3 kV in review_e/vnewt/v4_new_3.txt, all without a bad stage; those ran at vabstol 1e-9, my scans at vabstol 1e-6 also give 0 of 100 (400 V) and 0 of 66 (3 kV). 9 of 32 at 30 kV: the same file. 180 times: 177 in my run of tree3 (1.199e-5 J against 6.77e-8 J). 270 A: 266.6 A in review_e/newtol/fact2_new.txt. 1e-6 V against 0.03 V: v3_new_3.txt.
- LineTransient._restart(tau_min): passes the limit on; the recovery behind the line ends with one stall restart, later than without the line by less than 5 ns, with both error norms (test run on tree6).
- inverter_reference.txt: the eight lines are those of the runs in rp/; against INVERTER_REF the largest differences are 0.69 mV in V1 and 0.12 % of the THD, as its header says; 183-311 s a point fits «about five minutes».
- Not done: a full inverter period, the slow converter tests, the world part of the change (world.diff), a lossy line with a diode for the cost of the factored solver.

## Second round: the world u45

### W-1 [should-fix] READMEs: «the harmonics … agree with a second solver's within 1 %» is false for the 3rd and 5th harmonics the world shows; only the THD does

**Where:** visualizations/u45_power_electronics/README.md:72-74 and README.ru.md:76-79

EN: «The run's relative tolerance is 10⁻⁴ a step: the harmonics of the output, parts in ten thousand of 400 V, then agree with a second solver's within 1 %». RU: «гармоники выхода … расходятся со вторым решателем не больше чем на 1 %». I compared V3 and V5 of o11/inverter_*.json with the reference at rtol 1e-8 (o9/*.1e-8.txt, FFT of the 2500 samples):
bipolar 0 ns: V3 -0.01 %, V5 -1.86 %
bipolar 100 ns: +2.09 %, -2.10 %
bipolar 300 ns: +1.24 %, -1.80 %
bipolar 1000 ns: +0.36 %, -0.83 %
unipolar 0 ns: +2.29 %, -2.64 %
unipolar 100 ns: +0.71 %, -1.49 %
unipolar 300 ns: +0.26 %, -0.35 %
unipolar 1000 ns: +0.06 %, 0.00 %
Five of the eight points have a harmonic more than 1 % off. The V3 and V5 values in inverter_reference.txt (rtol 1e-6) give the same picture. v3_amp and v5_amp are readouts of the Lab step «deadtime», so a reader can compare them. The THD does agree: largest deviation 0.92 % (bipolar, 0 ns). The comment at viz.py:67 («the THD within 1 %») is correct.

**Proposal:** Say what was measured. EN: «the output's THD, parts in ten thousand of the fundamental and up, then agrees with a second solver's within 1 % at the atlas's eight points (its 3rd and 5th harmonics within 3 %)». RU: «КНИ выхода при ней расходится со вторым решателем не больше чем на 1 % во всех восьми точках атласа (3-я и 5-я гармоники — не больше чем на 3 %)».

**A second reader (confirmed, should-fix):** Reproduced with my own FFT of the 2500 samples of o9/*.1e-8.txt against the o11 points. V3 / V5 deviations: bipolar 0 ns -0.01 / -1.86 %, 100 ns +2.09 / -2.10 %, 300 ns +1.24 / -1.80 %, 1000 ns +0.36 / -0.83 %; unipolar 0 ns +2.29 / -2.64 %, 100 ns +0.71 / -1.49 %, 300 ns +0.26 / -0.35 %, 1000 ns +0.06 / 0.00 %. Five of the eight points have a shown harmonic more than 1 % off. The THD deviates by at most 0.92 % (bipolar, 0 ns), so only the THD sentence is true. In volts the differences are small: the largest is 10.5 mV (V3, bipolar 300 ns), 2.6e-5 of 400 V. The proposed wording (THD within 1 %, V3 and V5 within 3 %) fits the numbers.

### W-2 [should-fix] The Lab 3 table row does not render its new content: the unescaped |H| splits the cell, so every THD value and the [error in earlier] note are dropped

**Where:** visualizations/u45_power_electronics/README.md:125 and README.ru.md:130

The row has «−(8/π)·V·f_sw·|H| = −10.2 V/µs; THD at 0, 0.1 …» with bare pipes in a five-column table. I rendered both files with markdown-it's table rule. The row's five cells come out as: 'Lab 3' / 'the dead time against the fundamental' / '−V·t_d per switching period, the closed form' / 'slope −9.8 V/µs (bipolar), −10.0 (unipolar) against −(8/π)·V·f_sw·' / 'H'. Everything after «|H|» is discarded: −10.2 V/µs, all eight THD values, «a second solver gives each within 1 %», the [error in earlier] tag and the status «right way». The Russian row does the same. GFM also ignores excess cells. The bare pipes were already in the published row, but the correction this change adds is what now goes unseen.

**Proposal:** Write «\|H\|» in both rows; r01's and r03's READMEs already escape pipes in their tables. The bullets at README.md:139 and README.ru.md:145 are outside a table and need no change.

**A second reader (confirmed, should-fix):** I split both rows on unescaped pipes. README.md:125 and README.ru.md:130 have 7 cells under a 5-column header, and they are the only malformed rows in the two files. Cell 4 ends at «…·V·f_sw·» and cell 5 is «H». The cell with -10.2 V/µs, all THD values, «a second solver gives each within 1 %» and the [error in earlier] note is the 6th, the status the 7th. GFM ignores cells beyond the header's count. I had no Markdown renderer at hand, so this rests on the cell count and that GFM rule, not on a rendering of mine. The bare pipes are older than the change, but the correction it adds is what gets lost.

### W-3 [nit] The new test's docstring gives a wrong reason: the current does not change its sign in the tested window

**Where:** visualizations/u45_power_electronics/tests/test_u45_screens.py:185-186

The docstring says «the load's current is a few tenths of an ampere and changes its sign within the period». In the second solver's records over −0.3…−0.1 ms (o9/unipolar100.1e-8.txt and unipolar300.1e-8.txt, 19 times each, every gate edge included), the filter inductor's current stays positive: 0.150…0.690 A at 100 ns and 0.111…0.622 A at 300 ns, with no sign change. The load's own current u/R is −0.88…−0.45 A, also without a sign change. The figure «up to 12 µs × 400 V lost at one commutation» is right: −0.00499 V·s = 12.5 µs × 400 V at −0.1737 ms in the old engine's full run (o9/eng_unipolar100_1e-3.npz).

**Proposal:** «the filter's current is only 0.1 to 0.7 A there, so a midpoint swings slowly after a turn-off, and the engine left a leg's commutation unsolved (up to 12 µs × 400 V lost at one; …)».

**A second reader (confirmed, nit):** I ran the test's window (-0.3 to -0.1 ms) with the tree6 engine at reltol 1e-4 and 4001 reported times. The filter inductor's current stays at 0.148…0.690 A (100 ns) and 0.109…0.623 A (300 ns), with no sign change. The published engine at 1e-3 gives the same ranges. The second solver's 19 samples give 0.149…0.690 A and 0.111…0.622 A. The load resistor's current u/R is -0.88…-0.45 A, also without a sign change. The docstring's reason is wrong; the test itself is sound: both cases pass on tree6, and the old engine gives tellegen_excess = 1.0 in both, so the test's first assertion would fail there.

### W-4 [nit] viz.py comment: the old samples' largest Tellegen residual was up to 1.42, not 1.0

**Where:** visualizations/u45_power_electronics/viz.py:69-70

The comment reads «the median of the samples within 3 %, their largest 1.0». The published checks' note values («their largest {mx}») in oldpts are 1.4e-7, 4.4e-6, 1.000 and 1.7e-6 for bipolar 0/100/300/1000 ns, and 2.5e-5, 1.073, 1.421 and 1.027 for unipolar. The figure 1.0 is the other quantity, the run's own measure over every step (0.99999…1.0000 at five of the eight points).

**Proposal:** «the median of the samples within 3 %, while the run's own measure over every step was 1.0 at five of the eight points».

**A second reader (confirmed, nit):** Read from the notes in oldpts/inverter_*.json. The samples' largest residuals are 1.4e-7, 4.4e-6, 1.000, 1.7e-6 (bipolar 0/100/300/1000 ns) and 2.5e-5, 1.073, 1.421, 1.027 (unipolar). The run's own measure over every step is 1.000 at five points (bipolar 300 ns and all four unipolar), 0.057 at bipolar 1000 ns, and about 1e-5 at the other two. In viz.py:69-70 «their largest 1.0» refers to the samples, whose largest is 1.42.

### W-5 [nit] The [error in earlier] note names only the unipolar THD; the published bipolar values were up to 11 % off too

**Where:** visualizations/u45_power_electronics/README.md:125 and README.ru.md:130

The note reads «[error in earlier: slopes −9.1 and −9.4, unipolar THD 0.020, 0.99, 0.99, 1.4–1.5 % …]». The published bipolar points (oldpts) were 0.0128, 0.0941, 0.330 and 1.030 %, against the reference's 0.0121, 0.1009, 0.297 and 1.026 %: +5.7 %, −6.8 %, +11.3 %, +0.4 %. A reader of the note would take the bipolar values shown before as correct.

**Proposal:** Add «bipolar 0.013, 0.094, 0.33, 1.03 %» to the note in both languages, or «bipolar THD up to 11 % off».

**A second reader (confirmed, nit):** Published bipolar THD against the second solver: 0.01280 / 0.01211 (+5.7 %), 0.09409 / 0.10093 (-6.8 %), 0.33028 / 0.29684 (+11.3 %), 1.03030 / 1.02586 (+0.4 %). The note in both READMEs lists only the unipolar THD as wrong. The earlier README row printed only 0.013 and 1.03 % for bipolar, but the site showed all four points.

### W-6 [nit] The «STATUS V61 (cl)» that the READMEs, tests and comments cite still gives the old diagnosis and other values

**Where:** STATUS.md:72, item (cl); cited from README.md:125, README.ru.md:130, viz.py:69 and 552, engine/parts.py, tests/test_u45_screens.py:185 and 503

In tree6 item (cl) is still open. It says the THD «is not converged» because of reltol 10⁻³ and lists values «at 10⁻⁴» of 0.18 % (unipolar, 100 ns) and 0.41 % (300 ns). The new texts cite it for the opposite: a fault in the engine's Newton, and 0.074 % and 0.34 % at 10⁻⁴. STATUS.md is identical in tree and tree6, so this may simply be pending.

**Proposal:** Rewrite (cl) in the same commit: the Newton cause, the values at 10⁻⁴ with the fixed engine, the second solver, and that 0.18 % and 0.41 % came from the old engine [error in earlier].

**A second reader (weaker, nit):** True of the snapshot: STATUS.md is byte-identical in tree and tree6, item (cl) is open, blames reltol 1e-3 alone and gives 0.18 and 0.41 % at 1e-4. But the rewrite is already prepared in status_edit.py. It closes (cl), names the Newton cause, tags the old explanation and the 0.18 / 0.41 % as [error in earlier], and gives the eight new values and the second solver, which is what the finding proposes. It is not yet applied to the repository's STATUS.md. So this is a pending step, not an omission: apply that script in the same commit.

### W-7 [nit] The inverter's run now costs several times more; the CI table and the full-length i18n run still assume the old cost

**Where:** visualizations/site/plan.py:82 («u45_power_electronics.inverter»: 13); visualizations/tests/test_i18n.py, SMALL (no u45 entry)

Steps per run rose from 25 886 to 56 050 (bipolar, 100 ns) and from 33 369 to 70 008 (unipolar, 300 ns): o9/eng_*.log against the checks' notes in o11. Newton iterations per step rose from about 4.5–4.8 to 5.9–6.3 (o9 against o10 logs, both at 10⁻³). That is roughly 2.8 times the work, so by estimate the 13-minute job becomes about 35–40 minutes; I did not measure it on CI. On this loaded host the eight points took 15 050 s of wall time in all (o11/inv_*.log). MINUTES only sets the order of the matrix, so nothing breaks there. test_i18n runs every preset of u45, the inverter included, at full length in the shard «tests:i-z s0».

**Proposal:** Update the 13 after the next recording. Check the time of the shard «tests:i-z s0» on the next run. If it matters, give test_i18n a cheaper inverter; u45 has no parameter for that today.

**A second reader (weaker, nit):** The step and Newton counts reproduce (25 886 to 56 050 steps, 33 369 to 70 008; about 4.5-4.8 to 5.9-6.2 iterations a step), and so does the 15 050 s sum. The factor 2.8 is an estimate from counts. I measured CPU time over the first 0.6 ms, old code at 1e-3 against new at 1e-4: 12.3 to 29.9 s (bipolar, 2.4 times) and 21.1 to 41.0 s (unipolar, 1.9 times), one run each on a loaded host. That makes the 13-minute job about 25-32 minutes, not 35-40. The table in plan.py is documented as the measurements of a named CI run and only orders the matrix, so nothing in it is false or broken. The finding overlooks that test_i18n.py also runs in the `check` job (pages.yml:105-125, timeout 90 min; 49 min by its comment, 61 by STATUS). By my estimate that job gains some 10 minutes, so it still fits. Worth watching, not a defect.

**Checked and found right:**

- Slopes: numpy.polyfit (least-squares line, the definition test_way_3 uses) of V1 over 0, 0.1, 0.3, 1 µs from o11 gives −9.755 (bipolar) and −10.011 V/µs (unipolar), i.e. the README's −9.8 and −10.0; the reference's own V1 gives −9.760 and −10.009. The end-to-end slope (0 to 1 µs) would be −9.75 and −9.98. The old points give −9.068 and −9.368, i.e. −9.1 and −9.4. Closed form: (8/π)·400 V·10 kHz·|H| with |H| = 1.0045 is 10.23 V/µs, as stated.
- The new engine at reltol 1e-3 (o10 logs) also gives −9.06 and −9.36, so the old slopes came from the tolerance, not from Newton. The READMEs do not claim otherwise.
- THD row: all eight printed values are the rounded o11 values; deviations from the reference are −0.92, +0.72, +0.63, +0.21 % (bipolar) and −0.26, +0.30, +0.01, +0.03 % (unipolar), so «each within 1 %» holds. Old unipolar values 0.0198, 0.992, 0.987, 1.435 % match oldpts; 1.51 was the old README's figure.
- viz.py:67 «at 10⁻³ up to 32 % off»: new engine at 1e-3, unipolar 0 ns gives 0.01926 against 0.014584 %, +32 %.
- INVERTER_REF: recomputed from o9/*.1e-8.txt, all eight V1 and THD values agree to the last digit given; 1e-7 and 1e-8 agree to 2e-6 % THD. inverter_reference.txt differs by at most 0.69 mV and 0.12 %, as its header and the test's comment say.
- inverter_reference.py: read whole; the SDIRK4 tableau and embedded weights are the ones I know from Hairer and Wanner; --help works; it ran in Docker at rtol 1e-4 (bipolar 300 ns, 78 s, THD 0.3055 %). Its claim that starting the midpoints or the bus 200–400 V away changes the THD by 2e-4 of itself holds: at most 1.7e-4 in 8 runs of the C transcription (unipolar 0 and 100 ns, rtol 1e-6). SPDX lines present, no private paths.
- Logic of test_way_3_the_built_harmonics_against_a_second_solver run on the JSON values: all eight new points pass V1 (1e-3) and THD (5 %); every one of the eight old points fails at least one of the two. The fixture's keys (modulation, float ns) match INVERTER_REF. I did not run it on a build.
- The new Tellegen check: new values are at most 2.5e-8 against the tolerance 1e-6; the old points' raw run values are 4.8e-6 to 1.0, all above it, and in the old engine's logs the excess equals the raw value to 5 digits, so all eight old runs would fail. The engine computes it at every accepted step, as the text says. It checks the solver's Kirchhoff consistency, not the accuracy of the integration; the README correctly leaves the harmonics to the test.
- test_the_inverters_commutations_beside_the_sines_zero passes in tree6 (3 selected tests, 40 s). The same window with the old engine (tree) fails at both dead times at reltol 1e-3 and at 1e-4 (excess 1.0; the current 105 % and 6–7 % off).
- «commutations near the sine's zero»: the old engine's large volt-second errors sit at −0.17, 9.83, 9.93, 19.83 and 19.93 ms, within 0.2 ms of the sine's zeros.
- parts.py docstring: per-sample residual up to 2e-3 at femtosecond steps (o10/dup_new.txt 0.00181) and 1 with the old engine (dup_old.txt).
- Russian: the README and ru.json say the same as the English apart from the findings above, in natural Russian; «двуполярная/однополярная» are used throughout and no «биполярная/униполярная» is left. The new check's name and note are in ru.json with the same placeholders, and the removed texts have no user left.
- The check's note reads like the world's other Tellegen notes («beyond each step's rounding allowance … raw …»); understandable at that level, no change asked.
- Nothing else in the world states the old values or relies on the 1 ms pieces: web/view.js, the lab's step, task sheet and variants (no numbers of V1 or THD there), lab_reference, inverter.py, psfb.py, u45_screens.mjs, RULES.md, the root READMEs. The only mention of the 1 ms pieces is the new comment in viz.py. The Lab 2 rows were not reviewed, as asked.

**The second reader's own finds:**

- [should-fix] The new test of the harmonics never runs in CI, while the README says «The harmonics are held by a test» (README.md:141-143, README.ru.md:146-149). test_way_3_the_built_harmonics_against_a_second_solver (tests/test_u45_screens.py:501) is under @needs_build, which needs the env var U45_RECORDINGS. No workflow in tree6/.github sets it: a grep for U45 finds only the world's README and its test file. The CI step «The built worlds' own tests of their recordings and atlases» (.github/workflows/pages.yml:332-357) lists 14 worlds and not u45. Evidence: `pytest -k built -rs` on tree6 gives «6 skipped, 24 deselected», the new test among them («U45_RECORDINGS (a private build of this world) is not set»). It matters here because STATUS V61 (cl) records that the published THD moved with the CI runner's processor, so a private build does not check the points the site publishes. Fix: add `u45_power_electronics:U45_RECORDINGS` to that step's list and title (the test's name already matches `-k built`; first check that u45's other five built tests pass on CI's recordings), or say in both READMEs that the test runs only on a private build with U45_RECORDINGS set.

## Third round: the split by blocks

### S-1 [error] R-1 comes back when a vanishing but nonzero junction capacitance joins a floating group to a grounded block with an ideal source: 7.5e33 A and a missing 0.5 V jump, without a refusal

**Where:** tree8/lfphys/lfphys/theories/approx/circuits.py: _split, lines 232-262 (np.nonzero(A) decides the blocks); effect in _undetermined_source_current, lines 1096-1126

_split joins rows by any nonzero entry, however small, and no longer cleans U2. If such an entry links a floating group to a grounded group, the two form one block that is not of full rank. The grounded rows then keep a tiny weight (c/C or rounding) in the algebraic combinations. When the grounded node hangs on an ideal source, its current enters the matrix only with that weight. The column scaling in _undetermined_source_current lifts the weight to 1, so the source's current is solved from it.

Circuit (review3/w/e3/weak3.py): ideal 10 V at 'bus'. A diode with CJO = 100 pF from ground to bus. A Diode(IS=1e-9, TT=1e-6, RS=0, CJO=0) from y to bus, reverse biased by vr. 1 uF between x and y. 1 kOhm from y to a source at bus-vr. 1 kOhm from x to a source that steps 0 -> -1 V at 1 us.

Restart, tree6: y 8 -> 7.5 V, x 0 -> -0.5 V, V.i kept at 7.3e-13 A. This is right.
Restart, tree8: y stays 8 V, x stays 0 V, V.i = 7.53e33 A (dq_y/dv_bus = 4.5e-48 F).
At vr = 2, 1 and 5 V tree8's run ends normally ('ran', Tellegen 0 to 2e-16). At vr = 0.7 V tree6 runs right, while tree8 is refused as circuit.stall with 8e11 A.

An independent backward Euler step in 50 digits (neg3.py, the same circuit with the bias source to ground) gives y 7.5, x -0.5 at vr = 2 V. Tree8 is wrong at vr = 0.5, 0.7, 1, 2 and 5 V there; tree6 has the right node voltages in all five.

The published tree gives the same wrong state as tree8, so this is a loss against tree6 and not against the site. It needs RS = 0, CJO = 0 (both DiodeModel's defaults), TT > 0 and an ideal source. With r_out = 1 mOhm all three trees are right. I found no world with this circuit.

**Proposal:** Clean only the rounding level itself, inside the blocks without full rank. In _split, before U[R] = u:

    u[:, n:][np.abs(u[:, n:]) <= R.size * np.finfo(float).eps] = 0.0

Entries that small cannot be told from rounding. There is no S0/Sr factor, which was what made F-1. Tried as review3/w/e3/circuits_fx3.py: vr = 0.5 to 5 V give tree6's right node voltages again; the 11 selected restart tests pass, F-1's included; on 493 random circuits it is right wherever tree8 is. At vr = 0.3 V (c = 2.4e-19 F) all trees stay wrong. That limit is older and worth a line in the docstring. Add this circuit as a test, and drop or limit the docstring's 'has exactly no part'.

**A second reader (confirmed, error):** Reproduced by running weak3.py on the trees. vr = 2 V: tree6 gives y 8->7.5 V, x 0->-0.5 V, V.i 7.3e-13 A. tree8 gives y 8 V, x 0 V, V.i 7.53e33 A, and the run ends without a refusal. At vr = 5 V tree8 gives 3.9e84 A. At 0.7 V tree8 is refused as circuit.stall while tree6 is right. The published tree equals tree8. By hand: with C2 a short, -1 V over 2 kOhm is 0.5 mA, so x = -0.5 V and y = 7.5 V, which is tree6's answer.

The stated condition is too narrow: NO ideal source is needed. I found the same loss in floating groups with every source behind a resistance (see 'missed', first item): 834 of 834 circuits in one scan are wrong in tree8 and right in tree6.

The proposed line (circuits_fx3.py) cures all 834, and the 14 restart tests I selected pass with it. It is not complete: in two other scans of 1500 circuits, 12 and 39 of the circuits that tree8 gets wrong stay wrong with it.

### S-2 [should-fix] The new V-1 test does not guard the V-1 fix: it passes on tree6 and with the fix's line removed

**Where:** tree8/lfphys/tests/test_circuit_devices.py: test_a_single_switchs_edge_keeps_kirchhoffs_law_of_the_bus_and_the_midpoint (from line 932)

tree8's test file run on tree6: all five parameter sets pass (6 passed, 1 failed; the failure is the F-1 test). A mutant of tree8 without the line `Jq[:, fast] *= ...` (review3/w/e3/mut/m1_nocol.py): 11 of 11 selected tests pass.

The five circuits are ones that the published engine and tree6 already solved: at 48 V, 1 mOhm, 20 Ohm all of tree, tree6 and the mutant give v_m 47.43494 V and 2.3717 A. The fault itself is real in the family. In my scan of 137 circuits (review3/w/e3/scan1.py) tree6 and the published tree are wrong at 12 of 52 turn-offs, the mutant at 6 turn-offs and 1 turn-on, tree8 at none.

**Proposal:** Replace two of the turn-off sets by ones that fail before the fix, for example:
('ipa60r280cfd7', 204.0, 0.01, 288.0, False, 12.0, 0.0): tree6 -141.1 A, mutant -390.9 A, right 0.70773 A.
('ipp60r180p7', 26.2, 0.019, 63.5, True, 12.0, 0.0): tree6 -35.9 A, mutant -41.1 A, right 1.7042 A.
I ran the test with both sets: they fail on tree6 and pass on tree8 (test_cases2.py).

**A second reader (confirmed, should-fix):** I ran tree8's test file on tree6: 13 passed, 1 failed, and the failure is the F-1 test. All five Kirchhoff sets pass there. With the mutant without the line `Jq[:, fast] *= ...`: 14 of 14 selected tests pass.

v1num2.py shows the published tree, tree6 and the mutant right on all five sets. Both proposed sets do discriminate. ('ipa60r280cfd7', 204, 0.01, 288, False, 12, 0): published and tree6 -141.1 A, mutant -390.9 A, tree8 and the 50-digit reference 0.70773 A. ('ipp60r180p7', 26.2, 0.019, 63.5, True, 12, 0): -35.9 A, -41.1 A, and 1.7042 A right.

A simpler guard also works: an AC-coupled node with a clamp diode (see 'missed', second item).

### S-3 [should-fix] '[error in earlier] ... 3454 A' is a number of an intermediate version; the published engine was right on that circuit

**Where:** tree8/lfphys/lfphys/theories/approx/circuits.py:1005-1008 (comment in _reinit); tree8/lfphys/tests/test_circuit_devices.py: docstring of the V-1 test ('3454 A and 51 V on the 48 V bus (62 of 89 random circuits wrong)')

I ran the 48 V, 1 mOhm, 20 Ohm, 12 -> -5 V circuit with each version's _reinit (review3/w/e3/v1num2.py):
- published tree: 2.3717 A, bus 47.9976 V, right
- tree6: the same, right
- tree3: -3453.7 A, bus 51.4537 V

So 3454 A and 51 V belong to tree3, which was never published. '62 of 89' belongs to the published engine: the first review's record says 'Turn-off: old 27 of 89 right, tree3 21 of 89' (tree3 would be 68 of 89). The docstring joins the two as one fault of one version. The published engine does have the fault, with other numbers: 360 V, 0.25 mOhm, 154 Ohm with the coil, P7, 12 -> 0 V gives -5981 A instead of 20.2 A.

**Proposal:** Use a number of the published engine in both places, for example: '-5981 A instead of 20.2 A at a P7's turn-off on 360 V behind 0.25 mOhm; 62 of 89 random turn-offs wrong'. Or say that 3454 A came from the first version of this fix.

**A second reader (confirmed, should-fix):** I ran each version's _reinit on the 48 V, 1 mOhm, 20 Ohm, 12 -> -5 V circuit. Published tree and tree6: 2.3717 A, bus 47.9976 V, right. Only tree3 gives -3453.7 A and 51.4537 V. The record of the first review says the same: review_draft.md:285 'tree3: VB.i -3453.7 A, bus 51.45 V', and review_draft.md:290 'Turn-off: old 27 of 89 right, tree3 21 of 89'. So '62 of 89 wrong' is the published engine and 3454 A is tree3.

The replacement number is right: 360 V, 0.25 mOhm, 154 Ohm with the coil, P7, 12 -> 0 V gives -5981.5 A in the published tree and 20.166 A in tree8 and in the reference.

### S-4 [nit] No test fails when _split takes all charged rows as one block

**Where:** tree8/lfphys/tests/test_circuit_devices.py (restart tests); circuits.py:_split

Mutant m2_whole.py treats every row and column with an entry as a single block. All 11 selected restart tests pass. The block-by-block split does matter: on 600 random circuits (seed 2) the mutant refuses 2 that tree8 solves right.

A small case (review3/w/e3/blk.py) is the test file's half bridge on an ideal 400 V bus plus a floating pair beside it: 1 kOhm from bus to x, 1 uF from x to y, 1 kOhm from y to ground. Tree8 keeps 38.48 A and the gate jumps by -5.238 V, which is right. The mutant refuses with circuit.singular_restart.

**Proposal:** Add that pair through the existing `extra` argument of _half_bridge, as a third case of test_an_ideal_source_keeps_its_current_at_a_gates_edge.

**A second reader (confirmed, nit):** With the mutant m2_whole.py (all charged rows and columns as one block) 14 of 14 selected restart tests pass. blk.py reproduces the discriminating circuit: the ideal 400 V half bridge with a floating pair beside it gives 38.48 A and a gate jump of -5.238 V in tree8, and circuit.singular_restart in the mutant, at both edges.

### S-5 [nit] An ideal bus with a very small capacitance from the floating group to ground is refused although nothing jumps

**Where:** tree8/lfphys/lfphys/theories/approx/circuits.py: _reinit (the _at_roundoff exit) and _undetermined_source_current (the 1e-9 consistency test)

Ideal 400 V bus, one P7 to 40 Ohm, driver -5 -> 12 V, stray capacitance c from the source node to ground (review3/w/e3/stray.py):
- c = 0 and c >= 3e-16 F: right
- c = 1e-19 to 1e-17 F: circuit.singular_restart naming VB.i
- c = 1e-16 F: circuit.no_convergence
Tree6 also refuses 1e-19 to 3e-16 F, so this is mostly older.

One random circuit (seed 2, no. 476) was right in tree6 and is now refused with circuit.no_convergence. The group's total charge is held through 2.6e-16 F against 1e-8 F, so rounding moves the voltage by about 1e-7 V per iteration. Both tests measure rounding by |J||x| after the projection, where the large charges have already cancelled. The refusal text and the docstring ('A jump of such a source has no consistent state') suggest a jump that is not there.

**Proposal:** Measure the rounding by the terms before the projection, |P1|(|dq/dx||x|) and |P2|(|df/dx||x|), times a few epsilon. I tried this: it cures one refused random circuit (seed 5, no. 285) but not no. 476 or the stray-capacitance row. If it is not worth the work, state the limit in the docstring: a group held to ground by less than about 1e-7 of its own capacitance.

**A second reader (confirmed, nit):** stray.py reproduced in tree8: c = 1e-19, 1e-18 and 1e-17 F are refused as circuit.singular_restart, c = 1e-16 F as circuit.no_convergence, and c = 0 and c >= 3e-16 F are right (v_m 2.6653e-5 V against 2.6667e-5 V at 3e-16 F). tree6 refuses 1e-19 to 3e-16 F and the published tree every c > 0 tried, so this is an older limit that the change narrows, not a regression. With r_out = 1 mOhm every tree is right at every c. I did not rerun the two random circuits (no. 476 and no. 285).

### S-6 [nit] A docstring still says 'the private build'

**Where:** tree8/visualizations/u45_power_electronics/tests/test_u45_screens.py:297 (_atlas)

'The built atlas: ... from the private build ``U45_RECORDINGS``'. The module docstring, the skip reason and both READMEs were changed because CI's build job now sets this variable to rec/.

**Proposal:** '... from the build ``U45_RECORDINGS``'.

**A second reader (confirmed, nit):** tree8/visualizations/u45_power_electronics/tests/test_u45_screens.py:297 reads 'from the private build ``U45_RECORDINGS``'. The same change removed 'private' from this file's module docstring and skip reason and from both READMEs (world.diff lines 28-29, 60-61, 72-75, 99-100), because .github/workflows/pages.yml:343 now sets the variable in CI's build job. A grep finds no other place.

**Checked and found right:**

- _split on 4000 random matrices (empty rows and columns, rank-1 blocks, non-square blocks, one-way blocks): U orthogonal to 2e-15, A = U1 S Vt to 4e-15, U2^T A = 0 to 3e-15, rank equal to the whole-matrix SVD with the same tolerance in every case.
- The rest of _reinit with the new order: nothing reads S[0] or S[r-1] any more, r = S.size, Vt has exactly r rows and is used only as Vt[:r], U[:, :r] is the range. The cached split and the lstsq branch are consistent. By reading.
- One-way dq/dx, all element classes with charges or fluxes read. MOSFET, diode, nonlinear capacitor and coupled inductors are symmetric (Coupled demands a positive definite matrix). The cell, filament, resistance wire, motor, fuse and line states are diagonal. The falling magnet's flux row is one-way but of full rank.
- Transformers with leakage in only some windings (u45's module is built so) do give a one-way block without full rank. In 60 random three-winding cases winding 1's rounding part was exactly 0, results were unchanged, and the series-inductor case is still refused by name in all three trees. The harmful case is not a one-way element but a vanishing link (first finding).
- The fast rule: I found no case where it loses a real charge. The row's own diagonal keeps the capacitance, and the held charge is evaluated in full. The one random case where tree8 differs from tree6 for the worse in voltage (seed 1, no. 108) is a 7 fF capacitor beside 1 mF of diffusion charge, below the older 1e-11 tolerance; tree8 gives the state after about 1 ps.
- Restarts against an independent backward Euler step in 50 digits on 1889 random circuits (small capacitors, 1N4007 and ideal-junction diodes, both MOSFETs, inductors, coupled inductors, ideal and resistive sources). Tree8 is right wherever tree6 or the published tree is, except nos. 108 and 476 named here. It is also right in roughly a hundred cases where tree6 is wrong or refuses. 13 other cases are wrong or refused in all trees alike.
- Worlds: every restart compared with tree6's and the published _reinit from the same left limit. s24's bench tests and part of test_tline.py: 649 restarts, no difference. s46: 7 restarts, no difference. u45's psfb: 2 restarts, within 1e-6 V. These runs were cut by my time limit. My runs for s31 and s32 did not finish, so those two are NOT checked.
- New tests on tree6: the F-1 test fails (4.99998 V instead of 3.33332 V), as it should. The factored-solver test passes on tree6, as expected since its fix is older. All selected tests pass on tree8.
- Docstring numbers: 5.0 V and 10/(3+1e-5) V in the F-1 test confirmed. 30 kV bridge recomputed: -4.7 % and -12.5 % against 1e-6, so '5 %' holds and '13 %' is 12.5 % rounded up. -1.3e8 A, 2.6 V, -0.69 A and 0.7 uA agree with the second review's record of tree3; I did not run them again.
- The strict 1e-9 test on the null vectors: putting 0.3 back changes no selected test. In the random circuits I looked at the non-current components were at most 7e-15, so 1e-9 did not reject a right case there.
- READMEs, recomputed from o11, o9 and oldpts: THD within 0.92 % at all eight points; 3rd harmonic within 2.3 %, 5th within 2.7 % ('within 3 %' holds); slopes -9.75 and -10.01 V/us; old slopes -9.07 and -9.37; old THD 0.0128, 0.0941, 0.330, 1.030 % (bipolar) and 0.0198, 0.992, 0.987, 1.435 % (unipolar). The Russian sentences say the same as the English ones. The escaped bars in |H| repair the table row.
- slope_rel 0.06 is met by the o11 points: 4.4 % and 1.9 % off -10.2 V/us.
- pages.yml: the test reads Path(U45_RECORDINGS)/u45_power_electronics/index.json, which matches /rec with rec/<world>/. The variable's name is right, 4 GB is the same as for the other worlds, and every needs_build test's name contains 'built'. I did not run these tests on a real rec/.
- Not checked: the viz.py comment '1.0 at five of the eight points', the reference script's '2e-4 of itself' (taken from the first review's record), and the Lab 2 rows and WAYS, as asked.

**The second reader's own finds:**

- ERROR, a loss against tree6 (the published tree has it too). circuits.py:_split, lines 232-262, with P = U.T / rs in _reinit. This is the same root as finding 0, but NO ideal source is needed, so finding 0's condition is too narrow. In a block without full rank, the free combination's weight for a row with a tiny but held (not 'fast') capacitance c_z is known only to about eps*C/c_z, where C is the block's large capacitance. Divided by the row's scale, that rounding multiplies the row's current in Kirchhoff's law of the floating group. tree6's cleaning of U2 suppressed it; tree8 dropped the cleaning.

Circuit (review3/w/v3/dio5.py), elements added in this order: bias vb behind ro and 1 kOhm to y; CC between x and y; a step source behind ro and 1 kOhm to x; Diode(IS=1e-9, TT=1e-6, RS=0, CJO=0) from z to y; Rz from z to ground.

Scan of 1500 random circuits (vb 0.5-0.95 V, CC 1e-5-1e-2 F, Rz 1e4-1e7 Ohm, ro 0.1-100 Ohm, step 1 or 5 V) against exact backward Euler steps in 90 digits, h = 1e-6 to 1e7 hmin. Of the 834 circuits whose z row is held, tree8 is wrong in 834, tree6 right in 834, finding 0's proposed line right in 834.

Example: vb 0.5025 V, CC 3.906 mF, Rz 3.354 MOhm, ro 73.9 Ohm, step 5 V, c_z 1e-22 F. x+ is 94.31 V in tree8; tree6 and the reference give 2.5 V.

With round values (blow3.py): vb 0.6 V, 10 uF, 100 kOhm, ro 50 Ohm, step 5 V gives x+ = -0.837 V in tree8 and 2.5 V in tree6.

The order of the elements decides. With x added before y (dio4.py) all 834 held circuits are right in tree8, so one and the same circuit gives two answers.

Linear check (t138.py: capacitors only, one idle nonlinear element, every source behind 1 Ohm): 0.577 mF with 1e-21 F to a 31.2 kOhm node gives n2+ = -21.13 V in tree8; the exact range is 3.65 to 3.82 V, tree6 and the proposed line give 3.841 V.

What a user sees: in the 16 full runs of blow3.py, 11 are refused in tree8, 16 in tree6, and 11 also with the proposed line, so the later steps have an older weakness there as well.

Proposal: take finding 0's line, and add this circuit as a test in both element orders. The line is not complete: in dio2.py and dio3.py (Rz from 100 Ohm) 12 and 39 of 1500 circuits stay wrong with it. A tested relative criterion for c_z against the block's largest capacitance, or null vectors computed by elimination from the smallest capacitance up, would be the thorough fix (I did not try either).
- SHOULD-FIX, a statement that is too narrow. circuits.py:1005-1008 and the V-1 test's docstring describe V-1 as a fault at a MOSFET's turn-off. The same fault hits a plain AC-coupled node with a reverse-biased diode (CJO = 0), without any MOSFET, at any step of the source.

Evidence (review3/w/v3/dio.py, dio2.py): vb 1 V, 10 uF, 100 kOhm, step 1 V. x+ stays 0 V in the published tree and in tree6, and is 0.5 V in tree8 and in the exact reference. In dio2.py, of the 791 circuits whose z row is quasi-static, the published tree and tree6 are wrong in 763 and refuse 28; tree8 is right in all 791. Full runs (blow2.py, 36 circuits): the published tree and tree6 finish none right, tree8 finishes 18 right.

So the fix is right and wider than its text says. This circuit is a better guard for the line `Jq[:, fast] *= ...` than the present five sets: it fails on tree6. I did not run it on the mutant.
- NIT, the same kind as finding 2. circuits.py:_split's docstring (lines 232-242), under '[error in earlier]', gives '10^8 A at a gate's edge, the gate 2.6 V off'. Those are tree3's numbers, a version that was never published. I ran each version on that half bridge (400 V ideal bus, 12 -> -5 V, review3/w/v3/half3.py): tree3 -1.274e8 A with a gate jump of -2.631 V; published tree -5.26e28 A with a gate jump of 1.1e21 V; tree6 and tree8 38.48 A and -5.238 V. The test's docstring says correctly 'the first version of the fix'; the engine's docstring should say so too, or give the published engine's number.

## Fourth round: the elimination and the supernodes (mathematics)

### M-1 [error] Newton at a restart accepts an unsolved state when an ideal source steps: the residual test no longer contains the sources' equations

**Where:** tree11 lfphys/lfphys/theories/approx/circuits.py:1132-1138 (test), 1096-1124 (source rows taken out)

With sn not None, R = [P1(q-q0), P2 f] holds no source equation, and f does not depend on the waveform. At iteration 0 the left-limit state gives R ~ 0, so the rounding branch accepts x_old + dx although dx contains the whole source step. The result is one linearised Newton step, unsolved. In tree8 the row v - V was in R.

Run review4/w/math/a2.py, case A: ideal 10 V across a 1N4007 (makes sn active) with 100 ohm; ideal step 0.45 -> 0.8 V through 10 ohm into a junction with TT = CJO = RS = 0. State right after the restart:
- tree and tree8: m = 0.44934 V, VG.i = 0.035066 A
- tree11: m = 0.51758 V, VG.i = 0.028242 A, no refusal
- with r_out = 1e-6 on the step source, all three give 0.44934 V

Run a1.py: step -5 -> +5 V through 1 kohm into a junction with IS=1e-9, N=1.5, TT=1e-8, CJO=0. tree11 accepts 5 V on the junction, the run ends normally and the ledger reports 1.114e20 J dissipated in D2. tree8 refuses (circuit.no_convergence).

This is a regression against tree8, and in case A against the published tree. It needs a nonlinear element at a node without held charge. The u45 circuits I grepped give their drivers and bus an r_out or no such node, so I did not see it there.

**Proposal:** Let the rounding branch count only when the sources' equations already held at x_old, e.g. `(sn is None or np.all(np.abs(sn.shift(x_old)) <= self._tol(x)))`; or apply x += sn.shift(x) before the loop. With this one condition (c_mut.py) case A gives 0.44934 V / 0.035066 A. Add it as a test: ideal step through a resistor into a charge-free junction, compared with r_out = 1e-6.

**A second reader (confirmed, error):** Reproduced a2.py case A: tree11 m = 0.51758 V, VG.i = 0.028242 A; tree and tree8 0.44934 V, 0.035066 A. Checked by hand: at 0.51758 V the junction (IS = 1e-9, N = 1) takes about 0.49 A while the resistor gives 0.028 A, so Kirchhoff's law is broken; at 0.44934 V both are 0.0351 A.

I also reproduced it in my own circuit, a variant of the change's own S-1 test (ideal bus with a 100 pF junction, 1 uF coupling, diode without CJO, ideal driver through 1 kohm) with a step that turns the diode on (review4/w/ref2/g1.py). TT = 0, step 2 V: tree11 puts 0.7 V on the diode and gives V.i = -567 A; the exact backward Euler and tree11 with r_out = 1e-6 give 0.34824 V and -1.35 mA. Step 5 V: tree11 returns 2.2 V and V.i = -3.4e26 A, no refusal; tree8 and tree11 with r_out = 1e-6 refuse with circuit.no_convergence.

It is a regression against tree8 in the cases that tree8 solved or refused. The proposed condition on sn.shift(x_old) is right.

### M-2 [error] A supernode's own capacitance is left as rounding instead of zero: Kirchhoff's law of a floating group joined by ideal sources is lost

**Where:** tree11 circuits.py:1090 (_Split(sn.S.T @ Jq @ sn.S)), 1237 (_scaled_pinv of the same matrix); docstring 1179-1181 «their Kirchhoff's laws are added, in ±1, exactly»

When every capacitance of a joined group lies inside the group, SᵀJqS must be 0, but the float sum leaves about 1e-16 C. _Split then compares this remainder with itself (own = its own diagonal), so tol never catches it. The remainder is kept as a held charge and the group's Kirchhoff law is dropped.

Run review4/w/math/a10.py: two ideal 15 V sources in series p-m-n, junctions (CJO random 1e-12..1e-9 F, RS=0) across p-m, m-n and p-n, 1 Mohm to ground, a 10 V step through 1 kohm to m. Exact m = 10.005 V after the step.
- tree11, 200 random CJO triples: 44 right, 120 WRONG, 36 refused (circuit.singular_restart)
- typical wrong state: m = 0.015 V, V1.i = 0.007813 A, V2.i = -0.002163 A
- the full runs I followed (a9.py) then ended in circuit.stall
- tree8 on the same 200: 190 refused, 3 wrong, 7 right

My independent random test (a8.py, 80-digit backward Euler) hit it once in 3033 circuits: 12.4 V off, Kirchhoff residual 16.7 A. One source with three junctions in parallel: 100 of 100 right. Three MOSFETs across the same two sources: 23 of 23 right.

**Proposal:** Judge the entries of SᵀJqS against the sums they come from: set to 0 those with |A| <= 8 N eps (|S|ᵀ|Jq||S|), in _reinit and in _source_currents (or pass that un-cancelled diagonal to _Split as `own`). With this (c_mut2.py) 200 of 200 are right. Add the split-supply circuit as a test.

**A second reader (confirmed, error):** Reproduced with a10.py: of 20 random triples tree11 gives 5 right, 11 WRONG (m = 0.015 V instead of 10.005 V), 4 refused.

Two corrections. (a) The defect is wider than stated: ONE ideal floating source is enough, when a junction sits across it and the group is tied to the rest only by a small capacitance (see 'missed', item 2). The '100 of 100 right' for one source holds only without such a link. (b) The proposed fix is not sufficient. The absolute threshold 8 N eps (|S|^T|Jq||S|) zeroes only the diagonal, while the off-diagonal link stays, or it leaves a diagonal such as 1.0000000045e-17 beside -1e-17. c_mut2.py is still wrong in 32 of 60 of my one-source diode circuits; tree11 is wrong in 23 of the same 60.

What worked: take the diagonal of a joined group from the couplings that LEAVE it plus the nodes' own row sums (zero below 8 N eps of the node's own diagonal), not from the cancelling sum. That gave 59 of 60 right with one no_convergence refusal, and 180 of 180 with a linear link (review4/w/ref2/c_fix.py, f5.py, f6.py).

### M-3 [error] _Split's group weights do suffer a cancellation: two large pairs joined by a small capacitance get weights off by up to 1e-5

**Where:** tree11 circuits.py:302-319 (_eliminate, line 317); docstring 257-260 «1 for each node of a group of capacitors, without a cancellation whatever the ratio of the capacitances»

After the large partner is eliminated, the pivot (C + Cs) - C carries an error of eps C/Cs, and the next multiplier inherits it. Smallest-first ordering does not avoid this when both ends of Cs also carry a large C.

Unit check (a5.py), pairs of 1.2 and 3.2 mF joined by Cs. All weights should be 1:
- Cs/C = 1e-8: 1.0000000082
- Cs/C = 1e-10: 1.000000096
- Cs/C = 1.2e-11: 0.99999775
Against rational elimination on 1500 random graphs (a6.py) the worst error is 1.4e-5.

In a circuit (a7.py): pairs of 1 mF and 0.7 mF joined by 10 pF, 1 Mohm to ground, a 10 mohm switch closing across the 10 pF. b right after the restart:
- exact backward Euler: 47.952 V
- tree11: 57.523 V
- tree8: 59.618 V
With 1 mF, 1.3e-14 F and a 1 ohm switch: exact 47.95 V; tree and tree8 24 V (small charge dropped, ends equalised); tree11 15.29 V and c = -32.6 V. These tree11 runs then stop with circuit.stall, so I have no silent wrong run from this. The stall also occurs with exact weights.

**Proposal:** For blocks with no positive off-diagonal entry (capacitors) eliminate without subtraction: keep the off-diagonal capacitances and the row excess g (row sum by math.fsum, zero below a few eps of the diagonal), pivot d = g + sum(c), c_ij += c_ip c_pj/d, g_i += c_ip g_p/d, weights += (c_ip/d) W_p. Keep the present path for coupled inductors. With this (c_mut.py) the weight error on floating graphs is 3e-16 and the circuit gives 47.9521 V. Otherwise correct the docstring to the accuracy eps/ratio.

**A second reader (weaker, should-fix):** The numbers are real. a5.py gives weights 1.0000000082 at ratio 1e-8, 1.000000096 at 1e-10 and 0.99999775 at 1.2e-11, where 1 is exact. a7.py gives b = 57.523 V against the exact 47.952 V. So the docstring 'without a cancellation whatever the ratio of the capacitances' (lines 259-260) is false and must be corrected or the elimination changed.

It is weaker as an error for these reasons. I scanned 24 such circuits (C 0.1 and 1 mF, link 0.1 and 1 nF, 1 and 10 Mohm to ground, switch 10 mohm to 1 ohm; ref2/g2.py). The restart of tree11 is off by 0.1 mV to 8 V, and tree and tree8 are off by similar or larger amounts (up to 60 V), so in this range it is no regression. Every one of the 24 runs stops with circuit.stall at the switch, also with the exact weights of the mutant, so no run delivers a wrong trajectory. The one range where tree and tree8 ran on is the link of 1.3e-14 F at 1 mF: they gave a wrong 24 V, tree11 gives 15.29 V and stalls.

### M-4 [should-fix] _refuse_impulse lets a real impulse pass when the junction's charge is gone after the jump

**Where:** tree11 circuits.py:1221-1222; docstrings lines 89 and 1217-1218 («is refused naming it»)

The second condition uses Jq at the state AFTER the jump. For a junction with diffusion charge only (CJO = 0), driven far into reverse, that Jq underflows to 0. Then own @ (Jq @ jump) > small is 0 > 0, and nothing is refused, although dq = -TT·I is not zero.

Run a2.py, case E: an ideal source steps 0.6 -> -50 V straight across a diode with IS=1e-9, N=1, TT=1e-6, CJO=RS=0.
- tree8: circuit.singular_restart naming VG.i
- tree11: runs to the end; the ledger loses the stored 6.816e-6 J, relative residual 0.562
- with CJO = 1e-12, tree11 refuses as it should

The module's «Limit» sentence covers only a junction that turns ON; this is a turn-off.

**Proposal:** Use the larger of |own @ Jq(x⁻) @ jump| and |own @ Jq(x⁺) @ jump| (rc["Jq"] holds the first, with fast rows removed), and the same for `small`; or test the source's own voltage jump together with dq. Otherwise extend the «Limit» sentence to the turn-off.

**A second reader (confirmed, should-fix):** Reproduced case E: with CJO = 0 tree11 runs, its ledger loses delta_stored = -6.816e-6 J and has a relative residual of 0.562; tree and tree8 refuse with circuit.singular_restart naming VG.i; with CJO = 1e-12 tree11 refuses too. By hand: TT*IS*exp(0.6/0.025865) is about 1.2e-5 C of stored charge that the ideal source must remove at once, so the impulse is real. The docstring's Limit speaks only of a junction that turns on. It is a regression against tree8's refusal, but the ledger shows it.

### M-5 [should-fix] A current-limited supply without output resistance is given a current above its limit right after a restart

**Where:** tree11 circuits.py:1186-1187 (mode taken at the left limit), 1238 (current written without a check)

The mode is read at x⁻. The source is then treated as ideal, and its current is computed from the node's row without comparing it with i_limit.

Run a2.py, case C: VSource 10 V, r_out=0, i_limit=2 A, a junction of CJO=1e-9 at its node, a switch closing a 1 ohm load.
- tree11 right after the restart: VS.i = 10.09 A, node q̇ = 8e-17 A
- the consistent state: v held at 10 V by the charge, i = 2 A, q̇ = -8.09 A
- tree8: 0.1 A, also not consistent

The following steps recover (end state 1.982 V, 2 A), so the error is in the state, q̇ and power reported at the restart.

**Proposal:** After _source_currents, check e.mode at the new state for each limited source. If it is «cc», repeat the re-initialisation with that source left in, its row then being i = i_limit and its node's charge held.

**A second reader (confirmed, should-fix):** Reproduced case C: VS.i = 10.09 A right after the restart at i_limit = 2 A, qdot_s = 8e-17 A. By the element's own law min(V - v_ab, i_limit - i) = 0 with v_ab held at 10 V by the charge, i = 2 A is the only solution (i <= 2 A), hence C dv/dt = 2 - 10.09 = -8.09 A. The end state (1.982 V, 2 A) is right in all versions, so the error is confined to the restart's state, current, qdot and power. tree refused at the start and tree8 gave 0.1 A, so it is not a regression.

### M-6 [should-fix] The source's slope is a forward difference over 1e-6 of the remaining run: wrong current for a fast sine in a long run

**Where:** tree11 circuits.py:1233-1234

h does not know the waveform's period. The error is about pi·f·h of the amplitude C·2πf·V, and the slope vanishes when h is a whole period.

Run a4.py: ideal sine of 5 V peak on a 20 V offset at a junction, source current at the start against C dv/dt from the analytic derivative:
- f = 100 kHz, t_end = 20 ms, phase 90°: 2.113e-5 A, exact 2.500e-5 A (0.6 % of the amplitude)
- f = 1 MHz, t_end = 20 ms, phase 90°: -3.62e-4 A, exact 2.50e-5 A (6.3 % of the amplitude)
- f = 1 MHz, t_end = 1 s, phase 0°: 2.000e-5 A, exact 6.876e-3 A (100 %)

Piecewise-linear ramps came out right in all smooth cases of the random test but one, which is the supernode finding.

**Proposal:** Give Waveform a slope(t) (right derivative): 0 for DC, PWM and flat parts of a Step, the segment's slope for Step.rise and Table, 2πf·peak·cos(...) for Sine; keep the difference only as the fallback for user waveforms. If the difference stays, state its error in the docstring.

**A second reader (confirmed, should-fix):** Reproduced with a4.py: 1 MHz, t_end = 1 s, phase 0: 2.0001e-5 A against the exact 6.8755e-3 A (the difference step h = 1e-6 s is one whole period); 1 MHz, 20 ms, phase 90 degrees: -3.62e-4 A against 2.5e-5 A; 100 kHz, 20 ms, phase 90 degrees: 2.113e-5 A against 2.500e-5 A. The step depends on the length of the run and not on the waveform. In normal runs (up to about 20 kHz over 0.1 s) the error stays below 1 % of the amplitude. Only the current right after the restart is affected. A slope(t) of the waveform is the right remedy.

### M-7 [nit] A small upward step of a current-limited ideal supply is refused although the circuit has a finite answer

**Where:** tree11 circuits.py:1186-1187

mode() compares V - v_ab with r_scale (i_limit - i) at x⁻, a state that does not solve the source's equation, so the answer depends on the arbitrary r_scale.

Run a2.py, case C2: i_limit = 2 A, r_out = 0, CJO=1e-9 and 100 ohm at the node.
- step 5 -> 8 V: classed «cc», runs correctly (charges at 2 A)
- step 5 -> 5.5 V: classed «cv», refused with «no equation fixes VS.i»
- step 5 -> 5.5 V with r_out = 1e-3: runs, i = 2 A, q̇ = 1.95 A

tree8 refuses the same case, so this is not a regression.

**Proposal:** Treat a limited source whose voltage jumps up at a charged node as «cc» for this re-initialisation (the charge holds v_ab < V, so min(...) = 0 requires i = i_limit).

**A second reader (confirmed, nit):** Reproduced case C2: 5 -> 5.5 V refused with circuit.singular_restart (VS.i) in tree11, also in tree8 and in tree; 5 -> 8 V runs in tree8 and tree11; r_out = 1e-3 runs with i = 2 A, qdot = 1.95 A. Not a regression; the refusal is by name, though it depends on the arbitrary r_scale.

**Checked and found right:**

- _supernodes, signs, pivots, joins (question 2): 3033 random circuits (a8.py; forests of 1-4 ideal DC, ramp and step sources in series and between charged nodes, capacitances 1e-13..1e-5 F, switches, an inductor) against 80-digit backward Euler with exact ramps. All 655 real impulses were refused. Of 2378 smooth cases 2377 were right in voltages, currents and ideal-source currents; the one failure is the supernode-rounding finding. tree8 was wrong, refused or unconverged in 1150 of the smooth ones.
- By reading: T[rest]·B = 0, C·S = 0, the diagonal sign B[node,k] survives later eliminations, and «node without charge first» changes only which row gives the current, not the result. Sources without charge at their node, also taken out, get the right current. Loops of ideal sources are refused earlier by _check_topology.
- _source_currents and Tellegen (question 3): i = ±(f + q̇) is right by derivation. In the random test the per-element q̇ closed Kirchhoff's law to 1e-6 of the current scale in all but 5 smooth cases: one is the supernode finding, the other four had residuals of 1e-9..1e-7 A.
- _Split: the order of the unknowns made no difference in the pair test under two permutations. Coupled inductors with negative mutual inductance are right up to 1-k = 1e-9 (two fluxes kept) and at 1-k = 1e-12 give the ideal-transformer row. A zero-diagonal block, empty rows and an empty matrix give the right shapes. Below ratio 1e-11 two pairs are split into two groups with weights exactly 1.
- Linear branch (question 5): an ideal source through a series capacitor into a resistor gives the right v and i in all three trees; an ideal source straight across a plain capacitor is refused with circuit.loop_of_sources in all three. Consistent with the docstrings, which speak of a device's charge.
- Rounding floor in Newton's test (question 6): 8 eps of |P||J||x| is the real rounding of the terms. The only wrong acceptance I found is the missing source equation (first finding).
- Periodic shooting: a rectifier of 1N4007s on an ideal sine converged in tree, tree8 and tree11 to the same x0 (2 periods, so no shooting iteration was needed). A start with the source node displaced by 1e-12..2e-5 V is accepted identically in all three, because the series resistance makes it no impulse.
- Both proposed fixes for the split and the Newton condition were run as mutants (review4/w/math/c_mut.py, c_mut2.py). In the random test the first mutant gave the same counts as tree11.
- Not checked: blocks that are not symmetric inside a real circuit (they still go through singular values, where the earlier loss of small weights can remain); circuits of 150 or more unknowns with the factored solver; stall restarts with a large tau_min; two corners of one waveform one rounding unit apart; shooting with C_oss straight on an ideal bus; the new tests in tests.diff (not run or reviewed); the «4 of 976 random circuits» statement.

**The second reader's own finds:**

- ERROR, regression against the PUBLISHED code: NaN in ordinary MOSFET circuits.
Where: tree11 circuits.py:239-248 (_scaled_pinv), used at 1150, 1153, 1237.
Cause: the explicit inverse divides by the row's own scale. For a junction far in reverse dq/dx is subnormal (below about 5.6e-309 F), 1/c overflows to inf, and inf*0 = NaN. Check: _scaled_pinv(diag(1e-10, 1e-310)) @ (0.1, 0) = (1e9, nan). tree8 used lstsq(A, k/rs) and did not overflow. The body diode of the project's own MOSFETs (CJO = 0) is in this range at a blocking voltage of 18.75-19.5 V (ipp60r180p7) or 20.0-20.75 V (ipa60r280cfd7), scanned in 0.25 V steps.

(a) Ideal source (review4/w/ref2/n1.py, n2.py): bus VB = 19 V, 10 ohm, one P7 to ground, gate step -5 -> 12 V through 10 ohm, 1N4007 from drain to bus. tree and tree8 run (VB.i at the end 1.8728 A). tree11 writes NaN into VB.i and DG.i at the first restart and stops with circuit.no_convergence at t = 5e-7 s. Same at 18.75, 19.2 and 19.5 V. Of 150 random half bridges with a divider on an ideal 10-60 V bus, tree11 fails in 5, tree8 in 0.

(b) Bus with r_out = 1e-3 (n3.py), so also without the new supernode path: the run ends normally, but i[Q] and p[Q] are NaN at ALL 107 reported points (qdot carries the NaN from step to step) and the ledger's absorbed energy of Q is NaN. The checks hide it: Tellegen = 0.0, excess = 0.0, ledger relative 6.7e-6. tree and tree8: no NaN, Q absorbed 8.9002e-7 J.

Fix, tried in c_pinv.py: set entries below 1e-200 to 0 at the top of _scaled_pinv (or use the Jq with the fast rows removed); then (a), (b) and the 150 half bridges are right. Add a test at 19 V with r_out = 0 and 1e-3 that asserts finite i and p, and let tellegen fail on NaN. The recorded worlds should be scanned for NaN in device currents.
- ERROR, regression against tree8: ONE floating ideal source is enough to lose Kirchhoff's law of its group, and the fix proposed for finding 1 does not cure it.
Where: tree11 circuits.py:1090 and 1237; docstring line 1180 'in +-1, exactly'.
Cause: for a source p-m with a junction Cb across it and a link Cl from p to a node y, the joined diagonal (Cb+Cl) - Cb - Cb + Cb keeps the rounding of Cb. Example, Cb = 5.2 nF (CJO), Cl = 1e-17 F: diagonal 1.0000000044546743e-17 beside -1e-17, so the closing pivot (4e-26 F) passes tol*own and is held as a charge. It fails for Cl below about 1e-6 of Cb, when the rounding is positive.

Circuit: 15 V ideal from p to m, junction across it, 10 V step through 1 kohm to m, 1 kohm from m to ground, Cl from p to y, 1 Mohm from y to ground. Exact m = 4.995 V after the step.
- Linear link, 20 random Cb each (f6.py): tree11 leaves m at 0 V in 13 (Cl = 1e-16), 9 (1e-17), 8 (1e-19), 12 (1e-21), 13 (1e-23) of 20; right in 20 of 20 for Cl >= 1e-15.
- With a blocking diode without CJO as the link (the S-1 case, on a floating supply; f5.py): 23 of 60 wrong, m = 0 instead of 4.9975 V.
- Full runs (f7.py), Cb = 5.2 nF, Cl = 0.1 fF, Ry = 1 Mohm or 100 Mohm: tree8 runs to the end with m = 4.9975 V, equal to tree11 with r_out = 1e-3; tree11 with r_out = 0 stops with circuit.stall. Same for Cb = 0.3 nF, Cl = 1e-17 F.
- Independent random floating bridges and supplies (r1.py): the same defect in 3 more circuits where tree8 was right.

Fix that worked (c_fix.py): diagonal of a joined group = sum over its nodes of (row sum, 0 below 8 N eps of the node's own diagonal) minus the couplings that leave the group; 59 of 60 diode circuits right (one no_convergence) and 180 of 180 with the linear link, and the runs above go to the end.
- should-fix, NOT a regression (tree and tree8 refuse too): Circuit.periodic() with its default shooting cannot work with an ideal source across device capacitances.
Where: tree11 circuits.py:845 (finite differences move every unknown of the start by 1e-6 of its amplitude) with _refuse_impulse (1221, threshold 1e-9).
The moved bus node looks like a jump of the source, and the run is refused as 'no equation fixes VB.i', although the circuit has no jump. ref2/p4.py: two CFD7s in series on an ideal 48 V bus beside a slow RC on a 1 kHz sine: a start with the bus moved by 1e-6 is refused; periodic() stops with circuit.singular_restart at t = 0.002 s; with r_out = 1e-3 it converges (18 periods, o = 4.9603 V).
Proposal: at a restart from a given start vector, set the source nodes to the sources' values without the impulse test, or leave the source-fixed nodes out of the finite differences; otherwise state the limit in periodic()'s docstring.
- Checked and found right: 284 random circuits with a coil or coupled windings, one MOSFET, 1N4007 clamps, constant and ramping ideal sources and a second ideal source standing on the bus (ref2/r3.py), against my own 60-digit backward Euler at 1e-19 to 1e-13 s: voltages within 2e-3 and currents within 1 % in all 284 (ramping sources' currents not compared). Two more were refused; both had the NaN of item 1 in the start state. Floating half bridges with ideal drivers and links of 1e-15 F or more were right. Two further mismatches in r1.py (a diode without CJO from the group to ground) I take for the documented rule 'the charge is held', since all versions agree there.

Not checked: the recorded worlds, the factored solver above 150 unknowns, the hysteretic core, the counts quoted in the docstring (4 of 976), the pytest files, translations and SPDX lines.

## Fourth round: the elimination and the supernodes (circuits, tests, texts)

### L-1 [error] _reinit accepts ONE linearised step after a jump of an ideal source: the source's equation is not in the residual that ends Newton

**Where:** lfphys/lfphys/theories/approx/circuits.py:1133-1138 (stop test) with 1119-1123 (dx = sn.shift(x) + ...); documented as a «Limit» at lines 93-96

With supernodes, R = [P1(q-q0); P2 f] at x_old contains no equation v_a - v_b = w(t); the jump enters only through sn.shift(x). At the left limit R is rounding, so the second half of the stop test (|R| <= rounding floor) is true in iteration 0 although dx is volts. The diodes are never evaluated at the new state. Trace (my w/worlds/rsd.py): 'it 0 limited False max|R| 7.36e-13 ... dx max 8', then break.
Circuit: ideal 70 V bus with a 100 pF junction to ground; ideal step 0->8 V through 50 Ohm and 1 uF to node y (68.5 V bias through 50 Ohm); clamp diode y->bus with IS 1e-9, TT 0.1 us, CJO 0 (w/worlds/rs.py, rsf.py).
RS = 0.0126 / 0.046 / 0.5 Ohm on tree11: y 68.5 -> 72.5 V (junction 2.5 V forward), I_bus = -7.45e26 A, f + qdot = 7.5e26 A at D.j. The run then goes on without a refusal: y(2 us) = 71.87-71.88 V, I_bus ~ 1.8e6-4.4e6 A, tellegen_excess 0.12-0.59. Right value: 70.479 V, -0.0785 A (same circuit with CJO 1 pF, or with 1 mOhm in the bus). tree and tree8 refuse these circuits (circuit.singular_restart; circuit.stall for RS 0), so a refusal became wrong numbers.
With the stop test corrected (m_fix.py): RS 0.046 gives y = 70.479 V, I_bus = -0.0808 A at the restart and 70.479 V, -0.07847 A at 2 us, tellegen_excess 2e-11. Of the 15 random circuits with a blown-up bus current (next finding) 10 then restart with 0.006-0.31 A and 5 are refused as circuit.no_convergence. The 30 selected restart tests still pass with the correction.

**Proposal:** Let the residual test count only when the ideal sources are already at their voltage: `... or ((sn is None or np.all(np.abs(sn.shift(x_old)) <= self._tol(x_old))) and np.all(|R| <= floor))`. Add the circuit above with RS = 0.046, CJO = 0 as a test (y = 70.479 V, |I_bus| < 0.1 A after the restart). Then rewrite or remove the «Limit» paragraph: the currents are an unsolved Newton step, not «the impulse's».

**A second reader (confirmed, error):** Reproduced with my own scripts (w/vw/f0.py, f1.py). RS 0, engine's own DC start: tree11 y 68.5 -> 72.5 V, I_bus -7.45e26 A, max|f+q'| 7.5e26 A; the run ends at y 71.87 V, I_bus 2.2e7 A, tellegen_excess 0.2. tree and tree8 also give a wrong current at the restart itself (-2.0e28 A) but refuse the run (circuit.stall). RS 0.0126 / 0.046 / 0.5 Ohm (no DC start exists there, so a manual start vector): the same -7.45e26 A on tree11, circuit.singular_restart on tree and tree8. With the proposed stop test: y 70.4794 V, I_bus -0.0808 A at the restart, 70.4786 V, -0.07847 A at 2 us, tellegen_excess 1.8e-11; with RS 0 the fixed engine refuses (circuit.no_convergence). A manual start is not needed: bias 69.5 V, IS 1e-6, RS 0.046 starts from 'dc' and tree11 ends with y 71.903 V and 2.07e10 A in the bus. The 28 restart tests I selected pass with the fix. The defect is much wider than this finding says and breaks circuits the PUBLISHED engine solves correctly: see missed[0].

### L-2 [error] The «Limit» sentence is false in three points: count, size, and that RS removes it

**Where:** lfphys/lfphys/theories/approx/circuits.py:93-96 («10³–10¹⁴ A in 4 of 976 random circuits ... RS or CJO, which every part of circuit_devices has, removes it»)

The same generator and seeds (rndw3.py, 3 x 400 circuits, 976 started) on tree11: |I_bus| > 1e3 A right after the restart in 15 circuits, not 4: seed 1 no. 106, 159, 261, 324, 332, 361, 378; seed 2 no. 81, 272; seed 3 no. 108, 161, 212, 264, 312, 343. The largest is -4.65e19 A (seed 3 no. 212), not 1e14. The log's «CURRENT» label is given only where the script's own reference converged; its «no reference ... t9:ok» lines (13 + 11 + 16 circuits) were not looked at.
RS does not remove it. Diode RS 0.0126 (the P7 body diode's): seed 3 no. 161 still -6.76e18 A. RS 0.046 (the CFD7's): also seed 1 no. 261 (-6.03e16 A) and seed 3 no. 212 (-4.65e19 A). RS 0.5: seven of the 13 circuits of seeds 1 and 3; the others with RS find no DC start, so they show nothing. CJO = 1 pF does remove it in all 13 (0.02-1.8 A).
The MOSFETs' body diodes have RS and CJO = 0 (circuit_devices.py:1066); what protects them is C_oss, not RS.

**Proposal:** After the fix of the stop test, recount with a criterion that needs no reference (|I| and max|f + qdot| after the restart) and state that number, or drop the paragraph. If any limit stays, say «a depletion capacitance (CJO, or a MOSFET's C_oss) removes it; RS does not».

**A second reader (confirmed, error):** Recounted with the project's generator and seeds (w/vw/f2.py): started 315+324+337 = 976; |I_bus| > 1e3 A in 7+2+6 = 15 circuits, with the same numbers as listed; largest -4.65e19 A (seed 3 no. 212). 24 of the 976 have max|f+q'| > 1e-3 A. With the corrected stop test 10 of the 15 restart with 0.006-0.31 A and 5 are refused as circuit.no_convergence. RS does not remove it: 3/161 stays at -6.76e18 A for RS 0.0126, 0.046 and 0.5; 1/261 -6.03e16 A at 0.046; 3/212 -4.65e19 A at 0.5. CJO = 1 pF removes all 15 (0.02-1.8 A). Two small corrections: at RS 0.5 I count six, not seven, circuits of seeds 1 and 3 (1/159, 1/261, 1/324, 1/378, 3/161, 3/212), and the reviewer's own lim.txt also shows six; at RS 0.046 the project's seed 2 no. 272 also stays (-9.77e4 A). The sentence is also wrong in blaming a 'diffusion charge': a diode with TT = 0 fails the same way (missed[0]).

### L-3 [should-fix] The tests do not guard the elimination, its order, the pivot rule, or the second condition of _refuse_impulse

**Where:** lfphys/tests/test_circuit_devices.py:896-1126 against circuits.py:267-321, 1197, 1222

Mutants of tree11's re-initialisation run on the restart tests (28-33 selected per run):
- elimination from the largest entry to the smallest (argmin -> argmax): 33 passed.
- the elimination switched off, every block by SVD (`if False:`): 30 passed.
- pivot rule of _supernodes removed (key constant) and inverted: 30 passed each.
- _refuse_impulse without its `Jq @ jump` condition: 28 passed; without the new rounding floor: 28 passed; without `k[free] -= w @ k` in project: 28 passed.
Caught: _refuse_impulse removed (1 failure), column rule in _reinit removed (2 failures), source slope set to 0 (1 failure).
The unguarded parts matter. In 330 random circuits the reversed order turned 4 right restarts wrong, and the inverted pivot rule refused 3 that tree11 restarts (circuit.singular_restart). For a floating chain 1 mF - 1e-17 F - 1 nF, _Split(Q).P2 has weights within 4.5e-9 of 1; the SVD branch gives weights off by 710.

**Proposal:** Add direct tests of _Split: P2 of floating chains such as (1e-3, 1e-17, 1e-9) and (1e-3, 3e-14, 3e-3) F must be one row of ones to 1e-5 (kills the SVD mutant). Take one of the 4 random circuits for the order and one of the 3 for the pivot rule (w/worlds/rndm.py, seed 1) as fixed cases.

**A second reader (confirmed, should-fix):** Reproduced with my own mutation plugin (w/vw/pm.py) on 28 selected restart tests: argmin -> argmax 28 passed; SVD for every block 28 passed; pivot key constant 28 passed; pivot key inverted 28 passed; _refuse_impulse without the Jq@jump condition 28 passed; without the rounding floor 28 passed; without k[free] -= w @ k 28 passed. _refuse_impulse removed: 1 failure, as stated. One piece of evidence is an artefact: the SVD branch's weights 'off by 710' for 1 mF - 1e-17 F - 1 nF is the arbitrary scale of the row (0.707/1e-3). Normalised, the weights are 0.99516, 0.99516, 1, 1, i.e. 0.5 % off against 4.5e-9 for the elimination. So a direct test of _Split should normalise the row first; it still kills the mutant. I did not repeat the counts '4 right restarts wrong' and '3 refused' in 330 random circuits.

### L-4 [should-fix] «Exact weights», «without a cancellation whatever the ratio of the capacitances» is not true: weights are off by up to 5e-6

**Where:** circuits.py:86-87 («with its exact weights: _Split») and 257-260 (docstring of _Split)

_Split(Q).P2 for the floating chain 1 mF - 3e-14 F - 3 mF gives weights 1 - 3.03e-6, 1 - 3.03e-6, 1, 1. Eliminating the 1 mF node leaves C + c - C on the diagonal, a cancellation of relative size eps C/c, bounded only by tol: eps/1e-11 ~ 2e-5. The largest deviation in 20 000 random floating chains was 4.6e-6. In a circuit (100 V step, 10 mOhm + 10 mOhm, the same chain) Kirchhoff's law of the group is off by 0.0152 A of 5000 A after the restart. Below 1e-11 the weak link is dropped and the group splits in two, so the ratio matters there too.

**Proposal:** Either word it as measured («weights within 2·10⁻⁵ of 1: rounding eps/tol»), or remove the subtraction: keep each node's capacitance to ground (row sum) as its own number, update it as g_k += m g_p, and take the diagonal as g_k + sum of |off-diagonals| (the GTH form), which has no cancellation.

**A second reader (confirmed, should-fix):** _Split(Q).P2 for 1 mF - 3e-14 F - 3 mF: weights 1 - 3.0318e-6 (two), 1, 1, as stated. In my 20 000 random floating chains (2-5 capacitors, 1e-18-1e-2 F) the largest deviation was 1.13e-5, so 'up to 5e-6' is too low; the reviewer's own bound of about 2e-5 holds. 623 chains were split in more than one group by tol. In a circuit (100 V step, 10 mOhm + 10 mOhm, with 20 mOhm to ground from the second node) Kirchhoff's law of the group is off by 0.012 A of 6000 A. The numerical effect is tiny (2e-6 relative), so this concerns the words 'exact weights' and 'without a cancellation whatever the ratio', not wrong results.

### L-5 [should-fix] The text does not say that a capacitance below 1e-11 of its node's total is let go at a restart; the project's own log shows 24 such circuits

**Where:** circuits.py:83-96 («the charges and fluxes kept», «Limit: ...»), tol=1e-11 at line 267

t11/w3_1.txt, w3_2.txt, w3_3.txt: besides the 4 «CURRENT» there are 24 circuits labelled «t9:WRONG» (6 + 7 + 11), and in 9 of them the published engine is «right» (4 + 1 + 4). Nearly all printed cases have c/cy between 4e-15 and 5e-12, e.g. «Cs 4.5e-15 ... y- 229.85 t9 231.29 ... ref 229.85 (30 hmin), 230.4 (0.1 ps)»: the node jumps at once by up to 2.9 V where the small capacitance should hold it for about R·C. I reproduced 6 of these on tree11 (330 circuits of seed 1). A linear example: 100 F in series, 0.9 nF from its far node to ground, 1 kOhm on each side, 1 V step: both nodes jump by 0.5 V at once instead of in 0.45 us; with 1.1 nF they hold. tree and tree8 also jump in this linear example, so it is not new there.

**Proposal:** State it in «Limit»: a capacitance below 10⁻¹¹ of the largest at its node is not held across a restart, its voltage settles at once instead of in R·C, with the count from the log (24 of 976, 9 of them right in the published engine).

**A second reader (weaker, nit):** The numbers are right: the three logs hold 24 circuits 't9:WRONG' (6+7+11), and in 9 of them the published engine is 'right' (4+1+4). But (a) the rule is stated in the code: _Split's docstring says a node left with no more than tol of its own entry closes a floating group; only the module text omits it. (b) In the linear example tree and tree8 are worse, not equal: at 0.9 nF all three jump to 0.5 V, while at 1.1 nF tree and tree8 still jump to 0.5 V and only tree11 holds 0 V, so the change improves this case. (c) In the printed log cases the reference has mostly reached the settled value within about 0.1 ps, so the error is a skipped sub-picosecond settling. A sentence in the module text is worth adding; it is not a defect of the numbers.

### L-6 [should-fix] The clamp-diode test's docstring describes the published engine and the 94 V wrongly

**Where:** lfphys/tests/test_circuit_devices.py:973-975; the same 94 V in circuits.py:263

Docstring: «The published engine left the first case at 0 V and refused or blew up the others; a version of the fix gave 94 V in the last, with the driven node added after the biased one». Measured on the same circuits:
- tree, case 1 (1.0, 1.0): refused, circuit.singular_restart, in both orders.
- tree, case 2 (0.6, 5.0): jump 0.26 mV with the driven node last; 2.491 V (the test passes) with it first.
- tree, case 3 (0.5, 5.0, 4 mF): 0.407 V with the driven node last; 2.4997 V (passes) with it first.
So the first is the refused one, the second is left near 0 V, nothing blows up, and 2 of the 6 parameter sets pass on the published engine. tree8 in the last case gives 19.3 V, not 94 V (case 2: -0.84 V instead of 2.49 V). None of the three trees gives 94 V here.

**Proposal:** «The published engine refused the first case, and with the driven node added after the biased one left the second at 0.3 mV and the third at 0.41 V; a version of the fix gave −0.84 V and 19.3 V there». Replace the 94 V in _Split's docstring by 19.3 V, or name the circuit that gave 94 V.

**A second reader (confirmed, should-fix):** Reproduced on the test's own circuits (w/vw/f5.py). tree: case 1 circuit.singular_restart in both orders; case 2 0.257 mV with the driven node last, 2.491 V with it first; case 3 0.4072 V last, 2.5 V first. So the docstring ('left the first case at 0 V and refused or blew up the others') is wrong for all three. tree8: -0.837 V in case 2 and 19.29 V in case 3 with the driven node last. No tree available to me gives 94 V. It may belong to an intermediate version that I do not have, so I call the 94 V unsupported by these trees rather than disproved.

### L-7 [nit] Stray-capacitance test: «0.2 A at most» is a thousand times the largest current, so the bound guards little

**Where:** lfphys/tests/test_circuit_devices.py:1018-1019 and 1030

Bus current right after the restart on tree11 for the test's five values: 6.67e-7 A (0 F), 6.67e-7 (1e-19), 6.65e-7 (1e-17), 6.46e-7 (1e-16), -1.91e-4 A (1 pF). The largest is 0.19 mA; the assertion allows 0.2 A.

**Proposal:** «0.2 mA at most» and `abs(tr.x[i]) < 2e-4`, or compare with the same circuit with 1 uOhm in the bus as the gate-edge test does.

**A second reader (confirmed, nit):** Bus current right after the restart on tree11: 6.667e-7, 6.666e-7, 6.646e-7, 6.464e-7 and -1.914e-4 A for 0, 1e-19, 1e-17, 1e-16 F and 1 pF. The assertion allows 0.2 A, a thousand times the largest value. The other claim of that docstring holds: tree refuses all four nonzero values and tree8 refuses 1e-19 and 1e-17 F.

### L-8 [nit] Gate-edge test: −5·10²⁸ A belongs to one of the two edges only

**Where:** lfphys/tests/test_circuit_devices.py:913-915

«steps 12 → −5 V ... or −5 → 12 V ...: the restart gave −5·10²⁸ A in the bus». On tree: 12 -> −5 V gives −5.26e28 A; −5 -> 12 V gives −0.685 A (instead of −1.8 mA).

**Proposal:** «gave −5·10²⁸ A in the first case and −0.69 A in the second».

**A second reader (confirmed, nit):** On tree: 12 -> -5 V gives -5.26e28 A; -5 -> 12 V gives -0.685 A (tree11: -1.798 mA); the third parameter set, with the floating pair, gives -1.48e22 A. So -5e28 A belongs to one of three cases only. Process note: one command I composed contained a stray line that would have emptied the shared rv4.sh. The permission check blocked it before anything ran, and I verified the file is unchanged (701 bytes, dated 12:28). All my files are in review4/w/vw, and my container is gone.

**Checked and found right:**

- Method for the worlds: a pytest plugin (w/worlds/rcmp.py) ran the published, tree8 and tree11 re-initialisation from the same left limit at every restart, on the tree11 mount, comparing x and the elements' qdot.
- Worlds with no difference in x beyond 1e-6 relative and no changed refusal: s24 (123 restarts), s25 (166 restarts together with whatever of s27 ran before the time limit), s32 bench tests (40, cut at 100 s), s46 bench and caption tests (4, cut at 100 s), r14 (139). None of these restarts used a supernode.
- s46 iron ring: at t = 0 the element L1's qdot is 10 (V) in tree11 and 6e-7 in tree and tree8; x is the same. I did not trace which is right; by the charged capacitor across the coil 10 V looks right.
- u45 psfb first restart (CFD7 and P7, load 1 and 0.2): x equal to tree8 and equal to tree except a bus current of 1.0e-5 against 4.3e-6 A. tree11 is the better one: max|f + qdot| 6e-13 against 5e-7 (tree), and the transformer's TX.i1 qdot agrees with the circuit's (0), while tree and tree8 had 0.0229 there.
- u45 device commutation (4 of 12 cases): restarts equal; one stall restart equal to 1e-6. u45 transformer (4 of 16 cases): equal. u45 inverter (0.4 ms of the unipolar bench): only 1 restart in 2242 steps, not thousands: its gate ramps make no breakpoints, so the restart's share there is nil.
- Speed: linear buck with PWM, 600 restarts: 0.234 / 0.255 / 0.247 ms per restart (tree / tree8 / tree11), 13 % of the run; with 30 more RC nodes (N = 34), 200 restarts: 1.26 / 1.31 / 1.31 ms, 10 %; line with a diode, about 3000 restarts: 0.58 / 0.75 / 0.72 ms. No relevant slowdown.
- Stalls: tests named snap, stall, recovery in test_circuit_devices.py and test_tline.py pass on tree11, and at all 7 stall restarts x and qdot agree with tree and tree8.
- New and changed tests on the older engines: 24 of 28 selected fail on the published engine and 10 on tree8; stray 0 F, the small-capacitance test (its docstring claims no failure there) and two clamp cases with the driven node first pass on the published one.
- Numbers confirmed by a run: −5.26e28 A, −1.798 mA, 0.667 uA, 38.48 A, −5.238 V, 27 uV (2.667e-5 V), 7.53e33 A (the 2 V case; the others give 1.4e5, 8e11 and 3.9e84 A).
- No leftovers naming _undetermined_source_current or the old circuits _split in the .py and .md files of tree11. The restart tests I selected pass on tree11 (33 of 33).
- NOT checked: −141 A, −35.9 A and «62 of 89» (I saw only that these tests fail on the published engine); «−5981 A instead of 20.2 A» in _reinit; s26 and s31 in the three-version comparison; full world runs, u45 bipolar and 20 kHz inverter, most commutation and transformer cases; lines with hundreds of unknowns for speed.
- Seen in passing: the project's own logs t11/s26.txt, s32.txt, s46.txt and u45.txt end with «exit 137» (killed before the end), so they do not show those suites passing on tree11; s24, s25, s27, s31, r14, cdev, circ and tl end with exit 0.

**The second reader's own finds:**

- ERROR, regression against the PUBLISHED engine (same cause as finding 0, circuits.py:1136, but in ordinary circuits and without a floating group or diffusion charge). An ideal 10 V bus with a D1N4007 across it and 1 kOhm; beside it an ideal step 0 -> 5 V at 1 us through 1 kOhm to a clamp diode to ground (IS 1e-9, N 1.5, RS 0.05, TT 0, CJO 0). tree11 accepts one linearised step: y = 4.9999 V instead of 0.5977 V. With a 100 pF junction on the bus in place of the D1N4007 the residual max|f+q'| is 2.3e27 A and tree8 is right. The run recovers y at the next step, but the energy ledger keeps the restart's power: diode 'dissipated' 8.14e19 J on tree11 against 5.262e-9 J on tree, tree8 and the corrected engine (run to 3 us). If the step is at the start (t0 = 0) the first RECORDED sample is y = 4.9999 V instead of 0.59769 V (w/vw/h3.py). tellegen_excess does not show it (4e-17 in the 100 pF variant), and |I_bus| is normal, so the project's 'CURRENT' label misses it too. Frequency (w/vw/h5.py, 300 random circuits of this form, D1N4007 on the bus): tree and tree8 0 wrong, 0 refused; tree11 68 with a diode energy off by more than 1 % (up to 1e20 J) and 11 refused; with the corrected stop test 0 and 0. Also seen in random half-bridge circuits: a clamp driven 7.03 -> -0.62 V stays at +0.768 V instead of -0.621 V. Fix: the stop test proposed in finding 0 (the residual counts only once sn.shift(x_old) is within _tol). Add this circuit as a test with y = 0.5977 V and the diode's ledger energy; no present test catches it.
- ERROR, regression against tree and tree8: a supply with a current limit (VSource with i_limit, r_out = 0) restarts above its limit. _supernodes (circuits.py:1186-1187) takes it as an ideal source when its mode is 'cv' at the state BEFORE the event; _source_currents then writes whatever current the node asks for, and i_limit is never checked again. 10 V, i_limit 1 A, 100 Ohm and a reverse D1N4007 across it, 1 Ohm switched on at 1 us: tree11 v 10 V, i = 10.09 A; tree and tree8 9.638 V, 1 A; all three trees with r_out = 1 mOhm: 1 A. A step 5 -> 5.5 V: 12.1 A against 1 A. With the project's own instrument, Multimeter('fluke_87v').ohmmeter on the 600 Ohm range (instruments_electric.py:683, r_out = 0, i_limit 1 mA) across a D1N4007 when 100 Ohm is connected: 73.0 mA on tree11 against 1 mA on tree and tree8, residual 7.2e-2 A (w/vw/g2.py, g4.py). The next step corrects it: end values agree and the largest recorded current is 1 A, so what is wrong is the state right after the restart (tr.x, q', element powers, event functions). Fix: after _source_currents compare each limited source with i_limit; if it is above, redo the re-initialisation with that source as a constant-current one, starting from i = i_limit, before _refuse_impulse. My trial of this gives 9.638 V and 1 A for the D1N4007. Beside a MOSFET's C_oss my trial still ends in circuit.singular_restart, so the constant-current branch needs more care there (tree11 now: 20.18 A at a 1 A limit; tree8: a stale 0.2 A; tree: refused). Add a test. Related, not new: a small step of such a supply across a MOSFET (20 -> 20.5 V, limit 1 A) is refused as an impulse by all three trees, although 1 A charges the node finitely (with r_out = 1 mOhm it runs).
- SHOULD-FIX: the current of an ideal source right after a restart depends on the run's end time. _source_currents (circuits.py:1233) takes the source's slope as a finite difference over h = 1e-6 (t_end - t), and a Sine has no later breakpoint to bound h. The circuit of the project's own test (100 kHz, 10 V sine starting at 0.6 us across 100 pF; right value C w V = 0.6283 mA): t_end 1.1 us 0.62832 mA; 1 s 0.5878 mA (-6.5 %); 2.5 s 0.400 mA; 5 s 7.5e-11 A; 1000 s -3.8e-13 A (w/vw/g3.py). It matters once (t_end - t) f exceeds about 1e5 periods. The project's worlds that I grepped use short windows, and I did not show an effect on a later step. The text says the current follows from 'the sources' own slopes', which is then untrue. Fix: give Waveform a slope(t) (analytic for DC, Sine, Step, PWM, Table), or bound h by the waveform's own time scale (for a Sine about 1e-6/f).
- Checked and found right on tree11 (no defect): ideal 0 V ammeters between charged nodes, two stacked ideal sources, and half bridges of both MOSFETs with an inductor, a snubber or a floating pair: 54 of the 55 random circuits with a reference agree with 1 uOhm sources 1 ps later, and the last differs only slightly beyond the tolerance (tree8 was wrong in 14 and tree in 16 of the same 55). dq/dx of both MOSFETs is exactly symmetric, so they take the elimination and not the SVD branch. Steep ideal ramps (400 V in 1 and 10 ns) across a MOSFET at t0 = 0, 0.02 and 1 s run without a false impulse refusal, while tree refuses them. NOT checked: speed, the whole test files, the worlds' published numbers, Coupled inductors, sources defined by PWM edges across junctions, and stall restarts.

## Fifth round: stalls at the end of a recovery

### T-1 [error] The raised floor drops real charges elsewhere in the circuit: a silent wrong state where tree11 refused or was right

**Where:** tree13 lfphys/lfphys/theories/approx/circuits.py: Transient._stalled (line 1809 ff., `_restart(tau_min=STALL_FLOORS[k] * ...)`), Transient._held (line 1168 ff.), STALL_FLOORS (line ~206)

_held judges each row alone (max|dq_k/dx| < tau_min max|df_k/dx|), for the whole circuit, not only the junction that stalled. Two things pass this test without relaxing: (i) a charge behind a small resistance at a node that is otherwise floating or high-ohmic (its row has 1/r, but the common charge has nowhere to go); (ii) a capacitance at a node with a coil or a source, whose row holds the entry 1 A/A, so C in farads is compared with tau in seconds.

Runs (review5/w/r5a/big.py): the test's diode recovery at t0 plus a separate part: C2 at 100 V behind r at a node held by two 10 MOhm resistors (to 100 V and to ground; true time constant >= 50 us, v(m) should end at 99.79 V, or 99.98 V for 1 nF).
- t0 = 1 s, V 5 V, RS 5 Ohm, 100 pF behind 5 mOhm. tree and tree11: circuit.stall. tree13: at k=1 v(m) jumps 99.93 -> 50 V and the run ends normally at 50 V.
- t0 = 1 s, V 120 V, RS 5 Ohm, 100 pF behind 50 mOhm. tree and tree11: 99.79 V. tree13: 50 V (k=2).
- t0 = 1 s, V 500 V, RS 20 Ohm, 100 pF behind 0.5 Ohm. tree and tree11: 99.79 V. tree13: 50 V (k=3).
- same, 1 nF behind 50 mOhm. tree and tree11: 99.979 V. tree13: 50 V (k=3), 50 nC lost.
- t0 = 1 ms, V 500 V, RS 20 Ohm, 10 pF behind 5 mOhm. tree and tree11: 97.943 V. tree13: 50 V (k=3).
- t0 = 1 s, V 500 V, RS 20 Ohm, separate LC tank 50 pF / 1 mH. tree and tree11: runs, v(m) -49.965 V. tree13: refused circuit.singular_restart, 'no equation fixes m (an index-2 structure ...)', although m has its capacitor.
In the 120 V and 500 V cases tree/tree11 were wrong in the diode itself (ledger relative 0.38-0.57), but right in the unrelated part; tree13 is right in the diode and wrong there.

Nothing warns: tellegen_excess is 1e-13..5e-9, and the ledger's relative residual is only 3.5e-4..9e-2.

Largest loss: any charge with C/max|df/dx| below 1000 floors, that is R*C (or C*1 Ohm at a coil's node) < 1e-10 s at t = 1 s, 1e-13 s at 1 ms, 1e-16 s at 1 us. At 1 s that is up to C*V = 100 pF * 400 V = 40 nC, 8 uJ, with an ordinary damping resistor or a MOSFET's C_oss. At 1 us it is negligible.

The same loss existed before at the unraised floor (tree11: 100 pF behind 0.5 mOhm at 1 s, 99.93 -> 50 V at the first stall); the change widens it 10 to 1000 times. The docstrings do not state this limit.

**Proposal:** Raise the floor only for charges that their own present current really removes within it. For a row that is quasi-static only at the raised floor, compare the charge lost |q_new - q_old| with |k_row| * tau_min (times a small factor); if more is lost, hold the row (its entries from the base floor) and re-initialise again from the saved state. I tried this as a monkeypatch (review5/w/r5a/fix.py): all six cases above then run with the right v(m) (99.79, 99.79, 99.79, 99.979, -49.965, 97.943 V; ledger 1.6e-6..4.6e-5) and the new test's four cases give the same times and currents as tree13. A simpler partial rule: never raise the floor for rows with a linear element's charge (does not protect a floating C_oss or CJO). Add a test with an unrelated charged capacitor beside the recovery at t0 = 1 s, and state the remaining limit in the module docstring. The base-floor loss can be recorded as an older open item.

**A second reader (confirmed, error):** I reproduced it with my own circuit and rerun the reviewer's big.py. My circuit (review5/w/r5b/f0.py) is the recovery plus C2 behind r at a node with 10 MOhm to a source that drops to 0, so the exact end value is an exponential. At t0 = 1 s, 120 V / 5 Ohm / 100 pF behind 50 mOhm: exact 99.795 V, tree and tree11 99.795 V, tree13 0 V (dropped at k=2). 500 V / 20 Ohm with 100 pF behind 0.5 Ohm or 1 nF behind 50 mOhm: the same at k=3. 5 V / 5 Ohm: tree11 refuses, tree13 ends silently at 0 V. The control with 5 Ohm (RC = 5e-10 s) stays right. In big.py the LC tank is refused as singular_restart in tree13 and runs in tree11, and the 1 ms case gives 50 V instead of 97.943 V. My own 1 ms variant passed, because its stall ended at k=2: that case depends on where the last steps fall.

The finding is wider than stated, in two ways. (1) No 10 MOhm node is needed (r5b/two.py): two independent recoveries at t0 = 1 s, D1 at 400 V with RS 10 Ohm, D2 with RS 1 mOhm behind 1 kOhm, error_norm 'states'. D2 stops conducting at 5.347e-7 s in tree13 instead of 6.368e-7 s (tree11, and D2 alone), 16 % early, with the ledger at 7e-7. (2) The floor also scales with the user's hmin (r5b/hm.py): at t0 = 1 ms with hmin = 1e-12, an ordinary 100 pF behind 5 Ohm is lost (24 V, RS 5 Ohm). v(m) is 97.92 V in tree11 and 0 V in tree13, also with the default error_norm 'all', where tree11 was right in the diode too (ledger 3e-5). lfphys/tests/test_instruments_electric.py:577 uses hmin = 1e-12.

The proposed fix (r5a/fix.py) gives the exact v(m) in all six of my f0.py cases, also with STALL_FLOORS extended to 1e6. That extension is needed for the first item under 'missed'. With the default hmin at t of about 1 ms and below the loss stays small.

### T-2 [nit] The new test's docstring gives currents (+12 A, +0.47 A) that its own parameters do not produce

**Where:** tree13 lfphys/tests/test_circuit_devices.py, test_a_recovery_ends_wherever_the_last_step_falls, docstring ('with +12 A and +0.47 A in the blocking diode at its end')

Running the four parametrized cases exactly as the test builds them (review5/w/r5a/newtest.py) on tree and on tree11: case 3 carries +10.51 A, case 4 carries +0.4972 A. The quoted 12.2 A and 0.469 A appear only in the author's find_cases.py, where the run ends at t0 + 2*TT*ln(1 + Vf/Vr) instead of t0 + 2*end, so the last step differs. The rest of the claim holds: on tree cases 1 and 2 refuse with circuit.stall and cases 3 and 4 have a positive current in the blocking diode.

**Proposal:** Write '+10.5 A and +0.50 A (at this run's end time)', or drop the numbers.

**A second reader (confirmed, nit):** Rerun on tree and tree11: with the test's own end time, case 3 carries +10.51 A (v_a = -122.1 V) and case 4 carries +0.4972 A, not +12 A and +0.47 A. The rest of the sentence holds: cases 1 and 2 are refused with circuit.stall, and cases 3 and 4 have a positive current in the blocking diode.

### T-3 [nit] The figures '118 V in reverse, +9.9 A' in _charged have no stated circuit and were not reproduced

**Where:** tree13 lfphys/lfphys/theories/approx/circuits.py, Transient._charged docstring (line ~1336)

The nearest circuit in the change (120 V, R 0.2 Ohm, RS 3 Ohm, N 1.8) gives on tree/tree11 10.5 A (the test's end time), 12.2 A (reltol 1e-4) or 13.1 A (tree, reltol 1e-3), with the diode's terminals at -122.1 V for 10.5 A. A positive current makes the reverse voltage larger than the source's 120 V, so 118 V does not belong to this circuit. I did not find the run that gave 9.9 A.

**Proposal:** Name the circuit and settings, or use the test's case and its reproduced value.

**A second reader (confirmed, nit):** The docstring names no circuit for '118 V in reverse, +9.9 A'. The nearest case in the change gives 10.51 A at -122.1 V in my run. A positive current through R makes the reverse voltage at the terminals larger than the source's 120 V, so 118 V cannot come from that circuit. I did not find the run it came from; it may be a real run of another circuit, so this is a missing source and not a proven false number.

### T-4 [nit] Texts still describe one re-initialisation at the step floor

**Where:** tree13 circuits.py: _reinit docstring ('a stall, _stalled, passes the step floor'), the circuit.stall message in _stalled ('even after the consistent re-initialisation there'); lfphys/lfphys/codes.py line 129

_stalled now passes up to 1000 times the step floor and refuses only after four re-initialisations, but these three texts are unchanged. In addition, a coil that ends a recovery with nowhere to go (diode with TT, no RS, no CJO, error_norm='states') was refused as circuit.stall in tree11 and is refused as circuit.singular_restart in tree13, because the second try now runs the re-initialisation. That refusal is honest, but the code differs.

**Proposal:** 'passes the step floor times STALL_FLOORS[k]'; 'even after consistent re-initialisations there with the quasi-static limit raised to 1000 times the step floor'. Update codes.py and the translations to match.

**A second reader (confirmed, nit):** By reading: the _reinit docstring still says a stall 'passes the step floor', while _stalled passes STALL_FLOORS[k] times it. The circuit.stall message and codes.py line 129 still speak of one re-initialisation. By my own run (r5b/misc.py): a coil in series with a diode with TT and without RS and CJO is refused as circuit.stall in tree and tree11 and as circuit.singular_restart in tree13, with both error norms, not only 'states'.

### T-5 [nit] A Transient pickled before this change cannot continue

**Where:** tree13 circuits.py, Transient._charged (self._cols) and _stalled (self._stall_k)

A transient of a half-wave rectifier with error_norm='states', pickled with tree11 and loaded with tree13, fails at the next advance: AttributeError "'Transient' object has no attribute '_cols'" (review5/w/r5a/pk.py). _restart takes care of exactly this for _jump_events ('a transient pickled before EX4 lacks it'). The worlds' checkpoints are, by the comment in lfviz/runs.py, not used with another code hash, so only a user's own pickles are affected.

**Proposal:** Class-level defaults: _cols = () and _stall_k = 0 (the list is rebuilt, not mutated, so a tuple default works).

**A second reader (confirmed, nit):** Reproduced with my own pickle: written by tree11 at half time with error_norm='states', loaded in tree13, the next advance gives AttributeError "'Transient' object has no attribute '_cols'". Class-level defaults fix it.

**Checked and found right:**

- (6) The new test fails on tree in all four cases, for the stated reasons: cases 1 and 2 circuit.stall, cases 3 and 4 a positive current in the blocking diode. On tree11 cases 1-3 fail the same way, and case 4 also gives nan currents after the snap. On tree13 all four pass; snap time off by 6.7, 7.1, 0.16 and 147 reltol (the test allows 300).
- (5) The claimed cause, on dump_100.pkl with tree13 (tau.py): at the second stall the row QB.bi has 2.22e-18 F, 0.188 V, 4.09 A, relaxation time 4.45 floors (floor 2.29e-20 s). RS from tau/C is 0.046 Ohm, so i*RS is about 7 N*V_t and the rest is gone in about 0.65-0.7 floor. The docstring's 4.5 floors, 0.7 of one, 2e-18 F at 0.19 V and 4.1 A are right. The x10 try ends it.
- (5) Beyond the stall: dump_100.pkl run to 0.3 us at reltol 1e-3 against 1e-5 on tree13. The nine largest relative differences are at most about 1.5e-3 of each unknown's amplitude (s1 0.078 of 153 V, TX.i2 0.020 of 31.1 A); the stall times differ by 2e-12 s. I compared two tolerances of the same engine, not an independent integrator.
- (1) Stalls with another cause: a coil in series with a diode (RS 0 or 0.05 Ohm, CJO 0, TT 1 us; RS, CJO and TT all 0), both error norms, on tree, tree11 and tree13. Where the coil has nowhere to go, all three trees refuse (circuit.stall or circuit.singular_restart); no wrong state was accepted. The TT = 0 diode runs in all three. With CJO 10 pF the runs did not finish in my 6 s limit on any tree and showed no stall up to there.
- (2) Bookkeeping: 77 random recoveries through a coil with an R-C snubber at t0 = 2 us, 1 ms, 1 s (reltol 1e-4). tree13: no refusal (tree11 refused 11 of 106), at most 25 stalls at 12 distinct times, the slowest of the most-stalled runs 9.5 s: no endless loop or creep seen. There is no bound in the code on the number of stalls at slightly later times (as before the change); each distinct time costs at most four re-initialisations.
- (2) 47 of these circuits against tree13 at reltol 1e-7: the snubber voltage agrees within 7.6e-3 (worst case, 25 stalls, t0 = 1 s), all others within 1.2e-3; where tree11 ran it differs from the reference by the same amounts. One reference run at reltol 1e-7 (t0 = 1 s) was refused with circuit.stall after all four tries.
- (3) _charged, step counts: a half-wave rectifier with TT only and TT + CJO, 17 V and 325 V, reltol 1e-4 and 1e-6, error_norm='states': steps, rejections and end voltage are identical in tree11 and tree13. The time per step shows no systematic difference (2-3 ms per step on the loaded machine, noise larger than any effect).
- (3) The mask kept by identity of the state array, by reading: _reinit and _accept always bind a new array, the in-place write in _source_currents happens before it becomes self.x, the kept reference prevents a reused id, event location at worst causes one extra evaluation, and rejected steps keep the start state's mask. The mask records only which entries are non-zero, so a hysteretic core's commit at the same x should not change it. I did not run a hysteretic-core or a grid case for this.
- (4) Kirchhoff's residual of the reported element currents after every re-initialisation in 47 (tree11) and 51 (tree13) tests of test_circuit_devices.py: no nan, the same residuals in both trees. The two non-zero ones (0.025 A and 0.0065 A, in the coupled-node clamp-diode test) are the same in tree11, so older than this change.
- Existing tests on tree13: 51 selected device tests pass (recovery, restart, diode, bridge, rectifier, body), and 13 selected tests of test_circuits, test_tline and test_iron_core pass (stall, states, singular, index, breakpoint, restart, factored, refusals).
- Not checked: the whole test suite, the factored solver with a repeated stall, lines in tline.py beyond the selected tests, periodic/shooting and grid runs, an ideal switch cutting off a coil (I used diodes), dump_89.pkl, the worlds, the translations, and the '-700 N*V_t' figure beyond an estimate (a double's exponential underflows at -745, earlier with the prefactor TT*IS/(N*V_t), which agrees with it).

**The second reader's own finds:**

- [error, regression with DEFAULT settings] Recoveries that tree and tree11 end correctly are now refused with circuit.stall when they happen early in a longer run (t below about t_end/100) and the current drops more than some 300-1000 N*V_t over RS. Where: tree13 circuits.py, STALL_FLOORS (line ~206) and _stalled (line 1809 ff.), together with the both-ends mask of _charged, which also acts for error_norm='all' while _recovering.

Cause: hmin = 1e-15*t_end, so for t < 0.01*t_end the step floor equals hmin (at t close to t_end it is 100 hmin). The steps then end with about one hmin of the charge's life left, while its relaxation time is still i*RS/(N*V_t) times that. 1000 floors are not enough. In tree11 with 'all' the first re-initialisation set _recovering, and the end-only mask let the next micro-step pass the end of the recovery. tree13 rejects that step and runs out of tries.

Evidence 1 (review5/w/r5b/long.py, reltol 1e-4, error_norm 'all', diode with TT and RS, no CJO, end of recovery against scipy's Radau). The new test's own case 3 (RS 3, R 0.2, 120 V, N 1.8) with t0 = 2 us: t_end = 1 ms or 0.1 s, or t0 = 1 ms with t_end = 1 s: tree13 REFUSED circuit.stall in all three. tree11 and tree run, with the end of the recovery within 2e-5 relative and the ledger 1e-6..1.4e-5. The same for RS 5 / 120 V, RS 10 / 400 V, RS 0.5 + R 1 / 325 V, and in part for RS 1 / 48 V and RS 2 + R 30 / 400 V. The only fault of tree11 there is one recorded sample with a positive current at the micro-step.

Evidence 2 (r5b/scan.py, random recoveries at t0 = 1 ms, default error norm, t_end/t = 100 or 1000, i*RS/(N*V_t) from 316 to 10000): tree13 refuses 93 of 120, tree11 8 of 163. With t_end/t = 1.01 tree13 refuses none, and that is the only situation the new test covers (t_end = t0 + 2*end). Below a ratio of 316 the change does help: tree11 refuses 109 of 117, tree13 none of 88.

Evidence 3 (r5b/hm.py): with a user hmin = 1e-14 or 1e-12 at t = 1 ms the 400 V / 10 Ohm case is refused in tree13 and right in tree11.

Fix: STALL_FLOORS continued to 1e4, 1e5, 1e6 makes all 35 runs of long.py with 'all' pass (k = 4 or 5 used, end within 2e-5 relative in the formerly refused ones; r5b/ext.py). Alone it would widen the loss of real charges of finding 0, so it must go together with the check of the charge lost. Both together (r5b/fixext.py = the other reviewer's fix.py + extended floors) pass long.py with 'all' and keep all six charges of f0.py exact. Add a test case with t_end >= 100 t0 and the default error norm.
- [error, regression; silent instead of refused] Change (c) disables the refusal of an impulsive source current. Where: tree13 circuits.py, _reinit: `Jq = self._held(Jq, Jf, tau_min)` at the new state stands before `self._refuse_impulse(sn, x, q - q0, Jq, jump)`. _refuse_impulse tests |own @ (Jq @ jump)| > small with small = 1e-9*|own| @ (|Jq| @ |x|). With the diode's row dropped at the new state both sides are 0, so 'put' is False although the charge q - q0 did jump.

Evidence (review5/w/r5b/imp.py): an ideal source stepping from 0.7 V to -5 V directly across a diode with TT = 1 us, no RS, no CJO (plus 1 kOhm). tree11 refuses with circuit.singular_restart naming V.i, with both error norms, as _refuse_impulse's docstring promises. tree13 runs to the end, the stored charge of about 0.6 uC vanishes without any current, i_D = -1e-12 A right after, and the ledger's relative residual is 0.854. By the row test (TT*IS/nVt*e^(v/nVt) < hmin * 1 A/A) this should hold for any reverse voltage beyond some -0.25 V here. In tree11 the hole existed only where the exponential underflows to exactly 0 (0.7 -> -50 V runs there as well, ledger 0.07). tree refuses all these circuits already at the start (t = 0).

Fix, tried as a monkeypatch (r5b/impfix.py): let _refuse_impulse take the larger of the old state's and the new state's dq/dx (self._rc['Jq'] is the old one) in both tests. Then the -5 V and the -50 V cases are refused again, and test_circuits.py + test_circuit_devices.py -k 'ideal or impuls or restart or supernode or source or body' pass (39 passed). Add this circuit as a test.

## Sixth round: fast charges by a backward Euler step, Newton's acceptance on nodes

### U-1 [should-fix] A supply restarted at its current limit can hang when it arrives at its voltage: hundreds of stall restarts, never refused

**Where:** tree15/lfphys/lfphys/theories/approx/circuits.py:1138 (at_limit in _reinit), 1964-1976 (_stalled: `k = self._stall_k + 1 if self._stall_t == self.t else 0`)

Script w/r6a/supscan.py: an ideal supply with i_limit steps up across a junction (CJO) and a resistor, random parameters, 392 draws, 294 run. With the default error_norm "all", 4 of 163 did not finish in 6 s. w/r6a/slowsup.py repeats those four with 20 s each. Case 1: v0 = 0, v1 = 0.02745 V, i_limit = 0.0582 A, CJO = 0.189 nF, R = 789 Ohm, edge at 1 ms, reltol 1e-6. It takes 5504 steps and 652 stall restarts, the time advances about 3.5e-16 s per stall, and the state sits at V - 1e-10 V in constant current (i = 0.0582 A). Case 2: v1 = 0.01426 V, 653 stalls. Case 4: v1 = 0.0301 V, 724 stalls. Case 3 (0.512 -> 0.913 V, 2.32 A) finishes after 17.5 s with 558 stalls. With t_end = 0.1 ms cases 1 and 3 still do not finish in 12 s. The 'fifth stall is refused' rule never fires: the time moves by a floor between stalls, so `_stall_t == self.t` is false and the count restarts at 0. The published tree refuses all four at once (circuit.singular_restart), so for the user a named refusal has become a run without an end. tree13 has the same chatter wherever it let the supply start in constant current (seen with r_scale 1e-4).

**Proposal:** (1) In a stall's re-initialisation, take a supply in constant current whose V - v_ab is within the voltage tolerance (self._tol / vabstol) as "cv", so that the crossover ends there. (2) Count stalls within a small window (for example 1e4 time floors of the last one) as the same stall, or cap the stall restarts without progress, so that such a run ends in circuit.stall. Add case 1 or 2 as a test.

**A second reader (confirmed, should-fix (high: it also happens with a catalogue MOSFET at the default error norm)):** Reproduced with my own script (review6/w/r6b/f0.py, 20 s limit). Case 1: 5703 steps, 669 stalls, spacing 3.4e-16 to 3.6e-16 s, never refused. Case 2: 6281 steps, 538 stalls, spacing 1.8e-18 s. It is not limited to odd parameters. r6b/supm.py puts an off ipp60r180p7 across an ideal 12 V supply with i_limit 1 A, switched on by Step(1 us), default norm "all". tree15 sticks at the crossover (8.6748e-8 s after the edge, v = 12 V) at reltol 1e-3, 1e-4 and 1e-6 alike: 804 to 1008 steps, 307 to 355 stalls in 9 s. 300 V / 2 A at 1e-4 hangs too (205 stalls). tree13 also hangs. The published tree refuses at the same point (circuit.singular_restart after 54 to 222 steps). With "states" the 12 V case runs in 143 steps in both tree and tree15. A 1N4007 across the same supplies is unaffected (72 runs, no stall), because its RS keeps charge off the supply's node. The count resets because _stall_t == self.t is false once the time has moved by a few hmin. Tested remedy (r6b/fix.py): keeping _recovering on until 1e-12 s after a stall lets the MOSFET case finish in 182 steps with 1 stall, ledger 1.7e-4. Proposal (2), counting stalls in a window, is needed as well.

### U-2 [should-fix] With error_norm="states" the constant-current phase after such a restart can be stepped over unseen; only the ledger shows it

**Where:** tree15/lfphys/lfphys/theories/approx/circuits.py:87-89 (module docstring: "such a supply restarts at its limit"); tests/test_circuit_devices.py:1316 (runs the default norm only)

w/r6a/sup.py, the new test's circuit (1 A, CJO 1 nF, 100 Ohm, edge at 1 us, run 0.9-1.1 us, reltol 1e-6). With "all": 111 steps, 35 points in the 5 ns phase, within 7.5e-5 V of scipy, ledger 1.3e-5. With "states": 11 steps in the whole run and no point between 0 V and 10 V. The first step after the restart lands on 10 V. The ledger is off by 0.011 for 0 -> 10 V, 0.018 for 5 -> 5.5 V and 1.6 for 0 -> 0.5 V, while tellegen_excess is 0. In the random scan 59 of 131 "states" runs had a ledger off by more than 1 % or a wrong waveform, against 4 of 159 finished "all" runs. (These runs last only 4 charging times, so the ledger's share is large.) Cause: at the step's end the source fixes the node, so the filtered estimate of the node's charge is 0, and the supply's current, which jumps, is algebraic and left out of the test. The published engine refused these circuits.

**Proposal:** In the "states" norm keep the current of a supply with i_limit in the error test when its mode differs between the two ends of a step, or reject a step over a mode change that is longer than the time it needed at the limit. At least state the limit in the module docstring and run the new test with both norms.

**A second reader (weaker, nit (state the limit, run the test with both norms)):** The numbers reproduce. r6a/sup.py with "states" on tree15: 11 steps, no point between 0 and 10 V, ledger 0.011 (0 to 10 V), 0.018 (5 to 5.5 V), 1.6 (0 to 0.5 V), tellegen_excess 0. But the ledger does show it, the skipped phase is 5 ns or shorter, and the end state is right. Leaving out algebraic unknowns such as this current is the documented meaning of "states". With a real part the phase is resolved. For ipp60r180p7 at 300 V / 2 A (r6b/supm.py), "states" at reltol 1e-6, 1e-4 and 1e-3 reaches V at 6.195e-8, 6.187e-8 and 6.306e-8 s, and the energy given is 2.0375, 2.0396 and 2.0458 uJ (0.4 % at most), ledger 4.7e-5 to 4.1e-3. The published engine did not refuse every such circuit: it ran the 12 V / 1 A MOSFET case with "states" in the same 143 steps.

### U-3 [should-fix] The new supply test passes without its fix: held_mode and the impulse branch are not covered

**Where:** tree15/lfphys/tests/test_circuit_devices.py:1316-1351 (test_a_supply_with_a_current_limit_charges_a_capacitance_at_its_limit)

tree15's test file run on tree13, which has no held_mode, _impulses or at_limit: this test passes (39 of the 45 selected new tests fail there, this one does not). For the step 0 -> 10 V the supply's own mode at the old state is already "cc" (V - v = 10 > r_scale*(1 A - 0)), so _supernodes skips it in both trees. The new code matters only when V - v <= r_scale*(i_limit - i). In w/r6a/sup.py tree13 refuses 5 -> 5.5 V, 5 -> 5.01 V and 0 -> 0.5 V (circuit.singular_restart), and tree15 runs them within 1.2e-7, 2.3e-12 and 6.6e-7 V of scipy.

**Proposal:** Parametrise the test with 5 -> 5.5 V beside 0 -> 10 V (and a supply with reversed terminals, which also works: checked). It then fails on tree13 and guards the new branch.

**A second reader (confirmed, should-fix (test gap)):** I ran tree15's test file on tree13 with -k current_limit_charges: 1 passed. On the published tree it fails, as it should. r6a/sup.py on tree13 with "all": 0 to 10 V runs, while 5 to 5.5 V, 5 to 5.01 V and 0 to 0.5 V at the default r_scale 1 are refused (circuit.singular_restart). tree15 runs these. So the test does not guard held_mode or the at_limit branch.

### U-4 [should-fix] "(10 µF is no trouble)" is false for an ordinary floating rectifier

**Where:** tree15/lfphys/lfphys/theories/approx/circuits.py:97-99 (module docstring, Breakpoints)

w/r6a/fl2.py on tree15. Floating secondary (coupled 1 mH windings, k = 0.99, 0.1 Ohm), 1N4007, reservoir CF with 100 Ohm, the group tied to ground by 1 pF and 1 GOhm, "states", reltol 1e-4, 0.1 ms. CF = 1 nF: 177 steps. 0.1 uF: 1140 steps, both fine. 1 uF: after 7 s only at 18 % of the run, 2306 steps, 9 stalls, tellegen_excess 0.036. 10 uF: refused with circuit.stall after 284 steps and 21 stalls. Without inductances (a floating 20 V source, the same diode and reservoir, 1 pF to ground and 1 pF to a 300 V source) with "all": 1 nF and 0.1 uF finish in 673 and 807 steps; 1 uF and 10 uF are at 14 % after 6 s and about 1600 steps; with "states" all pass up to 1 mF. The published engine behaves alike (10 uF refused as a stall), so this is a false statement, not a regression.

**Proposal:** Drop the parenthesis or limit it to what was measured, e.g. "in the clamp circuit of the tests 10 µF is no trouble; a floating rectifier with a 1N4007 and 1 pF to ground is slow from 1 µF and refused at 10 µF".

**A second reader (confirmed, should-fix (false parenthesis; not a regression)):** Re-run (r6b/f3b.py, floating secondary, 1N4007, 1 pF and 1 GOhm to ground, "states", reltol 1e-4). CF 0.1 uF runs in 1140 steps. CF 10 uF is refused with circuit.stall after 284 steps and 21 stalls in tree15, and after 1867 steps in the published tree. With my own source values (0.1 Ohm) the 10 uF case is at 17 % of the run after 1466 steps, 4 stalls, tellegen_excess 0.0096. With 100 pF to ground instead of 1 pF, the version without inductances runs at 10 uF in 526 steps, so the trouble is tied to the very small tie to ground.

### U-5 [nit] At a stall a real slow charge is moved by two spans, not one, and the clock does not move with it

**Where:** tree15/lfphys/lfphys/theories/approx/circuits.py:1120-1123 (second _consistent), 1961-1962 (_stalled: "moves a charge that does not relax by what it would move in that time"), 101-102 ("taken over 10 shortest steps at once")

w/r6a/beside.py: a recovery's stall while a side circuit is in mid-transient. At t = 1 us and 1 ms (spans 1.6e-18 and 1e-15 s) an RC of 1 ns is not moved, and an LC of 10 nH and 100 pF moves by 0.15 mV at 1 ms. At t = 1 s (span 1e-12 s): RC 1 ns charging to 100 V goes 75.82001 -> 75.8683 V (exact 75.8191); at 2.418e10 V/s one span is 0.0242 V, so that is two. The LC goes 37.1464 -> 36.9986 V at 7.4e10 V/s, again two spans. The error at the end is 3.2e-4 at reltol 1e-6, against 1.2e-5 for the same circuit at t = 1 us or 1 ms. The energy moved is not booked, but the ledger shows it: 3.2e-4 instead of 2.0e-5 (RC of 1 Ohm and 1 nF), 2.8e-4 instead of 6.3e-6 (LC). The condition for the second step, span*|f| > 1e-12*|q|, holds for any slow charge with a current, so it does not single out a charge on its way out. Longer tries, which would move more, did not occur in 145 random recoveries at t = 2 us, 1 ms and 1 s (always the first try).

**Proposal:** Take the second step only for rows that relax within the span (max|dq/dx| < span*max|df/dx|) and hold the others at the first step's charges; or say in both docstrings that the charges move by up to two such spans and that the energy shows as a ledger residual.

**A second reader (confirmed, nit):** Re-run of r6a/beside.py. At t = 1 s (span 1e-12 s) the RC of 1 Ohm and 1 nF goes 75.82001 to 75.8683 V, that is 0.0483 V = 2 x 0.0242 V. The LC goes 37.14635 to 36.99855 V, that is 2 x 0.074 V. The end error is 3.2e-4 against 1.2e-5 at 1 us and 1 ms, and the ledger 3.2e-4 against 2.0e-5. The code explains it: the second _consistent is taken when any row has span*|f| > 1e-12*|q|, and it then steps every row with a span again. It matters only at large t, and the ledger shows it.

### U-6 [nit] _gone drops a real capacitor's current when it is below 1e-3 of the node's largest current

**Where:** tree15/lfphys/lfphys/theories/approx/circuits.py:1254 (`np.abs(f) > 1e-3 * big[:-1]`)

w/r6a/beside.py, last case at t = 1 s: a current source 100 -> 100.05 A into 0.1 Ohm and 10 nF (relaxation time 1 ns = 1000 spans, a real charge) beside a recovery's stall. Right after the restart the reported element currents at that node do not add up: -0.0268 A is missing, which is C dv/dt of the 10 nF; q̇ is set to 0 there. At t = 1 us and 1 ms the same circuit balances to 3e-15 A, because the charge is held. The run's end is right to 7e-7, so only the restart's own q̇ and reported currents are affected.

**Proposal:** Apply the 1e-3 test only to charges that relax within the span (C < span*G); a slower charge that went through the step is always a charge at the new state and should keep q̇ = -f.

**A second reader (confirmed, nit):** Reproduced: at t = 1 s, 100 to 100.05 A into 0.1 Ohm and 10 nF, the element currents at the node right after the restart sum to -0.0268 A of 100 A. The run's end is right to 7.2e-7. The missing current is 2.7e-4 of the node's largest, below the 1e-3 threshold at circuits.py:1254, so the row is marked gone although it is a real charge. Only the restart's own q-dot and reported currents are affected.

### U-7 [nit] Docstring: 10 V is reached after 5.04 ns, not 4.9 ns

**Where:** tree15/lfphys/tests/test_circuit_devices.py:1319-1320

The integral of C(v)/(1 A - v/100 Ohm) from 0 to 10 V with C = 1 nF (1 + v/0.7)^-0.4 is 5.0419e-9 s (scipy quad in w/r6a/sup.py). The engine's own run reaches 10 V at 5.0419e-9 s after the edge.

**Proposal:** Write 5.04 ns.

**A second reader (confirmed, nit):** scipy quad of C(v)/(1 A - v/100 Ohm) from 0 to 10 V with C = 1 nF (1 + v/0.7)^-0.4 gives 5.0419e-9 s. The engine's stall at the crossover is at 1.00504192e-6 s, that is 5.042 ns after the edge. The docstring says 4.9 ns.

### U-8 [nit] Docstring on the published engine is wrong for the "all" norm

**Where:** tree15/lfphys/tests/test_circuit_devices.py:839 ("The published engine refused the first case, and ran over the end of the others unseen (the ledger off by 0.35)")

w/r6a/nums.py rec on the published tree. With "states" the statement holds: no stall at the first recovery's end, ledger 0.31-0.35. With "all" (second recovery present) cases 2-4 stop at both ends (3.49e-8 or 8.60e-9 s, and 6.364e-7 to 6.365e-7 s) with ledgers of 1.7e-5, 6.6e-7 and 1.0e-6. The two 500 V cases of the parametrisation with "all" pass on the published engine.

**Proposal:** Add "with the error test of the states" to that sentence.

**A second reader (confirmed, nit):** Own script r6b/f7.py on the published tree. The first case is refused (circuit.stall) in all three variants. Cases 2 to 4 with "states" miss the first recovery's end, ledger 0.31 to 0.35. With "all" they stop at both ends (3.493e-8 or 8.602e-9 s, and 6.364e-7 to 6.365e-7 s) with ledgers 1.7e-5, 6.6e-7 and 1.0e-6. The two 500 V "all" cases of the test pass on the published tree (11 failed, 2 passed of the selection). So "unseen (the ledger off by 0.35)" holds only for the error test of the states.

**Checked and found right:**

- New tests (45 selected): all pass on tree15 (16 s). On tree13 39 fail, on the published tree 43 fail. Passing on tree13: the supply test (finding 3), the sine with t_end 2 us, and four of the six impulse cases (all three with CJO 1e-11, and 0.3 V without CJO).
- Docstring numbers confirmed by runs: 16 pF (15.8), bus +2.156 V and -2156 A in 1 mOhm (published and tree13), 0.112 and 0.110 A now, 5.88 against 6.085 mA (tree13 at t_end 10 s), ledger 0.35 (0.349), 5.62e-7 s and 6.365e-7 s, +0.47 A (0.498 with my slightly different end time) and +15.6 A (15.5), 12 of 40 stages (9/32 at 30 kV and 3/8 at 300 kV on tree13, 0 on tree15, in exactly as many steps: 2746 and 820).
- Backward Euler step: charges beside a recovery at t = 1 us, 1 ms and 1 s (RC with 1 ns and 100 ns, LC 10 nH/100 pF, 10 A into 1 nF with 1 kOhm, 100 A beside 10 nF) against exact solutions; nothing visible at 1 us and 1 ms, findings 5 and 6 at 1 s. For an RC of 28 ps and for 10 A into 1 pF no stall fell inside the run, so those two were not tested.
- 145 random recoveries at t0 = 2 us, 1 ms and 1 s: none refused, all end at -IS, always on the first stall try. In 34 the time of the end is off by more than 30 reltol against Radau, at most 320 reltol; the three printed are at reltol 1e-6.
- Kirchhoff's law of the reported element currents right after every restart: half bridges of two IPA60R280CFD7 (body diodes, C_oss) with an inductor, optional snubber and 1N4007 clamps, bus 12-400 V, ideal and real, t0 = 1 us, 1 ms and 1 s. 29 restarts, 7 of them stalls: largest residual 1.6e-13 A. 11 of my 22 random circuits found no DC start and 3 ran into my 12 s limit, so the sample is small.
- Supplies: 0->10, 5->5.5, 5->5.01 and 0->0.5 V for r_scale 1e-3, 1 and 1e3, against scipy with the default norm; reversed terminals; stacked supplies with either one stepping; a supply below its limit when another source steps; load above the limit; current pushed into it; a sine whose slope current passes the limit; steps down refused naming P.i. Two supplies joined by a Capacitor element are refused by the topology check in both trees.
- Newton's conditions, tree13 against tree15: the factored solver (ladders of 154 and 204 unknowns) and small rectifiers take identical steps and iterations; three-stage multipliers at 1 kV-1 MV and floating rectifiers with 10 uF-10 mF: nothing that finished on tree13 is refused on tree15; at 100 kV tree13 ran into nonsense (ledger 1), tree15 refuses instead. Most multiplier runs hit my 6 s limit, so step counts there are only roughly comparable.
- Texts: the Newton tolerance paragraph and the _tol docstring ("none, in as many steps") are supported by the runs; the new u45 Tellegen check compares tellegen_excess with TELLEGEN_WINDOW = 3 % (read, not run).
- Not checked: "93 of 120", the figures "171 random recoveries" and "of 36 such runs 6", vabstol above 1 mV, transmission lines, laboratory supplies of instruments_electric in a run (its ohmmeter also builds an ideal supply with a limit), _Split beyond the new tests, u45's world and its Russian text in a browser, and single-fix mutations of tree15 (only the comparison with whole earlier trees).

**The second reader's own finds:**

- [should-fix, high] An ordinary MOSFET half bridge on an ideal bus hangs without end at the DEFAULT settings (error_norm "all", reltol 1e-6). It is never refused, although the docstrings promise a refusal at the fifth stall (circuits.py:101-108 and _stalled, 1945-1976). No current limit is involved. Same root as finding 0, but a much more common circuit. CIRCUIT (review6/w/r6b/hb.py, kind ideal): VSource 12 V ideal, two ipp60r180p7, PWM gates 12/-5 V through 8 Ohm, 3 Ohm load, start dc, run 0 to 1e-7 s. TREE15: at reltol 1e-6 stuck at t = 1.0013e-8 s (173 stalls in 12 s; with t_end 3e-8 s, 345 stalls in 22 s). At 1e-4 stuck at 5.09099262e-8 s (837 stalls and 2137 steps in 50 s, median stall spacing 1.5e-20 s). At 1e-3 stuck at 5.0218e-8 s. Also stuck: ipa60r280cfd7 at 48 V, 1e-3, and at 400 V with an RL load, 1e-6. The two 400 V RL runs I made at 1e-3 and 1e-4 finish. OTHER TREES: the published tree refuses the 1e-6 case at once (circuit.stall, 0.6 s). tree13 finishes the reltol 1e-4 case (293 steps, 2 stalls, ledger 2.3e-5) that tree15 no longer finishes, but hangs itself at 1e-6 and 1e-3, so which tolerance hangs looks like chance. With "states", or with r_out = 0.05 Ohm at reltol 1e-4, tree15 runs. CAUSE, traced in r6b/tr.py: all 3920 rejections come from the unknown VB.i with _recovering False. At steps of 1e-22 to 1e-19 s the ideal source's current C dv/dt is rounding noise of the charges (it jumps between 5e-5 and 0.08 A), so "all" can never pass. _recovering, which leaves the algebraic unknowns out, is cleared at circuits.py:1703 by the first step longer than 1e-13*t. For t < 0.1 t_end that is already the first step of 10*hmin after the stall. The time then creeps by about 1e-20 s, so `_stall_t == self.t` is false and the stall count restarts at 0. FIX, tested by monkeypatch in r6b/fix.py: hold _recovering until the time is 1e-12 s past the stall (better: until the step is long enough that eps*|q|/h is below the current's tolerance). Then the half bridge finishes at 1e-4 (306 steps, 2 stalls, ledger 2.3e-5) and 1e-3 (149 steps, 1 stall), and at 1e-6 to 3e-8 s (742 steps, 13 stalls, ledger 2.1e-7). 1e-14 s is not enough. Also count stalls within a window of time, so that a run without progress ends in circuit.stall, and add this half bridge with the default norm as a test.
- [for information, no defect found] Random comparison of tree15 with the published tree by seed (r6b/rc.py, cmp.py): 40 circuits of supplies stepped across MOSFETs, 1N4007 with capacitors and switches; 29 rectifiers, doublers and clamps; 8 low-side switches. Time limit 5 to 6 s each on a loaded machine, so many runs were cut off and are not compared. No circuit that finished in both trees differed beyond tolerance, except one square-wave clamp (470 uF, 348 V) where the published tree is the wrong one (ledger 1, tellegen_excess 1; tree15 2.6e-3 and 1.5e-13). No circuit that ran in the published tree was refused in tree15. One clamp (seed 22) finished in the published tree and was cut off by the clock in tree15 at 1492 of about 1518 steps, which is not a slowdown in steps. For one doubler (seed 11) the step count against time is identical in both trees. NOT CHECKED: the kV range of (b), the u45 screen, tline, transformers with cores, the Russian text beyond reading it, and runs beyond two periods.

## Seventh round: error estimates at their rounding, the restart at a stall

### X-1 [error] The rounding rule lets wrong steps pass: high-impedance nodes behind a small resistance come out 6 to 1300 times outside reltol (regression against tree and tree15)

**Where:** tree16/lfphys/lfphys/theories/approx/circuits.py:1479-1503 (Transient._step, Transient._est_rounding)

The bound 8 eps |J^-1| (|J||x1| + |q|) treats the rows' errors as independent. The current through a small resistance enters its two rows with opposite signs and cancels in the voltage of the node group, but the bound counts it as an error of that voltage. The bound grows with h/(R_wire C): 1.8e-4 of the voltage at h/(R_wire C) = 1e11, so by proportion it passes the default reltol 1e-6 from about 5e8.

Single steps, 1 nF discharging from 100 V through 1 GOhm behind 1 mOhm (tau = 1 s), default tolerance 1e-4 V (script w/est/part2.py):
- h/tau = 0.1: |Est| 3.88e-3 V, true error of the step 4.04e-3 V, bound 1.83e-2 V. The error is set to 0 and the step accepted.
- h/tau = 0.03: |Est| 1.38e-4 V, true error 1.74e-4 V, bound 6.0e-3 V. Accepted with error 0.
The estimate is right to 4 % and 40 times the tolerance, and it does fall with h.

Whole runs against the exact exponential, default norm, reltol 1e-6 (w/est/last.py, parts.py, wire.py):
- Capacitor(1 uF, esr=5 mOhm, r_leak=30 GOhm), self-discharge: tree and tree15 err 2.5e-5 of V in 319 steps, ledger 4.4e-5; tree16 err 1.3e-3 (1300 reltol) in 20 steps, ledger 6.5e-3. At reltol 1e-4: 1.6e-4 before, 8.0e-4 now.
- 100 nF, 10 mOhm, 10 GOhm: 8.0e-6 before, 3.4e-4 now.
- 1 nF, 1 mOhm wire, 1 GOhm: 3.7e-6 before, 3.1e-4 now; with 10 GOhm: 1.6e-4 before, 2.9e-3 now.
- 10 V sine through 1 GOhm into 1 nF + 1 mOhm, 60 s: 1.3e-5 before, 7.7e-5 now.
error_norm="states" gives the same on the discharges. tellegen_excess does not show it (3.1e-2 before, 3.6e-2 now; 1.1e-4 both for the sine). Only the ledger rises, and nothing refuses or warns. The project's own MKS4Capacitor with rs=True (0.05 to 0.09 Ohm, 0.3 to 10 GOhm) stays within 6 reltol.

**Proposal:** Keep each element's own cancellation. With W = the rows of J^-1 for the refused unknowns (already computed by the transposed solve), sum over the elements e:
|W[e.idx]^T (Jq_e + dh Jf_e)| |x_e| + |W[e.idx]|^T (|q_e| + dh |f_e|),
with |Jq_e||x_e| in place of |q_e| in the rows that are not nodes (fluxes of coupled windings), times 8 eps.

I ran this as a patch (w/est/tight.py). The discharges and the sine above return exactly to tree15's numbers; coupled windings with 1 - k = 1e-11, refused by tree15 at reltol 1e-6, still run; and all 19 tests of the half bridges, the large capacitance, the floating rectifier, the creeping stalls, the slow charge and the supply across a MOSFET pass. I did not run it on u45 or the whole suite.

Add a test in which a real error must be refused: the 1 uF, 5 mOhm, 30 GOhm discharge against V e^(-t/RC) within about 50 reltol at reltol 1e-6. No new test guards this side of the rule.

**A second reader (confirmed, error):** Reproduced with my own script (review7/w/v0/f0.py: C behind r, discharged through R, exact exponential, default norm, reltol 1e-6). Errors as a fraction of V:
- 1 uF, 5 mOhm, 30 GOhm: tree 5.4e-5, tree15 4.4e-5 (284 steps), tree16 1.4e-3 (20 steps, ledger 6.1e-3 against 1e-4).
- 100 nF, 10 mOhm, 10 GOhm: 1.5e-5 before, 3.2e-4 now.
- 1 nF, 1 mOhm, 1 GOhm: 5.5e-6 before, 3.3e-4 now.
- 1 nF, 1 mOhm, 10 GOhm: 1.5e-4 before, 2.4e-3 now.
error_norm 'states' gives the same 1.4e-3. tellegen_excess is unchanged (7.5e-4), so only the ledger shows it.

Single steps (f1.py), 1 nF, 1 mOhm, 1 GOhm: at h = 0.1 tau |Est| 3.88e-3 V, true error 4.04e-3 V, bound 1.83e-2 V, err returned 0.

The proposed per-element bound returns every one of these runs to tree15's numbers.

Limits of the finding: whole runs are hurt only when R/r is about 1e12 or more. At R/r = 1e8 to 1e11 tree16 is as accurate as tree15 (10 to 12 reltol), so 'from about 5e8' for h/(rC) does not show up as a wrong run until then. The older engines also struggle there (207 rejections in 284 steps, 44 to 152 reltol). At reltol 1e-4 the loss is small (2.1e-4 to 6.4e-4). It is a regression without a refusal, in a narrow class of circuits (insulation resistance beside an ESR).

### X-2 [should-fix] The module docstring's reason for the rule is false as written

**Where:** tree16/lfphys/lfphys/theories/approx/circuits.py:41-46; the same claim at 1490-1491 (_est_rounding)

Text: «An Est_k no larger than its own rounding ... refuses no step: it says nothing of the step, and a shorter one would not make it smaller». The quantity compared is an upper bound on the rounding, not the rounding. In the discharge above, estimates below that bound match the true error of the step (3.88e-3 V against 4.04e-3 V at h = 0.1 tau) and fall with the step (1.38e-4 V at 0.03 tau, 1.86e-5 V at 0.01 tau). The bound itself falls with h too (1.83e-2 to 6.0e-3 V). The sentence holds for the case it was written for, an ideal source's current C dv/dt on a step of 1e-20 s.

**Proposal:** Correct it together with the bound: call it an upper bound of the estimate's rounding, and say that a real error below it is let through. If the present bound is kept, state the limit in the docstring: nodes whose resistance to the rest is some 1e10 times a resistance inside their group (insulation beside an ESR) are integrated only to that bound, visible in the ledger and not in tellegen_excess.

**A second reader (confirmed, should-fix):** My single steps (f1.py) contradict the sentence. For h/tau = 0.3, 0.1, 0.03, 0.01 the bound is 4.2e-2, 1.8e-2, 6.0e-3, 2.1e-3 V, so it falls with h. |Est| is 8.5e-2, 3.9e-3, 1.4e-4, 1.9e-5 V, so it falls too, and it follows the true error (8.4e-2, 4.0e-3, 1.7e-4, 3.4e-5 V). At h/tau = 0.1 and 0.03 the estimate lies below the bound, does say something about the step, and a shorter step does make it smaller. The code compares with an upper bound that ignores cancellation, not with 'its own rounding'.

### X-3 [nit] Test docstring: the missing current is -0.018 A in this test's circuit, not -0.027 A

**Where:** tree16/lfphys/tests/test_circuit_devices.py, test_a_stall_moves_a_slow_charge_by_one_step_and_keeps_its_current

The docstring says «−0.027 A of 100 A was missing: C dv/dt of 10 nF». The test's own circuit and calls, run on tree15 (w/est/nums.py), leave f + k = -0.01838 A at node b, with k = 0. On tree16 k = 0.0184 A and f + k = 0. The other claim of the docstring is right: the slow charge moved by 1.997 of rate*span on tree15 and by 0.999 on tree16.

**Proposal:** Write -0.018 A, or name the circuit that gave -0.027 A.

**A second reader (confirmed, nit):** Ran the test's own circuit and calls (f2.py). On tree15 k at node b is 0 and f + k = -0.018377 A; on tree16 k = 0.018395 A and f + k = 0. The docstring's -0.027 A is not this circuit's number. The other claim holds: the slow charge moves 1.997 of rate*span on tree15 and 0.999 on tree16.

### X-4 [nit] Two of the six cases of the large-capacitance test pass on the older engines, and the docstring does not say so

**Where:** tree16/lfphys/tests/test_circuit_devices.py, test_a_large_capacitance_beside_a_junctions_small_one

With tree16's test file on the older engines, the parameters rs = 0, cjo = 1e-12 pass for both 1e-5 F and 4e-3 F, on tree15 and on tree. The four cases without CJO fail on both. The docstring speaks of the junction's node holding «a pF, or nothing while it blocks» and says that «the published engine refused such runs or ended in nonsense, a version of the fix crept on».

**Proposal:** Say that the cases with CJO = 1 pF are controls that ran before, or replace them with a case that failed (the former docstring named 4 mF beside 1 pF).

**A second reader (confirmed, nit):** tree16's test file on the published tree: 4 failed (all four with cjo = 0), 2 passed (rs = 0, cjo = 1e-12 with 1e-5 F and 4e-3 F). On tree15 I ran the two cjo = 1e-12 cases by name and both pass. I did not get a result for the four cjo = 0 cases on tree15: that run had not ended after about 2 minutes and I stopped it. The docstring does not say that two of the six cases ran before.

**Checked and found right:**

- (1) Rounding rule against exact solutions, both norms, reltol 1e-4 and 1e-6: RC discharges with R/R_wire from 1e9 to 1e18, capacitors with ESR and leakage, a sine-driven high-impedance node, the project's MKS4 capacitor with rs=True. Wrong where reported; no difference from tree15 for R/R_wire = 1e9; MKS4 within 6 reltol. At R/R_wire = 1e18 both trees are equally wrong (tellegen_excess 1.0 shows it).
- (1) Coupled windings, 1 - k = 1e-6 to 1e-11, loads 1 Ohm and 1 kOhm, against the exact solution: tree16 is within 11 reltol wherever it runs, and the rule helps (1 - k = 1e-11 with 1 Ohm at reltol 1e-6 was refused by tree15). With 1 kOhm, 1 - k = 1e-11, and 1e-10 at reltol 1e-6, are refused as circuit.stall by both trees: not new.
- (2) A step zeroed as rounding does make the next one up to five times longer; the harm is the reported finding (20 steps instead of 319). It did not cost more rejections: 118 against 1386 in the 60 s sine run, 5 against 241 in the discharge.
- (2) Cost with the factored solver, RC ladders and LC lines of 154 and 304 unknowns ending in a 1N4007: the rule is called only at rejected steps, 0.01 to 0.03 s in runs of 7 to 14 s, and zeroed nothing there. Most of these runs were stopped by my 14 s limit, so accuracy was not compared.
- (3) _slow and _gone: a recovery's stall with an RC beside it, on its own source or on the recovery's supply node, tau from 1e-13 to 1e-4 s, edge at 1 us, 1 ms and 1 s, both norms (60 runs). Kirchhoff's law after every stall holds to 2.3e-13 A or better, tellegen_excess is at most 1e-8, the ledger at most 1.1e-5. The separate RC follows its exact exponential within 3e-3 V of 100 V. The exception is tau = 1e-13 s at t = 1 s, 3.8 V at its own edge, where tau equals the time floor 1e-13 t: I do not count it as a fault.
- (4) Tests of this part on the older engines, with a time limit of 7 s: the four half bridges, the four large-capacitance cases without CJO, the floating rectifier, the creeping stalls and the slow charge fail on tree15 and on tree. All pass on tree16 with my tighter bound in place of the rule. I did not run them on unmodified tree16.
- (4) Changed numbers in the recovery test's docstring, +10.5 A and +0.50 A: right (10.51 A and 0.4971 A on the published engine at the test's run length).
- (5) Module docstring, «Breakpoints»: the removed limit (4 mF beside a junction's 1 pF gets slow or is refused) is rightly removed as far as the test's circuits show.
- Not checked: that u45's converter periods are bit-identical; the full test suite; tline.py's own line models; circuits with kV and mV nodes together; junctions far forward beside insulation resistances; floating groups near the 1e-11 limit; periodic(); parts (b) and (c), except that the supply-across-a-MOSFET test passes with the tighter bound.
- Scripts are in review7/w/est: wire.py, parts.py, part2.py, last.py, slow.py, cost.py, nums.py, tight.py (the tighter bound), plug.py (time limit for pytest).

**The second reader's own finds:**

- ERROR, regression against tree15, change (d). Charging a capacitor through a 1N4007 beside an off MOSFET is refused with circuit.stall in tree16; tree15 ran every case.

Where: circuits.py, Transient._reinit, the second _consistent call with np.where(self._slow(Jq1, Jf1, span), 1e-6 * span, span).

Circuit (w/v0/s9.py): ideal V (DC with start 'zero', or a Step at 1 ms with start 'dc'), 1N4007 of circuit_devices, C parallel to 1 MOhm, and an off IPP60R180P7 or IPA60R280CFD7 across C with its gate on 30 Ohm. Scanned: V = 12 to 325 V, C = 2.35 nF, 100 nF, 10 uF, t_end 5 and 20 ms, reltol 1e-4. Each run was advanced to 0.1 us after the edge, and each scan stopped at its time budget.
- error_norm 'states': tree16 refused 39 of 84, tree15 0 of 96, the published tree 74 of 120.
- default norm: tree16 refused 26 of 62, tree15 0 of 46.

Whole 5 ms runs, step from 0 V at 1 ms: 48 V with 100 nF and 12 V with 2.35 nF are refused by tree16 at t = 0.001 s after 4 stalls. tree15 runs both with 1 stall, ledger 4.8e-4 and 4.9e-4, v(o) 47.621 V and 11.686 V.

Cause (w/v0/s10.py, s11.py; 48 V, 100 nF, t = 0): the 1N4007's inner node is 'slow' (C/G 1.2e-12 s against a span of 5e-17 s), so the second backward Euler step holds it at rest. The MOSFET body diode's inner node Q.bi (C/G 6e-19 s) then relaxes towards a node that stands still and loses its C dv/dt: k = -6.1e-9 A, where tree15 has -5.0e-7 A. Every following step finds |Est| of about 1e-8 V at Q.bi against an abstol of 1e-9 V, whatever h is. The three longer re-initialisations repeat this, and the fifth stall is refused. With _slow switched off the random circuit that showed the fault passes t = 0 with one stall again; with _est_rounding switched off it is still refused.

Proposed fix (w/v0/half.py): take two backward Euler steps of half the span each, instead of holding the slow charges in a second full one. The slow charge then still moves by one span in all, and the fast charges keep the current of moving nodes. With this patch on tree16: 0 of 79 refused, and 41 of 41 selected tests pass (-k 'stall or creep or recovery or large_capacitance or floating_rect or arrives_once', which includes the slow-charge test). I did not run it on u45 or the whole suite. A test with this circuit is needed.
- ERROR, regression against both tree and tree15, change (b). A current-limited supply charging a capacitor with ESR through a diode is refused with circuit.event_location at its arrival.

Where: circuits.py, Transient._locate, for the event of VSource.events (circuits_elements.py).

Minimal circuit (w/v0/s16.py): VSource Step(1e-5, 0, 5 V), i_limit 1 A, r_out 0; 1N4007 to the output; 200 nF with esr 0.05 parallel to 220 Ohm; 10 kOhm bleeder at the supply; a second 1N4007 from ground to the output, reverse-biased. t_end 2.5e-5 s, start 'zero', error_norm 'states'.
- tree16: refused at reltol 1e-4 and 1e-6, 'the event of P1 could not be located between t = 1.0837227e-05 s and 1.0837227e-05 s (a step inside did not converge)'.
- tree and tree15: both run at both tolerances, ledger 1.6e-4 and 2.2e-5, v(o) 4.32596 and 4.32556 V.
With the second diode fed from a source behind 0.05 Ohm, tree16 is refused at 1e-6 while tree and tree15 run. Without the second diode, or with esr 0 and that second source, tree16 runs.

Two such supplies ORed by diodes (w/v0/s15.py; 5 to 24 V, 1 to 4.6 A, 0.2 and 2 uF, esr 0.05, 0.02 and 0, reltol 1e-4 and 1e-6; each scan stopped at its time budget): tree16 refused 39 of 45 with circuit.event_location, including all of the first 24 at esr 0.05. The published tree ran 18 of 42 and refused 24 as stalls; tree15 ran 3 of 20.

Likely cause: the regula falsi asks for steps that end at the corner between constant current and constant voltage, where Newton does not converge, and _locate turns the second failure into a refusal.

Proposed fix (w/v0/pt/plugcc.py): hold the supply in constant current (e.held_mode = 'cc', restored in a finally) for the steps inside _locate, so that they do not contain the corner; the event is then v_ab reaching V. With this patch all six runs of the minimal circuit pass at both tolerances with the published values (4.32608 and 4.32556 V), and the 15 tests -k 'limited_supply or current_limit' pass. I did not run the whole suite with it.

## Seventh round: supplies with a current limit, stalls that creep on

### Y-1 [error] [error, regression] A user action (events=[(t, fn)]) at the time a limited supply's own voltage steps down is silently lost

**Where:** tree16/lfphys/lfphys/theories/approx/circuits_elements.py:569-576 (VSource.events takes w.value(t), the right limit) with circuits.py:1833 (_crossings) and circuits.py:1956-1962, 1967-1986 (hits -> landed = land_left = False, so the 'elif landed and restart' branch that calls the user's fn is skipped)

A step that lands on the supply's falling edge has x1 at the left limit, but the event function takes V(t) at the right limit. A supply at its current limit (cc) therefore seems to 'arrive' exactly at the step's end. _locate never moves hi, the step still ends at the breakpoint, but landed is False. The fn is not called, no 'action' record appears, and _next_stop then looks only for tk > t. Minimal case (review7/w/sup7/misc.py U): VSource Step(1e-3, 10 -> 1 V), i_limit 0.05, r_out 0, on 100 ohm and an RC; events=[(1e-3, fn)]: fn is called 0 times on tree16 and the run ends without a message. A PWM supply of 10/1 V on the same load with an action at every edge (scen2.py F): 13 of 26, 12 of 23 and 20 of 40 actions fired on tree16; the published tree fired 26 of 26, 23 of 23 and 40 of 40. The waveforms were otherwise the same. Each such edge also costs a needless location (554 step calls against 374 for the same 374 steps).

**Proposal:** Take the supply's voltage at its left limit when the step ends at the waveform's own corner, as _source_err already does (land_left or w.next_break(t) <= t1), both in _crossings and in _reaches. I tried this as a monkeypatch (review7/w/sup7/fix.py): all actions fire in the minimal case and in all PWM cases. As a second guard, keep 'landed' when _locate_all returns h_used unchanged. Add a test with an action at the supply's falling edge.

**A second reader (confirmed, error):** Reproduced with my own script (review7/w/vsup/v0.py, v0b.py). Supply Step(1e-3, 10 -> 1 V), i_limit 0.05, r_out 0, 100 ohm + RC, action at 1e-3: fired 0 times on tree16 with both norms and no 'action' record; fired once on tree15 and on the published tree. Controls on tree16 fire correctly: 10 -> 6 V, limit 1 A (never cc), r_out 1e-3, no limit, or an action at another time. PWM 10/1 V, limit 0.05 A, action at every edge: tree16 fired 13 of 26, 12 of 23, 11 of 22; tree15 fired 26, 23, 22. The final voltages agree and the requested t_points are all still reported at the exact times, so only the actions are lost. Step calls in the minimal case 89 against 80. The reviewer's left-limit patch (fix.py) restores all actions in the minimal cases and the 80 calls. The cause as described agrees with the code: VSource.events takes w.value(t) without left; hits sets landed = False, which skips the 'elif landed and restart' branch.

### Y-2 [should-fix] An arrival inside a step that ends at the supply's own next upward step is still stepped over with error_norm="states"

**Where:** tree16/lfphys/lfphys/theories/approx/circuits_elements.py:569-576 and circuits.py:1504-1510 (_reaches), 1833-1844 (_crossings); the module docstring's statement that the moment of arrival 'is located like a device's event' (circuits.py:94-97)

This is the same right limit in the other direction. The supply has reached V_old within the step, but at the step's end the event function already uses V_new > V_old, stays < 0, and no arrival is seen. Supply of 1 A, junction 1 nF, 100 ohm, 0 -> 5 -> 10 V with the second step at 1.5 of the first arrival time, reltol 1e-5 (scen.py A): ledger off by 0.026 with "states" (4 re-initialisations), 1.7e-4 with "all" (5). A staircase of eight 2 V steps, "states" (scen2.py S): ledger off by 0.018 at reltol 1e-3, 1e-4 and 1e-6 alike (stairs 3 arrival times apart); the supply's energy is 8.508e-8 J against 8.663e-8 J from the integral, and 10 or 16 re-initialisations are made instead of 17. This is the defect the change set out to remove ('stepped over the whole charging with the error test of the states'), left in one case and not reported by the engine. The node's end voltage is right.

**Proposal:** The same fix as above (left limit at the waveform's own corner). With the monkeypatch every "states" staircase makes 17 re-initialisations and the ledger falls to 1.3e-5 at reltol 1e-6, 1.7e-4 to 1.9e-4 at 1e-4, and at most 7.8e-4 at 1e-3. Add a test: two steps of the supply with t_points=None and "states".

**A second reader (confirmed, should-fix):** Reproduced against my own energy integral of the constant-current charging (review7/w/vsup/v1.py). 1 A supply, 1 nF junction, 100 ohm, 0 -> 5 -> 10 V, second step at f arrival times, norm 'states': the supply's energy is off by -2.2 % (f 1.5), -0.8 to -0.9 % (f 1.2) and +0.6 to +0.7 % (f 1.05), the same at reltol 1e-3 and 1e-5, with 4 re-initialisations instead of 5. Norm 'all' gives +0.03 % at 1e-5. The defect vanishes at f 0.9 and f 3. With the left-limit patch 'states' equals 'all' (5 re-initialisations, +0.03 % at 1e-5). Two qualifications. It is not a regression: tree15 is as wrong or worse here (-2.4 % at f 1.5, and also wrong at f 3), and the published tree refuses the circuit at the start. It is also not quite 'not reported by the engine': the ledger shows it (0.024 at f 1.5).

### Y-3 [should-fix] The rounding of the estimate leaves out the rounding of time in a source's value: ideal sine supplies are refused as a (creeping) stall with the default error test

**Where:** tree16/lfphys/lfphys/theories/approx/circuits.py:1487-1502 (_est_rounding, size = |J||x| + |q|); docstring lines 42-46

V(t + h) is taken at t + h rounded to eps*t (2e-19 s at 1 ms) while the step uses the exact h. The current C*dV/h of an ideal sine's node therefore carries C*V'*eps*t/h, far above eps|q|/h, so on short steps the estimate exceeds what _est_rounding allows. Once a step is short, no step passes and the run creeps to STALL_MANY. Runs on tree16, norm "all":
(1) No current limit: Sine(1 MHz, 3 V on 5 V) across a 1 nF junction and 100 ohm at t0 = 1 ms, two breakpoints 1e-14 s apart: circuit.stall after 50 stalls (sine.py).
(2) Limited sines on a junction and 1 kohm at t0 = 1 ms, random: of 10 runs 5 refused as circuit.stall, 4 ran with stalls, 1 ran clean. With "states" 45 of 45 ran.
(3) Random supplies against my own integration (rnd.py): seeds 103 and 129 refused with "all"; both run with "states".
In seed 103 every one of the last rejections is by P0.i on steps of 1e-15 to 1e-18 s. tree15 did not finish these seeds in 15 s (stalling on), so tree16 is no worse, but the refusal is wrong. The published engine refuses the sine circuits at the start (circuit.singular_restart).

**Proposal:** Add the time's rounding to the sources' rows in _est_rounding: size[row of the source] += dh*|dV/dt|*|t| (likewise |dI/dt|*|t| on an ISource's node rows). Tried as a monkeypatch (sine.py ... 1): case (1) runs in 692 steps without a stall; of the limited sines at 1 ms none is refused or stalls (3 ran, 2 were cut by my 5 s limit while progressing; small sample on a loaded machine). Add a test with a limited sine at t0 = 1 ms and the default norm, and name the term in the docstring, or state the limit there.

**A second reader (confirmed, should-fix):** Reproduced with my own random set (review7/w/vsup/v2.py). Unlimited Sine(1 MHz) on a 1 nF junction and 100 ohm at t0 = 1 ms, two breakpoints 1e-14 s apart, default norm: tree16 refuses it as circuit.stall after 50 stalls. Limited sines at t0 = 1 ms, default norm: 9 of 16 refused as circuit.stall, 6 ran with stalls, 1 was cut by my 6 s limit; with 'states' 40 of 40 ran clean. At t0 = 0 none was refused (5 ran, 4 cut by my limit). With C dV/dt eps t added to the sources' rows (my own version of the patch) case 1 runs in 1562 steps without a stall, and of the 1 ms cases none is refused or stalls (5 ran, 3 cut by the limit). tree15 did not end on case 1 in 6 s (574 stalls), so it is an incomplete repair rather than a regression.

### Y-4 [nit] The creeping rule refuses more than 50 separate recoveries that follow each other within 1e4 shortest steps

**Where:** tree16/lfphys/lfphys/theories/approx/circuits.py:220-221 (STALL_NEAR, STALL_MANY), 2027-2029

54 diodes (TT 1 us, spread 2e-4 from one to the next, 100 ohm each) switched from +5 to -5 V at t = 1 s: the recoveries end about 1.1e-10 s apart, each a genuine stall solved at once, but the window at t = 1 s is 1e-9 s. tree16: circuit.stall at the 51st; tree15 runs it to the end (54 stalls, ledger 3.2e-5) (last.py, last15.py). The circuit is contrived: at t = 1 ms the window is 1e-12 s, and 20 recoveries ran on tree16. The behaviour is as the docstring describes it, but the message ('no step converges ... even after the re-initialisation') is untrue there.

**Proposal:** The creeping I measured gains far less per stall: at most 3.6e-18 s at t = 1 us, about 36 shortest steps (tree15, limited supply across a MOSFET). STALL_NEAR = 1e2 would still catch it and let this circuit (about 1100 shortest steps apart) run. Otherwise leave it and name the case among the limits.

**A second reader (confirmed, nit):** Reproduced (review7/w/vsup/v3b.py): 53 diodes, TT 1 us with spread 2e-4, 100 ohm each, switched from +5 to -5 V at t = 1 s, reltol 1e-3, 'states'. tree16 is refused as circuit.stall after 50 stalls at t = 1.00000058 s; tree15 runs to the end with 53 stalls, ledger 2e-5. The stalls are 1.15e-10 s apart, the window is 1e-9 s. The behaviour follows the docstring's rule and needs more than 50 recoveries within 1e4 floors, so nit is right. I did not check the proposed STALL_NEAR = 1e2 on the creeping cases.

**Checked and found right:**

- Method: own event-driven integration (review7/w/sup7/ref.py: junction charges, conductances, supplies to ground or stacked, modes by enumeration) against tree16 on random circuits of 1 to 3 limited supplies (steps, ramps, sines, delayed steps; r_scale 1e-3, 1, 1e3; load switched up to 11 times), both norms, reltol 1e-3, 1e-4, 1e-6, about 115 seeds. About 90 agree, worst node error 22 reltol of the voltage scale. One case with a ledger of 1.1 % at reltol 1e-3 and right voltages. The rest: the two refusals reported, runs cut by my 8 s limit, circuits my reference cannot treat (negative nodes), and 7 where the reference itself failed.
- Right: supplies leaving and reaching the limit repeatedly; three supplies arriving at once, 1e-13 s and 1e-10 s apart, one with reversed terminals, r_scale 1e-2 to 10; no arrival appears among the recorded events.
- Right: a fuse melting before, within 1e-10 of, and after the arrival: recorded once, both norms. User actions and t_points at the arrival and 1e-10 of its time beside it: none lost or doubled. A second upward step at or before the arrival is right in both norms; just after it (1.02, 1.5) right with "all" only, see the finding.
- Right: h_fixed and grid runs arrive and end at the right state. A load exactly at the limit (10 V, 1 A, 10 ohm, and 1e-13 to 1e-9 beside it): no chain of events, the same steps with and without a charge at the node.
- Circuit.periodic (limited sine, rectifier, "states", reltol 1e-4): r_out 0 and 1e-3 give 4.514236 and 4.514219 V, with "run" and "shooting". It converged after the warm-up, so shooting's Newton iterations with the event inside the grid were NOT exercised; harder cases exceeded my time limit, with r_out 1e-3 as well.
- _impulses' wider tolerance: steps down of 0.1 and 0.7 mV at 400 V and 10 uV at 10 V pass (ledger at most 2.8e-6); 2 mV at 400 V, 30 uV and 1 mV at 10 V are refused, for C_j0 1 nF and 1 mF. What passes is about 2e-6 of the voltage, the size of Newton's tolerance; I found no real impulse let through.
- Ordinary circuits by seed (rc.py from 5000; tree16 against tree): 26 of family 3, 9 of family 2, 4 of family 1, 3 or 4 of family 0. No circuit newly refused by an engine error and none newly wrong. (5011) and (5016) are refused by both, with another code. Several refused by the published engine now run. Families 0 and 1 mostly hit my 8 s limit under load, so slowdown there is NOT settled.
- Tests of this part, run with a 12 s limit per test: on tree16 17 pass. On tree15 and on the published tree 16 fail (on tree15 six of them as runs without end, the MOSFET cases); test_a_supply_gives_no_impulse_and_takes_none passes on all three, it guards an older refusal.
- Numbers in the texts: arrival 5.042 ns (5.04 ns right); tree15 with "states": ledger 0.011, 0.018, 1.6 for the three cases (1.1 % to 160 % right); stalls across the MOSFET on tree15 3e-19 to 3.6e-18 s apart (10^-18 s right). At 1e-20 s the rounding of the bus current in the 12 V half bridge is 0.12 A by _est_rounding at the state I took (1 ns), so 0.08 A is of the right size; I did not reproduce that exact figure or its state, nor the 1e-20 s spacing of the half bridge's stalls.
- NOT checked: a cell or a lamp in the same step as an arrival; a motor; bridges at full size for the creeping rule; pickled transients; the parts (a), (d) and their tests, except where the sine refusals led into _est_rounding.
- Scripts and outputs are in review7/w/sup7. One of my containers outlived its time limit and was stopped by name; no other container was touched.

**The second reader's own finds:**

- [error] _est_rounding switches the error test off in a floating (isolated) group that holds a large charge and is tied to ground by a resistor: tree16 gives wrong numbers, nearly independent of reltol, without a sign. Where: tree16 circuits.py:1475-1502 (the rule in _step and _est_rounding) and the docstring, line 42 ('refuses no step: it says nothing of the step, and a shorter one would not make it smaller').
Cause: J^-1 of a floating group is about 1/(d h G_tie) for the common mode, so the bound 8 eps |J^-1|(|J||x| + |q|) becomes volts to kilovolts for EVERY node of the group. The real truncation error of the voltages between the group's own nodes, which does not contain the common mode, is excused with it. Excused estimates reached 4e6 tolerances at a 1 Gohm tie (counted in f3.py).
Evidence 1, real part (review7/w/vsup/f4.py mosf): 1 mF bank at 400 V, IPP60R180P7 with 200 ohm drain resistor, 10 ohm gate resistor, 1 nF at the drain, everything returned to node n, n tied to ground by Rt, norm 'states'. Drain voltage 20 ns after the gate's step: grounded reference 245.77 V; Rt 1 Gohm gives 166.64 V (32 % of the maximum) at reltol 1e-3 and at 1e-5 alike, ledger 3.4e-7, tellegen_excess 0; Rt 10 Mohm (a voltmeter) gives 240.72 V (2.1 %) at 1e-5, ledger 7.3e-7, where the grounded circuit is within 1.6e-4. Default norm: 1.6 % off at 10 Mohm and reltol 1e-3 (grounded 0.33 %), 5.8e-4 at 1e-5 (grounded 1.6e-4); at 1 Gohm it did not end in 8 s.
Evidence 2, default norm, no devices (f1.py, f2.py, f3.py rc): the 400 V, 1 mF bank switched onto 10 ohm + 100 nF. Rt 1 Gohm: 333.66 V for 327.04 V at reltol 1e-6 (grounded: 323.43 for 323.42), 17 steps instead of 159, ledger 7.8e-6. Rt 100 Gohm: 477.84 V for 398.61 V, above the bank's own 400 V, identical at reltol 1e-3 and 1e-6, ledger 4e-4. Rt 10 Mohm at 1e-6: 8.1e-4 of the maximum against 8.7e-6 grounded. A step current source into a floating RC beside a 48 V, 1 mF bank (isrc), Rt 1 Gohm: 11.50 V for 12.30 V at both tolerances. A 1N4007 into 1 uF from a 100 uF, 325 V bank (sn), Rt 1 Gohm, reltol 1e-6: 0.3 % off at the reported points against 1e-5 grounded.
Earlier trees: tree and tree15 refuse the rc and isrc cases as circuit.stall (one isrc case at 100 Gohm did not end) and did not end the MOSFET case in 8 s in the runs I made. So a refusal or an endless run has become a silent wrong answer. The stated limit ('floating groups tied by less than 1e-11 of their capacitances are let go of one another') speaks of the re-initialisation, not of an error test that is off. Capacitive ties of 10 to 100 pF were right in my cases; 1 pF to 1 mF at reltol 1e-6 was about 4 times less accurate than grounded.
Proposal: an excused node must still pass the test by its difference to the other nodes of the elements it stands in: |Est_a - Est_b| against reltol |v_a - v_b| + abstol, excused only below the rounding of that difference, 8 eps size @ |J^-T(e_a - e_b)|. As a monkeypatch (f3.py pair) this restores the accuracy at reltol 1e-3 for all rc and isrc ties and for sn at 10 Mohm and 1 Gohm, and at 1e-6 for rc up to 1 Gohm and isrc at 10 Mohm. It is not a finished repair: at 1e-6 some weaker ties are then refused, and isrc at 1 Gohm (reltol 1e-6) and at 100 Gohm (1e-3) ended with ledger or tellegen_excess near 1. At the least, count the excused estimates and the largest |Est|/tolerance among them in stats, refuse or report a run where a node's excused estimate exceeds e.g. 1e-3 of its voltage, and state the limit in the docstring. Add a test: the MOSFET circuit above with a 10 Mohm and a 1 Gohm tie against the grounded one.
Not checked: an isolated transformer secondary with a rectifier (my run did not finish in the time), where the windings' currents remain in the test.

## Eighth round: charge differences, the rounding bound, the restart

### Z-1 [should-fix] The rounding bound takes a user waveform's slope over 10⁻⁶·t: such a source late in time is refused as a stall where K.Sine of the same values runs

**Where:** tree20/lfphys/lfphys/theories/approx/circuits.py:1551 (Transient._est_rounding: `late = dh * abs(wave.slope(t1, max(h, 1e-6 * abs(t1)))) * abs(t1)`); circuits_elements.py:110-114 (Waveform.slope, the default difference over h)

`Waveform.slope` is optional ("Here the difference over h ... a waveform that knows its slope gives it"). At t = 1 s the window 1e-6·t is a whole period of 1 MHz. The difference is then 0, and the sources' time rounding is missing from the bound.

Run: /w/charges/raw1.py. Circuit: 5 V + 3 V sin on an ideal source across a junction of CJO 1 nF and 100 Ω, reltol 1e-6, default error_norm.
- tree20, `K.Sine`, 1 MHz at t0 = 1 s, breakpoints 1e-11 s apart: ok, 649 steps, 0 stalls.
- tree20, the same values through a Waveform subclass with only `value()`: circuit.stall after 301 steps, 124 stalls. The same without any breakpoints.
- 100 kHz at t0 = 100 s: Sine ok (227 steps), the subclass circuit.stall (121 stalls).
- With the slope taken over the step h instead, all three subclass cases with breakpoints run: 670, 661 and 230 steps, 0 stalls.

tree16 refuses all of these, `K.Sine` included. So this is a gap in the new rule, not a regression. The new test covers only `K.Sine` at t = 1 ms.

**Proposal:** Take the slope over the step itself: `wave.slope(t1, h)`. The rounding of that difference is negligible at any step the time floor allows. Waveforms with their own slope ignore h, so nothing changes for them. Add a case to test_an_ideal_sine_across_a_junction_with_the_default_error_test with a waveform that defines only `value` at t0 = 1 s.

**A second reader (confirmed, should-fix):** Reproduced with my own waveform class that defines only value() (/w/vcharges/f0b.py): 5 V + 3 V sin on an ideal source, CJO 1 nF, 100 Ohm, reltol 1e-6, default norm. tree20: K.Sine at 1 MHz runs at t0 = 0.5, 1, 1.3 and 3.7 s (504-681 steps, 0 stalls). The same values through value() alone give circuit.stall after 301 steps at all four times, so it does not need a window of exact whole periods. With the slope taken over h the two 1 MHz cases tried (t0 = 1 and 3.7 s) run in 657 and 497 steps with 0 stalls. Limits of the finding: at t0 = 0.1 and 0.01 s, at 100 kHz and t0 = 1 s, at 20 kHz and t0 = 60 s, at reltol 1e-4, and with error_norm 'states' the value()-only source runs. tree16 refuses the 1 MHz cases too, K.Sine included, so it is a gap in the new rule and not a regression. The proposed slope(t1, h) is right.

### Z-2 [nit] The device interface's text still says limit() acts on internal unknowns only

**Where:** tree20/lfphys/lfphys/theories/models/circuit_devices.py:15-17 (module docstring)

Quotation: "``limit(x_new, x_old)`` limits a Newton step on the internal unknowns (SPICE's ``pnjlim`` on a junction behind its series resistance, a filament's temperature step)". Since this change Diode.limit uses `j = 2 if self.model.RS > 0 else 0`. Without RS it moves x_new[0], the anode terminal.

**Proposal:** For example: "limits a Newton step (SPICE's pnjlim on a junction: at its internal node behind RS, at its anode terminal without one; a filament's temperature step)".

**A second reader (confirmed, nit):** The quotation is exact (circuit_devices.py:15-17: 'limits a Newton step on the internal unknowns (SPICE's pnjlim on a junction behind its series resistance ...)'). Diode.limit in tree20 uses j = 2 if RS > 0 else 0 and moves x_new[0], a terminal, when RS = 0. The text became wrong with this change.

### Z-3 [nit] «167 V at the drain instead of 246 V» and «32 % off» do not come out of the test's circuit on tree16

**Where:** tree20/lfphys/tests/test_circuit_devices.py:1602-1603 (test_a_weakly_tied_group_is_right_or_refused); tree20/lfphys/lfphys/theories/approx/circuits.py:1531-1532 (_est_rounding)

I ran the test's circuit on tree16 at 2.02 µs with error_norm "states" (/w/charges/w167.py, w167b.py and the new test itself). The reference is 245.58 V.
- 10 MΩ: 235.9 V at reltol 1e-3, 234.6 V at 1e-4 and 1e-6.
- 1 GΩ: 211.8 V at 1e-3, 206.5 V at 1e-4 (from the test), 193.9 V at 1e-6.
- 100 MΩ: 195.6 V; 3 GΩ: 192.7 V, both at 1e-4.

That is 4-22 % off, never 167 V or 32 %. The qualitative statement (wrong without a sign) is confirmed. The number may belong to another version, circuit or computer, since such a result hangs on rounding. The text does not say which.

**Proposal:** Give the values this circuit gives on the reviewed version (for example "207 V at 1 GΩ and 235 V at 10 MΩ instead of 246 V at reltol 10⁻⁴"). Or say that 167 V was the review's own case and that the number depends on rounding. Do the same for "32 % off" in _est_rounding.

**A second reader (confirmed, nit):** Own run of the test's circuit on tree16 (/w/vcharges/f2.py, f2b.py), reference 245.58 V at reltol 1e-4. With 'states', 10 MOhm gives 235.95 / 234.63 / 234.63 V and 1 GOhm gives 211.8 / 206.54 / 193.9 V at reltol 1e-3 / 1e-4 / 1e-6. With 'all', 10 MOhm gives 242.95 V (1e-3) and 245.29 V (1e-4); 1 GOhm stalls at 1e-3 and did not finish in 11 s at 1e-4 and 1e-6. I never got 167 V or 32 %. The qualitative claim (wrong without a sign) holds. The text says only 'a version of the fix', so the figure may come from another version or circuit; I could not find its source, and the test's circuit does not give it on tree16.

### Z-4 [nit] A test still describes the stall's re-initialisation as one backward Euler step of 10⁻¹² s

**Where:** tree20/lfphys/tests/test_circuit_devices.py:1686-1690 (test_a_stall_moves_a_slow_charge_by_one_step_and_keeps_its_current)

Quotation: "At t = 1 s a stall takes the charges through a backward Euler step of 10⁻¹² s". _reinit now makes two steps of half that span (`0.5 * span` in both _consistent calls), as its own docstring says. The numbers of the test still hold: it passes, and the 0.018 A equals 0.05 A/e of the 10 nF branch 1 ns after the edge.

**Proposal:** Write "through 10⁻¹² s in two backward Euler steps" and rename the test, for example ..._by_that_time_and_keeps_its_current.

**A second reader (confirmed, nit):** The docstring says 'through a backward Euler step of 10^-12 s' and the test's name says 'by_one_step', while _reinit calls _consistent twice with 0.5 * span. The test's numbers still hold (it passes on tree20; 0.05 A/e = 0.018 A). Only the wording is out of date.

**Checked and found right:**

- (1) Charge conservation, linear island: a node held only by 10 µF, 3 nF and 100 pF kept its charge within about 1e-17 C over 5000 fixed steps, on tree16 and tree20 alike. Over 40000 fixed steps cut into 20 chunks the drift was 2.7e-10 C (tree16) and 3.7e-10 C (tree20), 1e-7 of C·V. I attribute it, by reasoning and not by a run, to the tiny landing steps of h_fixed at chunk ends, present before the change too. tellegen_excess fell from 9.7e-5 to 1.2e-12. The factored and the diode variants of this 40000-step run did not finish on tree20.
- (1) Base state, by reading: _eq is written for every element in _reinit and in _accept, and nothing else changes x between steps. _locate repeats steps from the same base. A nonlinear element without a charge gives zeros. No other caller of _eval_parts, _newton, _step or _at_roundoff in the engine was left with the old signature.
- (1) Transients pickled at mid-run by tree and by tree16 (diode, capacitor with ESR, coupled inductors, switch) and continued by tree20 agree with an uninterrupted tree20 run to 7e-8 of 48. An act() that closes a switch agrees with a fresh transient from the same state to 1e-5.
- (1) Iron core with commit: tree16 and tree20 agree to 4e-14 with error control; fixed-step and factored-solver runs of it had the same steps and ledger on both trees (values not compared). A 12-section LC ladder with a diode: dense runs agree to 3e-12, factored runs to 6e-4. A fuse melting inside a step beside 4 mF: the event time agrees to 1e-13 s and the states to 1e-6.
- (2) _est_rounding on 32 random linear RC networks on an ideal sine (mV to kV, offsets to 10 kV, t0 up to 100 s, breakpoints down to 3e-13·t apart), the source current checked against Kirchhoff with exact slopes: 29 finished, 3 were cut off by my 6 s limit. Two of the 29 had an excused error above 100·reltol (7e-4 and 4e-3 of the current), both below the time rounding of the source itself (1.6e-3 and 3.4e-2). Steps not excused stayed within 2.6·reltol. No wrong step was let through.
- (2) The 1 µF / 5 mΩ / 30 GΩ case: tree16 is 1.3e-3 off in 20 steps, as the text says; tree20 is 1.5e-5 off in about 285 steps. The fuse circuit takes 974 steps instead of 284 at reltol 1e-6 because errors of charge unknowns are no longer excused; its end voltage converges with reltol.
- (3) Forced re-initialisations at t = 1 µs, 1 ms and 1 s on random RC and diode networks (about 170 in the largest run) against 200 and 400 backward Euler steps: the state is the two-half-step result (median difference 2e-9 of V or less). The largest differences I looked at are charges held by the row-wise rule of _spans, which is older. Kirchhoff's law afterwards is mostly at rounding, at worst 1e-3 of the node's largest current. That is the older threshold in _gone; in one case it was 9e-4 where tree16 had 4e-5. Not reported as a finding.
- (4) Diode without RS (random IS, N, R, V of both signs, both polarities, antiparallel and series pairs, with and without breakdown): 509 DC points agree with brentq and 176 transients agree with Radau within 12·reltol·V. 37 DC points of a blocking junction were refused as circuit.no_dc. Such refusals occur with the same circuits on tree16, and with RS too: the balance test of _dc_balanced asks for 1e-6 of a leakage current below the rounding of the resistor's current. Older code, so not a finding.
- (5) Tests that fail on tree16: the ideal sine, the idle-supply cases, the capacitor beside a MOSFET (3 cases), the high-impedance node, the weakly tied group (10 MΩ and 1 GΩ), the junction without RS. test_a_large_capacitance_beside_a_junctions_small_one passes on tree16 but its two cases without CJO fail on tree, as its text says; the 1 pF cases pass there. The 10 pF tie passes on tree16; on tree the run was cut off by the time limit while in that case. All tests of this part pass on tree20.
- Numbers checked by hand: 10 µF at 3 V rounds to about 3e-21 C, about 5 mV on a step of 1e-15 s across two 1050 Ω. The change in tline.py is only a line wrap.
- Not checked: lines (tline.py) beyond reading LineTransient, Circuit.periodic, the MotorElement, the counts «39 of 84» and similar, item (c) on limited supplies, item (f) on creeping beyond its test, the numbers in the u45 READMEs.

**The second reader's own finds:**

- ERROR (regression, default settings): the new creep rule refuses ordinary runs that are making progress, once the time is about 1 s or more. Where: tree20/lfphys/lfphys/theories/approx/circuits.py:225 (CREEP_STEPS, CREEP_SPAN = 300, 1e3), 2020 and 2064-2072 (_creeps). Circuit: 300 V ideal source, 1 mH + 300 Ohm load, IPP60R180P7 as low-side switch (gate 12 V through 10 Ohm), 1N4007 free-wheeling; one switch-off at t = ts in a run from t = 0 to ts + 1 us, start 'dc', all defaults (reltol 1e-6, error_norm 'all'). Script /w/vcharges/sh4.py, outputs sh4_tree20.txt, sh4_tree16.txt, sh4_tree.txt. tree20: ts = 1 ms runs (4183 steps); ts = 1 s circuit.stall at ts + 172 ns after 1606 steps with 0 stalls; ts = 3 s and 10 s the same (1449 and 1232 steps, 0 stalls). tree16 runs all four (3506-3515 steps, 0 stalls, ledger <= 1.2e-10, v_d = 300.7912 V, i_L = 0.7774 A). The published tree also runs ts = 1 s with the same values (4172 steps). Also refused in tree20 at ts = 1 s: 48 V / 24 Ohm / 100 uH and 150 V / 150 Ohm / 1 mH; at ts = 10 s: 24 V / 24 Ohm / 10 mH (sh4b.txt; these three were not run on the older trees). A 50 kHz hard-switched cell at reltol 1e-4 started at t0 = 10 s or 100 s is refused at the turn-on into the 1N4007's recovery (0 and 2 stalls); tree16 runs both. error_norm 'states' passes in the cases tried.

Cause shown: with CREEP_STEPS raised to 1e9, tree20 finishes the t0 = 10 s and 100 s runs with tree16's values. The rule measures the way in _t_floor(t) = 1e-13 |t|, so at t = 1 s any 300 consecutive steps within 1e-10 s are refused. The error test legitimately asks for that at a junction's turn-on: the shortest way in 300 steps was 381 shortest steps at 1 s and 38 at 10 s, with 0 stalls in those windows, and the run then goes on to its end (sh4w.txt).

The statements are therefore false: 'Such steps are at the rounding of time, and the run would have no end' (_creeps) and 'gets nowhere' (test_a_run_that_creeps_on_is_refused). So is the refusal's message 'no step converges ... even after the consistent re-initialisation there', since every step converged and there was no re-initialisation. The new test covers creeping only at 1 us and by a synthetic counter, not a real switching at a late time.

Proposed fix: measure the way against hmin instead of _t_floor. Tried in sh4.py mode p (sh4p.txt): the test's 4 mF clamp is still refused (307 steps), and the switch-off at ts = 1 s and 10 s runs to ts + 250 ns (3361 and 3348 steps, 0 stalls). I did not re-check the other creeping circuits of the earlier rounds with it, nor times far beyond 10 s, where hmin itself grows; requiring stalls inside the window alone is not enough, because the clamp's shortest window had none. Add a test with this switch-off at t = 1 s and default settings, and give the creep refusal its own message.

## Eighth round: supplies held at their limit, creeping, the world's texts

### P-1 [error] The creeping rule refuses runs that reach their end: a linear RLC ring at t0 = 10 or 100 s is now a "stall"

**Where:** tree20/lfphys/lfphys/theories/approx/circuits.py:225 (CREEP_STEPS, CREEP_SPAN = 300, 1e3), :2058 _no_way_on, :2064 _creeps; module docstring "Breakpoints"

CREEP_SPAN counts _t_floor = 1e-13*|t|. A run is therefore refused once 300 steps cover less than 1e-10*|t|, i.e. steps averaging up to 3.3e-13*|t|, about 1500 units in the last place of t.

Linear circuit, no devices: step at t0, R 2 Ohm, L, C, error_norm="states" (w/supplies/creep.py and last.py):
- 160 MHz (100 nH, 10 pF), t0 = 100 s, 30 ns, reltol 1e-6: tree and tree16 run to the end in 1476 steps with no stall, v = 0.894681 (exact 0.894147). tree20: circuit.stall at t0 + 5.89 ns, step 301.
- 5 GHz (1 nH, 1 pF), t0 = 10 s, 3 ns, reltol 1e-6: tree and tree16 run in 4286 steps, v = 0.956693 (exact 0.957314). tree20: refused at t0 + 0.19 ns.
- The same 5 GHz ring at t0 = 1 s, reltol 1e-8: tree16 runs in 19063 steps. tree20: refused at step 307.

False statements that follow:
- _creeps' docstring: "Such steps are at the rounding of time, and the run would have no end".
- The error text "no step converges ... a device's state changes faster than the shortest step ... the end of a charge-control diode's recovery": every step was accepted and the circuit has no device.
- The docstring does not name this limit.

With K.CREEP_SPAN = 100 or 10 the 160 MHz ring at 100 s runs again (1476 steps). The 4 mF clamp of test_a_run_that_creeps_on_is_refused then also gets past the place: t = 1.02725 us after 3714 steps, h = 4e-8 s, when I cut it at 8 s of CPU. So that run does not creep without end either. I did not check whether its values are right.

Not affected: a MOSFET with a 1N4007 recovery at t0 = 1 ms to 1000 s runs with both norms (97-515 steps).

**Proposal:** Tie the span to the real rounding of time (some 10 eps*|t| per step on average) instead of 1e3 floors, or also require that at the present pace the rest of the run needs more than, say, 1e7 steps. Give this refusal its own message ("the run moved by only ... s in 300 steps"). Add the ring at t0 = 100 s as a test that must run. Look again at the 4 mF example, which passes with a smaller span. If the limit stays, state it in the docstring with numbers.

**A second reader (weaker, should-fix):** The refusal reproduces with my own script (w/vsupplies/f0.py). A series RLC step at 159 MHz, t0 = 100 s, reltol 1e-6, is refused in tree20 as circuit.stall after 301 accepted steps with 0 stalls, with both norms; tree16 and tree run it in 1497 steps. A 15.9 MHz ring at t0 = 1000 s, reltol 1e-6, behaves the same (549 steps in tree16). The reviewer's last.py also reproduces: with CREEP_SPAN = 100 the ring runs in 1476 steps, and the 4 mF clamp passes 1.02725 us with h = 4e-8 s. So '_creeps: such steps are at the rounding of time, and the run would have no end' and the message 'no step converges ... a device's state changes faster' are false for these runs.

Weaker for two reasons. (1) The docstring does name the rule with its numbers ('so is a run that moves by no more than CREEP_SPAN = 10^3 shortest steps in CREEP_STEPS = 300 steps'); only the consequence is not stated. (2) It is a coded refusal, not a wrong number, and only where the mean step is below 3.3 of the engine's own time floors (1e-13|t|). The same 159 MHz ring runs at t0 = 10 s and 1 s at reltol 1e-6, and at t0 = 100 s at reltol 1e-4. In that regime the floor already distorts runs: advanced in 0.6 ns chunks at t0 = 100 s, tree16 ends at 0.9314 instead of 0.8942, because targets within 1e-11 s are snapped.

The proposed separate message and smaller span are reasonable.

### P-2 [should-fix] At the corner of a limited supply a re-initialisation flips its mode by rounding and refuses (circuit.singular_restart); tree16 ran

**Where:** tree20/lfphys/lfphys/theories/approx/circuits.py:1140-1145 (_reinit: held_mode None for a supply at its limit; the second _consistent is now always made)

Random circuit, seed 7057 of w/supplies/rnd.py: a 1.41 A sine supply on n0, a 2.34 A supply stacked on it, three junction nodes, t = 1 ms, reltol 1e-6. tree20 refuses with both norms: "no consistent state after the change at t = 0.00100023828 s: no equation fixes P0.i". tree16 runs (899 steps, "states"). tree refuses at the start.

Trace (dbg3.py): P0 stands 1.5e-13 V below its voltage at its limit. _supernodes leaves it out as "cc", but its held_mode stays None. In the second _consistent pass both sides of its min() are about 1e-13, the row flips to "cv" on a node whose charge is held, and the matrix is singular. In tree16 the second pass was made only when a fast charge was left.

The case is rare: this seed is one of the 2 refusals in about 320 finished seeds (7000-7074, 7100-7160, 7200-7416). 60 systematic stacked supplies with a sine starting gave none.

**Proposal:** In _reinit hold "cc" every limited supply with charge on a terminal that is at its limit at self.x and is not among sn.sources. I tried this on a copy (w/supplies/patch.sh): seed 7057 then runs at all six norm/reltol settings and agrees with the independent integration (error 6e-7 to 8e-4 of V0 for reltol 1e-6 to 1e-3). Add the seed's circuit as a test.

**A second reader (confirmed, should-fix):** Seed 7057 reproduces: tree20 refuses at reltol 1e-6 with both norms (circuit.singular_restart, 'no equation fixes P0.i', t = 0.00100023828 s, the start of P0's sine). Rounding does decide: with another set of t_points tree20 refuses at 1e-4 and 1e-6 but runs at 1e-7 with both norms.

One correction: 'tree16 ran' holds for 'states' only (899 steps, error 7.8e-7 of V0). With 'all' at 1e-6 tree16 refuses the same circuit later, as circuit.stall at t = 0.00100036 s. The reviewer's patch (patch.sh) makes the seed run at all six settings, with errors of 6.4e-7 to 7.7e-4 of V0 against the independent reference. Rare.

### P-3 [should-fix] Limiting a junction without RS makes the trial state of a floating limited supply fail: circuit.no_convergence where tree16 ran

**Where:** tree20/lfphys/lfphys/theories/models/circuit_devices.py:488 (Diode.limit, j = 0 without RS) with circuits.py _reinit/_consistent (4*maxit = 120 iterations)

Random circuit, seed 7040 of w/supplies/rnd.py: a 3.6 A supply floating between n1 and n0 steps 108.8 -> 369.8 V at 0.749 us; each node has a junction (CJO, RS = 0) to ground.
- tree20 refuses at all six combinations of norm and reltol 1e-3/1e-4/1e-6: "no consistent state after the change at t = 7.49406965e-07 s (Newton did not converge)".
- tree16 runs (142 steps, checked with "states", 1e-4). tree refuses already at the start.

Trace (dbg3.py): the first pass takes the supply as ideal, only to find that it needs its limit. That throws n0 to -199 V, the junction 199 V forward. pnjlim then lets the iterate return by its logarithm only (-199, -175, -160, ... -25.4 V), every iteration is flagged as limited, and the 120 iterations run out. Without the limit the nearly linear depletion charge converged at once.

It is not general: a grounded supply into a coupling capacitor with a clamp diode (5-325 V) and a simple floating supply between two junctions (5-300 V) run in tree20 (mini1.py, mini2.py, mini3.py).

**Proposal:** In the re-initialisation fall back to unlimited iterations when the limited ones do not converge. On a copy, Ctx(nolimit=True) from iteration 2*maxit on in _consistent let seed 7040 run at all six settings. Alternatively decide "at the limit" for a supply that steps up over held charge without solving the trial state. I could not compare the values of the repaired run: the reference is not valid for a node driven below 0 V. Add the circuit as a test.

**A second reader (confirmed, should-fix):** Seed 7040 reproduces: tree20 refuses at all norm/reltol settings I tried (1e-3 to 1e-7) with circuit.no_convergence at t = 7.49406965e-07 s; tree16 runs all of them.

The cause is confirmed by a switch of my own (w/vsupplies/f12.py): in tree20, with Diode.limit made inactive for RS = 0 as before, the seed runs at every setting with tree16's step counts (111, 283, 542 with 'states'; 114, 303, 603 with 'all') and the same node voltages. Those values converge with reltol (161.0390, 161.0364, 161.0357 V), so tree16's run was sound. The reviewer's fallback to unlimited iterations also lets it run. Only for junctions without RS, so not the parts of circuit_devices.

### P-4 [nit] "Seven of the 21 points in each of two builds" and "one point's peak moved by 16 V" do not quite match the points

**Where:** tree20/visualizations/u45_power_electronics/README.md:38 and :51; README.ru.md:41 and :52; STATUS.md:66 (V55)

The published build has 20 computed points: oldpts/soft_20.json (100 %, cfd7_none) is "refused". Seven of those 20 have periodic_full > 0.01 (indices 0, 1, 2, 3, 4, 7, 17). In o20 it is seven of 21 (0, 1, 2, 3, 4, 7, 18).

The peak moved by 16 V at two points, not one: CFD7 at 75 % (64.47 -> 80.18 V, 15.7 V) and P7 at 40 % (80.09 -> 63.79 V, 16.3 V). Both languages and STATUS say the same.

**Proposal:** "seven points in each of two builds (of 20 and of 21; the older one refused one point)", and "two points' peaks moved by 16 V"; the same in Russian and in STATUS V55.

**A second reader (confirmed, nit):** Read from oldpts/soft_*.json and o20/soft_*.json. oldpts has 20 computed points (soft_20 is refused); periodic_full > 0.01 at indices 0, 1, 2, 3, 4, 7, 17, that is 7 of 20. o20 has 21 points, with 0, 1, 2, 3, 4, 7, 18 above 0.01, that is 7 of 21.

Peaks with the inductor: CFD7 at 75 % goes 64.47 -> 80.18 V (15.7 V) and P7 at 40 % goes 80.09 -> 63.79 V (16.3 V), so two points moved by 16 V, not one. The next largest is P7 at 24 %, 71.35 -> 60.02 V. The README, README.ru and STATUS V55 all say 'one point'.

**Checked and found right:**

- RIGHT, single limited supply (gen.py, own projected integration of one node): step, linear ramp, falling ramp that meets the node, sine 1 and 5 MHz, load switched on and off, r_scale 1e-3, 1 and 1e3 (step and load cases), both error norms, reltol 1e-5. Largest deviation 4e-4 V of 10 V, no stall, current never above the limit, all 60 t_points returned.
- RIGHT, documented behaviour: an instantaneous falling edge of an ideal supply across a junction's charge is refused as circuit.singular_restart (PWM cases); I count no finding there.
- RIGHT, actions and breakpoints at the arrival (near.py): an action at the arrival's time and at offsets of 1e-19 to 1e-11 s either side, both norms: applied exactly once, no stall, within 3.3e-4 V. Breakpoints at the arrival, the same at t0 = 1 s, h_fixed 1e-9 and 3.7e-10 s and a grid also run (largest deviation 1.8 mV, h_fixed 1e-9).
- RIGHT, several supplies (rnd.py against ref.py, seeds 7000-7074, tree20): 62 ok, 3 ok with a stall, 3 skipped, 2 refused (findings 2 and 3), 2 flagged OFF, 3 where the reference gave up. Of these, 7044 is the reference's error: my own integration agrees with the engine to 5 mV and the reference stands above the supply's voltage. 7015 and 7031, where the reference gave up, also agree with my integration.
- OPEN: seed 7050 differs from ref.py by 7e-4 of V0 at one point at every reltol; I did not find out which of the two is off.
- Engine-only scan, tree20: seeds 7100-7160 gave 52 ran and 9 over 6 s; seeds 7200-7416 gave 197 ran and 20 over 1.6 s; no refusals. Over the 42 seeds also run on tree16, tree20 has fewer slow or stalled runs. Of five slow seeds rerun with 17 s, four finished and 7117 (all, 1e-6) was still advancing at 21 % without stalls. I did not follow the other slow seeds to their end.
- Circuit.periodic with one limited PWM supply (R-C load, both levels within reach): converges in 14 periods, 0.5 s, mean 9.5 V as expected. I did not try periodic with a limited sine and rectifier (stated as slow).
- Ordinary circuits by seed (rc.py families 0-3 from 7000, 27 runs in tree20, 33 in tree, 23 compared): none newly refused, none newly wrong; two that tree refused now run. Four that ran in tree hit my 8 s limit in tree20. One of them (family 2, seed 7003) takes the same 5028 steps as tree16 when given time; I did not time the other three alone, so a slowdown there is not excluded. This is a small sample.
- New tests of this part run against tree16: 13 of 15 selected cases fail there, as they should. The two that pass are test_a_limited_supply_that_steps_up_again[3.0] and the capacitor-through-a-diode test [1e-4, reverse]; their sibling cases fail. I did not run them on tree, and did not run the full test files on tree20.
- World's texts against the points: peaks 58-82 V (CFD7), 60-81 V (P7 from 24 %), 99 and 107 V (P7 at 10 %), 112-183 V without the inductor and above 80 V at every load, 80.4 and 80.7 V at 100 % with the P7, "six of them the same" with the loads and bridges listed in STATUS, and "ten periods after the slow ones held" (FAST_PATIENCE = 10, 11 periods run) are right. fast_periodic_min 11 holds in both builds (14 and 13 settled) and every periodic_full is below 1. English and Russian say the same in the changed passages.
- NOT checked: a fuse, a cell or a lamp in the same step as an arrival; table-waveform supplies; reversed terminals beyond what the existing tests cover; the leading and lagging leg numbers of the README's ways table and test_u45_screens.py on the new build; whether the two builds were made on two computers; the rounding bound _est_rounding and the charge differences (another part).

**The second reader's own finds:**

- [should-fix; not introduced by tree16 -> tree20: the code is the same in tree16 and the defect as frequent there, but it newly refuses some ordinary circuits in tree20 that ran in tree16] After a re-initialisation the common voltage of a floating group (a MOSFET that is on, between a capacitor with ESR and a load) is set by rounding: node voltages off by volts to kilovolts without a sign, or a refusal.

Where: tree20/lfphys/lfphys/theories/approx/circuits.py:1287-1299 (_held), with _Split.

Cause (w/vsupplies/j6.py): _held zeroes the row and the column of a released fast charge (the body diode's internal node, 1.2e-18 F at V_DS about 0.1 V) but leaves that capacitance in its neighbour's diagonal. _Split reads the leftover row sum as a capacitance to ground: 1.18e-18 F beside 1.46e-8 F is 8e-11, above tol 1e-11. The group is therefore not let go, Kirchhoff's law of the group is missing from P2, and its voltage follows from a charge conserved over 1.2e-18 F (smallest singular value of the scaled matrix 1e-7 to 1e-10).

Evidence (w/vsupplies/mini3.py): supply 12-100 V behind 50 mOhm, 1 uF with 20 mOhm ESR, IPP60R180P7 or IPA60R280CFD7 as a high-side switch, floating 12 V drive falling to 0 through 10 Ohm, resistive load 0.05-3 A, with or without a 1N4007 to ground; t0 = 1 ms, 10 ms, 1 s; reltol 1e-4, 'states'.
- tree20: the state after the edge breaks the group's Kirchhoff's law by more than 1 mV in 31 of 344 runs, and 2 are refused (circuit.no_convergence).
- tree16: 37 of 353, and 3 refused.
- Worst in tree20: IPA60R280CFD7, 12 V, 0.2 A, t0 = 1 ms: node a = 8282.55 V instead of about 12 V.
- The published tree mostly refuses these circuits as a stall (83 of the 120 at t0 = 1 ms).

What it does to a run (w/vsupplies/cons6.py): the error test repairs the state, so the end values agree (Ca.m within 1e-6 V). But the first recorded step shows a false 32 A through the capacitor (0.017 A is right), the ledger is 1.1 % off instead of 9e-6, and the run takes 192 steps instead of 65. IPP60R180P7, 12 V, 1 A, t0 = 10 ms is refused with both norms.

Newly refused in tree20: w/vsupplies/gen.py, family 6, seeds 0 and 1 with 'all' (S 2.5 -> 5 V limited to 7.07 A, 48 nF with 8 mOhm, 1N4007, high-side MOSFET, RL load; S 24 -> 48 V, 0.41 A, 34 nF with 3 mOhm). tree20: circuit.no_convergence at t = 1.01 ms and 1.0466667 ms. tree16 passes both places: seed 1 runs to the end (1810 steps), seed 0 was cut by my CPU limit at 1.033 ms. Rounding decides: from the stored state of seed 0 tree16 refuses too, and with relative perturbations of 1e-15 to 1e-7 both trees give anything from the right value to -128 V (tree20) and -1567 V (tree16).

Fix tried: in _held also take the removed off-diagonal share out of the neighbour's diagonal (Jq[i,i] += the sum of the removed negative entries). With it all 360 runs of mini3.py go through, none off by more than 1 mV, and the refused case runs (160 and 193 steps). Add the 12 V / 0.2 A and 12 V / 1 A circuits as tests: Kirchhoff's law of the group at the state right after the edge.

## Ninth round: the fast charges' neighbours, the restart's unlimited fallback

### K-1 [error] Regression: a stall in an ordinary diode bridge is now refused as circuit.singular_restart

**Where:** tree22/lfphys/lfphys/theories/approx/circuits.py:1297-1321 (_held), used at 1134 (_reinit) and 1212-1227 (_consistent)

NATURAL STALLS. Script review9/w/held/d1.py: random bridges of four 1N4007 after a step of the source, 5 us.
- Of 131 seeds on tree22, 7 end as circuit.singular_restart: 7, 34, 57, 74, 77, 103, 117.
- tree20 gives no singular_restart on any of the seven. It runs 34 and 77 to the end and refuses the other five as circuit.stall.
- Seed 34: floating output, 1.76 uF, 30.5 Ohm, 33 pF across the source, source behind 0.68 Ohm, step 100 V to 0 at t = 10 s, reltol 1e-6, 'states'.
  - tree22 refuses it at t0 + 1.05e-7 s: 'no equation fixes D4.j, b, D2.j, a (an index-2 structure: inductors in series ...)'. There is neither an inductor nor an ideal source in the circuit. It is refused the same way with t0 = 1 s.
  - tree16 runs it in 57 steps without a stall and ends at o = 62.325 V, n = -18.413 V. tree22 itself gives exactly these values with t0 = 1 us and 1 ms.
  - tree20 runs it, but ends at o = 40.196 V, n = -40.862 V, a wrong common voltage without a sign. So the refusal replaces a silent error there; the capability was lost against tree16.

FORCED STALLS. Script held/c1.py calls _reinit(stall) at smooth states of a bridge with 1 uF and 10 mOhm ESR.
- tree22 refuses with singular_restart at 1 ns, 20 ns and 100 ns after the edge with t0 = 1 ms, already for the first stall time (10 shortest steps).
- tree20 accepts all of these, with Kirchhoff's law of {o, D1.j, D2.j} off by up to 24.9 A.

CAUSE, as read from the matrices printed by held/c2.py (t0 = 1 ms). The share of D3's junction capacitance (1.16e-11 F) goes over from the fast node a to D1.j. The group {b, D4.j, o, D1.j} is then 'held' by a charge that belongs to a. _Split's combinations are computed for the merged matrix, but _consistent applies them to the unmerged rows: P1 @ (q - q0) and P2 @ f contain q and f of D1.j only, not those of a that was merged into it. The held equation is therefore not the group's charge, and the group's Kirchhoff law is no longer among the equations.

**Proposal:** Apply the combinations to the merged rows as well: a held row takes q_m + sum q_k, a closing row f_m + sum f_k over the fast nodes k that hang on m. A quick prototype of this (held/fix.py) removed every singular_restart of the forced stalls in the two bridges and let seed 7 run. It is not a finished fix: seed 34 became circuit.no_convergence, seed 74 circuit.stall, and the forced stalls then moved nodes by 2 to 10 V. Until it is solved, let a singular re-initialisation at a stall go on to the next stall time instead of ending the run. Add a bridge rectifier with a stall at t = 1 s or 10 s as a test.

**A second reader (confirmed, error):** Reproduced, and it is broader than reported.

THE SEVEN SEEDS (held/d1.py, my own runs). All of 7, 34, 57, 74, 77, 103, 117 end as circuit.singular_restart on tree22. On tree20, 34 and 77 run and the other five are circuit.stall. On tree16, 34, 103 and 117 run without a stall, so 103 and 117 were lost against tree16 too. The published tree refuses the five I ran there (34, 74, 77, 103, 117) as circuit.stall. So this is a regression against tree20 and tree16, not against the published code.

CLEAREST CASES: tree20 AND tree16 RIGHT, tree22 REFUSED. review9/w/vheld/br.py runs the same random bridges at t0 = 10 s against a reference at t0 = 1e-3 s.
- Seed 202: 20 V to -20 V behind 0.084 Ohm, Co 1.07 nF, Ro 2.27 Ohm, Cx 11.7 nF with ESR 63 mOhm, floating output. tree20 and tree16 give o = 7.8167 V, equal to the reference.
- Seed 238: 325 V, rise 23 ns, 0.131 Ohm, 1.44 nF with ESR 58 mOhm, 60 Ohm, no Cx, floating output. tree20 and tree16 give Co.m = 160.43 V, equal to the reference.
- In that sample 4 of 52 bridges at 10 s end as singular_restart on tree22 (202, 228, 230, 238), none of 52 at 1 s.

PLAIN HAND-MADE BRIDGE, no snubber, no coil (vheld/hand.py): four 1N4007, source step U to -U behind 0.1 to 1 Ohm, 1 or 10 uF, 5 us, reltol 1e-4, 'states', 24 circuits.
- tree22: singular_restart in 5 of 24 at t0 = 1 s (all 325 V, floating output with 1 MOhm to the ground) and in 9 of 24 at 10 s. All 24 run at 1 ms.
- tree16 runs 23 of 24 at 1 s and 24 of 24 at 10 s, with the 1 ms values.
- Example: 325 V, 0.1 Ohm, 10 uF with ESR 50 mOhm, 65 Ohm, t0 = 1 s. tree22 refuses; tree16 gives 160.46 / -161.62 V.

CAUSE. With _ties patched to return -1 everywhere on tree22 (hand2.py), every singular_restart of these 24 circuits disappears, so the transfer of the share causes it. Most of the cases then become circuit.stall or run with a ledger of 0.2 to 1; a few run right. The printed matrices of held/c2.py agree with the explanation: a's share stands at D1.j while P1 and P2 combine only the unmerged rows, and the message names 'inductors in series' although there is none.

TWO CORRECTIONS.
- Seed 34's wrong end on tree20 is not without a sign: its ledger is 1 relative.
- The prototype fix.py is no solution. It clears the forced singular restarts and lets 77 and 103 run, but forced stalls then lose Kirchhoff's law by 199 to 280 A and move nodes by up to 9.7 V. Seed 34 becomes no_convergence, 74 and 117 circuit.stall.

### K-2 [should-fix] Kirchhoff's law of a floating group is still lost when the fast node hangs on a node without charge

**Where:** tree22/lfphys/lfphys/theories/approx/circuits.py:1323-1349 (_ties) and the docstrings at 1298-1301 and 1324-1326

_ties treats every node among `free` as loose, also one that is there only because it holds no charge (0 < hmin*G). It follows the largest conductance through such a node to the ground, however small that conductance is. For k -1e5 S- a -0.02 S- ground it returns -1 (held/e1.py). The capacitance C(i,k) then becomes one from i to the ground, although a is no fixed voltage and C relaxes slowly through 50 Ohm. The docstring says 'one to the ground where k hangs on a fixed voltage'.

RUN 1 (held/a1.py). 1 A switched into 50 Ohm at t = 1 s; beside it C = 1 nF with ESR 1 uOhm in series with 100 Ohm. After the edge v(a) must be 1 A * (50 || 100) = 33.33 V. tree22 gives 50.0 V, and f_i + f_C.m = 0.5 A instead of 0. It is the same at 10 s, and with 1 pF and 1 mOhm. At 1 ms it is right (33.333 V). tree20 and the published tree also give 50 V.

RUN 2 (held/a2.py). A switch opens 1 A in 1 mH onto 1 MOhm, with a snubber of 100 pF (ESR 1 mOhm) and 100 Ohm. At t = 100 s the node stands at 998918 V instead of 99.99 V. At 1 s it is right. The published tree refuses the run at 100 s.

AT A STALL everything that relaxes within 1e5 stall times is fast, so ordinary parts are affected. In held/c1.py, circuit 'boot' (1 nF with ESR 5 mOhm in series with 20 Ohm on a switched node), a forced stall 1 ns after an edge at t = 1 us moves Cs.m from 1.678 V to 100 V with 2380 A missing in Kirchhoff's law of {y, Cs.m}.

LIMITS OF THE EFFECT. The wrong state is that of tr.x after the re-initialisation. In run 2 it did not appear in the recorded output, and the runs continued to the same maxima as at 1 ms, with a ledger below 2e-4. This is the same defect class as the one (a) corrects, not a regression.

**Proposal:** Decide per merged group, not per node. After joining k to a, compare the capacitance that has gone over with the largest conductance that leaves the group {k, a}. If C >= span*G_out, the group holds the charge: make a the target of the merging. Only a group that is still fast goes on along the path. Otherwise state the limitation in the docstrings of _held and _ties. Test: the 1 A / 50 Ohm / 1 nF case at t = 1 s, v(a) = 33.33 V.

**A second reader (confirmed, should-fix):** Both runs reproduced.

a1.py on tree22: v(a) after the edge is 50 V instead of 33.33 V at t = 1 s and 10 s, for 1 nF / 1 uOhm, 1 pF / 10 uOhm and 1 pF / 1 mOhm, with Kirchhoff's law of {i, C.m} off by 0.5 A. At 1 ms it is right, and 100 pF / 10 mOhm is right at all three times. tree20 gives the same numbers in a1.py, and the published tree gives the same 50 V in the current-source part of a2.py, so it is not a regression.

a2.py on tree22: 100 pF / 1 mOhm / 1 MOhm at t = 100 s gives 998918 V instead of 99.99 V, with 9989 A missing; with 1 kOhm 999.9 V instead of 90.9 V. At 1000 s 1 nF is hit too. The published tree refuses exactly these cases as circuit.stall, so a refusal there has become a wrong tr.x.

The matrix case also holds: k -1e5 S- a -0.02 S- ground returns -1 (e1.py).

The limits of the effect are stated correctly. The recorded maxima and end values agree with those at 1 ms, and the ledger stays at or below 2e-4. The wrong value is that of tr.x directly after the re-initialisation, which is what the new high-side test itself reads. For parts of 1 mOhm and more it needs t of about 100 s, or 1 pF at 1 s. I did not repeat the 'boot' forced stall.

### K-3 [nit] The 8282 V in the new test's docstring is not what its first case gives on the earlier code

**Where:** tree22/lfphys/tests/test_circuit_devices.py:1797 (test_the_supply_of_a_high_side_switch_at_its_turn_off); also circuits.py:1307

The docstring lists 'the drain at 8282, 7.94 and -13.9 V for a step' for the three parametrised cases. The tests of tree22 run on the code of tree20: the second case gives 7.9406 V and the third -13.9023 V, as stated. The first (ipa60r280cfd7, 0.2 A, 1 ms, 1N4007) does not give a voltage: it is refused with circuit.no_convergence at t = 0.001001 s. The same circuit gives -4.219 V at reltol 1e-6 with 'all' on tree20, and 11.990 V on tree16 and in the published tree. I did not find a version or setting that gives 8282 V. The remark 'the published engine had it too' holds for the second case only as 12.1365 V, against 11.9654 V on tree22.

**Proposal:** Write 'refused, 7.94 and -13.9 V', or name the circuit and version that gave 8282 V, in both places.

**A second reader (confirmed, nit):** I ran the three parametrised circuits at reltol 1e-3, 1e-4 and 1e-6 with 'all' and 'states' (review9/w/vheld/f2.py).

tree20:
- Second case 7.94057 V and third case -13.9023 V with 'states', as the docstring states.
- First case at the test's own settings (1e-4, 'states'): refused, circuit.no_convergence at t = 0.001001 s. At the other settings it gives 11.99, 45.40, -4.219 or 27.95 V. Its value is decided by rounding.
- A scan of 120 variants on tree20 (2 parts, 10 loads, 3 start times, with and without the diode, reltol 1e-4) never gave 8282 V. A text search of the review folders found no source for the number either.

Published tree: 11.99 V, 12.1365 V and 11.9851 V. 'The published engine had it too' therefore holds only for the second case (right value 11.9654 V).

The same number stands at circuits.py:1307. A rounding-dependent number should be named as such, for example 'refused, or any value from -4 to 45 V, depending on the tolerance'.

### K-4 [nit] A weak tie is dropped by the conductance of the neighbour, not of the fast node itself

**Where:** tree22/lfphys/lfphys/theories/approx/circuits.py:1323-1349 (_ties, the line G[G <= 1e-12 * np.maximum(size[:, None], size)] = 0.0)

A node whose only conductance is 1 GOhm to a node that has 1e4 S to the ground is returned as -1 ('hangs on nothing'), so its charge's share goes to the ground instead of to that node (held/e1.py). The threshold is only needed for the column of the ground, which is a difference of sums. A direct entry between two nodes is a sum of like terms and carries no such rounding. I have only the matrix result, no circuit in which it changes a run.

**Proposal:** Apply the threshold to the ground's row and column only, against the node's own size.

**A second reader (confirmed, nit):** The matrix result is reproduced (held/e1.py on tree22): k on 1 GOhm to a node of 1e4 S returns -1 for every row. The argument is right: only the ground's row and column are differences of sums, a direct entry is not.

The effect is very small. A node with only 1e-9 S counts as fast at an edge at t = 10 s only below about 1e-23 F, and at a first stall below about 1e-17 F. Neither the reviewer nor I have a circuit in which it changes a run.

COVERAGE OF MY OWN SEARCH, tree22. I used the time-shift oracle: the same circuit at 1, 10 and partly 100 s against t = 0 or 1 ms. Scripts: vheld/sh.py and br.py.
- Families: bootstrapped half bridge, voltage multipliers, coil switch with RCD clamp, boost, two limited supplies with series capacitors, bridge with source coil, gate driver, plain bridge.
- About 130 circuits had a usable reference. The half bridge and the gate driver are hardly covered, because most of their runs were cut off by my CPU limit.
- I found no silently wrong end state beyond 1 % + 30 reltol. Two runs at 100 s showed a ledger of 0.02 and 0.10, that is with a sign; I did not compare those on the other trees.
- Six multipliers and one half bridge were refused as circuit.stall at 10 or 100 s. The two I compared (half bridge seed 1, multiplier seed 104, both at 10 s) are refused on tree20 and the published tree as well.
- Not checked: (e), (f), the pickled defaults, and the test-suite as a whole.

**Checked and found right:**

- RIGHT: _ties/_held on 3000 random networks of 2 to 8 nodes. The result is symmetric to 2e-16 of the diagonal, has no positive entry off the diagonal, the rows and columns of the free nodes are empty, and no row sum is negative beyond rounding (3e-16 of the original diagonal; up to 2.7e-12 of the new diagonal where the merging cancels most of it).
- RIGHT: a chain k-a-m with a charged end m gives m for both k and a. A fast node tied to two nodes alike goes wholly to one of them (the first); the docstring does not mention this, and I did not measure its effect in a circuit.
- RIGHT: time of _held on random matrices with 70 % free rows: 0.9 ms at 100 unknowns, 8 ms at 300, 40 ms at 600, less than _Split itself (5, 22, 80 ms).
- RIGHT: Kirchhoff's law of every floating group (combinations from _Split of the full dq/dx) after the re-initialisation at the edge: half bridge at 400 V with 50 mOhm, high-side switch, bridge rectifier with grounded and floating output, switched node with a snubber, each at t0 = 0, 1 us, 1 ms, 1 s, 10 s on tree22. No violation above the 1e-6 A threshold.
- FORCED STALLS on the same circuits: small violations remain in tree22, e.g. 0.78 A for the high-side switch at t0 = 1 ms (8 mV) and 2 A for the floating rectifier at 1 ms (9 mV). tree20 has the same for the high-side switch and much larger ones for the rectifiers. At t0 = 10 s a forced stall of the floating rectifier on tree22 still moved D1.j from 9.7 to 19.4 V, with 280 A missing.
- PART (c), by reading only: with nolimit the devices are evaluated at the iterate itself, so the acceptance test is not weaker than before. The junction exponential is continued linearly above x = 80 (_EXP_CAP), so I see no overflow there. NaN fails the comparison with the tolerance and ends as circuit.no_convergence. My numerical check of this did not run (an error in my script), and I did not search for a wrongly accepted state.
- TESTS: on tree22 the nine cases of the five tests selected for this part pass. On tree20, five fail: the supply at its limit while another arrives, the supply that cannot jump hundreds of volts, and all three cases of the high-side switch. test_a_node_that_hangs_on_a_fast_one_follows_it (3 cases) and test_a_supply_leaves_its_limit_where_a_nodes_voltage_may_jump pass on tree20 too: they guard against other versions of the fix and carry no [error in earlier] tag, which is honest.
- ALSO SEEN: bridge seeds 33, 39 and 66 of held/d1.py run on tree16 but are refused as circuit.stall on both tree20 and tree22 (the published tree refuses them too). This came before the present diff; I did not look for the cause.
- NOT CHECKED: comparison with an independent stiff integration through a finite edge (I used Kirchhoff's law, closed forms and the same circuit at an earlier t0 instead).
- NOT CHECKED: half bridges with a fully ideal bus and the coupled clamp, since my circuits for them found no DC operating point.
- NOT CHECKED: ideal, floating, limited or reversed sources in _ties, coupled inductors, temperatures, the states of a line (tline.py), and nodes tied only by a transconductance: read in the code, not run.
- NOT CHECKED: the random converters of gen.py gave too little. On tree22, 9 of 32 runs finished, 17 hit my 4 s limit and 6 were refused as loops of sources; their 93 re-initialisations showed no violation and included no stall. The tree20 counterpart was cut off.

**The second reader's own finds:**

- Ordinary mains bridge with a GROUNDED output at t0 = 10 s: refused as circuit.stall in tree22, right in tree16. tree20 already refuses these too and the published tree refuses most of them, so this loss came between tree16 and tree20, not from the diff tree20 -> tree22. It is not the singular_restart of finding 0. Severity: should-fix, a capability lost against tree16.

Circuit (review9/w/vheld/hand.py): source step U to -U at t0 behind r_out, 1 MOhm from b to the ground, four 1N4007, Co and Ro to the ground, no coil, no snubber, 5 us, start 'dc', reltol 1e-4, 'states'.

At t0 = 10 s tree22 refuses 6 of the 12 grounded bridges after four stall restarts at one time, and tree16 runs all 12 with the values of t0 = 1 ms:
- 20 V, 0.1 Ohm, 10 uF / 50 mOhm, 0.5 A: tree16 o = 18.285 V
- the same with 5 A: 17.227 V
- 325 V, 0.1 Ohm, 10 uF / 50 mOhm, 0.5 A: 323.27 V
- the same with 5 A: 322.07 V
- 325 V, 1 Ohm, 1 uF, 0.5 A: 322.81 V
- 325 V, 0.5 Ohm, 10 uF / 0.1 Ohm, 0.5 A: 323.02 V
tree22 runs all 12 at 1 s.

Random bridges (vheld/br.py, seeds 200 to 251, t0 = 10 s): 10 of 52 end as circuit.stall on tree22. Of these, 218, 231, 235, 243 and 248 run on tree16 and agree with the reference at 1 ms (218: -0.99754 V against -0.99744 V, the others to all printed digits). Example, seed 243: 325 V to -325 V in 5.7 ns, 0.84 Ohm, 1.14 nF, 187 Ohm, Cx 20 pF. tree16 gives o = 321.67 V, tree22 refuses at the edge after 6 steps.

Switching _ties off on tree22 does not change these refusals (vheld/hand2.py), so change (a) is not the cause. I did not find the cause.

Proposal: find what tree16's stall restart still passed (it ran these with 2 to 4 stalls, or none) and add one grounded and one floating 325 V bridge at t0 = 10 s as tests. Otherwise state in the module text that a rectifier's edge late in a run can be refused as a stall.

## Ninth round: supplies at their limit in a restart, runs without an end

### Q-1 [error] Regression: circuits with a consistent state are refused as circuit.no_convergence, because each limited supply may change its mode only once (and all violators change together)

**Where:** tree22/lfphys/lfphys/theories/approx/circuits.py:1135-1174 (Transient._reinit: `changed.isdisjoint(over + above)`, `at_limit = [...] + over`)

Counterexample with two supplies (review9/w/supplies/two.py). P0 = 10 V and P1 = 15 V, both 1 A at most and ideal. Each charges 10 uF to the ground from its + side (a0, a1; 1 kOhm load each). Their returns n0, n1 go through 0.1 Ohm each to a common node m, which hangs on the ground by 1 kOhm parallel to a closed 1 Ohm switch that opens at 10 us. start zero, reltol 1e-6, states.

tree22: `REFUSED circuit.no_convergence no consistent state after the change at t = 1e-05 s`.
tree20 and the published tree both run: P0 10 V, -0.991137 A; P1 10.2541 V, 1 A. tree22 itself gives the same numbers with r_out = 1e-6 Ohm.

Mechanism: at the opening both supplies at 1 A would stand about 2000 V above their voltages, so both go to 'cv'. Then P1 would drive (15-10)/0.2 = 25 A into P0, is 'over' and must go back to 'cc'. That is its second change, so the run is refused, although (P0 cv, P1 cc) is consistent.

The same refusal comes with plain linear capacitors, with 12 V and 12.5 V behind 0.05 Ohm, with 12 V and 5 V behind 1 Ohm and a 50 Ohm return, and at t0 = 1 s.

Random circuits of this kind (review9/w/supplies/lcp.py: 2-3 limited supplies with a capacitance at one end, returns in a switched resistive network, t0 = 0, 1 ms, 1 s, r_scale 1e-3 to 1e3; r_out = 0 against r_out = 1e-6): tree22 refused 12 of 43 seeds, tree20 2 of 48 (seeds 31 and 43). The r_out = 1e-6 run went through in every refused case.

**Proposal:** Change ONE violating supply per pass (the first in a fixed order) and allow it to change back; refuse only when a set of supplies at their limits comes back. This is the least-index pivoting rule for the complementarity problem. It should end for a passive reciprocal resistive network, whose matrix is positive definite; I did not prove it for the general circuit.

Tried as a patched copy of tree22's module (review9/w/supplies/patch_.py): before the loop `changed = {frozenset(names of at_limit)}`; in the loop `one = [e for e in limits if e in over or e in above][:1]; at_limit = [e for e in limits if (e in at_limit) != (e in one)]; key = frozenset(e.name for e in at_limit); if key in changed: raise ...; changed.add(key)`.

With it lcp.py ran 86 of 86 seeds, all agreeing with r_out = 1e-6 within 10 mV. All variants of two.py run with tree20's numbers, and the 37 tests selected by -k 'supply or supplies' pass. Add two.py's circuit as a test (P0 10 V, -0.9911 A; P1 10.254 V, 1 A after the opening) and correct the comment 'each changing over once at most'.

**A second reader (confirmed, error):** I tried to refute this and could not.

(1) two.py, own runs. tree22 refuses {}, kind=c, (12, 12.5 V; 0.05 Ohm) and (12, 5 V; 1 Ohm; 50 Ohm return) at t0 = 0 and 1 s, all with circuit.no_convergence. tree20 runs all of them. tree22 itself runs with r_out = 1e-6 and gives tree20's numbers (P0 10 V, -0.991137 A; P1 10.2541 V, 1 A).

(2) Hand check of the linear-capacitor variant at the opening. With a0 = a1 = 0.9995 V, P0 in cv and P1 in cc: i0 = (-1 + 0.0090)/1.0001 = -0.9909 A, P1 stands at 10.199 V < 15 V, and i0 is below its limit. So (cv, cc) is a consistent state. Both in cv would need 25 A from P1. The refusal is therefore false, not a real absence of a solution.

(3) Code: after `changed.update(over + above)` both supplies are in `changed`, so P1 coming back as `over` meets `not changed.isdisjoint(...)` and raises.

(4) lcp.py on fresh seeds from 500: tree22 refused 22 of 76, and r_out = 1e-6 ran in all 22. With the proposed one-at-a-time patch, 66 of 66 ran and agreed with r_out = 1e-6 within 10 mV.

Scope: it is a loud refusal, never a wrong number. It needs at least two ideal limited supplies whose returns meet behind resistance AND an abrupt switch. In my family with a real MOSFET as the low-side switch (1 to 3 supplies, star return, banks with ESR) 20 of 20 ran in tree22 and agreed with tree20. I did not rerun the 37 supply tests on the patch.

Side note, NOT a defect of this change: two limited supplies in SERIES whose middle node has no capacitor are refused as circuit.singular_restart ('no equation fixes p') in 8 of 20 random cases, identically in tree22, tree20 and the published tree (vsupplies/fam.py family 3, seeds 101, 103, 104, 105, 107, 113, 116, 118).

### Q-2 [should-fix] With the step count gone, a creeping run without stalls is no longer refused: 1 F beside an ideal junction was still going after 11796 steps and 100 s

**Where:** tree22/lfphys/lfphys/theories/approx/circuits.py:2143-2151 (_stalled, CREEP_STALLS/CREEP_SPAN) and the module docstring lines 107-119

The test's own circuit _coupled_clamp(0.0, 0.0, cap), t0 = 0.5 us, t_end = 10 us, reltol 1e-4, 'states', on tree22 (review9/w/supplies/clamp1.py, clamp2.py):
- 4 mF: ran, 5200 steps, 8 stalls, 46 s on the loaded machine.
- 1 F: cut off after 100 s with 11796 steps and 11 stalls. It had moved 1.24e-13 s past the edge at 1 us, with h = 1.2e-17 s (hmin 1e-20 s).

tree20 refuses the 1 F case after 307 steps in 3 s (circuit.stall). The stalls are too few for the new criterion to act: 11 in 11796 steps, far from 30 within 300 shortest steps. I did not find out whether the 1 F run ends by itself.

The docstring says only that 4 mF 'takes thousands of the shortest steps' and that a run that stalls on and on 'has no end' and is refused. It does not say that a run creeping without stalls is not caught.

**Proposal:** Keep the stall count, and add a generous second bound on accepted steps that make no progress, for example several 1e4 steps within a span tiny against both t_floor and the run's length. It must be loose enough for the 4 mF (5200 steps), 10 mF and late switch-off cases. Otherwise state in the module docstring and in _stalled that short steps without a stall are not refused, and that a coupling capacitance of 1 F beside a junction without RS and CJO did not finish in 1e4 steps.

**A second reader (weaker, nit):** The behaviour reproduces. 1 F on tree22 was cut at 100 s with 12164 steps, 11 stalls, 1.24e-13 s past the edge, h = 2.65e-19 s. 50 mF was cut at 45 s with 5329 steps, 7 stalls, 7.6e-15 s past the edge. 10 mF does end: 2543 steps, 5 stalls, 20 s.

The weight is smaller than claimed, for three reasons:
(a) Neither the finding nor I showed that the run has no end. The runs advance steadily, and the smaller capacitance comes to its end.
(b) Not refusing short steps without a stall is deliberate and is written down in the test: 'Stalls farther apart are not counted together, nor are short steps without a stall.' The module docstring's statement concerns only runs that stall on and on, and it is true as written.
(c) The circuit is not ordinary: 1 F beside a junction with neither RS nor CJO, which no part of circuit_devices is (the docstring says so). No number is wrong.

The second half of the proposal is reasonable: one sentence in the docstring that short steps without a stall are not refused and that a coupling capacitance far above 10 mF beside such a junction may take very long. A second step bound risks bringing back the false refusals the change removed.

Side note on the stall refusal, not attributable to this change: a MOSFET whose drain and source both hang on the ground through resistors only, with its gate driven by a CURRENT-LIMITED ideal supply (PWM -5/12 V, t0 = 10 ms), sometimes ends as 'the run creeps on' at the moment the supply reaches its voltage. Which case is hit changes with rounding. vsupplies/rg.py seed 254 is refused in tree22 and runs in tree20 and tree16; vsupplies/m254.py 'mini' is refused in tree20 and runs in tree22. In rate.py this kind was refused 1 of 20 in tree22, 0 of 20 in tree20, 0 of 16 in tree16 and 13 of 22 in the published tree. The ordinary low-side switches with a limited gate supply were never refused in any tree.

### Q-3 [nit] 'Shortest step' has two meanings a factor of 100 apart, so 'CREEP_SPAN = 300 shortest steps' is misleading late in a run

**Where:** tree22/lfphys/lfphys/theories/approx/circuits.py:225-226, 2146-2151 (shortest = max(_t_floor, hmin)) against 955, 1899, 2111-2114 (messages with hmin) and tests/test_circuit_devices.py (test_a_limited_supply_arrives_late_in_a_run, test_a_switch_off_late_in_a_run)

The span of the refusal is counted in _t_floor = 1e-13*|t| (T_FLOOR_REL, line 220), which is 1e-13 s at t = 1 s, so 300 of them are 3e-11 s. The refusal message of _no_way_on and the new tests call hmin = 1e-15*t_end the shortest step: 'At t = 1 s the shortest step is 10^-15 s', and at 1 s steps of 1e-15 s 'are the shortest there are'. In hmin units the span is 30000 steps, not 300. The new message 'each after a few of the shortest steps' does not say which is meant.

The message also names n = 30 stalls, while the refusal comes at the 31st: `len(self.stall_times) >= CREEP_STALLS` before the present one is appended.

**Proposal:** In the CREEP_SPAN comment, the module docstring and _stalled, say '300 time floors (1e-13 t, at least hmin)' instead of '300 shortest steps', and keep 'shortest step' for hmin. In the message, count the present stall or say '30 stalls before this one'.

**A second reader (confirmed, nit):** Checked in the code. _t_floor returns max(1e-13*|t|, hmin) (lines 1897-1899) and hmin = 1e-15*max(|t_end|, span) (line 955). At t = 1 s CREEP_SPAN*shortest is therefore 3e-11 s = 30000 hmin, while _no_way_on prints hmin as 'the shortest step' and the test text says 'At t = 1 s the shortest step is 10^-15 s'.

The count is also as described: the comparison len(self.stall_times) >= 30 comes before the present stall is appended, so the refusal falls on the 31st stall (the test's `stalls(5.0, 200) == 30` is a zero-based index).

One correction to the finding: the _stalled docstring does define the word once ('shortest: _t_floor or hmin'), so the ambiguity is in the module docstring, the CREEP_SPAN comment, the message and the tests. Wording only; no run is affected.

**Checked and found right:**

- Not a finding, (1) random supplies: rnd.py from seed 20000 on tree22 (20000 to about 20056, and 20060-20125) and tree20 (20060-20146). On the common seeds 20060-20125 both trees gave the same tag for every seed I listed (all but 'ok' and 'skip'), and neither refused a run. Three seeds were cut off at 6 s in both trees.
- The seeds marked OFF against ref.py that I followed up (20022, 20089, 20133, 20140) are ref.py's errors: tree22 with r_out = 1e-3 and 1e-4 of V0/I0 approaches its own r_out = 0 result linearly (for example 4.3e-2 to 4.5e-3).
- Two supplies with the same voltage on a common return that opens, and 12 V/12.5 V behind 0.5 Ohm each: tree22 right, the same as tree20.
- (2) Many recoveries at nearly the same moment: 12 independent 1N4007 commutations at t0 = 1, 100 and 1000 s and 36 at t0 = 100 s gave 0 to 3 stalls and no refusal by the new criterion. All these runs were cut off at 16 s on the loaded machine, so I did not see them to the end.
- (3) Ordinary circuits, rc.py seeds from 7000: 40 runs common to both trees (families 0 to 3: 4, 5, 14 and 17). No new refusal, no difference in results, steps practically the same (38802 on tree20 over 42 runs, 38591 on tree22 over 40). Families 0 and 1 say little: 6 of their 9 runs were cut off at 8 s in both trees, and one was refused alike in both (circuit.singular_restart).
- (4) New tests of this part run against tree20's engine: they fail there as claimed for the late arrival of a supply (3 of 4 cases; the case 0.263 V, 1e-6, 'bus' passes on tree20 too), the supply that stays at its limit, the 400 V step, the 10 mF case, the creep test, the switch-off at 1 s and 10 s and the user's waveform. test_a_supply_leaves_its_limit_where_a_nodes_voltage_may_jump passes on tree20; its docstring does not claim an earlier error, so it is a guard.
- (e) _est_rounding: read only. Waveform.slope takes the forward difference over min(h, half the way to the next corner); Step, Sine, PWM and DC give their own slope and do not depend on h. The new test of the user's waveform fails on tree20 with circuit.stall.
- (f) _impulses and _located: read. _located is the largest bracket width of _locate since the last re-initialisation, at most about max(1e-9 h, 4 hmin) unless its 100 iterations run out, and is reset in _reinit. I found nothing wrong and made no run aimed at it beyond the new test and rnd.py.
- Docstring claim '4 mF beside a junction with neither RS nor CJO takes thousands of the shortest steps': 5200 steps confirmed; the steps I saw were 1e-19 to 1e-17 s, that is 10 to 1000 hmin.
- NOT checked: the claim that a floating group with 1 mF at 400 V tied by 10 MOhm or 1 GOhm is refused as a stall; falling edges and supplies 1e-13 V from their voltage beyond what rnd.py's sines and the new test cover; a bridge of 12 diodes in one circuit; stalls spaced just beyond the counted span in a real circuit; the 82 V/16 % and other corrected numbers in the texts; _held and _ties (not my part); the full test suite.
- Scripts and outputs: review9/w/supplies (two.py, lcp.py, patch_.py, clamp1.py, clamp2.py, many.py, off.py, drv.py, s22.txt, s20.txt, rc_tree20.json, rc_tree22.json). For the last comparison (rc.py) two containers of mine were started one after the other, not together; none is left running.

## Tenth round: the restart by combinations of nodes

### A-1 [should-fix] An isolated bridge rectifier with only 1 µF makes no visible progress at t0 = 1 ms (reltol 1e-6): tens of thousands of ~1e-15 s steps, no stall, no refusal; the documented limit names only 1 mF or more and 1 F

**Where:** tree24/lfphys/lfphys/theories/approx/circuits.py:107-119 (module docstring, limits of «Breakpoints»); the creep test in _stalled, 2129-2133, counts stalls only

Script /w/split/rf2.py and creep1.py. Circuit: four 1N4007 on a source that steps 20 -> -20 V at t0 (r_out 0.1 Ω), Rb 1 MΩ from b to ground, Co = 1 µF (esr 10 mΩ) and 20 Ω between o and n, Rn = 10 MΩ from n to ground; start dc at t0 - 0.1 µs, end t0 + 1 µs, reltol 1e-6, error_norm states.
- tree24, t0 = 1 ms: 15058 steps after 45 s CPU, still at t0 + 12 ns, stall_times empty. With the step log: tries 1103 to 7171 go from t0 + 1.1951951e-8 to t0 + 1.1955829e-8 s, median h 8.7e-16 s, about 60 % accepted, so 3.9e-13 s gained in 6000 tries.
- tree24, t0 = 0: 12436 tries in 18 s CPU, stuck near t0 + 19.0 ns with median h 2.6e-17 s.
- tree22, t0 = 1 ms: got past 12 ns and was refused after 522 steps at t0 + 19 ns (circuit.singular_restart). tree22, t0 = 0: creeps like tree24 (16841 tries at 19.0 ns).
- the published tree refuses all of these at the edge (circuit.stall).
With 50 V instead of 20 V tree24 does the same at 1 ms (14170 steps, 12.6 ns). At reltol 1e-4 every t0 from 0 to 10 s runs in 261 to 278 steps, and with the return grounded reltol 1e-6 runs in 2206 steps at 1 ms.
The text says: «a floating group with 1 mF at 400 V tied to the ground by 10 MΩ or 1 GΩ is refused as a stall (below); 1 mF or more between two nodes ... takes thousands of steps» and «(A run of very many short steps that all pass is not refused: 1 F beside an ideal junction.)». Here it is 1 µF, 20 V and ordinary diodes with RS and CJO. I did not show that the run never ends, only that it did not end in 45 s CPU, and I did not find the cause. That the common voltage of the floating output is lost to rounding is a guess from the text's own limit.

**Proposal:** At least state the case in the limits: an isolated rectifier with 1 µF and a 10 MΩ return at reltol 1e-6 can take steps of 1e-17 to 1e-15 s without end at any t0, and reltol 1e-4 runs. Better: also refuse, with circuit.stall, a run that gains less than some number of time floors over several thousand tries. The two failing starts (t0 = 0 and 1 ms) can serve as the test. The limit must stay above the 1100 floors the comment at CREEP_SPAN quotes for legitimate recoveries.

**A second reader (confirmed, should-fix):** Reproduced with my own script (/w/vsplit/f0.py: same circuit, 1 µF, Rn 10 MΩ, reltol 1e-6, states).
- tree24, t0 = 1 ms: 20715 tries / 12127 steps in 40 s CPU, stuck at t0 + 11.96 ns, no stall.
- tree24, t0 = 0: 28710 tries, stuck at t0 + 19.03 ns.
- tree24, t0 = 0.1 ms and 0.1 s: not finished after 9 s CPU, with 21 and 34 stalls. t0 = 10 ms: refused as creeping (38 stalls).
- tree22: refused (singular_restart) at 1 ms, still running after 12 s CPU at 0. Published tree: circuit.stall at both. So it is no regression against these two.

Two corrections.
(1) The cause, which the finding only guesses, can be shown (/w/vsplit/f0c.py). In the last 2000 steps every rejected error estimate is the same number at every node (median spread 3e-7 at 1 ms and 8e-7 at t0 = 0, relative). Its median is 2e-8 and 4e-9 V, tested against reltol|x| + 1e-9 V at the node nearest 0 V. It is the rounding of the common voltage.
(2) An earlier version runs it. tree16 finishes at t0 = 0, 0.1 ms, 1 ms, 10 ms, 0.1 s and 1 s in 121 to 134 tries, load 18.1330 V against 18.13297 V with the return grounded. tree16 excused such an estimate within a rounding bound for every unknown. tree24 does so only for algebraic ones, because the wide form had excused real errors (_est_rounding docstring), so going back is not a fix.

In tree24 a 10 kΩ return runs (1050 steps) and reltol 1e-5 runs (about 570 steps). The limits at lines 106-119 name only 1 mF or more and 1 F. The same mechanism refuses more ordinary circuits at reltol 1e-3: see missed.

### A-2 [should-fix] _gone measures a combination's voltage by the potentials of its own nodes, so a junction node near 0 V whose other side is still moving loses its displacement current: f + q̇ is off by 1.35 A of 5.5 A, and the rate of the group that contains it by 36 %

**Where:** tree24/lfphys/lfphys/theories/approx/circuits.py:1315-1316 (volts = max |x| over the combination's own nodes; may = ... & (span * i <= C * (1 + volts)))

Script /w/split/l2.py, circuit lift2 in edge.py: 10 V step at 1 ms through 1 Ω and 1 nF to node q, ideal floating 5 V source q-w, 1e-18 F from w to ground, 10 Ω and 100 pF to ground from w, diode (RS 10 mΩ, CJO 1e-18 F) from ground to q. hmin = 1e-18 s; the floating group's own time through 1 Ω is about that, so it is still moving after the two backward Euler steps.
After _reinit at the edge: D.j stands at 0.0135 V with f = +1.347 A and k = 0. Its combination has C = 3.43e-19 F and is marked gone, because span*i = 1.35e-18 C exceeds C*(1 + 0.0135) V. The other side of that capacitance, q, moved from 5 to 9.45 V. project() then takes the 1.347 A out of k at D.j, which also changes the combination that is held: for p + q + w + D.j, P1 f = -3.76 A but P1 k = +5.10 A.
The same at t0 = 0.5, 2 and 3 ms: 1.93, 0.77 and 0.50 A lost at D.j. The test depends on where the ground is, which the charge does not. tree22 has f + k = 0 at this edge.
Harm found: none in the results. The next steps correct it (3.7e-8 V from my reference 10 ps after the edge) and Tellegen's residual of the run is 6e-9. It needs capacitances of about 1e-18 F at 1 ms. In 23 completed random 1N4007 bridges (held/d1.py seeds from 0, 66 re-initialisations) f + k was off by more than 1e-3 of the largest nodal current once (1 %, at t0 = 10 s); tree22 over nearly the same seeds had four such, up to all of the current.

**Proposal:** Measure the voltage across the capacitance, not the node's potential: for example the largest |x_a - x_b| over the entries of P ∂q/∂x, or simply volts = np.max(np.abs(x)). With the latter (script l4.py) f + k is 0 at all four times. I tried it on these four cases only, not on the test suite.

**A second reader (weaker, nit):** The numbers reproduce (/w/vsplit/f1.py): lift2 at 0.5, 1 and 3 ms has f + k = 1.931, 1.347 and 0.496 A at D.j. With volts = max|x| over all nodes f + k is 0 at 1 ms.

It has no effect on the run. The run stalls at this edge and is re-initialised (1 stall, 71 steps with and without the patch). At 1e-13, 1e-12, 1e-11 and 1e-9 s after the edge the states of the original and the patched engine differ by exactly 0.0. tellegen_excess is 7e-17. What is wrong is only the algebraic current of the ideal source at the instant of the edge: F.i = -5.549 A instead of -4.202 A.

It is no regression against tree16, which loses 10 A at node q at the same edge at 1 and 3 ms. tree22 has f + k = 0 there, as the finding says. It needs a capacitance of about 1e-18 F at 1 ms. The proposed one-line change does what is claimed on the one case I tried (1 ms); I did not run the test suite with it.

### A-3 [nit] The docstring of the snubber test is wrong for one of its four cases, and that case passes on every earlier tree

**Where:** tree24/lfphys/tests/test_circuit_devices.py:1851-1857 (test_a_snubber_takes_a_current_step_late_in_a_run, case farads = 1e-10, esr = 1e-3, at = 1.0)

The text says «At t = 1 s the capacitor's inner node relaxes faster than the shortest step; the versions of the fix and the published engine took its charge out ... 50 V at the edge instead of 33.3 V». For 100 pF and 1 mΩ the time is 1e-13 s, a hundred times hmin = 1e-15 s at t = 1 s, so nothing is fast there. I ran the new test file against the older engines: the case [1e-10-0.001-1.0] passes on tree22, tree20 and the published tree. The other three cases fail on all three with 50.0 V for 33.33 V, as the text says.

**Proposal:** Say «at t = 1 s with 1 µΩ, at 100 s with either», or replace the case (100 pF, 1 mΩ, 1 s) by one that is fast there.

**A second reader (confirmed, nit):** I ran the new test file against the older engines. On tree22 and on the published tree 3 fail with 50.0 V for 33.33 V and 1 passes. The three failures are [1e-10-0.001-100.0], [1e-09-1e-06-1.0] and [1e-09-1e-06-100.0], so [1e-10-0.001-1.0] is the one that passes. All 4 pass on tree24. The arithmetic agrees: 100 pF x 1 mΩ = 1e-13 s, a hundred times hmin = 1.0e-15 s at t = 1 s. The docstring's «At t = 1 s the capacitor's inner node relaxes faster than the shortest step» (test_circuit_devices.py:1855) is therefore false for that case. I did not repeat the run on tree20.

**Checked and found right:**

- (1) Algebra, right: 4000 random ∂q/∂x (/w/split/alg.py: networks, floating groups, coupled inductors of both signs, one-way couplings, supernode matrices S; entries 1e-310 to 1e-3). [P1; P2] was square every time and, for all symmetric blocks, invertible. For blocks split by singular values I did not test the rank numerically: it follows from the construction (orthogonal times row scales).
- (1) project() with random gone combinations: P1[gone] k = 0 to 1e-12 of f in all cases, P2 k = 0 in all symmetric blocks. It does NOT leave a held combination's P1 k unchanged when P1[gone] f is not 0: a later combination that contains the gone node changes by its weight times that residual. With P1[gone] f = 0 the held ones are kept to 4e-16 (1457 networks, proj.py). The second finding is a case where the residual is not small.
- (1) solve() with gone combinations between held ones agrees with exact rational arithmetic; 10 of 1457 networks differed by 1e-6 to 1.3e-4, which I put down to ground capacitances about 1e-11 of the node's own, already lost in the entries of ∂q/∂x.
- (1) 1e-310 F: no warning; 3 of 4000 random matrices left a non-finite entry in P or _back (harmless only if that combination is gone, which I did not trace). Two blocking diodes in series without RS or CJO at 10 to 400 V: all rates finite, same values as tree22 and the published tree (tiny.py).
- (1) Blocks split by singular values: with entries from 1e-310 to 1e-3 in one unsymmetric block, P2 k is not 0 (rounding from the row scales). I found no element that makes such a block with junction charges: the Jacobians of the diode and the MOSFET are symmetric, the transformer's unsymmetric block holds only winding fluxes. So this is a synthetic case, not a finding.
- (2) State after an edge against my own integrator (SDIRK2 in charge differences, geometric steps from 1e-19 s; lib.py, edge.py), at t0 = 0, 1 ms, 1 s and for most also 10 s, compared 10 ps to 100 ns after the edge: half bridges at 400 and 12 V, high-side switches at 48 and 12 V, grounded bridge rectifiers at 20 and 325 V, a switched RC with diode, snubbers with and without a 1e-18 F junction, a source in series with 1e-15 and 1e-17 F, a floating ideal source, a six-diode bridge. Up to 1 ns the worst was 5e-5 V except where noted next; at 100 ns up to 0.035 V, where both my step and the engine's tolerance count.
- (2) Exceptions, not counted as errors: a stall's re-initialisation carries slower nodes over the stall's time without advancing the clock, 9 mV at 1 s and 89 mV at 10 s on 100 pF charged by 0.9 A, 0.14 V on the six-diode bridge at 10 s after 4 stalls. It is a time shift of about 10 floors; tree22 has the same 9 and 89 mV. 0.044 V at 1 ns on the 325 V bridge appears at every t0 alike and I did not resolve whose it is.
- (2) Kirchhoff's law f + k at every node right after the edge: 1e-9 A or better in most of these runs, at most 3e-4 A in the 1e-18 F snubber, and the second finding for the floating source with 1e-18 F.
- (3) Forced stalls of 10 to 1e4 floors at 1 ms and 1 s (stall.py; half bridge, high-side switches, grounded bridge): the held charges P1 q were kept to 3e-14 V times their capacitance or better, and the fast ones moved as my integration over the same time does, to about 1 % for spans near their own time. By an estimate, not a run: charge that a fast node gives a held one is lost only up to about 1e-5 of the held one's own at a stall.
- (4) Convergence test of _consistent: by reading only. The rounding bound is that of the elements' charges and currents before they are combined, and it is used only where the step is below 1e-3 (1 + |x|). I found no state accepted that was not a solution in the comparisons above, but I did not construct a counterexample search.
- (5) New tests run on the older engines: the bridge test fails on tree22 in 4 of 9 cases (10 s three times, 1 s floating; «no equation fixes n, Co.m, D3.j, a» as the text says), on tree20 in 5, on the published tree in 7 (the text's «most of these at any time» holds for the two 325 V circuits; the 20 V one fails only at 10 s). The two-supplies test fails on tree22 and passes on tree20. All 18 selected tests pass on tree24.
- (5) Numbers in the texts that I reproduced: 7.94 V, -13.9 V and one refusal on tree20, 12.14 V instead of 11.97 on the published tree (high-side switch test); 8282 V behind 12 V on tree20 with mini3.py, so «thousands of volts off» in _reinit is right; 50 V for 33.3 V at the snubber.
- Isolated bridge at reltol 1e-6 and t0 = 1 s: tree24 refuses it (30 stalls within 1.92e-13 s), tree22 and the published tree refuse it too. Taken as a limit, not reported.
- Not checked: the states of theories/approx/tline.py and temperatures inside ∂q/∂x; the clamp circuits, the 400 V high-side switch and the 400 V half bridge on an ideal bus (the engine found no DC point for my versions, before any changed code runs); the isolated bridges against my reference (my integrator failed on them); the 325 V isolated bridge, snubbers, switched RC and six-diode bridge under forced stalls (that run ended early); parts (b) and (c) beyond their selected tests; the full test suite.

**The second reader's own finds:**

- [should-fix] An ordinary isolated half bridge at reltol 1e-3 is refused as circuit.stall by tree24 and runs in tree16. tree22 and the published tree refuse the cases I ran there too, so it is no regression against them. Scripts: review10/w/vsplit/hb.py, hb2.py, hb3.py.

Circuit: 24 V supply (0.05 Ω) between rails p and n, 1 µF (10 mΩ) across them, two IPP60R180P7 with floating 12 V PWM gate drives (100 kHz, 100 ns dead time, 10 Ω), 60 µH, 1 µF and 12 Ω as load. Both rails go to the ground by Rn.

(a) start="zero", supply on at t = 0, states:
- tree24, Rn = 1 kΩ: refused at 2.6e-17 s («creeps on», 30 stalls). Rn = 100 kΩ: refused at 5.3e-18 s after 14 stalls; also at reltol 1e-4 and with error_norm all. Rn = 1 MΩ: refused at 6.6e-18 s. With a plain resistor as load: refused at 3.9e-16 s.
- tree16 runs all of these in 292 to 802 steps with 0 stalls, Vo = 15.165 to 15.173 V.
- With Rn = 10 Ω tree24 runs too: 15.1305 V against 15.1304 V in tree16.

(b) The supply ramps from 0 to 24 V at 1 µs within 100 ns, Rn = 1 kΩ:
- tree24: circuit.stall at t = 1.0000028 µs (136 steps, 4 stalls). Refused as well with error_norm all, with reltol 1e-4 and 1e-5, with a 1 ns ramp, and with 100 kΩ at 1 µF or 10 µF.
- tree16: 450 steps, 0 stalls, Vo = 13.7043 V. The same circuit with n tied to the ground by 0.1 Ω gives 13.7042 V in tree24, so the isolation is what refuses it. tree20 refuses the isolated one too. A supply step without a ramp runs in tree24 (13.78 V).

Cause, from the log of the error estimates: every refused estimate is a voltage common to all nodes. In (b) its spread over the nodes is 4e-8 down to 1.7e-14 of its size, and it mostly grows as the step shrinks: 1.9e-5 V at h = 1e-16 s, 5.5e-4 V at 2e-17 s, 0.02 V at 1.6e-19 s. It is the rounding of the group's common voltage, so a shorter step cannot pass. It is the mechanism of finding 0, but with a refusal at reltol 1e-3.

The text understates this. circuits.py:106-109 describes the loss of the common voltage and gives as its case «a floating group with 1 mF at 400 V tied to the ground by 10 MΩ or 1 GΩ is refused as a stall». Here 1 µF at 24 V tied by 1 kΩ is refused. The message also points elsewhere («a device's state changes faster than the shortest step ... the end of a charge-control diode's recovery»).

Proposal: solve for the common voltage of a weakly tied group separately, from the group's own Kirchhoff law (_Split already has the combination), or keep the part of the estimate common to a group from shortening the step once it is within its rounding. The second needs care: tree16's exemption for every unknown had excused real errors, per the _est_rounding docstring. At the least state the true range in the limits and name the cause in the refusal. I tested neither fix.
- [should-fix, same cause as finding 0, shows how common it is] Random isolated bridge rectifiers (review10/w/vsplit/iso.py, family 0, seeds 0 to 21: 1N4007, 5 to 325 V, Co 0.1 µF to 1 mF, Rn 100 kΩ to 100 MΩ, reltol 1e-3 to 1e-6). In tree24 10 of 22 did not finish within 8 s CPU and one was refused as creeping. One of the ten is only slow: seed 0 ends after 5166 tries, as in tree22 (5398). I did not follow the other nine to an end.

Seed 8 is not at a tight tolerance: 325 V, 199 µF with 50 mΩ, 100 MΩ, a source step at t0 = 1 ms, reltol 1e-4. tree24 refuses it (circuit.stall, 622 steps, 30 stalls), tree22 refuses it (singular_restart), the published tree refuses it, and tree16 runs it in 60 steps. Seeds 5, 7, 9 and 18 also finish in tree16 (143 to 726 steps) and not in tree24. I did not compare tree16's voltages for these seeds with a second method.

The published tree refuses all but one of the 22, so this is a limit that the text should state, not a regression against it.

Checked without a defect of the change: capacitively coupled floating rectifiers (family 3, seeds 0 to 13). tree24 and tree22 take identical step counts and ledgers wherever both finish. No finished run of mine in tree24 showed a wrong result without a sign. Not judged: isolated flybacks (family 1), which finished within 5 s CPU in no tree, and family 2 with start="dc", where every tree reports circuit.no_dc for nearly all seeds. Not checked: supplies changing over one at a time (b), start times above 1 s in my own circuits, and the whole test suite.

## Tenth round: the step after a stall, supplies one at a time

### B-1 [should-fix] The creep limit of 3000 floors refuses a run that does have an end (tree22 and the published tree complete it), and the texts say such a run «has no end»

**Where:** tree24/lfphys/lfphys/theories/approx/circuits.py:229 (CREEP_SPAN = 3e3), 2131 (the check), 118-119 and 227-228 (the texts); tests/test_circuit_devices.py:1757-1758

/w/restart/many.py: 40 independent diodes (IS 1e-9, N 1.8, RS 0.05, CJO 0, TT 100 ns, spread over 1 %), each on its own 10 Ω from one ideal source that reverses +20 V -> -100 V at t0 = 1 s; reltol 1e-3, error_norm states. The recoveries end about 33 floors (3.3 ps) apart, each with its own single stall.
tree24: «circuit.stall the run creeps on at t = 1.00000002 s: 30 stalls within 9.94e-11 s», at t0 + 17.35 ns.
tree22: ran, 40 stalls, 465 steps, last diode at -100 V.
Published tree: ran (11 steps, no stall seen).
tree24 with the same circuit at t0 = 1 ms: ran, 40 stalls, 926 steps.
So the refusal depends on the start time, and the run it refuses ends after 10 more stalls. The module docstring says of a run within 3000 floors in 30 stalls «it has no end». The constant's comment reports only the author's 54-diode case with 1100 floors between stalls.
The other direction, for balance: with a spread of 0.4 % at 1 s, or 4 % at 10 s, tree22 refuses and tree24 runs (20 stalls). The change is therefore a trade, not a pure loss. The case is contrived: more than 30 junctions without CJO recovering within 0.3 ns at t = 1 s.

**Proposal:** Distance alone cannot separate the two cases: the comment gives 2 to 36 floors a stall for endless runs, and here it is 33. Let the count grow with the circuit, e.g. refuse after max(CREEP_STALLS, 2 × number of nonlinear elements) stalls within the span, since each junction ends its recovery about once. At the least, change the text to «is taken for one without an end; more than 30 separate recoveries within 3000 floors (0.3 ns at t = 1 s) are refused too, and run when the start time is nearer 0», and add this circuit to the comment.

**A second reader (confirmed, should-fix):** Reproduced with a copy of many.py (n 40, spread 0.01). At t0 = 1 s tree24 refuses: circuit.stall, 'the run creeps on at t = 1.00000002 s: 30 stalls within 9.94e-11 s', median gap 33.1 floors, 260 steps, last diode still at +0.205 V. tree22 runs the same circuit to its end (40 stalls, 465 steps, last diode at -100 V). The published tree also runs it (11 steps, no stall). tree24 runs it at t0 = 1 ms (40 stalls, 926 steps). So the refused run does end, and the module docstring (circuits.py:118-119, 'it has no end') is false for it. It is a new refusal against tree22 and against the published tree. The circuit is contrived: more than 30 junctions without CJO that finish recovering within 0.3 ns at t = 1 s. I therefore keep should-fix rather than error. I did not re-run the opposite cases (spread 0.4 % at 1 s, 4 % at 10 s). The proposal is sound: let the count grow with the number of nonlinear elements, or at least correct the text.

### B-2 [nit] The snubber test's first case at t = 1 s does not test the error its docstring names

**Where:** tree24/lfphys/tests/test_circuit_devices.py:1851-1858 (parameter [1e-10-0.001-1.0])

The docstring says «At t = 1 s the capacitor's inner node relaxes faster than the shortest step; the versions of the fix and the published engine ... 50 V at the edge instead of 33.3 V». For 100 pF and 1 mΩ the relaxation time is 1e-13 s, while hmin at 1 s is 1e-15 s, so the charge is held there. I ran the new test file on the older trees: this parameter passes on tree22, tree20 and the published tree. The other three ([1e-10-0.001-100.0], [1e-09-1e-06-1.0], [1e-09-1e-06-100.0]) fail on all of them with 50.0 V, as the text says.

**Proposal:** Say «at 1 s (1 nF, 1 µΩ) or 100 s (both)» and keep the 100 pF case at 1 s as a control, named as one, or drop it.

**A second reader (confirmed, nit):** I ran the new test file with -k snubber_takes on tree22 and on the published tree: 3 failed, 1 passed on each. The failing parameters are [1e-10-0.001-100.0], [1e-09-1e-06-1.0] and [1e-09-1e-06-100.0], all with 50.0 V. [1e-10-0.001-1.0] passes on both old trees; all four pass on tree24. The arithmetic agrees: 100 pF x 1 mOhm = 1e-13 s is far above hmin = 1e-15 s at t = 1 s, so the docstring's 'At t = 1 s the capacitor's inner node relaxes faster than the shortest step' is false for that parameter. I did not run tree20.

### B-3 [nit] The supplies' change-over is not «the first that violates its mode»: over goes before above, and that rule can cycle where the plain first-in-order rule cannot

**Where:** tree24/lfphys/lfphys/theories/approx/circuits.py:1187 and 1191; comment at 1156-1157

Line 1187 sets above = [] whenever any supply is over its limit, so line 1191 picks the first supply over its limit, not the first violating one. I simulated both rules on the linear complementarity problem behind this step (w = Mz + q, M symmetric positive definite).
/w/restart/lcpcyc2.py, random M = A·Aᵀ + d·I with 4 to 7 supplies: the code's rule came back to a set in 32 of 44,896 problems, although each has a solution. The rule «smallest index among all violations» (Murty's least-index rule) never did.
/w/restart/lcpcyc.py, lcpcyc2.py, lcpcyc3.py, matrices of resistive networks (star, mesh, supplies stacked along a tree, 2 to 7 supplies): no cycle in about 250,000 problems for either rule.
I found NO circuit that is refused because of this. It is a missing guarantee, not an observed failure.

**Proposal:** Compute above also when over is not empty and take the first element of limits that is in either. For a symmetric positive definite problem the change-over then provably ends, and the comment is true as written. Otherwise change the comment to «over its limit first, then above its voltage».

**A second reader (weaker, nit):** The code fact is right: line 1187 empties 'above' whenever 'over' is not empty, so a supply over its limit goes before an earlier one above its voltage. My own simulation of both rules on random symmetric positive definite problems with 3 to 6 supplies (/w/vrestart/cyc.py, 53,052 problems) gave 1 cycle for the code's rule and 0 for the least-index rule. The text part does not hold. The comment at 1155-1157 says only 'one changing over at a time ... a set that comes back has no end'. A search for 'first that', 'the first one' and 'in the circuit's order' in circuits.py finds nothing. The phrase 'the first that violates its mode' stands in the review's background, not in the tree, so no text of the change is wrong. What remains is a missing guarantee, seen only on abstract matrices. The other reviewer reports no circuit refused by it, and I met none. Taking the first of over + above is a cheap improvement, not a defect fix.

### B-4 [nit] «The next step tried is as long as that time» is not what the code does

**Where:** tree24/lfphys/lfphys/theories/approx/circuits.py:2104 against the last line of _stalled

Docstring: «The next step tried is as long as that time, and its error test leaves those charges out». Code: self.h = max(0.1 * (self._h_last or 0.0), stall). Whenever the last step was longer than 10 stall times (usual at small t) the next step is a tenth of the last one, not the stall's time.

**Proposal:** «The next step tried is at least as long as that time (a tenth of the last step where that is longer)».

**A second reader (weaker, nit):** The code does read self.h = max(0.1 * (self._h_last or 0.0), stall), so the docstring line 2104 'The next step tried is as long as that time' omits the maximum. The reviewer's claim that the other branch is 'usual at small t' is not supported by my count. For 12 diodes recovering one after another, 0.1*h_last was 1e-4 to 1e-3 of the stall's time at all 12 stalls at t0 = 1 ms and at all 12 at t0 = 1 s, because the steps have already shrunk before a stall (/w/vrestart/hl.py). In those runs the docstring is exact. The other branch needs a stall right after a long step. A half-sentence is enough: 'at least as long as that time'.

**Checked and found right:**

- HOW: all runs through rv10.sh, one container of mine at a time, on a loaded machine (load average 11 to 15), so the random samples are small. Scripts and outputs are in review10/w/restart.
- (1) RIGHT: the step after a stall. force.py forces a stall of 10, 1000 and 10^4 floors at 1 ns, 20 ns and 300 ns after an edge, then carries on and compares with the same circuit at t0 = 1 us, reltol 1e-6. Circuits: two capacitors joined by 1 mOhm or 0.1 mOhm with a slow group (the case asked for), a snubber with 1 nH ESL, a 5 nH / 10 nF filter. t0 = 1 s and 10 s.
- (1) Result: at 10 floors the deviation stays at that of the unforced run (2e-4 to 5e-4 of full scale), but for 1.5e-3 with the 1 nH ESL and with the filter, 1 ns after the edge at 10 s. At 1000 and 10^4 floors it grows to 1e-2 up to 5e-1, mostly right at the stall, because the re-initialisation itself moves the charges by 0.1 to 10 ns. Where I ran both trees (group, esl, lc) the largest deviations of tree24 and tree22 agree to within a few per cent, so the new exclusion in the error test lets no additional error through there. The filter at 10 s was run in tree22 only.
- (1) Natural stalls: random bridges (held/d1.py builder, seeds 9000 to 9024) in tree24 and tree22. 20 ran in both, 2 were cut off in both, and 3 that tree22 refused ran or were still running in tree24. None that tree22 completed was refused or cut off in tree24. Values were checked against the t0 = 1 us reference for 9 seeds only; none was more than 100 reltol off.
- (1) Seen, not reported as a finding: seed 9019 (t0 = 10 s, reltol 1e-6, norm all), which tree22 refuses after 6 steps, goes on in tree24 with steps near 1e-14 s: 14,749 steps and 17 stalls for the first 0.2 ns of 5 us in 25 s of CPU, not finished. This is the floating-point edge the task calls a limit, and the module docstring says that very many short steps that pass are not refused.
- (2) RIGHT: supplies one at a time. perm.py: 3 to 5 limited ideal supplies as star, mesh and stacked chains, sources stepping up, load and cross switches, t0 = 0, 1 ms and 1 s, each circuit with its elements in three orders. 16 circuits of the final version (seeds 9200 to 9215) all ran, agreed between the orders to better than 10 mV, and after every re-initialisation no supply stood above its limit or its voltage, nor below both.
- (2) In earlier versions of that script the refusals were circuit.loop_of_sources (ideal capacitors in a loop with the supplies) and circuit.singular_restart (I take these for my supplies that stepped down onto a charge; they went away when I removed the downward steps). Both came out the same in every order.
- (2) rnd.py seeds 9000 to 9047 in tree24: 43 ok, 1 cut off by the 8 s limit (reltol 1e-6, norm all, no stall), 2 skipped, 1 where only ref.py failed, 1 OFF (9028). For 9028 ref.py is the wrong one: the ideal run agrees with r_out = 1e-5 Ohm to 0.4 mV and with the reversed element order to 2e-8 V. supplies/lcp.py itself was not run; perm.py is a wider variant of it.
- (3) RIGHT as far as sampled: earlier/rc.py families 0 to 3 from seed 9000, tree24 against tree22: 34 circuits compared, none newly refused, none with different values. One (family 2, seed 9000) hit the 6 s limit in tree24 at 89 % of the run and finished in tree22 with a similar number of steps, which I take for machine load.
- (4) Tests: test_supplies_go_to_their_limits_and_back_one_at_a_time is refused by tree22 (circuit.no_convergence) and passes on the published tree, as its text says. The bridge test fails in 4 of 9 cases on tree22 («no equation fixes n, Co.m, D3.j, a» and stalls at 10 s), in 5 of 9 on tree20 and in 7 of 9 on the published tree («refuses most of these at any time» is true). The creep test fails on tree20. All 15 selected new tests pass on tree24.
- (4) Texts read against the code and found right, apart from the findings: 10 time floors with hmin as the lower bound, the sequence 100, 1000, 10^4 and the refusal of the fifth, the error test leaving out algebraic unknowns and fast charges until a step spans 1e-13 t, 3000 floors in the last 30 stalls. The Russian catalogue has the new creep message.
- NOT CHECKED: rc.py on the published tree; earlier/rnd_stall.py and real36.py; MOSFET body-diode recoveries on their own; forced stalls at t0 = 1 us and 1 ms; the 10 mF -> 0.1 mF replacement and the docstring's claim about 1 mF or more at an ideal junction; the numbers 7.94, -13.9 and 12.14 V in the high-side switch test's docstring; the figures «2 to 36 floors a stall» and «54 diodes ... 1100 apart»; the full test suite; part (a) beyond reading it.

**The second reader's own finds:**

- [nit, at most should-fix; NOT a regression: tree22 and tree16 do the same, and the published tree refuses more of these cases with circuit.stall] Transient._impulses (tree24/lfphys/lfphys/theories/approx/circuits.py) takes a time «snap» for a jump of an ideal source and refuses with a false reason. When a stop lies within the floor 1e-13*t, advance() moves self.t to it without a step, so the node of an ideal source with a finite slope still stands at w(earlier t). If a re-initialisation follows at that time (a breakpoint or a stall), shift() gives a jump of slope*dt. _impulses allows only 1e-9*C*V plus small terms, and raises circuit.singular_restart «no equation fixes S.i (an index-2 structure: inductors in series ..., or an ideal voltage source across capacitances only)». Nothing is singular there and the source does not jump. Evidence (/w/vrestart/snap2.py, snap3.py): half bridge of two IPP60R180P7 directly on an ideal bus that ramps 0 -> 325 V, 100 Ohm load, upper gate edge at tb in the middle of the ramp, reltol 1e-4, error_norm states, one sample point (t_points) d floors before tb. tb = 1 s, rise 1 us: runs at d = 0 and 0.003, refused at d = 0.03, 0.1, 0.3, 0.5 and 0.9. Rise 50 ns: refused from d = 0.1 at tb = 1 s and 10 ms, and at d = 0.9 at tb = 1 ms. With a bus 150 V + 100 V sin at 100 kHz, refused at tb = 1 s, d = 0.5. With another switch's breakpoint at tb - 0.9 floors instead of a sample point (rise 50 ns) it is refused at 1 s, 10 ms and 1 ms. tree22 and tree16 refuse the same two of the 36 cases of snap2.py as tree24. The same thing in the middle of a run at a stall: seed 1024 of /w/vrestart/net.py at t0 = 10 s, where dbg.py shows S's node at 313.2666 V while w(t) = 312.0012 V, 0.97 ps apart. The coincidence is rare: rounding of the times alone, about 0.003 floors, ran in every case tried. Proposed fix: in _impulses add to `small` the charge C*|dV/dt|*_t_floor(t) of each source (sn.sources' e.w.slope is already used in _source_currents), or take the source's jump against its value at the time before the snap.

## Eleventh round: the five edits after the tenth

### C-1 [error] A real jump of an ideal source with charge on its node is no longer refused when it lies inside the time floor: it runs with an energy balance off by 100 %

**Where:** tree25/lfphys/lfphys/theories/approx/circuits.py:1413-1417 (_impulses)

Script /w/last/ramp.py: ideal source 0 -> 24 V on node a, a junction with CJO = 1 uF there, 1 kOhm load, t = 1 s (time floor 1e-13 s), reltol 1e-5. (a) Step(1.0, 0, 24, rise=5e-14): tree24 refuses (circuit.singular_restart, 'no equation fixes S.i'); tree25 runs, v(a) = 24 V, largest reported source current 0.024 A, energy()['relative'] = 1. (b) A user waveform that gives values only (ignores `left`, has no break) with a gate's edge at the jump: tree24 refuses, tree25 runs with energy relative 1. (c) The same waveform with next_break but without a left limit: tree24 refuses, tree25 runs with energy relative 1. Cause: |value(t, left=True) - value(t - floor)| is then the whole 24 V, so `small` becomes 24 V x C and the impulse passes. The charge C dV the source gives stands in no current and not in the ledger. The inputs are contrived (a ramp shorter than 1e-13 s, or a waveform that breaks the `left` interface), and the published tree refuses all these circuits earlier, at t0. It is still a refusal by name in tree24 that became a silent wrong balance. Still refused by name in tree25: a jump with rise 0, a jump 5e-14 s before or after a gate's edge, a waveform with a correct left limit, t = 0, t0 < 0, and PWM at its own edge.

**Proposal:** Bound the allowance: it is meant for the microvolts a slow source moves in the floor. For example min(abs(dw), NODE_ROUNDING) per source (10 mV; the bus of the new test needs 16-33 uV), so that a movement of volts is refused as before. Better still, count only the time really skipped: remember the time from which `advance` moved without a step, use it in place of t - floor, and keep the bound. Add the ramp of 5e-14 s and the values-only waveform as tests of the refusal.

**A second reader (confirmed, error (contrived inputs; should-fix is defensible)):** Reproduced with /w/vlast/ramp.py and f0.py. Step(1.0,0,24,rise=5e-14), the values-only waveform with a gate's edge at the jump, and the waveform with next_break but no left limit are all refused in tree24 (circuit.singular_restart). In tree25 they run: v(a) = 24 V, max |i_S| 0.024 A, energy relative 1. The jump with rise 0 and the correct left limit stay refused. It also happens at a less absurd rise: 0.5 ns at t = 1e4 s is refused in tree24 and runs in tree25 with energy relative 1. A rise of 1 ns at 1e4 s, or 0.1 ns at 1e3 s, is refused as a stall in both trees. The published tree refuses all of these at t0. The wrong balance is visible in energy()['relative'], but nothing refuses the run. Note on the proposal: a fixed bound of 10 mV would again refuse the legitimate 325 V/us bus of the new test at t = 1000 s, where the floor is 1e-10 s and the bus moves 32 mV (computed, not run). The bound should allow for that, or that limit should be stated.

### C-2 [should-fix] The creep rule raises the number of stalls with the elements but not the span: circuits with many nonlinear elements are no longer refused

**Where:** tree25/lfphys/lfphys/theories/approx/circuits.py:2142-2147 (_stalled), comment 230-234

With n = 2 x elements stalls required inside a fixed 3000 floors, a run that gains g floors a stall is refused only if 2 x elements x g <= 3000. The comment itself says such runs gain '2 to 36 floors a stall', so from 42 elements on a run at 36 floors is never refused. Direct calls of _stalled (/w/last/syn.py, up to 2000 stalls): at 36 floors apart tree24 refuses after 30 stalls for every size; tree25 after 84 stalls is 'not refused in 2000 stalls' for 42, 45, 60 and 100 elements. At 50 floors apart this begins at 31 elements, at 20 floors apart by 100 elements. The upper figure 36 is also too low: the docstring's own half bridge (24 V, 1 uF, rails by 1 kOhm) gained 2.64e-17 s in 30 stalls at a floor of 1.7e-20 s, 52 floors a stall. In a real run, that half bridge with 40 idle 1N4007 beside it (42 nonlinear elements) was refused by tree24 after 30 stalls at 1.4e-17 s; tree25 was past 42 stalls at 4.4e-16 s of 1.7e-5 s when I cut it after 24 s of CPU, so its end was not seen. Small circuits (15 elements or fewer) behave exactly as in tree24.

**Proposal:** Scale the span with the count, i.e. compare the gain per stall: `moved <= CREEP_SPAN * n / CREEP_STALLS * floor` (100 floors a stall). The 40 diodes 33 floors apart still pass, because they end at about 40 stalls and 80 are needed. Correct '2 to 36' in the comment to what is measured, and add a case with 45 or more elements to test_a_run_that_creeps_on_is_refused.

**A second reader (weaker, nit):** The arithmetic of the rule is confirmed by direct calls (/w/vlast/syn.py). In tree25, 42 or more elements at 36 floors a stall, 31 or more at 50, and 100 at 20 are not refused in 2000 stalls; tree24 refuses all of them after 30. The comment's '2 to 36 floors a stall' is also wrong: the docstring's own half bridge gained 1552 floors in 30 stalls, about 52 a stall. But the finding's only real run does not support 'no longer refused'. I let that half bridge with 40 idle 1N4007 (42 nonlinear, /w/vlast/idle3.py) go on past the reviewer's cut. tree25 refuses it by name (circuit.stall, five stalls at one time) after 69 stalls at t = 1.058e-15 s of 1.7e-5 s. A variant with the 40 diodes tied to the ground is refused after 78 stalls at 1.08e-15 s, and one with 100 idle diodes after 23 stalls at 1.35e-15 s. The stalls also do not stay 36 floors apart; later ones are thousands of floors apart. No real circuit was shown that escapes the refusal. Scaling the span with the count is still a cheap, sensible correction, and the comment's figure should be corrected.

### C-3 [should-fix] The docstring's remedy 'or tied to it by some ohms, such a circuit runs' is false for the half bridge it names

**Where:** tree25/lfphys/lfphys/theories/approx/circuits.py:112-113 (module docstring, Breakpoints)

The half bridge of vsplit/hb.py (24 V, 1 uF, 100 kHz, IPP60R180P7, LC output, start 'zero', to 1.7 periods) in tree25, scripts /w/last/doc.py and ohms.py. With its lower rail on the ground it runs (781 steps, no stall). With the lower rail tied to the ground by 1, 3, 5 or 10 Ohm at reltol 1e-3 it is refused as circuit.stall at t = 1.0118e-5 s, the second period. At 10 Ohm it is also refused at reltol 1e-4, with error_norm 'all' (at 1.0100e-5 s), and with the IPA60R280CFD7. At 0.1 Ohm it had 104 stalls at 1.5e-5 s when cut after 12 s. Only 10 Ohm on both rails ran. The rectifier does run with 10 Ohm (reltol 1e-6). The other statements I ran hold: the 1 kOhm half bridge is refused as a stall, and the rectifier runs at reltol 1e-4.

**Proposal:** Say only what holds, e.g. 'with one of its nodes on the ground such a circuit runs; a tie of some ohms is enough for the rectifier, not for the half bridge (refused at 1 to 10 Ohm from its lower rail)'. The advice in the error message ('put one of its nodes on the ground') is right and can stay.

**A second reader (confirmed, should-fix):** Reproduced in tree25 (/w/vlast/ohms2.py). With the lower rail on the ground the half bridge runs (781 steps, no stall). With only the lower rail tied by 1, 3, 5 or 10 Ohm at reltol 1e-3, and by 10 Ohm at 1e-4, it is refused as circuit.stall at t = 1.0118e-5 s. The docstring's sentence ('with one of its nodes on the ground, or tied to it by some ohms, such a circuit runs') describes exactly this one-node tie, so it is false for the half bridge it names. Two details of the evidence need correcting. 'Only 10 Ohm on both rails ran' is not so: 1, 3 and 10 Ohm on both rails all run without a stall at 1e-3, and 10 Ohm also at 1e-4. And 0.1 Ohm on the lower rail alone does finish (813 steps, 104 stalls, energy relative 4.9e-4). The text should say: one node on the ground runs; both rails tied by 1 to 10 Ohm run; one rail tied by 1 to 10 Ohm is refused.

### C-4 [should-fix] The refusal that the docstring's first isolated circuit really gets does not name the isolated circuit

**Where:** tree25/lfphys/lfphys/theories/approx/circuits.py:2146-2147; tree25/lfphys/lfphys/locales/ru.json:2412

The hint was added only to _no_way_on (five stalls at one time). The half bridge on 24 V with 1 uF and 1 kOhm at both rails is refused by the other branch: 'the run creeps on at t = 2.63839472e-17 s: 30 stalls within 2.64e-17 s', with no hint. The earlier random isolated circuits of family 2 (vsplit/i24_2.json, tree24, same branch) show the same: 8 of their 12 circuit.stall refusals are this creeping message.

**Proposal:** Give the creeping message the same half sentence ('... e.g. a circuit that hangs on the ground by a large resistance only: put one of its nodes on the ground') and translate it in ru.json.

**A second reader (confirmed, should-fix (minor: a missing hint, not a wrong number)):** Reproduced: the half bridge with 1 kOhm at both rails gets 'the run creeps on at t = 2.63839472e-17 s: 30 stalls within 2.64e-17 s', without the hint. The hint stands only in _no_way_on (circuits.py:2099-2105). ru.json:2412 has no hint either. In vsplit/i24_2.json, 8 of the 12 circuit.stall refusals are the creeping message, as stated. So the docstring's first named example does not get the advice the change was meant to give.

### C-5 [nit] The new test's docstring says 1.35 A were missing; on tree24 it is 1.24 A

**Where:** tree25/lfphys/tests/test_circuit_devices.py:1896

test_a_junctions_displacement_current_at_an_edge_is_kept run against tree24 fails with 'assert np.float64(1.2367276259033018) < (1e-09 * np.float64(5.48973253796948))': the largest |f + q'| in this circuit is 1.24 A.

**Proposal:** Write 1.24 A, or give the circuit and setting from which 1.35 A came.

**A second reader (confirmed, nit):** I ran the test's circuit in tree24 (/w/vlast/kcl.py): max |f + q'| = 1.23673 A, in the row of the diode's inner node D.j, the same at reltol 1e-6, 1e-4 and 1e-3. In tree22 it is 0 and in tree25 8.9e-16. So 1.35 A is not the number this circuit gives on the version concerned; 1.24 A is.

### C-6 [nit] Russian wording of the new hint

**Where:** tree25/lfphys/lfphys/locales/ru.json:1801

The line reads «или схема связана с землёй только большим сопротивлением: заземлите один из её узлов». The meaning is right and the key agrees with the source string, but in Russian a circuit is connected «через сопротивление», not «сопротивлением».

**Proposal:** «или схема связана с землёй только через большое сопротивление: заземлите один из её узлов».

**A second reader (confirmed, nit):** The line reads as quoted. The instrumental «связана ... сопротивлением» is understandable and not a grammatical error, but «связана с землёй только через большое сопротивление» is the usual wording and reads better. Style only.

**Checked and found right:**

- Read: the three diffs, and in tree25 _reinit, _consistent, _sizes, _spans, _gone, _supernodes, _impulses, _source_currents, _next_stop, advance, _stalled, the waveform classes and VSource.
- New and changed tests: all 7 cases pass in tree25. On tree24 the displacement-current test, the bus test with before=0.5 and the 40-diode test fail, as their texts say; before=0.0 passes there and is a control. The three snubber cases give 50 V for 33.3 V on both the published tree and tree22, as their text says.
- Edit 1 (_gone), by reading: the rate of a charge kept as growing is bounded by (1 + volts)/span, and C >= 1e-12 span G keeps out capacitances such as 1e-250 F, so I see no way to a rate of 1e250. By running: split/edge.py for lift, lift2, serC, serC2, snub, snubD, snubD2 and hs12 at t0 = 0 and 1 s gives the same printed lines in tree24 and tree25 (Kirchhoff's law and the distance from the integrator). clamp and hb found no DC state in that script, in both trees. I did not test a stall specifically for this edit.
- Edit 2 (least index): random circuits of 2-3 limited ideal supplies on nodes joined by junction charges, stepping together with switches, every order of adding them, against r_out = 1e-4 Ohm (/w/last/sup.py, sup2.py). Upward steps: 79 circuits in tree25 and 101 in tree24, all ran, no dependence on the order above 1 mV, none beyond a limit or a voltage, none off the reference by more than 20 mV (one reference was too slow to compare). With downward steps: 32 of 95 refused in tree25, in every order; the first three of each kind are the same circuits as in tree24, and those I looked at contain a supply that would have to sink charge. I found no cycle and no refusal new against tree24. By reading, `above` is now also judged in a state where another supply still gives an impulse; I found no case where that harms.
- Edit 3: circuits of 15 nonlinear elements or fewer are refused exactly as in tree24 (30 stalls). The 40 recovering diodes run.
- Edit 4: a limited supply goes to its limit correctly in tree25, with the same numbers as tree24, for a jump, a ramp of 5e-14 s, a table ramp, a jump 5e-14 s before a gate's edge, values-only waveforms, t = 0 and PWM. Ramps of 5e-13 s at 1 s and 1e-12 s at 10 s are refused in both trees.
- Docstring statements run: the half bridge with 1 kOhm (refused as a stall, holds); the isolated rectifier with 1 uF and 10 MOhm at reltol 1e-4 (runs, holds). At reltol 1e-6 it had no end in 3744 steps at t0 = 0 (cut, steps of about 1e-17 s) and was refused as creeping at t0 = 1 s in my version of the circuit; the text does not give its circuit fully, so I do not count this as a finding.
- NOT checked: the bank of 1 mF at 400 V with 10 MOhm; the statement on 1 mF at a junction without RS and CJO (30000 steps); 15000 steps of the rectifier; the rest of the test suite; circuits with inductors or coupled windings for edits 1 and 4; hysteretic elements, periodic(), and grid or h_fixed runs; the energy of the runs in the supplies' random test.
- Every run was in Docker through rv11.sh, one container at a time; none of mine is left running. My scripts are in review11/w/last (ramp.py, syn.py, idle.py, doc.py, ohms.py, sup.py, sup2.py).

**The second reader's own finds:**

- should-fix (regression against tree24): _impulses now evaluates every ideal source before the run's start. circuits.py:1416-1417 calls e.w.value(self.t - floor); at the first re-initialisation self.t = t0, so a user waveform defined only from t0 on is asked for t < t0. Evidence: /w/vlast/f0.py, ideal source on a node with a junction (CJO = 1 uF), 1 kOhm, t0 = 0. A Waveform with value = 5*math.sqrt(t/1e-6): tree24 runs (v = 5 V, energy relative 1.1e-3, start 'dc' and 'zero'); tree25 stops with a bare 'ValueError: math domain error', without a code. A record that raises before its first time: tree24 runs from 'dc' (energy relative 2.5e-6); tree25 raises the waveform's own ValueError. The Waveform docstring does not require values before the run's start. (The published tree refuses these circuits at t0.) Fix: take t0 = max(self.t - floor, the run's start), i.e. no allowance at the first re-initialisation; or count only the time really skipped by `advance`, which is zero there.
- should-fix, same line: a source value that is not finite just before the run's start switches the impulse check off without a word. `small` becomes NaN, and `np.abs(given) > small` is then False for every source. Evidence: /w/vlast/nan.py, waveform 24 V + 5 V*np.sqrt(t/1e-6) (NaN for t < 0) on the same circuit, start='zero'. tree24 refuses the 24 V jump from rest (circuit.singular_restart, no equation fixes S.i), as both trees do for a DC 24 V source. tree25 runs, with v(a) = 24 V at the first point and energy()['relative'] = 1e-4, so here the balance does not show the missing charge either. Fix: as above (never evaluate before the run's start), and treat a non-finite allowance as 0.

## Twelfth round: the edits after the eleventh

Review of tree25 → tree26 (`circuits.py`, `test_circuit_devices.py`, `ru.json`).

**Verdict:** no error in the new lines. One should-fix sits in the block that opens `advance`, which the diff edits; the bug itself is older. The three nits need only a comment, or nothing. My scripts are in `review12/w/r12/`.

### Findings

**D-1. should-fix (older than the diff: tree24 gives the same in all four cases below). `Transient.advance`, opening block `if 0.0 < t_until - self.t <= self._t_floor(t_until): self._move_to(t_until)` (~l. 2001–2005).**

This move does not check whether a breakpoint, a user event or a reported time lies between `self.t` and `t_until`. An ordinary step then follows, and `_accept` clears `_moved_from` before `_impulses` has ever looked at it. It is the only path I found on which the movement is lost.

Evidence: `python r12/b1.py` on tree24 and tree26. The source jumps 24 V at t = 1 across a 1 µF junction, with `advance(1-5e-14); advance(1+1e-14); run()`.

| Case | Result in tree26 |
|---|---|
| `error_norm="states"` | `ran va 24 event at 1.0 fired 0 … E 0.591`: the jump goes through with a wrong energy |
| `"all"` | refused, but only through a stall (tree25 let it through with E 1, `a2.py`) |
| Plain RC circuit with an event at 1.0 | `event fired 0`: the user's action is lost without a word |
| `t_points=[p, …]`, `advance(p-5e-14); advance(p)` | `reported 1 of 2 points` |

How contrived: two successive `t_until` values must lie within 1e-13·t of each other, with the event or point between them or at the second. Ordinary frames do not do this.

Smallest fix: delete the opening block. The loop below already moves to each stop within the floor, in order, and records, acts and restarts there.
- I tried this by monkeypatch (`r12/noopen.py`). The two 24 V cases are refused at t = 1, the event fires once, and 2 of 2 points are reported.
- With the patch, subsets of the tests chosen by name pass: 8 in `test_circuits.py`, 25 in `test_tline.py` and `test_circuit_devices.py`. I did not run the full suite with it.

**D-2. nit. `_impulses`, the bound `np.fmax(self.reltol·|v|, NODE_ROUNDING)`: a real jump below 10 mV still goes through with its energy missing.**

| Jump (values only, at a gate's edge) | tree24 | tree25 | tree26 |
|---|---|---|---|
| 9 mV on 1 mF | refused | E 0.764 | E 0.764 |
| 5 mV on 1 F | refused | E 0.999 | E 0.999 |
| 9 mV on 1 µF | refused | E 0.0017 | E 0.0017 |

(`r12/a1.py`.) It is contrived: a millivolt-level ideal source directly across a very large nonlinear capacitance, within 1e-13·t of another stop. `energy()["relative"]` does show it. No code change is needed; one clause in the comment would make it honest ("a real jump below that goes through, its charge missing in the energy").

**D-3. nit. Same place, the comment "up to the run's tolerance of its voltage, or 10 mV" is not exact.**

The allowance is `moved.sum() * C.sum(axis=1)`: a row sum of |∂q/∂x|, with the movement summed over all sources. For a capacitance between two nodes that both hang on sources, the limit is therefore 20 mV.

Evidence, `r12/e1.py` on tree26:
- Junction to ground: 9.9 mV runs, 10.5 mV is refused.
- Junction between two source nodes: 10.5, 15 and 19 mV run (E 0.8–0.94), 21 mV is refused.

Fix: say "about", or "(twice that for a capacitance between two such nodes)".

**D-4. nit. The bound refuses legitimate very fast ramps that tree25 ran (tree24 refused them too).**

Evidence, `r12/a1.py`:
- 400 V in 1 ns at t = 1 s, gate's edge 9e-14 s after the corner: tree25 runs with E 4e-6, tree26 gives `circuit.singular_restart`.
- 400 V in 10 ns at t = 10 s, edge 5e-13 s after: the same, at `reltol` 1e-6 and at 1e-4.
- 400 V in 10 ns at t = 1 s runs.

It needs more than about 100 V/ns at 1 s (10 V/ns at 10 s) and two edges that differ by much more than rounding but less than the floor. Edges that differ by rounding only move the source by under 1 mV by my estimate. No change needed; the comment already says "more is a jump".

### Checked and found right

**`_moved_from`**
- Cleared only by a successful `_reinit` and by `_accept`. It is kept when `_impulses` asks for the supply's limit and the loop repeats, and when `_reinit` raises.
- Several moves in a row keep the first time. Three moves of 5e-14 then `act`, and five reported points 5e-14 apart before a gate's edge, both run in tree26; tree25 refused both.
- 1000 such moves (16 mV of ramp) are refused, as in tree24 and tree25.
- Move to `t_until`, then pickle, then `act`, then run: right, and `_moved_from` survives the pickle. The class default covers older pickles.
- A stall after a move uses the right time.
- The second `_reinit` of `_restart` starts from a state already at the sources' present values (by reading).
- Event location does not touch the run's time. `periodic()` makes new `Transient` objects, and `LineTransient` adds nothing here (all by reading).
- I found no case where a stale value changes a result.

**Bound**
- `vlast/ramp.py` on tree26: all 24 V jumps on ideal sources are refused, including rise 5e-14, a table and "values only". With a 1 A limit all run with E < 0.005, except rises of 5e-13 s at 1 s and 1e-12 s at 10 s, which are refused with `circuit.no_convergence`. I did not run this script on tree25.
- A ramp plus a real jump on two sources in series is refused; tree25 ran it with E 0.014.
- A limited supply that ramps, and my own periodic trapezoid at 1 ms and at 1 s, run as in tree25.
- `vlast/nan.py`: a NaN before the start no longer switches the check off.

**Creep rule**
- Nothing changes up to 15 nonlinear elements.
- Above that, a false refusal needs more than 2 stalls per element within 100 floors each. I could not build one: 40 diodes recovering one after another gave at most one stall each, and square waves at t0 = 1000 s gave 4 stalls in all.
- The half bridge with 20 and with 38 idle diodes ends the same in both trees. With 40, both were still running at my 24 s limit (63 stalls in tree25, 67 in tree26), so I have no real circuit that shows the new rule catching a run. Only the synthetic test does.

**Texts**
- Half bridge ties (`vlast/ohms2.py`): both rails by 1, 5 or 10 Ω run; the lower one alone by 1, 5 or 10 Ω is refused as a stall; one rail on the ground runs. The docstring is true.
- "1.24 A": tree24 gives 1.2367 A on that test's circuit.
- "2 to 52 floors a stall": the 1 kΩ half bridge gives about 52, which confirms the upper end only.
- "16 µV" is right. Every message in `circuits.py` has its Russian text, and the Russian of the two changed messages is right.

**New tests**
- The selected new and neighbouring tests pass on tree26 (8 passed).
- On tree25 exactly the expected five fail: the creep test, "5e-14 s", "values only", and both √t cases. "The start of a ramp" passes on tree25 too, as its docstring implies.

### Not checked

- The full test suite.
- The docstring's figures for the 1 mF / 400 V bank and the isolated rectifier (unchanged by the diff).
- The lower end, "2 floors a stall".
- `periodic()` and transmission lines by running them against this change.
- A move within the floor under `h_fixed` or `grid`.
- An action that replaces a ramping source by a constant right after a move is refused in tree25 and tree26 alike. I did not pursue it: very contrived.

None of my containers is left running, and I changed nothing outside `review12/w`.
