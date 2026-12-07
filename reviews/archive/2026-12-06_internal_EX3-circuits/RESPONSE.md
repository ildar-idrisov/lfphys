# Response to the internal review EX3-circuits (2026-12-06)

The review text is unchanged. Each part of the review is processed in its own section by a different agent; the folder is not archived yet.

## U findings (u45, u46)

Processed 2026-12-06 by an agent that wrote neither the worlds nor the review. Every finding was reproduced first; the
scripts and their outputs are in `response_u/` (its `README.txt` lists them). No engine file was edited by this part
except the docstring of `theories/models/free_electrons.py` (U9); what the E part changed in the engine is in
`ENGINE_NOTES.md`, and the U part's notes for it are at its end. Every user-visible text is in English and Russian
(`u45_power_electronics/locales/ru.json`, `u46_electrons_in_wire/locales/ru.json`). No refusal code was added. **u45's
atlases «Soft switching» and «Inverter» and its Watch recording must be rebuilt** (the integrator; not recorded here):
their numbers below come from running every «Soft switching» point of this code headless (`response_u/soft_*`,
`u2_table.txt`), and the tests assert them on the rebuilt atlas (`WAYS`).

Status tags: [error in earlier] the bench's previous statement withdrawn; [useful] a result that holds.

| id | summary | decision | where | verified |
|---|---|---|---|---|
| U1 | u45 had no clamp diodes; an undamped 4.7–4.9 MHz ringing set the transition currents; the SR drain at 127–179 V on an 80 V part; fast states outside the steady-state test | **fixed** [error in earlier]. Reproduced on 7eaa6d6 (`u1_baseline_040.txt`: 138.3/140.1 V, the four turn-off currents +1.477, −1.221, +2.122, −0.868 A at 40 %). AN201709's Fig. 84 read at 600 dpi: the primary (2–10) runs from the leading leg's midpoint to terminal 2, the resonant inductor (1–2) from terminal 2 to the lagging leg's midpoint («Source C»), and D2, D3 (STTH3R06U, Table 1) clamp terminal 2 to the bus and to ground. The bench now has that wiring: L_r its own element with its own node r, D2 and D3 the engine's SPICE diode fitted to ST's DS3697 Rev 4 (sha256 4d96e1479e266342…; Figures 2, 6, 8, 11 digitised from the vector drawing: forward curve within 0.13 V over 0.1–10 A with IS ≤ the printed 3 µA, junction capacitance within 6.1 % below 10 V and 1.5 % to 600 V, TT 87.8 ns for 37.6 nC at 25 °C). The off rectifier's drain now peaks at 63.7–85.8 V with the CFD7 (above 80 V at 24 %), 53–95 V with the P7, 116–176 V without the resonant inductor (where the clamps sit across the lagging leg): each point states it against the rating (check `sr_peak`, an event `rating` above it; no avalanche model). The remaining ringing is the leakage's with the rectifiers' C_oss (~30 MHz), damped in the bench only by the windings' DC resistances (no AC resistance or core loss is published): it runs through the power transfer, and its phase at the lagging leg's turn-off is not reproducible (D's turn-off at 40 % 1.38–2.21 A over reltol 10⁻³…10⁻⁵, a 0.5 ns step limit and different sampling grids, `u1_decay_*`, `u1_ss_*`; the leading leg's 0.77–0.91 A). So: (1) the steady state runs on until **every** state is periodic (`psfb.FAST_TOL` 10⁻², at most 24 periods; check `periodic_full`, stating the least periodic state; the P7 and the bridge without the resonant inductor at 10 % do not settle (0.54, 0.48) — stated, listed in the tests, STATUS V55 (y)); (2) **both transitions of each leg** are computed (B on after A, A on after B, D on after C, C on after D) and a leg counts soft only when both are; (3) the turn-off currents of each leg are shown beside the ringing's swing (checks `halfwave`, `halfwave_lag`, information); (4) the stated idealisation and its closing condition in STATUS V55 (y). Old → new at full load (CFD7, 21 µH): shift 3.697 → 3.721 µs (+1.0 → +1.7 % against 3.66), efficiency 98.11 → 97.01 %, the Watch captions 3.70/2.9/2.8 → 3.72/2.7/3.9 (shift, A's and D's turn-off currents). The bridge without the resonant inductor at full load is now refused in its steady state (an engine limit with the clamps beside the body diodes; ENGINE_NOTES request) | `u45_power_electronics/engine/psfb.py` (Fig. 84 wiring, `CLAMPS`, `LEGS`, `turn_off`, `full_residual(s)`, `FAST_TOL`, `FAST_MAX`, `HMAX`), `engine/parts.py` (STTH3R06U data, fit, `clamp_diode`; `BSC026["V_DS"]`), `viz.py` (checks `periodic_full`, `halfwave`, `halfwave_lag`, `sr_peak`, `clamps`; four windows; readouts `i_lead2`, `i_lag2`, …; netlist with `LR`, `D2`, `D3`; header's approximations; `WATCH`), `web/view.js` (the drawing with Lr, D2, D3 and the slot «bridge»), README (EN, RU), RULES §10, STATUS V55 (b), (y), design §11 | `test_the_clamp_diodes_meet_their_data_sheet`, `test_the_converter_is_wired_as_an201709_fig84` (fail on 7eaa6d6: no clamps; pass); `test_the_clamps_hold_the_rectifiers_within_their_rating_and_the_leading_turn_off_is_symmetric` (`LFVIZ_U45_SLOW=1`, 35 min: 7eaa6d6's bench > 100 V, the clamped < 80 V at 40 %; passed); on the rebuilt atlas `test_every_soft_point_is_periodic_and_states_its_rectifiers_peak`; the drawing against the netlist for every bridge (`u1_schematic_check.txt`: no problems) |
| U2 | the «58 %» came from the ZVS criterion (V_DS ≤ 4 V at the gate's command), not AN201709's | **fixed** [error in earlier]; (b) re-examined, no longer a finding. AN201709 §5.1 re-read: «ZVS behavior is as usual clearly recognized by the absence of the Miller Plateau in the VGS waveform»; §4.3: the leading leg's dead time «at the lowest point of the Vds swing (valley)». The bench now reads V_DS where the gate at the die crosses V_GS(th) (the sheet's typical: 4 V CFD7, 3.5 V P7) and the Miller charge left there, Q_gd(V_DS) − Q_gd(0) by the sheet's C_rss curve (readouts `vth_*`, `qm_*`), the valley of the free swing and its time (`valley_*`, `tvalley_*`), and counts a leg soft when V_DS ≤ 0 there in both its transitions (`viz.ZVS_CUT`). With U1's clamps, CFD7 + 21 µH at 200 ns: **leading leg from 89 %** (75 %: 0.55 V left, 0.39 nC; 58 %: 9.2 V; 40 %: 18.8 V), **lagging leg from 40 %** (24 %: 5.1 V, 3.3 nC). The cut is a definition and the world shows its effect (README «The criterion», the test `test_way_2_1a_*`): the leading threshold is 89 % (≤ 0 V), 75 % (≤ 4 V), 58 % (≤ 10 V), 40 % (≤ 40 V), 75 % by the old criterion on the clamped bench; by the valley (AN201709's adaptive dead time) 89 % (≤ 0 V), 75 % (≤ 4 V). So the old 58 % needed both faults: without clamps the leading leg turned off with 1.48 A at 40 % (now 0.77 A). Lab part 2 now reads «V_DS … where its gate–source voltage crosses V_GS(th)» for B, A, D and C. Old → new: leading leg at 200 ns 58 → 89 % (AN201709 «around 89%»), lagging 24 → 40 % (AN201709 «around 24%»; its currents carry the ringing, U1), at 100 ns leading 75 → 89 %, at 300 ns 89 % → none; P7 at 200 ns (58, 40) → (89, 58); the teaser (EN, RU) rewritten | `viz.py` (`ZVS_CUT`, `_window`, `_psfb_frame`, measurables, instruments `vth_b`, `vth_a`, `vth_d`, `vth_c`, Lab part 2's step, worksheet, teaser), `locales/ru.json`, README (EN, RU) Lab 2 rows and «The criterion», STATUS V55 (b), design §11 (the table's rows and «After the review EX3-circuits, its U findings»), `lfphys/PLAN.md` EX3 row | `u2_table.txt` (every point of the three bridges); on the rebuilt atlas `test_way_2_1_*`, `test_way_2_1a_*`, `test_way_2_1b_*`, `test_way_2_2`…`2_4` (rewritten for the criterion and both transitions) |
| U3 | the `zvs_energy` text printed twice the energies it named | **fixed** [error in earlier]. The check now prints ½·L·I² = Q_oss(400 V)·400 V = 39.8 µJ (one MOSFET's output charge moved through 400 V) and 2·E_oss = 4.0 µJ (what Q_oss·V would be for a linear C_oss); the currents were right and are unchanged (1.774 A, 0.562 A). Old → new in the text: 79.7 → 39.8 µJ, 8 → 4.0 µJ (the review's `u45_energy_text.txt` reproduced: Q_oss(400 V) 99.6 nC, E_oss 2.000 µJ) | `u45_power_electronics/viz.py` (`_psfb_checks`), `locales/ru.json` | the atlas test `test_way_2_5_*` (value 1.774 A unchanged); the printed energies by the run |
| U4 | «no shoot-through at dead time 0» was the switch-level gate's artefact | **fixed** [error in earlier: STATUS V55 (d), README Lab 3 «finding against the design», `inverter.py` docstring]. Reproduced with the review's script, and a correction to it: its device-level channel current of the high side was evaluated at the internal gate node's absolute voltage, not at v_GS = v_gi − v_a; with v_GS the device-level leg at +6 A gives **17.3 A** through both channels, **133 nC** and 53 µJ per commutation (review: 26.6 A, 196 nC; the conclusion stands), at 100 ns none. The world now computes leg A's zoomed commutation again at the device level (`inverter.device_commutation`: the engine's MOSFET with its gate charge behind AN201709's gate network, the load's current from the period's run as a current source; ~10 s a point) and reports its largest through-current, its charge (new readout `q_through`) and its energy, with a Tellegen check of that run; the 50 Hz period stays at the switch level (stated: its waveforms leave the shoot-through out). Old → new: Lab 3 at dead time 0, 0.023 A → the device level's value (≈ 17 A at 6 A; the atlas's own number after the rebuild) | `engine/inverter.py` (`device_commutation`, docstring), `viz.py` (`_init_inverter`, `_inverter_checks`, measurable `q_through`, Lab part 3 readouts), README (EN, RU) model and Lab 3 row, STATUS V55 (d), design §11 notes | `test_a_dead_time_of_0_shoots_through_at_the_device_level` (fails on 7eaa6d6, which had no device-level commutation; passes: > 10 A and > 50 nC at 0 ns, < 1 mA at 100 ns); `test_way_3_*` now asserts the shoot-through on the rebuilt atlas; `response_u/u4_commutation.txt` |
| U5 | the choke hypothesis: Fig. 22's own core data; its link with (b) | **fixed (documentation)**; (c) stays a hypothesis. Fig. 22 read from the page image (sha256 of the AN as cited): «Core Area: 0.661 sq cm», «Path Length: 6.54 cm», «Magnetics 58930-A2 or CSC CH270125 or equivalent», «Temp. Rise: 63.0 degrees C», 811.2 mW core and 4894.0 mW copper: the review's quotations are verbatim. The current Magnetics sheet (rev. 1/25/2022, sha256 8306c3748e2ffa92…) read and its typical DC-bias curve digitised: 93.6 nH at 402 A·T, **3.37 µH** at full load (the bench's 2014 curve 3.09 µH); 36 % of A_L₀ (2.05 µH) only near 560–600 A·T (93–100 A). The bench keeps the 2014 curve; (c) now names both revisions; its link to (b) removed (2.05 µH would move the hard transition's current by 0.06 A). No number of the bench changes | STATUS V55 (c), README (EN, RU) sources, design §11 notes; `response_u/u5_choke.txt` | source text and image read; the curve digitised from the vector drawing |
| U6 | the transitions' Tellegen tolerance 3 % beside energies of 0.1–0.5 µJ; no ledger on e_on | **fixed.** Each transition now carries its switching MOSFET's own energy ledger: ∫Σv·i into its pins against its laws' dissipation (`Mosfet.dissipated_power`, e_on among it) and the change of its stored energy (`stored_energy`), on the window's samples — the error of the very quadrature that gives e_on; tolerance 10 % of max(E_diss, 0.05 µJ). Tellegen's tolerance 3 % → 2 % and it reads `Transient.tellegen_excess` when the engine provides it (E5, `ENGINE_NOTES.md`). On 2 ns samples the ledger missed by up to 21 % (full load, 0.07 µJ of 0.33 µJ) while e_on itself agreed with the 0.25 ns result to 0.1 % (`u6_window_100_sub1.txt`, `_sub8.txt`): the windows are now computed on 0.25 ns samples (`psfb.SUBSAMPLE` 8) and shown on 2 ns ones. Over all 20 computed points × 4 transitions × 5 dead times: the ledger at most 4.8 % (without the resonant inductor, 58 %, 300 ns; at most 2.6 % with it), Tellegen's excess at most 0.97 %. A tighter reltol for the windows was not adopted: the ledger checks e_on directly, and the windows' cost already grew with the four transitions and the finer samples. No physics number changes (e_on to 0.1 %) | `viz.py` (`_window`, `_psfb_frame`, `TELLEGEN_WINDOW`, `LEDGER_TOL`) | `u6_window.py`'s outputs; the checks `ledger_*`, `tellegen_*` of every computed point (`soft_*/p*.txt`); `test_every_built_point_has_every_check_passed_and_every_position` on the rebuild |
| U7 | DCR «1–10» read as 2–10 | **fixed** [error in earlier]. AN201709 §3.3.1 re-read: «DCR 1–10 280 mΩ max.»; the bench keeps the whole 280 mΩ on the primary (the split is not printed; the clamp topology of U1 puts the resonant inductor in its own element without resistance, stated), and the texts say so: the ohmmeter on 2–10 reads an upper bound. No number changes | `engine/xfmr.py` docstring, `viz.py` (Lab part 1's approximation), README (EN, RU) Lab 1 row and model | text |
| U8 | the efficiency note omitted printed losses | **fixed.** The note now lists the module's printed 3 W core and 8 W copper losses at 800 W and the choke's 0.81 W and 4.89 W (Fig. 22), and prints the windings' DC losses the bench does have (module and choke, computed from the period's currents), beside the gate drives, controller and fan | `viz.py` (`_psfb_checks`), README (EN, RU) checks | the run's note |
| U9 | u46: «at the Fermi speed between collisions» not stated as a simplification | **fixed.** Stated in the header's text, a new approximation line (EN, RU), the Lab's Fermi-speed instrument label, both READMEs and the engine's `free_electrons` docstring: the tagged electron is a Fermi-surface electron (speeds of the Sommerfeld gas fill 0 … v_F, mean ¾ v_F; only those within ~k_BT of E_F scatter; D = v_F²τ/3 is the Fermi surface's, the one in σ = e²g(E_F)D). No number changes | `u46_electrons_in_wire/viz.py`, `locales/ru.json`, `README.md`, `README.ru.md`; `lfphys/lfphys/theories/models/free_electrons.py` (docstring only) | u46 tests; `tests/test_i18n.py` |

**Deferred to `STATUS.md` V55** (each with what closes it): (y) the secondary's ringing damped only by the windings'
DC resistances, its phase in the turn-off currents not reproducible (closes: the module's AC resistance or core loss at
tens of MHz, or a measured rectifier drain waveform); the rectifiers' peaks above 80 V at some points (stated per point);
the P7 and the bridge without the resonant inductor at 10 % not periodic within 24 periods (closes: the state named and
its period found); the bridge without the resonant inductor at full load refused (closes: the engine's fix,
ENGINE_NOTES); (c) the choke, still a hypothesis, now with the core maker's 2022 curve.

**For the integrator.**
- Rebuild u45 («Soft switching», «Inverter», the Watch «converter»; the transformer atlases and Lab part 1 are
  unchanged) and run `tests/test_u45_screens.py` with `U45_RECORDINGS` set: `WAYS` holds this response's numbers. The
  lagging leg's numbers depend on the secondary's ringing phase (U1), which changes with the solver's samples; the
  tests assert thresholds only, and those were the same on every run here. «Soft switching» costs some 30–45 min of one
  core a point (60–90 min of wall time on this host loaded twice over), 10–15 h of CPU in all; the bridge without the
  resonant inductor at full load is refused (the engine's transient; ENGINE_NOTES).
- Regenerate the READMEs' generated catalogue (`site/readme.py`): u45's teaser changed (EN, RU).
- The slow test: `LFVIZ_U45_SLOW=1` (two steady states, ~35 min on a loaded host).
- `response_u/soft_cfd7_lr_3legs_2ns/` holds the first run of five «Soft switching» points with three transitions on
  2 ns samples (before U6's change); kept for the ledger comparison, superseded by `soft_cfd7_lr/`.

**Tests run (this code, before the rebuild).** `u45_power_electronics/tests/test_u45_screens.py`: 11 passed, 15 skipped
(the atlas tests need the rebuild; the slow one separately: 1 passed, 35 min) — `response_u/tests_u45.txt`,
`tests_u45_slow.txt`; `u46_electrons_in_wire/tests`: 20 passed (`tests_u46.txt`); `tests/test_i18n.py` without the
other worlds' dynamic runs: 75 passed (`tests_i18n.txt`; the whole file timed out at 58 min on the loaded host:
`tests_i18n_timeout_full.txt`); u45's drawing against its netlist (`u1_schematic_check.txt`).

## E and S findings

Processed 2026-12-06 by an agent that wrote none of the reviewed code (`AGENTS.md` §3 rule 6). Each finding reproduced
first. The engine's changes for the U part are listed in `ENGINE_NOTES.md` (this folder); the reproduction scripts of
this part and their outputs are in `response_es/`. Status tags as `AGENTS.md` rule 11.

### E1 — error: steps over conduction intervals — **fixed** [error in earlier]

- Reproduced: `e03` gives v_out 11.645 → 10.250 V at 80 ms with `"states"`. **Found while reproducing**: the fault is not
  the states norm's alone. With `"all"` a diode **without junction charges** (CJO = TT = 0, with or without RS) also
  stepped over the pulses (10.250 V): the `"all"` norm had resolved the sine only through the junction capacitance's
  displacement current in the source's current (`response_es/rc_e1_rectifier.txt`). The cause is general: no unknown in
  the error test sees an ideal source between the stages while the diode blocks at both ends of a step.
- Fix (`theories/approx/circuits.py`, `circuits_elements.py`): **the sources' test**. Every independent waveform
  (`Element.waveforms()`: `VSource`, `ISource`) is compared on each step with its quadratic through the step's three
  times at four more times inside it, against reltol·(its largest |value| in the run) + abstol; the step's error is the
  larger of the two tests (`stats["rejected_source"]`; `resolve_sources=False` turns it off). Piecewise-linear waveforms
  between their corners pass exactly, so PWM, steps, tables and u45's landed ramps are unchanged. It applies to both
  norms; the docstring's claim and the states norm's step counts restated.
- Verified [useful]: the 1N4007 rectifier at reltol 10⁻⁶: `"states"` 11.64537 V at 20/40/60/80 ms in 920 steps,
  `"all"` 11.64528 V in 10 268 (reference: `"all"` at 10⁻⁹, 11.64528 V); the bare diode 11.6505 V both norms; over
  reltol 10⁻³ … 10⁻⁶ the states run is 9·10⁻³ … 9·10⁻⁵ V from the reference (global error ∝ reltol). Tests (fail on
  7eaa6d6, pass now): `test_circuit_devices.py::test_rectifier_reported_rarely_keeps_every_charging_pulse[states|all]`
  (against Radau on the full 1N4007 within 10⁻⁵ of the peak), `test_circuits.py::
  test_a_diode_without_charges_cannot_skip_a_conduction_interval[all|states]` (against Radau on dv/dt; and the same run
  with `resolve_sources=False` still skips, ≥ 0.5 V low).
- s32's run-in: its LOOSE periods are now correct maps by themselves (the fault was the engine's; no world repair is
  relied on). s32's numbers after the fix: unchanged to the shown digits — 470 µF: 13.9449 V, ripple 0.5264 V; 47 µF: 13.1012 V, 4.9007 V; the bridge at 470 µF: 13.4981 V, 0.2283 V (`response_es/rc_s4_second_method.txt`) [neutral].
- Found while processing, fixed [error in earlier]: a step on a `grid` (the periodic state's shooting) that did not
  converge was retried at the whole gap for ever (the halving was lost); now halved within the gap
  (`test_refusal_codes`).

### E2 — should-fix: the balances are identities; devices outside the ledger — **fixed**

- Reproduced: e04's wrong run passes both; the school mutations pass every check.
- Fix: (1) named for what they are — the module docstring («Checks every step: the solver's consistency, not the
  physics»), s26's and s32's drawers («the solver's consistency: Kirchhoff's laws (Tellegen)», «… energy
  quadrature»), READMEs EN+RU. (2) The devices describe their energy (`circuit_devices`: `Device.describes_energy`,
  `stored_energy`, `dissipated_power`): the diode's ∫ v dq of its depletion and diffusion charges in closed form and
  i²RS + i_j v_j; the MOSFET's C_ds, C_gd (their curves' closed forms), C_gs and body diode, its channel, R_G and RS;
  the transformer with a ferrite core (`FerriteCore.energy`: the monotone cubic integrated in closed form, the tail);
  the filament v·i. The ledger's `unaccounted` is now 0 for every circuit of the engine's devices (u45's `PowderCore`
  has no energy law yet: `ENGINE_NOTES.md`). (3) Every s32 screen now has a physics check by a second method (S4); s26
  had its inrush, steady state and Ohm's law.
- Tests (fail before): the energies against the quadrature of Σ v dq along paths (diode 4 states to 10⁻⁹, MOSFET 3 to
  10⁻⁵ — the C_oss knee's 1 µV step limits the quadrature —, the ETD 39 at 0.08, 0.48, 0.64 T to 10⁻⁷); the rectifier's
  ledger holds the diode (unaccounted 0, its own defect < 10⁻⁴ of its dissipation).

### E3 — should-fix: the ledger's relative for a lossless circuit — **fixed** [error in earlier]

- Reproduced: 1.000 for the LC tank at 10⁻³, 10⁻⁴, 10⁻⁶.
- Fix: `energy()` divides by the largest of |G|, |D|, |ΔS|, |U| and the stored energy at either end (new keys
  `stored_start`, `stored_end`); the docstring says what the residual measures (an LC tank's numerical damping).
- Test (fails before): 50 periods at reltol 10⁻⁴: `relative` equals the true loss 1 − E_end/E_start to 10⁻⁶ of the
  energy.

### E4 — should-fix: reltol is local — **fixed (engine), u45's claim → U part**

- Reproduced the RLC table (18, 49, 128, 293 × reltol …).
- Fix: the module docstring («Accuracy») and ABOUT `validity` state that reltol bounds the local error and quote the
  measured global error; a stated accuracy is measured by a second run or method. Test: `test_global_error_is_larger_
  than_reltol_as_the_docstring_states` pins the quoted ratios (8–40 at 10⁻³, 120–600 at 10⁻⁶). s32's numbers are
  checked against an independent Radau integration at rtol 10⁻⁹ on every AC point (S4) and s26's against its second
  methods; u45's «about 0.1 %» at reltol 10⁻³ is the U part's.

### E5 — should-fix: Tellegen's spike at a stall — **fixed** (reported, explained, `"all"` passes)

- Reproduced e08 (0.84, 0.50, 0.91; `"all"` refused at 100 ns).
- The reviewer's hypothesis (per-element q̇ after `_restart(tau_min)` inconsistent with the global q̇) is **not the
  cause** [neutral]: the mismatch is ≤ 1.4·10⁻³ A on a gate node and 3·10⁻⁵ A on the bus of 22 A. The cause: the steps
  of 2·10⁻²¹–8·10⁻²⁰ s around the stall at t ≈ 1 µs. Their q̇ = Δq/(d h) carries the rounding of the charges (the bus
  capacitor's 9·10⁻⁴ C rounds to 2·10⁻¹⁹ C: 75 A over 3·10⁻²¹ s); every one of the large residuals is 0.3–3.4 times
  ε·Σ|v||q|/h (`response_es/rc_e5_tellegen.txt`). The module's «no step is shorter than 1e-13·|t|» held only for stops
  [error in earlier].
- Fix: (1) the raw `Transient.tellegen` is kept (nothing hidden); new `tellegen_excess` (the residual beyond each step's
  rounding allowance 8ε·Σ|v|(|q|/h + |f|)), `tellegen_rounding`, `stats["rounding_steps"]`, and per reported point
  `tellegen_excess` in the chunk. On e08: excess 2·10⁻⁶–1.5·10⁻⁵ at reltol 10⁻⁵. (2) After a stall's
  re-initialisation the error test leaves out the algebraic unknowns until a step spans the time floor again: the
  `"all"` norm now passes the same recovery (dead time 100 ns). (3) A second stall at one time is refused as the new
  `circuit.stall`, naming the cause. (4) STATUS records it (V55 (au)).
- Test (fails before): `test_tellegen_beyond_rounding_at_a_stall` — the charge-control recovery beside a 100 µF bus:
  raw > 10⁻³ (the rounding, reported), excess < 10⁻⁹, every reported point's excess < 10⁻⁹.

### E6 — should-fix: the emittance at low voltage — **partly fixed (stated, quantified) → STATUS V55 (u)**

- Reproduced e07 (c), (d) (4.07 → 4.77 / 5.59 Ω at 0.25 V; P_rad/P_in 0.0557, 0.2247, 0.6316 at 10, 20, 40 ms).
- A measured low-temperature value read: Verret & Ramanathan, J. Opt. Soc. Am. 68, 1167 (1978), Table II
  (electropolished tungsten, total hemispherical; Optica's page, sha256 c89fd7cf676d3f4f…): «1000 9.92» (%), against
  the extrapolation's 0.290 — a factor 2.9. Cheng et al. (1987) still did not download.
- Fix: the engine's conflict text corrected [error in earlier] («matters only when the filament cools» was wrong):
  now the effect on the steady state at low voltage and the measured comparison; s26's drawer and README (EN+RU) state
  that I(U) below about 2 V depends on the extrapolation and the absent lead conduction, with the sensitivity.
- Not replaced: a drawn lamp wire is not electropolished (its emittance is higher than Verret's), and no measurement
  between 1000 and 2300 K for drawn tungsten was read; replacing the law moves s26's low-voltage readings and r14's
  warm-up (another review's world) — STATUS V55 (u).

### E7 — should-fix: devices' topology links — **fixed** [error in earlier]

- Reproduced e10.
- Fix: `Device.links()`, `DeviceElement.links()`: a transformer one DC pair per winding (a short where R = 0), a MOSFET
  d–s DC and its gate only capacitive. Now `circuit.floating_node: s1, s2` for the device transformer (dc and
  transient) and `g` for the open gate. No new code needed; the codes added for E5/E11 are add-only in `codes.py` and
  the FROZEN set.
- Test (fails before): `test_device_links_name_floating_windings_and_gates`.

### E8 — nit: a cited test that did not exist — **fixed**

- Confirmed: no such test. The two paths are bit-equal on this AVX2 host.
- Fix: the test added with an ulp bound (8 ε of the sum of each term's magnitudes, 20 000 voltages from −1200 to +4 V,
  through the linear continuations); the docstring no longer claims bit-equality; STATUS (ai) corrected [error in
  earlier].

### E9 — nit: magnetics — **partly fixed; the C¹ continuation → STATUS**

- Reproduced the flag (False in the second saturation) and the restarts.
- Fix: events «saturation» and «desaturation» set and clear the flag; neither re-initialises the run (`fire` may
  return `restart: False`, honoured by the engine). Test (fails before): `test_saturation_flag_follows_the_flux_and_
  does_not_restart` (events alternate, flag follows |B|, one restart).
- Deferred: the ×14 slope jump at the drawn curve's end. A C¹ tail needs either N87 data above 1161 A/m (not on the
  sheet) or an arbitrary blend; whether it helps u45's deep saturation (STATUS V55 (z) E7) is a hypothesis to test on
  those set-ups.

### E10 — nit: the fuse beyond its curve — **fixed (texts, API); the long-run flag → STATUS**

- Fix: `_Curve`, ABOUT and the catalogue no longer say the fuse «carries its rating indefinitely» [error in earlier]:
  below the curve's 1.235 A (293 s) the clearing time is not given and the model's «no clearing» is an assumption;
  `curve_end(key)` returns that point for the worlds' texts (S2).
- Deferred: a flag on a run that keeps a meter between its rating and the curve's end longer than 293 s (no world runs
  a meter that long; s26 stops at 6 s).

### E11 — nit: `_locate` raises uncoded — **fixed**

- Fix: the second non-convergence is refused as the new `circuit.event_location` (add-only, frozen).
- Test (fails before): `test_an_event_that_cannot_be_located_is_a_coded_refusal`.

### S1 — nit: s26's identity check — **fixed** [error in earlier]

The cold filament's resistance is shown as a value («a value, not a check»), with how it is derived (the assumed
2500 K stated); no reference. README §3 EN+RU.

### S2 — should-fix: the fuse refusal — **fixed** [error in earlier]

«clears never … carries indefinitely» → «at a time the sheet does not give: its curve ends at 1.235 A (293 s), so none
within the 6 s», the numbers from `instruments_electric.curve_end`. The test asserts the new text and no
«indefinitely».

### S3 — should-fix: closed forms among the readouts — **fixed** [error in earlier]

`tau_th` and `v_final` removed from Lab part 2's measurables, frames, readouts and the header's bench data; the closed
form stays in the check `rc_closed` only. The tests take τ from the bench's `thevenin()` and assert that the frames
carry no `tau_th`.

### S4 — should-fix: s32's rectifiers had no physics check — **fixed**

- Fix: `engine/bench.py` `radau_period`: the AC bench's shown period integrated a second way — its own ODE (the
  transformer's currents; the nodes with the constant capacitance matrix of the winding, probes and meters; each
  diode's junction voltage behind RS from Vishay's model built there; the capacitor's plate at its **marked**
  capacitance; the load at its **marking**; the lamp's temperature), Radau at rtol 10⁻⁹ from the world's start state;
  the check «output voltage against an independent integration», tolerance 2·10⁻⁵ of the output's peak, on every AC
  set-up but the filterless resistor (phasors) — the half-wave and the bridge, with and without C, on 1 kΩ, 100 Ω and
  the lamp. The old lamp «energy over the period» (a balance of the same kind as the ledger) is replaced by it; the
  unused `Rectifier.charge_balance` removed.
- Verified: on ten AC set-ups (`response_es/rc_s4_second_method.txt`) the largest difference is 3·10⁻⁸ … 6.0·10⁻⁶ of the output's peak (half-wave 470 µF 5.9·10⁻⁷, 47 µF 2.4·10⁻⁶, the bridge 470 µF 4.1·10⁻⁷, the half-wave on the lamp 6.0·10⁻⁶) [useful]. Cost: 0.6–342 s of CPU per point (the stiff output node without a capacitor is the slow case: 120 s on 1 kΩ, 342 s on the lamp) beside the bench's 14–734 s — the s32 rebuild grows accordingly.
- The reviewer's three mutations: each now fails the check (`tests/test_s32_bench.py::test_the_ac_rectifiers_second_method_passes_and_catches_the_reviews_mutations`, with the true bench passing) [useful].

### S5 — nit / should-fix: ways 1 and 3 — **fixed (texts)**

Way 1 (README EN+RU): the flattening holds from 220 µF; at 47 and 100 µF the crest rises to 16.40 and 15.97 V above the
no-load 15.42 V (= V₂₀√2, V₂₀ 10.9016 V verified) by the leakage's L·di/dt as each pulse ends. Way 3 (README and the
lab's «Computed for this bench» text): two causes, the whole-period discharge and the constant crest current of the
formula (about 14 % and 10 %, the review's split). The leakage inductance 5.64 mH (verified: X_k 1.7727 Ω at 50 Hz) is
now in S32's drawer and README §3 with its effect (13.94 V at 470 µF; 14.13–14.17 V with 0.13–1 mH, the review's
computation, whose base numbers this engine reproduces to every digit) and STATUS V55 (w).

### S6 — nit: the steady-state clock — **fixed**

The thermal time now takes the resistance in series with the lamp from the run, (U − u)/i (exact for one loop; larger
than the true one beside a second lamp, so the clock is the longer): 0.586 s instead of 0.491 s at 0.25 V through the
mA input; the check there holds at −5.8·10⁻⁵ against 10⁻⁴ after 10.2 thermal times (unchanged values; only the clock).

### S7 — nit: stale README — **fixed**

s26 README §6 EN+RU: S32's AC part and r14 named as built.

### S8 — nit: internal names in the accessible list — **fixed**

`schematic.js` `endName`: each end of a part is named by what it meets (the other parts' designators on that node, or
«ground»); a node test (`schematic.test.mjs`, «review EX3-circuits S8»). New msgid «ground» (RU «земля»).

### S9 — nit: observers never released — **fixed**

`createSchematic`, `createWireWindow` and `createScope` keep their ResizeObserver and return `destroy()`, which
disconnects it; s32's view destroys the previous scope before building the next header's.

### Tests run (Docker `lfphys-viz`, `--memory 8g --cpus 4`)

- Engine: `test_circuits.py`, `test_circuits_ac.py`, `test_circuit_devices.py`, `test_instruments_electric.py`,
  `test_codes.py`, `test_data_electric.py`, `test_free_electrons.py`, `test_i18n_engine.py`, `test_tline.py`:
  **431 passed** (17 tests added; 19 of the new test cases fail on 7eaa6d6, the E4 and E8 ones pin documented
  properties). Run against the old engine from `git archive 7eaa6d6` in a scratch copy.
- Worlds: `s26_lamp_circuit/tests` + `tests/test_circuit_toy.py` (s96): **45 passed**; `s32_ac_filter/tests/
  test_s32_bench.py` **10 passed** (with the mutation test), `test_s32_screens.py` **24 passed** (every grid point's
  checks, the Radau check among them; 1 h 38 min on a loaded host).
- `visualizations/tests/test_i18n.py`: 102 passed, 1 failed — the failure lists only u45's new msgids (the U part's
  work in progress); none of s26, s32, the player.
- Node (`mcr.microsoft.com/playwright:v1.58.2-jammy`, `node --test player/js/tests/*.test.mjs`): **96 passed** (one
  added, S8).
- The reviewer's scripts re-run: e03/e04 (`response_es/rerun_e04_states_norm_checks.txt`: the states transient
  11.64537 V at 80 ms, `periodic(error_norm="states")` converges in 9 periods, unaccounted 0), e07, e08 (as
  `rc_e5_tellegen`), e10 (`circuit.floating_node` in all five cases).
- Not run: the browser screens (`s26_screens.mjs`, `s32_screens.mjs`) and the site's recordings (the integrator
  re-records: every circuit world's code hash changes with the engine).

(The scripts' /lf/reviews/… paths were changed to /lf/reviews/archive/… by the integrator when the review was moved to archive/, 2026-12-06.)
