# Engine notes for the U part (from the E/S processing, 2026-12-06)

Changes to `lfphys.theories.approx.circuits` (and `circuits_elements`, `circuit_devices`) made while processing E1–E11.
The API stays backward-compatible: every old keyword and attribute still works; new ones are additive. This file is
updated as the work goes on; the final list is in `RESPONSE.md` («E and S findings»).

## E1 — the sources' test (behaviour change for every run with a smooth source)

- New: every independent waveform (`VSource`, `ISource`; `Element.waveforms()`, default none) is checked on each step
  against its quadratic through the step's three times (t, t + γh, t + h) at four more times inside the step, against
  reltol·(the largest |w| it has had in the run) + vabstol (V) or iabstol (A). It enters the step's error ratio
  (`max(states' test, sources' test)`); a rejection by it alone is counted in `stats["rejected_source"]`.
- Effect: piecewise-linear waveforms between their corners (DC, Step, PWM, Table, u45's `Levels`, `Ramps` when every
  corner is landed on) are unchanged (their deviation is 0); a `Sine` (or any smooth user waveform) now bounds the step:
  at reltol 10⁻⁶ about 0.16 ms on 50 Hz near the crest. **A `Ramps` corner that is not a landed time is now seen** (a
  step across it is shortened): u45 passes the corners as `t_points`, so nothing should change there; if a run gets
  slower, look for a corner not passed.
- Opt-out: `Transient(..., resolve_sources=False)` (the old behaviour; not for runs whose diodes see a smooth source).
- Why: with `error_norm="states"` — and with `"all"` for any diode without junction charges — a rectifier stepped over
  whole conduction intervals (v_out 10.25 V instead of 11.645 V after 80 ms).

## E5 — Tellegen's measure and the stall's recovery

- `Transient.tellegen` is unchanged (the raw max over the steps). New: `Transient.tellegen_excess` — the residual beyond
  each step's rounding allowance 8ε·Σ|v|(|q|/h + |f|) (a step of 10⁻²¹ s at t ≈ 1 µs has q̇ = Δq/h at the rounding of
  the bus capacitor's charge, ~75 A); `Transient.tellegen_rounding` the largest allowance; `stats["rounding_steps"]`.
  On e08's CFD7 leg: raw 0.50–0.92, excess 2·10⁻⁶–1.5·10⁻⁵ (reltol 10⁻⁵), every one of the big steps within 3.4ε·Σ|v||q|/h.
  A world that checks Tellegen should check `tellegen_excess` and show `tellegen` and `tellegen_rounding` beside it
  (u45's median can go).
- After a stall's re-initialisation the error test leaves out the algebraic unknowns (as `"states"` does) until a step
  spans 10⁻¹³·|t|: the `"all"` norm now passes the same body-diode recovery (e08, dead time 100 ns) instead of refusing.
- The reviewer's hypothesis (per-element q̇ after the restart inconsistent with the global one) is not the cause: the
  mismatch measured ≤ 1.4·10⁻³ A on the gate node, ≤ 3·10⁻⁵ A on the bus (of 22 A).

## E2/E3 — the ledger now holds the devices; its relative measure

- `circuit_devices.Device` has `describes_energy()`, `stored_energy(x)`, `dissipated_power(x, t)`, `links()`.
  `Diode` (∫ v dq of depletion + diffusion charge, closed form; i²RS + i_j·v_j), `Mosfet` (C_ds, C_gd, C_gs, body
  diode; channel I·v_DS, R_G, RS), `Transformer` with a linear core or a core that has `energy(phi)` (`FerriteCore` now
  has it), `Filament` (v·i) describe their energy, so `DeviceElement.energy_accounted` is True for them and the ledger's
  `unaccounted` is 0 there. **u45's `PowderCore` has no `energy(phi)`**: the choke stays unaccounted until it gets one
  (∫ F dΦ of its law; `FerriteCore.energy` is the pattern).
- `Transient.energy()["relative"]` now also divides by the stored energy at either end (`stored_start`, `stored_end`
  are new keys). A lossless circuit's relative is its integration's energy error, no longer 1.000.
- These two checks are the solver's Kirchhoff consistency and its energy quadrature, not physics checks (module
  docstring); a world's drawer should name them so and carry a second method for the physics.

## E7 — device topology

- `DeviceElement.links()` takes the device's: a transformer one DC pair per winding (a short where R = 0), a MOSFET d–s
  DC and the gate only "any". A floating secondary or an undriven gate is now `circuit.floating_node` naming the nodes
  (was `circuit.no_dc`). A circuit that relied on a winding being DC-tied to another winding through the device is
  now refused — give it its own path to ground.

## E9 — saturation events

- `Transformer` events are now «saturation» (|B| rising through the curve's end) and «desaturation» (falling back); the
  `saturated` flag follows them. Neither re-initialises the run (`fire` returns `restart: False`; the engine honours it
  for any element), so a saturating run no longer cuts h tenfold at each entry. u45's `viz.py:1006` looks for
  `kind == "saturation"` only: unchanged; it will now also see «desaturation» records in `events`.
- Not done (deferred, STATUS): the C¹ continuation of the N87 curve beyond its end.

## E10, E11, codes

- `instruments_electric.curve_end(key)` → (I, t) of a fuse curve's last point (1.235 A, 293.3 s for the 0.44 A fuse):
  below it the clearing time is unknown, not infinite (texts corrected; `clearing_time` unchanged, ∞ there).
- New codes (add-only): `circuit.stall` (a second stall at the same time, was `circuit.step_too_small`) and
  `circuit.event_location` (an event that cannot be located, was an internal exception).

## E4

- Docstring and ABOUT: reltol is local; an RLC over 20 periods is 18 × reltol off at 10⁻³, 290 × at 10⁻⁶. u45's
  «waveforms to about 0.1 %» at reltol 10⁻³ needs a measured global error (a run at reltol/10) or a tighter tolerance.

## Also (found while processing)

- A chunk now has `tellegen_excess` per reported point beside `tellegen` (same length).
- `circuit.stall` replaces `circuit.step_too_small` for the second stall at one time (`test_refusal_codes`).
- [error in earlier] a step on a `grid` (the periodic state's shooting) that did not converge was retried at the whole
  gap for ever (the halving was lost): now it is halved within the gap like any step, and refused below hmin.
- After the source test, a step that lands on t_end where a waveform has a corner compares the waveform's left limit
  there (the piece on [t, t_end)); the circuit's own stage at t_end is unchanged (still the right limit there).

## Requests from U (the U part, 2026-12-06)

- No engine change is requested by U1–U9; no engine file was edited by the U part (only the docstring of
  `theories/models/free_electrons.py`, U9: the tagged electron stated as a Fermi-surface electron).
- u45 reads `Transient.tellegen_excess` with `getattr` (falling back to `tellegen`) for its transition windows and the
  inverter's device-level commutation; its inverter's period check still takes the median of the raw per-sample
  residual (to be replaced by the excess after the rebuild measures it).
- For the record (E2/E3 context): the switching MOSFET's own ledger in u45 (∫Σv·i at its pins against
  `dissipated_power` and `stored_energy`) closes within 0.4 % on 0.25 ns samples, and missed by up to 21 % on 2 ns ones
  (the quadrature of the pins' power through the swing, not the device's energy functions): the device's energy
  functions look consistent with its charges.
- **Request (U1, not blocking)**: with AN201709's clamp diodes, u45's bridge without the resonant inductor at full load
  is refused in its steady state: «no step converges at t = 2.2891325e-07 s even after the consistent
  re-initialisation there (… e.g. the end of a charge-control diode's recovery)». There the clamp node is the lagging
  leg's midpoint, so each STTH3R06U (`u45_power_electronics/engine/parts.clamp_diode`: TT 87.8 ns, CJO 99.7 pF) sits in
  parallel with a CFD7's body diode. Reproducer: `response_u/u2_point.py 100 cfd7_none` (some 10 min). The world refuses
  the point with the engine's text (stated in STATUS V55); the other loads of that bridge are computed.
