# Internal review: EX3, the circuits part (commit 7eaa6d6 against 9f60408)

**Status: awaiting processing.** The reviewer does not process this review (`reviews/README.md`, `AGENTS.md` §3 rule 6).

**Scope.** Only what is new in `git diff 9f60408 7eaa6d6` for:
- the engine: `theories/approx/circuits.py`, `circuits_elements.py`, `theories/models/circuit_devices.py`,
  `instruments_electric.py`, `free_electrons.py`, the `core.data` additions (copper, its Hall coefficient, tungsten,
  N87), the new codes in `lfphys/codes.py`, and their tests;
- the framework F-S: `player/js/schematic.js`, `scope.js`, the toy `s96_circuit_toy`;
- the worlds `s26_lamp_circuit`, `s32_ac_filter`, `u45_power_electronics`, `u46_electrons_in_wire`.

Lines, transmission lines, FDTD, thin wires, r14 and the lenses are outside this scope.

**Who did what.** This is one internal review, done by a reviewing session and two sub-agents of that session:
- the engine part (`engine/`) by the session itself;
- the school part (`school/`: F-S, s26, s32) and the university part (`university/`: u45, u46) by the two sub-agents.

The session spot-checked these sub-agent findings against the code: S1, S3, U2 (viz.py:60, 697–698) and U3
(viz.py:793–800). It also re-ran U4's device-level leg (`engine/e08_tellegen_recovery.py`). The other S and U findings
are reported as the sub-agents measured them, with their scripts and outputs.

**Environment.**
- Docker image `lfphys-viz` with `--memory 6g --cpus 4`, `LFPHYS_NO_GPU=1`, run as the user. The repository is mounted
  at `/lf`. Containers are named `lf-ex3-rvc-<n>`, and `drun.sh` is the wrapper.
- Node checks ran in `mcr.microsoft.com/playwright:v1.58.2-jammy`.
- The host CPU has AVX2 and no AVX-512. numpy is 2.4.6.
- The engine's suites pass on this host: 224 tests for circuits, circuits_ac, devices, instruments, free electrons,
  electric data and codes (`engine/e11_engine_tests.txt`). The worlds' tests pass too: s26/s32/toy 78
  (`school/run_world_tests.txt`) and u45/u46 41 (`university/tests_u45_u46.txt`).

**External sources read for this review** (no personal identifier in any request):
- Vishay's `1n4007.txt`. Its sha256 prefix `00aa704a24609b18` is the one the code cites, and every parameter is quoted
  exactly.
- Infineon AN201709 rev. 1.1. Its sha256 prefix `ede1029d2cf3bfd9` is the one the code cites (read by the university
  sub-agent).
- Not obtained: Cheng et al., JOSA B 4, 351 (1987), on tungsten's emittance at 300–1000 K. The download timed out, as it
  did for the design.

Severity follows `reviews/README.md`: error / should-fix / nit. Every number below comes from a script in this folder
and its output.

---

## Summary

| ID | sev. | one line |
|---|---|---|
| E1 | error | `error_norm="states"` steps over a diode's whole conduction intervals when no reported time bounds the step. A half-wave rectifier ends 1.4 V low after 4 periods, and Tellegen's residual and the energy ledger both pass. |
| E2 | should-fix | Tellegen's residual and the energy ledger are identities of the discrete equations. They cannot detect a wrong element law (nor E1), yet the worlds show them as physics checks. The diodes, MOSFETs and ferrite cores are left out of the ledger. |
| E3 | should-fix | The ledger's `relative` reads 1.000 for every lossless circuit, whatever the accuracy. An ideal LC tank keeps its energy to 7.5·10⁻⁵ and is reported 100 % off. |
| E4 | should-fix | `reltol` is a per-step tolerance. Over 20 periods of an RLC the global error is 18–3900 × reltol. u45 states «the waveforms to about 0.1 %» at reltol 10⁻³, where an RLC is 1.8 % off. |
| E5 | should-fix | A stall re-initialisation leaves a step with Tellegen's residual 0.50–0.91. The same body-diode recovery is refused with `error_norm="all"`. u45 hides the spike with a median, and the "engine item for STATUS" its text promises is not in STATUS. |
| E6 | should-fix | The filament's ABOUT says the emittance extrapolated below 2300 K «matters only when the filament cools». In fact it sets the steady T and R = U/I at s26's low voltages: 4.07 → 5.59 Ω at 0.25 V when ε is quartered. Radiation is also 22 % of the balance at 20 ms of the warm-up. |
| E7 | should-fix | `DeviceElement` inherits the default `links()`, so a transformer device's isolated secondary or a MOSFET's open gate counts as DC-connected. The refusal is then the generic `circuit.no_dc`, not `circuit.floating_node` naming the nodes. |
| E8 | nit | STATUS V55 (ai) cites a test «bit-identical (a 20 000-point sweep to 0 ulp)» that is not in the repository. The equality is host-dependent, because numpy's SIMD exp/pow differ from libm's. |
| E9 | nit | Two magnetics nits: N87 at 25 °C continues past the drawn curve with a ×14 slope kink in F(Φ); the transformer's `saturated` flag toggles wrongly; and every saturation entry restarts the run. |
| E10 | nit | The meter fuse "never clears" between 0.44 and 1.235 A (100–280 % of its rating). The curve's end is an absence of data, not a fact about the fuse. |
| E11 | nit | In `_locate`, a second `_NoConvergence` escapes `advance` as an internal exception, not a coded refusal. |
| S1 | nit | s26's «cold filament's resistance» check is an identity (R_cold against R_hot/ratio, with ratio := R_hot/R_cold). It is shown as info. |
| S2 | should-fix | s26's refusal says the 0.44 A fuse «clears never … carries [1.235 A] indefinitely». The sheet only stops at 1.235 A. |
| S3 | should-fix | s32 Lab part 2 lists the closed-form τ and the final voltage among the bench's readouts. |
| S4 | should-fix | s32's AC rectifiers carry only balance checks. Three physics mutations keep every check green, and `Rectifier.charge_balance` is never called. |
| S5 | nit / should-fix | s32's ways 1 and 3: their explanations are incomplete, and the leakage inductance's effect goes unstated. |
| S6 | nit | s26's steady-state clock ignores the series resistance, which leaves a thin margin. |
| S7 | nit | s26 README §6 is stale (S32 and r14 «planned»). |
| S8 | nit | `schematic.js:383`: the accessible list names internal points. |
| S9 | nit | ResizeObservers are never disconnected (`scope.js:99`, `schematic.js:308, 580`). |
| U1 | error | u45 has no clamp diodes, so an undamped 4.7–4.9 MHz ringing sets the transition currents. The SR drain reaches 127–179 V on an 80 V part, and the fast states are outside the steady-state test. |
| U2 | error | u45's «58 %» leading-leg threshold is an artefact of its ZVS criterion (V_DS ≤ 4 V at the gate command). It is not AN201709's criterion. |
| U3 | should-fix | The `zvs_energy` text prints twice the energies it names. |
| U4 | error | «No shoot-through at dead time 0» (STATUS V55 (d), tagged [error in earlier] against the design) comes from the switch-level gate. The device-level MOSFET gives 26.6 A through both channels. |
| U5 | should-fix | Choke 3.09 vs 2.05 µH: the arithmetic is right, but Fig. 22's own core data differ from the bench's. It is unrelated to (b). |
| U6 | should-fix | The transitions' Tellegen tolerance is 3 %, beside turn-on energies of 0.13–0.46 µJ, and there is no ledger on e_on. |
| U7 | nit | DCR «1–10» (resonant inductor + primary) is read as 2–10 in the README, `xfmr.py` and Lab part 1. |
| U8 | should-fix | The efficiency note omits the module's and the choke's printed losses. |
| U9 | should-fix | u46's «each electron moves at the Fermi speed between collisions» is not stated as a simplification. |

The two hypotheses I was asked to examine critically:
- **V55 (b), the 58 % against about 90 %:** not a property of the converter. The figure follows from the bench's ZVS
  criterion (U2) and from an undamped ringing that the board's clamp diodes would remove (U1). It should not stand as a
  finding until both are fixed.
- **V55 (c), 3.09 against 2.05 µH:** the bench's arithmetic is correct (36 × 85.8 nH at 402 A·T). The discrepancy may
  lie in the core data. AN201709's Fig. 22 prints its own core area and path length, which differ from the bench's
  (U5). Keep it a hypothesis, and drop any link between it and (b).

---

## Engine

### E1 — error: `error_norm="states"` steps over conduction intervals

**Where.**
- `theories/approx/circuits.py:42-45` claims the norm keeps «the same accuracy of the states».
- `circuits.py:935-942` builds the mask.
- `circuits.py:592-662` (`periodic`) passes `error_norm` on to its adaptive runs.
- The test `lfphys/tests/test_circuits.py:639` never exercises a run whose steps are not bounded by reported times.

**Evidence.** `engine/e01_trbdf2.py` (d), `engine/e02_states_norm.py`, `engine/e03_states_norm_coarse.py`,
`engine/e04_states_norm_checks.py`. The circuit is a 1N4007 with 470 µF ∥ 1 kΩ on a 9 V rms, 50 Hz sine (ideal source,
or behind 1 Ω).
- When reported times bound the steps, the norm is fine: `states` and `all` agree to 1.1·10⁻⁴ V (E02).
- With reported times only at 20, 40, … ms, the `states` run takes steps of 12.3–12.5 ms across a 20 ms period (E03).
  The diode is off at both ends of each step, so the run never sees the charging pulses.
- v_out falls 11.645 → 11.160 → 10.695 → 10.250 V at 20/40/60/80 ms. The reference (`all`, reltol 10⁻⁹) holds
  11.645 V, as does `all` at reltol 10⁻⁶.
- In E01 (d) the peak diode current comes out 0.741 A against 0.370 A, and the charge per cycle three times the
  reference. The result is the same at reltol 10⁻⁶ and 10⁻⁴, so it is not a tolerance effect.
- The run's own checks pass. Tellegen is 7.6·10⁻¹⁴ and the ledger relative 1.6·10⁻⁴ (E04).
- `Circuit.periodic(..., error_norm="states")` on the same circuit runs 203 periods and then refuses with
  `circuit.no_convergence` (residual 0.042). The "all" norm converges in 9 periods.

**Why.** The source node and the source's current are algebraic, so the norm leaves them out. While the diode blocks,
the states (v_out, the junction node) relax smoothly. The error estimate is then tiny and h grows ×5 per step until it
spans whole cycles.

**Where the worlds use it.**
- `s32_ac_filter/engine/bench.py:76-77, 207-208`: the LOOSE run-in has no `t_points`. Its period maps are therefore
  wrong, and they feed the Anderson iteration. The TIGHT periods on the sample grid then correct the final state, which
  is why s32's 470 µF point agrees with its Radau test.
- `u45_power_electronics/engine/xfmr.py:108-128`, `psfb.py:182, 274`, `viz.py:506`: these are bounded by the drives'
  corners and the sample times.
- The engine API itself has no guard.

**Fix.**
- Bound h by the sources' own time scales whenever an unknown is left out of the norm. For example, h ≤ 1/(N·f) for
  `Sine`, or the next corner for `PWM`/`Table`. Alternatively, keep the source-driven algebraic unknowns in the norm with
  a looser weight.
- Or refuse `error_norm="states"` without `hmax`.
- Add a test with no reported times inside the run, as E03.
- Restate the docstring.

### E2 — should-fix: the balances cannot fail on wrong physics; devices are outside the ledger

**Where.**
- `circuits.py:71-76, 1103, 1136-1145` (Tellegen) and `1332-1355` (the ledger).
- `circuit_devices.py:1753` (`energy_accounted` is false for diodes, MOSFETs and ferrite transformers).
- The worlds' checks: s26 `viz.py:320-327`, s32 `viz.py:400-408`, u45 `viz.py:325, 422, 596, 761, 812`.

**Evidence.**
- Σ_e p_e = Σ_k v_k·(Kirchhoff's residual at k). The sum is therefore Newton's residual weighted by the node voltages,
  for any element laws. It cannot test any element law.
- E1's wrong run passes both balances (E04).
- The school sub-agent's mutations of s32 also pass every check (`school/s32_checks_mutation.txt`): C halved, the
  diode's IS ×100, the load 2 kΩ labelled 1 kΩ.
- Diodes, MOSFETs and ferrite transformers put their energy into `unaccounted`. In a rectifier or a converter, the
  ledger therefore checks only the linear elements' quadrature.

**Fix.**
- Name these checks for what they are, in the module and in the worlds' drawers: the solver's Kirchhoff consistency and
  its quadrature.
- Require every screen to carry at least one check of the physics against a second method or a closed form (S4, U1).
- Give the diode and the MOSFET `stored`/`dissipated`: the junction's ∫v dq, i·v_j, i²·RS and the channel's i·v.

### E3 — should-fix: the ledger's `relative` is meaningless for a lossless circuit

**Where.** `circuits.py:1352-1355`. The code normalises by max(|G|, |D|, |ΔS|, |U|).

**Evidence.** `engine/e01_trbdf2.py` (c), an ideal LC tank over 200 periods:
- At reltol 10⁻⁶ the energy is kept to 0.999925 of its start.
- At 10⁻⁴ to 0.99208, at 10⁻³ to 0.9329.
- `relative` reads 1.000 in all three cases, because generated = dissipated = 0 and the only term left is ΔS.
- s46 (the oscillating circuit) is planned for this engine.

**Fix.** Normalise by the largest stored energy of the run, or by the largest of {|G|, |D|, max stored}. Report the
numerical damping separately.

### E4 — should-fix: `reltol` is local; stated accuracies read it as global

**Where.**
- `circuits.py:39-41` and ABOUT `validity` (`:123-125`).
- `u45_power_electronics/engine/psfb.py:157`: «RELTOL = 1e-3 … (the bench's waveforms to about 0.1 %)».

**Evidence.** `engine/e01_trbdf2.py` (b): an under-damped series RLC (L 1 mH, C 1 µF, R 2 Ω) over 20 periods,
against its closed form.

| reltol | max error | error / reltol |
|---|---|---|
| 10⁻³ | 1.8·10⁻² | 18 |
| 10⁻⁶ (the default) | 2.9·10⁻⁴ | 293 |
| 10⁻⁹ | 3.9·10⁻⁶ | 3900 |

The error grows as about reltol^0.6, as error-per-step control does for a second-order method. Phase errors of ringing
modes accumulate. u45's 4.8 MHz ringing (U1) is such a mode.

**Fix.** State that the tolerance bounds the local error, and give the measured global error of each world's typical
waveform. For example, run each Watch recording or a representative point at reltol/10 and report the difference, as
s32's TIGHT/LOOSE pair already allows.

### E5 — should-fix: Tellegen's spike at a stall re-initialisation; the same recovery is refused with the default norm

**Where.**
- `circuits.py:1267-1285` (`_stalled`) and `754-861` (`_restart`, its per-element q̇).
- u45 `viz.py:595-601`, whose text promises «an engine item for STATUS»; STATUS V55 has no such item.

**Evidence.** `engine/e08_tellegen_recovery.py` runs one CFD7 leg at the device level, with 6 A entering the midpoint.
The low side turns on against the high side's conducting body diode.

| dead time | error_norm | run's Tellegen | stall re-initialisations |
|---|---|---|---|
| 0 | `states` | 0.84 | one, at 35.4 ns |
| 0 | `all` | 0.50 | one, at 35.4 ns |
| 100 ns | `states` | 0.91 | one, at 141.9 ns |
| 100 ns | `all` | refused: «the time step fell below 1.4·10⁻²¹ s» | — |

- All 1602 reported points have a residual below 10⁻⁶. The spike belongs to an unreported step.
- A hypothesis, not verified: after `_restart(tau_min)` the global q̇ is projected with the fast rows' dq/dx set to
  zero, while each element's q̇ is taken from its full Jacobian. The two then disagree on the first step.

**Fix.**
- Make each element's q̇ after a restart consistent with the projected global q̇.
- Report the spike, or exclude the re-initialised step from the run's measure with a stated reason.
- Let the `all` norm pass the snap as `states` does, or refuse with a coded reason that names the recovery.
- Record the item in STATUS, as u45's text says.

### E6 — should-fix: the low-temperature emittance decides s26's low-voltage readings

**Where.**
- `circuit_devices.py:101-104`: «below about 1500 K the extrapolated total emittance overstates the radiated power (it
  matters only when the filament cools after switch-off)».
- The design §2.2: «a few per cent of the heat balance during warm-up».

**Evidence.** `engine/e07_filament.py` (c), (d).
- In the model's steady state radiation is the only loss, because no lead conduction is modelled. The extrapolated
  ε_h(T) = 0.2627 + 2.77·10⁻⁵ T therefore sets T and R.

| U | T, R (ε as used) | T, R (ε/2 below 2300 K) | T, R (ε/4) |
|---|---|---|---|
| 0.25 V | 935 K, 4.07 Ω | 1065 K, 4.77 Ω | 1212 K, 5.59 Ω |
| 1 V | 1570 K, 7.67 Ω | 1786 K, 8.98 Ω | 2032 K, 10.49 Ω |

- This is a sensitivity, not tungsten's true emittance, which was not read. The point is that s26's Lab part 1 reads
  R = U/I there.
- During the warm-up at 3.5 V, P_rad/P_in is 0.056 at 10 ms, 0.22 at 20 ms and 0.63 at 40 ms.

**Fix.**
- Correct the conflict text.
- State in s26's README and drawer that I(U) below about 2 V depends on the extrapolated emittance and on the absent
  lead conduction.
- Read a low-temperature source (Cheng et al. 1987 above) and use it or bound the effect.

### E7 — should-fix: devices' topology links

**Where.**
- `circuit_devices.py:1745-1772`: `DeviceElement` has no `links()`.
- `circuits_elements.py:299-301`: the default declares a DC pair from terminal 0 to every other terminal.

**Evidence.** `engine/e10_topology_devices.py`:
- A `Transformer` device with a floating secondary gives `circuit.no_dc` «Newton, gmin stepping and source stepping
  failed», for both `dc()` and `transient()`.
- The same circuit with `Coupled` gives `circuit.floating_node: s1, s2`.
- A MOSFET with an unconnected gate gives `circuit.no_dc`.

**Fix.** `DeviceElement.links()` from the device:
- for a transformer, one dc pair per winding;
- for a MOSFET, d–s as dc and g–s as "any".

### E8 — nit: a cited test that does not exist; host dependence

**Where.**
- STATUS V55 (ai): «each with a test: `Diode.evaluate` … bit-identical (a 20 000-point sweep to 0 ulp)».
- `circuit_devices.py:369-372`: «equal to within an ulp».

**Evidence.**
- No such test exists in `lfphys/tests` (grep).
- `engine/e09_scalar_vs_array.py` finds the two paths bit-equal on this AVX2 host. numpy's SIMD kernels for exp and
  power on an AVX-512 runner are not guaranteed to round as libm does.

**Fix.** Either add the test with an ulp bound, which is what the docstring states, or correct the STATUS text. Do not
assert bit-equality across hosts.

### E9 — nit: magnetics continuation and the saturation event

**Where.** `circuit_devices.py:1305-1306, 1331-1333` and `1497-1499`.

**Evidence.** `engine/e06_knees.py`, `engine/e05_device_continuity.py`.
- At 25 °C the drawn N87 curve ends at 491.6 mT and 1161 A/m with a differential µ_r of 13.9. Beyond it the
  continuation has µ_r = 1.
- That is a ×14 jump in dF/dΦ, a C¹ break: the Jacobian mismatch is 0.46 across it.
- STATUS V55 (z) E7, the deep saturation the solver does not pass, may be helped by a C¹ continuation. This is a
  hypothesis.
- `on_event("saturation")` toggles `saturated`, but `_crossing` fires only on upward crossings. The flag is therefore
  false during the second saturation.
- Every entry into saturation also restarts the run and cuts h by ten.

**Fix.**
- Continue with matched slope, for example a tail that approaches µ0 smoothly.
- Set the flag from |B| itself.
- Consider not restarting at this event.

Two smaller kinks, given for the record and needing no action:
- the C_oss knee steps by ×1.05 (CFD7) and ×1.11 (P7) over 1 µV;
- the meter fuse's rate has a derivative jump at its 10 ms point.

### E10 — nit: the fuse beyond its curve

**Where.** `instruments_electric.py:128-149` (`_Curve.time` returns ∞ below 1.235 A) and the catalogue text
(`:377-380`).

**Evidence.**
- Between the rating (0.44 A) and 1.235 A, which is 100–280 % of the rating, the model never clears.
- The sheet's curve simply stops at 293 s. The world's message turns that absence into a fact (S2).

**Fix.** Mark the clearing time beyond the curve as unknown: refuse or flag a run that stays there longer than the
curve's 293 s, and word the texts accordingly.

### E11 — nit: `_locate` can raise an uncoded exception

**Where.** `circuits.py:1296-1300`. If the retry at the midpoint also fails, `_NoConvergence` leaves `advance`.

**Fix.** Catch it and refuse with `circuit.step_too_small`, or with an event-location code.

### Engine checks that passed (confirmations)

- **TR-BDF2's tableau** (`engine/e01_trbdf2.txt` (a)):
  - b is second order and b̂ third order (b̂·c = ½, b̂·c² = ⅓, b̂·A·c = ⅙);
  - stiffly accurate, with R(−10⁸) = −5·10⁻⁸ (L-stable);
  - the damping of an undamped mode is |R(i)| = 0.99687 per step at ωh = 1.
- **The diode** is Vishay's file to every digit. The SPICE depletion continuation above FC·VJ is continuous with its
  Jacobian (mismatch 1.5·10⁻⁹).
- **The filament** (`engine/e07_filament.txt`):
  - R_cold 0.96085 Ω, ratio 14.010, inrush 3.6426 A, recomputed by hand;
  - White–Minges/λ against Cezairliyan & McClure's Table 2: +0.8 % at 2500 K, +2.9 % at 3600 K (their 1 % and the fit's
    2–3 %).
- **The free-electron numbers and the PHYWE Hall coefficient** were checked by the university sub-agent.
- **iGSE's k_i closed form** was checked against the integral form (by reading).

---

## Framework F-S and the school worlds (sub-agent «school», `school/`)

### S1 — nit: the «cold filament's resistance» check is an identity

**Where.** `s26_lamp_circuit/viz.py:370-375`.

**Evidence.** R_cold is compared with R_hot/ratio, where ratio := R_hot/R_cold (`circuit_devices.py:689`). It is shown
with `info=True`.

**Fix.** Use an independent route (Desai's or Cezairliyan's ρ at 293 K × 4l/πd²), or show it as a value.

### S2 — should-fix: the fuse refusal states an assumption as a fact

**Where.** `s26_lamp_circuit/viz.py:185-191` and `tests/test_s26_screens.py:254`.

**Evidence.**
- The refusal says the fuse «clears never: the fuse's curve ends at 1.235 A, which it carries indefinitely».
- The sheet's curve ends at 1.235 A and 293 s. Below that, no clearing is the module's assumption (E10).
- The module's own text speaks of 100 % of the rating, 0.44 A.
- 1.235 is hard-coded in the msgid.

**Fix.** «the sheet gives no clearing time below 1.235 A (293 s there), so none within the 6 s»; take the number from
the curve. The refusal itself stays valid.

### S3 — should-fix: closed forms among the readouts

**Where.** `s32_ac_filter/viz.py:152-153, 502, 649`. Lab part 2 lists `tau_th` and `v_final` («closed form») among the
measurables.

**Evidence.** These are the answers of the measurement, on the bench. That conflicts with `AGENTS.md` §3 rule 2. The
`rc_closed` check already carries the closed form.

**Fix.** Remove both from the readouts and measurables.

### S4 — should-fix: s32's rectifiers have no physics check

**Where.**
- `s32_ac_filter/viz.py:417-428`, `engine/bench.py:659-692`.
- `Rectifier.charge_balance` (`bench.py:440`) is never called.

**Evidence.**
- Three mutations change nothing in the checks (`school/s32_checks_mutation.txt`):
  - C halved: ripple 0.526 → 1.050 V, every check ✓;
  - the diode's IS ×100: every check ✓;
  - the load 2 kΩ, labelled 1 kΩ: every check ✓.
- The Radau test covers only half-wave, 470 µF / 1 kΩ. The bridge on the floating winding and the lamp loads on AC have
  no second method.
- The sub-agent's sanity probes on the bridge pass (`school/s32_bridge_sanity.txt`): D1/D2 charges equal to 2·10⁻⁵, no
  50 Hz line, ripple 0.228 V.

**Fix.**
- Add an in-world second method for the point shown: the test's Radau, or the ripple from the run's own discharge
  interval.
- Extend the Radau test to the bridge and the lamp.
- This is E2 at the world level.

### S5 — nit / should-fix: ways 1 and 3 explain only part of what happens

**Where.** `s32_ac_filter/README.md:76,78`, `viz.py:526-531`.

**Evidence.** `school/s32_ripple_crest.txt`, `school/s32_leakage_sensitivity.txt`.
- Way 1 («the pulses flatten the crest») holds only from 220 µF.
  - At 47 and 100 µF, CH1's crest is 16.40 and 15.97 V, above the no-load 15.41 V.
  - The output peaks at 15.70 and 15.25 V, above 14.64 V.
  - The cause is L_k·di/dt of the 5.64 mH leakage as each pulse ends.
- Way 3's 23 % has two causes: the linear against the exponential discharge (about 10 %) and the shorter discharge
  interval (about 14 %). The text names one.
- L_k is not stated among S32's approximations. With L_k from 0.13 to 1 mH, 13.94 V would read 14.13–14.17 V.

### S6 — nit: the steady-state clock ignores the series resistance

**Where.** `s26_lamp_circuit/viz.py:353`.

**Evidence.** The thermal time is taken with R_series = 0: 0.491 s against 0.586 s with the circuit's 1.835 Ω (0.25 V,
mA input). At 6 s the check passes at −5.8·10⁻⁵ against a tolerance of 10⁻⁴ (`school/s26_thermal_time.txt`).

### S7 — nit: stale README

**Where.** `s26_lamp_circuit/README.md` §6.

**Evidence.** It still says «S32 (planned)» and «… once built», though both were built in the same commit (rule 12).

### S8 — nit: internal names in the accessible list

**Where.** `player/js/schematic.js:383`.

**Evidence.** The list reads «from {a} to {b}» with internal point names (e1, bBot).

### S9 — nit: observers never released

**Where.** `player/js/scope.js:99`, `schematic.js:308, 580`.

**Evidence.** The ResizeObservers are never disconnected, and s32 builds a new scope for every header.

### School confirmations

- s26/s32/toy tests: 78 passed.
- `schematic.test.mjs`: 10/10.
- i18n tests for s26, s32 and s96: 52 passed. The RU catalogues have no English leaks.
- The design §11 numbers reproduce: 13.9449 V, 0.5264 V, 2.4659 V at 100 µF, closed form 3.032 V.
- s26's other §11 numbers are asserted by its tests: R_cold 0.9609 Ω, inrush 3.643 A, burn-out 15.80/13.85 ms, burden
  12.4 %, the display's 0.129 A while 0.501 A flows.
- s26's inrush check uses an independent nodal solve.
- A suspected gap in the schematic's Kirchhoff check at a ground node is not a finding (`school/kcl_at_ground.txt`).

---

## University worlds (sub-agent «university», `university/`)

### U1 — error: undamped secondary ringing sets the transition currents

**Where.** `u45_power_electronics/engine/psfb.py:208, 223`: the steady-state residuals and their scales cover only the
slow states. The clamp diodes are left out at `viz.py:722`.

**Evidence.** `university/u45_ringing.txt` and `u45_period_fine.txt`, from the built soft atlas (code hash
a1a359bf2938).
- Every point rings at 4.7–4.9 MHz: L_lk + L_r (25.3 µH) against the SR C_oss, about 45 pF seen from the primary.
- The off SR's drain peaks at 127–141 V with L_r and up to 179 V without it. The part is 80 V and has no avalanche
  model.
- The damping time is about 180 µs, longer than the 9-period steady-state search. The fast states therefore keep the
  start's phase.
- The currents at the turn-offs scatter around i_choke,max/n + i_m:
  - 10 %: 1.35 A against 0.72 A;
  - 40 %: D turns off at +2.12 A, C at −0.87 A (textbook 1.65 A).
- Efficiency is not monotonic: 97.03 % at 89 %, 98.11 % at 100 %.
- Only B's and D's turn-ons are measured.
- AN201709 has clamp diodes D2/D3 (STTH3R06U).

**Fix.**
- Model the clamps (their junction capacitance also gives the L_r–transformer node its capacitance).
- Add a check of the SR drain voltage against its rating.
- Add a periodicity or half-wave-symmetry check on the fast states.
- Measure both transitions of each leg.

### U2 — error: the «58 %» comes from the ZVS criterion

**Where.**
- `viz.py:60`: the cut is 4 V, 1 % of the bus.
- `viz.py:697-698`: V_DS is read at the gate command, not where the gate crosses V_th.
- The README's Lab 2 row, the teaser at `viz.py:1110`, STATUS V55 (b).

**Evidence.** `university/u45_soft_table.txt`, CFD7 with L_r at 200 ns.

| load | 10 % | 24 % | 40 % | 58 % |
|---|---|---|---|---|
| V_DS at the gate command | 6.58 V | 8.67 V | 4.53 V | −0.73 V |

- With a 10 V cut the leading leg is soft from 10 %. Judged by the valley at 300 ns, it is soft from 58 %.
- AN201709 judges ZVS by «the absence of the Miller Plateau in the VGS waveform» (§5.1), and sets the leading leg's dead
  time at «the lowest point of the Vds swing (valley)» (§4.3).
- 58 % coincides with the design's energy estimate. The bench would land there by chance even without its magnetising
  current or ripple.

**Fix.**
- Read V_DS at the gate's V_th crossing, or detect the Miller charge from the run's v_GS.
- Add the valley dead time.
- Restate (b) and the teaser.

### U3 — should-fix: the energy text doubles both energies

**Where.** `viz.py:793-800`.

**Evidence.** The text shows «½·L·I² = 2·Q_oss(400 V)·400 V = 79.7 µJ … I = 1.77 A», where ½·L·I² is 39.8 µJ. It also
shows «2·E_oss … 8 µJ», where 2·E_oss is 4.0 µJ (`university/u45_energy_text.txt`).

### U4 — error: «no shoot-through at dead time 0» is a gate-model artefact

**Where.** README Lab 3 («finding against the design»), STATUS V55 (d) («[error in earlier]»), `engine/inverter.py:9-10`.

**Evidence.** `university/u45_shoot_through.txt`: one CFD7 leg, 400 V, AN201709's gate network, +6 A.
- The switch level reproduces the world's 0.0239 A.
- The engine's device-level MOSFET gives 26.6 A through both channels and 196 nC per commutation (Tellegen 8.5·10⁻⁷).
- The switch-level gate is an RC into C_iss at 400 V, with no Miller charge. Its own docstring says it makes
  shoot-through milder.

**Fix.** Withdraw (d) and its «[error in earlier]», or compute dead time 0 at the device level. The −6 A device runs are
E5.

### U5 — should-fix: the choke hypothesis

**Where.** `engine/parts.py:19-28`.

**Evidence.**
- Verified: 36 × 85.8 nH = 3.088 µH at 6 × 67 A = 402 A·T, and the single centre-tap choke does carry 67 A.
- AN201709 Fig. 22 prints «Core Area: 0.661 sq cm» and «Path Length: 6.54 cm», against the bench's 65.4 mm² and 63.5 mm.
  It also prints «Magnetics 58930-A2 or CSC CH270125 or equivalent» and «Temp. Rise: 63.0 degrees C». It looks like a
  design tool's output; Magnetics' later DC-bias fits were not read.
- 2.05 µH would move the hard transition's current from 3.160 to 3.219 A, which makes ZVS easier. It cannot explain
  (b).

**Fix.** Quote Fig. 22's own core values. Compare with the current Magnetics DC-bias curve before calling (c) a finding.
Drop any link between (c) and (b).

### U6 — should-fix: a loose Tellegen tolerance beside tiny energies

**Where.** `viz.py:812-817`.

**Evidence.** The transitions' Tellegen residual reaches 1.30 % (lagging) and 0.75 % (leading), against a tolerance of
3 % at reltol 10⁻³. The turn-on losses read in the soft region are 0.13–0.46 µJ, and there is no energy-ledger check on
them (`university/u45_checks.txt`).

**Fix.** Run the transition windows at a tighter reltol and add a ledger on e_on.

### U7 — nit: DCR 1–10 read as 2–10

**Where.** `README.md:28`, `engine/xfmr.py:7`, Lab part 1's ohmmeter on «primary, terminals 2–10».

**Evidence.** AN201709 §3.3.1: «DCR 1–10 280 mΩ max.», which includes the resonant inductor. The engine's own
docstring (`circuit_devices.py:1530-1531`) says so.

### U8 — should-fix: the efficiency note omits printed losses

**Where.** `viz.py:784`.

**Evidence.** The note lists only the gate drives, controller and fan. It omits the module's «3 W core losses, 8 W
copper losses», and the choke's 0.81 W core and 4.89 W copper losses from Fig. 22. The non-monotonic efficiency is
tied to U1.

### U9 — should-fix: «at the Fermi speed between collisions»

**Where.** u46 `viz.py:203` and `:461`, `README.md:7`, their RU texts. The engine's `free_electrons` docstring has the
same model.

**Evidence.** In the Sommerfeld gas the speeds fill 0…v_F, and only electrons within about k_BT of E_F scatter.
D = v_F²τ/3 belongs to the Fermi-surface electrons.

**Fix.** State it as the model's simplification.

### University confirmations

- **u46 Hall:** PHYWE's slope gives R_H = 0.770·10⁻⁶ × 18·10⁻⁶ / 0.25 = 5.544·10⁻¹¹. Then n = 1/(e·0.554·10⁻¹⁰) =
  11.27·10²⁸ m⁻³, which is 1.337 electrons per atom.
- **u46 drift:** v_d = 74.1 µm/s at 1 A in 1 mm². σ of the mean √(2Dt/N) = 2.0 µm (10¹⁰ electrons, 1 s).
- **u46 Lab:** the formula columns' unit factors are right.
- **AN201709:** the worksheet's quotations are verbatim. The BOM's gate resistors and C7–C12 match.
- **u45 inverter:** the fundamental's slope is −9.1 V/µs against (8/π)·V·f_sw·|H| = 10.2 V/µs.
- **u45 transformer:** ETD 39 B̂ 180 mT against 182 mT by volt-seconds.

---

## Scripts and outputs

All run with `drun.sh <n> python /lf/reviews/2026-12-06_internal_EX3-circuits/<path>`; each output is the `.txt` of
the same name.

| script | what |
|---|---|
| `engine/e01_trbdf2.py` | tableau and stability; tolerance proportionality (RLC); LC tank energy and the ledger; `error_norm` on a rectifier |
| `engine/e02_states_norm.py` | `states` against `all` with dense reported times (fine) |
| `engine/e03_states_norm_coarse.py` | the same with sparse reported times: 12 ms steps, v_out 1.4 V low; `hmax` repairs it |
| `engine/e04_states_norm_checks.py` | Tellegen and the ledger of the wrong run; `periodic(error_norm="states")` |
| `engine/e05_device_continuity.py` | continuity and Jacobians of the diode, MOSFETs, filament, ferrite core, meter fuse along their knees |
| `engine/e06_knees.py` | the size of the C_oss knee step and of the N87 end-of-curve slope jump; µ_c and the residual gap |
| `engine/e07_filament.py` | tungsten ρ against Cezairliyan; the school lamp by hand; emittance sensitivity; radiated share in the warm-up |
| `engine/e08_tellegen_recovery.py` | Tellegen's spike at a stall re-initialisation; the `all` norm's refusal |
| `engine/e09_scalar_vs_array.py` | the diode's scalar and array paths, in ulps, with numpy's CPU dispatch |
| `engine/e10_topology_devices.py` | refusal codes for a floating transformer-device secondary and an open MOSFET gate |
| `engine/e11_engine_tests.txt` | the engine suites for this scope (224 passed) |
| `school/*.py`, `*.mjs` | `s32_checks_mutation`, `s32_bridge_sanity`, `s32_ripple_crest`, `s32_leakage_sensitivity`, `s26_thermal_time`, `kcl_at_ground` (see `school/findings_draft.txt`) |
| `university/*.py` | `u45_soft_table`, `u45_period`, `u45_period_fine`, `u45_ringing`, `u45_energy_text`, `u45_shoot_through`, `u45_checks` (see `university/findings_draft.txt`) |

Not done:
- no browser walk of the worlds' screens (UI was checked by the Node schematic tests and the i18n suites);
- `tests/test_i18n.py` (repository-wide) was not re-run;
- no mutation run of the engine's own tests;
- the two sources not obtained are named above.
